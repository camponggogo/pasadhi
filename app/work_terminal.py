"""Permission-Gated Terminal, PowerShell, Command & Polyglot Compiler Runner.

Disabled by default until explicitly granted in Settings. Enforces workspace-scoped
cwd, hard execution timeouts, bounded output, destructive command guardrails, and
supports compiling/running every major programming language installed on the host.
"""
from __future__ import annotations

import hashlib
import os
from pathlib import Path
import re
import secrets
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from urllib.parse import urlsplit
import webbrowser

MAX_OUTPUT_CHARS = 64 * 1024
MAX_TIMEOUT_SEC = 120
DEFAULT_TIMEOUT_SEC = 30
ALLOWED_SHELLS = ('auto', 'powershell', 'pwsh', 'cmd', 'bash', 'sh', 'zsh')
ALLOWED_TARGETS = ('host', 'vps')

# Hard guardrail against catastrophic host-wiping commands even when terminal is enabled.
_DANGEROUS_PATTERNS = (
    re.compile(r'\brm\s+-[a-z]*r[a-z]*f[a-z]*\s+/(?:\s|$|\*)', re.IGNORECASE),
    re.compile(r'\bformat\s+[a-z]:', re.IGNORECASE),
    re.compile(r'\bmkfs\.[a-z0-9]+', re.IGNORECASE),
    re.compile(r'\bdd\s+.*\bof=/dev/(?:sd|nvme|hd|disk)', re.IGNORECASE),
    re.compile(r':\(\)\s*\{\s*:\s*\|\s*:\s*&\s*\}\s*;\s*:'),
    re.compile(r'\bdel\s+/[fqs\s]+c:\\(?:\*|\s|$)', re.IGNORECASE),
    re.compile(r'\bshutdown\s+[-/](?:s|r|h|p)\b', re.IGNORECASE),
)

LANGUAGE_SPECS = {
    'python': {'label': 'Python', 'ext': '.py', 'bins': ('python3', 'python', 'py')},
    'javascript': {'label': 'JavaScript (Node.js)', 'ext': '.js', 'bins': ('node',)},
    'typescript': {'label': 'TypeScript', 'ext': '.ts', 'bins': ('tsx', 'ts-node', 'tsc')},
    'c': {'label': 'C (Clang/GCC)', 'ext': '.c', 'bins': ('clang', 'gcc', 'cc')},
    'cpp': {'label': 'C++20 (Clang++/G++)', 'ext': '.cpp', 'bins': ('clang++', 'g++', 'c++')},
    'rust': {'label': 'Rust (rustc/cargo)', 'ext': '.rs', 'bins': ('rustc', 'cargo')},
    'go': {'label': 'Go', 'ext': '.go', 'bins': ('go',)},
    'java': {'label': 'Java (javac/java)', 'ext': '.java', 'bins': ('javac', 'java')},
    'csharp': {'label': 'C# (.NET)', 'ext': '.cs', 'bins': ('dotnet', 'csc')},
    'php': {'label': 'PHP', 'ext': '.php', 'bins': ('php',)},
    'ruby': {'label': 'Ruby', 'ext': '.rb', 'bins': ('ruby',)},
    'perl': {'label': 'Perl', 'ext': '.pl', 'bins': ('perl',)},
    'lua': {'label': 'Lua', 'ext': '.lua', 'bins': ('lua', 'luajit')},
    'zig': {'label': 'Zig', 'ext': '.zig', 'bins': ('zig',)},
    'dart': {'label': 'Dart', 'ext': '.dart', 'bins': ('dart',)},
    'swift': {'label': 'Swift', 'ext': '.swift', 'bins': ('swift', 'swiftc')},
    'kotlin': {'label': 'Kotlin', 'ext': '.kt', 'bins': ('kotlinc',)},
    'r': {'label': 'R', 'ext': '.R', 'bins': ('Rscript',)},
    'julia': {'label': 'Julia', 'ext': '.jl', 'bins': ('julia',)},
    'powershell': {'label': 'PowerShell', 'ext': '.ps1', 'bins': ('pwsh', 'powershell')},
    'bash': {'label': 'Bash / Shell', 'ext': '.sh', 'bins': ('bash', 'sh')},
    'batch': {'label': 'Windows Command (CMD)', 'ext': '.cmd', 'bins': ('cmd',)},
}


def _find_shell_binary(shell_id: str) -> str | None:
    sh = shell_id.lower().strip()
    if sh == 'pwsh':
        found = shutil.which('pwsh')
        if found:
            return found
        if sys.platform == 'win32':
            for cand in (
                r'C:\Program Files\PowerShell\7\pwsh.exe',
                r'C:\Program Files\PowerShell\7-preview\pwsh.exe',
            ):
                if os.path.isfile(cand):
                    return cand
        return None
    if sh == 'powershell':
        return shutil.which('powershell') or (
            r'C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe'
            if sys.platform == 'win32' and os.path.isfile(r'C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe')
            else None
        )
    if sh == 'cmd':
        if sys.platform != 'win32':
            return None
        return shutil.which('cmd') or os.environ.get('ComSpec') or r'C:\Windows\System32\cmd.exe'
    if sh in ('bash', 'sh'):
        if sys.platform == 'win32':
            # Prefer Git Bash / MSYS2 over System32 WSL stub if WSL has no distro
            for cand in (
                rf'C:\Program Files\Git\bin\{sh}.exe',
                rf'C:\Program Files\Git\usr\bin\{sh}.exe',
                rf'C:\msys64\usr\bin\{sh}.exe',
            ):
                if os.path.isfile(cand):
                    return cand
            found = shutil.which(sh)
            if found and 'system32' not in found.lower():
                return found
            return found
        return shutil.which(sh)
    if sh == 'zsh':
        return shutil.which('zsh')
    return shutil.which(sh)


