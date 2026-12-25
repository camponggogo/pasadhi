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
import threading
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


_AI_NAME = re.compile(r'\b(?:NPU|TPU|QPU|Quantum|neural (?:engine|processor|processing unit)|AI (?:accelerator|boost)|Edge TPU|Ryzen AI)\b', re.I)
_TPU_NAME = re.compile(r'\b(?:TPU|Edge TPU|Coral)\b', re.I)
_NPU_NAME = re.compile(r'\b(?:NPU|Neural Engine|Neural Processor|AI Boost|Ryzen AI|Hexagon|AI Accelerator)\b', re.I)
_QPU_NAME = re.compile(r'\b(?:QPU|Quantum)\b', re.I)

_PERF_LOCK = threading.Lock()
_DISK_IO_PREV = {'ts': 0.0, 'read_bytes': 0, 'write_bytes': 0}
_NPU_BUSY_PREV = {'ts': 0.0, 'busy_us': None}
_ACCEL_CACHE = {'ts': 0.0, 'running': False, 'values': None}
_ACCEL_CACHE_TTL_SEC = 4.0


def _clamp_pct(val) -> float:
    try:
        num = float(val)
    except (TypeError, ValueError):
        return 0.0
    if not (num == num):  # NaN guard
        return 0.0
    return round(max(0.0, min(100.0, num)), 1)


def _metric(key: str, label: str, pct: float, *, available: bool, measured: bool,
            source: str, detail: str, extra: dict | None = None) -> dict:
    item = {
        'key': key,
        'label': label,
        'pct': _clamp_pct(pct),
        'available': bool(available),
        'measured': bool(measured),
        'source': source,
        'detail': str(detail or '')[:96],
    }
    if extra:
        item.update(extra)
    return item


def _match_accelerator(accelerators: list[str], pattern: re.Pattern) -> str:
    for name in accelerators or ():
        if isinstance(name, str) and pattern.search(name):
            return name.strip()[:64]
    return ''


def _linux_npu_busy_pct() -> float | None:
    if platform.system() != 'Linux':
        return None
    for path in sorted(Path('/sys/class/accel').glob('accel*/device/npu_busy_time_us')):
        try:
            busy_us = int(path.read_text(encoding='ascii').strip())
        except (OSError, ValueError):
            continue
        now = time.monotonic()
        with _PERF_LOCK:
            prev_ts = _NPU_BUSY_PREV['ts']
            prev_us = _NPU_BUSY_PREV['busy_us']
            _NPU_BUSY_PREV['ts'] = now
            _NPU_BUSY_PREV['busy_us'] = busy_us
        if prev_us is None or prev_ts <= 0 or now <= prev_ts or busy_us < prev_us:
            return 0.0
        elapsed_us = (now - prev_ts) * 1_000_000.0
        return _clamp_pct(((busy_us - prev_us) / elapsed_us) * 100.0)
    return None


def _windows_gpu_npu_pct(want_gpu: bool, want_npu: bool) -> tuple[float | None, float | None, float | None]:
    if platform.system() != 'Windows':
        return None, None, None
    powershell = Path(os.environ.get('SystemRoot', r'C:\Windows')) / 'System32/WindowsPowerShell/v1.0/powershell.exe'
    if not powershell.is_file():
        return None, None, None
    raw = _hardware_command(str(powershell), '-NoProfile', '-NonInteractive', '-Command', r"""
        [Console]::OutputEncoding = [System.Text.Encoding]::UTF8
        $rows = @(Get-CimInstance Win32_PerfFormattedData_GPUPerformanceCounters_GPUEngine -ErrorAction SilentlyContinue)
        $gpuSum = 0.0
        $npuSum = 0.0
        $npuSeen = $false
        foreach ($r in $rows) {
            $n = [string]$r.Name
            $v = [double]($r.UtilizationPercentage)
            if ($n -match 'NPU|ComputeAccelerator|Neural') {
                $npuSeen = $true
                $npuSum += $v
            } elseif ($n -match 'engtype_(3D|Compute|Copy|VideoDecode|VideoEncode)') {
                $gpuSum += $v
            }
        }
        $diskObj = Get-CimInstance Win32_PerfFormattedData_PerfDisk_PhysicalDisk -Filter "Name='_Total'" -ErrorAction SilentlyContinue | Select-Object -First 1
        $hddAct = if ($null -ne $diskObj) { [math]::Round([math]::Min(100.0, [double]$diskObj.PercentDiskTime), 1) } else { $null }
        @{
            gpu = if ($rows.Count -gt 0) { [math]::Round([math]::Min(100.0, $gpuSum), 1) } else { $null }
            npu = if ($npuSeen) { [math]::Round([math]::Min(100.0, $npuSum), 1) } else { $null }
            hdd_active = $hddAct
        } | ConvertTo-Json -Compress
    """, timeout=3)
    if not raw:
        return None, None, None
    try:
        parsed = json.loads(raw.lstrip('\ufeff'))
    except ValueError:
        return None, None, None
    gpu_val = parsed.get('gpu')
    npu_val = parsed.get('npu')
    hdd_val = parsed.get('hdd_active')
    return (
        _clamp_pct(gpu_val) if isinstance(gpu_val, (int, float)) else None,
        _clamp_pct(npu_val) if isinstance(npu_val, (int, float)) else None,
        _clamp_pct(hdd_val) if isinstance(hdd_val, (int, float)) else None,
    )


