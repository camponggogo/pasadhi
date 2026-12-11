"""Local Docker VPS or Dockerless native Ollama runtime for published AI models."""
from contextlib import contextmanager
import hashlib
from http.client import HTTPConnection, HTTPResponse
from io import BytesIO
import json
import os
from pathlib import Path
import platform
import re
import shutil
import socket
import subprocess
import tarfile
import tempfile
from threading import Event, Thread
import time
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener
import zipfile

from . import shared_ai


IMAGE = 'docker.io/ollama/ollama:0.40.18@sha256:1cabd20e1762a7a8444bf4a7110b346d923cd77ab6c97c984434140638c913ec'
CATALOG = {
    'gemma3:270m': {'size': '292 MB', 'vision': False},
    'gemma3:1b': {'size': '806 MB', 'vision': False},
    'qwen3:0.6b': {'size': '523 MB', 'vision': False},
    'qwen3:1.7b': {'size': '1.4 GB', 'vision': False},
    'qwen3:4b': {'size': '2.5 GB', 'vision': False},
    'gemma3:4b': {'size': '3.4 GB', 'vision': True},
    'deepseek-r1:1.5b': {'size': '1.1 GB', 'vision': False},
    'deepseek-r1:8b': {'size': '5.2 GB', 'vision': False},
    'llama3.2:3b': {'size': '2.0 GB', 'vision': False},
    'phi4-mini:3.8b': {'size': '2.5 GB', 'vision': False},
    'mistral:7b': {'size': '4.4 GB', 'vision': False},
    'gpt-oss:20b': {'size': '14 GB', 'vision': False},
    # Thai LLM ecosystem (verified Ollama & Hugging Face GGUF tags)
    'openthai/openthai-1.5-7b:latest': {'label': 'OpenThaiGPT 1.5 (7B)', 'size': '7B parameters', 'vision': False, 'thai': True},
    'hf.co/openthaigpt/openthaigpt1.5-7b-instruct-GGUF:Q4_K_M': {'label': 'OpenThaiGPT 1.5 Instruct (GGUF)', 'size': '4.7 GB · 7B Q4_K_M', 'vision': False, 'thai': True},
    'scb10x/typhoon2.1-gemma3-4b:latest': {'label': 'Typhoon 2.1 Gemma3 (4B)', 'size': '4B parameters', 'vision': False, 'thai': True},
    'scb10x/llama3.1-typhoon2-8b-instruct:latest': {'label': 'Typhoon 2 Llama3.1 (8B)', 'size': '8B parameters', 'vision': False, 'thai': True},
    'hf.co/nectec/pathumma-thaillm-8b-think-3.0.0-GGUF:Q4_K_M': {'label': 'Pathumma-ThaiLLM 3.0 Think (8B)', 'size': '8B Q4_K_M', 'vision': False, 'thai': True},
    'hf.co/nectec/Pathumma-llm-text-1.0.0:Q4_K_M': {'label': 'Pathumma 1.0 Text (7B)', 'size': '7B Q4_K_M', 'vision': False, 'thai': True},
    'hf.co/mradermacher/ThaiLLM-8B-Instruct-GGUF:Q4_K_M': {'label': 'ThaiLLM 8B Instruct', 'size': '8B Q4_K_M', 'vision': False, 'thai': True},
    'hf.co/KBTG-Labs/THaLLE-0.1-7B-fa-GGUF:Q4_K_M': {'label': 'THaLLE 0.1 Finance (7B)', 'size': '7B Q4_K_M', 'vision': False, 'thai': True},
}
_HTTP = 'exec 3<>/dev/tcp/127.0.0.1/11434; cat >&3; cat <&3'
_ROUTES = {'/api/version', '/api/show', '/api/chat', '/api/pull'}
_OLLAMA_API = 'https://api.github.com/repos/ollama/ollama/releases/latest'
_OLLAMA_HOSTS = {'api.github.com', 'github.com', 'release-assets.githubusercontent.com', 'objects.githubusercontent.com'}


