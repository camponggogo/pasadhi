# PASADHI v1.0.0 Polyglot Architecture & White Paper Evidence Map

**Major Version 1.0.0** transitions PASADHI from a Python-centric prototype with a standalone Go PQC helper into an **evidence-driven polyglot architecture**, assigning each layer and process to the programming language that performed best for that role across PASADHI's research white papers.

---

## 1. Language Allocation by Subsystem

| Layer / Process | Language | Artifact / Directory | Governing White Paper(s) | Why This Language |
|---|---|---|---|---|
| **L3/L4 Core Resource Manager, Bounded-Queue Scheduler & Compute Worker** | **Rust** (`std`-only, zero external crates) | `core/rust/` (`pasadhi-core`) | [Programming Language Benchmark v1.0](../paper/PASADHI-Programming-Language-Benchmark-v1.0.pdf), [Solution Paper v1.1](../paper/SOLUTION.md) | Lowest client peak RAM (**5.02 MiB**), lowest client CPU (**15.6 ms**), **56.84 MiB** vs **118.81 MiB** Go on queue workload, ~370 KB stripped binary, deterministic memory-bounded `sync_channel` back-pressure. |
| **L1/L2/L5 Coordinator, PQC Hybrid mTLS Transport & PSDI Vault** | **Go 1.27.4** (`GOGC=50`, stdlib-only) | `transport/pqc/` (`pasadhi-pqc`) | [Programming Language Benchmark v1.0](../paper/PASADHI-Programming-Language-Benchmark-v1.0.pdf), [PSDI White Paper v1.2](../paper/PSDI-White-Paper-v1.2.pdf), [Solution Paper v1.1](../paper/SOLUTION.md) | Lowest request p95 (**673 ms**) and tightest batch range (**1,229–1,655 ms**); `GOGC=50` reduces queue peak RAM by **23.6%** (118.81 → 90.74 MiB); stdlib `crypto/mlkem` (ML-KEM-768) + `X25519MLKEM768` TLS 1.3; delegates worker compute to Rust `pasadhi-core` when present. |
| **L4 Isolated Native Matrix Kernel (`f32` / `int8` Tiled GEMM)** | **C++20** (Clang `-O3`, stdlib-only) | `core/cpp/` (`pasadhi-kernel`) + `core/matrix.py` | [Programming Language Benchmark v1.0](../paper/PASADHI-Programming-Language-Benchmark-v1.0.pdf), [Solution Paper v1.1](../paper/SOLUTION.md), [Docker Fleet Benchmark](../output/pdf/PASADHI-docker-fleet-benchmark.pdf) | **5.02 MiB** peak RAM, cache-blocked `i-p-j` loop layout for AVX2 vectorization, symmetric `int8` GEMM with `int32` accumulation, exact self-test verification (`max_err < 1e-4`), graceful NumPy fallback. |
| **Application Integration, Work Desktop UI & CLI Host** | **Python 3.12 + WebView2 (HTML/CSS/JS)** | `app/` (`core_runtime.py`, `work_gui.py`, `work_memory.py`, `work_vps.py`, `work_ui/`) | [Programming Language Benchmark v1.0](../paper/PASADHI-Programming-Language-Benchmark-v1.0.pdf), [PSDI White Paper v1.2](../paper/PSDI-White-Paper-v1.2.pdf), [Fireworks Full White Paper v1.1](../paper/fireworks-v1.1/FULL_WHITE_PAPER_v1.1.md) | Retains existing desktop/CLI/VPS/voice/media ecosystem while offloading resource budgeting, bounded scheduling, crypto vaults, and tiled GEMM to native Rust/Go/C++ processes. |
| **Exploratory Candidate** | **Modula-2** (XDS 2.60 32-bit) | Reproduction archive only | [Programming Language Benchmark v1.0](../paper/PASADHI-Programming-Language-Benchmark-v1.0.pdf) | Fastest raw batch median (1,264 ms), kept exploratory until 64-bit toolchain, security maintenance, and cross-platform portability are verified. |

