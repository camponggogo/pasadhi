"""Read the configured coordinator through the local PQC client."""
import json
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys

from .work_vps import _command


def query(directory, *, limit=None, job_id=None):
    config = directory / 'pqc-client.json'
    if not config.is_file():
        return {'configured': False, 'workers': [], 'compute': False}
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
    args = [binary, '-role', 'client', '-config', str(config.resolve())]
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
