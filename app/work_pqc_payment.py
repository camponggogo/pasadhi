"""Two-way Post-Quantum Cryptography (PQC) binding for PASADHI Global Center payments.

Direction 1 (App -> Payment Page / Global Center):
  - Generates/loads a per-machine ML-KEM-768 keypair (payment-keys/machine.{private,public})
    via the bundled Go `pasadhi-pqc` binary (NIST FIPS 203).
  - Encrypts {device_id, machine_token, client_mlkem768_pub, pqc_pub_fp, plan, product_id, ts, nonce}
    using a quantum-resistant 256-bit authenticated stream cipher (SHA-256-CTR + Encrypt-then-MAC
    HMAC-SHA-256, 128-bit post-quantum Grover security) placed strictly in the URL fragment
    (#pqc_box=...) so HTTP proxies and server access logs never observe the payload, and the
    static web/payment page can decrypt & verify it natively with browser WebCrypto (crypto.subtle).
  - When a Global Center ML-KEM-768 server public key is configured (PASADHI_PAYMENT_SERVER_MLKEM_PUB),
    also seals the same payload asymmetrically with ML-KEM-768 + AES-256-GCM via `pasadhi-pqc -vault seal`.

Direction 2 (Global Center -> App, returned Internet Pool Token):
  - Global Center seals the issued Internet Pool Token JSON to the machine's `client_mlkem768_pub`
    using ML-KEM-768 + AES-256-GCM (`pqc1.<base64url>`).
  - Only the owning machine (holding `payment-keys/machine.private`) can decapsulate and unwrap
    the `pqc1.` token, and the app verifies that `device_id` and `machine_token` match this machine.
"""
from __future__ import annotations

import base64
from hashlib import sha256
import hmac
import json
import os
from pathlib import Path
import re
import secrets
import subprocess
import tempfile
import time

from . import identity, work_fleet

PQC_PAYMENT_SCHEMA = 'pasadhi.pqc.payment.v1'
PQC_POOL_TOKEN_PREFIX = 'pqc1.'
MLKEM768_PUB_BYTES = 1184


def _b64u_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b'=').decode('ascii')


def _b64u_decode(text: str) -> bytes:
    if not isinstance(text, str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,131072}', text):
        raise ValueError('รูปแบบข้อมูล PQC base64url ไม่ถูกต้อง')
    pad = '=' * (-len(text) % 4)
    return base64.urlsafe_b64decode(text + pad)


def _derive_subkeys(master_key: bytes, nonce: bytes) -> tuple[bytes, bytes]:
    enc_key = hmac.new(master_key, b'pasadhi.pqc.pay.enc.v1:' + nonce, sha256).digest()
    mac_key = hmac.new(master_key, b'pasadhi.pqc.pay.mac.v1:' + nonce, sha256).digest()
    return enc_key, mac_key


def _sha256_ctr_xor(enc_key: bytes, nonce: bytes, data: bytes) -> bytes:
    """256-bit SHA-256 counter-mode keystream (interoperable with browser WebCrypto SHA-256)."""
    out = bytearray(len(data))
    blocks = (len(data) + 31) // 32
    for counter in range(blocks):
        block = sha256(enc_key + nonce + counter.to_bytes(4, 'big')).digest()
        start = counter * 32
        chunk = data[start:start + 32]
        for idx, byte in enumerate(chunk):
            out[start + idx] = byte ^ block[idx]
    return bytes(out)


def seal_fragment_box(payload: dict) -> str:
    """Encrypt and authenticate a JSON payload into a URL-fragment PQC box (256-bit PQ symmetric)."""
    plaintext = json.dumps(payload, ensure_ascii=False, separators=(',', ':')).encode('utf-8')
    master_key = secrets.token_bytes(32)
    nonce = secrets.token_bytes(16)
    enc_key, mac_key = _derive_subkeys(master_key, nonce)
    ciphertext = _sha256_ctr_xor(enc_key, nonce, plaintext)
    mac = hmac.new(mac_key, b'pasadhi.pqc.pay.v1:' + nonce + ciphertext, sha256).digest()
    return '.'.join((
        'v1',
        _b64u_encode(nonce + ciphertext),
        _b64u_encode(mac),
        _b64u_encode(master_key),
    ))