---

## 2. How Every PASADHI White Paper Shapes v1.0.0

1. **PASADHI Programming Language Benchmark v1.0** — [PDF](../paper/PASADHI-Programming-Language-Benchmark-v1.0.pdf) · [Markdown](../paper/PASADHI-Programming-Language-Benchmark-v1.0.md) · [Reproduction ZIP](../paper/PASADHI-Language-Benchmark-Reproduction-v1.0.zip)
   - Establishes the six-language Windows benchmark and synthetic queue sub-benchmark (`Rust` vs `Go` vs `Go GOGC=50`).
   - Directly determines the v1.0.0 polyglot split: **Rust** core/worker, **Go (`GOGC=50`)** Coordinator & PQC transport, **C++20** isolated matrix kernel, **Python** Work host.
2. **PSDI: An Encrypted Directory Snapshot Format v1.2** — [PDF](../paper/PSDI-White-Paper-v1.2.pdf) · [Markdown](../paper/PSDI-White-Paper-v1.2.md)
   - Defines `.psdi` (`ML-KEM-768 + HKDF-SHA-256 + AES-256-GCM`) encrypted directory snapshots, backward compatibility with `.psdx`, and RAM-only encrypted private chat memory (`transport/pqc/memory_vault.go`, `app/work_memory.py`).
3. **PASADHI Solution Paper v1.1 & Full Architecture Paper** — [SOLUTION.md](../paper/SOLUTION.md) · [SOLUTION_FULL.md](../paper/SOLUTION_FULL.md)
   - Defines the 5-layer Multi-Layer Process model (**L1 transport, L2 policy, L3 scheduler, L4 kernel, L5 storage**) with bounded queues and back-pressure (`core/rust/src/main.rs::run_bounded_queue`, `core/layers.py`), local inner loop (`core/cpp/pasadhi_kernel.cpp`), separated gateway/node planes (`transport/pqc/main.go`), and measured impact weights (**CPU 98.0% / RAM 0.4%** on CPU-only nodes; **CPU 56.6% / GPU 42.2%** when GPU is present — implemented directly in `core/rust/src/main.rs::evaluate_budget`).
4. **PASADHI Docker Fleet Benchmark** — [PDF](../output/pdf/PASADHI-docker-fleet-benchmark.pdf)
   - Validates deterministic multi-coordinator/worker GEMM execution and numeric verification, carried forward into `pasadhi-kernel self-test` and `transport/pqc` multi-worker job distribution tests.
5. **PASADHI Fireworks Full White Paper v1.1** — [Markdown](../paper/fireworks-v1.1/FULL_WHITE_PAPER_v1.1.md) · [Version notes](RESEARCH-RELEASES.md)
   - Enforces honest telemetry: separating useful completed outputs from attempts/errors and reporting `p50`/`p95` latency explicitly (`core/rust/src/main.rs::run_dispatch`).

---

## 3. Process Boundaries & Security Guarantees

- **Zero external native dependencies:** `core/rust` (`std` only), `core/cpp` (C++20 stdlib only), and `transport/pqc` (Go stdlib only) keep supply-chain exposure minimal and builds offline-reproducible.
- **Strict bounds & isolation:** All cross-process calls use explicit argument vectors (`shell=False` / `exec.CommandContext`), symlink rejection, bounded stdout limits, loopback-only AI dispatch, and RAM-only private chat memory IPC.
- **Visual identity for v1.0.0:** Both Work Desktop (`app/work_ui/work.css`) and Web Landing (`web/landing.css`) adopt a deeper royal-violet and higher-contrast ink palette (`--violet: #492d7c`, `--ink: #1b182e`, `--muted: #504c68`) to distinguish Major Version 1.0.0 cleanly from the `0.2.x` series.
