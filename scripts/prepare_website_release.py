"""Stage versioned PASADHI downloads and regenerate the shared download tables."""
from argparse import ArgumentParser
from collections import defaultdict
from hashlib import file_digest
from html import escape
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import tarfile
from tempfile import TemporaryDirectory
import zipfile

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / 'web'
DOWNLOAD = WEB / 'download'
README = ROOT / 'README.md'
BEGIN = '<!-- PASADHI DOWNLOADS START -->'
END = '<!-- PASADHI DOWNLOADS END -->'
QUICK_BEGIN = '<!-- PASADHI QUICK START START -->'
QUICK_END = '<!-- PASADHI QUICK START END -->'
GITHUB_RELEASES = 'https://github.com/camponggogo/pasadhi/releases/download'
GITHUB_RAW_DOWNLOAD = 'https://github.com/camponggogo/pasadhi/raw/main/web/download'
PUBLISHED_RELEASES = {'0.2.21', '0.2.24', '0.2.25', '1.1.0', '1.1.1', '1.1.2', '1.1.3', '1.1.4', '1.1.5', '1.1.6'}


def _github_download_url(folder, row_or_name, version=None):
    if isinstance(row_or_name, dict):
        ver = row_or_name['version']
        filename = row_or_name.get('versioned_file') or row_or_name['file']
        if ver in PUBLISHED_RELEASES or tuple(map(int, ver.split('.'))) >= (1, 1, 0):
            return f'{GITHUB_RELEASES}/v{ver}/{filename}'
        return f'{GITHUB_RAW_DOWNLOAD}/{folder}/{row_or_name["file"]}'
    ver = version or folder.removeprefix('v')
    if VERSION.fullmatch(ver) and (ver in PUBLISHED_RELEASES or tuple(map(int, ver.split('.'))) >= (1, 1, 0)):
        return f'{GITHUB_RELEASES}/v{ver}/{row_or_name}'
    return f'{GITHUB_RAW_DOWNLOAD}/{folder}/{row_or_name}'
VERSION = re.compile(r'(?:0|[1-9]\d*)\.(?:0|[1-9]\d*)\.(?:0|[1-9]\d*)')
NAME = re.compile(r'PASADHI(?:-(Desktop|Worker))?-((?:0|[1-9]\d*)\.(?:0|[1-9]\d*)\.(?:0|[1-9]\d*))'
                  r'(?:-(windows(?:-x64)?|linux(?:-source|-x64)?|macos(?:-source|-arm64|-x64)?|android-termux|android(?:-debug)?|source|PQC))?'
                  r'(\.tar\.gz|\.zip|\.exe|\.apk)', re.I)
WINDOWS_DIR = re.compile(r'PASADHI-((?:0|[1-9]\d*)\.(?:0|[1-9]\d*)\.(?:0|[1-9]\d*))-windows-x64')
PLATFORMS = ('windows', 'linux', 'macos', 'android', 'pqc', 'source')
LABELS = ('Windows', 'Linux', 'macOS', 'Android', 'PQC', 'Source')
FORBIDDEN = re.compile(r'(^|/)(\.env(?:$|\.)|HOTMAIL/|id_(?:rsa|ed25519)(?:$|\.)|[^/]+\.(?:key|p12|pfx)$)', re.I)


def sha(path):
    with path.open('rb') as stream:
        return file_digest(stream, 'sha256').hexdigest()


def write(path, text):
    if not path.is_file() or path.read_bytes() != text.encode('utf-8'):
        path.write_text(text, encoding='utf-8', newline='\n')


def check_members(path, names):
    for name in names:
        name = name.replace(chr(92), '/')
        parts = PurePosixPath(name)
        if parts.is_absolute() or '..' in parts.parts or ':' in name or FORBIDDEN.search(name):
            raise ValueError(f'Unsafe member in {path.name}')


def check_archive(path):
    if path.name.endswith(('.zip', '.apk')):
        with zipfile.ZipFile(path) as archive:
            check_members(path, archive.namelist())
            if archive.testzip() is not None:
                raise ValueError(f'CRC error: {path.name}')
    elif path.name.endswith('.tar.gz'):
        with tarfile.open(path, 'r:gz') as archive:
            check_members(path, (entry.name for entry in archive))
    else:
        with path.open('rb') as stream:
            if stream.read(2) != b'MZ':
                raise ValueError(f'Invalid Windows executable: {path.name}')


