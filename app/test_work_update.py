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
    assert work_fleet.discover(tmp_path) == [
        {'id': 'default', 'online': None},
        {'id': 'office', 'coordinator': 'coordinator:office', 'online': 1},
    ]
