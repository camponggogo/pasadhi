"""GitHub release checks and verified side-by-side updates for Work."""
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys
from tempfile import NamedTemporaryFile, mkdtemp
from threading import Lock, Thread
from time import monotonic
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener
import zipfile

REPO = 'camponggogo/pasadhi'
API = f'https://api.github.com/repos/{REPO}/releases/latest'
RELEASE = f'https://github.com/{REPO}/releases'
HOSTS = {'api.github.com', 'github.com', 'release-assets.githubusercontent.com',
         'objects.githubusercontent.com'}
VERSION = re.compile(r'(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)')
MAX_ASSET = 512 * 1024**2


def version(value):
    if not isinstance(value, str) or VERSION.fullmatch(value) is None:
        raise ValueError('รูปแบบเวอร์ชัน GitHub ไม่ถูกต้อง')
    return tuple(map(int, value.split('.')))


class ReleaseRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        url = urlsplit(newurl)
        if (url.scheme != 'https' or url.hostname not in HOSTS or
                url.username is not None or url.password is not None or url.port not in (None, 443)):
            raise ValueError('GitHub เปลี่ยนเส้นทางไปยังปลายทางที่ไม่ได้รับอนุญาต')
        return super().redirect_request(req, fp, code, msg, headers, newurl)


HTTP = build_opener(ReleaseRedirect())


def open_url(url, timeout=12):
    return HTTP.open(Request(url, headers={'User-Agent': 'PASADHI Work',
                                          'Accept': 'application/vnd.github+json'}), timeout=timeout)


def platform_names(release):
    if os.environ.get('ANDROID_ROOT'):
        return (f'PASADHI-{release}-android-termux.zip',)
    system = platform.system()
    arch = {'x86_64': 'x64', 'amd64': 'x64', 'aarch64': 'arm64', 'arm64': 'arm64'}.get(platform.machine().lower())
    if system == 'Windows':
        return (f'PASADHI-{release}-windows-{arch}.zip', 'pasadhi-work.exe')
    if system in {'Linux', 'Darwin'}:
        name = 'macos' if system == 'Darwin' else 'linux'
        return (f'PASADHI-Desktop-{release}-{name}-{arch}.tar.gz',
                f'PASADHI-Desktop-{release}-{name}-source.tar.gz')
    return ()


ALLOWED_GIT_ORIGINS = {
    f'https://github.com/{REPO}',
    f'https://github.com/{REPO}.git',
    f'git@github.com:{REPO}',
    f'git@github.com:{REPO}.git',
}


def git_install_root():
    """Return the local PASADHI git checkout root if running from an official git install."""
    if getattr(sys, 'frozen', False):
        return None
    root = Path(__file__).resolve().parents[1]
    if not (root / '.git').exists() or not (root / 'pasadhi_run.py').is_file():
        return None
    git_exe = shutil.which('git')
    if not git_exe:
        return None
    try:
        res = subprocess.run(
            [git_exe, '-C', str(root), 'remote', 'get-url', 'origin'],
            capture_output=True, text=True, timeout=5,
            creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0),
        )
        origin = res.stdout.strip().rstrip('/')
        if res.returncode == 0 and origin in ALLOWED_GIT_ORIGINS:
            return root
    except (OSError, subprocess.SubprocessError):
        pass
    return None


def _read_installed_version(root):
    init_py = root / 'app' / '__init__.py'
    if not init_py.is_file():
        return None
    match = re.search(r"DESKTOP_VERSION\s*=\s*['\"]([^'\"]+)['\"]", init_py.read_text(encoding='utf-8'))
    return match.group(1) if match else None


