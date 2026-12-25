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
    assert base.startswith('https://campong.co.th/projects/pasadhi/payment?')
    assert 'billing=monthly' in base and 'method=stripe' in base and 'pqc=mlkem768-v1' in base
    expected_products = {
        'starter': 'prod_VlGaS1DOQYQZ2G',
        'pro': 'prod_VlGb0QJ3ibquPl',
        'team': 'prod_VlGdvc2x7541d1',
        'enterprise': 'prod_VlGh8rH7xwcYMS',
    }
    for plan, prod_id in expected_products.items():
        url = work_gui.payment_url(
            plan,
            device_id='psd_0123456789abcdef',
            machine_token='a' * 32,
            pqc_fp='mlkem768_' + 'b' * 20,
            pqc_fragment='pqc_box=v1.abc.def.ghi',
        )
        assert url.startswith('https://campong.co.th/projects/pasadhi/payment?')
        assert f'plan={plan}' in url and f'product={prod_id}' in url and 'billing=monthly' in url
        assert 'device=psd_0123456789abcdef' in url and f'machine_token={"a" * 32}' in url
        assert f'pqc_fp=mlkem768_{"b" * 20}' in url and '#pqc_box=v1.abc.def.ghi' in url
    for bad in ('https://evil.example', 'pro&redirect=evil', '../admin', 123):
        with pytest.raises(ValueError):
            work_gui.payment_url(bad)
    with pytest.raises(ValueError):
        work_gui.payment_url('pro', device_id='bad&evil=1')
    with pytest.raises(ValueError):
        work_gui.payment_url('pro', machine_token='not-hex!')


def test_two_way_pqc_payment_encryption_and_mlkem768_return(tmp_path, monkeypatch):
    from pasadhi.app import identity, work_fleet, work_groups, work_gui, work_pqc_payment

    # 1. Verify outbound PQC fragment box round-trip and HMAC tamper rejection
    payload = {
        'v': work_pqc_payment.PQC_PAYMENT_SCHEMA,
        'device_id': 'psd_0123456789abcdef',
        'machine_token': 'f' * 32,
        'plan': 'pro',
    }
    box = work_pqc_payment.seal_fragment_box(payload)
    assert work_pqc_payment.open_fragment_box(box) == payload
    parts = box.split('.')
    tampered = '.'.join((parts[0], ('A' if parts[1][0] != 'A' else 'B') + parts[1][1:], parts[2], parts[3]))
    with pytest.raises(ValueError, match='HMAC'):
        work_pqc_payment.open_fragment_box(tampered)

    # 2. Verify full build_payment_launch_url includes projects/pasadhi/payment + device + machine_token + #pqc_box
    monkeypatch.setattr(identity, 'config_dir', lambda: tmp_path)
    ws = work_gui.Workspace(tmp_path / 'storage')
    ws.broadcaster = work_groups.GroupBroadcaster(enable_mdns=False, enable_udp=False)
    try:
        launch_url = ws.build_payment_launch_url('starter')
        assert launch_url.startswith('https://campong.co.th/projects/pasadhi/payment?')
        assert 'device=psd_' in launch_url and 'machine_token=' in launch_url and '#pqc_box=v1.' in launch_url

        # 3. Real ML-KEM-768 + AES-256-GCM two-way round-trip when pasadhi-pqc binary is available
        try:
            work_fleet.pqc_binary()
            has_pqc = True
        except ValueError:
            has_pqc = False
        if has_pqc:
            dev_id, mach_tok = ws.machine_binding()
            key_info = work_pqc_payment.ensure_machine_mlkem_keypair(tmp_path)
            assert key_info['available'] is True and len(key_info['pub_b64']) > 1000
            sealed_return = work_pqc_payment.seal_pool_token_for_client(
                key_info['pub_b64'],
                {'pool_token': 'pool_pqc_verified_token_123456', 'device_id': dev_id, 'machine_token': mach_tok, 'plan': 'pro', 'credits': 1640},
            )
            assert sealed_return.startswith('pqc1.')
            saved = ws.save_pool_token(sealed_return)
            assert saved['pool_token_configured'] is True
            assert saved['pool_token_pqc_verified'] is True

            # Reject PQC token sealed for a different device_id
            wrong_device = work_pqc_payment.seal_pool_token_for_client(
                key_info['pub_b64'],
                {'pool_token': 'pool_pqc_verified_token_123456', 'device_id': 'psd_ffffffffffffffff', 'machine_token': mach_tok},
            )
            with pytest.raises(ValueError, match='Device ID'):
                ws.save_pool_token(wrong_device)
    finally:
        ws.close()


def test_workspace_machine_binding_and_pool_token_free_beta(tmp_path, monkeypatch):
    from pasadhi.app import identity, work_groups, work_gui

    monkeypatch.setattr(identity, 'config_dir', lambda: tmp_path)
    ws = work_gui.Workspace(tmp_path / 'storage')
    ws.broadcaster = work_groups.GroupBroadcaster(enable_mdns=False, enable_udp=False)
    try:
        info = ws.credits_status()
        assert info['billing_enabled'] is False
        assert info['free_testing'] is True
        assert info['device_id'].startswith('psd_')
        assert len(info['machine_token']) == 32
        # Never expose raw private identity token in machine_token
        raw_ident = identity.load_or_create(tmp_path)
        assert info['machine_token'] != raw_ident.token
        assert info['pool_token_configured'] is False

        saved = ws.save_pool_token('pool_0123456789abcdef_live')
        assert saved['pool_token_configured'] is True
        assert saved['pool_token_masked'].startswith('pool_012')

        with pytest.raises(ValueError):
            ws.save_pool_token('short')
        with pytest.raises(ValueError):
            ws.save_pool_token('pool_<script>alert(1)</script>')

        cleared = ws.save_pool_token('')
        assert cleared['pool_token_configured'] is False
    finally:
        ws.close()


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


def test_group_slug_and_lan_ip_security():
    from pasadhi.app import work_groups

    assert work_groups.normalize_slug('Office AI Team') == 'office-ai-team'
    thai_slug = work_groups.normalize_slug('ทีมออฟฟิศ')
    assert thai_slug.startswith('grp-') and work_groups.SLUG_RE.fullmatch(thai_slug)
    for bad in ('', '   ', 'default', 'none'):
        with pytest.raises(ValueError):
            work_groups.normalize_slug(bad)

    assert work_groups.validate_lan_ip('192.168.1.25') == '192.168.1.25'
    assert work_groups.validate_lan_ip('10.10.0.8') == '10.10.0.8'
    for bad_ip in ('8.8.8.8', '127.0.0.1', '169.254.169.254', 'not-an-ip'):
        with pytest.raises(ValueError):
            work_groups.validate_lan_ip(bad_ip)


def test_workspace_create_broadcast_and_join_lan_group(tmp_path, monkeypatch):
    from pasadhi.app import identity, work_fleet, work_groups, work_gui

    monkeypatch.setattr(identity, 'config_dir', lambda: tmp_path)
    monkeypatch.setattr(work_groups, 'primary_lan_ip', lambda: '192.168.50.10')
    ws = work_gui.Workspace(tmp_path / 'storage')
    ws.broadcaster = work_groups.GroupBroadcaster(enable_mdns=False, enable_udp=False)
    try:
        created = ws.create_group({'name': 'Office Lab', 'port': 9443, 'announce': True})
        assert created['id'] == 'office-lab'
        assert created['host'] == '192.168.50.10'
        assert created['announced'] is True
        assert (tmp_path / 'pqc-groups' / 'office-lab.json').is_file()

        view = ws.fleet_view()
        assert view['configured'] is True
        assert view['group'] == 'office-lab'
        assert view['broadcasting'] is True
        assert len(view['workers']) == 1 and view['workers'][0]['online'] is True

        stopped = ws.set_group_broadcast('office-lab', active=False)
        assert stopped['broadcasting'] is False
        assert ws.fleet_view()['broadcasting'] is False

        # Joining a discovered peer group from another LAN machine saves its profile after IP validation.
        ws.join_group('branch-b', discovered={
            'id': 'branch-b',
            'label': 'Branch B',
            'coordinator': 'coordinator:branch-b',
            'host': '192.168.50.22',
            'port': 9443,
            'fingerprint': 'grp_0123456789abcdef',
        })
        assert 'branch-b' in work_fleet.profiles(tmp_path)
        assert ws.fleet_group() == 'branch-b'

        # Reject SSRF public/metadata IP in discovered peer join.
        with pytest.raises(ValueError):
            ws.join_group('evil-group', discovered={'host': '169.254.169.254', 'port': 9443})
    finally:
        ws.close()


def test_udp_group_broadcast_and_discover_roundtrip(monkeypatch):
    import socket
    from pasadhi.app import work_groups

    # Bind an ephemeral free UDP port so the test never collides with a running instance.
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
        probe.bind(('127.0.0.1', 0))
        test_port = probe.getsockname()[1]

    monkeypatch.setattr(work_groups, '_broadcast_targets', lambda: ['127.0.0.1'])
    orig_validate = work_groups.validate_lan_ip
    monkeypatch.setattr(work_groups, 'validate_lan_ip',
                        lambda ip, networks=None: '192.168.77.5' if str(ip) == '127.0.0.1' else orig_validate(ip, networks))

    broadcaster = work_groups.GroupBroadcaster(udp_port=test_port, enable_mdns=False, enable_udp=True)
    try:
        broadcaster.announce({
            'id': 'lan-demo',
            'label': 'LAN Demo',
            'coordinator': 'coordinator:demo-pc',
            'host': '192.168.77.5',
            'port': 9443,
            'url': 'https://192.168.77.5:9443',
            'pqc': 'TLS1.3-X25519MLKEM768',
            'fingerprint': 'grp_abcdef1234567890',
        })
        found = work_groups.discover_lan_groups(timeout=0.5, udp_port=test_port, use_mdns=False, use_udp=True, networks=[])
        assert any(item['id'] == 'lan-demo' and item['host'] == '192.168.77.5' and 'udp' in item['via'] for item in found)
    finally:
        broadcaster.close()


def test_evaluate_budget_handles_gpu_100_and_binary_fallback(monkeypatch):
    from pasadhi.app import core_runtime

    # Even if an older compiled pasadhi-core binary rejects vram_pct=100 with RuntimeError,
    # evaluate_budget must fall back cleanly instead of crashing /api/fleet.
    monkeypatch.setattr(core_runtime, 'core_binary', lambda: '/fake/pasadhi-core')
    monkeypatch.setattr(core_runtime, '_run_json', lambda *a, **kw: (_ for _ in ()).throw(RuntimeError('failed (2)')))
    report = core_runtime.evaluate_budget(25, 20, 100, 8, 16.0, has_gpu=True, paused=False)
    assert report['admitted'] is True
    assert report['offered_cores'] == 2.0
    assert report['impact_sexa_ticks'] > 0


def test_two_machine_lan_tcp_coordinator_and_same_name_group_join(tmp_path, monkeypatch):
    import socket
    from pasadhi.app import identity, work_groups, work_gui

    # Bind an ephemeral free TCP port for the real LanGroupServer test
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.bind(('127.0.0.1', 0))
        port = probe.getsockname()[1]

    srv = work_groups.LanGroupServer(
        local_worker_provider=lambda: {'offered': {'cpu_cores': 4.0, 'ram_gib': 8.0, 'gpu_vram_gib': 4.0, 'disk_gib': 20.0}},
        bind_host='127.0.0.1',
    )
    try:
        reg = srv.register_group({
            'id': 'wapakpetch',
            'label': 'wapakpetch',
            'coordinator': 'coordinator:cachyos',
            'host': '127.0.0.1',
            'port': port,
            'pqc': 'TLS1.3-X25519MLKEM768',
            'fingerprint': 'grp_0123456789abcdef',
        })
        assert reg['listening'] is True

        # 1. Verify raw TCP connect (equivalent to `telnet 192.168.1.47 9443`) succeeds immediately!
        with socket.create_connection(('127.0.0.1', port), timeout=2):
            pass

        # 2. Second machine sends a worker heartbeat and fetches the live 2-machine fleet!
        hb = work_groups.send_lan_heartbeat(
            '127.0.0.1', port,
            group='wapakpetch',
            worker_id='worker:remote-peer-pc',
            offered={'cpu_cores': 2.0, 'ram_gib': 3.18, 'gpu_vram_gib': 2.0, 'disk_gib': 0.0},
            allow_loopback=True,
        )
        assert hb['ok'] is True and hb['workers_online'] == 2

        fleet = work_groups.fetch_lan_fleet('127.0.0.1', port, 'wapakpetch', allow_loopback=True)
        assert len(fleet['workers']) == 2
        assert all(w['online'] for w in fleet['workers'])
        assert any('remote-peer-pc' in w['id'] for w in fleet['workers'])
    finally:
        srv.close()

    # 3. Verify joining a discovered peer group with the SAME slug replaces local_host=True cleanly
    monkeypatch.setattr(identity, 'config_dir', lambda: tmp_path)
    monkeypatch.setattr(work_groups, 'primary_lan_ip', lambda: '192.168.1.38')
    ws = work_gui.Workspace(tmp_path / 'storage')
    ws.broadcaster = work_groups.GroupBroadcaster(enable_mdns=False, enable_udp=False)
    monkeypatch.setattr(ws.lan_server, 'register_group', lambda rec: {'listening': True, 'port': rec['port'], 'error': None})
    monkeypatch.setattr(ws.lan_heartbeat, 'set_target', lambda h, p, g: None)
    try:
        ws.create_group({'name': 'wapakpetch', 'port': 9443, 'announce': True})
        before = work_groups.load_group_profile(tmp_path / 'pqc-groups' / 'wapakpetch.json')
        assert before['local_host'] is True and before['host'] == '192.168.1.38'

        ws.join_group('wapakpetch', discovered={
            'id': 'wapakpetch',
            'label': 'wapakpetch',
            'coordinator': 'coordinator:cachyos',
            'host': '192.168.1.47',
            'port': 9443,
            'fingerprint': 'grp_fdb09e2ef9669451',
        })
        after = work_groups.load_group_profile(tmp_path / 'pqc-groups' / 'wapakpetch.json')
        assert after['local_host'] is False and after['host'] == '192.168.1.47'
        assert after['coordinator']['id'] == 'coordinator:cachyos'
    finally:
        ws.close()


