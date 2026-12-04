"""Validate checksums, archive startup, and website download/image references."""
import hashlib
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import subprocess
import sys
import tarfile
from urllib.parse import urlsplit
import zipfile
import socket
import time
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
downloads = ROOT / 'web/download'
entries = json.loads((downloads / 'release.json').read_text())
if entries and entries[0]['version'].startswith('0.2.'):
    from prepare_website_release import verify_downloads

    verify_downloads()
    raise SystemExit(0)
for entry in entries:
    archive = downloads / entry['file']
    assert hashlib.sha256(archive.read_bytes()).hexdigest() == entry['sha256']
    target = ROOT / 'paper/_build/check' / entry['version'] / entry['platform'] / entry['sha256'][:12]
    target.mkdir(parents=True, exist_ok=True)
    if archive.suffix == '.zip':
        with zipfile.ZipFile(archive) as handle:
            assert handle.testzip() is None
            handle.extractall(target)
    else:
        with tarfile.open(archive) as handle:
            handle.extractall(target, filter='data')
    package = target / 'PASADHI'
    executable = [str(package / 'pasadhi.exe')] if entry['kind'] == 'native' else [sys.executable, '-m', 'pasadhi.app.service']
    environment = dict(os.environ, LOCALAPPDATA=str(target / 'config'),
                       XDG_CONFIG_HOME=str(target / 'config'), PYTHONIOENCODING='utf-8')
    config_folder = target / 'config/pasadhi'
    config_folder.mkdir(parents=True, exist_ok=True)
    (config_folder / 'config.json').write_text(json.dumps({'share': {'cpu_pct': 0, 'gpu_pct': 0,
        'ram_pct': 0, 'disk_pct': 0, 'network_pct': 0}, 'autostart': False}), encoding='utf-8')
    result = subprocess.run(executable + ['--once', '--port', '0'], cwd=package,
                            env=environment, capture_output=True, timeout=60)
    assert result.returncode == 0, result.stderr.decode(errors='replace')
    state = json.loads(result.stdout.decode('utf-8'))
    assert {'hardware', 'share', 'role', 'limits'} <= state.keys()
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0)); port = sock.getsockname()[1]
    process = subprocess.Popen(executable + ['--port', str(port)], cwd=package,
                               env=environment, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    try:
        deadline = time.monotonic() + 45
        while True:
            try:
                with urlopen(f'http://127.0.0.1:{port}/', timeout=2) as response:
                    page = response.read().decode('utf-8')
                break
            except OSError:
                assert process.poll() is None, process.stderr.read().decode(errors='replace')
                if time.monotonic() >= deadline: raise TimeoutError(entry['platform'])
                time.sleep(0.2)
        assert 'pasadhi-language' in page and 'id="language"' in page
        for name in ('English', 'ไทย', '中文', '日本語', 'Español', 'Français', 'Deutsch'):
            assert name in page, (entry['platform'], name)
    finally:
        if os.name == 'nt':
            subprocess.run(['taskkill', '/PID', str(process.pid), '/T', '/F'], capture_output=True, timeout=15)
        else:
            process.terminate()
        process.wait(timeout=15)
        process.stderr.close()
    print(entry['platform'], 'archive checksum + startup + multilingual HTTP UI PASS')

class Links(HTMLParser):
    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        for key in ('src', 'href'):
            ref = values.get(key, '')
            if 'download/' in ref or 'brand/' in ref:
                path = urlsplit(ref).path
                assert (self.folder / path).is_file(), path

site = ROOT.parent / 'landing-pasadhi'
for name in ('index.html', 'th/index.html', 'story.html', 'th/story.html'):
    parser = Links()
    parser.folder = (site / name).parent
    parser.feed((site / name).read_text(encoding='utf-8'))
    print(name, 'download/image references PASS')