def _initial_accelerators(info: dict, source: str = 'initializing') -> dict[str, dict]:
    gpus = info.get('gpus') or []
    accels = info.get('accelerators') or []
    tpu_name = _match_accelerator(accels, _TPU_NAME)
    npu_name = _match_accelerator(accels, _NPU_NAME)
    qpu_name = _match_accelerator(accels, _QPU_NAME) or os.environ.get('PASADHI_QPU_DEVICE', '').strip()[:64]

    gpu_item = (
        _metric('gpu', 'GPU', 0.0, available=True, measured=False, source=source,
                detail=f"{gpus[0][:42]} (กำลังวัดค่า)")
        if gpus else
        _metric('gpu', 'GPU', 0.0, available=False, measured=False, source='unavailable',
                detail='ไม่พบ GPU บนเครื่อง')
    )
    tpu_item = (
        _metric('tpu', 'TPU', 0.0, available=True, measured=False, source='detected', detail=tpu_name)
        if tpu_name else
        _metric('tpu', 'TPU', 0.0, available=False, measured=False, source='unavailable',
                detail='ไม่พบ TPU บนเครื่อง')
    )
    npu_item = (
        _metric('npu', 'NPU', 0.0, available=True, measured=False, source=source, detail=npu_name)
        if npu_name else
        _metric('npu', 'NPU', 0.0, available=False, measured=False, source='unavailable',
                detail='ไม่พบ NPU บนเครื่อง')
    )
    qpu_item = (
        _metric('qpu', 'QPU', 0.0, available=True, measured=False, source='detected', detail=qpu_name)
        if qpu_name else
        _metric('qpu', 'QPU', 0.0, available=False, measured=False, source='unavailable',
                detail='ไม่พบ QPU บนเครื่อง')
    )
    return {'gpu': gpu_item, 'tpu': tpu_item, 'npu': npu_item, 'qpu': qpu_item, 'hdd_active_pct': None}


