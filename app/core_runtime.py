"""Runtime bridge to PASADHI v1.1.0 Hybrid Number-System native engines.

Assigns the optimal language and number system to each layer based on
empirical benchmarks on legacy & modern binary CPUs:
- L3 Scheduler & Quotas (Rust pasadhi-core): Fixed-Point Sexagesimal (i64 * 60^4)
  for zero-drift splitting across 2,3,4,5,6,10,12,15,20,30,60 workers (3x+ faster than f64).
- L4 Memory Recall (Rust pasadhi-core): Bit-Sliced Balanced Ternary (512 trits, POPCNT).
- L4 Matrix Kernels (C++20 pasadhi-kernel): Binary f32/int8 + Trit LUT-5 (1.6b) & POPCNT (2.0b).
- L1/L2/L5 PQC Transport & PSDI Vault (Go pasadhi-pqc, GOGC=50): Binary TLS 1.3 X25519MLKEM768.
"""
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[1]
SEXA_SCALE = 12_960_000  # 60^4 ticks per unit

ARCHITECTURE_PAPERS = (
    {
        'id': 'pasadhi-v1.1-white-paper',
        'title': 'PASADHI v1.1: Hybrid Number-System Core, Post-Quantum Security & Local Thai AI',
        'path': 'paper/PASADHI-v1.1-White-Paper.pdf',
        'governs': 'Hybrid Binary + Trit + Fixed-Point Sexagesimal core, PQC/.psdi security, Thai LLM VPS, verified benchmarks',
    },
    {
        'id': 'language-benchmark-v1.0',
        'title': 'Selecting a Language for PASADHI (Programming Language Benchmark v1.0)',
        'path': 'paper/PASADHI-Programming-Language-Benchmark-v1.0.pdf',
        'governs': 'Rust resource core & worker, Go PQC Coordinator baseline, C++ isolated kernel, Python Work host',
    },
    {
        'id': 'psdi-v1.2',
        'title': 'PSDI: An Encrypted Directory Snapshot Format v1.2',
        'path': 'paper/PSDI-White-Paper-v1.2.pdf',
        'governs': 'ML-KEM-768 + HKDF-SHA-256 + AES-256-GCM encrypted snapshots and RAM-only private chat memory (.psdi)',
    },
    {
        'id': 'solution-v1.1',
        'title': 'PASADHI: A Matrix-First Pool Built From the Machines You Already Own (Solution Paper v1.1)',
        'path': 'paper/SOLUTION.md',
        'governs': 'L1-L5 Multi-Layer Process architecture, bounded queues, separated planes, local inner loop, impact pricing',
    },
    {
        'id': 'docker-fleet',
        'title': 'PASADHI Docker Fleet Benchmark',
        'path': 'output/pdf/PASADHI-docker-fleet-benchmark.pdf',
        'governs': 'Multi-coordinator/worker container scheduling and deterministic GEMM verification',
    },
    {
        'id': 'fireworks-v1.1',
        'title': 'PASADHI Fireworks Evaluation under Serverless Load (Full White Paper v1.1)',
        'path': 'paper/fireworks-v1.1/FULL_WHITE_PAPER_v1.1.md',
        'governs': 'Separating useful completions from attempt rate, explicit p50/p95/error telemetry, non-simulated evidence',
    },
)


def _platform_tag():
    family = {'Windows': 'windows', 'Darwin': 'darwin', 'Linux': 'linux'}.get(platform.system())
    if os.environ.get('ANDROID_ROOT'):
        family = 'android'
    arch = {'x86_64': 'amd64', 'amd64': 'amd64', 'arm64': 'arm64',
            'aarch64': 'arm64'}.get(platform.machine().lower())
    suffix = '.exe' if family == 'windows' else ''
    return family, arch, suffix


def _resolve_binary(env_var, name, dev_candidates):
    explicit = os.environ.get(env_var)
    if explicit:
        path = Path(explicit)
        if path.is_file() and not path.is_symlink():
            return str(path)
        return None
    family, arch, suffix = _platform_tag()
    bundled = Path(__file__).with_name('native-bin') / f'{name}-{family}-{arch}{suffix}'
    for candidate in (bundled, *dev_candidates):
        if candidate.is_file() and not candidate.is_symlink():
            return str(candidate)
    found = shutil.which(name)
    if found and Path(found).is_file() and not Path(found).is_symlink():
        return found
    return None


