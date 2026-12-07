"""Tamper-Evident Highest-Encryption Activity Audit Log & Admin Governance Auth.

Every system activity (chat, terminal/compiler runs, file/drive actions, URL fetches,
default skill overrides, settings changes, admin auth events) is encrypted BEFORE
writing to disk using:
  - Machine-bound 256-bit key (0600 hardened) + ML-KEM-768 PQC key fingerprint binding
  - Per-entry HKDF-SHA-256 key derivation + unique 128-bit CSPRNG nonce
  - AES-256-GCM (when cryptography is installed) or pure-stdlib SHA-256-CTR + Encrypt-then-MAC HMAC-SHA-256
  - Cryptographic SHA-256 Hash Chain (prev_hash -> entry_hash) for immediate tamper detection
"""
from __future__ import annotations

import base64
from hashlib import pbkdf2_hmac, sha256
import hmac
import json
import os
from pathlib import Path
import secrets
import tempfile
import threading
import time

from . import identity, work_pqc_payment

try:
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM as _AESGCM
except Exception:
    _AESGCM = None

AUDIT_SCHEMA = 'pasadhi.audit.v1'
PBKDF2_ITERATIONS = 200_000
ADMIN_SESSION_TTL_SEC = 15 * 60
MAX_AUDIT_ENTRIES_RETURNED = 500
_AUDIT_LOCK = threading.Lock()


def _hkdf_sha256(ikm: bytes, salt: bytes, info: bytes, length: int = 32) -> bytes:
    prk = hmac.new(salt or (b'\x00' * 32), ikm, sha256).digest()
    out = bytearray()
    block = b''
    counter = 1
    while len(out) < length:
        block = hmac.new(prk, block + info + bytes([counter]), sha256).digest()
        out.extend(block)
        counter += 1
    return bytes(out[:length])


def _ctr_xor(key: bytes, nonce: bytes, data: bytes) -> bytes:
    out = bytearray(len(data))
    blocks = (len(data) + 31) // 32
    offset = 0
    for counter in range(blocks):
        ks = hmac.new(key, nonce + counter.to_bytes(8, 'big'), sha256).digest()
        end = min(offset + 32, len(data))
        for i in range(end - offset):
            out[offset + i] = data[offset + i] ^ ks[i]
        offset = end
    return bytes(out)


def _check_safe_dir(folder: Path) -> Path:
    if folder.is_symlink() or getattr(folder, 'is_junction', lambda: False)():
        raise ValueError(f'โฟลเดอร์ความปลอดภัยต้องไม่เป็น Symlink: {folder.name}')
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def _load_or_create_master_key(config_dir: Path) -> tuple[bytes, str, str]:
    keys_dir = _check_safe_dir(Path(config_dir) / 'audit-keys')
    key_file = keys_dir / 'audit.key'
    if key_file.is_symlink():
        raise ValueError('ไฟล์กุญแจ Audit Log ต้องไม่เป็น Symlink')
    if key_file.is_file():
        raw = base64.b64decode(key_file.read_text(encoding='ascii').strip())
        if len(raw) != 32:
            raise ValueError('ขนาดกุญแจ Audit Log ไม่ถูกต้อง')
    else:
        raw = secrets.token_bytes(32)
        with tempfile.NamedTemporaryFile(dir=keys_dir, delete=False, mode='w', encoding='ascii') as tf:
            tmp = Path(tf.name)
            tf.write(base64.b64encode(raw).decode('ascii') + '\n')
        try:
            os.replace(tmp, key_file)
            identity._harden(key_file)
        finally:
            tmp.unlink(missing_ok=True)

    pqc_fp = ''
    try:
        pqc_info = work_pqc_payment.ensure_machine_mlkem_keypair(Path(config_dir))
        pqc_fp = str(pqc_info.get('fingerprint') or '')
    except Exception:
        pqc_fp = ''

    suite = (
        ('ML-KEM-768+AES-256-GCM-HKDF-SHA256' if pqc_fp else 'AES-256-GCM-HKDF-SHA256')
        if _AESGCM is not None else
        ('ML-KEM-768+HKDF-SHA256-CTR-HMAC256' if pqc_fp else 'HKDF-SHA256-CTR-HMAC256')
    )
    return raw, pqc_fp, suite