class _OllamaRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        url = urlsplit(newurl)
        if (url.scheme != 'https' or url.hostname not in _OLLAMA_HOSTS
                or url.username is not None or url.password is not None or url.port not in (None, 443)):
            raise ValueError('ปลายทางดาวน์โหลด Ollama ไม่ได้รับอนุญาต')
        return super().redirect_request(req, fp, code, msg, headers, newurl)


_OLLAMA_HTTP = build_opener(_OllamaRedirect())


def _is_docker_daemon_unavailable(error):
    text = str(error).lower()
    if 'ต้องใช้ docker socket บนเครื่องนี้' in text:
        return False
    markers = (
        'dockerdesktoplinuxengine',
        'npipe://',
        'docker.sock',
        'unix:///',
        'connect to the docker',
        'cannot connect to the docker',
        'failed to connect to the docker',
        'is the docker daemon running',
        'permission denied',
        'access is denied',
        'operation not permitted',
        'connection refused',
        'no such file or directory',
        'the system cannot find the file specified',
        'ติดตั้งและเปิด docker',
        'error during connect',
        'dial unix',
    )
    return any(marker in text for marker in markers)


def find_ollama_binary(directory=None):
    """Locate an installed or PASADHI-bundled native Ollama binary (no Docker needed)."""
    local_candidates = []
    if directory is not None:
        base = Path(directory) / 'ollama-runtime'
        local_candidates.extend((base / 'ollama.exe', base / 'bin' / 'ollama', base / 'ollama'))
    for path in local_candidates:
        try:
            if path.is_file() and not path.is_symlink():
                return str(path.resolve())
        except OSError:
            continue

    system_candidates = []
    which = shutil.which('ollama')
    if which:
        system_candidates.append(Path(which))
    if platform.system() == 'Windows':
        local_app = os.environ.get('LOCALAPPDATA', '')
        if local_app:
            system_candidates.extend((
                Path(local_app) / 'Programs' / 'Ollama' / 'ollama.exe',
                Path(local_app) / 'pasadhi-toolchains' / 'ollama' / 'ollama.exe',
            ))
        system_candidates.append(Path(r'C:\Program Files\Ollama\ollama.exe'))
    else:
        system_candidates.extend((
            Path.home() / '.local' / 'bin' / 'ollama',
            Path('/usr/bin/ollama'),
            Path('/usr/local/bin/ollama'),
            Path('/opt/homebrew/bin/ollama'),
        ))
    for path in system_candidates:
        try:
            resolved = path.resolve(strict=True)
            if resolved.is_file() and (platform.system() == 'Windows' or os.access(resolved, os.X_OK)):
                return str(resolved)
        except OSError:
            continue
    return None


def docker_ready():
    try:
        docker = _docker()
        docker('info', '--format', '{{.ServerVersion}}', timeout=4)
        return True
    except (OSError, RuntimeError, subprocess.SubprocessError):
        return False


def runtime_status(directory=None):
    has_docker = docker_ready()
    ollama_bin = find_ollama_binary(directory)
    if has_docker:
        mode = 'docker'
    elif ollama_bin:
        mode = 'native-ollama'
    else:
        mode = 'auto-provision'
    return {
        'mode': mode,
        'docker_ready': has_docker,
        'ollama_ready': bool(ollama_bin),
        'ollama_path': ollama_bin or '',
    }


def _ollama_asset_candidates():
    system = platform.system()
    arch = {'x86_64': 'amd64', 'amd64': 'amd64', 'aarch64': 'arm64', 'arm64': 'arm64'}.get(platform.machine().lower())
    if not arch:
        return ()
    if system == 'Windows':
        return (f'ollama-windows-{arch}.zip',)
    if system == 'Darwin':
        return ('ollama-darwin.tgz',)
    if system == 'Linux':
        # Prefer .tgz (extractable via Python stdlib without external zstd), fall back to .tar.zst.
        return (f'ollama-linux-{arch}.tgz', f'ollama-linux-{arch}.tar.zst')
    return ()