def core_binary():
    _, _, suffix = _platform_tag()
    return _resolve_binary(
        'PASADHI_CORE_BINARY',
        'pasadhi-core',
        (ROOT / 'core' / 'rust' / 'target' / 'release' / f'pasadhi-core{suffix}',),
    )


def kernel_binary():
    _, _, suffix = _platform_tag()
    return _resolve_binary(
        'PASADHI_KERNEL_BINARY',
        'pasadhi-kernel',
        (ROOT / 'core' / 'cpp' / f'pasadhi-kernel{suffix}',),
    )


def _run_json(binary, args, timeout=15, stdin_data=None):
    result = subprocess.run(
        [binary, *map(str, args)],
        input=stdin_data,
        capture_output=True,
        timeout=timeout,
        creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0),
    )
    if result.returncode != 0 or len(result.stdout) > 65536:
        raise RuntimeError(f'{Path(binary).name} failed ({result.returncode})')
    return json.loads(result.stdout.decode('utf-8'))


def format_sexa(ticks):
    sign = '-' if ticks < 0 else ''
    value = abs(int(ticks))
    whole, rem = divmod(value, SEXA_SCALE)
    d1, rem = divmod(rem, 60**3)
    d2, rem = divmod(rem, 60**2)
    d3, d4 = divmod(rem, 60)
    return f'{sign}{whole};{d1:02d},{d2:02d},{d3:02d},{d4:02d}'


def evaluate_budget(cpu_pct, ram_pct, vram_pct, cores, ram_gib, has_gpu=False, paused=False):
    cpu_c = max(0, min(90, int(cpu_pct)))
    ram_c = max(0, min(80, int(ram_pct)))
    vram_c = max(0, min(100, int(vram_pct)))
    cores_c = max(1, min(1024, int(cores or 1)))
    ram_gib_c = max(0.25, min(16384.0, float(ram_gib or 1.0)))
    binary = core_binary()
    if binary:
        try:
            return _run_json(
                binary,
                (
                    'budget',
                    '--cpu-pct', cpu_c,
                    '--ram-pct', ram_c,
                    '--vram-pct', vram_c,
                    '--cores', cores_c,
                    '--ram-gib', f'{ram_gib_c:.3f}',
                    '--has-gpu', '1' if has_gpu else '0',
                    '--paused', '1' if paused else '0',
                ),
                timeout=5,
            )
        except (RuntimeError, OSError, ValueError):
            # Older compiled pasadhi-core binaries capped --vram-pct at 90; fall back seamlessly.
            pass
    admitted = (not paused) and (0 < cpu_c <= 90) and (0 < ram_c <= 80)
    cpu_w, gpu_w, ram_w = (0.566, 0.422, 0.004) if has_gpu else (0.980, 0.0, 0.004)
    cw_m, gw_m, rw_m = (566, 422, 4) if has_gpu else (980, 0, 4)
    ticks = ((cw_m * cpu_c + gw_m * vram_c + rw_m * ram_c) * SEXA_SCALE) // 100_000 if admitted else 0
    return {
        'schema': 'pasadhi.core.budget.v1',
        'language': 'python-fallback',
        'admitted': admitted,
        'offered_cores': round(max(0.25, cores_c * cpu_c / 100.0), 3) if admitted else 0.0,
        'offered_ram_gib': round(ram_gib_c * ram_c / 100.0, 3) if admitted else 0.0,
        'impact_weight': round(cpu_w * cpu_c / 100.0 + gpu_w * vram_c / 100.0 + ram_w * ram_c / 100.0, 4) if admitted else 0.0,
        'impact_sexa_ticks': ticks,
        'impact_sexa': format_sexa(ticks),
        'cpu_weight': cpu_w,
        'gpu_weight': gpu_w,
    }


