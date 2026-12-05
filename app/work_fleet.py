"""Read the configured coordinator through the local PQC client."""
import json
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
from concurrent.futures import ThreadPoolExecutor

from .work_vps import _command


def profiles(directory):
    entries = {}
    default = directory / 'pqc-client.json'
    if default.is_file() and not default.is_symlink():
        entries['default'] = default
    folder = directory / 'pqc-groups'
    if folder.is_dir() and not folder.is_symlink():
        for path in sorted(folder.glob('*.json')):
            if (re.fullmatch(r'[a-z0-9][a-z0-9_-]{0,39}', path.stem) and
                    path.stem not in {'default', 'none'} and path.is_file() and not path.is_symlink()):
                entries[path.stem] = path
                if len(entries) >= 16:
                    break
    return entries


def discover(directory):
    def check(group):
        try:
            data = query(directory, group=group)
            return {'id': group, 'coordinator': data['coordinator'],
                    'online': sum(bool(worker.get('online')) for worker in data['workers'])}
        except (OSError, ValueError, TypeError, KeyError):
            return {'id': group, 'online': None}

    with ThreadPoolExecutor(max_workers=4) as pool:
        return list(pool.map(check, profiles(directory)))


def pqc_binary():
    family = {'Windows': 'windows', 'Darwin': 'darwin', 'Linux': 'linux'}.get(platform.system())
    if os.environ.get('ANDROID_ROOT'):
        family = 'android'
    arch = {'x86_64': 'amd64', 'amd64': 'amd64', 'arm64': 'arm64',
            'aarch64': 'arm64'}.get(platform.machine().lower())
    suffix = '.exe' if family == 'windows' else ''
    bundled = Path(__file__).with_name('pqc-bin') / f'pasadhi-pqc-{family}-{arch}{suffix}'
    binary = os.environ.get('PASADHI_PQC_BINARY') or (
        str(bundled) if bundled.is_file() else shutil.which('pasadhi-pqc'))
    if not binary or not Path(binary).is_file():
        raise ValueError('ไม่พบโปรแกรม pasadhi-pqc สำหรับเครื่องนี้')
    return binary


def query(directory, *, group='default', limit=None, job_id=None):
    config = profiles(directory).get(group)
    if config is None:
        return {'configured': False, 'workers': [], 'compute': False}
    args = [pqc_binary(), '-role', 'client', '-config', str(config.resolve())]
    if limit is not None:
        if type(limit) is not int or not 2 <= limit <= 100000:
            raise ValueError('ระบุขอบเขตงานระหว่าง 2 ถึง 100000')
        args.extend(('-job-limit', str(limit)))
    if job_id is not None:
        if not isinstance(job_id, str) or re.fullmatch(r'[a-f0-9]{32}', job_id) is None:
            raise ValueError('รหัสงานไม่ถูกต้อง')
        args.extend(('-job-status', job_id))
    try:
        response = json.loads(_command(args, timeout=7, limit=2 * 1024**2))
    except (RuntimeError, OSError, subprocess.SubprocessError, ValueError):
        raise ValueError('ติดต่อ Coordinator ผ่าน PQC ไม่สำเร็จ') from None
    if limit is None and job_id is None:
        if response.get('schema') != 'pasadhi.pqc.fleet.v1':
            raise ValueError('รูปแบบข้อมูลจาก Coordinator ไม่ถูกต้อง')
        response['configured'] = True
    return response
