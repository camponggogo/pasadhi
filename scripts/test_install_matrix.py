"""Run PASADHI install-all.sh inside fresh Docker containers across Linux distros.

Usage:
    python scripts/test_install_matrix.py
    python scripts/test_install_matrix.py --only ubuntu-24.04 arch
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]

MATRIX = (
    ('ubuntu-24.04', 'Ubuntu 24.04 LTS', 'ubuntu:24.04', ''),
    ('ubuntu-22.04', 'Ubuntu 22.04 LTS', 'ubuntu:22.04', ''),
    ('debian-13', 'Debian 13 Trixie', 'debian:13', ''),
    ('debian-12', 'Debian 12 Bookworm', 'debian:12', ''),
    ('fedora-41', 'Fedora 41', 'fedora:41', ''),
    ('arch', 'Arch Linux / CachyOS family', 'archlinux:latest', ''),
    ('rocky-9', 'Rocky Linux 9 / RHEL 9 family', 'rockylinux:9', ''),
    ('opensuse-15.6', 'openSUSE Leap 15.6', 'opensuse/leap:15.6', ''),
    ('alpine-3.21', 'Alpine 3.21 (musl)', 'alpine:3.21', 'apk add --no-cache bash'),
)


def run_case(key: str, label: str, image: str, bootstrap: str, git_ref: str) -> dict:
    script = ROOT / 'scripts' / 'install-all.sh'
    inner = (
        f'{bootstrap + "; " if bootstrap else ""}'
        'bash /tmp/install-all.sh && '
        '/root/pasadhi/start-pasadhi-cli.sh --help >/dev/null'
    )
    cmd = [
        'docker', 'run', '--rm',
        '-v', f'{script}:/tmp/install-all.sh:ro',
        '-e', 'PASADHI_DIR=/root/pasadhi',
        '-e', f'PASADHI_REF={git_ref}',
        image, 'sh', '-ec', inner,
    ]
    start = time.monotonic()
    proc = subprocess.run(cmd, capture_output=True, text=True)
    elapsed = round(time.monotonic() - start, 1)
    tail = (proc.stdout + '\n' + proc.stderr).strip().splitlines()[-15:]
    return {
        'key': key,
        'label': label,
        'image': image,
        'ok': proc.returncode == 0,
        'exit_code': proc.returncode,
        'seconds': elapsed,
        'tail': tail,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--only', nargs='*', default=[], help='subset of distro keys to test')
    parser.add_argument('--ref', default='main', help='git ref to clone during install')
    parser.add_argument('--json-out', type=Path, help='optional JSON report path')
    args = parser.parse_args()

    selected = [row for row in MATRIX if not args.only or row[0] in args.only]
    results = []
    for key, label, image, bootstrap in selected:
        print(f'==> Testing {label} ({image})...', flush=True)
        res = run_case(key, label, image, bootstrap, args.ref)
        status = 'PASS' if res['ok'] else f'FAIL (exit {res["exit_code"]})'
        print(f'    [{status}] {res["seconds"]}s', flush=True)
        if not res['ok']:
            for line in res['tail']:
                print('      ' + line)
        results.append(res)

    if args.json_out:
        args.json_out.write_text(json.dumps(results, indent=2), encoding='utf-8')
    failed = [r for r in results if not r['ok']]
    print(f'\nSummary: {len(results) - len(failed)}/{len(results)} passed.')
    return 1 if failed else 0


if __name__ == '__main__':
    raise SystemExit(main())