def _ollama_asset_name():
    candidates = _ollama_asset_candidates()
    return candidates[0] if candidates else None


def _safe_extract_zip(archive_path, target_dir):
    target_root = target_dir.resolve()
    with zipfile.ZipFile(archive_path) as zf:
        for info in zf.infolist():
            name = info.filename.replace('\\', '/')
            if not name or name.startswith('/') or '..' in Path(name).parts:
                raise ValueError('โครงสร้างไฟล์ ZIP ของ Ollama ไม่ปลอดภัย')
            dest = (target_root / name).resolve()
            if not dest.is_relative_to(target_root):
                raise ValueError('โครงสร้างไฟล์ ZIP ของ Ollama ไม่ปลอดภัย')
            if info.is_dir():
                dest.mkdir(parents=True, exist_ok=True)
            else:
                dest.parent.mkdir(parents=True, exist_ok=True)
                with zf.open(info) as src, dest.open('wb') as dst:
                    shutil.copyfileobj(src, dst)


def provision_native_ollama(directory, status):
    """Download & SHA-256 verify the official portable Ollama runtime into <config_dir>/ollama-runtime."""
    existing = find_ollama_binary(directory)
    if existing:
        return existing
    candidates = _ollama_asset_candidates()
    if not candidates:
        raise RuntimeError('ยังไม่รองรับการติดตั้ง Ollama อัตโนมัติบนสถาปัตยกรรมนี้ กรุณาติดตั้งจาก https://ollama.com')
    status('Docker ไม่พร้อมใช้งานหรือไม่มีสิทธิ์เข้าถึง socket — กำลังเตรียม Ollama Runtime บนเครื่องโดยไม่ต้องใช้ Docker…')
    req = Request(_OLLAMA_API, headers={'User-Agent': 'PASADHI Work', 'Accept': 'application/vnd.github+json'})
    with _OLLAMA_HTTP.open(req, timeout=20) as resp:
        release = json.loads(resp.read(2 * 1024**2))
    assets = {a.get('name'): a for a in release.get('assets', []) if isinstance(a, dict)}
    asset_name = next((name for name in candidates if name in assets), None)
    row = assets.get(asset_name) if asset_name else None
    if not row or not isinstance(row.get('browser_download_url'), str):
        raise RuntimeError(f'ไม่พบไฟล์ {", ".join(candidates)} บน GitHub Releases ของ Ollama')
    url = row['browser_download_url']
    expected_sha = ''
    digest_field = row.get('digest')
    if isinstance(digest_field, str) and re.fullmatch(r'sha256:[a-f0-9]{64}', digest_field):
        expected_sha = digest_field[7:]

    target_dir = Path(directory) / 'ollama-runtime'
    target_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='pasadhi-ollama-dl-') as tmp:
        archive = Path(tmp) / asset_name
        hasher = hashlib.sha256()
        dl_req = Request(url, headers={'User-Agent': 'PASADHI Work'})
        total_mb = round((row.get('size') or 0) / (1024 * 1024))
        downloaded = 0
        last_report = 0.0
        with _OLLAMA_HTTP.open(dl_req, timeout=60) as resp, archive.open('wb') as out:
            while chunk := resp.read(512 * 1024):
                out.write(chunk)
                hasher.update(chunk)
                downloaded += len(chunk)
                now = time.monotonic()
                if now - last_report >= 2.0:
                    last_report = now
                    got_mb = downloaded // (1024 * 1024)
                    status(f'กำลังดาวน์โหลด Ollama Runtime… {got_mb}/{total_mb or "?"} MB')
        if expected_sha and hasher.hexdigest() != expected_sha:
            raise RuntimeError('SHA-256 ของ Ollama Runtime ไม่ตรงกับ GitHub Releases')

        status('กำลังแตกไฟล์ Ollama Runtime (ไม่ต้องใช้สิทธิ์ Admin หรือ Docker)…')
        staging = Path(tmp) / 'extract'
        staging.mkdir()
        if asset_name.endswith('.zip'):
            _safe_extract_zip(archive, staging)
        elif asset_name.endswith('.tgz'):
            with tarfile.open(archive, 'r:gz') as tf:
                tf.extractall(staging, filter='data')
        elif asset_name.endswith('.tar.zst'):
            tar_exe = shutil.which('tar')
            if not tar_exe:
                raise RuntimeError('ต้องมีคำสั่ง tar (รองรับ zstd) หรือติดตั้ง Ollama ด้วยคำสั่ง curl -fsSL https://ollama.com/install.sh | sh')
            res = subprocess.run([tar_exe, '--zstd', '-xf', str(archive), '-C', str(staging)],
                                 capture_output=True, text=True, timeout=180)
            if res.returncode != 0:
                raise RuntimeError('แตกไฟล์ tar.zst ไม่สำเร็จ กรุณาติดตั้ง Ollama ด้วยคำสั่ง: curl -fsSL https://ollama.com/install.sh | sh')
        # Move extracted runtime into place cleanly.
        if target_dir.exists():
            shutil.rmtree(target_dir, ignore_errors=True)
        shutil.move(str(staging), str(target_dir))

    binary = find_ollama_binary(directory)
    if not binary:
        raise RuntimeError('ติดตั้ง Ollama Runtime ไม่พบไฟล์ executable หลังแตกไฟล์')
    if platform.system() != 'Windows':
        try:
            os.chmod(binary, 0o755)
        except OSError:
            pass
    status('พร้อมใช้งาน Ollama Runtime บนเครื่องแล้ว (ไม่ต้องใช้ Docker)')
    return binary


