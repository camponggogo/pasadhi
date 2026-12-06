"""Regressions for edit approval and the local model/media interfaces."""
import json
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from pasadhi.app import shared_ai, work_agent, work_media, work_presets


def test_shared_ai_reads_resource_policy(tmp_path, monkeypatch):
    monkeypatch.setattr(shared_ai.psutil, 'virtual_memory',
                        lambda: type('Memory', (), {'total': 10 * 1024**3})())
    config = tmp_path / 'config.json'
    config.write_text('{"share":{"cpu_pct":30,"ram_pct":25}}', encoding='utf-8')
    assert shared_ai.share_policy(tmp_path) == (30, 5 * 1024**3 // 2)
    for settings in ('{"paused":true}', '{"cpu_pct":0}', '{"ram_pct":0}'):
        config.write_text('{"share":' + settings + '}', encoding='utf-8')
        with pytest.raises(PermissionError):
            shared_ai.share_policy(tmp_path)


@pytest.mark.parametrize('preset,extension,output_node', [
    (work_presets.IMAGE, '.png', 'SaveImage'),
    (work_presets.VIDEO, '.mp4', 'SaveVideo'),
])
def test_builtin_presets_detect_local_weights_and_save_media(preset, extension, output_node):
    graph = work_presets.workflow(preset)
    assert work_presets.EXTENSIONS[preset] == extension
    assert list(graph.values())[-1]['class_type'] == output_node
    metadata = {}
    for node in graph.values():
        inputs = {key: [[value]] for key, value in node['inputs'].items()
                  if key in ('ckpt_name', 'unet_name', 'clip_name', 'vae_name')}
        metadata[node['class_type']] = {'input': {'required': inputs}}
    assert work_presets.missing_requirements(graph, metadata) == []
    metadata.pop(output_node)
    assert work_presets.missing_requirements(graph, metadata) == [f'node {output_node}']


def test_agent_requires_review_and_sends_tool_result(tmp_path, monkeypatch):
    path = tmp_path / 'demo.py'
    path.write_bytes(b'old\r\n')
    write = {'function': {'name': 'write_file', 'arguments': {'path': 'demo.py', 'content': 'new\r\n'}}}
    chat_calls = []

    def local(port, endpoint, payload, **options):
        if endpoint == '/api/show':
            return json.dumps({'capabilities': ['tools']}).encode()
        chat_calls.append(payload['messages'].copy())
        messages = payload['messages']
        message = {'role': 'assistant', 'content': 'Done'} if messages[-1]['role'] == 'tool' else {
            'role': 'assistant', 'content': '', 'tool_calls': [write]}
        return json.dumps({'message': message}).encode()

    monkeypatch.setattr(work_agent, 'local_request', local)
    for approved in (False, True):
        def review(name, diff):
            assert name == 'demo.py' and '-old' in diff and '+new' in diff
            return approved

        assert work_agent.chat('edit file', 'model', tmp_path, review) == 'Done'
        assert path.read_bytes() == (b'new\r\n' if approved else b'old\r\n')
        expected = 'Saved demo.py' if approved else 'The user declined this edit.'
        assert chat_calls[-1][-1]['content'] == expected


def test_workspace_protects_other_paths_and_concurrent_edits(tmp_path):
    for path in ('../outside', '.git/config', '.env', 'service.env', 'test:stream'):
        with pytest.raises(ValueError):
            work_agent.workspace_file(tmp_path, path)
    file = tmp_path / 'note.txt'
    file.write_text('initial', encoding='utf-8')

    def review(*args):
        file.write_text('modified concurrently', encoding='utf-8')
        return True

    with pytest.raises(RuntimeError, match='changed'):
        work_agent.edit_file(tmp_path, 'note.txt', 'replacement', review)
    assert file.read_text(encoding='utf-8') == 'modified concurrently'


def test_remote_model_is_rejected_before_prompt(tmp_path, monkeypatch):
    def model_metadata(port, endpoint, payload, **options):
        assert endpoint == '/api/show'
        return b'{"remote_host":"https://example.invalid"}'

    monkeypatch.setattr(work_agent, 'local_request', model_metadata)
    with pytest.raises(ValueError, match='remote'):
        work_agent.chat('private text', 'remote-alias', tmp_path, None)


def test_comfy_returns_matching_video_file(tmp_path, monkeypatch):
    graph = tmp_path / 'workflow.json'
    graph.write_text(json.dumps({'1': {'class_type': 'TextInput',
                                       'inputs': {'text': '{{PASADHI_PROMPT}}'}}}), encoding='utf-8')
    output = tmp_path / 'clip.mp4'

    def local(port, endpoint, payload=None, **options):
        if endpoint == '/object_info':
            return b'{"TextInput":{}}'
        if endpoint == '/prompt':
            assert payload['prompt']['1']['inputs']['text'] == 'a garden'
            return b'{"prompt_id":"a1"}'
        if endpoint == '/history/a1':
            return b'{"a1":{"outputs":{"2":{"gifs":[{"filename":"generated.mp4","type":"output"}]}}}}'
        assert endpoint == '/view?filename=generated.mp4&type=output'
        return b'video fixture'

    monkeypatch.setattr(work_media, 'local_request', local)
    assert work_media.generation('a garden', graph, output) == output
    assert output.read_bytes() == b'video fixture'
    with pytest.raises(FileExistsError):
        work_media.generation('a second garden', graph, output)


def test_global_center_payment_url_allowlist():
    from pasadhi.app import work_gui

    base = work_gui.payment_url('')
    assert base.startswith('https://campong.co.th/project/pasadhi/payment?')
    pro = work_gui.payment_url('pro')
    assert 'plan=pro' in pro and pro.startswith('https://campong.co.th/project/pasadhi/payment?')
    for bad in ('https://evil.example', 'pro&redirect=evil', '../admin', 123):
        with pytest.raises(ValueError):
            work_gui.payment_url(bad)


def test_linux_gui_detection_raises_clean_runtime_error_without_display(monkeypatch):
    from pasadhi.app import work_window

    monkeypatch.delenv('DISPLAY', raising=False)
    monkeypatch.delenv('WAYLAND_DISPLAY', raising=False)
    with pytest.raises(RuntimeError, match='display'):
        work_window._detect_linux_gui()


def test_work_gui_falls_back_to_browser_on_webview_exception(monkeypatch):
    from pasadhi.app import work_gui, work_window

    class FakeWebViewException(Exception):
        pass

    opened_links = []
    captured = {}

    def fake_show(server, link, title):
        captured['server'] = server
        server.on_fullscreen = lambda: {}
        raise FakeWebViewException('You must have either QT or GTK with Python extensions installed')

    def fake_fallback(link, reason=None):
        opened_links.append((link, reason))
        assert not hasattr(captured['server'], 'on_fullscreen')
        captured['server'].on_quit()
        return True

    monkeypatch.setattr(work_window, 'show', fake_show)
    monkeypatch.setattr(work_gui, '_open_browser_fallback', fake_fallback)
    monkeypatch.setattr(sys, 'argv', ['pasadhi-work'])
    work_gui.main()

    assert len(opened_links) == 1
    assert opened_links[0][0].startswith('http://127.0.0.1:')
    assert 'QT or GTK' in (opened_links[0][1] or '')
