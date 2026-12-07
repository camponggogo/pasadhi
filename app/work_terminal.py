"""Permission-Gated Terminal, PowerShell, Command & Polyglot Compiler Runner.

Disabled by default until explicitly granted in Settings. Enforces workspace-scoped
cwd, hard execution timeouts, bounded output, destructive command guardrails, and
supports compiling/running every major programming language installed on the host.
"""
from __future__ import annotations

import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time

MAX_OUTPUT_CHARS = 64 * 1024
MAX_TIMEOUT_SEC = 120
DEFAULT_TIMEOUT_SEC = 30
ALLOWED_SHELLS = ('auto', 'powershell', 'pwsh', 'cmd', 'bash', 'sh', 'zsh')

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