def _sample_accelerators_once(info: dict) -> dict[str, dict]:
    system = platform.system()
    gpus = info.get('gpus') or []
    accels = info.get('accelerators') or []

    tpu_name = _match_accelerator(accels, _TPU_NAME)
    if not tpu_name and system == 'Linux':
        apex = sorted(Path('/dev').glob('apex_*'))
        if apex:
            tpu_name = f'Google Coral Edge TPU ({apex[0].name})'

    npu_name = _match_accelerator(accels, _NPU_NAME)
    if not npu_name and system == 'Linux':
        linux_accels = sorted(Path('/sys/class/accel').glob('accel*'))
        if linux_accels:
            npu_name = f'Linux Accelerator ({linux_accels[0].name})'

    qpu_name = _match_accelerator(accels, _QPU_NAME) or os.environ.get('PASADHI_QPU_DEVICE', '').strip()[:64]

    gpu_item = None
    win_gpu_pct = None
    win_npu_pct = None
    win_hdd_active_pct = None

    # 1. GPU: nvidia-smi -> Linux sysfs -> Windows CIM single call -> detected fallback
    if shutil.which('nvidia-smi'):
        raw = _hardware_command(
            'nvidia-smi',
            '--query-gpu=utilization.gpu,memory.used,memory.total,name',
            '--format=csv,noheader,nounits',
            timeout=2,
        )
        if raw:
            best_util = -1.0
            best_detail = ''
            best_extra = {}
            for line in raw.splitlines():
                parts = [p.strip() for p in line.split(',')]
                if len(parts) < 4:
                    continue
                try:
                    util = _clamp_pct(float(parts[0]))
                    used_gib = round(float(parts[1]) / 1024.0, 1)
                    total_gib = round(float(parts[2]) / 1024.0, 1)
                except ValueError:
                    continue
                if util >= best_util:
                    best_util = util
                    best_detail = f'{parts[3][:30]} · {used_gib:.1f}/{total_gib:.1f} GiB'
                    best_extra = {'vram_used_gib': used_gib, 'vram_total_gib': total_gib}
            if best_util >= 0:
                gpu_item = _metric('gpu', 'GPU', best_util, available=True, measured=True,
                                   source='nvidia-smi', detail=best_detail, extra=best_extra)

    if gpu_item is None and system == 'Linux':
        for sysfs_path in sorted(Path('/sys/class/drm').glob('card*/device/gpu_busy_percent')):
            try:
                pct = _clamp_pct(float(sysfs_path.read_text(encoding='ascii').strip()))
            except (OSError, ValueError):
                continue
            gpu_item = _metric('gpu', 'GPU', pct, available=True, measured=True,
                               source='sysfs', detail=(gpus[0][:48] if gpus else sysfs_path.parent.parent.name))
            break

    if system == 'Windows':
        win_gpu_pct, win_npu_pct, win_hdd_active_pct = _windows_gpu_npu_pct(gpu_item is None and bool(gpus), bool(npu_name))
        if gpu_item is None and win_gpu_pct is not None:
            gpu_item = _metric('gpu', 'GPU', win_gpu_pct, available=True, measured=True,
                               source='win-gpu-pdh', detail=(gpus[0][:48] if gpus else 'Windows GPU Engine'))

    if gpu_item is None:
        if gpus:
            gpu_item = _metric('gpu', 'GPU', 0.0, available=True, measured=False,
                               source='detected', detail=f'{gpus[0][:42]} (พร้อมใช้งาน)')
        else:
            gpu_item = _metric('gpu', 'GPU', 0.0, available=False, measured=False,
                               source='unavailable', detail='ไม่พบ GPU บนเครื่อง')

    # 2. TPU
    if tpu_name:
        tpu_item = _metric('tpu', 'TPU', 0.0, available=True, measured=False,
                           source='detected', detail=f'{tpu_name[:42]} (พร้อมใช้งาน)')
    else:
        tpu_item = _metric('tpu', 'TPU', 0.0, available=False, measured=False,
                           source='unavailable', detail='ไม่พบ TPU บนเครื่อง')

    # 3. NPU
    npu_item = None
    if npu_name:
        linux_pct = _linux_npu_busy_pct()
        if linux_pct is not None:
            npu_item = _metric('npu', 'NPU', linux_pct, available=True, measured=True,
                               source='sysfs', detail=npu_name)
        elif win_npu_pct is not None:
            npu_item = _metric('npu', 'NPU', win_npu_pct, available=True, measured=True,
                               source='win-npu-pdh', detail=npu_name)
        else:
            npu_item = _metric('npu', 'NPU', 0.0, available=True, measured=False,
                               source='detected', detail=f'{npu_name[:42]} (พร้อมใช้งาน)')
    else:
        npu_item = _metric('npu', 'NPU', 0.0, available=False, measured=False,
                           source='unavailable', detail='ไม่พบ NPU บนเครื่อง')

    # 4. QPU
    if qpu_name:
        qpu_item = _metric('qpu', 'QPU', 0.0, available=True, measured=False,
                           source='detected', detail=f'{qpu_name[:42]} (พร้อมใช้งาน)')
    else:
        qpu_item = _metric('qpu', 'QPU', 0.0, available=False, measured=False,
                           source='unavailable', detail='ไม่พบ QPU บนเครื่อง')

    return {'gpu': gpu_item, 'tpu': tpu_item, 'npu': npu_item, 'qpu': qpu_item, 'hdd_active_pct': win_hdd_active_pct}


def _get_accelerators_cached(info: dict, *, blocking: bool = False) -> dict[str, dict]:
    now = time.monotonic()
    with _PERF_LOCK:
        cached = _ACCEL_CACHE['values']
        fresh = cached is not None and (now - _ACCEL_CACHE['ts']) < _ACCEL_CACHE_TTL_SEC
        already_running = _ACCEL_CACHE['running']
        if fresh:
            return cached
        if not blocking and already_running:
            return cached if cached is not None else _initial_accelerators(info)
        if blocking:
            _ACCEL_CACHE['running'] = True
        else:
            _ACCEL_CACHE['running'] = True

    def _refresh():
        try:
            vals = _sample_accelerators_once(info)
            with _PERF_LOCK:
                _ACCEL_CACHE['values'] = vals
                _ACCEL_CACHE['ts'] = time.monotonic()
        finally:
            with _PERF_LOCK:
                _ACCEL_CACHE['running'] = False

    if blocking:
        _refresh()
        with _PERF_LOCK:
            return _ACCEL_CACHE['values'] or _initial_accelerators(info, source='unavailable')

    threading.Thread(target=_refresh, name='pasadhi-accel-probe', daemon=True).start()
    return cached if cached is not None else _initial_accelerators(info)