def _spawn_restarted_git_app(root):
    forward = [arg for arg in sys.argv[1:] if arg in ('--browser', '--no-browser', '--android')]
    cmd = [sys.executable, str(root / 'pasadhi_run.py'), 'gui', *forward]
    kwargs = {'cwd': str(root)}
    if platform.system() == 'Windows':
        kwargs['creationflags'] = (
            getattr(subprocess, 'DETACHED_PROCESS', 0)
            | getattr(subprocess, 'CREATE_NEW_PROCESS_GROUP', 0)
            | getattr(subprocess, 'CREATE_NO_WINDOW', 0)
        )
    else:
        kwargs['start_new_session'] = True
    process = subprocess.Popen(cmd, **kwargs)
    try:
        process.wait(timeout=0.9)
    except subprocess.TimeoutExpired:
        return True
    raise ValueError('เปิดแอปรุ่นใหม่ไม่สำเร็จ แอปรุ่นปัจจุบันยังเปิดอยู่')


def latest_release(current):
    with open_url(API) as response:
        raw = response.read(2 * 1024**2 + 1)
    if len(raw) > 2 * 1024**2:
        raise ValueError('ข้อมูล GitHub release มีขนาดเกินกำหนด')
    data = json.loads(raw)
    if not isinstance(data, dict) or not isinstance(data.get('assets'), list):
        raise ValueError('รูปแบบข้อมูล GitHub release ไม่ถูกต้อง')
    tag = data.get('tag_name')
    if data.get('draft') or data.get('prerelease') or not isinstance(tag, str) or not tag.startswith('v'):
        raise ValueError('GitHub ยังไม่มี stable release')
    published = tag[1:]
    newer = version(published) > version(current)
    options = {'version': published, 'available': newer, 'url': f'{RELEASE}/tag/{tag}', 'assets': {}}
    if not newer:
        return options
    by_name = {asset['name']: asset for asset in data['assets'] if isinstance(asset, dict)
               and isinstance(asset.get('name'), str) and asset.get('state') == 'uploaded'}
    targets = {'full': platform_names(published), 'patch': (f'PASADHI-{published}-ui-patch.zip',)}
    for kind, candidates in targets.items():
        for name in candidates:
            row = by_name.get(name, {})
            url = f'{RELEASE}/download/{tag}/{name}'
            digest = row.get('digest')
            size = row.get('size', 0)
            if (row.get('browser_download_url') == url and isinstance(digest, str)
                    and re.fullmatch(r'sha256:[a-f0-9]{64}', digest)
                    and type(size) is int and 0 < size <= (MAX_ASSET if kind == 'full' else 2 * 1024**2)):
                options['assets'][kind] = {'name': name, 'url': url, 'sha256': digest[7:], 'size': size}
                break
    return options


def digest(path):
    checksum = hashlib.sha256()
    with path.open('rb') as stream:
        while block := stream.read(512 * 1024):
            checksum.update(block)
    return checksum.hexdigest()


def download(asset, folder):
    folder.mkdir(parents=True, exist_ok=True)
    output = folder / asset['name']
    if output.is_file() and not output.is_symlink() and digest(output) == asset['sha256']:
        return output
    temporary = None
    try:
        total = 0
        checksum = hashlib.sha256()
        deadline = monotonic() + 900
        with NamedTemporaryFile(dir=folder, delete=False) as stream:
            temporary = Path(stream.name)
            with open_url(asset['url'], 25) as response:
                while block := response.read(512 * 1024):
                    total += len(block)
                    if total > asset['size'] or monotonic() > deadline:
                        raise ValueError('ขนาดหรือเวลาการดาวน์โหลดเกินกำหนด')
                    checksum.update(block)
                    stream.write(block)
        if total != asset['size'] or checksum.hexdigest() != asset['sha256']:
            raise ValueError('SHA-256 ของไฟล์ดาวน์โหลดไม่ตรงกับ GitHub')
        os.replace(temporary, output)
        return output
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def patch_css(path, current, release):
    with zipfile.ZipFile(path) as archive:
        if sorted(archive.namelist()) != ['manifest.json', 'work.css'] or any(
                item.file_size > 1024**2 for item in archive.infolist()):
            raise ValueError('UI patch ต้องมีเฉพาะ manifest.json และ work.css')
        metadata = json.loads(archive.read('manifest.json'))
        css = archive.read('work.css')
    if (not isinstance(metadata, dict) or metadata.get('base') != current or metadata.get('version') != release or
            metadata.get('files') != {'work.css': hashlib.sha256(css).hexdigest()}):
        raise ValueError('UI patch ไม่ตรงกับรุ่นที่ติดตั้งหรือ checksum')
    css.decode('utf-8')
    return css