def detect_os_shells() -> list[dict]:
    """Detect real OS shells & terminal emulators installed on this host."""
    os_name = 'windows' if sys.platform == 'win32' else ('macos' if sys.platform == 'darwin' else 'linux')
    specs = [
        ('pwsh', 'PowerShell 7+ (pwsh)'),
        ('powershell', 'Windows PowerShell'),
        ('cmd', 'Command Prompt (CMD)'),
        ('bash', 'Bash'),
        ('sh', 'POSIX Shell (sh)'),
        ('zsh', 'Zsh'),
    ]
    items = []
    for sid, label in specs:
        exe = _find_shell_binary(sid)
        items.append({
            'id': sid,
            'label': label,
            'available': bool(exe),
            'binary': exe or '',
            'os': os_name,
        })
    # Detect native OS terminal app
    native_term = None
    if sys.platform == 'win32':
        native_term = shutil.which('wt') or _find_shell_binary('pwsh') or _find_shell_binary('powershell') or _find_shell_binary('cmd')
    elif sys.platform == 'darwin':
        native_term = '/System/Applications/Utilities/Terminal.app' if os.path.exists('/System/Applications/Utilities/Terminal.app') else 'Terminal'
    else:
        for cand in ('x-terminal-emulator', 'gnome-terminal', 'konsole', 'xfce4-terminal', 'alacritty', 'kitty', 'xterm'):
            found = shutil.which(cand)
            if found:
                native_term = found
                break
    return {
        'os': os_name,
        'shells': items,
        'native_terminal': native_term or '',
    }


def _find_binary(candidates: tuple[str, ...]) -> str | None:
    if 'python' in candidates or 'python3' in candidates:
        if sys.executable and Path(sys.executable).is_file() and Path(sys.executable).stem.lower().startswith('python'):
            return sys.executable
    for name in candidates:
        found = shutil.which(name)
        if found and not (sys.platform == 'win32' and 'windowsapps' in found.lower()):
            return found
    # Also inspect PASADHI local toolchain folder on Windows if installed by install-all.ps1
    local_app = os.environ.get('LOCALAPPDATA', '')
    if local_app:
        tc_root = Path(local_app) / 'pasadhi-toolchains'
        for name in candidates:
            for sub in ('go/bin', 'llvm-mingw/bin', 'rust/bin'):
                cand = tc_root / sub / (name + ('.exe' if sys.platform == 'win32' else ''))
                if cand.is_file():
                    return str(cand)
    return None


def detect_toolchains() -> list[dict]:
    items = []
    for lang, spec in LANGUAGE_SPECS.items():
        binary = _find_binary(spec['bins'])
        items.append({
            'id': lang,
            'label': spec['label'],
            'ext': spec['ext'],
            'available': bool(binary),
            'binary': binary or '',
        })
    return items


def _resolve_safe_cwd(cwd: Path | str | None, workspace: Path | str | None = None) -> Path:
    base = Path(workspace).expanduser().resolve() if workspace else Path.home().resolve()
    if not base.is_dir():
        base = Path.home().resolve()
    if not cwd:
        return base
    target = Path(cwd).expanduser()
    if not target.is_absolute():
        target = base / target
    target = target.resolve()
    if not target.is_dir():
        raise ValueError(f'ไม่พบโฟลเดอร์ทำงาน: {target}')
    if workspace and not target.is_relative_to(base):
        raise ValueError('โฟลเดอร์ทำงานของ Terminal ต้องอยู่ภายใน Workspace ที่อนุญาต')
    return target


def _check_command_safety(command: str) -> None:
    if not isinstance(command, str) or not command.strip():
        raise ValueError('กรุณาระบุคำสั่งที่ต้องการรัน')
    if '\0' in command or len(command) > 16_000:
        raise ValueError('คำสั่งไม่ถูกต้องหรือยาวเกิน 16,000 ตัวอักษร')
    for pattern in _DANGEROUS_PATTERNS:
        if pattern.search(command):
            raise ValueError('บล็อกคำสั่งที่มีความเสี่ยงทำลายระบบหลัก (Destructive command guardrail)')


def _build_shell_argv(shell: str, command: str) -> tuple[list[str], str]:
    sh = str(shell or 'auto').strip().lower()
    if sh not in ALLOWED_SHELLS:
        raise ValueError(f'ไม่รองรับ Shell: {sh}')
    if sh == 'auto':
        if sys.platform == 'win32':
            sh = 'pwsh' if shutil.which('pwsh') else 'powershell'
        else:
            sh = 'bash' if shutil.which('bash') else 'sh'
    if sh in ('powershell', 'pwsh'):
        exe = _find_binary(('pwsh', 'powershell')) if sh == 'pwsh' else _find_binary(('powershell', 'pwsh'))
        if not exe:
            raise ValueError('ไม่พบ PowerShell บนเครื่องนี้')
        return [exe, '-NoProfile', '-NonInteractive', '-Command', command], sh
    if sh == 'cmd':
        exe = shutil.which('cmd') or os.environ.get('ComSpec') or 'cmd.exe'
        return [exe, '/d', '/c', command], 'cmd'
    if sh in ('bash', 'sh', 'zsh'):
        exe = shutil.which(sh) or shutil.which('sh')
        if not exe:
            raise ValueError(f'ไม่พบ {sh} บนเครื่องนี้')
        flag = '-lc' if sh in ('bash', 'zsh') else '-c'
        return [exe, flag, command], sh
    raise ValueError(f'ไม่รองรับ Shell: {sh}')