def metadata(filename):
    family, version, target, suffix = NAME.fullmatch(filename).groups()
    target = (target or 'windows').lower()
    platform = 'android' if target.startswith('android') else target.split('-')[0]
    label = ('Worker ' if family == 'Worker' else '') + (
        'Termux' if target == 'android-termux' else 'APK' if suffix == '.apk' else
        'Source' if 'source' in target else 'EXE' if suffix == '.exe' else
        'tar.gz' if suffix == '.tar.gz' else 'ZIP')
    alias = f'PASADHI-{target}{suffix}'
    if target in {'windows-x64', 'linux-source', 'macos-source'}:
        alias = f'PASADHI-{platform}{suffix}'
    elif platform == 'pqc':
        alias = f'PASADHI-PQC{suffix}'
    return version, platform, label, alias


def collect(roots, work, release_version):
    found = {}
    for directory in roots:
        if not directory.is_dir():
            continue
        for entry in sorted(directory.iterdir()):
            if entry.is_symlink():
                continue
            if entry.is_file() and NAME.fullmatch(entry.name):
                found.setdefault(entry.name, entry)
            elif entry.is_file() and entry.name == 'PASADHI-Work-Android-debug.apk' and release_version:
                found.setdefault(f'PASADHI-{release_version}-android-debug.apk', entry)
            elif entry.is_dir() and WINDOWS_DIR.fullmatch(entry.name):
                files = [entry / name for name in ('pasadhi-work.exe', 'pasadhi-cli.exe', 'README.th.md')]
                name = entry.name + '.zip'
                if name in found or not all(file.is_file() and not file.is_symlink() for file in files):
                    continue
                path = work / name
                with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as archive:
                    for file in files:
                        archive.write(file, f'{entry.name}/{file.name}')
                found[name] = path
    return found


def manifest(directory, entries):
    write(directory / 'release.json', json.dumps(entries, indent=2, ensure_ascii=False) + '\n')
    write(directory / 'SHA256SUMS.txt', ''.join(f"{row['sha256']}  {row['file']}\n" for row in entries))


def publish(artifacts, verify):
    versions = defaultdict(list)
    published = {}
    for name, source in sorted(artifacts.items()):
        version, platform, label, alias = metadata(name)
        target = DOWNLOAD / f'v{version}' / name
        expected = sha(source)
        if version not in published:
            index = target.parent / 'release.json'
            published[version] = {row['file']: row['sha256'] for row in json.loads(index.read_text(encoding='utf-8'))} if index.is_file() else {}
        if name in published[version] and published[version][name] != expected:
            raise ValueError(f'Published checksum differs: {name}')
        if target.is_symlink() or (target.exists() and target != source and sha(target) != expected):
            raise ValueError(f'Published release differs: {name}')
        if verify or not target.exists():
            check_archive(source)
        if not target.exists():
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, target)
        versions[version].append(dict(file=name, platform=platform, version=version,
                                      label=label, alias=alias, bytes=target.stat().st_size, sha256=expected))
    for version, entries in versions.items():
        manifest(DOWNLOAD / f'v{version}', entries)
    return dict(sorted(versions.items(), key=lambda item: tuple(map(int, item[0].split('.'))), reverse=True))


def publish_latest(version, entries, temporary):
    latest = DOWNLOAD / 'latest'
    staging = temporary / 'latest'
    staging.mkdir()
    records = []
    aliases = set()
    for row in sorted(entries, key=lambda item: (item['file'].startswith('PASADHI-Worker-'), item['file'])):
        name = row['alias']
        if name in aliases:
            name = row['file']
        aliases.add(name)
        record = {**row, 'file': name, 'versioned_file': row['file']}
        shutil.copyfile(DOWNLOAD / f'v{version}' / row['file'], staging / name)
        records.append(record)
    manifest(staging, records)
    backup = temporary / 'previous'
    if latest.exists():
        os.replace(latest, backup)
    try:
        os.replace(staging, latest)
    except OSError:
        if backup.exists():
            os.replace(backup, latest)
        raise
    # Older tooling reads the root manifest and resolves file names against download/.
    manifest(DOWNLOAD, [{**row, 'file': 'latest/' + row['file']} for row in records])
    return records


