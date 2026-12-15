# EU AI Act (Article 53 GPAI) Technical Summary & ISO/IEC 42001 Readiness Checklist

> **Product / Architecture:** `PASADHI Work`, `PASADHI CLI`, and `PASADHI-v1-0.25B-MatrixFlds3D`  
> **Provider:** Campong Innovation Co., Ltd. (`บริษัท นวัตกรรม คำป๋อง จำกัด`, Registration ID `0475562000128`)  
> **Repository:** https://github.com/camponggogo/pasadhi | **License:** MIT  
> **Document Date:** 2026-12-15

---

## Part 1: EU AI Act — GPAI Technical Documentation & Training Data Summary (Preparation Template)

> *Note: Under the EU AI Act, Article 53 obligations apply to providers placing General-Purpose AI (GPAI) models on the EU market. As of `2026-12-15`, `PASADHI-v1-0.25B-MatrixFlds3D` has **no pretrained generative LLM weights released (`weights: null`)**; the installed decision component is a deterministic bit-packed kernel + first-party `PASADHI Expert Router 0.1.0`, while conversational LLMs run via user-selected local Ollama models. This template prepares PASADHI cleanly for Phase 2 (`~5B` token pretraining).*

### 1. General Model Information
- **Model Identifier:** `PASADHI-v1-0.25B-MatrixFlds3D` (Architecture Target) / `PASADHI Expert Router 0.1.0` (Active Trained Router)
- **Intended Tasks & Modalities:**
  - *Current (`0.1.0` & Compute Kernels):* Deterministic `60×60×60` matrix-field computation, constant-time `branchmask` verification, and lightweight local expert routing (`8` classes).
  - *Target (`v1-0.25B` post-training):* Offline edge Thai/English/multilingual text understanding, coding assistance, and local document workflows on ageing PCs (`178.7 MiB` Hybrid L4 footprint).
- **Out-of-Scope / Prohibited Uses:** High-stakes autonomous legal/medical/financial decisions without human review, cryptographic attack claims beyond bounded toy inputs, or automated system privilege escalation.

### 2. Technical Architecture & Compute Specifications
- **Target Parameters:** `251,131,320` (`16` layers, `hidden_size=1080`, `18` Q / `6` KV heads, `head_dim=60`, `intermediate_size=2880`, `vocab_size=46,080`, `max_seq_len=2048`).
- **Active Router (`0.1.0`):** `16,392` parameters sparse hashed logistic regression (`149,113 bytes` JSON).
- **Hardware & Energy Profile:** Designed to run on legacy CPU-only office desktops (`4–8` cores, `< 200 MiB` target L4 runtime weight footprint for the 0.25B target) and isolated Docker containers (`160 MiB` RAM cap verified in 10-worker benchmark).

### 3. Training Data & Copyright Transparency Summary (Article 53(1)(d))
- **Current Release (`0.1.0` Router & MatrixFlds3D Eval):**
  - `100%` first-party manually authored seed corpus (`122` training examples + `40` held-out eval rows for `Expert Router 0.1.0`; `42` seed sentences + `56` held-out sentences for 14-language eval).
  - Zero third-party scraped copyrighted web books, zero customer prompts, zero personal data (`PDPA`/`GDPR` compliant).
- **Phase 2 Pretraining Governance Gate (`~5B` Tokens Target):**
  - Must only ingest explicitly licensed open datasets (e.g., Apache-2.0 / MIT / CC-BY / CC0 permissive subsets), first-party synthetic/verified math-code corpora, and opted-in organization documents.
  - Maintain a versioned **Data Provenance & Opt-Out Ledger** (`source URL`, `license`, `ingestion date`, `PII scrubbing verification`, `robots.txt / TDM reservation check`) prior to releasing public `.safetensors` / `GGUF` weights.

---

## Part 2: ISO/IEC 42001 (AI Management System — AIMS) Readiness Matrix

| ISO/IEC 42001 Control Area | Current PASADHI Implementation | Status | Phase 2 Action for Formal Audit |
| --- | --- | --- | --- |
| **A.4 / Context & Roles** | Defined operator vs coordinator vs worker opt-in roles (`mTLS` allowlists) | Implemented (Prototype) | Formalize RACI matrix & AIMS scope document |
| **A.5 / Impact Assessment** | White paper documents failure modes (CJK gap, noisy LWE boundary) & hardware limits | Implemented | Add structured AI Impact Assessment form per enterprise PoC |
| **A.6 / AI System Lifecycle** | Reproducible tests (`test_matrix_flds_3d.py`), versioned model specs (`model.json`), `ai_update_log.md` | Implemented | Add automated CI regression + signed artifact checksums (Cosign/SHA-256) |
| **A.7 / Data for AI Systems** | Strict zero third-party weights rule in `model.json`; first-party seed sets | Implemented | Add automated PII redaction & license manifest for 5B-token pretraining |
| **A.8 / Transparency & Human Oversight** | Explicit `weights: null` disclosures; diff-check before file edits; 48h PoC support SLA | Implemented | Publish downloadable User & Integrator Governance Guide |
| **A.9 / Use & Security** | Local-first offline Ollama, RAM-only chat memory, PQC `X25519MLKEM768`, KEV CVE scan | Implemented | Undergo external penetration test + formal Stage 1/Stage 2 ISO 42001 audit when revenue justifies |