def _exec_argv(argv: list[str], cwd: Path, timeout: int) -> dict:
    started = time.perf_counter()
    try:
        proc = subprocess.run(
            argv,
            cwd=str(cwd),
            capture_output=True,
            stdin=subprocess.DEVNULL,
            text=True,
            encoding='utf-8',
            errors='replace',
            timeout=timeout,
            creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0),
        )
        duration_ms = round((time.perf_counter() - started) * 1000, 1)
        return {
            'ok': proc.returncode == 0,
            'exit_code': proc.returncode,
            'stdout': proc.stdout[:MAX_OUTPUT_CHARS],
            'stderr': proc.stderr[:MAX_OUTPUT_CHARS],
            'duration_ms': duration_ms,
        }
    except subprocess.TimeoutExpired as exc:
        duration_ms = round((time.perf_counter() - started) * 1000, 1)
        out = (exc.stdout or '') if isinstance(exc.stdout, str) else ''
        err = (exc.stderr or '') if isinstance(exc.stderr, str) else ''
        return {
            'ok': False,
            'exit_code': -1,
            'stdout': out[:MAX_OUTPUT_CHARS],
            'stderr': (err + f'\n[Timed out after {timeout}s]')[:MAX_OUTPUT_CHARS],
            'duration_ms': duration_ms,
        }


def run_terminal_command(
    command: str,
    *,
    shell: str = 'auto',
    cwd: Path | str | None = None,
    workspace: Path | str | None = None,
    timeout: int = DEFAULT_TIMEOUT_SEC,
    permissions: dict | None = None,
) -> dict:
    perms = permissions if isinstance(permissions, dict) else {}
    if perms.get('enabled') is not True:
        raise PermissionError('ยังไม่ได้เปิดสิทธิ์รัน Terminal / PowerShell / Command — เปิดสิทธิ์ในหน้า ตั้งค่าในเครื่อง ก่อนใช้งาน')
    _check_command_safety(command)
    safe_cwd = _resolve_safe_cwd(cwd, workspace=workspace)
    clean_timeout = max(1, min(MAX_TIMEOUT_SEC, int(timeout or DEFAULT_TIMEOUT_SEC)))
    argv, resolved_shell = _build_shell_argv(shell, command)
    res = _exec_argv(argv, safe_cwd, clean_timeout)
    return {
        **res,
        'shell': resolved_shell,
        'cwd': str(safe_cwd),
        'command': command,
    }


