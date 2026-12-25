import json
from pathlib import Path

import pytest

from pasadhi.app import work_vps


def test_docker_endpoint_must_be_local(monkeypatch):
    monkeypatch.setattr(work_vps.shutil, 'which', lambda _: 'docker')
    monkeypatch.setenv('DOCKER_HOST', 'tcp://remote.invalid:2375')
    seen = []

    def command(args, *, env):
        seen.append(args)
        assert 'DOCKER_HOST' not in env
        return b'tcp://remote.invalid:2375'

    monkeypatch.setattr(work_vps, '_command', command)
    with pytest.raises(RuntimeError):
        work_vps._docker()
    assert seen == [['docker', 'context', 'inspect', '--format', '{{.Endpoints.docker.Host}}']]


def test_models_install_in_volume_and_chat_is_offline(monkeypatch, tmp_path):
    calls = []

    def docker(*args, **kwargs):
        calls.append((args, kwargs))
        if args[0] == 'run':
            return b'a' * 64
        if args[0] == 'rm':
            return b''
        assert args[:3] == ('exec', '-i', 'a' * 64)
        headers, body = kwargs['data'].split(b'\r\n\r\n', 1)
        if b'/api/pull' in headers:
            assert json.loads(body) == {'model': 'gemma3:270m', 'stream': False}
            reply = b'{"status":"success"}'
        else:
            reply = b'{}'
        return b'HTTP/1.1 200 OK\r\nContent-Length: ' + str(len(reply)).encode() + b'\r\n\r\n' + reply

    monkeypatch.setattr(work_vps, '_docker', lambda: docker)
    monkeypatch.setattr(work_vps.shared_ai, 'psutil', object())
    monkeypatch.setattr(work_vps.shared_ai, 'share_policy', lambda _: (20, 1024**3))
    with pytest.raises(ValueError):
        work_vps.install_model(tmp_path, 'unlisted:cloud', str)
    assert not calls
    work_vps.install_model(tmp_path, 'gemma3:270m', str)
    with work_vps.runtime(tmp_path, str) as request:
        work_vps.verify_local(request, 'gemma3:270m')
        with pytest.raises(ValueError):
            request('/api/pull', {'model': 'gemma3:270m'})

    commands = [args for args, _ in calls if args[0] == 'run']
    assert [command[command.index('--network') + 1] for command in commands] == ['bridge', 'none']
    for command in commands:
        assert '--publish' not in command and '--privileged' not in command
        assert command[command.index('--memory') + 1] == str(1024**3)
        assert 'OLLAMA_NO_CLOUD=1' in command and 'OLLAMA_HOST=127.0.0.1:11434' in command
    assert len([args for args, _ in calls if args[0] == 'rm']) == 2


def test_thai_llm_catalog_models_are_allowlisted():
    expected = (
        'openthai/openthai-1.5-7b:latest',
        'hf.co/openthaigpt/openthaigpt1.5-7b-instruct-GGUF:Q4_K_M',
        'scb10x/typhoon2.1-gemma3-4b:latest',
        'scb10x/llama3.1-typhoon2-8b-instruct:latest',
        'hf.co/nectec/pathumma-thaillm-8b-think-3.0.0-GGUF:Q4_K_M',
        'hf.co/nectec/Pathumma-llm-text-1.0.0:Q4_K_M',
        'hf.co/mradermacher/ThaiLLM-8B-Instruct-GGUF:Q4_K_M',
        'hf.co/KBTG-Labs/THaLLE-0.1-7B-fa-GGUF:Q4_K_M',
    )
    for tag in expected:
        assert work_vps.published_model(tag) == tag
        assert work_vps.CATALOG[tag]['thai'] is True
        assert work_vps.CATALOG[tag]['label']


def test_docker_npipe_unavailable_falls_back_to_native_ollama(monkeypatch, tmp_path):
    from contextlib import contextmanager

    def broken_docker():
        def run(*args, **kwargs):
            raise RuntimeError(
                'failed to connect to the docker API at npipe:////./pipe/dockerDesktopLinuxEngine; '
                'open //./pipe/dockerDesktopLinuxEngine: The system cannot find the file specified.'
            )
        return run

    pulled = []

    @contextmanager
    def fake_native_runtime(directory, status, *, install=False):
        assert install is True

        def fake_request(endpoint, payload=None, **kwargs):
            if endpoint == '/api/pull':
                pulled.append(payload['model'])
                return b'{"status":"success"}'
            if endpoint == '/api/show':
                return b'{}'
            return b'{"version":"0.40.21"}'

        yield fake_request

    monkeypatch.setattr(work_vps, '_docker', broken_docker)
    monkeypatch.setattr(work_vps, '_native_ollama_runtime', fake_native_runtime)
    monkeypatch.setattr(work_vps.shared_ai, 'psutil', object())
    monkeypatch.setattr(work_vps.shared_ai, 'share_policy', lambda _: (25, 2 * 1024**3))

    work_vps.install_model(tmp_path, 'scb10x/typhoon2.1-gemma3-4b:latest', lambda _: None)
    assert pulled == ['scb10x/typhoon2.1-gemma3-4b:latest']