def _audit_log_path(config_dir: Path) -> Path:
    logs_dir = _check_safe_dir(Path(config_dir) / 'audit-logs')
    log_file = logs_dir / 'activity-audit.enc.jsonl'
    if log_file.is_symlink():
        raise ValueError('ไฟล์ Audit Log ต้องไม่เป็น Symlink')
    return log_file


def _encrypt_payload(master_key: bytes, pqc_fp: str, plaintext: bytes, aad: bytes) -> tuple[str, str, str, str]:
    nonce = secrets.token_bytes(12 if _AESGCM is not None else 16)
    enc_key = _hkdf_sha256(master_key, nonce, b'pasadhi-audit-enc-v1|' + pqc_fp.encode('ascii', 'ignore'), 32)
    if _AESGCM is not None:
        ct = _AESGCM(enc_key).encrypt(nonce, plaintext, aad)
        alg = 'AES-256-GCM'
        tag = b''
    else:
        mac_key = _hkdf_sha256(master_key, nonce, b'pasadhi-audit-mac-v1|' + pqc_fp.encode('ascii', 'ignore'), 32)
        ct = _ctr_xor(enc_key, nonce, plaintext)
        tag = hmac.new(mac_key, aad + nonce + ct, sha256).digest()
        alg = 'HKDF-SHA256-CTR-HMAC256'
    return (
        alg,
        base64.b64encode(nonce).decode('ascii'),
        base64.b64encode(ct).decode('ascii'),
        base64.b64encode(tag).decode('ascii'),
    )


def _decrypt_payload(master_key: bytes, pqc_fp: str, alg: str, nonce_b64: str, ct_b64: str, tag_b64: str, aad: bytes) -> bytes:
    nonce = base64.b64decode(nonce_b64)
    ct = base64.b64decode(ct_b64)
    enc_key = _hkdf_sha256(master_key, nonce, b'pasadhi-audit-enc-v1|' + pqc_fp.encode('ascii', 'ignore'), 32)
    if alg == 'AES-256-GCM':
        if _AESGCM is None:
            raise ValueError('AES-256-GCM unavailable')
        return _AESGCM(enc_key).decrypt(nonce, ct, aad)
    if alg == 'HKDF-SHA256-CTR-HMAC256':
        mac_key = _hkdf_sha256(master_key, nonce, b'pasadhi-audit-mac-v1|' + pqc_fp.encode('ascii', 'ignore'), 32)
        expected = hmac.new(mac_key, aad + nonce + ct, sha256).digest()
        actual = base64.b64decode(tag_b64)
        if not hmac.compare_digest(expected, actual):
            raise ValueError('MAC verification failed')
        return _ctr_xor(enc_key, nonce, ct)
    raise ValueError(f'Unsupported cipher algorithm: {alg}')


def _last_chain_state(log_file: Path) -> tuple[int, str]:
    if not log_file.is_file():
        return 0, '0' * 64
    seq = 0
    prev_hash = '0' * 64
    try:
        with log_file.open('r', encoding='utf-8') as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                rec = json.loads(line)
                seq = int(rec.get('seq', seq))
                prev_hash = str(rec.get('entry_hash') or prev_hash)
    except Exception:
        pass
    return seq, prev_hash


