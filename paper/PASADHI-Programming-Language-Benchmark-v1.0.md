# Selecting a Language for PASADHI (Programming Language Benchmark v1.0)

**Technical White Paper · v1.0 · 6 December 2026** · PASADHI Research & Development  
PDF: [PASADHI-Programming-Language-Benchmark-v1.0.pdf](PASADHI-Programming-Language-Benchmark-v1.0.pdf) · Reproduction archive: [PASADHI-Language-Benchmark-Reproduction-v1.0.zip](PASADHI-Language-Benchmark-Reproduction-v1.0.zip)

## Decision in brief

Keep **Go** (tuned with `GOGC=50`) as the production baseline for the **Coordinator, PQC transport, and PSDI vault**. Adopt **Rust** for the **resource-managed core, bounded-queue scheduler, and memory-constrained Worker compute**. Use **C++20** for **isolated native matrix kernels** (`f32`/`int8` tiled GEMM). Retain **Python** for **PASADHI Work desktop integration and CLI**, and keep **Modula-2** as exploratory pending toolchain/security maintenance.

## 1. Test environment and protocol

- **Host:** Windows x64 · Intel Core i7-8550U · CPU-only inference
- **Inference engine:** `llama.cpp b13023` · `SmolLM2-135M-Instruct Q4_K_M GGUF`
- **Client runtimes:** Go 1.27.4 · Rust 1.99.1 · C++ (Clang 23.1.1) · CPython 3.12.10 · Java (Temurin 21.0.13.1+2) · Modula-2 (XDS 2.60 native x86)
- **Workload:** 6 synthetic English prompts/batch, 16 generated tokens each, 2 in-flight calls, 4 inference CPU threads, 1,024-token context, loopback HTTP; 1 warm-up + 6 scored batches per language (36 requests, 576 tokens each).

## 2. Measured results

| Candidate | Batch median (ms) | Observed range (ms) | Request p95 (ms) | Client CPU (ms) | Client peak RAM (MiB) | Tokens / s |
|---|---:|---:|---:|---:|---:|---:|
| Modula-2 (32-bit) | 1,264 | 1,167–2,389 | 746 | 31.2 | 6.96 | 75.94 |
| **Rust** | **1,331** | 1,196–3,367 | 1,207 | **15.6** | **5.02** | **72.25** |
| **Go** | **1,465** | **1,229–1,655** | **673** | 31.2 | 7.21 | 66.03 |
| **C++** | 1,560 | 1,127–2,326 | 768 | 31.2 | **5.02** | 64.27 |
| Java/JVM | 1,836 | 1,422–2,465 | 894 | 476.6 | 43.96 | 52.28 |
| Python | 1,857 | 1,409–2,683 | 869 | 226.6 | 16.23 | 52.75 |

*Notes:* Windows `GetProcessTimes` increments in ~15.625 ms ticks, so 15.6 ms vs 31.2 ms reflects 1 vs 2 OS timer ticks. Modula-2 used a 32-bit toolchain and `GetTickCount()` (~15.6 ms resolution).

### Synthetic CPU/RAM/GPU-budget queue sub-benchmark (`go-rust-resources`)

| Runtime | Median peak working set (MiB) | Binary size |
|---|---:|---:|
| **Rust (`bench-rust`)** | **56.84 MiB** | **271 KB** |
| **Go (`GOGC=50`)** | **90.74 MiB** (−23.6% vs default Go) | 1.65 MB |
| Go (default GC) | 118.81 MiB | 1.65 MB |

## 3. Mapping to PASADHI v1.0.0 components

- **Core resource manager & Worker (`core/rust` -> `pasadhi-core`):** Rust (`std`-only) for minimal RAM, predictable back-pressure, and deterministic compute.
- **Coordinator, PQC transport & PSDI vault (`transport/pqc` -> `pasadhi-pqc`):** Go (`GOGC=50`) for lowest request p95, native `crypto/mlkem` + `X25519MLKEM768` TLS 1.3, and backward-compatible `.psdi`/`.psdx` vaults.
- **Isolated native matrix kernel (`core/cpp` -> `pasadhi-kernel`):** C++20 tiled `f32` and `int8` GEMM.
- **Desktop & CLI host (`app/`):** Python 3.12 + PyWebView/WebView2 UI.
