# PASADHI v1.1: Hybrid Number-System Core, Post-Quantum Security & Local Thai AI

**Technical White Paper · v1.1.0 · 6 December 2026** · PASADHI Research & Engineering · MIT Open Core  
PDF: [PASADHI-v1.1-White-Paper.pdf](PASADHI-v1.1-White-Paper.pdf) · Design Notes: [docs/HYBRID-NUMBER-SYSTEM-v1.1.md](../docs/HYBRID-NUMBER-SYSTEM-v1.1.md)

---

## 1. Hybrid Number-System Architecture (Implemented in v1.1.0)

Version 1.1.0 pairs each PASADHI layer with both its optimal **programming language** and its optimal **number system** on legacy and modern CPUs (zero third-party native dependencies):

| Layer & Role | Language | Number System | Engine & Measured Benefit |
|---|---|---|---|
| **L3 Scheduler, Quotas & Accounting** | **Rust** (`std`-only) | **Fixed-Point Sexagesimal** (`i64 × 60^4 = 12,960,000`) | `pasadhi-core` (`sexa-split`, `budget`): **zero drift (`0`)** on `2, 3, 4, 5, 6, 10, 12, 15, 20, 30, 60` workers; **3.1×–3.6× faster than `f64`** (`4.59 ms` SSE2 / `5.17 ms` AVX2); `i128` overflow-safe. |
| **L4 Private Chat Recall & Routing** | **Rust** (`std`-only) | **Bit-Sliced Trit** (512 trits = 128 B/entry) | `pasadhi-core` (`trit-recall`) + `app/work_memory.py`: pure bitwise `AND`/`OR` + hardware `POPCNT` over RAM-only stdin/stdout pipe (1 MiB cap); supports unspaced Thai & English. |
| **L4 Low-RAM / Legacy Matrix Kernels** | **C++20** (`-O3`, stdlib-only) | **Balanced Ternary Trit** (`LUT-5` 1.6b / `POPCNT` 2.0b) | `pasadhi-kernel` (`gemv-trit-lut5`, `gemv-trit-popcnt`): **4×–5× less RAM than INT8** (fits old 3–8 MB L3 cache); `LUT-5` beats INT8 on SSE2 (`3.15 ms` vs `3.87 ms`); `POPCNT` hits **119.7 GOPS** (**5.3× AVX2 INT8**, **75× FP32**); exact `max_err = 0`. |
| **L4 General & Thai LLM Inference** | **C++20 + Ollama VPS** | **Binary** (`f32`, `int8`, `Q4_K_M`) | Preserves full quality for 20 offline VPS models including **OpenThaiGPT, Typhoon, Pathumma, ThaiLLM, THaLLE**, Qwen3, Gemma 3, DeepSeek R1, Llama 3.2, Phi-4 Mini, Mistral, `gpt-oss:20b`. |
| **L1/L2/L5 PQC Transport & `.psdi` Vault** | **Go 1.27** (`GOGC=50`, stdlib-only) | **Binary** (`crypto/mlkem`, `crypto/tls`) | Fresh TLS 1.3 `X25519MLKEM768` mTLS, per-hop `ML-KEM-768 + AES-256-GCM` envelopes, RAM-only `.psdi` vault, −23.6% Go queue RAM, Rust compute delegation. |

---

## 2. Measured Legacy (SSE2) vs Office (AVX2) Benchmarks (Intel Core i7-8550U)

### L3 Resource / Quota Splitting (`1,000,000` splits across divisors of 60)
- **IEEE-754 `double` (`f64`):** `14.13 ms` (SSE2) / `18.58 ms` (AVX2) — rounding drift `1.817e-10`
- **Base-60 Digit-wise (`BCS`):** `92.43 ms` (SSE2) / `129.63 ms` (AVX2) — exact (`0`), 20×–25× slower
- **Fixed-Point Sexagesimal (`i64 × 60^4`):** **`4.59 ms` (SSE2) / `5.17 ms` (AVX2)** — **exact (`0` drift) & 3.1×–3.6× faster than `f64`**

### L4 LLM-Decode GEMV (`4096 × 4096`, single-thread CPU, exact verified)
- **FP32 (64.00 MiB):** `20.81 ms / 1.61 GOPS` (SSE2) · `20.56 ms / 1.63 GOPS` (AVX2)
- **INT8 (16.00 MiB):** `3.87 ms / 8.67 GOPS` (SSE2) · `1.48 ms / 22.66 GOPS` (AVX2)
- **Sexa 6-bit packed (12.00 MiB):** `13.54 ms / 2.48 GOPS` (SSE2) · `4.82 ms / 6.96 GOPS` (AVX2) — *not adopted in L4*
- **Trit Base-3 naive (3.20 MiB):** `16.40 ms / 2.05 GOPS` (SSE2) · `6.42 ms / 5.23 GOPS` (AVX2) — *not adopted*
- **Trit Base-3 LUT-5 (3.20 MiB, 5× < INT8):** **`3.15 ms / 10.64 GOPS` (SSE2 — beats INT8!)** · `3.44 ms / 9.74 GOPS` (AVX2)
- **Trit × Trit POPCNT (4.00 MiB, 4× < INT8):** **`0.63 ms / 53.19 GOPS` (SSE2)** · **`0.28 ms / 119.71 GOPS` (AVX2 — 5.3× INT8, 75× FP32!)**

---

## 3. Supporting Corpus
1. [PASADHI Programming Language Benchmark v1.0](PASADHI-Programming-Language-Benchmark-v1.0.pdf)
2. [PSDI: An Encrypted Directory Snapshot Format v1.2](PSDI-White-Paper-v1.2.pdf)
3. [PASADHI Solution Paper v1.1](SOLUTION.md) & [Full Architecture Paper](SOLUTION_FULL.md)
4. [PASADHI Docker Fleet Benchmark](../output/pdf/PASADHI-docker-fleet-benchmark.pdf)
5. [PASADHI Fireworks Full White Paper v1.1](fireworks-v1.1/FULL_WHITE_PAPER_v1.1.md)
6. [Hybrid Number-System Design Notes](../docs/HYBRID-NUMBER-SYSTEM-v1.1.md)
