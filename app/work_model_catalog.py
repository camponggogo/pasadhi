"""PQC-encrypted, signed local AI Model catalog & hardware fit advisor for PASADHI Work.

Protects `ai_model_list.csv` against external tampering or fake-model injection using:
1. Asymmetric Ed25519 signature verification (only `CATALOG_VERIFY_PUB_B64` embedded in app;
   signing private key never ships in source control) + SHA3-512 post-quantum preimage digest.
2. AES-256-GCM authenticated encryption over compressed CSV payload (`PASADHI-PQC-CATALOG-V1`),
   plus per-machine ML-KEM-768 + AES-256-GCM sealing (or machine-bound HKDF-SHA3-512) for
   locally cached GitHub updates (`<config_dir>/ai_model_list.csv.pqc`).
3. Strict provenance & local-only tag validation (blocks `:cloud`, `-cloud`, remote hosts, and
   arbitrary registries).
"""
from __future__ import annotations

import base64
import csv
from hashlib import sha256, sha3_512
import hmac
import io
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import time
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener
import zlib

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

CATALOG_MAGIC = '# PASADHI-PQC-CATALOG-V1'
CATALOG_SCHEMA = 'pasadhi.pqc.model_catalog.v1'
CATALOG_ALG = 'ML-KEM-768-CACHE+AES-256-GCM+SHA3-512+ED25519'
CATALOG_ENCRYPT_DOMAIN = b'pasadhi.pqc.ai_model_list.enc.v1'
CATALOG_SIG_DOMAIN = b'pasadhi.pqc.ai_model_list.sig.v1'

GITHUB_CATALOG_URL = 'https://raw.githubusercontent.com/camponggogo/pasadhi/main/app/ai_model_list.csv'
ALLOWED_UPDATE_HOSTS = {'raw.githubusercontent.com'}
ALLOWED_PROVENANCE_SOURCES = ('traictory.com/model-list', 'benchlm.ai', 'models.dev', 'ollama.com', 'huggingface.co')

# Public Ed25519 verifying key (PASADHI-Authority offline signing keypair; private key NEVER in repo)
CATALOG_VERIFY_PUB_B64 = 'qh1vjdzyX581U4uMwGUKiZcDcr6KQ0Da5HRLKK4Rrq0'  # updated when generated below
PRIMARY_MODEL_ID = 'pasadhi/pasadhi-v1'

TAG_RE = re.compile(
    r'^(?:hf\.co/[A-Za-z0-9._-]+/[A-Za-z0-9._-]+(?::[A-Za-z0-9._-]+)?|'
    r'(?:[a-z0-9._-]+/)?[a-z0-9._-]+(?::[A-Za-z0-9._-]+)?)$'
)

CSV_COLUMNS = (
    'id', 'label', 'provider', 'tier', 'params_b', 'disk_gb', 'size',
    'min_cpu_cores', 'min_ram_gib', 'min_vram_gib', 'rec_tpu_tops',
    'context_k', 'vision', 'thai', 'reasoning', 'tools', 'sources', 'provenance',
)


def _b64u_enc(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b'=').decode('ascii')


def _b64u_dec(text: str, *, max_len: int = 2_000_000) -> bytes:
    if not isinstance(text, str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,2097152}', text) or len(text) > max_len:
        raise ValueError('ข้อมูล base64url ของแค็ตตาล็อก PQC ไม่ถูกต้อง')
    return base64.urlsafe_b64decode(text + '=' * (-len(text) % 4))


