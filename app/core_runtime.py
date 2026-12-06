"""Runtime bridge to PASADHI v1.0.0 polyglot native engines.

Language selection follows the PASADHI White Paper evidence corpus:
- Rust (pasadhi-core): resource budgeting, bounded-queue scheduling, and
  memory-constrained worker compute (Language Benchmark v1.0; Solution Paper v1.1).
- Go (pasadhi-pqc): PQC hybrid mTLS Coordinator, fleet transport, and PSDI
  encrypted vaults (Language Benchmark v1.0; PSDI White Paper v1.2).
- C++20 (pasadhi-kernel): isolated tiled f32/int8 matrix kernels (Language
  Benchmark v1.0; Solution Paper v1.1; Docker Fleet Benchmark).
- Python: desktop Work integration host and orchestration UI (Language
  Benchmark v1.0; Fireworks Full White Paper v1.1).
"""
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[1]

ARCHITECTURE_PAPERS = (
    {
        'id': 'pasadhi-v1.0-white-paper',
        'title': 'PASADHI v1.0: Polyglot Local AI & Resource-Managed Compute',
        'path': 'paper/PASADHI-v1.0-White-Paper.pdf',
        'governs': 'Curated flagship v1.0.0 white paper unifying polyglot core, PQC/.psdi, Thai LLM VPS, and verified checks',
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


def _run_json(binary, args, timeout=15):
    result = subprocess.run(
        [binary, *map(str, args)],
        capture_output=True,
        timeout=timeout,
        creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0),
    )
    if result.returncode != 0 or len(result.stdout) > 65536:
        raise RuntimeError(f'{Path(binary).name} failed ({result.returncode})')
    return json.loads(result.stdout.decode('utf-8'))


def evaluate_budget(cpu_pct, ram_pct, vram_pct, cores, ram_gib, has_gpu=False, paused=False):
    binary = core_binary()
    if binary:
        return _run_json(
            binary,
            (
                'budget',
                '--cpu-pct', int(cpu_pct),
                '--ram-pct', int(ram_pct),
                '--vram-pct', int(vram_pct),
                '--cores', max(1, int(cores)),
                '--ram-gib', f'{float(ram_gib):.3f}',
                '--has-gpu', '1' if has_gpu else '0',
                '--paused', '1' if paused else '0',
            ),
            timeout=5,
        )
    # Python fallback matching Solution Paper v1.1 §4.5 weights when native binary is absent.
    admitted = (not paused) and (0 < cpu_pct <= 90) and (0 < ram_pct <= 80)
    cpu_w, gpu_w, ram_w = (0.566, 0.422, 0.004) if has_gpu else (0.980, 0.0, 0.004)
    return {
        'schema': 'pasadhi.core.budget.v1',
        'language': 'python-fallback',
        'admitted': admitted,
        'offered_cores': round(max(0.25, cores * cpu_pct / 100.0), 3) if admitted else 0.0,
        'offered_ram_gib': round(ram_gib * ram_pct / 100.0, 3) if admitted else 0.0,
        'impact_weight': round(cpu_w * cpu_pct / 100.0 + gpu_w * vram_pct / 100.0 + ram_w * ram_pct / 100.0, 4) if admitted else 0.0,
        'cpu_weight': cpu_w,
        'gpu_weight': gpu_w,
    }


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


def runtime_summary():
    return {
        'core': {'language': 'Rust', 'available': core_binary() is not None},
        'transport': {'language': 'Go (GOGC=50)', 'role': 'Coordinator / PQC / PSDI Vault'},
        'kernel': {'language': 'C++20', 'available': kernel_binary() is not None},
        'host': {'language': 'Python 3.12 + WebView2', 'role': 'Work Desktop & CLI'},
        'papers': [paper['id'] for paper in ARCHITECTURE_PAPERS],
    }
