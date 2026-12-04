"""Build downloadable platform bundles; native binaries must be built on their target OS."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import shutil
import tarfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
VERSION = '0.1.3'


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--windows-exe', type=Path)
    parser.add_argument('--replace-existing-version', action='store_true', help='Explicitly replace an existing versioned build and its checksums')
    args = parser.parse_args()
    output = ROOT / 'output' / 'legacy-download'
    output.mkdir(parents=True, exist_ok=True)
    stage = ROOT / 'paper/_build/release' / VERSION
    stage.mkdir(parents=True, exist_ok=True)
    entries = []
    for platform in ('windows', 'linux', 'macos', 'android-termux', 'source'):
        package = stage / platform / 'PASADHI'
        package.mkdir(parents=True, exist_ok=True)
        for directory in ('app', 'core'):
            shutil.copytree(ROOT / directory, package / 'pasadhi' / directory,
                            dirs_exist_ok=True, ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
        shutil.copy2(ROOT / '__init__.py', package / 'pasadhi/__init__.py')
        for filename in ('LICENSE', 'NOTICE'):
            shutil.copy2(ROOT / filename, package / filename)
        shutil.copytree(ROOT / 'third_party', package / 'third_party', dirs_exist_ok=True)
        (package / 'brand').mkdir(exist_ok=True)
        shutil.copy2(ROOT / 'brand/logo-light-transparent.png', package / 'brand/logo.png')
        shutil.copy2(ROOT / '.env.example', package / '.env.example')
        (package / 'requirements.txt').write_text('psutil==7.2.2\nzeroconf==0.153.0\n', encoding='utf-8')
        native = platform == 'windows' and args.windows_exe is not None
        if native:
            shutil.copy2(args.windows_exe, package / 'pasadhi.exe')
        windows = '@echo off\r\ncd /d "%~dp0"\r\n'
        windows += 'pasadhi.exe --host 0.0.0.0 %*\r\npause\r\n' if native else 'python -m pasadhi.app.service --host 0.0.0.0 %*\r\npause\r\n'
        (package / 'PASADHI.bat').write_bytes(windows.encode())
        # Compatibility alias; the main launcher now enables LAN by default.
        (package / 'PASADHI-LAN.bat').write_bytes(windows.encode())
        unix = '#!/bin/sh\nset -eu\ncd "$(dirname "$0")"\n'
        if platform == 'linux':
            unix += 'exec python3 -m pasadhi.app.service --host 0.0.0.0 --port "${PASADHI_PORT:-8766}" "$@"\n'
        else:
            unix += 'exec python -m pasadhi.app.service --host 0.0.0.0 "$@"\n' if platform == 'android-termux' else 'exec python3 -m pasadhi.app.service --host 0.0.0.0 "$@"\n'
        launcher = package / ('PASADHI.command' if platform == 'macos' else 'pasadhi.sh')
        launcher.write_text(unix, encoding='utf-8', newline='\n')
        lan_launcher = package / ('PASADHI-LAN.command' if platform == 'macos' else 'pasadhi-lan.sh')
        lan_launcher.write_text('#!/bin/sh\nset -eu\ncd "$(dirname "$0")"\nexec sh ./'+launcher.name+' "$@"\n', encoding='utf-8', newline='\n')
        install = ('pkg install python\npython -m pip install -r requirements.txt\nbash pasadhi.sh' if platform == 'android-termux'
                   else 'python3 -m pip install -r requirements.txt\nsh pasadhi.sh')
        if platform == 'macos':
            install = install.replace('sh pasadhi.sh', 'sh PASADHI.command')
        if platform == 'windows':
            install = 'Double-click PASADHI.bat. No Python installation needed.' if native else 'Install Python 3.10+, then run PASADHI.bat.'
        default_port = 8766 if platform == 'linux' else 8765
        (package / 'README.txt').write_text(
            f'PASADHI {VERSION} - {platform}\n\n{install}\n\n'
            f'Open http://127.0.0.1:{default_port}/dashboard for the coordinator overview. All page URLs are printed at startup. Ctrl+C stops the service.\n'
            'All main launchers enable LAN by default: PASADHI.bat on Windows, pasadhi.sh on Linux/Termux, PASADHI.command on macOS. Run the main launcher on EVERY computer. Python bundles: install requirements.txt first. LAN nodes are discovered automatically without worker IP lists.\n'
            'For localhost-only access, pass --host 127.0.0.1 to the launcher. Legacy LAN-named launchers remain compatibility aliases. Allow the application TCP port and multicast UDP 5353 only on the intended trusted LAN.\n'
            + ('Standalone Windows x64 executable; unsigned.\n' if native else
               'Python source distribution; Python 3.10+ required. psutil enables full hardware probing.\n')
            + ('Android requires Termux; this archive is not an APK.\n' if platform == 'android-termux' else ''), encoding='utf-8')
        suffix = '.tar.gz' if platform in ('linux', 'macos') else '.zip'
        filename = f'PASADHI-{VERSION}-{platform}' + suffix
        archive = output / filename
        if suffix == '.zip':
            with zipfile.ZipFile(archive, 'w', zipfile.ZIP_DEFLATED) as target:
                for path in sorted(package.rglob('*')):
                    if path.is_file():
                        target.write(path, path.relative_to(package.parent))
        else:
            with tarfile.open(archive, 'w:gz') as target:
                for path in sorted(package.rglob('*')):
                    if path.is_file():
                        info = target.gettarinfo(str(path), str(path.relative_to(package.parent)).replace('\\', '/'))
                        info.mode = 0o755 if path in (launcher, lan_launcher) else 0o644
                        with path.open('rb') as handle:
                            target.addfile(info, handle)
        entries.append({'file': filename, 'platform': platform, 'version': VERSION,
                        'kind': 'native' if native else 'python-source', 'bytes': archive.stat().st_size,
                        'sha256': hashlib.sha256(archive.read_bytes()).hexdigest()})
    (output / 'release.json').write_text(json.dumps(entries, indent=2) + '\n', encoding='utf-8')
    (output / 'SHA256SUMS.txt').write_text(''.join(f"{e['sha256']}  {e['file']}\n" for e in entries), encoding='utf-8')
    publish_aliases(output, allow_replace=args.replace_existing_version)
    print(json.dumps(entries, indent=2))


def publish_aliases(output, allow_replace=False):
    """Keep immutable version links and stable latest links with matching checksums."""
    entries = json.loads((output / 'release.json').read_text(encoding='utf-8'))
    version = entries[0]['version']
    latest = []
    for entry in entries:
        path = output / entry['file']
        assert hashlib.sha256(path.read_bytes()).hexdigest() == entry['sha256']
        version_dir = output / f'v{version}'
        version_dir.mkdir(exist_ok=True)
        version_file = version_dir / path.name
        if not allow_replace and version_file.exists() and version_file.read_bytes() != path.read_bytes():
            raise ValueError(f'Refusing to replace existing versioned release: {version_file}')
        shutil.copy2(path, version_file)
        latest_dir = output / 'latest'
        latest_dir.mkdir(exist_ok=True)
        alias = path.name.replace(f'-{version}-', '-')
        shutil.copy2(path, latest_dir / alias)
        latest.append(dict(entry, file=alias))
    shutil.copy2(output / 'release.json', version_dir / 'release.json')
    shutil.copy2(output / 'SHA256SUMS.txt', version_dir / 'SHA256SUMS.txt')
    (latest_dir / 'release.json').write_text(json.dumps(latest, indent=2) + '\n', encoding='utf-8')
    (latest_dir / 'SHA256SUMS.txt').write_text(''.join(f"{e['sha256']}  {e['file']}\n" for e in latest), encoding='utf-8')


if __name__ == '__main__':
    main()
