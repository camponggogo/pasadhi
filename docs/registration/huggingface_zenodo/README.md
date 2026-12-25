---
license: mit
language:
  - en
  - zh
  - hi
  - es
  - fr
  - ar
  - bn
  - ru
  - pt
  - ur
  - th
  - ja
  - ko
  - sr
library_name: custom
tags:
  - pasadhi
  - matrix-field
  - base-60
  - ternary-quantization
  - post-quantum-cryptography
  - local-ai
  - edge-ai
  - architecture-spec
---

# PASADHI-v1-0.25B-MatrixFlds3D

**Official Repository:** https://github.com/camponggogo/pasadhi  
**Project Page:** https://campong.co.th/projects/pasadhi/  
**Organization:** Campong Innovation Co., Ltd. (บริษัท นวัตกรรม คำป๋อง จำกัด)  
**Zenodo DOI:** https://doi.org/10.5281/zenodo.25219440  
**Ollama Registry (Preview Profile):** https://ollama.com/pasadhi/pasadhi-v1 (`ollama run pasadhi/pasadhi-v1`)  
**White Paper:** [PASADHI-v1-0.25B-MatrixFlds3D-White-Paper.pdf](https://github.com/camponggogo/pasadhi/blob/main/paper/PASADHI-v1-0.25B-MatrixFlds3D-White-Paper.pdf)

---

## 1. Model Summary & Honest Scope Notice

> **Important Disclosure (`architecture_spec_and_verified_kernels`):**  
> `PASADHI-v1-0.25B-MatrixFlds3D` is currently an **architecture specification (~251.13M target parameters; `178.7 MiB` Hybrid L4 footprint)** paired with **verified C++20/Python bit-packed Matrix-Field compute kernels** and the first-party trained **`PASADHI Expert Router 0.1.0`** (`16,392` parameters).  
> Generative `0.25B` LLM checkpoints (`weights: null`, `installable: false`) are **not yet pretrained or released**. All runtime local chat workflows in `PASADHI Work` / `PASADHI CLI` execute through isolated local **Ollama** models over PQC-secured transport.

PASADHI investigates turning ageing, heterogeneous office PCs into an offline-first distributed AI compute mesh with:
1. **Base-60 3D Matrix-Field Kernels (`60 × 60 × 60 = 216,000` bits = `3,375 × uint64` exact)** for deterministic arithmetic verification, constant-time `branchmask RSA-2048` operations (`105` keys/cube), and bit-sliced balanced ternary routing/classification.
2. **Post-Quantum Transport (`TLS 1.3 + X25519MLKEM768 + mTLS`)** with role-based allowlists and RAM-only encrypted chat memory.

---

## 2. Target Architecture Specification

| Parameter | Baseline `PASADHI-v1-0.25B` | `PASADHI-v1-0.25B-MatrixFlds3D` |
| --- | --- | --- |
| Architecture Type | Dense 1D GQA Decoder | Hybrid GQA + Separable `60×60×60` Matrix Field |
| Layers | `18` | `16` |
| Hidden Size / Intermediate | `1024` / `2816` | `1080` (`18×60`) / `2880` (`48×60`) |
| Attention Heads | `16` Q / `4` KV (`head_dim=64`) | `18` Q / `6` KV (`head_dim=60`) |
| Vocabulary Target | `46,000` | `46,080` (`768×60`) |
| Estimated Parameters | `250,041,344` | `251,131,320` |
| Weight Memory Estimate | `0.931 GiB` FP32 / `0.233 GiB` INT8 | `178.7 MiB` Hybrid L4 (BF16 embed + INT8 Attn + Trit2b MLP) |
| Trained Generative Weights | `null` (Spec Only) | `null` (Compute Kernels & QAT Prototypes Operational) |

---

## 3. Empirical Measured Benchmarks (Unbiased Systems Evaluation)

Measured on Windows 11 + Docker Engine 29.8.2 (`pasadhi-bench:latest`, 8 logical CPUs, ~7.71 GiB VM) without cherry-picking (`2026-12-13`):

### A. Host C++20 Kernel Benchmarks (`-O3 -mavx2 -mpopcnt`)
- **`1 + 1 = 2` over `60^3` (`216,000` slots):** `0.486 ms`/cube (`2.25 ns`/slot), `100%` exact.
- **`branchmask RSA-2048` Constant-Time Ladder Select:** `0.0427 ms` (vs `0.0397 ms` branchy baseline).
- **`branchmask RSA-2048` Key Cube (`10,500` keys):** `0.1682 ms` (`62.44M keys/s`).
- **Bounded ML-KEM `mod 3329` (`2×2` small error):** `1.571 ms`; **Hard `4×4` noisy LWE (`e ∈ [-5,5]`):** `0/300` (`0%` — documented honest boundary).

### B. Script-Agnostic 14-Language & Paraphrased Context (`N=56` Disjoint Held-Out)
Trained on `42` seed sentences across `EN, CN, HI, ES, FR, AR, BN, RU, PT, UR, TH, JP, KR, RS`:

| Model | 14-Lang Acc (%) | Next-Context (%) | Paraphrased (%) | Mean Latency |
| --- | ---: | ---: | ---: | ---: |
| `PASADHI 512-Trit Unweighted` | `50.00%` | `44.64%` | `47.06%` | `1.192 ms` |
| `PASADHI MatrixFlds3D 60×60 Ternary QAT` (`12.47 KB`) | `76.79%` | `62.50%` | `52.94%` | `1.443 ms` |
| `Float32 2048-dim Logistic Baseline` (`112 KB`) | `83.93%` | `60.71%` | `64.71%` | `0.620 ms` |
| `gemma3:270m` (`14`-prompt subset) | `7.14%` | `0.00%` | `0.00%` | `997.1 ms` |
| `gemma3:4b` (`14`-prompt subset) | `64.29%` | `71.43%` | `71.43%` | `9,107.2 ms` |
| `Pathumma-llm-text-1.0.0:Q4_K_M` (`14`-prompt subset) | `64.29%` | `21.43%` | `21.43%` | `13,672.5 ms` |

### C. Docker 100-Concurrent × 3 Waves (`N=300` Runs, 10 Isolated Workers)
- **Errors:** `0 / 300`
- **Deterministic Output Deviation:** `SD = 0.0`, `MAD = 0.0` across all 10 workers
- **Client Round-Trip Latency:** Mean `8,867.86 ms`, `SD = 1,225.73 ms`, `MAD vs Mean = 958.17 ms`, `p95 = 10,802.76 ms`

### D. `PASADHI Expert Router 0.1.0` (Trained Local Artifact)
- `122` training / `40` held-out examples, `8` expert labels, `16,392` params (`149,113 bytes`), `82.5%` held-out accuracy, `1.319 ms` warm median latency (`2.230 ms` p95).

---

## 4. Quickstart (From Source Repository)

```bash
git clone https://github.com/camponggogo/pasadhi.git
cd pasadhi
python -m pasadhi_model.train_router
python -m pasadhi_model.router "ตรวจหา CVE และช่องโหว่ในโค้ดนี้"
pytest -q pasadhi_model/test_matrix_flds_3d.py
```

---

## 5. Limitations, Bias & Safety

1. **No Pretrained 0.25B Generative Weights Yet:** Do not treat `PASADHI-v1-0.25B-MatrixFlds3D` as a drop-in generative chatbot until Phase 2 pretraining (`~5B` tokens target) is completed and released with checksums.
2. **Quantization Gap on Logographic CJK/Hangul:** `60×60` Ternary QAT achieves `9×` smaller weights than Float32 (`12.47 KB` vs `112 KB`) and `100%` on 10 scripts, but drops to `0/4` on `CN`/`JP` and `1/4` on `KR` under strict script-blind hashing — use Float32 or unigram fallback when CJK accuracy is critical.
3. **Privilege Separation:** Router/model predictions must never directly grant filesystem, network, shell, or device permissions without explicit user confirmation.

---

## 6. License & Citation

Released under the **MIT License**.

```bibtex
@techreport{waphakphet2026pasadhi,
  title  = {PASADHI-v1-0.25B-MatrixFlds3D: Empirical Evaluation Under Unbiased 14-Language, RSA-2048 Branchmask, and 100-Concurrent Docker Worker Contention},
  author = {Waphakphet, Supakrit and {Campong Innovation Co., Ltd.}},
  year   = {2026},
  month  = {12},
  doi    = {10.5281/zenodo.25219440},
  url    = {https://doi.org/10.5281/zenodo.25219440}
}
```