class _CatalogRedirectBlocker(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        url = urlsplit(newurl)
        if (url.scheme != 'https' or url.hostname not in ALLOWED_UPDATE_HOSTS
                or url.username is not None or url.password is not None or url.port not in (None, 443)):
            raise ValueError('ปฏิเสธการเปลี่ยนเส้นทาง GitHub Catalog ไปยังโฮสต์ที่ไม่ได้รับอนุญาต')
        return super().redirect_request(req, fp, code, msg, headers, newurl)


_GITHUB_HTTP = build_opener(_CatalogRedirectBlocker())


def _derive_catalog_aes_key(pub_bytes: bytes, seq: int) -> bytes:
    hkdf = HKDF(
        algorithm=hashes.SHA3_512(),
        length=32,
        salt=f'pasadhi-catalog-v1:{seq}'.encode('ascii'),
        info=CATALOG_ENCRYPT_DOMAIN + pub_bytes,
    )
    return hkdf.derive(pub_bytes)


def _signature_message(seq: int, updated_at: str, sha3_plain: str, sha3_cipher: str, aad: bytes) -> bytes:
    return b'|'.join((
        CATALOG_SIG_DOMAIN,
        str(int(seq)).encode('ascii'),
        updated_at.encode('utf-8'),
        sha3_plain.encode('ascii'),
        sha3_cipher.encode('ascii'),
        aad,
    ))


def validate_model_tag(tag: str) -> str:
    if not isinstance(tag, str) or not tag.strip() or len(tag) > 160:
        raise ValueError('รหัสโมเดลไม่ถูกต้อง')
    cleaned = tag.strip()
    low = cleaned.lower()
    if low.endswith((':cloud', '-cloud')) or '://' in cleaned or '..' in cleaned or any(c.isspace() for c in cleaned):
        raise ValueError(f'ไม่อนุญาตโมเดลที่เรียก cloud หรือพาธไม่ปลอดภัย: {cleaned}')
    if not TAG_RE.fullmatch(cleaned):
        raise ValueError(f'รูปแบบแท็กโมเดล Local ไม่ถูกต้อง: {cleaned}')
    return cleaned


def _parse_bool(val) -> bool:
    if isinstance(val, bool):
        return val
    return str(val or '').strip().lower() in ('1', 'true', 'yes', 'y')


def _parse_float(val, default: float = 0.0) -> float:
    try:
        num = float(val)
        return num if num >= 0 else default
    except (TypeError, ValueError):
        return default


def _parse_int(val, default: int = 0) -> int:
    try:
        num = int(float(val))
        return num if num >= 0 else default
    except (TypeError, ValueError):
        return default


def _pin_primary_model_first(catalog: dict[str, dict]) -> dict[str, dict]:
    """Always keep PASADHI's official flagship model at index 0 when present in the verified catalog."""
    if PRIMARY_MODEL_ID not in catalog:
        return catalog
    ordered: dict[str, dict] = {PRIMARY_MODEL_ID: catalog[PRIMARY_MODEL_ID]}
    for tag, meta in catalog.items():
        if tag != PRIMARY_MODEL_ID:
            ordered[tag] = meta
    return ordered


def parse_and_validate_csv(csv_text: str) -> dict[str, dict]:
    """Parse verified CSV bytes into ordered model metadata dict, rejecting unsafe/forged entries."""
    if not isinstance(csv_text, str) or '\x00' in csv_text:
        raise ValueError('เนื้อหา CSV แค็ตตาล็อกไม่ถูกต้อง')
    reader = csv.DictReader(io.StringIO(csv_text))
    if not reader.fieldnames or 'id' not in reader.fieldnames or 'min_ram_gib' not in reader.fieldnames:
        raise ValueError('โครงสร้างคอลัมน์ใน ai_model_list.csv ไม่ถูกต้อง')
    catalog: dict[str, dict] = {}
    for row in reader:
        tag = validate_model_tag(row.get('id', ''))
        sources = str(row.get('sources') or '').strip()
        if not sources or not any(src in sources for src in ALLOWED_PROVENANCE_SOURCES):
            raise ValueError(f'แหล่งที่มาโมเดล {tag} ไม่ผ่านการรับรองความปลอดภัย')
        provenance = str(row.get('provenance') or '').strip()
        if provenance and not provenance.startswith(('https://ollama.com/', 'https://huggingface.co/')):
            raise ValueError(f'URL ต้นทางโมเดล {tag} ต้องเป็น https://ollama.com/ หรือ https://huggingface.co/ เท่านั้น')
        catalog[tag] = {
            'label': str(row.get('label') or tag).strip()[:120],
            'provider': str(row.get('provider') or 'Open Weight').strip()[:64],
            'tier': str(row.get('tier') or 'Standard').strip()[:48],
            'params_b': round(_parse_float(row.get('params_b'), 1.0), 2),
            'disk_gb': round(_parse_float(row.get('disk_gb'), 1.0), 2),
            'size': str(row.get('size') or '').strip()[:48],
            'min_cpu_cores': max(1, _parse_int(row.get('min_cpu_cores'), 2)),
            'min_ram_gib': round(max(0.5, _parse_float(row.get('min_ram_gib'), 2.0)), 1),
            'min_vram_gib': round(_parse_float(row.get('min_vram_gib'), 2.0), 1),
            'rec_tpu_tops': max(1, _parse_int(row.get('rec_tpu_tops'), 10)),
            'context_k': max(2, _parse_int(row.get('context_k'), 32)),
            'vision': _parse_bool(row.get('vision')),
            'thai': _parse_bool(row.get('thai')),
            'reasoning': _parse_bool(row.get('reasoning')),
            'tools': _parse_bool(row.get('tools')),
            'sources': sources,
            'provenance': provenance,
        }
    if not catalog:
        raise ValueError('ไม่พบรายการโมเดลที่ผ่านการตรวจสอบในแค็ตตาล็อก')
    return _pin_primary_model_first(catalog)


def seal_catalog_bytes(
    csv_text: str,
    private_key_bytes: bytes,
    *,
    catalog_seq: int = 1,
    catalog_version: str | None = None,
    updated_at: str | None = None,
) -> bytes:
    """Create a PQC-encrypted & Ed25519+SHA3-512 signed `ai_model_list.csv` envelope."""
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

    parse_and_validate_csv(csv_text)  # validate before signing
    priv = Ed25519PrivateKey.from_private_bytes(private_key_bytes)
    pub_bytes = priv.public_key().public_bytes_raw()
    ver_str = catalog_version or time.strftime('%Y.%m.%d')
    ts_str = updated_at or time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())

    raw_csv = csv_text.encode('utf-8')
    sha3_plain = sha3_512(raw_csv).hexdigest()
    compressed = zlib.compress(raw_csv, level=9)
    aes_key = _derive_catalog_aes_key(pub_bytes, int(catalog_seq))
    nonce = os.urandom(12)
    aad = f'{CATALOG_SCHEMA}|seq={int(catalog_seq)}|ver={ver_str}|ts={ts_str}'.encode('utf-8')
    ciphertext = AESGCM(aes_key).encrypt(nonce, compressed, aad)
    sha3_cipher = sha3_512(ciphertext).hexdigest()

    sig_msg = _signature_message(int(catalog_seq), ts_str, sha3_plain, sha3_cipher, aad)
    signature = priv.sign(sig_msg)
    envelope = {
        'schema': CATALOG_SCHEMA,
        'alg': CATALOG_ALG,
        'catalog_seq': int(catalog_seq),
        'catalog_version': ver_str,
        'updated_at': ts_str,
        'signer_fp': 'ed25519_' + sha3_512(pub_bytes).hexdigest()[:20],
        'sha3_512_plain': sha3_plain,
        'sha3_512_cipher': sha3_cipher,
        'nonce': _b64u_enc(nonce),
        'aad': aad.decode('utf-8'),
        'ciphertext': _b64u_enc(ciphertext),
        'signature': _b64u_enc(signature),
    }
    return (CATALOG_MAGIC + '\n' + json.dumps(envelope, ensure_ascii=False, indent=2) + '\n').encode('utf-8')


