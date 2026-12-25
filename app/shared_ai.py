"""Run a single local model server under the PASADHI share budget on Windows."""
from contextlib import contextmanager
import ctypes as c
from ctypes import wintypes as w
import json
import os
from pathlib import Path
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time

try:
    import psutil
except ImportError:
    psutil = None

from pasadhi.app import budget, identity, work_agent


class BasicLimits(c.Structure):
    _fields_ = [('process_time', c.c_longlong), ('job_time', c.c_longlong),
                ('flags', w.DWORD), ('min_working', c.c_size_t), ('max_working', c.c_size_t),
                ('process_limit', w.DWORD), ('affinity', c.c_size_t),
                ('priority', w.DWORD), ('scheduling', w.DWORD)]


class Limits(c.Structure):
    _fields_ = [('basic', BasicLimits), ('io', c.c_ulonglong * 6),
                ('process_memory', c.c_size_t), ('job_memory', c.c_size_t),
                ('peak_process', c.c_size_t), ('peak_job', c.c_size_t)]


class CpuRate(c.Structure):
    _fields_ = [('flags', w.DWORD), ('rate', w.DWORD)]


def share_policy(directory):
    path = directory / 'config.json'
    share = budget.Share(**json.loads(path.read_text(encoding='utf-8')).get('share', {})) if path.exists() else budget.Share()
    share.clamp()
    if share.paused or not share.cpu_pct or not share.ram_pct or (
            share.night_only and 8 <= time.localtime().tm_hour < 18):
        raise PermissionError('Enable Share Resource and set CPU and RAM above zero')
    return share.cpu_pct, psutil.virtual_memory().total * share.ram_pct // 100


def create_resource_job(cpu, memory):
    """Create a Win32 Job Object enforcing kill-on-close, memory cap, and CPU hard rate cap."""
    kernel = c.WinDLL('kernel32', use_last_error=True)
    signatures = {
        'CreateJobObjectW': (w.HANDLE, (w.LPVOID, w.LPCWSTR)),
        'SetInformationJobObject': (w.BOOL, (w.HANDLE, c.c_int, w.LPVOID, w.DWORD)),
        'AssignProcessToJobObject': (w.BOOL, (w.HANDLE, w.HANDLE)),
        'ResumeThread': (w.DWORD, (w.HANDLE,)),
    }
    for name, (result, arguments) in signatures.items():
        method = getattr(kernel, name)
        method.restype, method.argtypes = result, arguments
    job = kernel.CreateJobObjectW(None, None)
    if not job:
        raise c.WinError(c.get_last_error())
    try:
        limits = Limits()
        limits.basic.flags = 0x2000 | 0x0200  # kill on close, job memory limit
        limits.job_memory = memory
        rate = CpuRate(0x01 | 0x04, cpu * 100)  # enable CPU hard cap
        for info, value in ((9, limits), (15, rate)):
            if not kernel.SetInformationJobObject(job, info, c.byref(value), c.sizeof(value)):
                raise c.WinError(c.get_last_error())
    except BaseException:
        import _winapi
        _winapi.CloseHandle(job)
        raise
    return kernel, job


def attach_process_job(process_handle, cpu, memory):
    """Bind an existing Windows process handle to a resource-capped Job Object; returns job handle or None."""
    if sys.platform != 'win32':
        return None
    import _winapi
    kernel, job = create_resource_job(cpu, memory)
    try:
        if not kernel.AssignProcessToJobObject(job, int(process_handle)):
            raise c.WinError(c.get_last_error())
        return job
    except BaseException:
        _winapi.CloseHandle(job)
        raise


