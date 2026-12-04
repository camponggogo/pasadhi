"""Probe the machine once, at install time and on every boot.

Everything here is best-effort and cross-platform: Windows, Linux, macOS, Android (Termux / Kotlin bridge).
"""
from __future__ import annotations

from functools import lru_cache
import json
import os
from pathlib import Path
import platform
import re
import shlex
from . import opencl_gpu
import shutil
import socket
import subprocess
import time
from dataclasses import asdict, dataclass, field

try:
    import psutil
except ImportError:  # pragma: no cover - the app ships psutil, the probe must still run without it
    psutil = None


@dataclass
class Hardware:
    os: str
    machine: str
    cpu_model: str
    cores_physical: int
    cores_logical: int
    ram_gb: float
    disk_free_gb: float
    disk_total_gb: float
    has_gpu: bool
    gpu_name: str
    gpu_vram_gb: float
    network_mbps: float
    wired: bool
    on_battery: bool
    uptime_hours: float
    hostname: str
    probe_ms: float
    notes: list = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)


def _cpu_model() -> str:
    system = platform.system()
    try:
        if system == 'Windows':
            import winreg
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r'HARDWARE\DESCRIPTION\System\CentralProcessor\0') as key:
                return winreg.QueryValueEx(key, 'ProcessorNameString')[0].strip()
        if system == 'Linux':
            with open('/proc/cpuinfo', encoding='utf-8') as handle:
                for line in handle:
                    if line.lower().startswith('model name'):
                        return line.split(':', 1)[1].strip()
        if system == 'Darwin':
            out = subprocess.run(['sysctl', '-n', 'machdep.cpu.brand_string'],
                                 capture_output=True, text=True, timeout=5).stdout
            return out.strip() or platform.processor()
    except Exception:
        pass
    return platform.processor() or 'unknown'