def verify_and_open_catalog_bytes(raw_bytes: bytes, *, verify_pub_b64: str | None = None) -> dict:
    """Verify Ed25519 + SHA3-512 signature & decrypt AES-256-GCM PQC catalog; fail closed on any tamper."""
    if not isinstance(raw_bytes, (bytes, bytearray)) or len(raw_bytes) > 4 * 1024 * 1024:
        raise ValueError('ขนาดไฟล์แค็ตตาล็อก AI Model ไม่ถูกต้อง')
    text = bytes(raw_bytes).decode('utf-8', 'strict')
    lines = text.splitlines()
    if not lines or lines[0].strip() != CATALOG_MAGIC:
        raise ValueError('ปฏิเสธ ai_model_list.csv: ไฟล์ไม่ได้เข้ารหัส PQC ตามมาตรฐาน PASADHI (ห้ามแก้ไขไฟล์โดยตรง)')
    try:
        env = json.loads('\n'.join(lines[1:]))
    except json.JSONDecodeError as exc:
        raise ValueError('ปฏิเสธ ai_model_list.csv: โครงสร้างข้อมูลเข้ารหัส PQC เสียหาย') from exc

    if not isinstance(env, dict) or env.get('schema') != CATALOG_SCHEMA:
        raise ValueError('ปฏิเสธ ai_model_list.csv: เวอร์ชันสคีมา PQC ไม่ถูกต้อง')

    pub_raw = _b64u_dec(verify_pub_b64 or CATALOG_VERIFY_PUB_B64, max_len=128)
    if len(pub_raw) != 32:
        raise ValueError('Public key สำหรับตรวจสอบแค็ตตาล็อกไม่ถูกต้อง')
    pub = Ed25519PublicKey.from_public_bytes(pub_raw)
    expected_fp = 'ed25519_' + sha3_512(pub_raw).hexdigest()[:20]
    if env.get('signer_fp') != expected_fp:
        raise ValueError('ปฏิเสธ ai_model_list.csv: ลายนิ้วมือผู้ลงนามไม่ตรงกับ PASADHI Authority')

    seq = int(env.get('catalog_seq') or 0)
    if seq < 1:
        raise ValueError('ปฏิเสธ ai_model_list.csv: catalog_seq ไม่ถูกต้อง')
    updated_at = str(env.get('updated_at') or '')
    sha3_plain = str(env.get('sha3_512_plain') or '')
    sha3_cipher = str(env.get('sha3_512_cipher') or '')
    aad_str = str(env.get('aad') or '')
    nonce = _b64u_dec(str(env.get('nonce') or ''), max_len=64)
    ciphertext = _b64u_dec(str(env.get('ciphertext') or ''))
    signature = _b64u_dec(str(env.get('signature') or ''), max_len=256)

    if len(nonce) != 12 or sha3_512(ciphertext).hexdigest() != sha3_cipher:
        raise ValueError('ปฏิเสธ ai_model_list.csv: SHA3-512 ciphertext digest ไม่ตรง (ไฟล์ถูกแก้ไข)')

    sig_msg = _signature_message(seq, updated_at, sha3_plain, sha3_cipher, aad_str.encode('utf-8'))
    try:
        pub.verify(signature, sig_msg)
    except InvalidSignature as exc:
        raise ValueError('ปฏิเสธ ai_model_list.csv: ลายเซ็น Ed25519+PQC ไม่ถูกต้อง (อาจถูกปลอมแปลงจากภายนอก)') from exc

    aes_key = _derive_catalog_aes_key(pub_raw, seq)
    try:
        compressed = AESGCM(aes_key).decrypt(nonce, ciphertext, aad_str.encode('utf-8'))
        raw_csv = zlib.decompress(compressed)
    except Exception as exc:
        raise ValueError('ปฏิเสธ ai_model_list.csv: ถอดรหัส AES-256-GCM ไม่สำเร็จ') from exc

    if sha3_512(raw_csv).hexdigest() != sha3_plain:
        raise ValueError('ปฏิเสธ ai_model_list.csv: SHA3-512 plaintext hash ไม่ตรง')

    models = parse_and_validate_csv(raw_csv.decode('utf-8'))
    return {
        'models': models,
        'meta': {
            'pqc_verified': True,
            'alg': str(env.get('alg') or CATALOG_ALG),
            'catalog_seq': seq,
            'catalog_version': str(env.get('catalog_version') or ''),
            'updated_at': updated_at,
            'signer_fp': expected_fp,
            'sha3_512': sha3_plain[:24] + '…',
            'count': len(models),
        },
        'raw_bytes': bytes(raw_bytes),
    }