def record_activity(
    config_dir: Path,
    category: str,
    action: str,
    *,
    actor: str = 'user',
    status: str = 'ok',
    detail: str = '',
    meta: dict | None = None,
) -> dict:
    """Append one encrypted, tamper-evident activity log entry."""
    with _AUDIT_LOCK:
        master_key, pqc_fp, suite = _load_or_create_master_key(config_dir)
        log_file = _audit_log_path(config_dir)
        last_seq, prev_hash = _last_chain_state(log_file)
        seq = last_seq + 1
        ts = int(time.time())
        body = {
            'seq': seq,
            'ts': ts,
            'category': str(category or 'system')[:40],
            'action': str(action or '')[:120],
            'actor': str(actor or 'user')[:60],
            'status': str(status or 'ok')[:32],
            'detail': str(detail or '')[:1200],
            'meta': meta if isinstance(meta, dict) else {},
        }
        plaintext = json.dumps(body, ensure_ascii=False, separators=(',', ':')).encode('utf-8')
        aad = f'{AUDIT_SCHEMA}|{seq}|{ts}|{prev_hash}'.encode('ascii')
        alg, nonce_b64, ct_b64, tag_b64 = _encrypt_payload(master_key, pqc_fp, plaintext, aad)
        entry_hash = sha256(
            f'{prev_hash}|{seq}|{ts}|{alg}|{nonce_b64}|{ct_b64}|{tag_b64}'.encode('ascii')
        ).hexdigest()
        envelope = {
            'schema': AUDIT_SCHEMA,
            'seq': seq,
            'ts': ts,
            'alg': alg,
            'suite': suite,
            'pqc_fp': pqc_fp,
            'nonce': nonce_b64,
            'ct': ct_b64,
            'tag': tag_b64,
            'prev_hash': prev_hash,
            'entry_hash': entry_hash,
        }
        with log_file.open('a', encoding='utf-8', newline='\n') as fh:
            fh.write(json.dumps(envelope, separators=(',', ':')) + '\n')
        try:
            identity._harden(log_file)
        except Exception:
            pass
        return {'seq': seq, 'ts': ts, 'suite': suite, 'entry_hash': entry_hash[:16]}


def read_audit_logs(
    config_dir: Path,
    *,
    limit: int = 120,
    category: str = '',
    search: str = '',
) -> dict:
    """Decrypt and verify integrity of the encrypted activity audit log chain."""
    with _AUDIT_LOCK:
        master_key, pqc_fp, suite = _load_or_create_master_key(config_dir)
        log_file = _audit_log_path(config_dir)
        entries = []
        total = 0
        expected_prev = '0' * 64
        chain_ok = True
        tampered_seqs = []

        if log_file.is_file():
            with log_file.open('r', encoding='utf-8') as fh:
                for line in fh:
                    line = line.strip()
                    if not line:
                        continue
                    total += 1
                    try:
                        env = json.loads(line)
                        seq = int(env['seq'])
                        ts = int(env['ts'])
                        prev_hash = str(env['prev_hash'])
                        entry_hash = str(env['entry_hash'])
                        alg = str(env['alg'])
                        env_pqc = str(env.get('pqc_fp') or '')
                        recomputed = sha256(
                            f'{prev_hash}|{seq}|{ts}|{alg}|{env["nonce"]}|{env["ct"]}|{env["tag"]}'.encode('ascii')
                        ).hexdigest()
                        if prev_hash != expected_prev or not hmac.compare_digest(recomputed, entry_hash):
                            chain_ok = False
                            tampered_seqs.append(seq)
                        expected_prev = entry_hash
                        aad = f'{AUDIT_SCHEMA}|{seq}|{ts}|{prev_hash}'.encode('ascii')
                        raw = _decrypt_payload(master_key, env_pqc, alg, env['nonce'], env['ct'], env['tag'], aad)
                        body = json.loads(raw.decode('utf-8'))
                        body['entry_hash'] = entry_hash[:16]
                        body['suite'] = str(env.get('suite') or suite)
                        entries.append(body)
                    except Exception:
                        chain_ok = False
                        tampered_seqs.append(total)

        cat = (category or '').strip().lower()
        q = (search or '').strip().lower()
        filtered = []
        for item in reversed(entries):
            if cat and str(item.get('category', '')).lower() != cat:
                continue
            if q:
                hay = f"{item.get('category', '')} {item.get('action', '')} {item.get('actor', '')} {item.get('detail', '')}".lower()
                if q not in hay:
                    continue
            filtered.append(item)
            if len(filtered) >= min(max(1, int(limit or 120)), MAX_AUDIT_ENTRIES_RETURNED):
                break

        return {
            'encrypted': True,
            'suite': suite,
            'pqc_fp': pqc_fp,
            'chain_verified': chain_ok,
            'tampered_seqs': tampered_seqs,
            'total_entries': total,
            'entries': filtered,
            'log_file': str(log_file),
        }