def live_performance(storage_root: str | Path | None = None, *, blocking_accel: bool = False) -> dict:
    """Return real-time CPU, RAM, HDD, GPU, TPU, NPU, and QPU utilization percentages (non-blocking)."""
    info = hardware_summary()
    threads = int(info.get('threads') or os.cpu_count() or 1)

    # CPU
    cpu_pct = 0.0
    if psutil is not None:
        try:
            cpu_pct = _clamp_pct(psutil.cpu_percent(interval=None))
        except Exception:
            cpu_pct = 0.0
    cpu_item = _metric(
        'cpu', 'CPU', cpu_pct,
        available=True, measured=(psutil is not None),
        source='psutil' if psutil is not None else 'unavailable',
        detail=f'{threads} เธรด',
    )

    # RAM
    ram_pct = 0.0
    ram_detail = 'ไม่มีข้อมูล'
    ram_extra = {}
    if psutil is not None:
        try:
            vm = psutil.virtual_memory()
            ram_pct = _clamp_pct(vm.percent)
            used_gib = round((vm.total - vm.available) / 1024**3, 1)
            total_gib = round(vm.total / 1024**3, 1)
            ram_detail = f'{used_gib:.1f}/{total_gib:.1f} GiB'
            ram_extra = {'used_gib': used_gib, 'total_gib': total_gib}
        except Exception:
            pass
    ram_item = _metric(
        'ram', 'RAM', ram_pct,
        available=True, measured=(psutil is not None and bool(ram_extra)),
        source='psutil' if ram_extra else 'unavailable',
        detail=ram_detail, extra=ram_extra,
    )

    # HDD (capacity % + live I/O throughput MB/s)
    target = Path(storage_root) if storage_root else Path('C:\\' if platform.system() == 'Windows' else '/')
    try:
        if not target.exists():
            target = Path('C:\\' if platform.system() == 'Windows' else '/')
        usage = shutil.disk_usage(str(target))
        hdd_pct = _clamp_pct((usage.used / usage.total) * 100.0) if usage.total > 0 else 0.0
        used_gib = round(usage.used / 1024**3, 1)
        total_gib = round(usage.total / 1024**3, 1)
        hdd_measured = usage.total > 0
    except OSError:
        hdd_pct = 0.0
        used_gib = 0.0
        total_gib = 0.0
        hdd_measured = False

    io_mb_s = 0.0
    if psutil is not None:
        try:
            io = psutil.disk_io_counters()
            if io is not None:
                now = time.monotonic()
                with _PERF_LOCK:
                    prev_ts = _DISK_IO_PREV['ts']
                    prev_r = _DISK_IO_PREV['read_bytes']
                    prev_w = _DISK_IO_PREV['write_bytes']
                    _DISK_IO_PREV['ts'] = now
                    _DISK_IO_PREV['read_bytes'] = io.read_bytes
                    _DISK_IO_PREV['write_bytes'] = io.write_bytes
                if prev_ts > 0 and now > prev_ts and io.read_bytes >= prev_r and io.write_bytes >= prev_w:
                    delta_b = (io.read_bytes - prev_r) + (io.write_bytes - prev_w)
                    io_mb_s = round(delta_b / ((now - prev_ts) * 1024 * 1024), 1)
        except Exception:
            io_mb_s = 0.0

    accel = _get_accelerators_cached(info, blocking=blocking_accel)
    active_io_pct = accel.get('hdd_active_pct')
    hdd_parts = [f'{used_gib:.0f}/{total_gib:.0f} GiB'] if hdd_measured else []
    if io_mb_s > 0:
        hdd_parts.append(f'I/O {io_mb_s:.1f} MB/s')
    if isinstance(active_io_pct, (int, float)) and active_io_pct > 0:
        hdd_parts.append(f'Active {active_io_pct:.0f}%')
    hdd_detail = ' · '.join(hdd_parts) if hdd_parts else 'ไม่มีข้อมูล'
    hdd_extra = {'used_gib': used_gib, 'total_gib': total_gib, 'io_mb_s': io_mb_s}
    if isinstance(active_io_pct, (int, float)):
        hdd_extra['active_io_pct'] = active_io_pct
    hdd_item = _metric(
        'hdd', 'HDD', hdd_pct,
        available=True, measured=hdd_measured,
        source='disk_usage+psutil' if hdd_measured else 'unavailable',
        detail=hdd_detail,
        extra=hdd_extra,
    )

    metrics = [cpu_item, ram_item, hdd_item, accel['gpu'], accel['tpu'], accel['npu'], accel['qpu']]
    return {
        'timestamp': int(time.time()),
        'metrics': metrics,
        'by_key': {m['key']: m for m in metrics},
        'summary_pct': {m['key']: m['pct'] for m in metrics},
    }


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