def compile_and_run(
    *,
    language: str,
    code: str = '',
    file_path: Path | str | None = None,
    workspace: Path | str | None = None,
    timeout: int = DEFAULT_TIMEOUT_SEC,
    permissions: dict | None = None,
) -> dict:
    perms = permissions if isinstance(permissions, dict) else {}
    if perms.get('enabled') is not True or perms.get('allow_compilers', True) is not True:
        raise PermissionError('ยังไม่ได้เปิดสิทธิ์รัน Compiler — เปิดสิทธิ์ Terminal & Compilers ในหน้า ตั้งค่าในเครื่อง ก่อนใช้งาน')

    lang = str(language or '').strip().lower()
    aliases = {'py': 'python', 'js': 'javascript', 'node': 'javascript', 'ts': 'typescript',
               'c++': 'cpp', 'rs': 'rust', 'golang': 'go', 'cs': 'csharp', 'ps1': 'powershell',
               'sh': 'bash', 'cmd': 'batch'}
    lang = aliases.get(lang, lang)
    if lang not in LANGUAGE_SPECS:
        raise ValueError(f'ไม่รองรับภาษา: {language}')

    spec = LANGUAGE_SPECS[lang]
    binary = _find_binary(spec['bins'])
    if not binary:
        raise ValueError(f'ไม่พบคอมไพเลอร์หรือรันไทม์สำหรับ {spec["label"]} ({", ".join(spec["bins"])}) บนเครื่องนี้')

    safe_cwd = _resolve_safe_cwd(None, workspace=workspace)
    clean_timeout = max(1, min(MAX_TIMEOUT_SEC, int(timeout or DEFAULT_TIMEOUT_SEC)))

    if file_path:
        src = Path(file_path).expanduser()
        if not src.is_absolute():
            src = safe_cwd / src
        src = src.resolve()
        if not src.is_file() or (workspace and not src.is_relative_to(safe_cwd)):
            raise ValueError('ไม่พบไฟล์ซอร์สโค้ดภายใน Workspace')
        code_text = None
    else:
        if not isinstance(code, str) or not code.strip():
            raise ValueError('กรุณาระบุซอร์สโค้ดหรือไฟล์ที่ต้องการคอมไพล์และรัน')
        if '\0' in code or len(code.encode('utf-8')) > 256 * 1024:
            raise ValueError('ซอร์สโค้ดต้องเป็นข้อความ UTF-8 ไม่เกิน 256 KB')
        src = None
        code_text = code

    with tempfile.TemporaryDirectory(prefix='pasadhi-compile-') as tmp:
        tmp_dir = Path(tmp)
        if src is None:
            fname = 'Main.java' if lang == 'java' else ('main' + spec['ext'])
            src = tmp_dir / fname
            src.write_text(code_text, encoding='utf-8')
        exe_suffix = '.exe' if sys.platform == 'win32' else ''
        out_bin = tmp_dir / ('prog' + exe_suffix)

        # Compiled languages: compile then run
        if lang in ('c', 'cpp'):
            std_flag = '-std=c++20' if lang == 'cpp' else '-std=c17'
            comp = _exec_argv([binary, std_flag, '-O2', str(src), '-o', str(out_bin)], safe_cwd, clean_timeout)
            if not comp['ok']:
                return {**comp, 'language': lang, 'compiler': binary, 'stage': 'compile'}
            run_res = _exec_argv([str(out_bin)], safe_cwd, clean_timeout)
            return {**run_res, 'language': lang, 'compiler': binary, 'stage': 'run'}

        if lang == 'rust':
            rustc = _find_binary(('rustc',))
            if not rustc:
                raise ValueError('ไม่พบ rustc บนเครื่องนี้')
            comp = _exec_argv([rustc, '-O', str(src), '-o', str(out_bin)], safe_cwd, clean_timeout)
            if not comp['ok']:
                return {**comp, 'language': lang, 'compiler': rustc, 'stage': 'compile'}
            run_res = _exec_argv([str(out_bin)], safe_cwd, clean_timeout)
            return {**run_res, 'language': lang, 'compiler': rustc, 'stage': 'run'}

        if lang == 'go':
            run_res = _exec_argv([binary, 'run', str(src)], tmp_dir if code_text is not None else safe_cwd, clean_timeout)
            return {**run_res, 'language': lang, 'compiler': binary, 'stage': 'run'}

        if lang == 'java':
            javac = _find_binary(('javac',))
            java = _find_binary(('java',))
            if not javac or not java:
                raise ValueError('ต้องติดตั้ง JDK (javac และ java) เพื่อคอมไพล์ Java')
            comp = _exec_argv([javac, '-d', str(tmp_dir), str(src)], safe_cwd, clean_timeout)
            if not comp['ok']:
                return {**comp, 'language': lang, 'compiler': javac, 'stage': 'compile'}
            run_res = _exec_argv([java, '-cp', str(tmp_dir), src.stem], safe_cwd, clean_timeout)
            return {**run_res, 'language': lang, 'compiler': java, 'stage': 'run'}

        if lang == 'zig':
            run_res = _exec_argv([binary, 'run', str(src)], safe_cwd, clean_timeout)
            return {**run_res, 'language': lang, 'compiler': binary, 'stage': 'run'}

        if lang == 'powershell':
            run_res = _exec_argv([binary, '-NoProfile', '-NonInteractive', '-File', str(src)], safe_cwd, clean_timeout)
            return {**run_res, 'language': lang, 'compiler': binary, 'stage': 'run'}

        if lang == 'batch':
            run_res = _exec_argv([binary, '/d', '/c', str(src)], safe_cwd, clean_timeout)
            return {**run_res, 'language': lang, 'compiler': binary, 'stage': 'run'}

        if lang == 'typescript' and Path(binary).stem.lower() == 'tsc':
            comp = _exec_argv([binary, '--outDir', str(tmp_dir), str(src)], safe_cwd, clean_timeout)
            if not comp['ok']:
                return {**comp, 'language': lang, 'compiler': binary, 'stage': 'compile'}
            node = _find_binary(('node',))
            js_file = tmp_dir / (src.stem + '.js')
            if node and js_file.is_file():
                run_res = _exec_argv([node, str(js_file)], safe_cwd, clean_timeout)
                return {**run_res, 'language': lang, 'compiler': f'{binary}+{node}', 'stage': 'run'}
            return {**comp, 'language': lang, 'compiler': binary, 'stage': 'compile'}

        # Direct interpreted languages (python, node, php, ruby, perl, lua, dart, swift, Rscript, julia, bash)
        run_res = _exec_argv([binary, str(src)], safe_cwd, clean_timeout)
        return {**run_res, 'language': lang, 'compiler': binary, 'stage': 'run'}


def _interactive_shell_argv(shell: str) -> tuple[list[str], str]:
    sh = str(shell or 'auto').strip().lower()
    if sh not in ALLOWED_SHELLS:
        raise ValueError(f'ไม่รองรับ Shell: {sh}')
    if sh == 'auto':
        if sys.platform == 'win32':
            sh = 'pwsh' if _find_shell_binary('pwsh') else 'powershell'
        else:
            sh = 'bash' if _find_shell_binary('bash') else 'sh'
    exe = _find_shell_binary(sh)
    if not exe:
        raise ValueError(f'ไม่พบ {sh} บนเครื่องนี้')
    if sh in ('pwsh', 'powershell'):
        return [exe, '-NoLogo', '-NoExit', '-Command', '-'], sh
    if sh == 'cmd':
        return [exe, '/Q', '/K', 'chcp 65001>nul'], 'cmd'
    if sh in ('bash', 'zsh'):
        return [exe, '-i'] if sys.platform != 'win32' else [exe, '--login', '-i'], sh
    return [exe, '-i'], sh


