"""Build PASADHI desktop applications and portable source bundles."""
import argparse
from pathlib import Path
import platform
import plistlib
import runpy
import shutil
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory
import zipfile


ROOT = Path(__file__).resolve().parents[1]
VERSION = runpy.run_path(str(ROOT / 'app' / '__init__.py'))['DESKTOP_VERSION']
NAME = f'PASADHI-Desktop-{VERSION}'


def stage_source(stage):
    package = stage / 'pasadhi'
    package.mkdir()
    for directory in ('app', 'core'):
        shutil.copytree(ROOT / directory, package / directory,
                        ignore=shutil.ignore_patterns('__pycache__', 'test_*.py', '*.png', 'target', '*.exe', 'pasadhi-kernel'))
    shutil.copy2(ROOT / 'brand' / 'logo-light-transparent.png', package / 'app' / 'work_ui')
    for extra_icon in ('pasadhi.ico', 'pasadhi-256.png', 'pasadhi-512.png'):
        icon_src = ROOT / 'brand' / extra_icon
        if icon_src.is_file():
            shutil.copy2(icon_src, package / 'app' / 'work_ui')
    shutil.copy2(ROOT / '__init__.py', package)
    for filename in ('work_cli_launcher.py', 'work_gui_launcher.py', 'LICENSE', 'NOTICE'):
        shutil.copy2(ROOT / filename, stage)
    shutil.copy2(ROOT / 'docs' / 'DESKTOP.th.md', stage / 'README.th.md')


