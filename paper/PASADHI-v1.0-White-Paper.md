# PASADHI v1.0: Polyglot Local AI & Resource-Managed Compute

**Technical White Paper · v1.0.0 · 6 December 2026** · PASADHI Research & Engineering · MIT Open Core  
PDF: [PASADHI-v1.0-White-Paper.pdf](PASADHI-v1.0-White-Paper.pdf) · Architecture Map: [docs/ARCHITECTURE-v1.0.md](../docs/ARCHITECTURE-v1.0.md)

---

## Scope of This White Paper

This white paper documents **only** the architecture, cryptography, Thai/multilingual offline AI catalog, and verified measurements that actually ship in **PASADHI v1.0.0**. Earlier exploratory concepts outside the v1.0 codebase (token payouts, orbital links, unbuilt cloud gateways) are excluded so every architectural claim maps directly to verifiable source code and tests.

---

## 1. Polyglot Architecture (Implemented in v1.0.0)

Version 1.0 transitions PASADHI from a Python-centric prototype into an evidence-driven multi-language runtime where every subsystem runs in the language that performed best for its role in the PASADHI benchmark suite:

| Subsystem | Language | Code / Binary | Implemented Role in v1.0.0 |
|---|---|---|---|
| **Resource Core & Worker** | **Rust** (`std`-only, 0 crates) | `core/rust/` (`pasadhi-core`, 369 KB) | Impact-weighted budgeting (CPU 98.0% / GPU 42.2%), bounded L3 queue (`sync_channel`), deterministic `prime-range` worker compute, loopback AI dispatch telemetry (`completed`/`errors`/`p50`/`p95`). |
| **Coordinator, PQC & Vault** | **Go 1.27.4** (`GOGC=50`, stdlib-only) | `transport/pqc/` (`pasadhi-pqc`) | Fresh TLS 1.3 `X25519MLKEM768` mTLS, optional per-hop `ML-KEM-768 + AES-256-GCM` envelopes, `.psdi`/`.psdx` directory & RAM-only memory vault, Rust compute delegation via `PASADHI_CORE_BINARY`. |
| **Isolated Native Matrix Kernel** | **C++20** (Clang `-O3`, stdlib-only) | `core/cpp/` (`pasadhi-kernel`, 800 KB) + `core/matrix.py` | Cache-blocked `f32` GEMM (`10.48 GFLOP/s` @ 256×256) and symmetric `int8` GEMM (`3.36 GOPS`), deterministic `self-test` (`max_err = 0.000000`), automatic NumPy fallback. |
| **Desktop Work & VPS Host** | **Python 3.12 + WebView2** | `app/` (`work_gui.py`, `work_vps.py`, `work_memory.py`, `core_runtime.py`) | Frameless responsive UI (deepened v1.0 Royal-Violet theme `#492d7c`), hardened offline Docker/Ollama VPS (20 models including 8 Thai LLM entries), opt-in encrypted chat memory, fixed Windows VHDX reservation, verified GitHub updater. |

---

## 2. Empirical Benchmark & Memory Basis

### 2.1 Six-Language Local AI Orchestration (Windows x64, `llama.cpp b13023`, `SmolLM2-135M-Instruct Q4_K_M`)

| Candidate | Batch median (ms) | Range (ms) | Request p95 (ms) | Client CPU (ms) | Client peak RAM (MiB) | Tokens / s | v1.0 Role |
|---|---:|---:|---:|---:|---:|---:|---|
| Modula-2 (x86) | 1,264 | 1,167–2,389 | 746 | 31.2 | 6.96 | 75.94 | Exploratory only |
| **Rust 1.99.1** | **1,331** | 1,196–3,367 | 1,207 | **15.6** | **5.02** | **72.25** | **Resource Core & Worker** |
| **Go 1.27.4** | **1,465** | **1,229–1,655** | **673** | 31.2 | 7.21 | 66.03 | **Coordinator / PQC / Vault** |
| **C++ (Clang 23)** | 1,560 | 1,127–2,326 | 768 | 31.2 | **5.02** | 64.27 | **Isolated Matrix Kernel** |
| Java (Temurin 21) | 1,836 | 1,422–2,465 | 894 | 476.6 | 43.96 | 52.28 | Not adopted (cold RAM) |
| **Python 3.12.10** | 1,857 | 1,409–2,683 | 869 | 226.6 | 16.23 | 52.75 | **Desktop Work & CLI Host** |

*Caveat:* Windows `GetProcessTimes` increments in ~15.625 ms ticks (`15.6 ms` vs `31.2 ms` is one OS tick). Modula-2 used a 32-bit compiler and `GetTickCount()`.

### 2.2 Synthetic CPU/RAM/GPU-Budget Queue Memory (`go-rust-resources`)