def _build_vps_env(workspace: Path, config_dir: Path | None) -> dict[str, str]:
    """Prepare environment pointing to local PASADHI VPS runtime, vps-models, and local toolchains."""
    env = {
        k: v for k, v in os.environ.items()
        if k not in {'PASADHI_SESSION', 'PASADHI_TOKEN', 'DOCKER_HOST', 'DOCKER_CONTEXT', 'DOCKER_TLS_VERIFY', 'DOCKER_CERT_PATH'}
    }
    env['PYTHONIOENCODING'] = 'utf-8'
    env['TERM'] = 'xterm-256color'
    env['PASADHI_TERMINAL'] = '1'
    env['PASADHI_VPS'] = '1'
    env['PASADHI_WORKSPACE'] = str(workspace)
    path_parts = []
    if config_dir is not None:
        cfg = Path(config_dir).resolve()
        env['PASADHI_VPS_HOME'] = str(cfg)
        env['OLLAMA_MODELS'] = str((cfg / 'vps-models').resolve())
        env['OLLAMA_NO_CLOUD'] = '1'
        for rt in (cfg / 'ollama-runtime', cfg / 'ollama-runtime' / 'bin'):
            if rt.is_dir():
                path_parts.append(str(rt))
    local_app = os.environ.get('LOCALAPPDATA', '')
    if local_app:
        tc_root = Path(local_app) / 'pasadhi-toolchains'
        for sub in ('ollama', 'go/bin', 'llvm-mingw/bin', 'rust/bin'):
            cand = tc_root / sub
            if cand.is_dir():
                path_parts.append(str(cand))
    if path_parts:
        env['PATH'] = os.pathsep.join(path_parts + [env.get('PATH', '')])
    return env


def _docker_local_image_ready(image: str) -> tuple[str | None, str | None]:
    binary = shutil.which('docker')
    if not binary:
        return None, None
    env = {k: v for k, v in os.environ.items()
           if k not in {'DOCKER_HOST', 'DOCKER_CONTEXT', 'DOCKER_TLS', 'DOCKER_TLS_VERIFY', 'DOCKER_CERT_PATH'}}
    try:
        host = subprocess.run(
            [binary, 'context', 'inspect', '--format', '{{.Endpoints.docker.Host}}'],
            capture_output=True, text=True, timeout=4, env=env,
            creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0),
        ).stdout.strip()
        if not (re.fullmatch(r'unix:///[^\r\n]+', host) or re.fullmatch(r'npipe:////\./pipe/[A-Za-z0-9_.-]+', host)):
            return None, None
        insp = subprocess.run(
            [binary, '--host', host, 'image', 'inspect', image, '--format', '{{.Id}}'],
            capture_output=True, text=True, timeout=5, env=env,
            creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0),
        )
        if insp.returncode == 0 and insp.stdout.strip():
            return binary, host
    except (OSError, subprocess.SubprocessError):
        pass
    return None, None


class InteractiveTerminalSession:
    """Persistent real OS or Local PASADHI VPS shell subprocess with UTF-8 streaming output buffer."""

    def __init__(self, session_id: str, shell: str, cwd: Path, *, target: str = 'host', config_dir: Path | None = None):
        self.id = session_id
        self.target = target if target in ALLOWED_TARGETS else 'host'
        self.cwd = cwd
        self.vps_mode = 'host'
        docker_info = None
        if self.target == 'vps':
            from . import work_vps
            docker_info = _docker_local_image_ready(work_vps.IMAGE)

        if docker_info and docker_info[0] and docker_info[1]:
            binary, host = docker_info
            base_dir = Path(config_dir).resolve() if config_dir else cwd
            vol_key = hashlib.sha256(str(base_dir).encode()).hexdigest()[:12]
            argv = [
                binary, '--host', host, 'run', '--rm', '-i',
                '--network', 'none',
                '--security-opt', 'no-new-privileges', '--cap-drop', 'ALL',
                '--pids-limit', '256',
                '--mount', f'type=bind,src={cwd},dst=/workspace',
                '--mount', f'type=volume,src=pasadhi-work-{vol_key}-models,dst=/models',
                '-w', '/workspace',
                '-e', 'OLLAMA_MODELS=/models', '-e', 'OLLAMA_NO_CLOUD=1', '-e', 'PASADHI_VPS=1',
                '-e', 'TERM=xterm-256color',
                '--entrypoint', '/bin/bash',
                work_vps.IMAGE, '-i',
            ]
            resolved = 'bash'
            self.vps_mode = 'docker'
            env = {k: v for k, v in os.environ.items()
                   if k not in {'PASADHI_SESSION', 'PASADHI_TOKEN', 'DOCKER_HOST', 'DOCKER_CONTEXT', 'DOCKER_TLS_VERIFY', 'DOCKER_CERT_PATH'}}
            banner = 'PASADHI Docker VPS Terminal [bash · /workspace]\n'
        else:
            argv, resolved = _interactive_shell_argv(shell)
            if self.target == 'vps':
                self.vps_mode = 'native-ollama'
                env = _build_vps_env(cwd, config_dir)
                banner = f'PASADHI Local VPS Terminal [{resolved} · native-ollama: {argv[0]}]\nWorking directory: {self.cwd}\n'
            else:
                env = {k: v for k, v in os.environ.items() if k not in {'PASADHI_SESSION', 'PASADHI_TOKEN'}}
                env['PYTHONIOENCODING'] = 'utf-8'
                env['TERM'] = 'xterm-256color'
                env['PASADHI_TERMINAL'] = '1'
                banner = f'PASADHI OS Terminal [{resolved}: {argv[0]}]\nWorking directory: {self.cwd}\n'

        self.shell = resolved
        self.binary = argv[0]
        self._lock = threading.Lock()
        self._chunks: list[tuple[int, str]] = []
        self._seq = 0
        self._closed = False
        self.proc = subprocess.Popen(
            argv,
            cwd=str(cwd),
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            env=env,
            bufsize=0,
            creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0),
        )
        self._append_locked(banner)
        if self.vps_mode != 'docker' and self.shell in ('pwsh', 'powershell') and self.proc.stdin:
            try:
                init_cmd = '[Console]::InputEncoding=[Console]::OutputEncoding=[System.Text.UTF8Encoding]::new($false); $OutputEncoding=[Console]::OutputEncoding\n'
                self.proc.stdin.write(init_cmd.encode('utf-8'))
                self.proc.stdin.flush()
            except OSError:
                pass
        self._reader = threading.Thread(target=self._read_loop, daemon=True)
        self._reader.start()

    def _append_locked(self, text: str) -> None:
        if not text:
            return
        self._seq += 1
        self._chunks.append((self._seq, text))
        if len(self._chunks) > 400:
            self._chunks = self._chunks[-300:]

    def _read_loop(self) -> None:
        stream = self.proc.stdout
        if stream is None:
            return
        while True:
            try:
                data = stream.read(4096) if hasattr(stream, 'read1') else os.read(stream.fileno(), 4096)
            except OSError:
                break
            if not data:
                break
            text = data.decode('utf-8', errors='replace')
            with self._lock:
                self._append_locked(text)
        code = self.proc.poll()
        with self._lock:
            self._closed = True
            self._append_locked(f'\n[Shell exited with code {code}]\n')

    def write(self, command: str) -> None:
        if self._closed or self.proc.poll() is not None or self.proc.stdin is None:
            raise RuntimeError('Terminal session ปิดอยู่แล้ว กรุณากดเริ่ม Shell ใหม่')
        line = command.rstrip('\r\n') + '\n'
        with self._lock:
            if self.shell in ('pwsh', 'powershell', 'cmd'):
                self._append_locked(f'> {command}\n')
        self.proc.stdin.write(line.encode('utf-8'))
        self.proc.stdin.flush()

    def poll(self, since_seq: int = 0) -> dict:
        with self._lock:
            chunks = [{'seq': seq, 'text': txt} for seq, txt in self._chunks if seq > since_seq]
            new_text = ''.join(item['text'] for item in chunks)
            latest_seq = self._seq
            rc = self.proc.poll()
            alive = (not self._closed) and (rc is None)
        prompt_map = {'pwsh': 'pwsh>', 'powershell': 'PS>', 'cmd': 'CMD>', 'bash': '$', 'sh': '$', 'zsh': '%'}
        prompt_str = f'vps:{prompt_map.get(self.shell, "$")}' if self.target == 'vps' else prompt_map.get(self.shell, '>')
        return {
            'ok': True,
            'session_id': self.id,
            'shell': self.shell,
            'target': self.target,
            'vps_mode': self.vps_mode,
            'prompt': prompt_str,
            'binary': self.binary,
            'cwd': '/workspace' if self.vps_mode == 'docker' else str(self.cwd),
            'alive': alive,
            'exit_code': rc,
            'seq': latest_seq,
            'next_seq': latest_seq,
            'output': new_text,
            'chunks': chunks,
        }

    def close(self) -> None:
        with self._lock:
            self._closed = True
        try:
            if self.proc.stdin:
                self.proc.stdin.close()
        except OSError:
            pass
        if self.proc.poll() is None:
            try:
                self.proc.terminate()
                self.proc.wait(timeout=1.5)
            except Exception:
                try:
                    self.proc.kill()
                except OSError:
                    pass