def _gpu() -> tuple[bool, str, float]:
    gpu = opencl_gpu.detect()
    if gpu.get("ok"):
        return True, gpu["vendor"] + " / " + gpu["name"], gpu["vram_gib"]
    try:
        out = subprocess.run(['nvidia-smi', '--query-gpu=name,memory.total', '--format=csv,noheader'],
                             capture_output=True, text=True, timeout=6, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        if out.returncode == 0 and out.stdout.strip():
            name, memory = out.stdout.strip().splitlines()[0].split(',')
            vram = float(memory.lower().replace('mib', '').strip()) / 1024
            return True, name.strip(), round(vram, 1)
    except Exception:
        pass
    if platform.system() == 'Darwin':
        try:
            out = subprocess.run(['system_profiler', 'SPDisplaysDataType'], capture_output=True, text=True, timeout=8)
            for line in out.stdout.splitlines():
                if 'Chipset Model' in line:
                    return True, line.split(':', 1)[1].strip(), 0.0
        except Exception:
            pass
    return False, '', 0.0


def _network_mbps() -> float:
    """A cheap estimate: the link speed of the default interface, not a throughput test."""
    if psutil is None:
        return 0.0
    try:
        stats = psutil.net_if_stats()
        best = 0.0
        for name, stat in stats.items():
            if stat.isup and not name.lower().startswith(('lo', 'loopback')):
                best = max(best, stat.speed)
        return float(best)
    except Exception:
        return 0.0


_AI_NAME = re.compile(r'\b(?:NPU|TPU|neural (?:engine|processor|processing unit)|AI (?:accelerator|boost)|Edge TPU|Ryzen AI)\b', re.I)


def _hardware_command(*argv, timeout=5):
    try:
        result = subprocess.run(argv, capture_output=True, encoding='utf-8', errors='replace',
                                timeout=timeout, check=True,
                                creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        return result.stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return ''


def _windows_hardware():
    powershell = Path(os.environ.get('SystemRoot', r'C:\Windows')) / 'System32/WindowsPowerShell/v1.0/powershell.exe'
    raw = _hardware_command(str(powershell), '-NoProfile', '-NonInteractive', '-Command', r"""
        [Console]::OutputEncoding = [System.Text.Encoding]::UTF8
        $memory = @(Get-CimInstance Win32_PhysicalMemory | Select-Object Manufacturer,PartNumber,ConfiguredClockSpeed)
        $video = @(Get-CimInstance Win32_VideoController | ForEach-Object { $_.Name })
        $accelerators = @(Get-CimInstance Win32_PnPEntity -Filter "Present = TRUE" | Where-Object {
            $_.PNPClass -eq 'ComputeAccelerator' -or
            $_.Name -match '\b(NPU|TPU|Neural Engine|Neural Processor|AI Accelerator|AI Boost|Ryzen AI)\b'
        } | ForEach-Object { $_.Name })
        @{memory=$memory; gpu=$video; accelerators=$accelerators} | ConvertTo-Json -Compress -Depth 3
    """, timeout=6)
    return json.loads(raw.lstrip('\ufeff')) if raw else {}


@lru_cache(maxsize=1)
def hardware_summary():
    """Read only the local hardware fields rendered in Work settings."""
    system = platform.system()
    cpu_name = _cpu_model()
    logical = os.cpu_count()
    physical = psutil.cpu_count(logical=False) if psutil else None
    ram_bytes = psutil.virtual_memory().total if psutil else 0
    if not ram_bytes and system == 'Linux':
        try:
            with open('/proc/meminfo', encoding='ascii') as handle:
                ram_bytes = int(handle.readline().split()[1]) * 1024
        except (OSError, IndexError, ValueError):
            pass
    elif not ram_bytes and system == 'Darwin':
        ram_bytes = int(_hardware_command('/usr/sbin/sysctl', '-n', 'hw.memsize') or 0)

    present, gpu_name, gpu_memory = _gpu()
    gpus = [gpu_name] if present and gpu_name else []
    accelerators = []
    memory = []
    if system == 'Windows':
        try:
            devices = _windows_hardware()
        except ValueError:
            devices = {}
        accelerators = devices.get('accelerators', [])
        if not gpus:
            gpus = devices.get('gpu', [])
        for dimm in devices.get('memory', []):
            name = ' '.join(str(dimm.get(key) or '').strip() for key in ('Manufacturer', 'PartNumber')).strip()
            speed = dimm.get('ConfiguredClockSpeed')
            memory.append(f'{name} · {speed} MHz' if name and speed else name)
    elif system == 'Linux':
        for row in _hardware_command('lspci', '-mm').splitlines():
            try:
                _, category, vendor, device, *_ = shlex.split(row)
            except ValueError:
                continue
            name = f'{vendor} {device}'
            if not present and re.search(r'VGA|3D controller|Display controller', category, re.I):
                gpus.append(name)
            if _AI_NAME.search(name) or 'processing accelerator' in category.lower():
                accelerators.append(name)
        for row in _hardware_command('lsusb').splitlines():
            if _AI_NAME.search(row) or '18d1:9302' in row.lower():
                accelerators.append('Google Coral Edge TPU' if '18d1:9302' in row.lower() else row.partition(' ID ')[2])
        if os.environ.get('ANDROID_ROOT'):
            chip = _hardware_command('/system/bin/getprop', 'ro.soc.model')
            if chip:
                accelerators.append(f'SoC: {chip}')
    elif system == 'Darwin' and re.search(r'^Apple M\d', cpu_name):
        accelerators.append('Apple Neural Engine')

    def labels(values):
        return list(dict.fromkeys(value.strip()[:140] for value in values if isinstance(value, str) and value.strip()))[:4]

    return {'cpu': cpu_name, 'cores': physical, 'threads': logical,
            'ram_gib': round(ram_bytes / 1024**3, 1), 'memory': labels(memory),
            'gpus': labels(gpus), 'gpu_memory_gib': gpu_memory,
            'accelerators': labels(accelerators), 'architecture': platform.machine()}


def probe() -> Hardware:
    started = time.perf_counter()
    system = platform.system()
    cores_logical = psutil.cpu_count(logical=True) if psutil else (shutil.os.cpu_count() or 1)
    cores_physical = psutil.cpu_count(logical=False) if psutil else cores_logical
    ram_gb = psutil.virtual_memory().total / 1024 ** 3 if psutil else 0.0
    usage = shutil.disk_usage('/' if system != 'Windows' else 'C:\\')
    has_gpu, gpu_name, vram = _gpu()
    battery = psutil.sensors_battery() if psutil and hasattr(psutil, 'sensors_battery') else None

    return Hardware(
        os=f'{system} {platform.release()}',
        machine=platform.machine(),
        cpu_model=_cpu_model(),
        cores_physical=cores_physical or 1,
        cores_logical=cores_logical or 1,
        ram_gb=round(ram_gb, 1),
        disk_free_gb=round(usage.free / 1024 ** 3, 1),
        disk_total_gb=round(usage.total / 1024 ** 3, 1),
        has_gpu=has_gpu,
        gpu_name=gpu_name,
        gpu_vram_gb=vram,
        network_mbps=_network_mbps(),
        wired=not any(name.lower().startswith(('wl', 'wi-fi', 'wlan')) for name in
                      (psutil.net_if_stats().keys() if psutil else [])),
        on_battery=bool(battery and not battery.power_plugged),
        uptime_hours=round((time.time() - psutil.boot_time()) / 3600, 2) if psutil else 0.0,
        hostname=socket.gethostname(),
        probe_ms=round((time.perf_counter() - started) * 1000, 1),
    )


if __name__ == '__main__':
    import json
    print(json.dumps(probe().to_dict(), indent=2, ensure_ascii=False))