def write_zip(stage, output):
    with zipfile.ZipFile(output, 'w', zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(stage.rglob('*')):
            if path.is_file():
                relative = path.relative_to(stage)
                if 'pqc-bin' in relative.parts or relative.suffix == '.sh':
                    item = zipfile.ZipInfo.from_file(path, relative)
                    item.create_system = 3
                    item.external_attr = 0o100755 << 16
                    archive.writestr(item, path.read_bytes(), compress_type=zipfile.ZIP_DEFLATED)
                else:
                    archive.write(path, relative)


def stage_pqc(stage, binaries, system):
    folder = stage / 'pasadhi' / 'app' / 'pqc-bin'
    if folder.exists():
        shutil.rmtree(folder)
    if binaries is not None:
        files = sorted(binaries.glob(f'pasadhi-pqc-{system}-*'))
        if not files:
            raise FileNotFoundError(f'No PQC binaries for {system} in {binaries}')
        folder.mkdir()
        for binary in files:
            shutil.copy2(binary, folder)
    return folder


def build_source(stage, output, pqc_binaries=None):
    launch = stage / 'PASADHI.command'
    launch.write_text('#!/bin/sh\nset -eu\ncd "$(dirname "$0")"\n'
                      'exec python3 work_gui_launcher.py "$@"\n', encoding='utf-8', newline='\n')
    for system in ('linux', 'macos'):
        stage_pqc(stage, pqc_binaries, 'darwin' if system == 'macos' else system)
        with tarfile.open(output / f'{NAME}-{system}-source.tar.gz', 'w:gz') as archive:
            def set_mode(entry):
                if entry.name.endswith('/PASADHI.command') or (entry.isfile() and '/pqc-bin/' in entry.name):
                    entry.mode = 0o755
                return entry

            archive.add(stage, arcname=NAME, filter=set_mode)
    launch.unlink()
    stage_pqc(stage, pqc_binaries, 'android')
    (stage / 'pasadhi-work.sh').write_text(
        '#!/bin/sh\nset -eu\ncd "$(dirname "$0")"\n'
        'exec python3 work_gui_launcher.py --android "$@"\n',
        encoding='utf-8', newline='\n')
    (stage / 'pasadhi/app/windows_app.py').unlink(missing_ok=True)
    (stage / 'pasadhi/app/desktop_network.py').unlink(missing_ok=True)
    (stage / 'pasadhi.sh').write_text(
        '#!/bin/sh\nset -eu\ncd "$(dirname "$0")"\n'
        'exec python3 work_gui_launcher.py --no-browser "$@"\n',
        encoding='utf-8', newline='\n')
    android_setup = ROOT / 'scripts' / 'setup-android-shortcuts.sh'
    if android_setup.is_file():
        shutil.copy2(android_setup, stage / 'setup-android-shortcuts.sh')
    write_zip(stage, output / f'PASADHI-{VERSION}-android-termux.zip')


def stage_native(stage, system, arch):
    folder = stage / 'pasadhi' / 'app' / 'native-bin'
    if folder.exists():
        shutil.rmtree(folder)
    suffix = '.exe' if system == 'windows' else ''
    candidates = (
        (ROOT / 'core' / 'rust' / 'target' / 'release' / f'pasadhi-core{suffix}', f'pasadhi-core-{system}-{arch}{suffix}'),
        (ROOT / 'core' / 'cpp' / f'pasadhi-kernel{suffix}', f'pasadhi-kernel-{system}-{arch}{suffix}'),
    )
    found = [(src, dst) for src, dst in candidates if src.is_file() and not src.is_symlink()]
    if found:
        folder.mkdir()
        for src, dst in found:
            shutil.copy2(src, folder / dst)
    return folder


def _write_windows_version_file(build, name, description):
    parts = [int(x) for x in VERSION.split('.')[:3]]
    while len(parts) < 4:
        parts.append(0)
    ver_tuple = tuple(parts[:4])
    ver_str = '.'.join(str(x) for x in ver_tuple)
    content = (
        'VSVersionInfo(\n'
        '  ffi=FixedFileInfo(\n'
        f'    filevers={ver_tuple}, prodvers={ver_tuple},\n'
        '    mask=0x3f, flags=0x0, OS=0x40004, fileType=0x1, subtype=0x0, date=(0, 0)\n'
        '  ),\n'
        '  kids=[\n'
        '    StringFileInfo([\n'
        '      StringTable(\n'
        "        '040904B0',\n"
        '        [\n'
        "          StringStruct('CompanyName', 'PASADHI Open Source Project (campong.co.th)'),\n"
        f"          StringStruct('FileDescription', '{description}'),\n"
        f"          StringStruct('FileVersion', '{ver_str}'),\n"
        f"          StringStruct('InternalName', '{name}'),\n"
        "          StringStruct('LegalCopyright', 'Copyright (c) 2026 PASADHI Contributors (MIT License)'),\n"
        f"          StringStruct('OriginalFilename', '{name}.exe'),\n"
        "          StringStruct('ProductName', 'PASADHI Work'),\n"
        f"          StringStruct('ProductVersion', '{VERSION}'),\n"
        '        ]\n'
        '      )\n'
        '    ]),\n'
        '    VarFileInfo([VarStruct(\'Translation\', [1033, 1200])])\n'
        '  ]\n'
        ')\n'
    )
    path = build / f'{name}-version.txt'
    path.write_text(content, encoding='utf-8')
    return path


def build_native(stage, build, output, pqc_binaries=None):
    deps = ROOT / 'paper' / '_build' / 'build-deps'
    if sys.platform == 'win32' and deps.exists():
        sys.path.insert(0, str(deps))
    webview_deps = ROOT / 'paper' / '_build' / 'webview-deps'
    if sys.platform == 'win32' and webview_deps.exists():
        sys.path.insert(0, str(webview_deps))
    import webview  # verify the GUI dependency is available before packaging
    from PyInstaller.__main__ import run

    system = platform.system().lower()
    pqc = stage_pqc(stage, pqc_binaries, system)
    machine = {'amd64': 'amd64', 'x86_64': 'amd64', 'aarch64': 'arm64', 'arm64': 'arm64'}.get(
        platform.machine().lower(), platform.machine().lower())
    native_engines = stage_native(stage, system, machine)
    architecture = {'amd64': 'x64', 'x86_64': 'x64', 'aarch64': 'arm64'}.get(
        platform.machine().lower(), platform.machine().lower())
    product = output / f'PASADHI-{VERSION}-windows-{architecture}' if system == 'windows' else build / 'native'
    options = ['--windowed']
    cli_extra = []
    if system == 'windows':
        work_ver = _write_windows_version_file(build, 'pasadhi-work', 'PASADHI Work — Sovereign Offline AI & Local Compute')
        cli_ver = _write_windows_version_file(build, 'pasadhi-cli', 'PASADHI CLI — Local AI & Hybrid Compute Core')
        win_icon = ROOT / 'brand' / 'pasadhi.ico'
        if not win_icon.is_file():
            win_icon = ROOT / 'brand' / 'logo-light-transparent.png'
        options += ['--onefile', '--icon', str(win_icon), '--version-file', str(work_ver)]
        cli_extra += ['--icon', str(win_icon), '--version-file', str(cli_ver)]
    elif system == 'darwin':
        mac_icon = ROOT / 'brand' / 'pasadhi-512.png'
        if not mac_icon.is_file():
            mac_icon = ROOT / 'brand' / 'pasadhi-256.png'
        if not mac_icon.is_file():
            mac_icon = ROOT / 'brand' / 'logo-light-transparent.png'
        options += ['--onedir', '--icon', str(mac_icon), '--osx-bundle-identifier', 'th.co.campong.pasadhi.work']
    else:
        options += ['--onefile']
    common = ['--noconfirm', '--paths', str(stage), '--distpath', str(product),
              '--workpath', str(build / 'work'), '--specpath', str(build)]
    assets = str(stage / 'pasadhi' / 'app' / 'work_ui') + ':pasadhi/app/work_ui'
    catalog_data = str(stage / 'pasadhi' / 'app' / 'ai_model_list.csv') + ':pasadhi/app'
    if pqc.exists():
        for binary in pqc.iterdir():
            options.extend(('--add-binary', str(binary) + ':pasadhi/app/pqc-bin'))
    if native_engines.exists():
        for binary in native_engines.iterdir():
            options.extend(('--add-binary', str(binary) + ':pasadhi/app/native-bin'))
    run([*common, '--name', 'pasadhi-work', *options, '--add-data', assets, '--add-data', catalog_data,
         '--collect-data', 'webview', str(stage / 'work_gui_launcher.py')])
    run([*common, '--name', 'pasadhi-cli', '--onefile', *cli_extra, '--add-data', catalog_data,
         str(stage / 'work_cli_launcher.py')])
    if system == 'windows':
        shutil.copy2(stage / 'README.th.md', product)
    if system != 'windows':
        label = 'macos' if system == 'darwin' else system
        app = product / ('pasadhi-work.app' if system == 'darwin' else 'pasadhi-work')
        if system == 'darwin':
            path = app / 'Contents' / 'Info.plist'
            info = plistlib.loads(path.read_bytes())
            info['NSCameraUsageDescription'] = 'PASADHI uses the camera when you attach a photo.'
            info['NSMicrophoneUsageDescription'] = 'PASADHI uses the microphone for local dictation.'
            path.write_bytes(plistlib.dumps(info))
            subprocess.run(['codesign', '--force', '--sign', '-', '--deep', str(app)], check=True)
        with tarfile.open(output / f'{NAME}-{label}-{architecture}.tar.gz', 'w:gz') as archive:
            archive.add(app, arcname=app.name)
            archive.add(product / 'pasadhi-cli', arcname='pasadhi-cli')
            for filename in ('LICENSE', 'NOTICE', 'README.th.md'):
                archive.add(stage / filename, arcname=filename)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('kind', choices=('native', 'source'))
    parser.add_argument('--output', type=Path, default=ROOT / 'output' / 'releases')
    parser.add_argument('--pqc-binaries', type=Path, help='directory of built pasadhi-pqc platform executables')
    args = parser.parse_args(argv)
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    work = ROOT / 'paper' / '_build'
    work.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix='desktop-', dir=work) as temporary:
        build = Path(temporary)
        source = build / 'source'
        source.mkdir()
        stage_source(source)
        if args.kind == 'native':
            build_native(source, build, output, args.pqc_binaries)
        else:
            build_source(source, output, args.pqc_binaries)


if __name__ == '__main__':
    main()