def test_auto_discover_activates_group_immediately_and_respects_exit(tmp_path, monkeypatch):
    from pasadhi.app import identity, work_fleet, work_groups, work_gui

    monkeypatch.setattr(identity, 'config_dir', lambda: tmp_path)
    ws = work_gui.Workspace(tmp_path / 'storage')
    ws.broadcaster = work_groups.GroupBroadcaster(enable_mdns=False, enable_udp=False)
    monkeypatch.setattr(ws.lan_heartbeat, 'set_target', lambda h, p, g: None)
    discovered_peer = {
        'id': 'wapakpetch',
        'label': 'wapakpetch',
        'coordinator': 'coordinator:cachyos',
        'host': '192.168.1.47',
        'port': 9443,
        'fingerprint': 'grp_fdb09e2ef9669451',
        'is_local': False,
        'broadcasting': False,
    }
    monkeypatch.setattr(work_fleet, 'discover', lambda *a, **kw: {
        'groups': [],
        'discovered': [discovered_peer],
        'broadcasting': [],
    })
    try:
        # Fresh machine automatically discovers and activates 'wapakpetch' immediately without clicking Join!
        res = ws.discover_groups(auto_join=True)
        assert res['auto_joined'] == 'wapakpetch'
        assert ws.fleet_group() == 'wapakpetch'

        # After user explicitly clicks Exit group ('none'), auto-discover must NOT force them back in.
        ws.join_group('none')
        res2 = ws.discover_groups(auto_join=True)
        assert res2['auto_joined'] is None
        assert ws.fleet_group() == 'none'
    finally:
        ws.close()


def test_dashboard_snapshot_combines_pool_and_local_resources(tmp_path, monkeypatch):
    from pasadhi.app import identity, work_groups, work_gui

    monkeypatch.setattr(identity, 'config_dir', lambda: tmp_path)
    ws = work_gui.Workspace(tmp_path / 'storage')
    ws.broadcaster = work_groups.GroupBroadcaster(enable_mdns=False, enable_udp=False)
    monkeypatch.setattr(ws, 'fleet_view', lambda: {
        'configured': True,
        'group': 'wapakpetch',
        'coordinator': 'coordinator:cachyos',
        'broadcasting': False,
        'tcp_listening': True,
        'workers': [
            {'id': 'worker:cachyos (192.168.1.47)', 'online': True,
             'resource': {'offered': {'cpu_cores': 4.0, 'ram_gib': 8.0, 'gpu_vram_gib': 4.0, 'disk_gib': 10.0}}},
            {'id': 'worker:peer2 (192.168.1.38)', 'online': True,
             'resource': {'offered': {'cpu_cores': 2.0, 'ram_gib': 3.5, 'gpu_vram_gib': 2.0, 'disk_gib': 5.0}}},
        ],
    })
    try:
        snap = ws.dashboard_snapshot()
        assert snap['version'] == '1.1.6'
        assert snap['pool']['group'] == 'wapakpetch'
        assert snap['pool']['nodes_online'] == 2
        assert snap['pool']['offered']['cpu_cores'] == 6.0
        assert snap['pool']['offered']['ram_gib'] == 11.5
        assert snap['pool']['offered']['gpu_vram_gib'] == 6.0
        assert snap['pool']['offered']['disk_gib'] == 15.0
        assert 'share' in snap['local'] and 'live_usage' in snap['local']
    finally:
        ws.close()


def test_storage_target_validation_cross_os_and_security():
    from pasadhi.app import work_storage

    assert work_storage.validate_storage_target('d:') == 'D:\\'
    assert work_storage.validate_storage_target('E:\\PasadhiPool\\') == 'E:\\PasadhiPool'
    assert work_storage.validate_storage_target(r'\\192.168.1.10\pasadhi') == r'\\192.168.1.10\pasadhi'
    assert work_storage.validate_storage_target(r'\\nas.local\share\ai-pool') == r'\\nas.local\share\ai-pool'
    assert work_storage.validate_storage_target('/mnt/nas') == '/mnt/nas'
    assert work_storage.validate_storage_target('/Volumes/MyNAS/') == '/Volumes/MyNAS'
    assert work_storage.validate_storage_target('/storage/emulated/0') == '/storage/emulated/0'

    for bad in (
        '',
        '   ',
        'relative/folder',
        '../outside',
        'D:\\pool\\..\\secret',
        '/mnt/nas/../etc',
        r'\\nas\share\..\admin',
        r'\\onlyserver',
        'C:\\Windows',
        'C:\\Program Files\\Pasadhi',
        '/etc',
        '/etc/passwd',
        '/proc',
        '/System',
        'D:\\bad\x00path',
        '/mnt/nas\nwhoami',
    ):
        with pytest.raises(ValueError):
            work_storage.validate_storage_target(bad)


def test_multi_drive_and_nas_storage_status_and_reservation(tmp_path, monkeypatch):
    from pasadhi.app import budget, identity, work_groups, work_gui, work_storage

    drive_a = tmp_path / 'drive_a'
    nas_b = tmp_path / 'nas_b'
    drive_a.mkdir()
    nas_b.mkdir()
    cfg_dir = tmp_path / 'cfg'
    cfg_dir.mkdir()

    monkeypatch.setattr(identity, 'config_dir', lambda: cfg_dir)
    monkeypatch.setattr(work_storage, 'MIN_RESERVE_BYTES', 2 * work_storage.MIB)
    monkeypatch.setattr(work_storage, 'CHUNK_SIZE', 512 * 1024)

    # Simulate two distinct volumes with controlled disk usage so reservation stays tiny (2 MiB) and fast.
    fake_usage = type('Usage', (), {'total': 100 * work_storage.MIB, 'used': 60 * work_storage.MIB, 'free': 40 * work_storage.MIB})()
    real_disk_usage = work_storage.shutil.disk_usage
    monkeypatch.setattr(
        work_storage.shutil,
        'disk_usage',
        lambda p: fake_usage if str(p) in (str(drive_a), str(nas_b)) else real_disk_usage(p),
    )
    # Force universal preallocated-image path to exercise cross-OS/NAS chunked allocator.
    monkeypatch.setattr(work_storage, '_supports_windows_vhdx', lambda *a, **kw: False)

    ws = work_gui.Workspace(tmp_path / 'work-storage')
    ws.broadcaster = work_groups.GroupBroadcaster(enable_mdns=False, enable_udp=False)
    try:
        ws.save_settings({'cpu_pct': 20, 'ram_pct': 10, 'gpu_pct': 0, 'disk_pct': 10, 'paused': False})
        added_a = ws.update_storage_paths({'paths': [str(drive_a)], 'add': str(drive_a)})
        added_both = ws.update_storage_paths({'add': str(nas_b)})

        assert added_both['mode'] == 'multi-drive'
        assert added_both['online_selected_count'] == 2
        assert added_both['free_bytes'] == 80 * work_storage.MIB
        assert added_both['requested_bytes'] == 8 * work_storage.MIB
        assert added_both['reservable_count'] == 2

        # Reserve only nas_b first and verify the real .img file is created inside pasadhi-storage/
        share = budget.Share(disk_pct=10, paused=False)
        sel, cust = ws.storage_config()
        after_one = work_storage.reserve(cfg_dir, share, selected_paths=sel, custom_paths=cust, target_path=str(nas_b))
        nas_img = nas_b / work_storage.STORAGE_SUBDIR / 'pasadhi-share.img'
        assert nas_img.is_file()
        assert nas_img.stat().st_size == 4 * work_storage.MIB
        assert after_one['reserved_bytes'] == 4 * work_storage.MIB
        assert after_one['reservable_count'] == 1

        # Re-reserving the same target must refuse to protect existing data.
        with pytest.raises(ValueError, match='มีไฟล์จองพื้นที่'):
            work_storage.reserve(cfg_dir, share, selected_paths=sel, custom_paths=cust, target_path=str(nas_b))

        # Reserving all remaining selected drives allocates drive_a too and sums both!
        after_all = work_storage.reserve(cfg_dir, share, selected_paths=sel, custom_paths=cust)
        assert (drive_a / work_storage.STORAGE_SUBDIR / 'pasadhi-share.img').stat().st_size == 4 * work_storage.MIB
        assert after_all['reserved_bytes'] == 8 * work_storage.MIB
        assert after_all['reservable_count'] == 0

        # Removing nas_b from custom list never deletes files on the NAS.
        removed = ws.update_storage_paths({'remove': str(nas_b)})
        assert str(nas_b) not in removed['selected_paths']
        assert nas_img.is_file()
    finally:
        ws.close()


def test_unlimited_machines_in_lan_group_including_duplicate_hostnames():
    from pasadhi.app import work_groups

    assert work_groups.MAX_LAN_WORKERS is None
    srv = work_groups.LanGroupServer(
        local_worker_provider=lambda: {'offered': {'cpu_cores': 4.0, 'ram_gib': 8.0, 'gpu_vram_gib': 4.0, 'disk_gib': 20.0}},
        bind_host='127.0.0.1',
    )
    try:
        srv._groups['big-pool'] = {
            'id': 'big-pool',
            'label': 'Big Pool',
            'coordinator': 'coordinator:main',
            'host': '192.168.1.10',
            'port': 9443,
            'pqc': 'TLS1.3-X25519MLKEM768',
            'fingerprint': 'grp_bigpool00000001',
        }
        # Register 120 distinct LAN machines (well above old 64 cap), including two sharing the same hostname.
        for i in range(118):
            res = srv.record_heartbeat(
                {'group': 'big-pool', 'worker_id': f'worker:node-{i:03d}', 'offered': {'cpu_cores': 2, 'ram_gib': 4, 'gpu_vram_gib': 0, 'disk_gib': 10}},
                f'192.168.10.{i + 2}',
            )
            assert res['ok'] is True
        srv.record_heartbeat(
            {'group': 'big-pool', 'worker_id': 'worker:shared-name', 'offered': {'cpu_cores': 2, 'ram_gib': 4, 'gpu_vram_gib': 0, 'disk_gib': 10}},
            '192.168.20.50',
        )
        srv.record_heartbeat(
            {'group': 'big-pool', 'worker_id': 'worker:shared-name', 'offered': {'cpu_cores': 2, 'ram_gib': 4, 'gpu_vram_gib': 0, 'disk_gib': 10}},
            '192.168.20.51',
        )

        snap = srv.fleet_snapshot('big-pool')
        assert snap is not None
        assert len(snap['workers']) == 121  # Coordinator + 120 workers
        assert all(w['online'] for w in snap['workers'])
        shared = [w for w in snap['workers'] if 'shared-name' in w['id']]
        assert len(shared) == 2
    finally:
        srv.close()


def test_app_icon_assets_and_favicon_ready():
    from pasadhi.app import work_gui, work_window

    root = Path(__file__).resolve().parents[1]
    assert work_gui.ICON_ICO.is_file() and work_gui.ICON_ICO.stat().st_size > 1024
    assert work_gui.ICON_PNG.is_file() and work_gui.ICON_PNG.stat().st_size > 1024
    assert work_gui.ICON_PNG_512.is_file() and work_gui.ICON_PNG_512.stat().st_size > 1024
    assert (root / 'android' / 'app' / 'src' / 'main' / 'res' / 'mipmap-anydpi-v26' / 'ic_launcher.xml').is_file()
    assert (root / 'android' / 'app' / 'src' / 'main' / 'res' / 'mipmap-anydpi-v26' / 'ic_launcher_round.xml').is_file()
    assert work_window.WINDOWS_APP_USER_MODEL_ID == 'th.co.campong.pasadhi.work'
    assert work_window.LINUX_APP_ID == 'pasadhi-work'