def test_ollama_zip_extract_blocks_path_traversal(tmp_path):
    import zipfile

    bad_zip = tmp_path / 'evil.zip'
    with zipfile.ZipFile(bad_zip, 'w') as zf:
        zf.writestr('../escape.exe', b'MZ')
    with pytest.raises(ValueError, match='ไม่ปลอดภัย'):
        work_vps._safe_extract_zip(bad_zip, tmp_path / 'out')


@pytest.mark.parametrize('docker_error', [
    'permission denied while trying to connect to the docker API at unix:///var/run/docker.sock',
    'Got permission denied while trying to connect to the Docker daemon socket at unix:///var/run/docker.sock: dial unix /var/run/docker.sock: connect: permission denied',
    'Cannot connect to the Docker daemon at unix:///Users/demo/.docker/run/docker.sock. Is the docker daemon running?',
    'open //./pipe/dockerDesktopLinuxEngine: Access is denied.',
])
def test_docker_socket_permission_denied_falls_back_to_native_ollama_all_os(monkeypatch, tmp_path, docker_error):
    from contextlib import contextmanager

    def denied_docker():
        def run(*args, **kwargs):
            raise RuntimeError(docker_error)
        return run

    pulled = []

    @contextmanager
    def fake_native_runtime(directory, status, *, install=False):
        def fake_request(endpoint, payload=None, **kwargs):
            if endpoint == '/api/pull':
                pulled.append(payload['model'])
                return b'{"status":"success"}'
            if endpoint == '/api/show':
                return b'{}'
            return b'{"version":"0.40.21"}'

        yield fake_request

    monkeypatch.setattr(work_vps, '_docker', denied_docker)
    monkeypatch.setattr(work_vps, '_native_ollama_runtime', fake_native_runtime)
    monkeypatch.setattr(work_vps.shared_ai, 'psutil', object())
    monkeypatch.setattr(work_vps.shared_ai, 'share_policy', lambda _: (25, 2 * 1024**3))

    work_vps.install_model(tmp_path, 'gemma3:270m', lambda _: None)
    assert pulled == ['gemma3:270m']
    # Security check: remote non-local Docker endpoint must NOT fall back silently.
    assert work_vps._is_docker_daemon_unavailable(RuntimeError('Pasadhi VPS ต้องใช้ Docker socket บนเครื่องนี้')) is False


def test_pasadhi_v1_is_always_first_in_pqc_catalog():
    from pasadhi.app import work_model_catalog

    bundle = work_model_catalog.load_verified_catalog()
    assert bundle['meta']['pqc_verified'] is True
    assert bundle['meta']['count'] == 60
    assert list(bundle['models'].keys())[0] == 'pasadhi/pasadhi-v1'
    assert list(work_vps.CATALOG.keys())[0] == 'pasadhi/pasadhi-v1'
    assert work_vps.published_model('pasadhi/pasadhi-v1') == 'pasadhi/pasadhi-v1'
    assert work_vps.published_model('pasadhi/pasadhi-v1:latest') == 'pasadhi/pasadhi-v1'


def test_installed_models_pin_pasadhi_v1_first(tmp_path, monkeypatch):
    import hashlib
    from pasadhi.app import shared_ai

    digest = 'sha256:' + hashlib.sha256(b'weights').hexdigest()

    def _seed_store(store):
        blobs = store / 'blobs'
        blobs.mkdir(parents=True, exist_ok=True)
        (blobs / digest.replace(':', '-', 1)).write_bytes(b'weights')
        payload = json.dumps({
            'layers': [{'mediaType': 'application/vnd.ollama.image.model', 'digest': digest}],
        })
        for rel in (
            ('registry.ollama.ai', 'library', 'gemma3', '270m'),
            ('registry.ollama.ai', 'pasadhi', 'pasadhi-v1', 'latest'),
        ):
            man = store / 'manifests' / Path(*rel)
            man.parent.mkdir(parents=True, exist_ok=True)
            man.write_text(payload, encoding='utf-8')

    _seed_store(tmp_path / 'vps-models')
    assert work_vps.installed_catalog_models(tmp_path)[0] == 'pasadhi/pasadhi-v1'

    ollama_store = tmp_path / 'ollama-models'
    _seed_store(ollama_store)
    monkeypatch.setenv('OLLAMA_MODELS', str(ollama_store))
    assert shared_ai.installed_ollama_models()[0] == 'pasadhi/pasadhi-v1:latest'