def open_fragment_box(box: str) -> dict:
    """Verify HMAC-SHA-256 and decrypt a URL-fragment PQC box (raises ValueError on tamper)."""
    if not isinstance(box, str):
        raise ValueError('รูปแบบกล่องเข้ารหัส PQC ไม่ถูกต้อง')
    parts = box.split('.')
    if len(parts) != 4 or parts[0] != 'v1':
        raise ValueError('เวอร์ชันกล่องเข้ารหัส PQC ไม่รองรับ')
    blob = _b64u_decode(parts[1])
    given_mac = _b64u_decode(parts[2])
    master_key = _b64u_decode(parts[3])
    if len(blob) < 17 or len(given_mac) != 32 or len(master_key) != 32:
        raise ValueError('ขนาดข้อมูลเข้ารหัส PQC ไม่ถูกต้อง')
    nonce, ciphertext = blob[:16], blob[16:]
    enc_key, mac_key = _derive_subkeys(master_key, nonce)
    expected_mac = hmac.new(mac_key, b'pasadhi.pqc.pay.v1:' + nonce + ciphertext, sha256).digest()
    if not hmac.compare_digest(expected_mac, given_mac):
        raise ValueError('ลายเซ็น HMAC-SHA-256 ของข้อมูล PQC ไม่ถูกต้อง (ข้อมูลอาจถูกแก้ไข)')
    plaintext = _sha256_ctr_xor(enc_key, nonce, ciphertext)
    data = json.loads(plaintext.decode('utf-8'))
    if not isinstance(data, dict) or data.get('v') != PQC_PAYMENT_SCHEMA:
        raise ValueError('โครงสร้างข้อมูล PQC payment ไม่ถูกต้อง')
    return data


def ensure_machine_mlkem_keypair(config_dir: Path) -> dict:
    """Ensure this machine has an ML-KEM-768 keypair for two-way PQC payment token binding."""
    folder = config_dir / 'payment-keys'
    if folder.is_symlink():
        raise ValueError('โฟลเดอร์ payment-keys ต้องเป็นโฟลเดอร์จริงบนเครื่อง')
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    prefix = folder / 'machine'
    priv_path = folder / 'machine.private'
    pub_path = folder / 'machine.public'
    if priv_path.is_symlink() or pub_path.is_symlink():
        raise ValueError('ไฟล์กุญแจ PQC ต้องไม่เป็นลิงก์')

    if not (priv_path.is_file() and pub_path.is_file()):
        try:
            pqc_exe = work_fleet.pqc_binary()
        except ValueError:
            return {'available': False, 'pub_b64': '', 'fingerprint': '', 'suite': 'SHA256-CTR-HMAC256'}
        # Remove partial leftovers before init (vaultInit refuses to overwrite existing files).
        priv_path.unlink(missing_ok=True)
        pub_path.unlink(missing_ok=True)
        res = subprocess.run(
            [pqc_exe, '-vault', 'init', '-key', str(prefix)],
            capture_output=True, timeout=20,
            creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0),
        )
        if res.returncode != 0 or not pub_path.is_file():
            return {'available': False, 'pub_b64': '', 'fingerprint': '', 'suite': 'SHA256-CTR-HMAC256'}
        identity._harden(priv_path)

    pub_bytes = pub_path.read_bytes()
    if len(pub_bytes) != MLKEM768_PUB_BYTES:
        return {'available': False, 'pub_b64': '', 'fingerprint': '', 'suite': 'SHA256-CTR-HMAC256'}
    return {
        'available': True,
        'private_path': priv_path,
        'public_path': pub_path,
        'pub_b64': _b64u_encode(pub_bytes),
        'fingerprint': 'mlkem768_' + sha256(pub_bytes).hexdigest()[:20],
        'suite': 'ML-KEM-768+AES-256-GCM',
    }


def _vault_transform(mode: str, key_path: Path, data: bytes) -> bytes:
    pqc_exe = work_fleet.pqc_binary()
    with tempfile.TemporaryDirectory(prefix='pasadhi-pqc-pay-') as tmp:
        tmp_dir = Path(tmp)
        src = tmp_dir / ('in.psdi' if mode == 'open' else 'in.json')
        dst = tmp_dir / ('out.psdi' if mode == 'seal' else 'out.json')
        src.write_bytes(data)
        res = subprocess.run(
            [pqc_exe, '-vault', mode, '-key', str(key_path), '-input', str(src), '-output', str(dst)],
            capture_output=True, timeout=20,
            creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0),
        )
        if res.returncode != 0 or not dst.is_file():
            detail = res.stderr.decode('utf-8', 'replace').strip()[-160:]
            raise ValueError(f'การเข้ารหัส/ถอดรหัส ML-KEM-768 ไม่สำเร็จ: {detail or res.returncode}')
        return dst.read_bytes()


