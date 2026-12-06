"""Local Docker VPS for published Ollama models."""
from contextlib import contextmanager
import hashlib
from http.client import HTTPResponse
from io import BytesIO
import json
import os
import re
import shutil
import subprocess
import tempfile
from threading import Event, Thread
import time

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
    docker = _docker()
    name = 'pasadhi-work-' + hashlib.sha256(str(directory.resolve()).encode()).hexdigest()[:12]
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
                                    timeout=1800, limit=128 * 1024))
        if result.get('status') != 'success':
            raise RuntimeError('Ollama ยังติดตั้งโมเดลไม่สำเร็จ')
        verify_local(request, tag)