def start_job(command, env, cpu, memory, log):
    import _winapi

    kernel, job = create_resource_job(cpu, memory)
    process = thread = None
    try:
        import msvcrt
        with open(os.devnull, 'rb') as null:
            startup = subprocess.STARTUPINFO()
            startup.dwFlags = subprocess.STARTF_USESTDHANDLES
            startup.hStdInput = msvcrt.get_osfhandle(null.fileno())
            startup.hStdOutput = startup.hStdError = msvcrt.get_osfhandle(log.fileno())
            startup.lpAttributeList = {'handle_list': [startup.hStdInput, startup.hStdOutput]}
            for handle in startup.lpAttributeList['handle_list']:
                os.set_handle_inheritable(handle, True)
            try:
                process, thread, pid, _ = _winapi.CreateProcess(
                    command[0], subprocess.list2cmdline(command), None, None, True,
                    0x4 | subprocess.CREATE_NO_WINDOW, env, None, startup)
            finally:
                for handle in startup.lpAttributeList['handle_list']:
                    os.set_handle_inheritable(handle, False)
        if not kernel.AssignProcessToJobObject(job, process):
            raise c.WinError(c.get_last_error())
        if kernel.ResumeThread(thread) == 0xffffffff:
            raise c.WinError(c.get_last_error())
        result = job, pid, process
        process = None  # ownership passes to controlled_process
        return result
    except BaseException:
        if process is not None:
            _winapi.TerminateProcess(process, 1)
        _winapi.CloseHandle(job)
        raise
    finally:
        for handle in (process, thread):
            if handle is not None:
                _winapi.CloseHandle(handle)


def installed_ollama_models():
    configured = os.environ.get('OLLAMA_MODELS', '').strip()
    store = Path(configured) if configured else Path.home() / '.ollama' / 'models'
    manifests = store / 'manifests'
    names = set()
    for path in manifests.glob('*/*/*/*'):
        if not path.is_file():
            continue
        registry, namespace, model, tag = path.relative_to(manifests).parts
        try:
            with path.open('rb') as file:
                raw = file.read(8 * 1024 * 1024 + 1)
            if len(raw) > 8 * 1024 * 1024:
                continue
            manifest = json.loads(raw)
            weights = [layer['digest'] for layer in manifest['layers'] if layer['mediaType'] in (
                'application/vnd.ollama.image.model', 'application/vnd.ollama.image.tensor')]
        except (OSError, ValueError, KeyError, TypeError):
            continue
        if not weights or not all(isinstance(digest, str) and re.fullmatch(r'sha256:[a-f0-9]{64}', digest)
                                  and (store / 'blobs' / digest.replace(':', '-', 1)).is_file()
                                  for digest in weights):
            continue
        prefix = (f'{registry}/{namespace}/' if registry != 'registry.ollama.ai'
                  else f'{namespace}/' if namespace != 'library' else '')
        names.add(f'{prefix}{model}:{tag}')
    def _ollama_sort_key(name):
        low = name.casefold()
        is_primary = low in ('pasadhi/pasadhi-v1', 'pasadhi/pasadhi-v1:latest') or low.startswith('pasadhi/pasadhi-v1:')
        is_exact = low in ('pasadhi/pasadhi-v1', 'pasadhi/pasadhi-v1:latest')
        return (0 if is_primary else 1, 0 if is_exact else 1, low, name)
    return sorted(names, key=_ollama_sort_key)


def local_command(backend, port):
    if backend == 'ollama':
        binary = shutil.which('ollama')
        if not binary:
            raise FileNotFoundError('Install Ollama and add ollama.exe to PATH')
        return [binary, 'serve']
    entry = Path(os.environ.get('PASADHI_COMFY_MAIN', '')).expanduser()
    python = shutil.which(os.environ.get('PASADHI_COMFY_PYTHON', 'python'))
    if not entry.is_file() or not python:
        raise FileNotFoundError('Set PASADHI_COMFY_MAIN and PASADHI_COMFY_PYTHON to the local ComfyUI installation')
    return [python, str(entry.resolve()), '--listen', '127.0.0.1', '--port', str(port),
            '--cpu', '--disable-api-nodes', '--disable-all-custom-nodes']