class TerminalSessionManager:
    """Manages interactive Side-Window OS terminal sessions."""

    def __init__(self):
        self._lock = threading.Lock()
        self._sessions: dict[str, InteractiveTerminalSession] = {}

    def start(self, *, shell: str = 'auto', cwd: Path | str | None = None, workspace: Path | str | None = None, permissions: dict | None = None, target: str = 'host', config_dir: Path | str | None = None) -> dict:
        perms = permissions if isinstance(permissions, dict) else {}
        if perms.get('enabled') is not True:
            raise PermissionError('ยังไม่ได้เปิดสิทธิ์รัน Terminal / PowerShell / Command — เปิดสิทธิ์ในหน้า ตั้งค่าในเครื่อง ก่อนใช้งาน')
        tgt = str(target or 'host').strip().lower()
        if tgt not in ALLOWED_TARGETS:
            raise ValueError(f'ไม่รองรับเป้าหมาย Terminal: {target}')
        safe_cwd = _resolve_safe_cwd(cwd, workspace=workspace)
        sid = secrets.token_hex(8)
        sess = InteractiveTerminalSession(sid, shell, safe_cwd, target=tgt, config_dir=Path(config_dir) if config_dir else None)
        with self._lock:
            # Cap active interactive shells per app instance to prevent resource exhaustion
            while len(self._sessions) >= 6:
                oldest_id, oldest = next(iter(self._sessions.items()))
                self._sessions.pop(oldest_id, None)
                oldest.close()
            self._sessions[sid] = sess
        time.sleep(0.08)
        return sess.poll(0)

    def send_input(self, session_id: str, command: str, *, permissions: dict | None = None) -> dict:
        perms = permissions if isinstance(permissions, dict) else {}
        if perms.get('enabled') is not True:
            raise PermissionError('ยังไม่ได้เปิดสิทธิ์รัน Terminal / PowerShell / Command')
        _check_command_safety(command)
        with self._lock:
            sess = self._sessions.get(session_id)
        if not sess:
            raise ValueError('ไม่พบ Terminal session — กำลังเปิดเซสชันใหม่')
        sess.write(command)
        time.sleep(0.08)
        return sess.poll(0)

    def poll(self, session_id: str, since_seq: int = 0) -> dict:
        with self._lock:
            sess = self._sessions.get(session_id)
        if not sess:
            raise ValueError('ไม่พบ Terminal session')
        return sess.poll(since_seq)

    def close(self, session_id: str) -> None:
        with self._lock:
            sess = self._sessions.pop(session_id, None)
        if sess:
            sess.close()

    def close_all(self) -> None:
        with self._lock:
            items = list(self._sessions.values())
            self._sessions.clear()
        for sess in items:
            sess.close()