class Updater:
    def __init__(self, directory, current):
        self.directory = directory / 'updates'
        self.current = current
        self.lock = Lock()
        self.check_lock = Lock()
        self.release = None
        self.checked_at = 0
        self.progress = {'state': 'idle'}
        self.ready = None

    def check(self, force=False):
        with self.check_lock:
            if force or self.release is None or monotonic() - self.checked_at > 600:
                self.release = latest_release(self.current)
                self.checked_at = monotonic()
            result = dict(self.release)
            result['git_available'] = git_install_root() is not None
            return result

    def status(self):
        with self.lock:
            return self.progress.copy()

    def start(self, kind):
        if kind not in ('auto', 'git', 'full', 'patch'):
            raise ValueError('เลือกชนิดการอัปเดต')
        release = self.check(force=(kind in ('auto', 'git')))
        repo_root = git_install_root()
        resolved_kind = kind
        if kind == 'auto':
            if repo_root is not None:
                resolved_kind = 'git'
            elif release['assets'].get('full') is not None:
                resolved_kind = 'full'
            elif release['assets'].get('patch') is not None:
                resolved_kind = 'patch'
            else:
                raise ValueError('GitHub ยังไม่มีแพ็กเกจอัปเดตที่รองรับสำหรับเครื่องนี้')
        if resolved_kind == 'git':
            if repo_root is None:
                raise ValueError('ไม่พบโฟลเดอร์ติดตั้ง Git ของ PASADHI สำหรับการอัปเดตอัตโนมัติ')
            with self.lock:
                if self.progress['state'] == 'downloading':
                    raise ValueError('กำลังอัปเดตอยู่ในขณะนี้')
                self.ready = None
                self.progress = {'state': 'downloading', 'kind': 'git', 'auto_apply': True}
            Thread(target=self._git_fetch, args=(repo_root, release['version']), daemon=True).start()
            return
        asset = release['assets'].get(resolved_kind)
        if asset is None:
            raise ValueError('GitHub ยังไม่มีแพ็กเกจอัปเดตชนิดนี้สำหรับเครื่อง')
        with self.lock:
            if self.progress['state'] == 'downloading':
                raise ValueError('กำลังดาวน์โหลดอัปเดต')
            self.ready = None
            self.progress = {'state': 'downloading', 'kind': resolved_kind, 'auto_apply': kind == 'auto'}
        Thread(target=self._download, args=(resolved_kind, release['version'], asset, kind == 'auto'), daemon=True).start()

    def _git_fetch(self, repo_root, release_ver):
        try:
            git_exe = shutil.which('git')
            if not git_exe:
                raise ValueError('ไม่พบคำสั่ง git บนเครื่อง')
            env = {**os.environ, 'GIT_TERMINAL_PROMPT': '0'}
            flags = getattr(subprocess, 'CREATE_NO_WINDOW', 0)
            fetch = subprocess.run(
                [git_exe, '-C', str(repo_root), 'fetch', '--depth', '1', 'origin', 'main'],
                capture_output=True, text=True, timeout=120, env=env, creationflags=flags,
            )
            if fetch.returncode != 0:
                detail = (fetch.stderr or fetch.stdout or '').strip()[-240:]
                raise ValueError(f'ดึงอัปเดตจาก GitHub ไม่สำเร็จ: {detail or fetch.returncode}')
            with self.lock:
                self.ready = ('git', release_ver, None, repo_root)
                self.progress = {
                    'state': 'ready',
                    'kind': 'git',
                    'version': release_ver,
                    'path': str(repo_root),
                    'can_install': True,
                    'auto_apply': True,
                }
        except (ValueError, OSError, subprocess.SubprocessError) as error:
            with self.lock:
                self.progress = {'state': 'error', 'error': str(error)}

    def _download(self, kind, release, asset, auto_apply=False):
        try:
            path = download(asset, self.directory / ('v' + release))
            if kind == 'patch':
                patch_css(path, self.current, release)
            with self.lock:
                self.ready = (kind, release, asset, path)
                self.progress = {
                    'state': 'ready',
                    'kind': kind,
                    'version': release,
                    'path': str(path),
                    'can_install': platform.system() == 'Windows' and kind == 'full',
                    'auto_apply': bool(auto_apply),
                }
        except (ValueError, OSError, zipfile.BadZipFile, KeyError, TypeError) as error:
            with self.lock:
                self.progress = {'state': 'error', 'error': str(error)}

    def apply(self):
        with self.lock:
            if self.ready is None:
                raise ValueError('ดาวน์โหลดอัปเดตและตรวจไฟล์ก่อน')
            kind, release, asset, path = self.ready
        if kind == 'git':
            git_exe = shutil.which('git')
            if not git_exe:
                raise ValueError('ไม่พบคำสั่ง git บนเครื่อง')
            env = {**os.environ, 'GIT_TERMINAL_PROMPT': '0'}
            flags = getattr(subprocess, 'CREATE_NO_WINDOW', 0)
            checkout = subprocess.run(
                [git_exe, '-C', str(path), 'checkout', '--force', 'FETCH_HEAD'],
                capture_output=True, text=True, timeout=60, env=env, creationflags=flags,
            )
            if checkout.returncode != 0:
                detail = (checkout.stderr or checkout.stdout or '').strip()[-240:]
                raise ValueError(f'สลับเป็นเวอร์ชันใหม่ไม่สำเร็จ: {detail or checkout.returncode}')
            new_ver = _read_installed_version(path) or release
            _spawn_restarted_git_app(path)
            return {'restart': True, 'version': new_ver}
        if digest(path) != asset['sha256']:
            raise ValueError('ไฟล์อัปเดตเปลี่ยนหลังดาวน์โหลด')
        if kind == 'patch':
            content = patch_css(path, self.current, release)
            return {'css': content, 'patch_version': release}
        if platform.system() != 'Windows':
            raise ValueError('เปิดแพ็กเกจที่ตรวจแล้วจากโฟลเดอร์ดาวน์โหลด')
        install = Path(mkdtemp(prefix=f'work-{release}-', dir=self.directory))
        if asset['name'].lower().endswith('.exe'):
            with path.open('rb') as stream:
                if stream.read(2) != b'MZ':
                    raise ValueError('ไฟล์ติดตั้ง Windows ไม่ถูกต้อง')
            shutil.copy2(path, install / 'pasadhi-work.exe')
        else:
            prefix = asset['name'].removesuffix('.zip')
            files = {'pasadhi-work.exe', 'pasadhi-cli.exe', 'README.th.md'}
            with zipfile.ZipFile(path) as archive:
                entries = archive.infolist()
                allowed = {f'{prefix}/{name}' for name in files}
                if ({entry.filename for entry in entries if not entry.is_dir()} != allowed
                        or len(entries) != len(allowed) + sum(entry.is_dir() for entry in entries)
                        or sum(entry.file_size for entry in entries) > MAX_ASSET):
                    raise ValueError('โครงสร้างแพ็กเกจ Windows ไม่ตรงกับที่รองรับ')
                for name in files:
                    with archive.open(f'{prefix}/{name}') as source, (install / name).open('xb') as destination:
                        shutil.copyfileobj(source, destination)
        process = subprocess.Popen(
            [str(install / 'pasadhi-work.exe')],
            cwd=install,
            env={**os.environ, 'PYINSTALLER_RESET_ENVIRONMENT': '1'},
            creationflags=getattr(subprocess, 'DETACHED_PROCESS', 0) | getattr(subprocess, 'CREATE_NEW_PROCESS_GROUP', 0),
        )
        try:
            process.wait(timeout=1)
        except subprocess.TimeoutExpired:
            return {'restart': True, 'version': release}
        raise ValueError('เปิดแอปรุ่นใหม่ไม่สำเร็จ แอปรุ่นปัจจุบันยังเปิดอยู่')
