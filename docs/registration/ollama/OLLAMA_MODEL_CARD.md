# `pasadhi-v1:0.25b` — PASADHI Preview Profile (0.25B-Class Edge Runtime)

**Official Project:** https://github.com/camponggogo/pasadhi  
**Landing Page:** https://campong.co.th/projects/pasadhi/  
**Zenodo DOI:** https://zenodo.org/records/25219440 (`10.5281/zenodo.25219440`)  
**Organization:** Campong Innovation Co., Ltd. (บริษัท นวัตกรรม คำป๋อง จำกัด)

---

## Overview & Honest Scope

This Ollama tag provides an **immediately runnable `0.25B-class` offline bilingual Thai/English preview profile** (~292 MB footprint) built on **`gemma3:270m`** base weights with PASADHI's low-temperature, privacy-first system configuration, sized for 2–4 GB RAM office desktops and isolated `--network none` Docker/Ollama runtimes inside **PASADHI Work**.

> **Important Disclosure:** First-party pretraining for the **`PASADHI-v1-0.25B-MatrixFlds3D`** architecture target (`~251.13M` parameters, `60×60×60` Base-60 bit-packed kernels, `178.7 MiB` Hybrid L4 estimate) is currently **Phase 2 (`weights: null`)**. Until first-party GGUF weights finish pretraining (~5B tokens target), this registry entry wraps `gemma3:270m` cleanly with transparent attribution so developers can test `ollama run` in one command today.

## Quickstart

```bash
ollama run pasadhi/pasadhi-v1:0.25b
```

Use together with PASADHI's first-party local **Expert Router 0.1.0** (`1.319 ms` median latency) and **MatrixFlds3D** C++20 kernels from the GitHub repository (`git clone --depth 1 https://github.com/camponggogo/pasadhi.git`).

## License & Attribution
- **PASADHI Configuration & Source:** MIT License
- **Base Weights (`gemma3:270m`):** Subject to Google Gemma Terms of Use
- **Research Citation:** Waphakphet, S. (2026). *PASADHI-v1-0.25B-MatrixFlds3D: Empirical Evaluation*. Zenodo. https://doi.org/10.5281/zenodo.25219440