def seal_pool_token_for_client(client_pub_b64: str, payload: dict) -> str:
    """Seal an Internet Pool Token JSON to a machine's ML-KEM-768 public key (`pqc1.<b64u>`)."""
    pub_bytes = _b64u_decode(client_pub_b64)
    if len(pub_bytes) != MLKEM768_PUB_BYTES:
        raise ValueError('ML-KEM-768 public key ต้องมีขนาด 1,184 ไบต์')
    raw = json.dumps(payload, ensure_ascii=False, separators=(',', ':')).encode('utf-8')
    with tempfile.TemporaryDirectory(prefix='pasadhi-pqc-pub-') as tmp:
        pub_file = Path(tmp) / 'client.public'
        pub_file.write_bytes(pub_bytes)
        sealed = _vault_transform('seal', pub_file, raw)
    return PQC_POOL_TOKEN_PREFIX + _b64u_encode(sealed)


def unwrap_pool_token(config_dir: Path, raw_token: str, *, expected_device_id: str, expected_machine_token: str) -> dict:
    """Validate and unwrap either a `pqc1.` ML-KEM-768 sealed token or a direct pool token."""
    cleaned = raw_token.strip()
    if not cleaned:
        return {'pool_token': '', 'pqc_verified': False, 'plan': '', 'credits': 0}

    if cleaned.startswith(PQC_POOL_TOKEN_PREFIX):
        key_info = ensure_machine_mlkem_keypair(config_dir)
        if not key_info.get('available'):
            raise ValueError('ไม่พบกุญแจ ML-KEM-768 ประจำเครื่องสำหรับถอดรหัส PQC Token')
        sealed = _b64u_decode(cleaned[len(PQC_POOL_TOKEN_PREFIX):])
        try:
            plaintext = _vault_transform('open', key_info['private_path'], sealed)
            data = json.loads(plaintext.decode('utf-8'))
        except (ValueError, UnicodeError) as error:
            raise ValueError('ถอดรหัส ML-KEM-768 Internet Pool Token ไม่สำเร็จ (Token ไม่ใช่ของเครื่องนี้หรือข้อมูลเสียหาย)') from error
        if not isinstance(data, dict):
            raise ValueError('โครงสร้าง PQC Internet Pool Token ไม่ถูกต้อง')
        if data.get('device_id') != expected_device_id:
            raise ValueError('Internet Pool Token นี้ถูกผูกไว้กับเครื่องอื่น (Device ID ไม่ตรงกัน)')
        if data.get('machine_token') and data.get('machine_token') != expected_machine_token:
            raise ValueError('Machine Token ไม่ตรงกับเครื่องนี้')
        inner = str(data.get('pool_token') or '').strip()
        if not re.fullmatch(r'[A-Za-z0-9._:-]{16,256}', inner):
            raise ValueError('รหัส pool_token ด้านใน PQC ไม่ถูกต้อง')
        return {
            'pool_token': inner,
            'pqc_verified': True,
            'plan': str(data.get('plan') or '')[:32],
            'credits': int(data.get('credits') or 0),
        }

    if not re.fullmatch(r'[A-Za-z0-9._:-]{16,256}', cleaned):
        raise ValueError('Internet Pool Token ต้องเป็น pqc1.<ML-KEM-768> หรือรหัส 16–256 ตัวอักษร')
    return {'pool_token': cleaned, 'pqc_verified': False, 'plan': '', 'credits': 0}


def build_pqc_payment_fragment(config_dir: Path, *, device_id: str, machine_token: str,
                               plan: str = '', product_id: str = '') -> dict:
    """Create the outbound PQC-encrypted payment fragment + public metadata for the URL."""
    key_info = ensure_machine_mlkem_keypair(config_dir)
    payload = {
        'v': PQC_PAYMENT_SCHEMA,
        'device_id': device_id,
        'machine_token': machine_token,
        'plan': plan,
        'product_id': product_id,
        'pqc_suite': key_info['suite'],
        'pqc_pub_fp': key_info['fingerprint'],
        'client_mlkem768_pub': key_info['pub_b64'],
        'ts': int(time.time()),
        'nonce': secrets.token_hex(12),
    }
    frag_parts = [f'pqc_box={seal_fragment_box(payload)}']

    # Optional asymmetric ML-KEM-768 seal to Global Center payment server's public key when provisioned.
    server_pub_env = os.environ.get('PASADHI_PAYMENT_SERVER_MLKEM_PUB', '').strip()
    server_sealed = False
    if server_pub_env:
        pub_path = Path(server_pub_env)
        if pub_path.is_file() and not pub_path.is_symlink():
            raw = json.dumps(payload, ensure_ascii=False, separators=(',', ':')).encode('utf-8')
            sealed = _vault_transform('seal', pub_path, raw)
            frag_parts.append(f'pqc_sealed={_b64u_encode(sealed)}')
            server_sealed = True

    return {
        'fragment': '&'.join(frag_parts),
        'pqc_suite': key_info['suite'],
        'pqc_pub_fp': key_info['fingerprint'],
        'mlkem_ready': bool(key_info['available']),
        'server_sealed': server_sealed,
    }