def installed_catalog_models(directory):
    """Detect CATALOG models whose manifests and GGUF/weight blobs already exist in <directory>/vps-models."""
    store = Path(directory) / 'vps-models'
    manifests = store / 'manifests'
    blobs = store / 'blobs'
    if not manifests.is_dir():
        return []
    found = set()
    for path in manifests.glob('*/*/*/*'):
        if not path.is_file():
            continue
        try:
            registry, namespace, model, tag = path.relative_to(manifests).parts
            with path.open('rb') as handle:
                raw = handle.read(8 * 1024 * 1024 + 1)
            if len(raw) > 8 * 1024 * 1024:
                continue
            manifest = json.loads(raw)
            weights = [
                layer['digest'] for layer in manifest.get('layers', [])
                if isinstance(layer, dict)
                and layer.get('mediaType') in ('application/vnd.ollama.image.model', 'application/vnd.ollama.image.tensor')
            ]
        except (OSError, ValueError, KeyError, TypeError):
            continue
        if not weights or not all(
            isinstance(digest, str)
            and re.fullmatch(r'sha256:[a-f0-9]{64}', digest)
            and (blobs / digest.replace(':', '-', 1)).is_file()
            for digest in weights
        ):
            continue
        if registry == 'registry.ollama.ai':
            candidate = f'{model}:{tag}' if namespace == 'library' else f'{namespace}/{model}:{tag}'
        else:
            candidate = f'{registry}/{namespace}/{model}:{tag}'
        if candidate in CATALOG:
            found.add(candidate)
        else:
            # Handle case-insensitive HuggingFace repo paths (e.g. Pathumma-llm-text-1.0.0)
            low = candidate.casefold()
            for cat_id in CATALOG:
                if cat_id.casefold() == low:
                    found.add(cat_id)
                    break
    return sorted(found, key=lambda name: (name.casefold(), name))