def sexa_split(*, workers=None, weights=None, total_ticks=SEXA_SCALE):
    """Zero-drift Fixed-Point Sexagesimal (60^4) worker quota splitter."""
    if weights is not None:
        clean_weights = [int(w) for w in weights]
        if not clean_weights or len(clean_weights) > 60 or any(w < 0 for w in clean_weights) or sum(clean_weights) <= 0:
            raise ValueError('weights must contain 1..60 non-negative ints with positive sum')
    else:
        count = int(workers or 1)
        if not 1 <= count <= 60:
            raise ValueError('workers must be in 1..60')
        clean_weights = [1] * count
    binary = core_binary()
    if binary:
        args = ['sexa-split', '--total-ticks', str(int(total_ticks))]
        if weights is not None:
            args.extend(('--weights', ','.join(map(str, clean_weights))))
        else:
            args.extend(('--workers', str(len(clean_weights))))
        return _run_json(binary, args, timeout=5)
    total = int(total_ticks)
    wsum = sum(clean_weights)
    shares = [(total * w) // wsum for w in clean_weights]
    rems = sorted((((total * w) % wsum, -idx, idx) for idx, w in enumerate(clean_weights)), reverse=True)
    for _, _, idx in rems[: total - sum(shares)]:
        shares[idx] += 1
    return {
        'schema': 'pasadhi.core.sexa_split.v1',
        'scale': SEXA_SCALE,
        'total_ticks': total,
        'allocated_ticks': sum(shares),
        'drift': total - sum(shares),
        'shares': shares,
        'sexagesimal': [format_sexa(s) for s in shares],
    }


def trit_recall(query, candidates, *, top_k=3, threshold=0.20):
    """RAM-only Bit-Sliced Ternary (512-trit POPCNT) semantic recall via Rust pasadhi-core."""
    binary = core_binary()
    if not binary or not candidates:
        return None
    clean_query = ' '.join(str(query)[:3000].splitlines())
    lines = [f'{int(top_k)} {float(threshold):.4f}', clean_query]
    for item in candidates[:64]:
        lines.append(' '.join(str(item)[:3200].splitlines()))
    payload = ('\n'.join(lines) + '\n').encode('utf-8')
    if len(payload) > 1_048_576:
        return None
    return _run_json(binary, ('trit-recall',), timeout=5, stdin_data=payload)


def run_queue(jobs=10000, workers=2, cap=256):
    binary = core_binary()
    if not binary:
        raise ValueError('pasadhi-core Rust binary is not installed')
    return _run_json(binary, ('queue', '--jobs', int(jobs), '--workers', int(workers), '--cap', int(cap)))


def run_kernel_gemm(size=128, mode='gemm-f32', block=64):
    if mode not in {'gemm-f32', 'gemm-int8'}:
        raise ValueError('mode must be gemm-f32 or gemm-int8')
    binary = kernel_binary()
    if not binary:
        raise ValueError('pasadhi-kernel C++ binary is not installed')
    return _run_json(binary, (mode, int(size), int(block)))


def run_trit_kernel(m=2048, k=2048, mode='gemv-trit-popcnt'):
    if mode not in {'gemv-trit-lut5', 'gemv-trit-popcnt'}:
        raise ValueError('mode must be gemv-trit-lut5 or gemv-trit-popcnt')
    binary = kernel_binary()
    if not binary:
        raise ValueError('pasadhi-kernel C++ binary is not installed')
    return _run_json(binary, (mode, int(m), int(k)))


def runtime_summary():
    return {
        'architecture': 'Hybrid Number-System Core (v1.1.0)',
        'core': {
            'language': 'Rust (std-only)',
            'available': core_binary() is not None,
            'l3_scheduler': 'Fixed-Point Sexagesimal (i64 * 60^4)',
            'l4_recall': 'Bit-Sliced Trit (512-trit POPCNT)',
        },
        'transport': {
            'language': 'Go (GOGC=50)',
            'number_system': 'Binary',
            'role': 'Coordinator / TLS 1.3 X25519MLKEM768 / PSDI Vault',
        },
        'kernel': {
            'language': 'C++20',
            'available': kernel_binary() is not None,
            'modes': ['gemm-f32', 'gemm-int8', 'gemv-trit-lut5', 'gemv-trit-popcnt'],
        },
        'host': {'language': 'Python 3.12 + WebView2', 'role': 'Work Desktop & Thai LLM VPS'},
        'papers': [paper['id'] for paper in ARCHITECTURE_PAPERS],
    }
