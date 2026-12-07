from contextlib import contextmanager
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
import pytest
from pasadhi.app import work_gui, work_agents_org


@pytest.fixture
def state(tmp_path, monkeypatch):
    config = tmp_path / 'config'
    config.mkdir()
    home = tmp_path / 'user-home'
    home.mkdir()
    monkeypatch.setattr(work_gui.identity, 'config_dir', lambda: config)
    monkeypatch.setattr(Path, 'home', classmethod(lambda cls: home))
    monkeypatch.setattr(work_gui.work_vps, 'runtime_status', lambda _: {})
    return work_gui.Workspace(tmp_path / 'storage')


def test_default_workspace_and_saved_override_survive_new_sessions(state):
    expected = str(Path.home() / 'PASADHI_Workspace')
    assert state.work_profile()['workspace'] == expected
    assert not Path(expected).exists()  # merely loading settings does not write folders
    assert state.work_workspace() == Path(expected)
    assert Path(expected).is_dir()
    custom = Path.home() / 'custom-project'
    custom.mkdir()
    state.save_work_profile({'workspace': str(custom), 'model': 'model-a:latest'})
    new = work_gui.Workspace(state.storage)
    assert new.work_profile()['workspace'] == str(custom)
    new.save_work_profile({'model': 'model-b:latest'})
    assert new.work_profile()['workspace'] == str(custom)
    assert new.work_workspace() == custom
    assert new.save_work_profile({'workspace': ''})['workspace'] == expected


def test_missing_saved_workspace_never_falls_back_to_config(state):
    missing = Path.home() / 'removed-workspace'
    state.save_work_profile({'workspace': str(missing)})
    assert state.work_profile()['workspace'] == str(missing)
    with pytest.raises(ValueError, match='Workspace'):
        state.work_workspace()
    assert not missing.exists()
    for value in ['bad\x00path', 'relative/path', 'x' * 1025]:
        with pytest.raises(ValueError):state.save_work_profile({'workspace': value})


def test_bot_model_isolation_persistence_and_return_to_shared(state):
    org = state.agent_org
    alpha = org.save_bot({'name': 'Alpha', 'model': '@vps/gemma3:270m', 'autonomous': False})
    beta = org.save_bot({'name': 'Beta', 'model': '@vps/qwen3:0.6b'})
    org.set_bot_model(alpha['id'], '@vps/gemma3:1b')
    assert org.get_bot(beta['id'])['model'] == '@vps/qwen3:0.6b'
    assert org.get_bot(alpha['id'])['autonomous'] is False
    restarted = work_gui.Workspace(state.storage)
    assert restarted.agent_org.get_bot(alpha['id'])['model'] == '@vps/gemma3:1b'
    edited = org.get_bot(alpha['id'])
    edited['model'] = ''
    org.save_bot(edited)
    assert org.get_bot(alpha['id'])['model'] == ''
    for model in ['bad\x00model', 'x; touch file', 'https://evil.invalid?q=x', 'https://evil.invalid', 'a' * 241, 123]:
        with pytest.raises(ValueError):org.set_bot_model(beta['id'], model)
    assert org.get_bot(beta['id'])['model'] == '@vps/qwen3:0.6b'


def test_parallel_bots_use_own_models_without_changing_common_model(state, monkeypatch):
    tags = ['gemma3:270m', 'qwen3:0.6b']
    common = 'gemma3:1b'
    for tag in tags + [common]:state.save_vps_model(tag)
    state.save_vps_model(common, activate=True)
    state.save_work_profile({'workspace': str(Path.home()), 'model': '@vps/' + common})
    bots = [state.agent_org.save_bot({'name': 'Bot ' + str(i), 'model': '@vps/' + tag}) for i,tag in enumerate(tags)]
    called = []
    @contextmanager
    def runtime(*args):yield object()
    monkeypatch.setattr(work_gui.work_vps, 'runtime', runtime)
    monkeypatch.setattr(work_gui.work_vps, 'verify_local', lambda *args: None)
    def chat(prompt, model, root, *args, **kwargs):
        called.append(model)
        return 'คำตอบสำหรับผู้ใช้'
    monkeypatch.setattr(work_gui.work_agent, 'chat', chat)
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda bot: state.run_independent_bot_command({'bot_id':bot['id'],'command':'สรุปงาน'}), bots))
    assert sorted(called) == sorted(tags)
    assert state.vps_models()['active'] == common
    assert state.work_profile()['model'] == '@vps/' + common
    assert all(result['reply'] for result in results)
    # Resetting a bot to shared must use the common model on its next invocation.
    state.agent_org.set_bot_model(bots[0]['id'], '')
    state.run_independent_bot_command({'bot_id':bots[0]['id'],'command':'สรุปงาน'})
    assert called[-1] == common


def test_central_install_uses_existing_catalog_and_keeps_bot_choices(state, monkeypatch):
    selected = state.agent_org.set_bot_model('bot-octo', 'local-bot:latest')
    state.save_work_profile({'model': 'shared-local:latest'})
    installs = []
    monkeypatch.setattr(work_gui.work_vps, 'install_model', lambda config, tag, status: installs.append(tag))
    state.execute({'kind':'vps-install', 'model':'gemma3:270m'})
    assert installs == ['gemma3:270m']
    assert any(row['id']=='gemma3:270m' and row['installed'] for row in state.vps_models()['models'])
    assert state.agent_org.get_bot('bot-octo')['model'] == selected['model']
    assert state.work_profile()['model'] == 'shared-local:latest'
    state.execute({'kind':'vps-install', 'model':'not-listed:latest'})
    assert installs == ['gemma3:270m']


def test_model_api_is_session_guarded_and_updates_only_target_bot(state):
    import threading
    from urllib.error import HTTPError
    from urllib.request import Request, urlopen
    server = work_gui.WorkServer(state)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    before = state.agent_org.get_bot('bot-coder')['model']
    payload = json.dumps({'bot_id':'bot-octo','model':'@vps/qwen3:0.6b'}).encode()
    headers = {'Content-Type':'application/json','Origin':server.origin}
    try:
        with pytest.raises(HTTPError) as error:
            urlopen(Request(server.origin+'/api/bot-model',data=payload,headers=headers),timeout=3)
        assert error.value.code == 403
        assert state.agent_org.get_bot('bot-octo')['model'] == ''
        headers['X-Pasadhi-Session'] = server.token
        with urlopen(Request(server.origin+'/api/bot-model',data=payload,headers=headers),timeout=3) as response:
            data = json.load(response)
        assert next(bot for bot in data['bots'] if bot['id']=='bot-octo')['model'] == '@vps/qwen3:0.6b'
        assert state.agent_org.get_bot('bot-coder')['model'] == before
    finally:
        server.shutdown();server.server_close();thread.join()