def tables(versions, latest):
    latest_version = next(iter(versions))
    rows = [('Latest · v' + latest_version, 'latest', latest, latest_version)]
    rows += [('v' + version, 'v' + version, items, version) for version, items in versions.items()]
    headers = ('Version', *LABELS, 'SHA-256')
    md = ['| ' + ' | '.join(headers) + ' |', '| ' + ' | '.join(['---'] * len(headers)) + ' |']
    html = ['<table><thead><tr>' + ''.join(f'<th scope="col">{name}</th>' for name in headers) + '</tr></thead><tbody>']
    for title, folder, package, version in rows:
        markdown_cells, html_cells = [title], [f'<th scope="row">{escape(title)}</th>']
        for platform in PLATFORMS:
            matches = [row for row in package if row['platform'] == platform]
            markdown_cells.append(' · '.join(f"[{row['label']}](web/download/{folder}/{row['file']})" for row in matches) or '—')
            html_cells.append('<td>' + (' · '.join(
                f'<a href="{escape(_github_download_url(folder, row))}">{escape(row["label"])}</a>'
                for row in matches
            ) or '—') + '</td>')
        checksum = f'download/{folder}/SHA256SUMS.txt'
        gh_checksum = _github_download_url(folder, 'SHA256SUMS.txt', version=version)
        md.append('| ' + ' | '.join([*markdown_cells, f'[SHA-256](web/{checksum})']) + ' |')
        html.append('<tr>' + ''.join(html_cells) + f'<td><a href="{escape(gh_checksum)}">SHA-256</a></td></tr>')
    return '\n'.join(md), '\n'.join(html + ['</tbody></table>'])


def quick_start(latest):
    requirements = {
        'windows': 'Extract the ZIP and open `pasadhi-work.exe`.',
        'linux': 'For source bundles, install Python and dependencies per the desktop guide.',
        'macos': 'For source bundles, install Python and dependencies, then run `sh PASADHI.command`.',
        'android': 'For the Termux bundle, install Python and unzip in Termux. See the Android setup guide.',
        'pqc': 'Choose the binary for your OS and architecture.',
        'source': 'Install Python and the dependencies in the desktop guide.',
    }
    rows = [f"### Release downloads · v{latest[0]['version']}", '',
            '| OS | Download | Requirements |', '|---|---|---|']
    for platform, name in zip(PLATFORMS, LABELS, strict=True):
        links = ' · '.join(f"[{row['label']}](web/download/latest/{row['file']})"
                           for row in latest if row['platform'] == platform)
        if links:
            rows.append(f'| {name} | {links} | {requirements[platform]} |')
    return '\n'.join([*rows, '',
                      '[Desktop setup guide](docs/DESKTOP.th.md) · '
                      '[SHA-256 checksums](web/download/latest/SHA256SUMS.txt) · '
                      '[Release manifest](web/download/latest/release.json)'])


def update_block(path, content, begin=BEGIN, end=END):
    text = path.read_text(encoding='utf-8')
    head, rest = text.split(begin, 1)
    _, tail = rest.split(end, 1)
    write(path, f'{head}{begin}\n{content}\n{end}{tail}')


def download_pages(versions, latest):
    markdown, html = tables(versions, latest)
    yield README, markdown
    yield WEB / 'index.html', html
    thai = WEB / 'th' / 'index.html'
    if thai.is_file() and BEGIN in thai.read_text(encoding='utf-8'):
        yield thai, html


def _release_dirs(base):
    return sorted(
        (path for path in base.glob('v*') if path.is_dir() and VERSION.fullmatch(path.name[1:])
         and tuple(map(int, path.name[1:].split('.'))) >= (0, 2, 0)),
        key=lambda path: tuple(map(int, path.name[1:].split('.'))),
        reverse=True,
    )