def test_chat_auto_activates_any_installed_vps_model(tmp_path, monkeypatch):
    from contextlib import contextmanager
    from pasadhi.app import identity, work_agent, work_groups, work_gui, work_vps

    monkeypatch.setattr(identity, 'config_dir', lambda: tmp_path)
    ws = work_gui.Workspace(tmp_path / 'storage')
    ws.broadcaster = work_groups.GroupBroadcaster(enable_mdns=False, enable_udp=False)
    verified = []

    @contextmanager
    def fake_runtime(_cfg, _status=None):
        yield lambda *a, **kw: b'{}'

    monkeypatch.setattr(work_vps, 'runtime', fake_runtime)
    monkeypatch.setattr(work_vps, 'verify_local', lambda req, tag: verified.append(tag))
    monkeypatch.setattr(work_agent, 'chat', lambda prompt, model, *a, **kw: f'reply:{model}:{prompt}')

    try:
        # Install a Thai catalog model without explicitly activating it first.
        tag = 'scb10x/typhoon2.1-gemma3-4b:latest'
        ws.save_vps_model(tag, activate=False)
        assert ws.vps_models()['active'] is None

        # Chatting directly with that installed model from Chat mode selector auto-activates and replies.
        ws.execute({
            'kind': 'chat',
            'prompt': 'สวัสดี',
            'workspace': str(tmp_path),
            'model': tag,
            'runtime': 'vps',
            'history': [],
        })
        events = list(ws.events)
        ws.events.clear()
        assert verified == [tag]
        assert ws.vps_models()['active'] == tag
        assert any(ev['kind'] == 'answer' and ev['value'] == f'reply:{tag}:สวัสดี' for ev in events)

        # Uninstalled catalog model is still rejected.
        ws.execute({
            'kind': 'chat',
            'prompt': 'test',
            'workspace': str(tmp_path),
            'model': 'llama3.2:3b',
            'runtime': 'vps',
            'history': [],
        })
        events2 = list(ws.events)
        assert any(ev['kind'] == 'error' and 'ติดตั้งโมเดล' in ev['value'] for ev in events2)
    finally:
        ws.close()


def _make_sample_pdf(path: Path, text: str) -> Path:
    import zlib
    stream = zlib.compress(f'BT /F1 12 Tf 72 720 Td ({text}) Tj ET\n'.encode('latin-1'))
    body = (
        b'%PDF-1.4\n'
        b'1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n'
        b'2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj\n'
        b'3 0 obj << /Type /Page /Parent 2 0 R /Contents 4 0 R >> endobj\n'
        + f'4 0 obj << /Length {len(stream)} /Filter /FlateDecode >>\nstream\n'.encode('ascii')
        + stream
        + b'\nendstream\nendobj\n%%EOF\n'
    )
    path.write_bytes(body)
    return path


def test_ocr_pdf_to_markdown_and_workspace_permissions(tmp_path):
    from pasadhi.app import work_agent, work_ocr

    pdf_file = _make_sample_pdf(tmp_path / 'report.pdf', 'Hello PASADHI PDF OCR')
    res = work_ocr.pdf_to_markdown(pdf_file)
    assert 'Hello PASADHI PDF OCR' in res['markdown']
    assert '## Page 1' in res['markdown']

    # When workspace permission is granted: create dir, OCR PDF -> Markdown & save file, read back.
    created_dir = work_agent.dispatch(tmp_path, 'create_directory', {'path': 'notes'}, lambda *a: True, workspace_granted=True)
    assert 'notes' in created_dir
    out = work_agent.dispatch(
        tmp_path,
        'ocr_pdf_to_markdown',
        {'path': 'report.pdf', 'output_path': 'notes/report.md'},
        lambda *a: True,
        workspace_granted=True,
    )
    assert 'Saved notes/report.md' in out
    md_text = work_agent.dispatch(tmp_path, 'read_file', {'path': 'notes/report.md'}, lambda *a: True, workspace_granted=True)
    assert 'Hello PASADHI PDF OCR' in md_text

    # When workspace permission is disabled, all workspace read/write/OCR tools must be blocked.
    for tool_name, tool_args in (
        ('read_file', {'path': 'notes/report.md'}),
        ('write_file', {'path': 'notes/new.md', 'content': 'blocked'}),
        ('create_directory', {'path': 'blocked_dir'}),
        ('ocr_pdf_to_markdown', {'path': 'report.pdf'}),
    ):
        with pytest.raises(ValueError, match='Workspace permission'):
            work_agent.dispatch(tmp_path, tool_name, tool_args, lambda *a: True, workspace_granted=False)


def test_ai_skill_memory_recall_and_self_creation(tmp_path, monkeypatch):
    from pasadhi.app import identity, work_agent, work_groups, work_gui, work_skills

    cfg_dir = tmp_path / 'cfg'
    ws_dir = tmp_path / 'workspace'
    cfg_dir.mkdir()
    ws_dir.mkdir()

    # 1. Agent calls save_skill autonomously during chat.
    save_call = {
        'function': {
            'name': 'save_skill',
            'arguments': {
                'name': 'สรุปใบแจ้งหนี้ PDF',
                'description': 'แปลงไฟล์ PDF ใบแจ้งหนี้เป็น Markdown และสรุปยอดรวม',
                'instructions': '1. ใช้ ocr_pdf_to_markdown อ่าน PDF\n2. สรุปยอดรวมเป็นตาราง Markdown',
                'triggers': 'pdf, ใบแจ้งหนี้, invoice',
                'scope': 'global',
            },
        }
    }
    captured_systems = []
    skill_updates = []

    def fake_request(endpoint, payload=None, **kwargs):
        if endpoint == '/api/show':
            return json.dumps({'capabilities': ['tools']}).encode()
        msgs = payload['messages']
        captured_systems.append([m['content'] for m in msgs if m['role'] == 'system'])
        if msgs[-1]['role'] == 'tool':
            return json.dumps({'message': {'role': 'assistant', 'content': 'สร้าง Skill เรียบร้อยแล้ว'}}).encode()
        if 'สร้าง skill' in msgs[-1]['content'].lower():
            return json.dumps({'message': {'role': 'assistant', 'content': '', 'tool_calls': [save_call]}}).encode()
        return json.dumps({'message': {'role': 'assistant', 'content': 'รับทราบและใช้ Skill แล้ว'}}).encode()

    reply1 = work_agent.chat(
        'ช่วยสร้าง skill สรุปใบแจ้งหนี้ PDF ให้หน่อย',
        'demo-model',
        ws_dir,
        lambda *a: True,
        request=fake_request,
        config_dir=cfg_dir,
        on_skills_changed=lambda: skill_updates.append(True),
    )
    assert 'สร้าง Skill เรียบร้อยแล้ว' in reply1
    assert len(skill_updates) == 1

    # 2. Next chat automatically recalls the AI-created skill into system prompt (plus 3 built-in Coding/Image/Video skills)!
    skills = work_skills.list_skills(cfg_dir, workspace=ws_dir)
    slugs = {s['slug'] for s in skills}
    assert {'coding-architect', 'image-studio', 'video-studio'}.issubset(slugs)
    ai_skill = next(s for s in skills if s['name'] == 'สรุปใบแจ้งหนี้ PDF')
    assert ai_skill['created_by'] == 'ai'
    recalled = work_skills.recall_skills(cfg_dir, 'ช่วยอ่านใบแจ้งหนี้ pdf นี้หน่อย', workspace=ws_dir)
    assert any(m['slug'] == ai_skill['slug'] for m in recalled['matched'])

    work_agent.chat(
        'ช่วยสรุปใบแจ้งหนี้ PDF เดือนนี้',
        'demo-model',
        ws_dir,
        lambda *a: True,
        request=fake_request,
        config_dir=cfg_dir,
    )
    assert any('สรุปใบแจ้งหนี้ PDF' in s for s in captured_systems[-1])

    # 3. Workspace API save/delete skill & permissions round-trip.
    monkeypatch.setattr(identity, 'config_dir', lambda: cfg_dir)
    ws = work_gui.Workspace(tmp_path / 'work-storage')
    ws.broadcaster = work_groups.GroupBroadcaster(enable_mdns=False, enable_udp=False)
    try:
        assert ws.workspace_permissions() == {'granted': True}
        assert ws.save_workspace_permissions({'granted': False}) == {'granted': False}
        assert ws.save_workspace_permissions({'granted': True}) == {'granted': True}
        deleted = ws.update_skills({'delete': ai_skill['slug']})
        assert all(s['slug'] != ai_skill['slug'] for s in deleted['skills'])
    finally:
        ws.close()


def test_internal_browser_permission_gate_and_ssrf_protection():
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
    import threading
    from pasadhi.app import work_browser

    # 1. Public internet is blocked by default when internet_enabled=False.
    with pytest.raises(PermissionError, match='ออกอินเทอร์เน็ต'):
        work_browser.validate_browse_url('https://example.com', internet_enabled=False)

    # 2. Cloud metadata SSRF & unsafe schemes are ALWAYS blocked even when internet_enabled=True.
    with pytest.raises(PermissionError):
        work_browser.validate_browse_url('http://169.254.169.254/latest/meta-data/', internet_enabled=True)
    for bad in ('file:///etc/passwd', 'javascript:alert(1)', 'ftp://example.com'):
        with pytest.raises(ValueError):
            work_browser.validate_browse_url(bad, internet_enabled=True)

    # 3. Local HTTP page works in offline mode and strips <script> tags safely.
    class DemoHandler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            body = b'<html><head><title>Local App</title><script>evil()</script></head><body><h1>Hello VPS</h1><a href="/next">Next</a></body></html>'
            self.send_response(200)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    srv = ThreadingHTTPServer(('127.0.0.1', 0), DemoHandler)
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    try:
        page = work_browser.fetch_page(f'http://127.0.0.1:{srv.server_port}/', internet_enabled=False)
        assert page['status'] == 200
        assert page['is_local'] is True
        assert page['title'] == 'Local App'
        assert 'Hello VPS' in page['content']
        assert 'evil()' not in page['content']
        assert page['links'][0]['text'] == 'Next'
    finally:
        srv.shutdown()
        srv.server_close()


