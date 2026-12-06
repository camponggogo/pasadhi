from hashlib import sha256
from io import BytesIO
import json
import zipfile

import pytest

from pasadhi.app import work_fleet, work_update


def test_github_update_requires_newer_version_and_verified_asset(monkeypatch):
    tag = 'v0.2.22'
    name = 'PASADHI-0.2.22-windows-x64.zip'
    valid = {'name': name, 'state': 'uploaded', 'digest': 'sha256:' + 'a' * 64,
             'size': 20, 'browser_download_url': work_update.RELEASE + f'/download/{tag}/{name}'}
    metadata = {'tag_name': tag, 'assets': [valid]}
    monkeypatch.setattr(work_update, 'open_url', lambda _: BytesIO(json.dumps(metadata).encode()))
    monkeypatch.setattr(work_update, 'platform_names', lambda _: (name,))
    assert work_update.latest_release('0.2.21')['assets']['full']['sha256'] == 'a' * 64
    assert not work_update.latest_release('0.2.22')['available']
    assert not work_update.latest_release('0.2.23')['available']
    valid['browser_download_url'] = 'https://example.invalid/asset.zip'
    assert work_update.latest_release('0.2.21')['assets'] == {}


def test_download_rejects_digest_mismatch(monkeypatch, tmp_path):
    payload = b'expected bytes'
    asset = {'name': 'release.zip', 'url': 'ignored', 'size': len(payload),
             'sha256': sha256(payload).hexdigest()}
    monkeypatch.setattr(work_update, 'open_url', lambda *_: BytesIO(b'x' * len(payload)))
    with pytest.raises(ValueError, match='SHA-256'):
        work_update.download(asset, tmp_path)
    assert not list(tmp_path.iterdir())
    monkeypatch.setattr(work_update, 'open_url', lambda *_: BytesIO(payload))
    assert work_update.download(asset, tmp_path).read_bytes() == payload


def test_patch_accepts_css_for_exact_base_only(tmp_path):
    path = tmp_path / 'patch.zip'
    css = b'body { color: #abc }'
    metadata = {'base': '0.2.21', 'version': '0.2.22', 'files': {'work.css': sha256(css).hexdigest()}}
    with zipfile.ZipFile(path, 'w') as archive:
        archive.writestr('manifest.json', json.dumps(metadata))
        archive.writestr('work.css', css)
    assert work_update.patch_css(path, '0.2.21', '0.2.22') == css
    with pytest.raises(ValueError):
        work_update.patch_css(path, '0.2.20', '0.2.22')
    with zipfile.ZipFile(path, 'a') as archive:
        archive.writestr('work.js', b'alert(1)')
    with pytest.raises(ValueError):
        work_update.patch_css(path, '0.2.21', '0.2.22')


def test_group_discovery_only_queries_configured_profiles(monkeypatch, tmp_path):
    folder = tmp_path / 'pqc-groups'
    folder.mkdir()
    (folder / 'office.json').write_text('{}')
    (folder / 'Invalid Name.json').write_text('{}')
    (folder / 'none.json').write_text('{}')
    (tmp_path / 'pqc-client.json').write_text('{}')

    def query(directory, *, group):
        assert directory == tmp_path
        if group == 'default':
            raise ValueError('offline')
        assert group == 'office'
        return {'coordinator': 'coordinator:office', 'workers': [{'online': True}, {'online': False}]}

    monkeypatch.setattr(work_fleet, 'query', query)
    result = work_fleet.discover(tmp_path, scan_lan=False)
    assert result['groups'] == [
        {'id': 'default', 'online': None},
        {'id': 'office', 'coordinator': 'coordinator:office', 'url': '', 'mode': 'pqc-mtls', 'online': 1},
    ]


def test_windows_updater_accepts_standalone_exe_asset(monkeypatch):
    tag = 'v1.1.2'
    exe_name = 'pasadhi-work.exe'
    valid = {
        'name': exe_name,
        'state': 'uploaded',
        'digest': 'sha256:' + 'b' * 64,
        'size': 50_000_000,
        'browser_download_url': work_update.RELEASE + f'/download/{tag}/{exe_name}',
    }
    metadata = {'tag_name': tag, 'assets': [valid]}
    monkeypatch.setattr(work_update, 'open_url', lambda _: BytesIO(json.dumps(metadata).encode()))
    monkeypatch.setattr(work_update.platform, 'system', lambda: 'Windows')
    monkeypatch.setattr(work_update.platform, 'machine', lambda: 'AMD64')
    monkeypatch.delenv('ANDROID_ROOT', raising=False)
    info = work_update.latest_release('1.1.1')
    assert info['available'] is True
    assert info['assets']['full']['name'] == 'pasadhi-work.exe'
    assert info['assets']['full']['sha256'] == 'b' * 64


def test_git_auto_update_and_restart_flow(monkeypatch, tmp_path):
    repo = tmp_path / 'pasadhi'
    (repo / '.git').mkdir(parents=True)
    (repo / 'app').mkdir(parents=True)
    (repo / 'pasadhi_run.py').write_text('print("ok")', encoding='utf-8')
    (repo / 'app' / '__init__.py').write_text("DESKTOP_VERSION = '1.1.2'\n", encoding='utf-8')

    updater = work_update.Updater(tmp_path, '1.1.1')
    monkeypatch.setattr(work_update, 'git_install_root', lambda: repo)
    monkeypatch.setattr(work_update, 'latest_release', lambda _: {
        'version': '1.1.2', 'available': True, 'url': work_update.RELEASE + '/tag/v1.1.2', 'assets': {}
    })
    monkeypatch.setattr(work_update.shutil, 'which', lambda name: '/usr/bin/git' if name == 'git' else None)

    calls = []

    class FakeResult:
        returncode = 0
        stdout = ''
        stderr = ''

    def fake_run(cmd, **kwargs):
        calls.append(cmd)
        return FakeResult()

    spawned = []
    monkeypatch.setattr(work_update.subprocess, 'run', fake_run)
    monkeypatch.setattr(work_update, '_spawn_restarted_git_app', lambda root: spawned.append(root) or True)

    updater._git_fetch(repo, '1.1.2')
    prog = updater.status()
    assert prog['state'] == 'ready' and prog['can_install'] is True and prog['auto_apply'] is True

    applied = updater.apply()
    assert applied == {'restart': True, 'version': '1.1.2'}
    assert len(calls) == 2
    assert 'fetch' in calls[0] and 'checkout' in calls[1]
    assert spawned == [repo]