@contextmanager
def controlled_process(command, status):
    if sys.platform != 'win32':
        raise RuntimeError('Managed Share Resource AI requires Windows in this build')
    if psutil is None:
        raise RuntimeError('Install psutil to manage Windows Share Resource AI jobs')
    import _winapi
    import msvcrt

    directory = identity.config_dir()
    directory.mkdir(parents=True, exist_ok=True)
    policy = share_policy(directory)
    with (directory / 'local-ai.lock').open('a+b') as lock, tempfile.TemporaryFile() as log:
        lock.seek(0)
        try:
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError as error:
            raise RuntimeError('Another PASADHI local AI task is active') from error
        argv, settings = command
        env = {**os.environ, 'OLLAMA_NO_CLOUD': '1',
               'CUDA_VISIBLE_DEVICES': '-1', 'HIP_VISIBLE_DEVICES': '-1',
               'ROCR_VISIBLE_DEVICES': '-1', 'GGML_VK_VISIBLE_DEVICES': '-1',
               'OLLAMA_VULKAN': '0', 'OLLAMA_NUM_PARALLEL': '1', **settings}
        job, pid, process = start_job(argv, env, *policy, log)
        stop = threading.Event()
        revoked = threading.Event()
        mutex = threading.Lock()

        def terminate():
            nonlocal job
            with mutex:
                if job is not None:
                    _winapi.CloseHandle(job)
                    job = None

        def monitor():
            while not stop.wait(.35):
                try:
                    if share_policy(directory) == policy:
                        continue
                except (OSError, ValueError, TypeError):
                    pass
                revoked.set()
                terminate()
                return

        watcher = threading.Thread(target=monitor, daemon=True)
        watcher.start()
        try:
            status(f'PASADHI Share Resource · CPU {policy[0]}% · RAM {policy[1] / 1024**3:.1f} GiB')
            yield pid, log, revoked, process
            if revoked.is_set():
                raise PermissionError('Share Resource was paused or changed')
        finally:
            stop.set()
            terminate()
            watcher.join()
            _winapi.CloseHandle(process)


@contextmanager
def runtime(backend, status=lambda text: None):
    with socket.socket() as reservation:
        reservation.bind(('127.0.0.1', 0))
        port = reservation.getsockname()[1]
    command = local_command(backend, port)
    with controlled_process((command, {'OLLAMA_HOST': f'127.0.0.1:{port}'}), status) as (pid, log, revoked, _):
        endpoint = '/api/version' if backend == 'ollama' else '/system_stats'
        for _ in range(240):
            if revoked.is_set():
                raise PermissionError('Share Resource was paused or changed')
            try:
                connections = psutil.Process(pid).net_connections(kind='tcp')
            except psutil.NoSuchProcess:
                log.seek(0)
                raise RuntimeError('Local runtime exited: ' + log.read()[-1600:].decode('utf-8', 'replace')) from None
            if any(item.status == psutil.CONN_LISTEN and item.laddr == ('127.0.0.1', port)
                   for item in connections):
                work_agent.local_request(port, endpoint, timeout=4)
                break
            time.sleep(.5)
        else:
            raise TimeoutError('PASADHI local runtime did not open its private port')
        yield port


def run(backend, action, status=lambda text: None):
    with runtime(backend, status) as port:
        return action(port)


def run_program(program, *arguments, timeout=600):
    binary = shutil.which(program)
    if not binary:
        raise FileNotFoundError(f'Cannot find local executable: {program}')
    with controlled_process(([binary, *map(str, arguments)], {}), lambda text: None) as (_, log, revoked, process):
        import _winapi

        if _winapi.WaitForSingleObject(process, timeout * 1000) == _winapi.WAIT_TIMEOUT:
            raise TimeoutError('PASADHI local AI program timed out')
        if revoked.is_set():
            raise PermissionError('Share Resource was paused or changed')
        if _winapi.GetExitCodeProcess(process):
            log.seek(0)
            raise RuntimeError(log.read()[-3000:].decode('utf-8', 'replace') or 'Local AI program failed')