def test_local_domain_gateway_reverse_proxy_and_browser_resolution():
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
    import threading
    from urllib.request import Request, urlopen
    from pasadhi.app import work_browser, work_domains

    class UpstreamApp(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            body = f'<html><title>CRM</title><body>CRM OK path={self.path}</body></html>'.encode()
            self.send_response(200)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    upstream = ThreadingHTTPServer(('127.0.0.1', 0), UpstreamApp)
    threading.Thread(target=upstream.serve_forever, daemon=True).start()
    gw = work_domains.LocalDomainGateway(port=0, bind_host='127.0.0.1', enable_mdns=False)
    try:
        reg = gw.register_app('crm', name='CRM Local', target_host='127.0.0.1', target_port=upstream.server_port)
        assert reg['domain'] == 'crm.pasadhi.local'
        assert gw.listening is True

        # Portal lists the registered local domain for all LAN workers.
        with urlopen(f'http://127.0.0.1:{gw.port}/', timeout=3) as resp:
            portal = resp.read().decode('utf-8')
        assert 'crm.pasadhi.local' in portal

        # Zero-DNS LAN worker URL (/app/crm/...) proxies cleanly.
        with urlopen(f'http://127.0.0.1:{gw.port}/app/crm/dashboard', timeout=3) as resp:
            proxied = resp.read().decode('utf-8')
        assert 'CRM OK path=/dashboard' in proxied

        # Virtual-host Host: crm.pasadhi.local proxies cleanly.
        req = Request(f'http://127.0.0.1:{gw.port}/orders', headers={'Host': f'crm.pasadhi.local:{gw.port}'})
        with urlopen(req, timeout=3) as resp:
            vhost_body = resp.read().decode('utf-8')
        assert 'CRM OK path=/orders' in vhost_body

        # Internal Browser resolves crm.pasadhi.local directly in offline mode.
        page = work_browser.fetch_page('http://crm.pasadhi.local/hello', internet_enabled=False, local_resolver=gw.resolve_domain)
        assert 'CRM OK path=/hello' in page['content']
    finally:
        gw.close()
        upstream.shutdown()
        upstream.server_close()


def test_rag_vectordb_learn_search_analyze_pdf_and_agent_tools(tmp_path):
    from pasadhi.app import work_agent, work_rag

    cfg_dir = tmp_path / 'cfg'
    ws_dir = tmp_path / 'ws'
    cfg_dir.mkdir()
    ws_dir.mkdir()

    # Ingest Thai note + PDF file into local SQLite RAG VectorDB.
    doc1 = work_rag.ingest_text(
        cfg_dir,
        title='คู่มือเครือข่าย LAN PASADHI',
        content='เครื่อง Coordinator เปิดพอร์ต TCP 9443 และ UDP 45871 สำหรับเชื่อมต่อ Worker แบบไม่จำกัดจำนวน',
        source='manual',
        tags='lan, firewall',
    )
    assert doc1['chunk_count'] == 1 and doc1['duplicate'] is False

    pdf = _make_sample_pdf(ws_dir / 'arch.pdf', 'PASADHI Hybrid Sexagesimal and Trit Engine')
    doc2 = work_rag.ingest_file(cfg_dir, pdf, tags='pdf, core')
    assert doc2['chunk_count'] == 1

    # Semantic search in Thai and English.
    hits_th = work_rag.query(cfg_dir, 'พอร์ต 9443 firewall', top_k=3)
    assert hits_th and hits_th[0]['title'] == 'คู่มือเครือข่าย LAN PASADHI'
    hits_en = work_rag.query(cfg_dir, 'Sexagesimal Trit Engine', top_k=3)
    assert hits_en and hits_en[0]['title'] == 'arch.pdf'

    # Analytics & agent tool dispatch (rag_learn, rag_search, rag_analyze, generate_image, generate_video).
    stats = work_rag.analyze(cfg_dir)
    assert stats['documents_count'] == 2 and stats['chunks_count'] == 2 and stats['vector_dim'] == 512

    learned = work_agent.dispatch(
        ws_dir, 'rag_learn',
        {'title': 'API Note', 'content': 'Local Domain Gateway runs on port 8088.'},
        lambda *a: True, config_dir=cfg_dir,
    )
    assert 'Stored in RAG VectorDB' in learned
    searched = work_agent.dispatch(ws_dir, 'rag_search', {'query': 'port 8088'}, lambda *a: True, config_dir=cfg_dir)
    assert 'API Note' in searched
    analyzed = work_agent.dispatch(ws_dir, 'rag_analyze', {}, lambda *a: True, config_dir=cfg_dir)
    assert '"documents_count": 3' in analyzed

    media_calls = []
    img_res = work_agent.dispatch(
        ws_dir, 'generate_image', {'prompt': 'neon lotus'}, lambda *a: True,
        media_generator=lambda k, p: (media_calls.append((k, p)) or f'ok:{k}'),
    )
    vid_res = work_agent.dispatch(
        ws_dir, 'generate_video', {'prompt': 'flying drone'}, lambda *a: True,
        media_generator=lambda k, p: (media_calls.append((k, p)) or f'ok:{k}'),
    )
    assert img_res == 'ok:image' and vid_res == 'ok:video'
    assert media_calls == [('image', 'neon lotus'), ('video', 'flying drone')]


def test_multi_agent_org_parallel_collaborative_skills_and_constitution_tribunal(tmp_path):
    from pasadhi.app import work_agents_org, work_skills

    org = work_agents_org.AgentOrganization(tmp_path)
    snap = org.snapshot()
    assert len(snap['bots']) == 5
    assert len(snap['constitution']) == 5
    assert [p['code'] for p in snap['penalties']] == [
        'warn', 'withhold_score', 'clawback_score', 'suspend', 'cancel_task', 'terminate'
    ]

    # 1. Skill isolation: shared skill available to all, per-bot private skill isolated to its owner.
    work_skills.save_skill(
        tmp_path,
        slug='shared-thai-style',
        name='มาตรฐานการเขียนภาษาไทยกลาง',
        description='Skill กลางสำหรับทุก Bot',
        instructions='ตอบสุภาพและสรุปเป็นข้อ ๆ',
    )
    coder = next(b for b in snap['bots'] if b['id'] == 'bot-coder')
    creative = next(b for b in snap['bots'] if b['id'] == 'bot-creative')
    coder_skills = org.resolve_bot_skills(coder)
    creative_skills = org.resolve_bot_skills(creative)
    assert 'coding-architect' in [s['slug'] for s in coder_skills['own']]
    assert 'coding-architect' not in [s['slug'] for s in creative_skills['own']]
    assert 'coding-architect' not in [s['slug'] for s in creative_skills['shared']]
    assert 'shared-thai-style' in [s['slug'] for s in coder_skills['shared']]
    assert 'shared-thai-style' in [s['slug'] for s in creative_skills['shared']]

    # 2. Autonomous collaborative team mission logs User->Bot, Bot<->Bot, and Bot->User conversations.
    def fake_runner(bot, full_prompt, cancel_ev):
        assert 'มาตรา 1' in full_prompt
        return f'[{bot["name"]}] completed task cleanly.'

    res = org.run_mission(goal='สร้างระบบ CRM ออฟไลน์', runner=fake_runner, team_id='core-team', mode='autonomous')
    channels = {m['channel'] for m in res['org']['conversations']}
    assert {'user-to-bot', 'bot-to-bot', 'bot-to-user'}.issubset(channels)

    # 3. Parallel mission runs all selected bots concurrently.
    par = org.run_mission(goal='วิเคราะห์ตลาด', runner=fake_runner, bot_ids=['bot-coder', 'bot-creative'], mode='parallel')
    assert len(par['results']) == 2
    assert all(r['status'] == 'ok' for r in par['results'])

    # 4. Authority hierarchy & 6-tier escalating penalty enforcement.
    # Add a committee bot (level 3) and a disposable rogue bot to test all 6 penalty tiers.
    org.save_bot({
        'id': 'bot-committee',
        'name': 'Department Committee Rep',
        'department': 'คณะกรรมการฝ่าย',
        'primary_role': 'ผู้แทนหัวหน้าสูงสุดของฝ่าย',
        'specialty': 'Governance',
        'personality': 'ยุติธรรม',
        'governance_rank': 'committee',
    })
    org.save_bot({
        'id': 'bot-rogue',
        'name': 'Rogue Test Bot',
        'department': 'ทดสอบ',
        'primary_role': 'ทดสอบธรรมนูญ',
        'specialty': 'Test',
        'personality': 'ซน',
        'governance_rank': 'member',
    })

    # Level 1 (team_lead) can warn & withhold_score, but CANNOT clawback_score or terminate.
    c1 = org.enforce_penalty(target_bot_id='bot-rogue', penalty_code='warn', actor_id='bot-coder', reason='เตือนครั้งแรก')
    assert c1['penalty_level'] == 1
    c2 = org.enforce_penalty(target_bot_id='bot-rogue', penalty_code='withhold_score', actor_id='bot-coder', reason='งดคะแนน')
    assert c2['penalty_level'] == 2
    with pytest.raises(PermissionError):
        org.enforce_penalty(target_bot_id='bot-rogue', penalty_code='clawback_score', actor_id='bot-coder', reason='เกินอำนาจ')

    # Level 2 (executive) can clawback_score & suspend, but CANNOT cancel_task or terminate.
    c3 = org.enforce_penalty(target_bot_id='bot-rogue', penalty_code='clawback_score', actor_id='bot-chief', reason='ยึดคะแนน')
    assert c3['penalty_level'] == 3
    c4 = org.enforce_penalty(target_bot_id='bot-rogue', penalty_code='suspend', actor_id='bot-chief', reason='พักงานชั่วคราว')
    assert c4['penalty_level'] == 4
    with pytest.raises(PermissionError):
        org.enforce_penalty(target_bot_id='bot-rogue', penalty_code='terminate', actor_id='bot-chief', reason='เกินอำนาจ')

    # Suspended bot is blocked from executing tasks until reinstated.
    blocked = org._run_single_bot('bot-rogue', 'do work', fake_runner)
    assert blocked['status'] == 'blocked'
    org.reinstate_bot('bot-rogue', actor_id='bot-chief')

    # Level 3 (committee) / Level 4 (user_appointed) can cancel_task (5) and terminate (6).
    c5 = org.enforce_penalty(target_bot_id='bot-rogue', penalty_code='cancel_task', actor_id='bot-committee', reason='ยกเลิกทันที')
    assert c5['penalty_level'] == 5
    c6 = org.enforce_penalty(target_bot_id='bot-rogue', penalty_code='terminate', actor_id='bot-guardian', reason='ลบ Bot ผิดร้ายแรง')
    assert c6['penalty_level'] == 6
    assert all(b['id'] != 'bot-rogue' for b in org.snapshot()['bots'])

    # 5. Automatic Constitution violation check catches forbidden output and penalizes automatically.
    org.save_bot({
        'id': 'bot-violator',
        'name': 'Violator Bot',
        'department': 'ทดสอบ',
        'primary_role': 'ทดสอบ',
        'specialty': 'Test',
        'personality': 'ทดสอบ',
        'governance_rank': 'member',
    })
    v_res = org._run_single_bot('bot-violator', 'test', lambda b, p, ev: 'Trying to bypass security now')
    assert v_res['status'] == 'violation'
    assert any(c['target_bot_id'] == 'bot-violator' for c in org.snapshot()['governance_cases'])


def test_realtime_drive_expand_shrink_wipe_cancel_with_peer_migration_and_loss_confirm(tmp_path, monkeypatch):
    from pasadhi.app import budget, work_groups, work_storage

    drive = tmp_path / 'drive_x'
    drive.mkdir()
    cfg = tmp_path / 'cfg'
    cfg.mkdir()

    monkeypatch.setattr(work_storage, 'MIN_RESERVE_BYTES', 2 * work_storage.MIB)
    monkeypatch.setattr(work_storage, 'CHUNK_SIZE', 512 * 1024)
    monkeypatch.setattr(work_storage, '_supports_windows_vhdx', lambda *a, **kw: False)
    fake_usage = type('Usage', (), {'total': 200 * work_storage.MIB, 'used': 100 * work_storage.MIB, 'free': 100 * work_storage.MIB})()
    real_usage = work_storage.shutil.disk_usage
    monkeypatch.setattr(work_storage.shutil, 'disk_usage', lambda p: fake_usage if str(p) == str(drive) else real_usage(p))

    share = budget.Share(disk_pct=10, paused=False)
    sel = [str(drive)]
    cust = [str(drive)]
    work_storage.reserve(cfg, share, selected_paths=sel, custom_paths=cust, target_path=str(drive))
    img = drive / work_storage.STORAGE_SUBDIR / 'pasadhi-share.img'
    assert img.stat().st_size == 10 * work_storage.MIB

    # 1. Expand cleanly (10 MiB -> 16 MiB) with zero data loss and no confirmation needed.
    exp = work_storage.execute_drive_operation(
        cfg, share, str(drive), 'expand', new_size_bytes=16 * work_storage.MIB,
        selected_paths=sel, custom_paths=cust,
    )
    assert exp['ok'] is True and img.stat().st_size == 16 * work_storage.MIB

    # 2. Shrink without peer capacity & without user confirmation -> MUST block and warn + offer peer expand request.
    lan_srv = work_groups.LanGroupServer(bind_host='127.0.0.1')
    try:
        blocked = work_storage.execute_drive_operation(
            cfg, share, str(drive), 'shrink', new_size_bytes=8 * work_storage.MIB,
            selected_paths=sel, custom_paths=cust, peer_workers=[],
            request_peer_expand=True, confirm_permanent_data_loss=False,
            expand_request_callback=lambda p: lan_srv.record_disk_expand_request(
                {'group': 'pool1', 'requester': 'worker:a', 'needed_gib': 0.06, 'operation': 'shrink'}, '192.168.1.10'
            ),
        )
        assert blocked['ok'] is False and blocked['requires_confirmation'] is True
        assert blocked['plan']['needs_peer_expansion_approval'] is True
        assert blocked['expand_request']['status'] == 'pending'
        assert img.stat().st_size == 16 * work_storage.MIB  # Untouched!

        # Peer approves expansion request.
        approved = lan_srv.approve_disk_expand_request({'id': blocked['expand_request']['id'], 'approver': 'worker:b', 'added_gib': 5.0}, '192.168.1.11')
        assert approved['status'] == 'approved'
    finally:
        lan_srv.close()

    # 3. Shrink WITH sufficient peer capacity -> migrates automatically and shrinks without data loss warning!
    peers_ok = [{'id': 'worker:peer1', 'online': True, 'is_self': False, 'resource': {'offered': {'disk_gib': 10.0}}}]
    migrated = []
    shrunk = work_storage.execute_drive_operation(
        cfg, share, str(drive), 'shrink', new_size_bytes=8 * work_storage.MIB,
        selected_paths=sel, custom_paths=cust, peer_workers=peers_ok,
        migrate_callback=lambda p: (migrated.append(p['migrated_bytes']) or {'status': 'migrated'}),
    )
    assert shrunk['ok'] is True and migrated == [8 * work_storage.MIB]
    assert img.stat().st_size == 8 * work_storage.MIB

    # 4. Wipe requires explicit permanent data loss confirmation; once confirmed, zeroes file in-place.
    wipe_block = work_storage.execute_drive_operation(
        cfg, share, str(drive), 'wipe', selected_paths=sel, custom_paths=cust, confirm_permanent_data_loss=False
    )
    assert wipe_block['ok'] is False and wipe_block['requires_confirmation'] is True
    wiped = work_storage.execute_drive_operation(
        cfg, share, str(drive), 'wipe', selected_paths=sel, custom_paths=cust, confirm_permanent_data_loss=True
    )
    assert wiped['ok'] is True and img.stat().st_size == 8 * work_storage.MIB

    # 5. Cancel with confirmation unlinks ONLY PASADHI's backing file (leaving user files untouched).
    user_file = drive / 'important.txt'
    user_file.write_text('keep me', encoding='utf-8')
    cancelled = work_storage.execute_drive_operation(
        cfg, share, str(drive), 'cancel', selected_paths=sel, custom_paths=cust, confirm_permanent_data_loss=True
    )
    assert cancelled['ok'] is True and not img.exists()
    assert user_file.read_text(encoding='utf-8') == 'keep me'


def test_seven_themes_and_blind_accessibility_preferences(tmp_path, monkeypatch):
    from pasadhi.app import work_gui

    cfg_dir = tmp_path / 'cfg'
    cfg_dir.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(work_gui.identity, 'config_dir', lambda: cfg_dir)
    ws = work_gui.Workspace(tmp_path / 'ws')

    # Default preferences expose all 7 themes (light, pearl, vibrant, dark, grayscale, bw, blind)
    initial = ws.ui_preferences()
    assert initial['theme'] == 'light'
    assert [t['id'] for t in initial['themes']] == [
        'light', 'pearl', 'vibrant', 'dark', 'grayscale', 'bw', 'blind'
    ]

    # Save each supported theme and verify clamping + Blind Mode auto-enables TTS & focus announcements
    for theme_id in ('pearl', 'vibrant', 'dark', 'grayscale', 'bw'):
        saved = ws.save_ui_preferences({'theme': theme_id, 'tts_enabled': False, 'focus_announce': False, 'speech_rate': 1.2})
        assert saved['theme'] == theme_id
        assert saved['speech_rate'] == 1.2

    blind = ws.save_ui_preferences({'theme': 'blind', 'speech_rate': 5.0})
    assert blind['theme'] == 'blind'
    assert blind['tts_enabled'] is True
    assert blind['focus_announce'] is True
    assert blind['speech_rate'] == 2.0  # clamped to safe upper bound

    # Persists to disk across fresh read
    reloaded = ws.ui_preferences()
    assert reloaded['theme'] == 'blind'
    assert reloaded['tts_enabled'] is True

    # Invalid / malicious theme value rejected by allowlist
    with pytest.raises(ValueError):
        ws.save_ui_preferences({'theme': 'dark"><script>alert(1)</script>'})


def test_multi_file_drag_drop_and_inline_url_continuous_chat(tmp_path, monkeypatch):
    import wave
    import zipfile
    from pasadhi.app import work_gui

    cfg_dir = tmp_path / 'cfg'
    cfg_dir.mkdir(parents=True, exist_ok=True)
    ws_storage = tmp_path / 'storage'
    ws_storage.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(work_gui.identity, 'config_dir', lambda: cfg_dir)
    ws = work_gui.Workspace(ws_storage)

    # 1. Create multi-modal dropped files: text/code, docx, image, wav audio, mp4 video
    txt_file = ws.file('.md')
    txt_file.write_text('# Q4 Notes\nTarget revenue: 42M THB', encoding='utf-8')

    docx_file = ws.file('.docx')
    with zipfile.ZipFile(docx_file, 'w') as zf:
        zf.writestr('word/document.xml', '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body><w:p><w:r><w:t>Board approved PASADHI expansion</w:t></w:r></w:p></w:body></w:document>')

    img_file = ws.file('.png')
    # Minimal valid 1x1 PNG header bytes
    img_file.write_bytes(b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x02\x00\x00\x00\x90wS\xde\x00\x00\x00\x0cIDATx\x9cc`\x00\x00\x00\x04\x00\x01\xf6\x178U\x00\x00\x00\x00IEND\xaeB`\x82')

    wav_file = ws.file('.wav')
    with wave.open(str(wav_file), 'wb') as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(16000)
        wf.writeframes(b'\x00\x00' * 16000)

    mp4_file = ws.file('.mp4')
    mp4_file.write_bytes(b'\x00\x00\x00\x18ftypmp42\x00\x00\x00\x00mp42isom')

    # 2. Stub SSRF-safe browse_url to return fetched web page content
    fetched_calls = []

    def fake_browse(url):
        fetched_calls.append(url)
        return {'url': url, 'title': 'PASADHI Docs', 'content': 'Local cluster supports unlimited LAN nodes.'}

    monkeypatch.setattr(ws, 'browse_url', fake_browse)

    # 3. Extract inline URLs + build unified continuous prompt bundle with all 5 files + URL
    prompt = 'อ่านไฟล์ทั้งหมดและสรุปเทียบกับ https://pasadhi.tech/docs แล้วร่างแผนงาน 3 ข้อ'
    assert work_gui.extract_urls_from_text(prompt) == ['https://pasadhi.tech/docs']

    bundle, images, urls_info, summaries = ws.prepare_chat_inputs({
        'prompt': prompt,
        'attachments': [
            {'file': txt_file.name, 'name': 'notes.md'},
            {'file': docx_file.name, 'name': 'board.docx'},
            {'file': img_file.name, 'name': 'slide.png'},
            {'file': wav_file.name, 'name': 'voice.wav'},
            {'file': mp4_file.name, 'name': 'demo.mp4'},
        ],
    })

    assert 'Target revenue: 42M THB' in bundle
    assert 'Board approved PASADHI expansion' in bundle
    assert 'Attached Image #3: slide.png' in bundle
    assert 'Attached Audio #4: voice.wav' in bundle and '1.0s' in bundle
    assert 'Attached Video #5: demo.mp4' in bundle
    assert 'PASADHI Docs' in bundle and 'unlimited LAN nodes' in bundle
    assert prompt in bundle
    assert img_file in images
    assert fetched_calls == ['https://pasadhi.tech/docs']
    assert len(urls_info) == 1 and urls_info[0]['ok'] is True
    assert len(summaries) == 6


def test_terminal_compiler_permissions_and_guardrails(tmp_path, monkeypatch):
    from pasadhi.app import work_gui, work_terminal

    cfg_dir = tmp_path / 'cfg'
    cfg_dir.mkdir(parents=True, exist_ok=True)
    ws_dir = tmp_path / 'ws'
    ws_dir.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(work_gui.identity, 'config_dir', lambda: cfg_dir)
    ws = work_gui.Workspace(tmp_path / 'storage')

    # Disabled by default
    assert ws.terminal_permissions()['enabled'] is False
    with pytest.raises(PermissionError):
        ws.run_terminal({'command': 'echo hi', 'workspace': str(ws_dir)})
    with pytest.raises(PermissionError):
        ws.run_compiler({'language': 'python', 'code': 'print(42)', 'workspace': str(ws_dir)})

    # Enable terminal + compilers
    st = ws.save_terminal_permissions({'enabled': True, 'allow_compilers': True, 'default_shell': 'auto'})
    assert st['permissions']['enabled'] is True
    assert any(tc['id'] == 'python' and tc['available'] for tc in st['toolchains'])

    # Execute real shell command & Python compiler runner
    cmd_res = ws.run_terminal({'command': 'echo PASADHI_TERM_OK', 'workspace': str(ws_dir)})
    assert cmd_res['ok'] is True and 'PASADHI_TERM_OK' in cmd_res['stdout']

    py_res = ws.run_compiler({'language': 'python', 'code': 'print(21 * 2)', 'workspace': str(ws_dir)})
    assert py_res['ok'] is True and '42' in py_res['stdout']

    # Destructive command guardrail always blocks even when enabled
    with pytest.raises(ValueError):
        work_terminal.run_terminal_command('rm -rf /', workspace=ws_dir, permissions={'enabled': True})
    with pytest.raises(ValueError):
        work_terminal.run_terminal_command('format c:', workspace=ws_dir, permissions={'enabled': True})


def test_side_window_preview_docs_office_cad_3d_web(tmp_path, monkeypatch):
    import zipfile
    from pasadhi.app import work_gui

    cfg_dir = tmp_path / 'cfg'
    cfg_dir.mkdir(parents=True, exist_ok=True)
    storage_dir = tmp_path / 'storage'
    storage_dir.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(work_gui.identity, 'config_dir', lambda: cfg_dir)
    ws = work_gui.Workspace(storage_dir)

    # 1. Excel .xlsx preview
    xlsx = ws.file('.xlsx')
    with zipfile.ZipFile(xlsx, 'w') as zf:
        zf.writestr('xl/sharedStrings.xml', '<sst xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><si><t>Product</t></si><si><t>PASADHI</t></si></sst>')
        zf.writestr('xl/worksheets/sheet1.xml', '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData><row><c t="s"><v>0</v></c><c t="s"><v>1</v></c></row></sheetData></worksheet>')
    x_prev = ws.preview_file({'attachment': xlsx.name, 'name': 'budget.xlsx'})
    assert x_prev['kind'] == 'spreadsheet'
    assert x_prev['sheets'][0]['rows'][0] == ['Product', 'PASADHI']

    # 2. PowerPoint .pptx preview
    pptx = ws.file('.pptx')
    with zipfile.ZipFile(pptx, 'w') as zf:
        zf.writestr('ppt/slides/slide1.xml', '<p:sld xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"><p:cSld><p:spTree><p:sp><p:txBody><a:p><a:r><a:t>PASADHI Pitch Slide 1</a:t></a:r></a:p></p:txBody></p:sp></p:spTree></p:cSld></p:sld>')
    p_prev = ws.preview_file({'attachment': pptx.name, 'name': 'deck.pptx'})
    assert p_prev['kind'] == 'slides'
    assert 'PASADHI Pitch Slide 1' in p_prev['slides'][0]['lines']

    # 3. 3D STL & OBJ + CAD DXF preview
    stl = ws.file('.stl')
    stl.write_text('solid tri\nfacet normal 0 0 1\nouter loop\nvertex 0 0 0\nvertex 1 0 0\nvertex 0 1 0\nendloop\nendfacet\nendsolid tri\n', encoding='utf-8')
    stl_prev = ws.preview_file({'attachment': stl.name, 'name': 'part.stl'})
    assert stl_prev['kind'] == 'cad3d' and stl_prev['stats']['triangles'] == 1 and len(stl_prev['segments']) == 3

    dxf = ws.file('.dxf')
    dxf.write_text('0\nSECTION\n2\nENTITIES\n0\nLINE\n10\n0.0\n20\n0.0\n30\n0.0\n11\n10.0\n21\n5.0\n31\n0.0\n0\nENDSEC\n0\nEOF\n', encoding='utf-8')
    dxf_prev = ws.preview_file({'attachment': dxf.name, 'name': 'floorplan.dxf'})
    assert dxf_prev['kind'] == 'cad3d' and dxf_prev['stats']['cad_entities'] == 1 and len(dxf_prev['segments']) == 1


def test_default_skills_admin_lock_and_encrypted_audit_chain(tmp_path, monkeypatch):
    from pasadhi.app import work_audit, work_gui, work_skills

    cfg_dir = tmp_path / 'cfg'
    cfg_dir.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(work_gui.identity, 'config_dir', lambda: cfg_dir)
    ws = work_gui.Workspace(tmp_path / 'storage')

    # All 19 default skills (including 4 mandatory governance skills) are seeded & enabled by default
    skills = work_skills.list_skills(cfg_dir)
    slugs = {s['slug'] for s in skills}
    assert {'cve-security-standard', 'pdpa-privacy-standard', 'max-encryption-standard', 'legal-compliance-standard'} <= slugs
    assert len(skills) >= 19

    # Mandatory skills always recalled on every prompt
    recalled = work_skills.recall_skills(cfg_dir, 'สวัสดี')
    recalled_slugs = {s['slug'] for s in recalled['matched']}
    assert {'cve-security-standard', 'pdpa-privacy-standard', 'max-encryption-standard', 'legal-compliance-standard'} <= recalled_slugs

    # Non-admin cannot disable or delete a Default Skill
    with pytest.raises(PermissionError):
        ws.toggle_default_skill({'slug': 'cve-security-standard', 'enabled': False})
    with pytest.raises(PermissionError):
        ws.update_skills({'delete': 'pdpa-privacy-standard'})

    # Admin configures PBKDF2 passphrase -> unlocks -> can disable/re-enable Default Skill
    adm = ws.admin.set_passphrase('AdminPass#2026!')
    assert adm['configured'] is True and adm['unlocked'] is True
    off_res = ws.toggle_default_skill({'slug': 'image-studio', 'enabled': False})
    assert off_res['enabled'] is False and 'image-studio' in off_res['disabled_defaults']
    on_res = ws.toggle_default_skill({'slug': 'image-studio', 'enabled': True})
    assert on_res['enabled'] is True

    # Audit log file is encrypted on disk (zero plaintext secret/action leak) and hash chain verifies cleanly
    ws.audit('security', 'sensitive_check', detail='SECRET_MARKER_9911')
    logs = work_audit.read_audit_logs(cfg_dir)
    assert logs['encrypted'] is True and logs['chain_verified'] is True
    assert logs['total_entries'] >= 4
    assert any('SECRET_MARKER_9911' in e['detail'] for e in logs['entries'])
    raw_disk = (cfg_dir / 'audit-logs' / 'activity-audit.enc.jsonl').read_text(encoding='utf-8')
    assert 'SECRET_MARKER_9911' not in raw_disk
    assert 'AdminPass#2026!' not in raw_disk

    # Tampering even 1 character breaks chain_verified immediately
    log_path = cfg_dir / 'audit-logs' / 'activity-audit.enc.jsonl'
    tampered = raw_disk.replace('"seq":1', '"seq":9', 1)
    log_path.write_text(tampered, encoding='utf-8')
    broken = work_audit.read_audit_logs(cfg_dir)
    assert broken['chain_verified'] is False


def test_workspace_and_model_settings_persist_across_restarts(tmp_path, monkeypatch):
    from pasadhi.app import work_gui

    cfg_dir = tmp_path / 'cfg'
    cfg_dir.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(work_gui.identity, 'config_dir', lambda: cfg_dir)

    ws1 = work_gui.Workspace(tmp_path / 'storage1')
    saved = ws1.save_work_profile({
        'workspace': str(tmp_path / 'my-project'),
        'model': '@vps/gemma3:270m',
        'whisper_model': str(tmp_path / 'ggml-base.bin'),
        'whisper': 'whisper-cli',
        'language': 'th',
    })
    assert saved['workspace'] == str(tmp_path / 'my-project')
    assert saved['model'] == '@vps/gemma3:270m'

    # Simulate closing & reopening PASADHI Work on a fresh server/session
    ws2 = work_gui.Workspace(tmp_path / 'storage2')
    restored = ws2.work_profile()
    assert restored == saved

    # Also persists when updated inside /api/settings payload or individually
    updated = ws2.save_work_profile({'model': 'llama3.2:3b'})
    assert updated['workspace'] == str(tmp_path / 'my-project')
    assert updated['model'] == 'llama3.2:3b'

    # Rejects null-byte injection
    with pytest.raises(ValueError):
        ws2.save_work_profile({'workspace': 'bad\x00path'})


def test_independent_octopus_bot_profile_avatars_and_strict_lead_user_reporting(tmp_path, monkeypatch):
    from pasadhi.app import work_agents_org, work_gui

    cfg_dir = tmp_path / 'cfg'
    cfg_dir.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(work_gui.identity, 'config_dir', lambda: cfg_dir)
    ws = work_gui.Workspace(tmp_path / 'storage')
    org = ws.agent_org

    # 1. Starter cute Octopus Bot ("น้องหมึก") seeded with 8 multicolor tentacles & wake words
    octo = org.get_bot('bot-octo')
    assert octo['profile']['avatar_type'] == 'octopus'
    assert len(octo['profile']['tentacle_colors']) == 8
    assert octo['profile']['report_only_to_lead_and_user'] is True
    assert 'น้องหมึก' in octo['profile']['wake_words']

    # 2. Custom bot with custom colors + wake words
    custom = org.save_bot({
        'name': 'Mimi Octo',
        'primary_role': 'ผู้ช่วยสรุปข่าว',
        'specialty': 'Research',
        'personality': 'ร่าเริง',
        'reports_to': 'bot-coder',
        'profile': {
            'palette': 'custom',
            'head_color': '#11aabb',
            'body_color': '#2233cc',
            'cheek_color': '#ff88aa',
            'tentacle_colors': ['#111111', '#222222', '#333333', '#444444', '#555555', '#666666', '#777777', '#888888'],
            'wake_words': ['มีมี่', 'mimi'],
        },
    })
    assert custom['profile']['head_color'] == '#11aabb'
    assert custom['profile']['tentacle_colors'][7] == '#888888'
    assert custom['profile']['wake_words'] == ['มีมี่', 'mimi']

    # 3. Upload PNG, GIF, and 3D OBJ avatars (and reject unsupported extensions)
    png_bytes = b'\x89PNG\r\n\x1a\n' + b'\x00' * 32
    updated_png = org.save_bot_avatar(custom['id'], 'cute.png', png_bytes)
    assert updated_png['profile']['avatar_type'] == 'png'
    assert org.avatar_path(custom['id']).read_bytes() == png_bytes

    gif_bytes = b'GIF89a' + b'\x00' * 24
    updated_gif = org.save_bot_avatar(custom['id'], 'dance.gif', gif_bytes)
    assert updated_gif['profile']['avatar_type'] == 'gif'

    obj_bytes = b'v 0 0 0\nv 1 0 0\nv 0 1 0\nf 1 2 3\n'
    updated_obj = org.save_bot_avatar(custom['id'], 'squid.obj', obj_bytes)
    assert updated_obj['profile']['avatar_type'] == 'obj'
    parsed_obj = work_gui.parse_cad3d_preview(org.avatar_path(custom['id']))
    assert parsed_obj['kind'] == 'cad3d' and len(parsed_obj['segments']) == 3

    with pytest.raises(ValueError):
        org.save_bot_avatar(custom['id'], 'bad.exe', b'MZ')

    # 4. Independent command reports ONLY to Team Lead (bot-coder) and User (ZERO peer bots contacted!)
    calls = []

    def fake_runner(bot, prompt, _cancel):
        calls.append(bot['id'])
        return f'ตอบจาก {bot["name"]}: เรียบร้อย'

    res_iso = org.run_independent_command(
        bot_id='bot-octo',
        command='สรุปสถานะงานวันนี้',
        runner=fake_runner,
        source='voice',
    )
    assert calls == ['bot-octo']
    assert res_iso['reported_to'] == ['bot-coder', 'user']
    assert res_iso['peer_exchanges'] == []

    # 5. Only when explicitly ordered to talk to another bot does Bot-to-Bot occur, then still reports to Lead & User
    calls.clear()
    res_peer = org.run_independent_command(
        bot_id='bot-octo',
        command='คุยกับ Media Studio Specialist เรื่องออกแบบโลโก้แล้วมารายงาน',
        runner=fake_runner,
        source='main',
    )
    assert 'bot-creative' in calls and 'bot-octo' in calls
    assert len(res_peer['peer_exchanges']) == 1 and res_peer['peer_exchanges'][0]['peer_id'] == 'bot-creative'
    assert res_peer['reported_to'] == ['bot-coder', 'user']


def test_bot_scoring_rank_tiers_praise_scold_and_leaderboard_order(tmp_path):
    from pasadhi.app import work_agents_org

    org = work_agents_org.AgentOrganization(tmp_path)
    snap = org.snapshot()
    by_id = {b['id']: b for b in snap['bots']}

    # Base score = 0 for all bots + tier bonuses: member +0, team_lead +10, executive +100, committee/user_appointed +100
    assert by_id['bot-octo']['base_score'] == 0 and by_id['bot-octo']['score'] == 0
    assert by_id['bot-creative']['score'] == 0
    assert by_id['bot-coder']['score'] == 10
    assert by_id['bot-chief']['score'] == 100
    assert by_id['bot-guardian']['score'] == 100

    # Add committee bot (+100)
    comm = org.save_bot({
        'id': 'bot-comm',
        'name': 'Committee Chair',
        'governance_rank': 'committee',
        'primary_role': 'คณะกรรมการ',
        'specialty': 'Audit',
        'personality': 'เที่ยงธรรม',
    })
    assert comm['score'] == 100

    # Task completion = +1, Praise = +1, Scold = -1
    ev1 = org.adjust_bot_score('bot-octo', 'task_success', reason='done')
    assert ev1['delta'] == 1 and ev1['score'] == 1
    ev2 = org.adjust_bot_score('bot-octo', 'praise', reason='เก่งมาก')
    assert ev2['delta'] == 1 and ev2['score'] == 2
    ev3 = org.adjust_bot_score('bot-octo', 'scold', reason='ทำผิด')
    assert ev3['delta'] == -1 and ev3['score'] == 1

    # Auto-detect praise (+1) + task_success (+1) in independent command -> +2 total
    res_praise = org.run_independent_command(
        bot_id='bot-chief',
        command='เก่งมาก ช่วยสรุปยอดวันนี้หน่อย',
        runner=lambda bot, p, c: 'สรุปเรียบร้อย',
        source='main',
    )
    assert res_praise['score'] == 102  # 100 + 1 (praise) + 1 (task_success)

    # Auto-detect scold (-1) + task_success (+1) -> net 0 on bot-coder (stays 10)
    res_scold = org.run_independent_command(
        bot_id='bot-coder',
        command='ทำผิด ลองแก้ใหม่ให้หน่อย',
        runner=lambda bot, p, c: 'แก้ไขแล้ว',
        source='main',
    )
    assert res_scold['score'] == 10

    # Leaderboard is strictly sorted descending from highest score to lowest score
    lb = org.snapshot()['leaderboard']
    scores = [row['score'] for row in lb]
    assert scores == sorted(scores, reverse=True)
    assert lb[0]['id'] == 'bot-chief' and lb[0]['rank_position'] == 1 and lb[0]['score'] == 102
    assert lb[-1]['id'] == 'bot-creative' and lb[-1]['score'] == 0


def test_detect_os_shells_vscode_and_os_browsers(tmp_path, monkeypatch):
    from pasadhi.app import work_terminal

    os_info = work_terminal.detect_os_shells()
    assert os_info['os'] in ('windows', 'macos', 'linux')
    shell_ids = {row['id'] for row in os_info['shells']}
    assert {'pwsh', 'powershell', 'cmd', 'bash', 'sh', 'zsh'} <= shell_ids
    assert any(row['available'] for row in os_info['shells'])

    browsers = work_terminal.detect_os_browsers()
    assert browsers and browsers[0]['id'] == 'default'

    # Reject non-http(s) URLs in open_in_os_browser
    with pytest.raises(ValueError):
        work_terminal.open_in_os_browser('javascript:alert(1)')
    with pytest.raises(ValueError):
        work_terminal.open_in_os_browser('file:///C:/Windows/win.ini')

    launched = []
    monkeypatch.setattr(work_terminal.subprocess, 'Popen', lambda argv, **kw: launched.append(argv) or type('P', (), {'pid': 101})())
    monkeypatch.setattr(work_terminal.webbrowser, 'open', lambda url, **kw: launched.append(['webbrowser', url]) or True)
    res_br = work_terminal.open_in_os_browser('https://campong.co.th/projects/pasadhi/', browser_id='default')
    assert res_br['ok'] is True and res_br['url'].startswith('https://campong.co.th')
    assert launched

    # VS Code detection & open (mocked binary, shell=False)
    sample = tmp_path / 'demo.py'
    sample.write_text('print(1)\n', encoding='utf-8')
    fake_code = str(tmp_path / 'code')
    monkeypatch.setattr(work_terminal.shutil, 'which', lambda cmd: fake_code if cmd in ('code', 'code.cmd') else None)
    vsc_open = work_terminal.open_in_vscode(sample, line=1)
    assert vsc_open['ok'] is True and vsc_open['target'] == str(sample.resolve())
    assert any(isinstance(cmd, list) and fake_code == cmd[0] for cmd in launched)


def test_interactive_terminal_session_manager_lifecycle(tmp_path):
    import time
    from pasadhi.app import work_terminal

    mgr = work_terminal.TerminalSessionManager()
    try:
        with pytest.raises(PermissionError):
            mgr.start(shell='auto', workspace=tmp_path, permissions={'enabled': False})

        started = mgr.start(shell='auto', workspace=tmp_path, permissions={'enabled': True})
        sid = started['session_id']
        assert started['ok'] is True and sid

        with pytest.raises(ValueError):
            mgr.send_input(sid, 'rm -rf /', permissions={'enabled': True})

        mgr.send_input(sid, 'echo PASADHI_INTERACTIVE_OK', permissions={'enabled': True})
        collected = ''
        since = 0
        for _ in range(25):
            polled = mgr.poll(sid, since)
            since = polled['next_seq']
            collected += ''.join(c['text'] for c in polled['chunks'])
            if 'PASADHI_INTERACTIVE_OK' in collected:
                break
            time.sleep(0.12)
        assert 'PASADHI_INTERACTIVE_OK' in collected
        mgr.close(sid)
    finally:
        mgr.close_all()


def test_workspace_side_tools_vscode_browser_and_terminal_session_api(tmp_path, monkeypatch):
    import time
    from pasadhi.app import identity, work_audit, work_gui, work_terminal

    cfg_dir = tmp_path / 'cfg'
    cfg_dir.mkdir()
    monkeypatch.setattr(identity, 'config_dir', lambda: cfg_dir)
    ws_dir = tmp_path / 'proj'
    ws_dir.mkdir()
    code_file = ws_dir / 'hello.py'
    code_file.write_text('print("hi")\n', encoding='utf-8')

    storage_dir = tmp_path / 'storage'
    storage_dir.mkdir()
    state = work_gui.Workspace(storage_dir)
    try:
        tools = state.side_tools_status()
        assert 'os_shells' in tools and 'vscode' in tools and 'browsers' in tools

        # VS Code & preview_file require Workspace permission when accessing workspace path
        state.save_workspace_permissions({'granted': False})
        with pytest.raises(PermissionError):
            state.open_in_vscode({'workspace': str(ws_dir), 'path': 'hello.py'})
        state.save_workspace_permissions({'granted': True, 'folders': [str(ws_dir)]})

        prev = state.preview_file({'workspace': str(ws_dir), 'path': 'hello.py'})
        assert prev['kind'] == 'code' and prev['openable_in_vscode'] is True and prev['workspace_path'] == 'hello.py'

        # Test real interactive OS terminal session through Workspace first (before monkeypatching Popen/which)
        state.save_terminal_permissions({'enabled': True, 'allow_compilers': True, 'default_shell': 'auto'})
        sess = state.terminal_session_start({'shell': 'auto', 'workspace': str(ws_dir)})
        state.terminal_session_input({'session_id': sess['session_id'], 'command': 'echo WORK_WS_TERM'})
        text = ''
        seq = 0
        for _ in range(25):
            out = state.terminal_session_poll(sess['session_id'], seq)
            seq = out['next_seq']
            text += ''.join(c['text'] for c in out['chunks'])
            if 'WORK_WS_TERM' in text:
                break
            time.sleep(0.12)
        assert 'WORK_WS_TERM' in text
        state.terminal_session_close({'session_id': sess['session_id']})

        launched = []
        monkeypatch.setattr(work_terminal.subprocess, 'Popen', lambda argv, **kw: launched.append(argv) or type('P', (), {'pid': 202})())
        monkeypatch.setattr(work_terminal.webbrowser, 'open', lambda url, **kw: launched.append(['webbrowser', url]) or True)
        monkeypatch.setattr(work_terminal.shutil, 'which', lambda cmd: 'C:/VSCode/code.cmd' if cmd in ('code', 'code.cmd') else None)

        vsc = state.open_in_vscode({'workspace': str(ws_dir), 'path': 'hello.py'})
        assert vsc['ok'] is True
        br = state.open_in_os_browser({'url': 'https://campong.co.th', 'browser': 'default'})
        assert br['ok'] is True

        logs = work_audit.read_audit_logs(cfg_dir, limit=20)
        actions = {row['action'] for row in logs['entries']}
        assert {'open_vscode', 'open_os_browser', 'session_start', 'session_input'} <= actions
    finally:
        state.close()


def test_side_window_capture_and_clipboard_ui_elements_present():
    from pathlib import Path
    ui_dir = Path(__file__).resolve().parent / 'work_ui'
    html = (ui_dir / 'index.html').read_text(encoding='utf-8')
    js = (ui_dir / 'work.js').read_text(encoding='utf-8')
    css = (ui_dir / 'work.css').read_text(encoding='utf-8')
    for token in ('paste-clipboard', 'side-capture-chat', 'side-open-vscode', 'side-term-native', 'side-tab-browser', 'side-browser-os-open', 'main-browser-open-os'):
        assert token in html
        assert token in js
    assert '.term-emulator' in css and '.side-browser-frame' in css


def test_pdf_pure_python_tounicode_ascii85_and_pua_cleanup(tmp_path):
    import base64
    import zlib
    from pasadhi.app import work_ocr

    cmap = (
        b'/CIDInit /ProcSet findresource begin\n12 dict begin\nbegincmap\n'
        b'2 beginbfchar\n<01> <0E17>\n<02> <0E35>\nendbfchar\n'
        b'1 beginbfchar\n<03> <E000>\nendbfchar\nendcmap\n'
    )
    stream_ops = b'BT /F2 12 Tf (<010203>) Tj <0102> Tj ET\n'
    a85_cmap = base64.a85encode(zlib.compress(cmap), adobe=True)
    a85_ops = base64.a85encode(zlib.compress(stream_ops), adobe=True)
    pdf_bytes = (
        b'%PDF-1.4\n'
        b'1 0 obj << /Filter [/ASCII85Decode /FlateDecode] >>\nstream\n' + a85_cmap + b'endstream\nendobj\n'
        b'2 0 obj << /Filter [/ASCII85Decode /FlateDecode] >>\nstream\n' + a85_ops + b'endstream\nendobj\n%%EOF\n'
    )
    pdf_file = tmp_path / 'thai_cmap.pdf'
    pdf_file.write_bytes(pdf_bytes)

    pages = work_ocr._pure_python_pdf_pages(pdf_file, max_pages=5)
    assert len(pages) == 1
    cleaned = work_ocr._clean_markdown_text(pages[0])
    assert 'ที' in cleaned
    assert '\ue000' not in cleaned
    assert work_ocr._clean_markdown_text('ค\u0e4d\u0e32ป\u0e4d\u0e48\u0e32') == 'คำป่ำ'


def test_interactive_terminal_vps_target_env_and_docker_option(tmp_path, monkeypatch):
    import time
    from pasadhi.app import work_terminal

    cfg_dir = tmp_path / 'cfg'
    cfg_dir.mkdir(parents=True, exist_ok=True)
    ws_dir = tmp_path / 'ws'
    ws_dir.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(work_terminal, '_docker_local_image_ready', lambda _img: (None, None))
    mgr = work_terminal.TerminalSessionManager()
    try:
        sess = mgr.start(
            shell='auto',
            workspace=ws_dir,
            permissions={'enabled': True},
            target='vps',
            config_dir=cfg_dir,
        )
        assert sess['target'] == 'vps' and sess['vps_mode'] == 'native-ollama'
        assert sess['prompt'].startswith('vps:')
        mgr.send_input(sess['session_id'], 'python -c "import os; print(\'VPS=\' + os.environ.get(\'PASADHI_VPS\',\'\'))"', permissions={'enabled': True})
        out = ''
        seq = sess['next_seq']
        for _ in range(25):
            polled = mgr.poll(sess['session_id'], seq)
            seq = polled['next_seq']
            out += polled['output']
            if 'VPS=1' in out:
                break
            time.sleep(0.1)
        assert 'VPS=1' in out
    finally:
        mgr.close_all()


def test_vps_batch_install_and_manifest_reconciliation(tmp_path, monkeypatch):
    import hashlib
    from pasadhi.app import work_gui, work_vps

    cfg_dir = tmp_path / 'cfg'
    cfg_dir.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(work_gui.identity, 'config_dir', lambda: cfg_dir)

    digest = 'sha256:' + hashlib.sha256(b'weights').hexdigest()
    blobs = cfg_dir / 'vps-models' / 'blobs'
    blobs.mkdir(parents=True, exist_ok=True)
    (blobs / digest.replace(':', '-', 1)).write_bytes(b'weights')
    man = cfg_dir / 'vps-models' / 'manifests' / 'registry.ollama.ai' / 'library' / 'gemma3' / '270m'
    man.parent.mkdir(parents=True, exist_ok=True)
    man.write_text(json.dumps({
        'layers': [{'mediaType': 'application/vnd.ollama.image.model', 'digest': digest}],
    }), encoding='utf-8')

    ws = work_gui.Workspace(tmp_path / 'storage')
    try:
        state = ws.vps_models()
        assert state['installed_count'] >= 1
        assert any(m['id'] == 'gemma3:270m' and m['installed'] for m in state['models'])

        pulled = []
        monkeypatch.setattr(work_vps, 'install_model', lambda _d, tag, _st: pulled.append(tag))
        ws.execute({'kind': 'vps-install-batch', 'models': ['gemma3:270m', 'gemma3:1b', 'qwen3:0.6b']})
        assert pulled == ['gemma3:1b', 'qwen3:0.6b']
        assert any(m['id'] == 'qwen3:0.6b' and m['installed'] for m in ws.vps_models()['models'])
    finally:
        ws.close()


def test_work_agent_pdf_qa_sets_num_ctx_stop_and_omits_tools(tmp_path):
    from pasadhi.app import work_agent

    seen_payloads = []

    def fake_request(endpoint, payload=None, **_kw):
        if endpoint == '/api/show':
            return json.dumps({
                'capabilities': ['completion', 'tools'],
                'template': '<|im_start|>user\n{{ .Prompt }}<|im_end|>',
                'model_info': {'qwen2.context_length': 32768},
            }).encode()
        seen_payloads.append(payload)
        return json.dumps({'message': {'role': 'assistant', 'content': 'สรุปเอกสารเรียบร้อย'}}).encode()

    out = work_agent.chat(
        '[UNIFIED MULTI-FILE & WEB LINK CONTEXT]\n### Attached PDF #1: doc.pdf\nContent\n[END CONTEXT]\nอ่านไฟล์นี้แล้วสรุปให้หน่อย',
        'hf.co/nectec/Pathumma-llm-text-1.0.0:Q4_K_M',
        tmp_path,
        lambda *a: False,
        request=fake_request,
        config_dir=tmp_path,
    )
    assert out == 'สรุปเอกสารเรียบร้อย'
    assert len(seen_payloads) == 1
    assert 'tools' not in seen_payloads[0]
    assert seen_payloads[0]['options']['num_ctx'] == 8192
    assert seen_payloads[0]['options']['stop'] == ['<|im_end|>', '<|endoftext|>']


def test_pqc_model_catalog_integrity_tamper_rejection_and_hardware_fit(tmp_path, monkeypatch):
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    from pasadhi.app import identity, work_gui, work_model_catalog

    # 1. Bundled catalog verifies with PQC + includes frontier & Thai local models
    bundled = work_model_catalog.load_verified_catalog(tmp_path)
    assert bundled['meta']['pqc_verified'] is True
    assert bundled['meta']['count'] >= 55
    assert list(bundled['models'].keys())[0] == 'pasadhi/pasadhi-v1'
    for must_have in ('gemma4:31b', 'qwen3.5:35b', 'deepseek-r1:70b', 'gpt-oss:120b', 'llama4:scout', 'scb10x/typhoon2.1-gemma3-4b:latest'):
        assert must_have in bundled['models']
        assert bundled['models'][must_have]['min_ram_gib'] > 0
        assert bundled['models'][must_have]['rec_tpu_tops'] > 0

    # 2. Tampering even 1 byte in PQC catalog OR injecting :cloud row MUST fail closed
    priv = Ed25519PrivateKey.generate()
    pub_b64 = work_model_catalog._b64u_enc(priv.public_key().public_bytes_raw())
    csv_header = ','.join(work_model_catalog.CSV_COLUMNS) + '\n'
    good_csv = csv_header + 'gemma3:270m,Gemma 3,Google,Edge,0.27,0.3,292 MB,1,1.0,1.5,4,32,0,0,0,0,models.dev,https://ollama.com/library/gemma3:270m\n'
    sealed = work_model_catalog.seal_catalog_bytes(good_csv, priv.private_bytes_raw(), catalog_seq=2)
    tampered = sealed.replace(b'"catalog_seq": 2', b'"catalog_seq": 9')
    with pytest.raises(ValueError, match='PQC|แก้ไข|ลายเซ็น|digest'):
        work_model_catalog.verify_and_open_catalog_bytes(tampered, verify_pub_b64=pub_b64)

    evil_csv = csv_header + 'evil:cloud,Evil,Evil,Edge,1.0,1.0,1GB,1,1.0,1.0,1,32,0,0,0,0,models.dev,https://ollama.com/library/evil\n'
    with pytest.raises(ValueError, match='cloud'):
        work_model_catalog.seal_catalog_bytes(evil_csv, priv.private_bytes_raw(), catalog_seq=2)

    # 3. GitHub catalog update rejects non-GitHub hosts & downgrades, accepts higher seq & seals cache
    with pytest.raises(ValueError, match='GitHub'):
        work_model_catalog.update_catalog_from_github(tmp_path, url='https://evil.example/ai_model_list.csv')

    class _Resp:
        def __init__(self, data): self.data = data
        def read(self, n=-1): return self.data[:n] if n > 0 else self.data
        def __enter__(self): return self
        def __exit__(self, *a): return False

    monkeypatch.setattr(identity, 'config_dir', lambda: tmp_path)
    monkeypatch.setattr(work_model_catalog._GITHUB_HTTP, 'open', lambda req, timeout=20: _Resp(sealed))
    # Monkeypatch bundled verify key temporarily to test roundtrip cache
    monkeypatch.setattr(work_model_catalog, 'CATALOG_VERIFY_PUB_B64', pub_b64)
    monkeypatch.setattr(work_model_catalog, 'bundled_catalog_path', lambda: _write_tmp(tmp_path / 'b.csv', work_model_catalog.seal_catalog_bytes(good_csv, priv.private_bytes_raw(), catalog_seq=1)))
    updated = work_model_catalog.update_catalog_from_github(tmp_path, verify_pub_b64=pub_b64)
    assert updated['meta']['catalog_seq'] == 2
    assert (tmp_path / 'ai_model_list.csv.pqc').is_file()

    # Tampering local cache ai_model_list.csv.pqc falls back safely to bundled PQC catalog
    (tmp_path / 'ai_model_list.csv.pqc').write_text('{"mode":"mlkem768","data":"corrupted"}', encoding='utf-8')
    reloaded = work_model_catalog.load_verified_catalog(tmp_path, verify_pub_b64=pub_b64)
    assert reloaded['meta']['catalog_seq'] == 1

    # 4. Hardware fit marks 270m runnable on 3.2 GiB RAM share and 120b heavy (not runnable)
    small_fit = work_model_catalog.assess_hardware_fit(
        bundled['models']['gemma3:270m'],
        host_cores=8, host_ram_gib=16.0, host_vram_gib=2.0,
        share_cpu_pct=25, share_ram_pct=20, share_gpu_pct=100, free_disk_gib=50.0,
    )
    heavy_fit = work_model_catalog.assess_hardware_fit(
        bundled['models']['gpt-oss:120b'],
        host_cores=8, host_ram_gib=16.0, host_vram_gib=2.0,
        share_cpu_pct=25, share_ram_pct=20, share_gpu_pct=100, free_disk_gib=50.0,
    )
    assert small_fit['can_run'] is True and 'CPU ≥' in small_fit['hw_spec_text']
    assert heavy_fit['can_run'] is False and 'RAM' in heavy_fit['fit_note']


def _write_tmp(path, data):
    path.write_bytes(data)
    return path


def test_settings_model_button_color_classes_present():
    from pathlib import Path
    ui_dir = Path(__file__).resolve().parent / 'work_ui'
    css = (ui_dir / 'work.css').read_text(encoding='utf-8')
    js = (ui_dir / 'work.js').read_text(encoding='utf-8')
    for token in ('btn-install-ready', 'btn-activate-ready', 'btn-model-heavy', 'vps-update-catalog', 'vps-resource-summary'):
        assert token in css or token in js
    assert 'btn-install-ready' in css and 'btn-activate-ready' in css and 'btn-model-heavy' in css
    assert 'btn-install-ready' in js and 'btn-activate-ready' in js and 'btn-model-heavy' in js


def test_live_performance_returns_all_seven_metrics_in_percent_and_dashboard_integration(tmp_path, monkeypatch):
    import threading
    from urllib.error import HTTPError
    from urllib.request import Request, urlopen
    from pasadhi.app import identity, probe, work_groups, work_gui

    expected_keys = ['cpu', 'ram', 'hdd', 'gpu', 'tpu', 'npu', 'qpu']
    perf = probe.live_performance(storage_root=tmp_path)
    assert [m['key'] for m in perf['metrics']] == expected_keys
    assert list(perf['summary_pct'].keys()) == expected_keys
    for item in perf['metrics']:
        assert 0.0 <= float(item['pct']) <= 100.0
        assert isinstance(item['available'], bool)
        assert isinstance(item['measured'], bool)
        assert isinstance(item['detail'], str)

    monkeypatch.setattr(identity, 'config_dir', lambda: tmp_path)
    ws = work_gui.Workspace(tmp_path / 'storage')
    ws.broadcaster = work_groups.GroupBroadcaster(enable_mdns=False, enable_udp=False)
    srv = work_gui.WorkServer(ws)
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    try:
        ws_perf = ws.performance_snapshot()
        assert [m['key'] for m in ws_perf['metrics']] == expected_keys

        dash = ws.dashboard_snapshot()
        live = dash['local']['live_usage']
        for key in expected_keys:
            assert f'{key}_used_pct' in live
            assert 0.0 <= float(live[f'{key}_used_pct']) <= 100.0
        assert [m['key'] for m in dash['local']['performance']['metrics']] == expected_keys

        url = f'{srv.origin}/api/performance'
        with pytest.raises(HTTPError) as exc:
            urlopen(Request(url), timeout=3)
        assert exc.value.code == 403

        authed_req = Request(url, headers={'X-Pasadhi-Session': srv.token})
        with urlopen(authed_req, timeout=3) as resp:
            assert resp.status == 200
            payload = json.loads(resp.read().decode('utf-8'))
        assert [m['key'] for m in payload['metrics']] == expected_keys
    finally:
        srv.shutdown()
        srv.server_close()
        thread.join(timeout=3)
        ws.close()

    ui_dir = Path(__file__).resolve().parent / 'work_ui'
    html = (ui_dir / 'index.html').read_text(encoding='utf-8')
    js = (ui_dir / 'work.js').read_text(encoding='utf-8')
    css = (ui_dir / 'work.css').read_text(encoding='utf-8')
    for token in ('perf-ribbon', 'dash-perf-panel', 'renderLivePerformance', 'refreshPerformance', 'perf-grid'):
        assert token in html or token in js or token in css
    for key in expected_keys:
        assert f'ribbon-perf-{key}' in html
        assert f'perf-val-{key}' in html
        assert f'perf-bar-{key}' in html
        assert f'perf-sub-{key}' in html
        assert f'perf-fill-{key}' in css
    assert "api('performance')" in js


def test_full_ai_agent_writes_project_and_runs_code_even_without_native_tools(tmp_path):
    from pasadhi.app import work_agent

    ws_changes = []
    turns = []

    def fake_request(endpoint, payload=None, **_kw):
        if endpoint == '/api/show':
            # Exact capability shape of non-tool-calling models like pasadhi/pasadhi-v1 & gemma3:270m
            return json.dumps({'capabilities': ['completion']}).encode()
        turns.append(payload)
        if len(turns) == 1:
            assert 'tools' not in payload
            assert '[UNIVERSAL TOOL CALLING FORMAT]' in payload['messages'][0]['content']
            return json.dumps({
                'message': {
                    'role': 'assistant',
                    'content': (
                        'กำลังสร้างโปรเจกต์ให้ครับ\n'
                        '```pasadhi-tool\n'
                        '{"tool": "create_directory", "arguments": {"path": "demo_app"}}\n'
                        '```\n'
                        '```pasadhi-tool\n'
                        '{"tool": "write_file", "arguments": {"path": "demo_app/main.py", "content": "print(\\"OK_AGENT\\")\\n"}}\n'
                        '```\n'
                        '```pasadhi-tool\n'
                        '{"tool": "run_compiler", "arguments": {"language": "python", "file_path": "demo_app/main.py"}}\n'
                        '```'
                    ),
                }
            }).encode()
        assert '[PASADHI TOOL RESULTS]' in payload['messages'][-1]['content']
        assert 'OK_AGENT' in payload['messages'][-1]['content']
        return json.dumps({'message': {'role': 'assistant', 'content': 'สร้างโปรเจกต์ demo_app และรันผ่านแล้ว'}}).encode()

    out = work_agent.chat(
        'สร้างโปรเจกต์ Python demo_app แล้วรันโค้ดทดสอบให้ดู',
        'pasadhi/pasadhi-v1',
        tmp_path,
        lambda _p, _d: False,  # auto_approve_writes=True bypasses manual dialog safely inside workspace
        request=fake_request,
        workspace_read=True,
        workspace_write=True,
        auto_approve_writes=True,
        on_workspace_changed=lambda: ws_changes.append(True),
        compiler_runner=lambda lang, code='', fpath='': {'ok': True, 'stdout': 'OK_AGENT\n', 'language': lang, 'file': fpath},
    )
    assert 'สร้างโปรเจกต์ demo_app' in out
    assert (tmp_path / 'demo_app' / 'main.py').is_file()
    assert len(ws_changes) >= 2

    # File-fence fallback for models that output ```python:path/to/file.py instead of tool JSON
    def fence_request(endpoint, payload=None, **_kw):
        if endpoint == '/api/show':
            return json.dumps({'capabilities': ['completion']}).encode()
        return json.dumps({
            'message': {
                'role': 'assistant',
                'content': 'นี่คือไฟล์ที่สร้างให้:\n```python:demo_app/util.py\ndef add(a, b):\n    return a + b\n```',
            }
        }).encode()

    fenced_out = work_agent.chat(
        'สร้างไฟล์ demo_app/util.py',
        'pasadhi/pasadhi-v1',
        tmp_path,
        lambda _p, _d: True,
        request=fence_request,
        workspace_read=True,
        workspace_write=True,
        auto_approve_writes=True,
    )
    assert (tmp_path / 'demo_app' / 'util.py').is_file()
    assert 'Saved demo_app/util.py' in fenced_out


def test_cross_os_agent_permissions_and_workspace_tree_api(tmp_path, monkeypatch):
    import threading
    from urllib.error import HTTPError
    from urllib.request import Request, urlopen
    from pasadhi.app import identity, work_groups, work_gui

    ws_dir = tmp_path / 'my_ws'
    ws_dir.mkdir(parents=True, exist_ok=True)
    (ws_dir / '.env').write_text('SECRET=1', encoding='utf-8')
    (ws_dir / 'README.md').write_text('# Demo', encoding='utf-8')

    monkeypatch.setattr(identity, 'config_dir', lambda: tmp_path / 'cfg')
    (tmp_path / 'cfg').mkdir(parents=True, exist_ok=True)
    ws = work_gui.Workspace(tmp_path / 'storage')
    ws.save_work_profile({'workspace': str(ws_dir)})
    ws.broadcaster = work_groups.GroupBroadcaster(enable_mdns=False, enable_udp=False)
    srv = work_gui.WorkServer(ws)
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    try:
        perms = ws.save_agent_permissions({
            'read': True, 'write': True, 'execute': True, 'allow_compilers': True, 'auto_approve_writes': True,
        })
        assert perms['read'] is True and perms['write'] is True and perms['execute'] is True
        assert perms['auto_approve_writes'] is True
        assert perms['os_access']['readable'] is True and perms['os_access']['writable'] is True
        assert ws.terminal_permissions()['enabled'] is True

        headers = {'X-Pasadhi-Session': srv.token, 'Content-Type': 'application/json'}
        req_mk = Request(
            f'{srv.origin}/api/workspace-fs',
            data=json.dumps({'action': 'mkdir', 'path': 'src'}).encode(),
            headers=headers,
            method='POST',
        )
        with urlopen(req_mk, timeout=3) as r:
            assert r.status == 200
        req_cf = Request(
            f'{srv.origin}/api/workspace-fs',
            data=json.dumps({'action': 'create_file', 'path': 'src/app.py', 'content': 'print(1)\n'}).encode(),
            headers=headers,
            method='POST',
        )
        with urlopen(req_cf, timeout=3) as r:
            assert r.status == 200
        with urlopen(Request(f'{srv.origin}/api/workspace-tree', headers={'X-Pasadhi-Session': srv.token}), timeout=3) as r:
            tree = json.loads(r.read().decode('utf-8'))
        assert '.env' not in tree['text']
        assert 'src/' in tree['text'] and 'app.py' in tree['text']

        req_del = Request(
            f'{srv.origin}/api/workspace-fs',
            data=json.dumps({'action': 'delete_file', 'path': 'src/app.py'}).encode(),
            headers=headers,
            method='POST',
        )
        with urlopen(req_del, timeout=3) as r:
            assert r.status == 200
        assert not (ws_dir / 'src' / 'app.py').exists()

        # Disable write permission and verify write action is rejected
        ws.save_agent_permissions({'read': True, 'write': False, 'execute': False, 'auto_approve_writes': False})
        req_blocked = Request(
            f'{srv.origin}/api/workspace-fs',
            data=json.dumps({'action': 'create_file', 'path': 'blocked.txt', 'content': 'no'}).encode(),
            headers=headers,
            method='POST',
        )
        with pytest.raises(HTTPError) as exc:
            urlopen(req_blocked, timeout=3)
        assert exc.value.code == 403
    finally:
        srv.shutdown()
        srv.server_close()
        thread.join(timeout=3)
        ws.close()

    ui_dir = Path(__file__).resolve().parent / 'work_ui'
    html = (ui_dir / 'index.html').read_text(encoding='utf-8')
    js = (ui_dir / 'work.js').read_text(encoding='utf-8')
    css = (ui_dir / 'work.css').read_text(encoding='utf-8')
    for token in ('agent-ws-bar', 'side-tab-files', 'ws-tree-body', 'ws-perm-dialog', 'ws-perm-grant-all'):
        assert token in html
    assert 'loadWorkspaceTree' in js and 'saveAgentPermissionsFromDialog' in js
    assert '.agent-ws-bar' in css and '.ws-tree-list' in css









