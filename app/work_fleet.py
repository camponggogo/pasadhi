"""Read the configured coordinator through the local PQC client."""
import json
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
from concurrent.futures import ThreadPoolExecutor

from . import work_groups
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



def profile_summaries(directory):
    """List saved groups without contacting coordinators or exposing key material."""
    result = []
    for group, path in profiles(directory).items():
        meta = work_groups.load_group_profile(path)
        coordinator = meta.get('coordinator')
        coordinator = coordinator if isinstance(coordinator, dict) else {}
        port = meta.get('port', 9443)
        if type(port) is not int or not 1024 <= port <= 65535:
            port = 9443
        result.append({'id': group, 'label': str(meta.get('label') or group)[:120],
                       'host': str(meta.get('host') or '')[:255], 'port': port,
                       'coordinator': str(coordinator.get('id') or '')[:120],
                       'mode': str(meta.get('mode') or 'pqc-mtls')[:40],
                       'local_host': bool(meta.get('local_host')), 'saved': True})
    return result


def _is_lan_group_profile(meta):
    return isinstance(meta, dict) and meta.get('mode') == 'lan-group' and not (
        meta.get('cert') and meta.get('key') and meta.get('ca')
    )


def discover(directory, broadcaster=None, scan_lan=True):
    def check(group):
        try:
            data = query(directory, group=group)
            return {'id': group, 'coordinator': data.get('coordinator', ''),
                    'url': data.get('coordinator_url', ''),
                    'mode': data.get('mode', 'pqc-mtls'),
                    'online': sum(bool(worker.get('online')) for worker in data.get('workers', []))}
        except (OSError, ValueError, TypeError, KeyError):
            return {'id': group, 'online': None}

    with ThreadPoolExecutor(max_workers=4) as pool:
        local_groups = list(pool.map(check, profiles(directory)))

    lan_found = work_groups.discover_lan_groups() if scan_lan else []
    broadcasting = broadcaster.active_groups() if broadcaster is not None else []
    broadcasting_keys = {(item['id'], item.get('host', ''), int(item.get('port', 9443))) for item in broadcasting}
    merged = {}
    for item in broadcasting:
        entry = dict(item)
        entry['broadcasting'] = True
        entry['is_local'] = True
        key = (entry['id'], entry.get('host', ''), int(entry.get('port', 9443)))
        merged[key] = entry
    for item in lan_found:
        entry = dict(item)
        key = (entry['id'], entry.get('host', ''), int(entry.get('port', 9443)))
        entry['broadcasting'] = key in broadcasting_keys
        entry['is_local'] = key in broadcasting_keys
        if key in merged:
            merged[key]['via'] = sorted(set(merged[key].get('via', [])) | set(entry.get('via', [])))
        else:
            merged[key] = entry
    return {
        'groups': local_groups,
        'discovered': [merged[key] for key in sorted(merged)],
        'broadcasting': broadcasting,
    }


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
    meta = work_groups.load_group_profile(config)
    if _is_lan_group_profile(meta):
        if limit is not None or job_id is not None:
            raise ValueError('คิวงานข้ามเครื่องต้องตั้งค่าใบรับรอง PQC mTLS ก่อน (ดู docs/PQC-TRANSPORT.th.md)')
        coord = meta.get('coordinator') if isinstance(meta.get('coordinator'), dict) else {}
        return {
            'configured': True,
            'mode': 'lan-group',
            'coordinator': coord.get('id') or f'coordinator:{group}',
            'coordinator_url': coord.get('url') or '',
            'label': meta.get('label') or group,
            'fingerprint': meta.get('fingerprint') or '',
            'pqc': meta.get('pqc') or 'TLS1.3-X25519MLKEM768',
            'local_host': bool(meta.get('local_host')),
            'workers': [],
            'compute': False,
        }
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