def _stream_native_pull(port, payload, status, timeout):
    """Stream Ollama /api/pull NDJSON progress so large models stay alive and report real progress."""
    tag = str(payload.get('model') or '')
    body_bytes = json.dumps({**payload, 'stream': True}).encode('utf-8')
    conn = HTTPConnection('127.0.0.1', port, timeout=min(120, timeout))
    deadline = time.monotonic() + timeout
    last_emit = 0.0
    try:
        conn.request('POST', '/api/pull', body=body_bytes,
                     headers={'Host': f'127.0.0.1:{port}', 'Content-Type': 'application/json'})
        resp = conn.getresponse()
        if resp.status != 200:
            err_body = resp.read(2048).decode('utf-8', 'replace')
            raise RuntimeError(f'Local Ollama HTTP {resp.status}: {err_body}')
        saw_success = False
        while True:
            if time.monotonic() > deadline:
                raise TimeoutError(f'หมดเวลาดาวน์โหลดโมเดล {tag}')
            line = resp.readline(65536)
            if not line:
                break
            text = line.decode('utf-8', 'replace').strip()
            if not text:
                continue
            try:
                ev = json.loads(text)
            except json.JSONDecodeError:
                continue
            if ev.get('error'):
                raise RuntimeError(f'ติดตั้ง {tag} ไม่สำเร็จ: {ev["error"]}')
            ev_status = str(ev.get('status') or '')
            if ev_status == 'success':
                saw_success = True
            now = time.monotonic()
            if now - last_emit >= 0.8 or saw_success:
                last_emit = now
                total = ev.get('total') or 0
                completed = ev.get('completed') or 0
                if isinstance(total, (int, float)) and total > 0 and isinstance(completed, (int, float)):
                    pct = min(100, int(completed * 100 / total))
                    done_mb = int(completed // (1024 * 1024))
                    total_mb = max(1, int(total // (1024 * 1024)))
                    status(f'กำลังดาวน์โหลด {tag}… {pct}% ({done_mb}/{total_mb} MB)')
                elif ev_status:
                    status(f'{tag}: {ev_status}')
        if not saw_success:
            raise RuntimeError(f'การดาวน์โหลด {tag} ขาดตอนก่อนเสร็จสมบูรณ์')
        return b'{"status":"success"}'
    finally:
        conn.close()


@contextmanager
def _native_ollama_runtime(directory, status, *, install=False):
    """Run an isolated loopback-only native Ollama server under PASADHI share policy (zero Docker)."""
    policy = shared_ai.share_policy(directory)
    cpu, memory = policy
    binary = find_ollama_binary(directory)
    if not binary:
        if install:
            binary = provision_native_ollama(directory, status)
        else:
            raise RuntimeError('ยังไม่พบ Ollama Runtime บนเครื่อง — กด Install โมเดลเพื่อให้ PASADHI ติดตั้งให้อัตโนมัติ (ไม่ต้องใช้ Docker)')

    models_dir = Path(directory) / 'vps-models'
    models_dir.mkdir(parents=True, exist_ok=True)
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.bind(('127.0.0.1', 0))
        port = probe.getsockname()[1]

    threads = max(1, int((os.cpu_count() or 2) * cpu / 100))
    env = {
        **os.environ,
        'OLLAMA_HOST': f'127.0.0.1:{port}',
        'OLLAMA_MODELS': str(models_dir.resolve()),
        'OLLAMA_NO_CLOUD': '1',
        'OLLAMA_NUM_PARALLEL': '1',
        'OLLAMA_NUM_THREADS': str(threads),
    }
    status(f'กำลังเปิด Ollama Runtime (CPU {cpu}% · {threads} เธรด · RAM จำกัด {memory / 1024**3:.1f} GiB · 127.0.0.1)…')
    process = subprocess.Popen(
        [binary, 'serve'],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        env=env,
        creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0),
    )
    job_handle = None
    if platform.system() == 'Windows':
        try:
            job_handle = shared_ai.attach_process_job(process._handle, cpu, memory)
        except Exception:
            job_handle = None
    stop = Event()
    revoked = Event()

    def terminate():
        nonlocal job_handle
        if job_handle is not None:
            try:
                import _winapi
                _winapi.CloseHandle(job_handle)
            except Exception:
                pass
            job_handle = None
        if process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=4)
            except subprocess.TimeoutExpired:
                process.kill()

    def monitor():
        while not stop.wait(0.5):
            try:
                if shared_ai.share_policy(directory) == policy:
                    continue
            except (OSError, ValueError, TypeError):
                pass
            revoked.set()
            terminate()
            return

    def request(endpoint, payload=None, timeout=180, limit=32 * 1024**2, memory_only=False):
        if revoked.is_set():
            raise PermissionError('Share Resource ถูกพักหรือมีการเปลี่ยนโควตา')
        if endpoint not in _ROUTES or (endpoint == '/api/pull' and not install):
            raise ValueError('VPS API operation is not enabled')
        if endpoint == '/api/pull' and isinstance(payload, dict):
            return _stream_native_pull(port, payload, status, timeout)
        data = b'' if payload is None else json.dumps(payload).encode('utf-8')
        method = 'GET' if payload is None else 'POST'
        conn = HTTPConnection('127.0.0.1', port, timeout=timeout)
        try:
            conn.request(method, endpoint, body=data or None,
                         headers={'Host': f'127.0.0.1:{port}', 'Content-Type': 'application/json'})
            resp = conn.getresponse()
            body = resp.read(limit + 1)
            if resp.status != 200:
                if memory_only:
                    raise RuntimeError(f'Local Ollama HTTP {resp.status}')
                raise RuntimeError(f'Local Ollama HTTP {resp.status}: {body[:500].decode("utf-8", "replace")}')
        finally:
            conn.close()
        if len(body) > limit:
            raise RuntimeError('ผลตอบกลับ Ollama มีขนาดเกินกำหนด')
        return body

    watcher = Thread(target=monitor, daemon=True)
    watcher.start()
    try:
        for _ in range(40):
            if process.poll() is not None:
                raise RuntimeError('Ollama Runtime หยุดทำงานระหว่างเริ่มต้น')
            try:
                request('/api/version', timeout=2, limit=8192)
                break
            except (OSError, RuntimeError):
                if revoked.is_set():
                    raise PermissionError('Share Resource ถูกพักหรือมีการเปลี่ยนโควตา')
                time.sleep(0.3)
        else:
            raise RuntimeError('Ollama Runtime บนเครื่องยังไม่พร้อมทำงาน')
        yield request
        if revoked.is_set():
            raise PermissionError('Share Resource ถูกพักหรือมีการเปลี่ยนโควตา')
    finally:
        stop.set()
        terminate()
        watcher.join(6)


def published_model(tag):
    if not isinstance(tag, str) or tag not in CATALOG:
        raise ValueError('เลือกโมเดลจากแค็ตตาล็อก Pasadhi VPS')
    return tag


def _memory_command(args, env, data, timeout, limit):
    # Private chat must not put its HTTP response in a plaintext temporary file.
    with subprocess.Popen(args, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          stderr=subprocess.DEVNULL, env=env,
                          creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0)) as process:
        def send():
            try:
                with process.stdin:
                    process.stdin.write(data or b'')
            except BrokenPipeError:
                pass

        result = []
        writer = Thread(target=send)
        reader = Thread(target=lambda: result.append(process.stdout.read(limit + 1)))
        writer.start()
        reader.start()
        try:
            reader.join(timeout)
            if reader.is_alive():
                raise subprocess.TimeoutExpired(args, timeout)
            if not result or len(result[0]) > limit:
                raise ValueError('ผลตอบกลับจาก VPS มีขนาดเกินกำหนด')
            if process.wait(timeout=5):
                raise RuntimeError('Isolated VPS request failed')
            return result[0]
        finally:
            if process.poll() is None:
                process.kill()
            writer.join()
            reader.join()