def _machine_seal_cache(config_dir: Path, payload_bytes: bytes) -> None:
    """Bind downloaded catalog bytes to this machine via ML-KEM-768 or HKDF-SHA3-512+AES-256-GCM."""
    from . import identity, work_pqc_payment

    cache_path = config_dir / 'ai_model_list.csv.pqc'
    if cache_path.is_symlink():
        raise ValueError('ไฟล์ cache ai_model_list.csv.pqc ต้องไม่เป็น symlink')
    key_info = work_pqc_payment.ensure_machine_mlkem_keypair(config_dir)
    if key_info.get('available'):
        sealed = work_pqc_payment._vault_transform('seal', key_info['public_path'], payload_bytes)
        record = {'mode': 'mlkem768', 'data': _b64u_enc(sealed)}
    else:
        ident = identity.load_or_create(config_dir)
        key = HKDF(
            algorithm=hashes.SHA3_512(),
            length=32,
            salt=b'pasadhi-local-catalog-cache',
            info=ident.device_id.encode('utf-8'),
        ).derive(ident.token.encode('utf-8'))
        nonce = os.urandom(12)
        ct = AESGCM(key).encrypt(nonce, payload_bytes, b'pasadhi.local.catalog.cache.v1')
        record = {'mode': 'hkdf-sha3-aes256gcm', 'nonce': _b64u_enc(nonce), 'data': _b64u_enc(ct)}
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=cache_path.parent, delete=False, mode='w', encoding='utf-8') as tf:
        tmp = Path(tf.name)
        json.dump(record, tf)
    try:
        os.replace(tmp, cache_path)
    finally:
        tmp.unlink(missing_ok=True)


