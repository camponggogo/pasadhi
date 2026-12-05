"""Package the Work stylesheet as an opt-in, version-bound release asset."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import zipfile


ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('base')
    parser.add_argument('version')
    parser.add_argument('--output', type=Path, default=ROOT / 'output' / 'releases')
    args = parser.parse_args()
    def number(value):
        if not re.fullmatch(r'(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)', value):
            parser.error('base and version must be major.minor.patch')
        return tuple(map(int, value.split('.')))
    if number(args.base) >= number(args.version):
        parser.error('version must be newer than base')
    css = (ROOT / 'app' / 'work_ui' / 'work.css').read_bytes()
    if len(css) > 1024**2:
        parser.error('stylesheet exceeds 1 MiB')
    metadata = {'base': args.base, 'version': args.version,
                'files': {'work.css': hashlib.sha256(css).hexdigest()}}
    args.output.mkdir(parents=True, exist_ok=True)
    path = args.output / f'PASADHI-{args.version}-ui-patch.zip'
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as archive:
        archive.writestr('manifest.json', json.dumps(metadata))
        archive.writestr('work.css', css)
    print(path)


if __name__ == '__main__':
    main()