| Runtime | Median Peak Working Set | Change vs Default Go |
|---|---:|---:|
| **Rust (`pasadhi-core`)** | **56.84 MiB** | **−52.2%** |
| **Go (`GOGC=50`, default in v1.0)** | **90.74 MiB** | **−23.6%** |
| Go (default GC) | 118.81 MiB | baseline |

This measurement directly motivates placing the core resource manager in **Rust** while tuning `transport/pqc` with `debug.SetGCPercent(50)` (preserving Go's lowest request p95 of 673 ms).

---

## 3. Post-Quantum Transport, `.psdi` Vaults & Offline Thai LLM VPS

- **Hybrid PQC Transport:** Fresh TLS 1.3 `X25519MLKEM768` mutual TLS with `urn:pasadhi:<role>:<id>` peer allowlists and optional per-hop `ML-KEM-768 + HKDF-SHA-256 + AES-256-GCM` envelopes.
- **Private Encrypted Chat Memory (`.psdi`, RAM-only):** Opt-in per-workspace memory (off by default, offline VPS only) storing up to 32 exchanges per workspace in `private-chat-memory/<sha256>.psdi`, recalled via local character-trigram BLAKE2s cosine similarity (≥ 0.20, top 3 excerpts — works on unspaced Thai and English), streamed exclusively through RAM pipes (`memory-read`/`memory-write` + `memory_only=True`), with workspace file tools disabled and one-click Workspace Clear.
- **Offline Thai LLM Catalog (`app/work_vps.py::CATALOG`):** Runs inside hardened `--network none`, `--read-only`, `--cap-drop ALL`, `OLLAMA_NO_CLOUD=1` Docker containers:
  - **OpenThaiGPT / OpenThai:** `openthai/openthai-1.5-7b:latest`, `hf.co/openthaigpt/openthaigpt1.5-7b-instruct-GGUF:Q4_K_M`
  - **Typhoon (SCB 10X):** `scb10x/typhoon2.1-gemma3-4b:latest`, `scb10x/llama3.1-typhoon2-8b-instruct:latest`
  - **Pathumma (NECTEC):** `hf.co/nectec/pathumma-thaillm-8b-think-3.0.0-GGUF:Q4_K_M`, `hf.co/nectec/Pathumma-llm-text-1.0.0:Q4_K_M`
  - **ThaiLLM:** `hf.co/mradermacher/ThaiLLM-8B-Instruct-GGUF:Q4_K_M`
  - **THaLLE (KBTG Labs):** `hf.co/KBTG-Labs/THaLLE-0.1-7B-fa-GGUF:Q4_K_M`
  - *Plus 12 global models:* Gemma 3 (`270m`, `1b`, `4b` vision), Qwen3 (`0.6b`, `1.7b`, `4b`), DeepSeek R1 (`1.5b`, `8b`), Llama 3.2 (`3b`), Phi-4 Mini (`3.8b`), Mistral (`7b`), `gpt-oss:20b`.

---

## 4. Verified v1.0.0 Evidence & Supporting Research Corpus

- **Rust `pasadhi-core`:** 3/3 unit tests pass; 369 KB binary; 50,000 bounded-queue jobs (`cap=256`, 2 workers) in **16.22 ms**; `prime-range 2..10000 = 5,736,396`.
- **C++20 `pasadhi-kernel`:** 800 KB static binary; `self-test` `max_f32_err = 0.000000`, `max_int8_err = 0.000000`; `256×256` `f32` = **10.48 GFLOP/s** (`3.20 ms`), `int8` = **3.36 GOPS** (`9.98 ms`).
- **Go `pasadhi-pqc`:** `go test -count=1 ./...` passes with `GOGC=50` and live Rust `pasadhi-core` delegation.
- **Python Work & Security:** `pytest` (work, VPS + Thai LLM allowlist, updater, core runtime) + `check-private-work-memory.py` + CISA KEV scan (`known_exploited_vulnerabilities 09-02-2026.csv`, zero native dependency KEV hits) all pass.

### Supporting Papers
1. [PASADHI Programming Language Benchmark v1.0](PASADHI-Programming-Language-Benchmark-v1.0.pdf) ([Markdown](PASADHI-Programming-Language-Benchmark-v1.0.md) · [Reproduction ZIP](PASADHI-Language-Benchmark-Reproduction-v1.0.zip))
2. [PSDI: An Encrypted Directory Snapshot Format v1.2](PSDI-White-Paper-v1.2.pdf) ([Markdown](PSDI-White-Paper-v1.2.md))
3. [PASADHI Solution Paper v1.1](SOLUTION.md) & [Full Architecture Paper](SOLUTION_FULL.md)
4. [PASADHI Docker Fleet Benchmark](../output/pdf/PASADHI-docker-fleet-benchmark.pdf)
5. [PASADHI Fireworks Full White Paper v1.1](fireworks-v1.1/FULL_WHITE_PAPER_v1.1.md)