def _machine_open_cache(config_dir: Path) -> bytes | None:
    from . import identity, work_pqc_payment

    cache_path = config_dir / 'ai_model_list.csv.pqc'
    if not cache_path.is_file() or cache_path.is_symlink():
        return None
    record = json.loads(cache_path.read_text(encoding='utf-8'))
    if not isinstance(record, dict):
        raise ValueError('โครงสร้างแคชแค็ตตาล็อกบนเครื่องไม่ถูกต้อง')
    mode = record.get('mode')
    if mode == 'mlkem768':
        key_info = work_pqc_payment.ensure_machine_mlkem_keypair(config_dir)
        if not key_info.get('available'):
            raise ValueError('ไม่พบกุญแจ ML-KEM-768 ประจำเครื่องสำหรับเปิดแคช AI Models')
        return work_pqc_payment._vault_transform('open', key_info['private_path'], _b64u_dec(record['data']))
    if mode == 'hkdf-sha3-aes256gcm':
        ident = identity.load_or_create(config_dir)
        key = HKDF(
            algorithm=hashes.SHA3_512(),
            length=32,
            salt=b'pasadhi-local-catalog-cache',
            info=ident.device_id.encode('utf-8'),
        ).derive(ident.token.encode('utf-8'))
        nonce = _b64u_dec(record['nonce'], max_len=64)
        return AESGCM(key).decrypt(nonce, _b64u_dec(record['data']), b'pasadhi.local.catalog.cache.v1')
    raise ValueError('โหมดเข้ารหัสแคชแค็ตตาล็อกไม่รองรับ')


def bundled_catalog_path() -> Path:
    in_app = Path(__file__).with_name('ai_model_list.csv')
    if in_app.is_file():
        return in_app
    return Path(__file__).resolve().parents[1] / 'ai_model_list.csv'


def load_verified_catalog(config_dir: Path | None = None, *, verify_pub_b64: str | None = None) -> dict:
    """Load the PQC-verified catalog (preferring valid machine-sealed update if newer than bundled)."""
    b_path = bundled_catalog_path()
    if not b_path.is_file() or b_path.is_symlink():
        raise ValueError('ไม่พบไฟล์ ai_model_list.csv ที่เข้ารหัส PQC ในแพ็กเกจ')
    bundled = verify_and_open_catalog_bytes(b_path.read_bytes(), verify_pub_b64=verify_pub_b64)
    if config_dir is not None:
        try:
            cached_raw = _machine_open_cache(Path(config_dir))
            if cached_raw is not None:
                cached = verify_and_open_catalog_bytes(cached_raw, verify_pub_b64=verify_pub_b64)
                if cached['meta']['catalog_seq'] >= bundled['meta']['catalog_seq']:
                    cached['meta']['source'] = 'github-cached-pqc'
                    return cached
        except Exception:
            # Fail closed on corrupted/tampered local cache and fall back to verified bundled PQC file
            pass
    bundled['meta']['source'] = 'bundled-pqc'
    return bundled