# === Admin Passphrase Governance (PBKDF2-HMAC-SHA256 + Short-Lived In-Memory Session) ===
class AdminGovernor:
    def __init__(self, config_dir: Path):
        self.config_dir = Path(config_dir)
        self._lock = threading.Lock()
        self._unlocked_until = 0.0

    def _auth_path(self) -> Path:
        keys_dir = _check_safe_dir(self.config_dir / 'audit-keys')
        path = keys_dir / 'admin-auth.json'
        if path.is_symlink():
            raise ValueError('ไฟล์สิทธิ์ Admin ต้องไม่เป็น Symlink')
        return path

    def is_configured(self) -> bool:
        return self._auth_path().is_file()

    def is_unlocked(self) -> bool:
        with self._lock:
            return time.time() < self._unlocked_until

    def status(self) -> dict:
        with self._lock:
            remaining = max(0, int(self._unlocked_until - time.time()))
        return {
            'configured': self.is_configured(),
            'unlocked': remaining > 0,
            'remaining_sec': remaining,
        }

    def set_passphrase(self, new_passphrase: str, current_passphrase: str = '') -> dict:
        if not isinstance(new_passphrase, str) or len(new_passphrase) < 8 or len(new_passphrase) > 128:
            raise ValueError('รหัสผ่าน Admin ต้องมีความยาว 8 ถึง 128 ตัวอักษร')
        if self.is_configured():
            if not current_passphrase or not self._verify_raw(current_passphrase):
                record_activity(self.config_dir, 'admin', 'change_passphrase', status='denied', detail='Invalid current admin passphrase')
                raise ValueError('รหัสผ่าน Admin เดิมไม่ถูกต้อง')
        salt = secrets.token_bytes(16)
        digest = pbkdf2_hmac('sha256', new_passphrase.encode('utf-8'), salt, PBKDF2_ITERATIONS)
        payload = {
            'kdf': 'pbkdf2_hmac_sha256',
            'iterations': PBKDF2_ITERATIONS,
            'salt': base64.b64encode(salt).decode('ascii'),
            'hash': base64.b64encode(digest).decode('ascii'),
            'updated_at': int(time.time()),
        }
        path = self._auth_path()
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False, mode='w', encoding='utf-8') as tf:
            tmp = Path(tf.name)
            json.dump(payload, tf)
        try:
            os.replace(tmp, path)
            identity._harden(path)
        finally:
            tmp.unlink(missing_ok=True)
        with self._lock:
            self._unlocked_until = time.time() + ADMIN_SESSION_TTL_SEC
        record_activity(self.config_dir, 'admin', 'set_passphrase', actor='admin', status='ok', detail='Admin passphrase configured & session unlocked')
        return self.status()

    def _verify_raw(self, passphrase: str) -> bool:
        path = self._auth_path()
        if not path.is_file() or not isinstance(passphrase, str):
            return False
        data = json.loads(path.read_text(encoding='utf-8'))
        salt = base64.b64decode(data['salt'])
        expected = base64.b64decode(data['hash'])
        iters = int(data.get('iterations', PBKDF2_ITERATIONS))
        actual = pbkdf2_hmac('sha256', passphrase.encode('utf-8'), salt, iters)
        return hmac.compare_digest(expected, actual)

    def unlock(self, passphrase: str) -> dict:
        if not self.is_configured():
            raise ValueError('ยังไม่ได้ตั้งรหัสผ่าน Admin — ตั้งรหัสผ่าน Admin ก่อนเพื่อปลดล็อกสิทธิ์')
        if not self._verify_raw(passphrase):
            record_activity(self.config_dir, 'admin', 'unlock', actor='user', status='denied', detail='Invalid admin passphrase attempt')
            raise ValueError('รหัสผ่าน Admin ไม่ถูกต้อง')
        with self._lock:
            self._unlocked_until = time.time() + ADMIN_SESSION_TTL_SEC
        record_activity(self.config_dir, 'admin', 'unlock', actor='admin', status='ok', detail='Admin session unlocked (15m TTL)')
        return self.status()

    def lock(self) -> dict:
        with self._lock:
            self._unlocked_until = 0.0
        record_activity(self.config_dir, 'admin', 'lock', actor='admin', status='ok', detail='Admin session locked')
        return self.status()
