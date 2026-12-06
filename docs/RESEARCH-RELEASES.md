# PASADHI research releases

Research versions are per document series and are independent of application versions.

## PASADHI v1.1 Hybrid Number-System White Paper — 6 December 2026

- Documents the implemented v1.1.0 Hybrid Number-System Core combining Fixed-Point
  Sexagesimal (`i64 × 60^4`) L3 scheduling, Bit-Sliced Trit (512-trit POPCNT)
  private memory recall, C++20 Trit (`LUT-5` 1.6b & `POPCNT` 2.0b) + Binary L4 kernels,
  tuned Go `GOGC=50` PQC transport, and the 20-model offline Thai/global VPS catalog.
- Publishes `paper/PASADHI-v1.1-White-Paper.pdf`, `.md`, and `docs/HYBRID-NUMBER-SYSTEM-v1.1.md`.

## PASADHI v1.0 Technical White Paper — 6 December 2026

- Curated 4-page flagship white paper covering exclusively the implemented v1.0.0
  polyglot architecture (Rust resource core, tuned Go `GOGC=50` PQC/PSDI transport,
  C++20 tiled matrix kernel, Python Work host, RAM-only encrypted chat memory, and
  verified Thai LLM offline VPS catalog: OpenThaiGPT, Typhoon, Pathumma, ThaiLLM, THaLLE).
- Consolidates empirical language/memory evidence, cryptographic boundaries, and
  verified build/test/KEV checks into `paper/PASADHI-v1.0-White-Paper.pdf` and `.md`.

## Programming Language Benchmark v1.0 — 6 December 2026

- Evaluates six orchestration languages (Modula-2, Rust, Go, C++, Java/JVM, Python)
  against one fixed `llama.cpp b13023` (`SmolLM2-135M-Instruct Q4_K_M`) backend on Windows x64.
- Pairs the six-language run with the synthetic CPU/RAM/GPU-budget queue sub-benchmark
  comparing Rust (56.84 MiB), Go `GOGC=50` (90.74 MiB), and default Go (118.81 MiB).
- Establishes the architectural language selection implemented in **PASADHI v1.0.0**:
  Rust resource core/worker, tuned Go PQC Coordinator/vault, C++20 isolated matrix kernel,
  and Python desktop host.
- Publishes `paper/PASADHI-Programming-Language-Benchmark-v1.0.pdf`, Markdown companion,
  and `paper/PASADHI-Language-Benchmark-Reproduction-v1.0.zip`.

## PSDI White Paper v1.2 — 5 December 2026

- Specifies the `.psdi` (`ML-KEM-768 + HKDF-SHA-256 + AES-256-GCM`) encrypted directory
  snapshot format, backward `.psdx` reading, and RAM-only private chat memory vault.

## Fireworks Full White Paper v1.1 — 28 October 2026

- Adds nine supplied serverless exports: 22 phases, 11,101 new logical requests.
- Retains the v1.0 cohort, producing 37 run/phase IDs and 11,221 unique requests.
- Adds load scaling, model screening, rejection analysis and error-timing coverage.
- Separates successful output rate from attempted/completed request rate.
- Documents short inputs, retry amplification, heuristic provider-reach flags,
  missing finish reasons, missing exact load driver and unverified billing estimates.
- Publishes an 11-page two-column PDF and editable Word document with 12 figures
  and 12 tables. Source fingerprints and delivery hashes accompany the report.
- No new inference, training or deployment was run to produce this revision.

## Fireworks Full White Paper v1.0 — 28 October 2026

Historical baseline: 15 runs and 120 canonical requests. Separates live deployment
outputs, local prompt-validation failures and deterministic simulation. The v1.0
PDF, Word document, manuscript and analysis are retained unchanged.

## Other paper series

The solution paper, full architecture paper and Docker fleet benchmark retain
their existing names and versions. They are distinct evidence sets; their version
numbers do not imply a Fireworks evaluation revision.
