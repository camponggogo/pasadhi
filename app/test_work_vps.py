import json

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
