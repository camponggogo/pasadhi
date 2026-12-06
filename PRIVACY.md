# Privacy Policy — PASADHI

**Effective Date:** 2026-12-06  
**Project:** PASADHI (MIT Open Source) — https://github.com/camponggogo/pasadhi

## 1. Local-First & Zero Telemetry

PASADHI is designed to run entirely on hardware you own. The application **does not collect, log, sell, or transmit telemetry, usage analytics, crash dumps, or personal prompts** to the PASADHI maintainers or any third party.

## 2. Offline AI & Private Chat Memory

- **Pasadhi VPS (Offline):** Local Docker/Ollama model containers execute with `--network none` (network completely disabled) during inference.
- **Private Encrypted Chat Memory (`.psdi`):** Opt-in workspace chat memory is encrypted locally using Post-Quantum `ML-KEM-768 + HKDF-SHA-256 + AES-256-GCM` and processed over RAM-only pipes with workspace file tools disabled and zero plaintext temporary files.

## 3. Explicit Opt-In Network Connections

PASADHI only initiates network connections when you explicitly request one of the following features:

1. **GitHub Update Check (`Update` tab):** Reads public release metadata from `https://api.github.com/repos/camponggogo/pasadhi/releases/latest` and verifies SHA-256 digests before applying updates.
2. **LAN / PQC Peer Pool (`Worker List` tab):** Connects only to Coordinator/Worker machines you explicitly allowlist over mutual TLS 1.3 (`X25519MLKEM768`).
3. **Model Downloads (`Install` in Pasadhi VPS):** Downloads the model tag you explicitly select from the allowlisted Ollama / Hugging Face catalog before running it offline.
4. **Global Center Credits (`Buy Credits` menu):** Opens `https://campong.co.th/project/pasadhi/payment` in your default web browser. PASADHI Desktop never collects or stores payment card information.

## 4. Contact

For privacy or security inquiries, contact **Supakrit Wapakpetch** at `campong@gmail.com` or open an issue at https://github.com/camponggogo/pasadhi/issues.