def verify_downloads():
    def verify_manifest(folder):
        data = json.loads((folder / 'release.json').read_text(encoding='utf-8'))
        checksums = (folder / 'SHA256SUMS.txt').read_text(encoding='utf-8')
        if checksums != ''.join(f"{row['sha256']}  {row['file']}\n" for row in data):
            raise ValueError(f'Checksum list differs from manifest: {folder.name}')
        for row in data:
            name = row['file']
            if name != Path(name).name:
                raise ValueError(f'Invalid download path: {name}')
            path = folder / name
            if path.is_symlink() or path.stat().st_size != row['bytes'] or sha(path) != row['sha256']:
                raise ValueError(f'Invalid published package: {folder.name}/{name}')
        return data

    folders = _release_dirs(DOWNLOAD)
    if not folders:
        raise ValueError('No published release directories')
    versions = {folder.name[1:]: verify_manifest(folder) for folder in folders}
    latest = verify_manifest(DOWNLOAD / 'latest')
    expected = {row['file']: row['sha256'] for row in next(iter(versions.values()))}
    if ({row['versioned_file']: row['sha256'] for row in latest} != expected
            or any(row['version'] != next(iter(versions)) for row in latest)):
        raise ValueError('Latest differs from the highest version')
    root_manifest = json.loads((DOWNLOAD / 'release.json').read_text(encoding='utf-8'))
    if root_manifest != [{**row, 'file': 'latest/' + row['file']} for row in latest]:
        raise ValueError('Root release manifest differs from latest')
    for path, table in download_pages(versions, latest):
        if f'{BEGIN}\n{table}\n{END}' not in path.read_text(encoding='utf-8'):
            raise ValueError(f'Stale download table: {path.name}')
    if f'{QUICK_BEGIN}\n{quick_start(latest)}\n{QUICK_END}' not in README.read_text(encoding='utf-8'):
        raise ValueError('Stale Quick start download table')
    print(f"Verified {len(versions)} download versions, download tables and latest v{next(iter(versions))}.")


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--artifacts', type=Path, action='append', default=[], help='additional build directory')
    parser.add_argument('--version', help='version for an unversioned Android CI artifact')
    parser.add_argument('--verify', action='store_true', help='validate all existing archive members and checksums')
    parser.add_argument('--check', action='store_true', help='verify published files and tables without writing')
    parser.add_argument('--sync-tables', action='store_true', help='regenerate README and HTML download tables from existing manifests')
    args = parser.parse_args()
    if args.check:
        verify_downloads()
        return
    if args.sync_tables:
        folders = _release_dirs(DOWNLOAD)
        versions = {folder.name[1:]: json.loads((folder / 'release.json').read_text(encoding='utf-8')) for folder in folders}
        latest = json.loads((DOWNLOAD / 'latest' / 'release.json').read_text(encoding='utf-8'))
        for path, table in download_pages(versions, latest):
            update_block(path, table)
        update_block(README, quick_start(latest), QUICK_BEGIN, QUICK_END)
        print(f"Synced download tables for {len(versions)} versions (latest v{next(iter(versions))}).")
        return
    if args.version and VERSION.fullmatch(args.version) is None:
        parser.error('--version requires major.minor.patch')
    existing = _release_dirs(DOWNLOAD)
    builds = ROOT / 'output' / 'releases'
    roots = [*existing, *args.artifacts, *_release_dirs(builds), builds / 'hardware-controls', builds,
             *_release_dirs(DOWNLOAD / 'worker'), *_release_dirs(ROOT / 'output' / 'worker')]
    with TemporaryDirectory(prefix='.stage-', dir=DOWNLOAD) as directory:
        staging = Path(directory)
        versions = publish(collect(roots, staging, args.version), args.verify)
        if not versions:
            raise SystemExit('No versioned PASADHI 0.2.x packages found')
        latest = publish_latest(next(iter(versions)), next(iter(versions.values())), staging)
    for path, table in download_pages(versions, latest):
        update_block(path, table)
    update_block(README, quick_start(latest), QUICK_BEGIN, QUICK_END)
    print(f"Published {len(versions)} download versions in the workspace. Latest: v{next(iter(versions))}.")


if __name__ == '__main__':
    main()