def _command(args, *, env=None, data=None, timeout=15, limit=32768, memory_only=False):
    if memory_only:
        return _memory_command(args, env, data, timeout, limit)
    with tempfile.TemporaryFile() as output:
        process = subprocess.run(args, input=data, stdout=output, stderr=subprocess.PIPE,
                                 env=env, timeout=timeout,
                                 creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        if process.returncode:
            message = process.stderr.decode('utf-8', 'replace').strip()[-600:]
            raise RuntimeError(message or 'คำสั่ง Docker ไม่สำเร็จ')
        output.seek(0)
        result = output.read(limit + 1)
    if len(result) > limit:
        raise RuntimeError('ผลตอบกลับจาก VPS มีขนาดเกินกำหนด')
    return result


def _docker():
    binary = shutil.which('docker')
    if not binary:
        raise RuntimeError('ติดตั้งและเปิด Docker Engine หรือ Docker Desktop สำหรับ Pasadhi VPS')
    env = {key: value for key, value in os.environ.items()
           if key not in {'DOCKER_HOST', 'DOCKER_CONTEXT', 'DOCKER_TLS', 'DOCKER_TLS_VERIFY', 'DOCKER_CERT_PATH'}}
    host = _command([binary, 'context', 'inspect', '--format', '{{.Endpoints.docker.Host}}'],
                    env=env).decode().strip()
    if not (re.fullmatch(r'unix:///[^\r\n]+', host)
            or re.fullmatch(r'npipe:////\./pipe/[A-Za-z0-9_.-]+', host)):
        raise RuntimeError('Pasadhi VPS ต้องใช้ Docker socket บนเครื่องนี้')

    def run(*args, **kwargs):
        return _command([binary, '--host', host, *args], env=env, **kwargs)

    return run


class _ResponseSocket:
    def __init__(self, data):
        self.buffer = BytesIO(data)

    def makefile(self, *_args):
        return self.buffer


@contextmanager
def runtime(directory, status, *, install=False):
    if shared_ai.psutil is None:
        raise RuntimeError('ต้องติดตั้ง psutil เพื่อกำหนดโควตา VPS')
    policy = shared_ai.share_policy(directory)
    cpu, memory = policy
    if memory < 256 * 1024**2:
        raise ValueError('โควตา RAM สำหรับ VPS ต้องไม่น้อยกว่า 256 MiB')
    name = 'pasadhi-work-' + hashlib.sha256(str(directory.resolve()).encode()).hexdigest()[:12]
    docker = None
    container = None
    try:
        docker = _docker()
        status('กำลังเตรียม Pasadhi VPS · Docker')
        container = docker(
            'run', '--detach', '--rm', '--name', name,
            '--pull', 'missing' if install else 'never',
            '--network', 'bridge' if install else 'none',
            '--security-opt', 'no-new-privileges', '--cap-drop', 'ALL', '--read-only',
            '--pids-limit', '256', '--tmpfs', '/tmp:rw,nosuid,nodev,size=512m',
            '--cpus', str(max(.01, (os.cpu_count() or 1) * cpu / 100)),
            '--memory', str(memory), '--memory-swap', str(memory),
            '--log-driver', 'none',
            '--mount', f'type=volume,src={name}-models,dst=/models',
            '-e', 'HOME=/tmp', '-e', 'OLLAMA_MODELS=/models',
            '-e', 'OLLAMA_HOST=127.0.0.1:11434', '-e', 'OLLAMA_NO_CLOUD=1',
            '-e', 'OLLAMA_NUM_PARALLEL=1', IMAGE, 'serve',
            timeout=600 if install else 25,
        ).decode().strip()
    except (OSError, RuntimeError, subprocess.SubprocessError) as error:
        if not _is_docker_daemon_unavailable(error):
            raise
        # Docker Desktop / Engine is not running — seamlessly fall back to native loopback Ollama.
        with _native_ollama_runtime(directory, status, install=install) as native_request:
            yield native_request
        return
    if not re.fullmatch(r'[a-f0-9]{64}', container):
        raise RuntimeError('Docker ไม่ได้ส่งรหัสคอนเทนเนอร์ที่ถูกต้อง')
    stop = Event()
    revoked = Event()

    def remove():
        try:
            docker('rm', '--force', container, timeout=15)
        except (OSError, RuntimeError, subprocess.SubprocessError):
            pass

    def monitor():
        while not stop.wait(.4):
            try:
                if shared_ai.share_policy(directory) == policy:
                    continue
            except (OSError, ValueError, TypeError):
                pass
            revoked.set()
            remove()
            return

    def request(endpoint, payload=None, timeout=180, limit=32 * 1024**2, memory_only=False):
        if revoked.is_set():
            raise PermissionError('Share Resource ถูกพักหรือมีการเปลี่ยนโควตา')
        if endpoint not in _ROUTES or (endpoint == '/api/pull' and not install):
            raise ValueError('VPS API operation is not enabled')
        data = b'' if payload is None else json.dumps(payload).encode()
        method = 'GET' if payload is None else 'POST'
        headers = (f'{method} {endpoint} HTTP/1.1\r\nHost: 127.0.0.1:11434\r\n'
                   f'Content-Type: application/json\r\nContent-Length: {len(data)}\r\n'
                   'Connection: close\r\n\r\n').encode('ascii')
        raw = docker('exec', '-i', container, '/bin/bash', '-ec', _HTTP, data=headers + data,
                     timeout=timeout, limit=limit + 65536, **({'memory_only': True} if memory_only else {}))
        with HTTPResponse(_ResponseSocket(raw)) as response:
            response.begin()
            body = response.read(limit + 1)
            if response.status != 200 and memory_only:
                raise RuntimeError(f'Isolated VPS HTTP {response.status}')
            if response.status != 200:
                raise RuntimeError(f'VPS Ollama HTTP {response.status}: {body[:500].decode("utf-8", "replace")}')
        if len(body) > limit:
            raise RuntimeError('ผลตอบกลับ Ollama มีขนาดเกินกำหนด')
        return body

    watcher = Thread(target=monitor, daemon=True)
    watcher.start()
    try:
        for _ in range(25):
            try:
                request('/api/version', timeout=3, limit=8192)
                break
            except (OSError, RuntimeError, subprocess.SubprocessError):
                if revoked.is_set():
                    raise PermissionError('Share Resource ถูกพักหรือมีการเปลี่ยนโควตา')
                time.sleep(.3)
        else:
            raise RuntimeError('Ollama ใน Pasadhi VPS ยังไม่พร้อมทำงาน')
        yield request
        if revoked.is_set():
            raise PermissionError('Share Resource ถูกพักหรือมีการเปลี่ยนโควตา')
    finally:
        stop.set()
        remove()
        watcher.join(16)


def verify_local(request, tag):
    data = json.loads(request('/api/show', {'model': published_model(tag)}, timeout=20))
    if data.get('remote_model') or data.get('remote_host'):
        raise ValueError('ไม่อนุญาตโมเดลที่เรียกทรัพยากรจาก cloud')


def install_model(directory, tag, status):
    tag = published_model(tag)
    with runtime(directory, status, install=True) as request:
        status(f'กำลังติดตั้ง {tag} ลงใน Pasadhi VPS')
        result = json.loads(request('/api/pull', {'model': tag, 'stream': False},
                                    timeout=3600, limit=128 * 1024))
        if result.get('status') != 'success':
            raise RuntimeError(f'Ollama ยังติดตั้งโมเดล {tag} ไม่สำเร็จ')
        verify_local(request, tag)