def open_native_os_terminal(*, shell: str = 'auto', cwd: Path | str | None = None, workspace: Path | str | None = None, permissions: dict | None = None, target: str = 'host', config_dir: Path | str | None = None) -> dict:
    perms = permissions if isinstance(permissions, dict) else {}
    if perms.get('enabled') is not True:
        raise PermissionError('ยังไม่ได้เปิดสิทธิ์รัน Terminal — เปิดสิทธิ์ในหน้า ตั้งค่าในเครื่อง ก่อนใช้งาน')
    safe_cwd = _resolve_safe_cwd(cwd, workspace=workspace)
    tgt = str(target or 'host').strip().lower()
    if tgt not in ALLOWED_TARGETS:
        raise ValueError(f'ไม่รองรับเป้าหมาย Terminal: {target}')
    launch_env = _build_vps_env(safe_cwd, Path(config_dir) if config_dir else None) if tgt == 'vps' else None
    sh = str(shell or 'auto').strip().lower()
    if sh not in ALLOWED_SHELLS:
        raise ValueError(f'ไม่รองรับ Shell: {sh}')
    if sh == 'auto':
        sh = ('pwsh' if _find_shell_binary('pwsh') else 'powershell') if sys.platform == 'win32' else ('bash' if _find_shell_binary('bash') else 'sh')

    if sys.platform == 'win32':
        wt = shutil.which('wt')
        exe = _find_shell_binary(sh) or _find_shell_binary('powershell') or _find_shell_binary('cmd')
        if not exe:
            raise ValueError('ไม่พบโปรแกรม Terminal บน Windows')
        if wt and sh in ('pwsh', 'powershell', 'cmd', 'bash'):
            argv = [wt, '-d', str(safe_cwd), exe]
        elif sh == 'cmd':
            argv = [exe, '/K', f'cd /d "{safe_cwd}"']
        else:
            argv = [exe, '-NoExit'] if sh in ('pwsh', 'powershell') else [exe]
        proc = subprocess.Popen(
            argv, cwd=str(safe_cwd), env=launch_env,
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            creationflags=getattr(subprocess, 'CREATE_NEW_CONSOLE', 0),
        )
        return {'ok': True, 'shell': sh, 'target': tgt, 'binary': argv[0], 'cwd': str(safe_cwd), 'pid': proc.pid}

    if sys.platform == 'darwin':
        proc = subprocess.Popen(['open', '-a', 'Terminal', str(safe_cwd)], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return {'ok': True, 'shell': sh, 'binary': 'Terminal.app', 'cwd': str(safe_cwd), 'pid': proc.pid}

    for cand in ('x-terminal-emulator', 'gnome-terminal', 'konsole', 'xfce4-terminal', 'xterm'):
        term = shutil.which(cand)
        if term:
            proc = subprocess.Popen([term], cwd=str(safe_cwd), stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return {'ok': True, 'shell': sh, 'binary': term, 'cwd': str(safe_cwd), 'pid': proc.pid}
    raise ValueError('ไม่พบแอป Terminal บน Linux')


def detect_vscode() -> dict:
    """Detect installed VS Code / Code-compatible editor and installed extensions."""
    candidates = [
        ('code', 'Visual Studio Code'),
        ('code-insiders', 'VS Code Insiders'),
        ('cursor', 'Cursor'),
        ('codium', 'VSCodium'),
    ]
    exe = None
    label = ''
    for cmd_name, lbl in candidates:
        found = shutil.which(cmd_name)
        if found:
            exe, label = found, lbl
            break
    if not exe and sys.platform == 'win32':
        local_app = os.environ.get('LOCALAPPDATA', '')
        prog = os.environ.get('ProgramFiles', r'C:\Program Files')
        for cand, lbl in (
            (os.path.join(local_app, r'Programs\Microsoft VS Code\bin\code.cmd'), 'Visual Studio Code'),
            (os.path.join(local_app, r'Programs\Microsoft VS Code\Code.exe'), 'Visual Studio Code'),
            (os.path.join(prog, r'Microsoft VS Code\bin\code.cmd'), 'Visual Studio Code'),
            (os.path.join(local_app, r'Programs\cursor\Cursor.exe'), 'Cursor'),
        ):
            if cand and os.path.isfile(cand):
                exe, label = cand, lbl
                break
    elif not exe and sys.platform == 'darwin':
        cand = '/Applications/Visual Studio Code.app/Contents/Resources/app/bin/code'
        if os.path.isfile(cand):
            exe, label = cand, 'Visual Studio Code'

    extensions: list[str] = []
    ext_dir = Path.home() / '.vscode' / 'extensions'
    if ext_dir.is_dir():
        try:
            for item in sorted(ext_dir.iterdir()):
                if item.is_dir() and not item.name.startswith('.'):
                    # strip trailing -<version>
                    ext_id = re.sub(r'-\d+\.\d+\.\d+.*$', '', item.name)
                    if ext_id and ext_id not in extensions:
                        extensions.append(ext_id)
                    if len(extensions) >= 60:
                        break
        except OSError:
            pass
    return {
        'available': bool(exe),
        'binary': exe or '',
        'label': label or 'VS Code',
        'extensions': extensions,
        'extensions_count': len(extensions),
    }


def open_in_vscode(target: Path, *, line: int | None = None) -> dict:
    """Open a verified local file or folder directly in the host VS Code installation."""
    resolved = Path(target).resolve(strict=True)
    if resolved.is_symlink():
        raise ValueError('ไม่อนุญาตให้เปิดไฟล์ Symlink ใน VS Code')
    info = detect_vscode()
    if not info['available']:
        raise ValueError('ไม่พบ VS Code (code) บนเครื่องนี้ — ติดตั้ง Visual Studio Code ก่อนใช้งาน')
    exe = info['binary']
    if line and resolved.is_file():
        argv = [exe, '--reuse-window', '--goto', f'{resolved}:{max(1, int(line))}']
    else:
        argv = [exe, '--reuse-window', str(resolved)]
    proc = subprocess.Popen(
        argv,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0),
    )
    return {'ok': True, 'editor': info['label'], 'binary': exe, 'path': str(resolved), 'target': str(resolved), 'pid': getattr(proc, 'pid', 0)}


def detect_os_browsers() -> list[dict]:
    """Detect real web browsers installed on the host OS."""
    browsers = [{'id': 'default', 'label': 'เบราว์เซอร์หลักของ OS (Default)', 'available': True, 'binary': ''}]
    if sys.platform == 'win32':
        specs = [
            ('msedge', 'Microsoft Edge', (
                r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe',
                r'C:\Program Files\Microsoft\Edge\Application\msedge.exe',
            )),
            ('chrome', 'Google Chrome', (
                r'C:\Program Files\Google\Chrome\Application\chrome.exe',
                r'C:\Program Files (x86)\Google\Chrome\Application\chrome.exe',
                os.path.join(os.environ.get('LOCALAPPDATA', ''), r'Google\Chrome\Application\chrome.exe'),
            )),
            ('firefox', 'Mozilla Firefox', (
                r'C:\Program Files\Mozilla Firefox\firefox.exe',
                r'C:\Program Files (x86)\Mozilla Firefox\firefox.exe',
            )),
            ('brave', 'Brave Browser', (
                r'C:\Program Files\BraveSoftware\Brave-Browser\Application\brave.exe',
                os.path.join(os.environ.get('LOCALAPPDATA', ''), r'BraveSoftware\Brave-Browser\Application\brave.exe'),
            )),
        ]
        for bid, lbl, paths in specs:
            found = shutil.which(bid) or next((p for p in paths if p and os.path.isfile(p)), '')
            browsers.append({'id': bid, 'label': lbl, 'available': bool(found), 'binary': found or ''})
    elif sys.platform == 'darwin':
        specs = [
            ('safari', 'Safari', '/Applications/Safari.app'),
            ('chrome', 'Google Chrome', '/Applications/Google Chrome.app'),
            ('msedge', 'Microsoft Edge', '/Applications/Microsoft Edge.app'),
            ('firefox', 'Mozilla Firefox', '/Applications/Firefox.app'),
        ]
        for bid, lbl, app_path in specs:
            exists = os.path.exists(app_path)
            browsers.append({'id': bid, 'label': lbl, 'available': exists, 'binary': app_path if exists else ''})
    else:
        for bid, lbl in (('google-chrome', 'Google Chrome'), ('chromium', 'Chromium'), ('microsoft-edge', 'Microsoft Edge'), ('firefox', 'Mozilla Firefox'), ('brave-browser', 'Brave')):
            found = shutil.which(bid) or ''
            browsers.append({'id': bid, 'label': lbl, 'available': bool(found), 'binary': found})
    return browsers


def open_in_os_browser(raw_url: str, browser_id: str = 'default') -> dict:
    """Open an HTTP/HTTPS URL directly in a chosen OS browser."""
    url = str(raw_url or '').strip()
    if not url or any(ch.isspace() for ch in url):
        raise ValueError('URL ไม่ถูกต้อง')
    lowered = url.lower()
    if '://' in url and not lowered.startswith(('http://', 'https://')):
        raise ValueError('อนุญาตเฉพาะลิงก์ http:// หรือ https:// เท่านั้น')
    if ':' in url and not lowered.startswith(('http://', 'https://')):
        scheme_candidate, rest = url.split(':', 1)
        if not rest[:1].isdigit() or not re.fullmatch(r'[A-Za-z0-9.-]+', scheme_candidate):
            raise ValueError('อนุญาตเฉพาะลิงก์ http:// หรือ https:// เท่านั้น')
    if not lowered.startswith(('http://', 'https://')):
        url = 'https://' + url
    parsed = urlsplit(url)
    if parsed.scheme.lower() not in ('http', 'https') or not parsed.netloc:
        raise ValueError('อนุญาตเฉพาะลิงก์ http:// หรือ https:// เท่านั้น')

    bid = str(browser_id or 'default').strip().lower()
    if bid == 'default':
        ok = webbrowser.open(url, new=2)
        return {'ok': bool(ok), 'browser': 'default', 'label': 'System Default Browser', 'url': url}

    installed = {b['id']: b for b in detect_os_browsers() if b['available'] and b['binary']}
    chosen = installed.get(bid)
    if not chosen:
        ok = webbrowser.open(url, new=2)
        return {'ok': bool(ok), 'browser': 'default', 'label': 'System Default Browser', 'url': url}
    if sys.platform == 'darwin':
        proc = subprocess.Popen(['open', '-a', chosen['binary'], url], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    else:
        proc = subprocess.Popen([chosen['binary'], url], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return {'ok': True, 'browser': chosen['label'], 'label': chosen['label'], 'url': url, 'pid': getattr(proc, 'pid', 0)}