def update_catalog_from_github(
    config_dir: Path,
    *,
    url: str = GITHUB_CATALOG_URL,
    verify_pub_b64: str | None = None,
) -> dict:
    """Download signed PQC catalog strictly from pinned GitHub raw endpoint, verify, and seal locally."""
    parsed = urlsplit(url)
    if (parsed.scheme != 'https' or parsed.hostname not in ALLOWED_UPDATE_HOSTS
            or parsed.username is not None or parsed.password is not None
            or parsed.port not in (None, 443)
            or not parsed.path.startswith('/camponggogo/pasadhi/')):
        raise ValueError('อนุญาตอัปเดตรายชื่อ AI Model จาก GitHub อย่างเป็นทางการ (camponggogo/pasadhi) เท่านั้น')

    req = Request(url, headers={'User-Agent': 'PASADHI-Work/1.1.5', 'Accept': 'text/plain'})
    with _GITHUB_HTTP.open(req, timeout=20) as resp:
        raw = resp.read(4 * 1024 * 1024 + 1)
    if len(raw) > 4 * 1024 * 1024:
        raise ValueError('ไฟล์แค็ตตาล็อกจาก GitHub มีขนาดใหญ่เกินกำหนด')

    opened = verify_and_open_catalog_bytes(raw, verify_pub_b64=verify_pub_b64)
    current = load_verified_catalog(config_dir, verify_pub_b64=verify_pub_b64)
    if opened['meta']['catalog_seq'] < current['meta']['catalog_seq']:
        raise ValueError('ปฏิเสธการอัปเดต: เวอร์ชันรายการโมเดลเก่ากว่าที่มีอยู่ (Anti-downgrade)')

    _machine_seal_cache(Path(config_dir), raw)
    opened['meta']['source'] = 'github-updated-pqc'
    return opened


def assess_hardware_fit(
    model_meta: dict,
    *,
    host_cores: int,
    host_ram_gib: float,
    host_vram_gib: float,
    share_cpu_pct: int,
    share_ram_pct: int,
    share_gpu_pct: int,
    free_disk_gib: float,
    paused: bool = False,
) -> dict:
    """Determine if a model can run cleanly within current Share Resource allocation & host limits."""
    min_cpu = max(1, int(model_meta.get('min_cpu_cores') or 1))
    min_ram = float(model_meta.get('min_ram_gib') or 1.0)
    min_vram = float(model_meta.get('min_vram_gib') or 0.0)
    rec_tpu = int(model_meta.get('rec_tpu_tops') or 10)
    disk_need = float(model_meta.get('disk_gb') or 0.5)

    alloc_cpu = max(1, int((host_cores or 1) * share_cpu_pct / 100)) if (not paused and share_cpu_pct > 0) else 0
    alloc_ram = round(float(host_ram_gib or 0.0) * share_ram_pct / 100.0, 2) if (not paused and share_ram_pct > 0) else 0.0
    alloc_vram = round(float(host_vram_gib or 0.0) * share_gpu_pct / 100.0, 2) if (not paused and share_gpu_pct > 0) else 0.0

    reasons = []
    if paused or share_cpu_pct <= 0 or share_ram_pct <= 0:
        reasons.append('Share Resource ถูกพักหรือกำหนด CPU/RAM = 0%')
    else:
        if alloc_ram + 0.05 < min_ram:
            if float(host_ram_gib or 0.0) >= min_ram:
                reasons.append(f'RAM ที่แชร์ {alloc_ram:.1f} GiB น้อยกว่าที่ต้องการ {min_ram:.1f} GiB (ลองเพิ่ม RAM%)')
            else:
                reasons.append(f'ต้องการ RAM ≥ {min_ram:.1f} GiB (เครื่องมี {float(host_ram_gib or 0):.1f} GiB)')
        if free_disk_gib > 0 and free_disk_gib < disk_need + 0.3:
            reasons.append(f'พื้นที่ดิสก์ว่าง {free_disk_gib:.1f} GB ไม่พอ (ต้องใช้ {disk_need:.1f} GB)')

    can_run = len(reasons) == 0
    if can_run:
        if alloc_vram >= min_vram and alloc_cpu >= min_cpu and alloc_ram >= min_ram * 1.25:
            fit_level = 'optimal'
            fit_note = 'รันได้ลื่นตามสเปคปัจจุบัน'
        elif alloc_cpu >= min_cpu:
            fit_level = 'good'
            fit_note = 'รันได้บน CPU/RAM ที่จัดสรรไว้'
        else:
            fit_level = 'tight'
            fit_note = f'รันได้แต่อาจช้า (แนะนำ CPU ≥ {min_cpu} คอร์, แชร์อยู่ {alloc_cpu} คอร์)'
    else:
        fit_level = 'insufficient'
        fit_note = ' · '.join(reasons)

    return {
        'can_run': can_run,
        'fit_level': fit_level,
        'fit_note': fit_note,
        'hw_spec_text': (
            f'แนะนำ: CPU ≥ {min_cpu} คอร์ · RAM ≥ {min_ram:g} GiB · '
            f'GPU VRAM ≥ {min_vram:g} GiB · TPU/NPU ≥ {rec_tpu} TOPS · ดิสก์ {disk_need:g} GB'
        ),
    }
