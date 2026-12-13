<p align="center"><img src="brand/logo-light-transparent.png" alt="PASADHI brain network logo" width="280"></p>

# PASADHI

**A virtual distributed machine for old hardware.** PASADHI turns a room of ageing PCs into one addressable
compute surface — polyglot, hybrid number-system, post-quantum encrypted, and honest about what each generation of CPU can actually do.

> **Latest:** **v1.1.5 PQC-Signed 59-Model Catalog, Hardware-Fit Color UI & Multi-Agent Core** — [Download Release](https://github.com/camponggogo/pasadhi/releases/tag/v1.1.5) · [v1.1 White Paper (PDF)](paper/PASADHI-v1.1-White-Paper.pdf) · [MatrixFlds3D 5-Page White Paper (PDF)](paper/PASADHI-v1-0.25B-MatrixFlds3D-White-Paper.pdf) · [Fix Solutions (EN)](docs/TROUBLESHOOTING.md) · [Fix Solutions (Thai)](docs/TROUBLESHOOTING.th.md) · [Community](https://github.com/camponggogo/pasadhi/discussions) · [Code Signing Policy](CODE_SIGNING_POLICY.md) · [Privacy Policy](PRIVACY.md)

### Independent Bot models and workspace defaults

Select a model for each Bot from **AI Bots & Constitution**. Choose an installed
PASADHI or local Ollama model, or **Use shared model** to inherit the main choice.
Each Bot remembers its selection, including floating Bots and team missions;
running one Bot does not switch another Bot or the shared model. Install additional
allowlisted models from the shared model library on the same page. Installation
runs only after clicking Install and can download several GB.

The default workspace is `PASADHI_Workspace` inside the current user's home:
`%USERPROFILE%\PASADHI_Workspace` on Windows and `~/PASADHI_Workspace` on
Linux/macOS. A saved custom path always takes precedence when the app opens.
If that folder is unavailable, PASADHI reports it instead of silently using its
configuration folder. Save a full path in Settings to change the workspace.

### Why PASADHI? Key Strengths

- **Runs AI & Compute on Ageing Hardware (Zero Cloud / Zero GPU Required):** Turns everyday office PCs (2–8 GB RAM, SSE2/AVX2 CPUs) into a shared local pool. Balanced Ternary (`Trit`) kernels cut weight RAM by **4×–5× vs INT8** (fitting 3–8 MB legacy L3 caches) and reach **119.7 GOPS** (**5.3× faster than AVX2 INT8**, **75× faster than FP32**).
- **Hybrid Number-System & Polyglot Native Core (Zero Third-Party Native Deps):** Uses the best language and number system per layer — **Rust** (`std`-only) with **Fixed-Point Sexagesimal (`60^4`)** for exact zero-drift scheduling across `2–60` workers (**3.1×–3.6× faster than `f64`**) + **512-trit POPCNT** recall; **C++20** for `f32`/`int8`/`Trit` math; **Tuned Go (`GOGC=50`)** for Coordinator/PQC (**−23.6% RAM**, lowest **673 ms p95**); and **Python + WebView2** for desktop UX.
- **Post-Quantum Security & True Offline Privacy:** Fresh **TLS 1.3 `X25519MLKEM768`** mutual TLS, optional per-hop **ML-KEM-768 + HKDF-SHA-256 + AES-256-GCM** envelopes, `.psdi` encrypted snapshots, and opt-in **RAM-only encrypted private chat memory** (zero plaintext temp files, workspace file tools disabled).
- **Ready-to-Use Offline Thai & Global AI (59 PQC-Verified Models):** Hardened `--network none` Docker/Ollama & native Ollama VPS shipping **8 verified Thai LLM entries** (**OpenThaiGPT, Typhoon, Pathumma, ThaiLLM, THaLLE**) alongside Gemma 3/4, Qwen 3/3.5/Coder, GPT-OSS 20B/120B, DeepSeek R1/V3.1, Llama 3.2/3.3/4 Scout & Maverick, Phi-4, Mistral/Devstral/Magistral, NVIDIA Nemotron 3, GLM-4.7/GLM-5, Command R/R+, Granite 4, OLMo 3, and SmolLM2 inside PQC-encrypted & Ed25519+SHA3-512 signed `ai_model_list.csv` (`ML-KEM-768` local cache + live CPU/RAM/GPU/TPU hardware-fit advisor).
- **Evidence-Led, Auditable & Open Core (MIT):** Zero external native crates/libraries (`core/rust`, `core/cpp`, `transport/pqc` all pass unit & CISA KEV checks), zero telemetry, and every architectural choice backed by reproducible benchmarks and published white papers.

---

## Major Version Upgrade (`v0.2.x` → `v1.0.0` → `v1.1.0`): What Changed

PASADHI's major version upgrade moves from a Python-centric prototype to an **evidence-driven Polyglot + Hybrid Number-System Core**, choosing the fastest and most resource-efficient language and number system for every layer:

1. **Polyglot Native Architecture (`v1.0.0`)** — Driven by [Programming Language Benchmark v1.0](paper/PASADHI-Programming-Language-Benchmark-v1.0.pdf):
   - **Rust (`core/rust` → `pasadhi-core`, `std`-only):** Resource budgeting (Solution Paper v1.1 impact weights: CPU 98% / GPU 42.2%), bounded L3 queues (`sync_channel`), deterministic Worker compute (`prime-range`), and loopback dispatch telemetry.
   - **Tuned Go (`transport/pqc` → `pasadhi-pqc`, `GOGC=50`, stdlib-only):** Coordinator, fresh `TLS 1.3 X25519MLKEM768` mutual TLS, optional per-hop `ML-KEM-768 + HKDF-SHA-256 + AES-256-GCM` envelopes, `.psdi`/`.psdx` vaults (−23.6% queue RAM while keeping lowest 673 ms p95), and Rust compute delegation.
   - **C++20 (`core/cpp` → `pasadhi-kernel`, Clang `-O3`, stdlib-only):** Isolated cache-blocked `f32`/`int8` GEMM with deterministic `self-test` and automatic NumPy fallback.
   - **Python 3.12 + WebView2 (`app/`):** Frameless desktop Work UI, CLI, offline Docker/Ollama VPS, voice/media tools, and verified GitHub updater.
2. **Hybrid Number-System Core (`v1.1.0`)** — Driven by legacy SSE2 & AVX2 benchmarks ([v1.1 White Paper](paper/PASADHI-v1.1-White-Paper.pdf) · [Design Notes](docs/HYBRID-NUMBER-SYSTEM-v1.1.md)):
   - **L3 Scheduler → Fixed-Point Sexagesimal (`i64 × 60^4 = 12,960,000`):** Exact **zero-drift** quota/time splitting across `2, 3, 4, 5, 6, 10, 12, 15, 20, 30, 60` workers, **3.1×–3.6× faster than `f64`** (`4.59 ms` SSE2 / `5.17 ms` AVX2).
   - **L4 Private Recall & Low-RAM Matrix → Balanced Ternary (`Trit`):** Rust **512-trit Bit-Sliced POPCNT** (`128 B/entry`) for RAM-only Thai/English memory recall, plus C++20 **`gemv-trit-lut5`** (1.60 b/wt, **5× less RAM than INT8**, beats INT8 on 2006–2012 SSE2 PCs) and **`gemv-trit-popcnt`** (2.0 b/wt, **119.7 GOPS**, **5.3× faster than AVX2 INT8**, **75× faster than FP32**).
   - **L1/L2/L5 Security & Standard LLMs → Strict Binary:** Preserves full PQC cryptographic compatibility and full quality for `Q4_K_M`/`INT8` models.
3. **Offline Thai LLM VPS & Encrypted Private Chat Memory (`v0.2.25` → `v1.1.0` → `v1.1.5`)** — Hardened `--network none` Docker/Ollama & native Ollama runtimes expanded from 20 baseline entries to **59 PQC-signed local models** (`ai_model_list.csv`), including **8 verified Thai LLM entries** (**OpenThaiGPT**, **Typhoon**, **Pathumma**, **ThaiLLM**, **THaLLE**), per-model CPU/RAM/GPU/TPU fit scoring with green/blue/gray readiness buttons, pinned GitHub catalog sync, and opt-in per-workspace `.psdi` private chat memory (RAM-only pipes, workspace tools disabled).
4. **Deepened v1.x UI Palette** — Refined Royal-Violet (`#492d7c` / `#3b2269`) and higher-contrast ink (`#1b182e`) across Work Desktop (`app/work_ui/work.css`) and Landing Pages (`web/landing.css`).

---

## Version History & Top-Up Highlights (Newest First)

| Version | Branch / Status | Main Changes Added on Top of Previous Release |
|---|---|---|
| **v1.1.5** | `main` · [Latest Release](https://github.com/camponggogo/pasadhi/releases/tag/v1.1.5) | **PQC-Signed 59-Model Local AI Catalog (`ai_model_list.csv`) + Pinned GitHub Catalog Updater + CPU/RAM/GPU/TPU Hardware-Fit Advisor & Color UI + v1.1.4 Hotfixes:** Expanded local open-weight AI catalog to **59 verified models** across Google (Gemma 3/4), Qwen (3/3.5/Coder), OpenAI (`gpt-oss:20b/120b`), DeepSeek (R1/V3.1), Meta (Llama 3.2/3.3/4 Scout & Maverick), Microsoft (Phi-4), Mistral/Devstral/Magistral, NVIDIA Nemotron 3, Z.AI GLM-4.7/5, Cohere Command R/R+, IBM Granite 4, AllenAI OLMo 3, HuggingFace SmolLM2, and **8 Thai LLMs** (cross-referenced against `traictory.com/model-list`, `benchlm.ai`, and `models.dev`); sealed `ai_model_list.csv` inside `PASADHI-PQC-CATALOG-V1` (`AES-256-GCM` + `SHA3-512` + `Ed25519` authority signature + `ML-KEM-768` per-machine cache, blocking external tampering and `:cloud` tag injection); added 1-click pinned GitHub catalog update (`POST /api/vps-models-update`) with redirect blocking and anti-downgrade `catalog_seq`; displays per-model recommended CPU/RAM/GPU VRAM/TPU/Disk against live Share Resource sliders (Light Green **Install**, Light Blue **Activate**, Gray for oversized models); includes fixes for Settings column overlap, real OS/VPS terminal execution, verified Share Resource compute, and Thai PDF extraction. |
| **v1.1.4** | `main` · [Release](https://github.com/camponggogo/pasadhi/releases/tag/v1.1.4) | **Side Window (Docs/Media/Web/CAD/3D) + Polyglot Terminal/Compiler + Mandatory CVE/PDPA/Encryption/Law Default Skills (Admin-Locked) + Encrypted Activity Audit Log + Double-Click Fullscreen + Drag & Drop Multi-File & Inline URL Chat + 7 Themes & Blind Mode + Multi-AI Agent Org & Real-Time Drive Controls:** Split-pane Side Window viewer for images, web, video/audio, PDF, TXT/MD/code, Word, Excel, PowerPoint, and interactive HTML5 Canvas CAD/3D models (`.stl`, `.obj`, `.ply`, `.dxf`, `.step`, `.gltf`); permission-gated Terminal/PowerShell/CMD/Bash & 22-language Compiler runner (`app/work_terminal.py`); 19 Default Skills including 4 mandatory standards (`CVE/CWE`, `PDPA`, `Highest PQC/AES-256-GCM Encryption`, `Law`) lockable/toggleable only by PBKDF2-authenticated Admin in Settings; tamper-evident Encrypted Activity Audit Log (`app/work_audit.py`) with SHA-256 hash chain; instant double-click titlebar fullscreen; drag & drop up to 12 files + 5 inline URLs onto Chat; 7 Themes & Blind Voice/Screen-Reader mode; Multi-AI Agent Bot Org & 6-tier Internal AI Constitution; real-time hardware & peer-migrated drive expand/shrink/cancel/wipe; Offline RAG VectorDB; Internal Browser; `*.pasadhi.local` domains; and offline OCR PDF-to-Markdown. |
| **v1.1.3** | `main` · [Release](https://github.com/camponggogo/pasadhi/releases/tag/v1.1.3) | **Interactive Resource Dashboard + Dockerless AI Model Installer + Direct Chat Model Picker + Cross-OS Multi-Drive & NAS Sharing + Unlimited LAN Nodes + Cross-OS App Icons:** Real-time Dashboard (`GET /api/dashboard`) with interactive SVG radial gauges, live quota sliders, and scrollable HTML5 Canvas graphs for unlimited machines; automatic Dockerless Native Ollama fallback & SHA-256 auto-provisioner (resolves Windows `npipe://` and Linux/macOS `docker.sock` permission denied); direct AI model selection from the Chat mode dropdown with instant auto-activation; multi-drive, external USB, and NAS/UNC/SMB/NFS storage sharing across Windows, Linux, macOS, and Android; real TCP `9443` Coordinator (`LanGroupServer`) with auto-discover/auto-activate; 1-click auto-update & auto-restart; two-way ML-KEM-768 PQC payment binding; and PASADHI app icons across Windows, Linux, macOS, Android APK/Termux, and PWA. |
| **v1.1.2** | `main` · [Release](https://github.com/camponggogo/pasadhi/releases/tag/v1.1.2) | **LAN Group Broadcast (`+ Create Group`) + 12-OS Verified Installer + 4-OS Shortcuts/Startup + Linux UI & GPU 100% Fixes:** One-click Create Group with automatic LAN mDNS (`_pasadhi-group._tcp.local.`) + UDP broadcast discovery & 1-click join (`app/work_groups.py`), 12/12 OS installer verification matrix (`docs/OS-COMPATIBILITY-MATRIX.md`), Linux GTK/Qt auto-detect & `WebViewException` browser fallback + `--system-site-packages`, interactive Desktop shortcut & Startup prompts across Windows/Linux/macOS/Android Termux, `gpu_pct=100` Rust budget fix (`pasadhi-core`), and SignPath Foundation Code Signing Policy + CI workflow. |
| **v1.1.1** | `main` · [Release](https://github.com/camponggogo/pasadhi/releases/tag/v1.1.1) | **All-OS Release + Global Center Credits + Bare-PC Windows Installer:** Buy Credits (Global Center) menu with allowlisted `/api/open-payment` (`campong.co.th/projects/pasadhi/payment`), standalone payment page (`web/payment/`), zero-admin/no-BOM one-line installers (`install-all.ps1` / `install-all.sh` with `-buildvcs=false`), WebView2 browser fallback, Windows PE `VSVersionInfo` metadata, and native builds for Windows, Linux, macOS, and Android. |
| **v1.1.0** | `main` · [Release](https://github.com/camponggogo/pasadhi/releases/tag/v1.1.0) | **Hybrid Number-System Core:** Fixed-Point Sexagesimal (`60^4`) L3 `sexa-split` & budget ticks in Rust, Bit-Sliced 512-trit `POPCNT` RAM-only recall in `work_memory.py`, C++20 `gemv-trit-lut5` (1.6b) & `gemv-trit-popcnt` (2.0b) kernels, and curated [v1.1 White Paper](paper/PASADHI-v1.1-White-Paper.pdf). |
| **v1.0.0** | `main` (major upgrade) | **Polyglot Architecture + Thai LLM Catalog + UI Refresh:** Rust `pasadhi-core`, C++20 `pasadhi-kernel`, tuned Go `GOGC=50` + Rust compute delegation, 5 Thai LLM families (**OpenThaiGPT, Typhoon, Pathumma, ThaiLLM, THaLLE**), deepened v1.0 Royal-Violet UI palette, SemVer `1.x` release pipeline, and [v1.0 White Paper](paper/PASADHI-v1.0-White-Paper.pdf). |
| **v0.2.25** | `main` · [Release](https://github.com/camponggogo/pasadhi/releases/tag/v0.2.25) | **Private Encrypted Chat Memory (VPS) + 7 New Models:** Opt-in per-workspace `.psdi` RAM-only encrypted chat memory (`memory-read`/`memory-write`, `memory_only=True` VPS IPC, tools disabled, Workspace Clear) and expanded VPS catalog (DeepSeek R1, Llama 3.2, Phi-4 Mini, Mistral, `gpt-oss:20b`, OpenThai). |
| **v0.2.24** | `main` · [Release](https://github.com/camponggogo/pasadhi/releases/tag/v0.2.24) | **Worker Groups, Verified Updater, VHDX/PSDI & PQC Envelopes:** PQC group discovery, GitHub digest-verified updates, fixed Windows VHDX disk reservation, `.psdi`/`.psdx` directory snapshots, and optional per-hop `ML-KEM-768 + AES-256-GCM` payload envelopes. |
| **v0.2.21** | `main` · [Release](https://github.com/camponggogo/pasadhi/releases/tag/v0.2.21) | **Unified Work Desktop + Offline VPS + PQC Job Queue:** Frameless responsive Work UI, Share Resource controls, offline Docker/Ollama VPS, and opt-in TLS 1.3 `X25519MLKEM768` Coordinator/Worker prime-sum scheduling. |

---

## White Papers

| Paper | Version | Role in v1.1.x & Research Track | Formats |
|---|---|---|---|
| **PASADHI v1.1: Hybrid Number-System Core** *(Flagship)* | **1.1.0** | Fixed-Point Sexagesimal L3, Bit-Sliced/LUT-5 Trit L4, Binary PQC, Thai LLM VPS | [PDF](paper/PASADHI-v1.1-White-Paper.pdf) · [Markdown](paper/PASADHI-v1.1-White-Paper.md) |
| **PASADHI-v1-0.25B-MatrixFlds3D: Empirical 14-Lang, RSA-2048 Branchmask & 100-Worker Docker Study** *(Research Track, `weights: null`)* | **1.0** | 5-page formal 2-column study: Base-60 `60x60x60 = 3,375 uint64` (`178.7 MiB` L4 target), C++20 `branchmask` RSA-2048/PQC, unbiased 14-lang benchmark (`76.79%` QAT / `83.93%` Float32), 100x3 Docker (`0` drift), & 22-model domain positioning (`5` figures) | [PDF](paper/PASADHI-v1-0.25B-MatrixFlds3D-White-Paper.pdf) · [Markdown](paper/PASADHI-v1-0.25B-MatrixFlds3D-White-Paper.md) · [3D Snapshots Fig 5](paper/figures/matrixflds3d/fig05_model_v1_3d_snapshots.png) |
| PASADHI v1.0: Polyglot Local AI & Compute | 1.0.0 | Retained v1.0 polyglot baseline | [PDF](paper/PASADHI-v1.0-White-Paper.pdf) · [Markdown](paper/PASADHI-v1.0-White-Paper.md) |
| Selecting a Language for PASADHI (Programming Language Benchmark) | 1.0 | Rust core/worker, Go PQC (`GOGC=50`), C++20 kernel, Python UI host | [PDF](paper/PASADHI-Programming-Language-Benchmark-v1.0.pdf) · [Markdown](paper/PASADHI-Programming-Language-Benchmark-v1.0.md) · [Reproduction ZIP](paper/PASADHI-Language-Benchmark-Reproduction-v1.0.zip) |
| PSDI: An Encrypted Directory Snapshot Format | 1.2 | `.psdi` encrypted snapshots & RAM-only private chat memory | [PDF](paper/PSDI-White-Paper-v1.2.pdf) · [Markdown](paper/PSDI-White-Paper-v1.2.md) |
| PASADHI Solution Paper & Full Architecture Paper | 1.1 | L1–L5 Multi-Layer Process, bounded queues, local inner loop, impact pricing | [Solution MD](paper/SOLUTION.md) · [Full Paper MD](paper/SOLUTION_FULL.md) |
| PASADHI Docker Fleet Benchmark | 1.0 | Multi-coordinator/worker GEMM verification | [PDF](output/pdf/PASADHI-docker-fleet-benchmark.pdf) |
| Fireworks Full White Paper | 1.1 | Useful-completion telemetry, explicit p50/p95/error separation | [Markdown](paper/fireworks-v1.1/FULL_WHITE_PAPER_v1.1.md) |

See [docs/HYBRID-NUMBER-SYSTEM-v1.1.md](docs/HYBRID-NUMBER-SYSTEM-v1.1.md) and [docs/ARCHITECTURE-v1.0.md](docs/ARCHITECTURE-v1.0.md) for the full code-to-paper traceability map.

---

## PASADHI Work

- **Work & CLI (Drag & Drop Multi-Files + Inline Web Links)** support dragging & dropping (or pasting) multiple documents, code, Office `.docx/.xlsx/.pptx`, PDFs (OCR), images, audio, and video files directly onto the Chat box, automatically reading inline `http(s)://` / `*.pasadhi.local` URLs via SSRF-safe permission-gated fetching, and executing the entire multi-modal prompt continuously in one turn alongside diff review, voice dictation, and media generation.
- **Side Window Viewer, Polyglot Terminal/Compiler & Double-Click Fullscreen:** Open the split-pane **Side Window** (`◨ Side Window`) alongside Chat to inspect images, web pages, video/audio, PDFs (native + OCR), TXT/MD/code, Word (`.docx`), Excel (`.xlsx`/`.csv`), PowerPoint (`.pptx`), and **interactive 3D/CAD models** (`.stl`, `.obj`, `.ply`, `.dxf`, `.step`, `.gltf`), or run permission-gated **Terminal / PowerShell / Command / Bash & 22-language Compilers** inside the Workspace; double-click the titlebar to expand to fullscreen or restore instantly.
- **Mandatory Default Skills (CVE, PDPA, Highest Encryption, Law) + Admin Override + Encrypted Activity Audit Log:** Ships 19 built-in & host-imported Default Skills with 4 always-active compliance standards (`CVE/CWE`, `PDPA/GDPR`, `ML-KEM-768/AES-256-GCM Encryption`, `Legal/AI Constitution`) that can only be disabled by an authenticated **System Admin** (salted `PBKDF2-HMAC-SHA256` 200,000-iteration passphrase in Settings), while every system activity is recorded in a tamper-evident **Encrypted Activity Audit Log** (`HKDF-SHA-256` + `AES-256-GCM`/CTR-HMAC + ML-KEM-768 binding + SHA-256 hash chain).
- **7 Themes & Accessibility (Visual Impairment + Blind Mode)** lets every user switch instantly between **Light**, **Pearl White**, **Vibrant**, **Dark Mode**, **Gray Scale**, **Black & White (21:1 High Contrast)** for low vision, and **Blind Mode** (automatic Thai/English TTS read-aloud, ARIA live screen-reader announcements, keyboard focus speech, voice command trigger, and full `Alt+1..0`/`Alt+C`/`Alt+M`/`Alt+R`/`Alt+S`/`Alt+H` navigation shortcuts).
- **Share Resource (Real-Time Hardware & Non-Disruptive Drives)** lets you adjust CPU, RAM, VRAM, and Disk caps in real time with instant LAN heartbeat sync, Fixed-Point Sexagesimal (`60^4`) allocation, and safe expand/shrink/cancel/wipe operations on local, USB, and NAS drives (migrating data to LAN peers first, requesting group peer disk expansion approval when needed, and enforcing explicit permanent data loss confirmation).
- **Multi-AI Agent Bot Organization, Independent Floating Octopus Bot Apps & Constitution** builds autonomous AI Bot teams and standalone floating Bot apps outside the main window (`app/work_bot_window.py`, `bot_float.html`): each Bot has an independent profile defaulting to an animated big-eyed, round-bodied cute octopus with 8 independently wiggling multicolor tentacles (6 palettes + custom color pickers, plus custom `.png`/`.gif`/3D `.obj` avatar uploads), wake-word voice activation or Main Program commands, strict reporting isolation (reports ONLY to its Team Lead and User unless explicitly ordered to talk to another Bot), and a 6-tier escalating Internal AI Constitution enforced by ascending authority ranks.
- **Offline RAG VectorDB, Internal Browser, Local Domains & OCR** provides a local SQLite 512-dim knowledge base (`app/work_rag.py`), permission-gated SSRF-safe browsing (`app/work_browser.py`), `*.pasadhi.local` LAN reverse-proxy hosting (`app/work_domains.py`), and offline OCR PDF-to-Markdown (`app/work_ocr.py`).
- **Pasadhi VPS (Offline & PQC-Signed 59-Model Catalog)** verifies `ai_model_list.csv` (`PASADHI-PQC-CATALOG-V1`: `AES-256-GCM` + `SHA3-512` + `Ed25519` + `ML-KEM-768` per-machine cache) across **59 open-weight local models** (including **8 verified Thai LLMs**: **OpenThaiGPT, Typhoon, Pathumma, ThaiLLM, THaLLE** plus frontier Gemma 4, Qwen 3.5, DeepSeek R1/V3.1, Llama 4, GPT-OSS, Mistral/Devstral, NVIDIA Nemotron 3, GLM-5, Command R+), assesses CPU/RAM/GPU/TPU fit against current Share Resource sliders (Light Green Install, Light Blue Activate, Gray when oversized), supports 1-click pinned GitHub catalog updates, and runs network-isolated (`--network none`) chat with opt-in `.psdi` private chat memory recalled via Rust Trit POPCNT in RAM only.
- **Worker List & PQC** displays Coordinators and per-Worker resources, connecting across machines via opt-in TLS 1.3 `X25519MLKEM768` mutual TLS with role-scoped allowlists.

[PASADHI Desktop Guide (Thai)](docs/DESKTOP.th.md) · [Worker, Coordinator & PQC Guide (Thai)](docs/PQC-TRANSPORT.th.md)

### PASADHI Work v1.1.5 live snapshot

Live `v1.1.5` desktop UI capture (`1024 × 780`) showing all 10 sidebar modules (Dashboard, Chat, AI Bots & Constitution, Image & Video, Browser & Domain, RAG VectorDB, Worker List, Buy Credits, Update, Local Settings), quick Theme & Accessibility switcher, direct Chat model selector, Skills counter (`19`), Clipboard/Drag-Drop/Voice toolbar, live Share Resource card, and `v1.1.5` version indicator.

<a href="web/assets/pasadhi-work-v1.1.5-windows.png"><img src="web/assets/pasadhi-work-v1.1.5-windows.png" width="760" alt="PASADHI Work v1.1.5 live desktop UI snapshot, 1024 by 780 pixels"></a>

[Live v1.1.5 Windows snapshot (1024 × 780)](web/assets/pasadhi-work-v1.1.5-windows.png) · [English v1.1.0 desktop preview](web/assets/pasadhi-work-v1.1.0-english-preview.png) · [Mobile preview](web/assets/pasadhi-work-v1.1.0-mobile-english-preview.png) · [Visual Fix Solutions (13 snapshots)](docs/TROUBLESHOOTING.md)

---

## Quick start

### Latest GitHub Release · v1.1.5 (All-OS Automated Builds)

| OS | Download (`v1.1.5` GitHub Release) | Requirements |
|---|---|---|
| Windows | [Work EXE](https://github.com/camponggogo/pasadhi/releases/download/v1.1.5/pasadhi-work.exe) · [CLI EXE](https://github.com/camponggogo/pasadhi/releases/download/v1.1.5/pasadhi-cli.exe) | Run `pasadhi-work.exe` directly (Windows 10/11/Server x64). |
| Linux | [x64 tar.gz](https://github.com/camponggogo/pasadhi/releases/download/v1.1.5/PASADHI-Desktop-1.1.5-linux-x64.tar.gz) · [Source](https://github.com/camponggogo/pasadhi/releases/download/v1.1.5/PASADHI-Desktop-1.1.5-linux-source.tar.gz) | Extract and launch, or run the one-line installer below. |
| macOS | [ARM64 tar.gz](https://github.com/camponggogo/pasadhi/releases/download/v1.1.5/PASADHI-Desktop-1.1.5-macos-arm64.tar.gz) · [Source](https://github.com/camponggogo/pasadhi/releases/download/v1.1.5/PASADHI-Desktop-1.1.5-macos-source.tar.gz) | Extract on Apple Silicon, or run `sh PASADHI.command` for Intel/source. |
| Android | [APK](https://github.com/camponggogo/pasadhi/releases/download/v1.1.5/PASADHI-Work-Android-debug.apk) · [Termux ZIP](https://github.com/camponggogo/pasadhi/releases/download/v1.1.5/PASADHI-1.1.5-android-termux.zip) | Install the APK or unzip the Termux bundle on Android 8.0–15 (ARM64). |
| PQC & Native Core | [Win x64](https://github.com/camponggogo/pasadhi/releases/download/v1.1.5/pasadhi-pqc-windows-amd64.exe) · [Linux x64](https://github.com/camponggogo/pasadhi/releases/download/v1.1.5/pasadhi-pqc-linux-amd64) · [Linux ARM64](https://github.com/camponggogo/pasadhi/releases/download/v1.1.5/pasadhi-pqc-linux-arm64) · [macOS ARM64](https://github.com/camponggogo/pasadhi/releases/download/v1.1.5/pasadhi-pqc-darwin-arm64) · [macOS x64](https://github.com/camponggogo/pasadhi/releases/download/v1.1.5/pasadhi-pqc-darwin-amd64) · [Android ARM64](https://github.com/camponggogo/pasadhi/releases/download/v1.1.5/pasadhi-pqc-android-arm64) | Standalone TLS 1.3 `X25519MLKEM768` binaries (`pasadhi-core` & `pasadhi-kernel` also attached on [v1.1.5 Release](https://github.com/camponggogo/pasadhi/releases/tag/v1.1.5)). |

[All v1.1.5 Release Assets](https://github.com/camponggogo/pasadhi/releases/tag/v1.1.5) · [Previous v1.1.4 Release](https://github.com/camponggogo/pasadhi/releases/tag/v1.1.4) · [Fix Solutions (EN)](docs/TROUBLESHOOTING.md) · [Fix Solutions (Thai)](docs/TROUBLESHOOTING.th.md) · [Community Discussions](https://github.com/camponggogo/pasadhi/discussions)

<!-- PASADHI QUICK START START -->
### Checked-in repository mirrors · v1.1.1

| OS | Download | Requirements |
|---|---|---|
| Windows | [ZIP](web/download/latest/PASADHI-windows.zip) | Extract the ZIP and open `pasadhi-work.exe`. |
| Linux | [Source](web/download/latest/PASADHI-linux.tar.gz) · [tar.gz](web/download/latest/PASADHI-linux-x64.tar.gz) | For source bundles, install Python and dependencies per the desktop guide. |
| macOS | [tar.gz](web/download/latest/PASADHI-macos-arm64.tar.gz) · [Source](web/download/latest/PASADHI-macos.tar.gz) | For source bundles, install Python and dependencies, then run `sh PASADHI.command`. |
| Android | [APK](web/download/latest/PASADHI-android-debug.apk) · [Termux](web/download/latest/PASADHI-android-termux.zip) | For the Termux bundle, install Python and unzip in Termux. See the Android setup guide. |
| PQC | [tar.gz](web/download/latest/PASADHI-PQC.tar.gz) · [ZIP](web/download/latest/PASADHI-PQC.zip) | Choose the binary for your OS and architecture. |

[Desktop setup guide](docs/DESKTOP.th.md) · [SHA-256 checksums](web/download/latest/SHA256SUMS.txt) · [Release manifest](web/download/latest/release.json)
<!-- PASADHI QUICK START END -->

### One-Line Full-Stack Install (SDKs, Compilers & Native Build)

Install the entire **PASADHI v1.1.5** polyglot stack — libraries, SDKs, compilers, native engines, self-tests, PQC-signed 59-model catalog, and ready-to-run GUI/CLI launchers — in a single command ([install-all.ps1](scripts/install-all.ps1) · [install-all.sh](scripts/install-all.sh)):

- **Windows (PowerShell 5.1 / 7+):**
  ```powershell
  # Standard full-stack install (Git, Python 3.12, Rust, C++20 LLVM-MinGW, Go >= 1.25 + build & test)
  irm https://raw.githubusercontent.com/camponggogo/pasadhi/main/scripts/install-all.ps1 | iex

  # Full-stack + Docker Desktop (Offline AI VPS) + auto-launch PASADHI Work
  $env:PASADHI_WITH_DOCKER='1'; $env:PASADHI_LAUNCH='1'; irm https://raw.githubusercontent.com/camponggogo/pasadhi/main/scripts/install-all.ps1 | iex
  ```
- **Linux (Ubuntu/Debian/Fedora/Arch/CachyOS/openSUSE/Alpine) & macOS:**
  ```bash
  # Standard full-stack install (Git, Python 3.11+, GTK/Qt or browser UI, C++20, Rust, Go >= 1.25 + build & test)
  curl -fsSL https://raw.githubusercontent.com/camponggogo/pasadhi/main/scripts/install-all.sh | bash

  # Full-stack + Docker (Offline AI VPS) + auto-launch PASADHI Work
  curl -fsSL https://raw.githubusercontent.com/camponggogo/pasadhi/main/scripts/install-all.sh | PASADHI_WITH_DOCKER=1 PASADHI_LAUNCH=1 bash
  ```
- **Quick Update & Launch (Already Installed):**
  ```bash
  # Linux / macOS: pull latest fixes and launch PASADHI Work (auto GTK/Qt window or seamless browser fallback)
  git -C "$HOME/pasadhi" fetch --depth 1 origin main && git -C "$HOME/pasadhi" checkout FETCH_HEAD && "$HOME/pasadhi/start-pasadhi.sh"

  # Linux / macOS: launch directly in your system web browser (no GTK/Qt desktop window required)
  "$HOME/pasadhi/start-pasadhi.sh" --browser
  ```
  ```powershell
  # Windows (PowerShell): pull latest fixes and launch PASADHI Work
  git -C "$env:USERPROFILE\pasadhi" fetch --depth 1 origin main; git -C "$env:USERPROFILE\pasadhi" checkout FETCH_HEAD; & "$env:USERPROFILE\pasadhi\start-pasadhi.cmd"
  ```
- **Optional environment overrides & inspect-before-run:**
  - `PASADHI_DIR` (default `~/pasadhi`), `PASADHI_REF` (default `main`), `PASADHI_WITH_DOCKER=1`, `PASADHI_LAUNCH=1`, `PASADHI_DESKTOP_SHORTCUT=ask|1|0`, `PASADHI_STARTUP=ask|1|0`.
  - To inspect before executing: download first with `curl -fsSLO https://raw.githubusercontent.com/camponggogo/pasadhi/main/scripts/install-all.sh` (or `irm ... -OutFile install-all.ps1`), review the script, then run it locally.

**What the one-line installer sets up automatically:**
1. **SDKs & Compilers:** Git, Python 3.12+, Go `>= 1.25`, Rust (`rustup --profile minimal`), and a C++20 compiler — on Windows it uses **LLVM-MinGW UCRT** (`clang++` + `lld`), saving **5–6 GB** compared to Visual Studio Build Tools; on Linux it also installs `g++` and GTK3/WebKit2.
2. **Sparse Source Clone (`--depth 1 --filter=blob:none --sparse`):** Skips ~1.3 GB of historical release archives under `web/download/`, downloading **< 25 MB** of source code.
3. **Isolated Python `.venv`:** Installs pinned runtime dependencies (`psutil==7.2.2`, `zeroconf==0.153.0`, `pywebview==6.2.1`, `pystray==0.19.5`, plus `PyGObject`/`pycairo` on Linux).
4. **Native Polyglot Build & Verification:** Compiles and runs unit/self-tests for Rust `pasadhi-core` (Sexagesimal `60^4` + 512-trit POPCNT), C++20 `pasadhi-kernel` (`f32`/`int8` + `Trit` LUT-5/POPCNT), and Go `pasadhi-pqc` (`TLS 1.3 X25519MLKEM768` + `.psdi`, `GOGC=50`).
5. **Ready-to-Run Launchers:** Generates `start-pasadhi.cmd` / `start-pasadhi.sh` (GUI) and `start-pasadhi-cli.cmd` / `start-pasadhi-cli.sh` (CLI) that work regardless of install folder name.
6. **Optional Desktop Shortcut & Startup (All 4 Platforms):** Prompts before creating a Desktop/Home Screen shortcut and OS Startup entry — **Windows** (`Desktop\PASADHI Work.lnk` + `Startup\PASADHI Work.lnk`), **Linux** (`Desktop/pasadhi-work.desktop` + App Menu + `~/.config/autostart/pasadhi-work.desktop`), **macOS** (`Desktop/PASADHI Work.command` + `~/Library/LaunchAgents/co.th.campong.pasadhi.work.plist`), and **Android Termux** (`~/.shortcuts/PASADHI Work` for Termux:Widget + `~/.termux/boot/start-pasadhi.sh` for Termux:Boot, also bundled as `setup-android-shortcuts.sh`).

#### Resource Preparation Guide

| Usage Tier | Network Download | Free Disk Space to Prepare | RAM (Min / Recommended) | CPU |
|---|---:|---:|---:|---|
| **1. Pre-built Desktop ZIP** *(runtime only, no compilers)* | ~25–30 MB | **~150 MB** | 512 MB / 2 GB | x86_64 (SSE2+) or ARM64, 2+ cores |
| **2. Full-Stack One-Line Install** *(all SDKs + compilers + native build)* | ~0.7–1.1 GB | **4 – 5 GB** | **4 GB** min / **8 GB** rec. *(Rust LTO link peaks ~1–2 GB; runtime uses ~100–300 MB)* | 2+ cores (~1–3 min build on modern CPUs, ~4–8 min on older dual-core PCs) |
| **3. + Offline AI VPS (Light 270M–1.7B models)** *(`gemma3:270m`, `qwen3:0.6b`, `gemma3:1b`)* | +2.5–3.5 GB *(Docker + Ollama image + model)* | **12 – 15 GB** | **4 – 8 GB** | 2–4+ cores |
| **4. + Offline AI VPS (Thai & Global 4B–8B models)** *(OpenThaiGPT 7B, Typhoon 4B/8B, Pathumma 7B–8B, ThaiLLM 8B, THaLLE 7B)* | +5–10 GB *(~2.0–5.2 GB per model)* | **25 – 35 GB** *(room for 2–3 models)* | **8 GB** (3B–4B) / **16 GB** (7B–8B `Q4_K_M`) | 4+ cores (AVX2 recommended) |
| **5. + Heavy Model (`gpt-oss:20b`)** | +16 GB | **40 – 50 GB** | **16 – 32 GB** | 6–8+ cores (or GPU VRAM >= 16 GB) |

- **Optional Android APK build (`android/`):** Prepare an extra **+3 – 4 GB** disk space for JDK 17 (Temurin), Gradle 8.9, and Android SDK API 35.

#### Verified OS & Version Compatibility (12/12 CI-Verified)

Tested end-to-end across bare Docker containers, macOS, and Windows ([full matrix & bug-fix report](docs/OS-COMPATIBILITY-MATRIX.md) · [CI Run `47641227668`](https://github.com/camponggogo/pasadhi/actions/runs/47641227668) · local runner `python scripts/test_install_matrix.py`):

| OS Family | Verified Versions | Status | Notes |
|---|---|---|---|
| **Windows** | Windows 10 / 11 / Server (`PowerShell 5.1` & `PowerShell 7+`) | **Pass** | Bare-PC / zero-admin; Python 3.11–3.14+; auto `gnullvm`/`msvc`/`gnu`; WebView2 browser fallback |
| **macOS** | macOS 15 Sequoia (Apple Silicon ARM64; Intel x64 via source) | **Pass** | Native `.app` bundle or `install-all.sh` |
| **Ubuntu / Debian** | Ubuntu `24.04 LTS`, `22.04 LTS` · Debian `13 Trixie`, `12 Bookworm` | **Pass** | Debian 11 Bullseye (EOL Aug 2026 / Python 3.9) is unsupported |
| **Arch Family** | Arch Linux, CachyOS, Manjaro, EndeavourOS (`archlinux:latest`) | **Pass** | Installs only missing core tools (no full-OS `pacman -Syu`); optional GTK/WebKit |
| **Fedora / RHEL** | Fedora `41` · Rocky Linux `9` (RHEL 9 / AlmaLinux 9) | **Pass** | `dnf` + `curl-minimal` safe |
| **openSUSE / Alpine** | openSUSE Leap `15.6` · Alpine `3.21` (musl libc) | **Pass** | Leap auto-installs `gcc13-c++` & `python311`; Alpine uses musl `apk` toolchains |
| **Android** | Android 8.0–15 (API 26–35, ARM64) | **Pass** | Native WebView APK + Termux backend with ARM64 Go PQC |

```bash
# Manual build & test of native Hybrid Number-System engines (v1.1.0)
cargo test --manifest-path core/rust/Cargo.toml && cargo build --release --manifest-path core/rust/Cargo.toml
clang++ -O3 -std=c++20 -o core/cpp/pasadhi-kernel core/cpp/pasadhi_kernel.cpp && ./core/cpp/pasadhi-kernel self-test
(cd transport/pqc && go test -count=1 ./...)

# Run Python benchmarks or local Work service
python bench/run.py --quick
python app/service.py --port 8765   # open 127.0.0.1:8765
```

## Layout

```
core/rust/     Rust std-only core: Fixed-Point Sexagesimal (60^4) L3, Bit-Sliced Trit POPCNT recall, queue, compute
core/cpp/      C++20 stdlib-only L4 kernels: blocked f32/int8 GEMM + Trit LUT-5 (1.6b) & POPCNT (2.0b)
transport/pqc/ Go (GOGC=50) stdlib-only Coordinator, TLS 1.3 X25519MLKEM768, PQC envelopes, .psdi vaults
app/           Python Work Desktop/CLI, core_runtime bridge, offline Thai LLM VPS, private chat memory, updater
core/          Python matrix/layer/fleet models wired to native C++20 kernel with NumPy fallback
bench/         Benchmark harness producing measured reports in docs/
commercial/    pricing.py, token_model.py
docs/          Architecture maps, Hybrid Number-System notes, Thai & English reports
paper/         Curated v1.1, v1.0, & MatrixFlds3D White Papers, Language Benchmark, PSDI v1.2, Solution/Full, Fireworks v1.1
pasadhi_model/ First-party Base-60 MatrixFlds3D (C++20 + Python) kernel prototypes, 14-lang & 100-worker Docker benchmarks (`weights: null`)
web/           Landing pages, downloads, isometric scenes, pitch presentation
```

---

## Downloads

The latest row follows the highest published stable archive. A dash means the
archive for that platform is unavailable. Worker downloads are historical Worker
packages. Android Termux and Android APK are listed by their package type.

<!-- PASADHI DOWNLOADS START -->
| Version | Windows | Linux | macOS | Android | PQC | Source | SHA-256 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Latest · v1.1.1 | [ZIP](web/download/latest/PASADHI-windows.zip) | [Source](web/download/latest/PASADHI-linux.tar.gz) · [tar.gz](web/download/latest/PASADHI-linux-x64.tar.gz) | [tar.gz](web/download/latest/PASADHI-macos-arm64.tar.gz) · [Source](web/download/latest/PASADHI-macos.tar.gz) | [APK](web/download/latest/PASADHI-android-debug.apk) · [Termux](web/download/latest/PASADHI-android-termux.zip) | [tar.gz](web/download/latest/PASADHI-PQC.tar.gz) · [ZIP](web/download/latest/PASADHI-PQC.zip) | — | [SHA-256](web/download/latest/SHA256SUMS.txt) |
| v1.1.1 | [ZIP](web/download/v1.1.1/PASADHI-1.1.1-windows-x64.zip) | [Source](web/download/v1.1.1/PASADHI-Desktop-1.1.1-linux-source.tar.gz) · [tar.gz](web/download/v1.1.1/PASADHI-Desktop-1.1.1-linux-x64.tar.gz) | [tar.gz](web/download/v1.1.1/PASADHI-Desktop-1.1.1-macos-arm64.tar.gz) · [Source](web/download/v1.1.1/PASADHI-Desktop-1.1.1-macos-source.tar.gz) | [APK](web/download/v1.1.1/PASADHI-1.1.1-android-debug.apk) · [Termux](web/download/v1.1.1/PASADHI-1.1.1-android-termux.zip) | [tar.gz](web/download/v1.1.1/PASADHI-1.1.1-PQC.tar.gz) · [ZIP](web/download/v1.1.1/PASADHI-1.1.1-PQC.zip) | — | [SHA-256](web/download/v1.1.1/SHA256SUMS.txt) |
| v1.1.0 | [ZIP](web/download/v1.1.0/PASADHI-1.1.0-windows-x64.zip) | [Source](web/download/v1.1.0/PASADHI-Desktop-1.1.0-linux-source.tar.gz) | [Source](web/download/v1.1.0/PASADHI-Desktop-1.1.0-macos-source.tar.gz) | [Termux](web/download/v1.1.0/PASADHI-1.1.0-android-termux.zip) | [tar.gz](web/download/v1.1.0/PASADHI-1.1.0-PQC.tar.gz) · [ZIP](web/download/v1.1.0/PASADHI-1.1.0-PQC.zip) | — | [SHA-256](web/download/v1.1.0/SHA256SUMS.txt) |
| v0.2.25 | [ZIP](web/download/v0.2.25/PASADHI-0.2.25-windows-x64.zip) | [Source](web/download/v0.2.25/PASADHI-Desktop-0.2.25-linux-source.tar.gz) | [Source](web/download/v0.2.25/PASADHI-Desktop-0.2.25-macos-source.tar.gz) | [Termux](web/download/v0.2.25/PASADHI-0.2.25-android-termux.zip) | [tar.gz](web/download/v0.2.25/PASADHI-0.2.25-PQC.tar.gz) · [ZIP](web/download/v0.2.25/PASADHI-0.2.25-PQC.zip) | — | [SHA-256](web/download/v0.2.25/SHA256SUMS.txt) |
| v0.2.24 | [ZIP](web/download/v0.2.24/PASADHI-0.2.24-windows-x64.zip) | [Source](web/download/v0.2.24/PASADHI-Desktop-0.2.24-linux-source.tar.gz) | [Source](web/download/v0.2.24/PASADHI-Desktop-0.2.24-macos-source.tar.gz) | [Termux](web/download/v0.2.24/PASADHI-0.2.24-android-termux.zip) | [tar.gz](web/download/v0.2.24/PASADHI-0.2.24-PQC.tar.gz) · [ZIP](web/download/v0.2.24/PASADHI-0.2.24-PQC.zip) | — | [SHA-256](web/download/v0.2.24/SHA256SUMS.txt) |
| v0.2.21 | [ZIP](web/download/v0.2.21/PASADHI-0.2.21-windows-x64.zip) | [Source](web/download/v0.2.21/PASADHI-Desktop-0.2.21-linux-source.tar.gz) | [Source](web/download/v0.2.21/PASADHI-Desktop-0.2.21-macos-source.tar.gz) | [Termux](web/download/v0.2.21/PASADHI-0.2.21-android-termux.zip) | [tar.gz](web/download/v0.2.21/PASADHI-0.2.21-PQC.tar.gz) · [ZIP](web/download/v0.2.21/PASADHI-0.2.21-PQC.zip) | — | [SHA-256](web/download/v0.2.21/SHA256SUMS.txt) |
| v0.2.20 | [ZIP](web/download/v0.2.20/PASADHI-0.2.20-windows-x64.zip) | [Source](web/download/v0.2.20/PASADHI-Desktop-0.2.20-linux-source.tar.gz) | [Source](web/download/v0.2.20/PASADHI-Desktop-0.2.20-macos-source.tar.gz) | [Termux](web/download/v0.2.20/PASADHI-0.2.20-android-termux.zip) | — | — | [SHA-256](web/download/v0.2.20/SHA256SUMS.txt) |
| v0.2.19 | [ZIP](web/download/v0.2.19/PASADHI-0.2.19-windows-x64.zip) | [Source](web/download/v0.2.19/PASADHI-Desktop-0.2.19-linux-source.tar.gz) · [tar.gz](web/download/v0.2.19/PASADHI-Desktop-0.2.19-linux-x64.tar.gz) | [Source](web/download/v0.2.19/PASADHI-Desktop-0.2.19-macos-source.tar.gz) | [Termux](web/download/v0.2.19/PASADHI-0.2.19-android-termux.zip) | — | — | [SHA-256](web/download/v0.2.19/SHA256SUMS.txt) |
| v0.2.18 | [ZIP](web/download/v0.2.18/PASADHI-0.2.18-windows-x64.zip) | [Source](web/download/v0.2.18/PASADHI-Desktop-0.2.18-linux-source.tar.gz) | [Source](web/download/v0.2.18/PASADHI-Desktop-0.2.18-macos-source.tar.gz) | [Termux](web/download/v0.2.18/PASADHI-0.2.18-android-termux.zip) | — | — | [SHA-256](web/download/v0.2.18/SHA256SUMS.txt) |
| v0.2.17 | [ZIP](web/download/v0.2.17/PASADHI-0.2.17-windows-x64.zip) | [Source](web/download/v0.2.17/PASADHI-Desktop-0.2.17-linux-source.tar.gz) | [Source](web/download/v0.2.17/PASADHI-Desktop-0.2.17-macos-source.tar.gz) | [Termux](web/download/v0.2.17/PASADHI-0.2.17-android-termux.zip) | — | — | [SHA-256](web/download/v0.2.17/SHA256SUMS.txt) |
| v0.2.16 | [ZIP](web/download/v0.2.16/PASADHI-0.2.16-windows-x64.zip) | [Source](web/download/v0.2.16/PASADHI-Desktop-0.2.16-linux-source.tar.gz) | [Source](web/download/v0.2.16/PASADHI-Desktop-0.2.16-macos-source.tar.gz) | [Termux](web/download/v0.2.16/PASADHI-0.2.16-android-termux.zip) | — | — | [SHA-256](web/download/v0.2.16/SHA256SUMS.txt) |
| v0.2.15 | [ZIP](web/download/v0.2.15/PASADHI-0.2.15-windows-x64.zip) | [Source](web/download/v0.2.15/PASADHI-Desktop-0.2.15-linux-source.tar.gz) | [Source](web/download/v0.2.15/PASADHI-Desktop-0.2.15-macos-source.tar.gz) | [Termux](web/download/v0.2.15/PASADHI-0.2.15-android-termux.zip) | — | — | [SHA-256](web/download/v0.2.15/SHA256SUMS.txt) |
| v0.2.14 | [ZIP](web/download/v0.2.14/PASADHI-0.2.14-windows-x64.zip) | [Source](web/download/v0.2.14/PASADHI-Desktop-0.2.14-linux-source.tar.gz) | [Source](web/download/v0.2.14/PASADHI-Desktop-0.2.14-macos-source.tar.gz) | [Termux](web/download/v0.2.14/PASADHI-0.2.14-android-termux.zip) | — | — | [SHA-256](web/download/v0.2.14/SHA256SUMS.txt) |
| v0.2.13 | [ZIP](web/download/v0.2.13/PASADHI-0.2.13-windows-x64.zip) | — | — | — | — | — | [SHA-256](web/download/v0.2.13/SHA256SUMS.txt) |
| v0.2.12 | [ZIP](web/download/v0.2.12/PASADHI-0.2.12-windows-x64.zip) · [Worker ZIP](web/download/v0.2.12/PASADHI-Worker-0.2.12-windows-x64.zip) | [Source](web/download/v0.2.12/PASADHI-Desktop-0.2.12-linux-source.tar.gz) · [Worker ZIP](web/download/v0.2.12/PASADHI-Worker-0.2.12-linux.zip) | [Source](web/download/v0.2.12/PASADHI-Desktop-0.2.12-macos-source.tar.gz) · [Worker ZIP](web/download/v0.2.12/PASADHI-Worker-0.2.12-macos.zip) | [Termux](web/download/v0.2.12/PASADHI-0.2.12-android-termux.zip) · [Worker Termux](web/download/v0.2.12/PASADHI-Worker-0.2.12-android-termux.zip) | — | — | [SHA-256](web/download/v0.2.12/SHA256SUMS.txt) |
| v0.2.11 | [Worker ZIP](web/download/v0.2.11/PASADHI-Worker-0.2.11-windows-x64.zip) | [Worker ZIP](web/download/v0.2.11/PASADHI-Worker-0.2.11-linux.zip) | [Worker ZIP](web/download/v0.2.11/PASADHI-Worker-0.2.11-macos.zip) | [Worker Termux](web/download/v0.2.11/PASADHI-Worker-0.2.11-android-termux.zip) | — | — | [SHA-256](web/download/v0.2.11/SHA256SUMS.txt) |
| v0.2.10 | [Worker ZIP](web/download/v0.2.10/PASADHI-Worker-0.2.10-windows-x64.zip) | [Worker ZIP](web/download/v0.2.10/PASADHI-Worker-0.2.10-linux.zip) | [Worker ZIP](web/download/v0.2.10/PASADHI-Worker-0.2.10-macos.zip) | [Worker Termux](web/download/v0.2.10/PASADHI-Worker-0.2.10-android-termux.zip) | — | — | [SHA-256](web/download/v0.2.10/SHA256SUMS.txt) |
| v0.2.9 | [Worker ZIP](web/download/v0.2.9/PASADHI-Worker-0.2.9-windows-x64.zip) | [Worker ZIP](web/download/v0.2.9/PASADHI-Worker-0.2.9-linux.zip) | [Worker ZIP](web/download/v0.2.9/PASADHI-Worker-0.2.9-macos.zip) | [Worker Termux](web/download/v0.2.9/PASADHI-Worker-0.2.9-android-termux.zip) | — | — | [SHA-256](web/download/v0.2.9/SHA256SUMS.txt) |
| v0.2.8 | [Worker ZIP](web/download/v0.2.8/PASADHI-Worker-0.2.8-windows-x64.zip) | [Worker ZIP](web/download/v0.2.8/PASADHI-Worker-0.2.8-linux.zip) | [Worker ZIP](web/download/v0.2.8/PASADHI-Worker-0.2.8-macos.zip) | [Worker Termux](web/download/v0.2.8/PASADHI-Worker-0.2.8-android-termux.zip) | — | — | [SHA-256](web/download/v0.2.8/SHA256SUMS.txt) |
| v0.2.7 | [Worker ZIP](web/download/v0.2.7/PASADHI-Worker-0.2.7-windows-x64.zip) | [Worker ZIP](web/download/v0.2.7/PASADHI-Worker-0.2.7-linux.zip) | [Worker ZIP](web/download/v0.2.7/PASADHI-Worker-0.2.7-macos.zip) | [Worker Termux](web/download/v0.2.7/PASADHI-Worker-0.2.7-android-termux.zip) | — | — | [SHA-256](web/download/v0.2.7/SHA256SUMS.txt) |
| v0.2.6 | [Worker ZIP](web/download/v0.2.6/PASADHI-Worker-0.2.6-windows-x64.zip) | [Worker ZIP](web/download/v0.2.6/PASADHI-Worker-0.2.6-linux.zip) | [Worker ZIP](web/download/v0.2.6/PASADHI-Worker-0.2.6-macos.zip) | [Worker Termux](web/download/v0.2.6/PASADHI-Worker-0.2.6-android-termux.zip) | — | — | [SHA-256](web/download/v0.2.6/SHA256SUMS.txt) |
| v0.2.5 | [Worker ZIP](web/download/v0.2.5/PASADHI-Worker-0.2.5-windows-x64.zip) | [Worker ZIP](web/download/v0.2.5/PASADHI-Worker-0.2.5-linux.zip) | [Worker ZIP](web/download/v0.2.5/PASADHI-Worker-0.2.5-macos.zip) | [Worker Termux](web/download/v0.2.5/PASADHI-Worker-0.2.5-android-termux.zip) | — | — | [SHA-256](web/download/v0.2.5/SHA256SUMS.txt) |
| v0.2.4 | [Worker ZIP](web/download/v0.2.4/PASADHI-Worker-0.2.4-windows-x64.zip) | — | — | — | — | — | [SHA-256](web/download/v0.2.4/SHA256SUMS.txt) |
| v0.2.3 | [ZIP](web/download/v0.2.3/PASADHI-0.2.3-windows-x64.zip) | [Source](web/download/v0.2.3/PASADHI-Desktop-0.2.3-linux-source.tar.gz) · [tar.gz](web/download/v0.2.3/PASADHI-Desktop-0.2.3-linux-x64.tar.gz) | [Source](web/download/v0.2.3/PASADHI-Desktop-0.2.3-macos-source.tar.gz) | [Termux](web/download/v0.2.3/PASADHI-0.2.3-android-termux.zip) | — | — | [SHA-256](web/download/v0.2.3/SHA256SUMS.txt) |
| v0.2.2 | [EXE](web/download/v0.2.2/PASADHI-Desktop-0.2.2.exe) | [Source](web/download/v0.2.2/PASADHI-Desktop-0.2.2-linux-source.tar.gz) · [tar.gz](web/download/v0.2.2/PASADHI-Desktop-0.2.2-linux-x64.tar.gz) | [Source](web/download/v0.2.2/PASADHI-Desktop-0.2.2-macos-source.tar.gz) | [Termux](web/download/v0.2.2/PASADHI-0.2.2-android-termux.zip) | — | — | [SHA-256](web/download/v0.2.2/SHA256SUMS.txt) |
| v0.2.1 | [EXE](web/download/v0.2.1/PASADHI-Desktop-0.2.1.exe) | [Source](web/download/v0.2.1/PASADHI-Desktop-0.2.1-linux-source.tar.gz) · [tar.gz](web/download/v0.2.1/PASADHI-Desktop-0.2.1-linux-x64.tar.gz) | [Source](web/download/v0.2.1/PASADHI-Desktop-0.2.1-macos-source.tar.gz) | [Termux](web/download/v0.2.1/PASADHI-0.2.1-android-termux.zip) | — | — | [SHA-256](web/download/v0.2.1/SHA256SUMS.txt) |
| v0.2.0 | [EXE](web/download/v0.2.0/PASADHI-Desktop-0.2.0.exe) | — | — | — | — | — | [SHA-256](web/download/v0.2.0/SHA256SUMS.txt) |
<!-- PASADHI DOWNLOADS END -->

[Download landing page](web/index.html) · [Latest manifest](web/download/latest/release.json) ·
[v0.1.0 archive](web/download/v0.1.0/release.json) · [v0.1.1 archive](web/download/v0.1.1/release.json)

After building a release, run `python scripts/prepare_website_release.py --verify`
to preserve the versioned files and refresh the latest aliases, both download
tables, manifests and checksums. To register a separate build directory, pass
`--artifacts PATH`. Use `--check` to validate the published files without writing.
Use the [desktop build guide](docs/DESKTOP.th.md) for builds.

The website and White Papers use bundled open-source fonts; see [font licenses](web/fonts/README.md).

---

## Project Story: From idle machines to evidence

An office closes for the evening, but its computers remain. PASADHI starts with a
question: can those existing machines become a useful shared compute pool? The
prototype connects a matrix kernel, a scheduler and an application gateway so
that the idea can be tested one layer at a time.

The first step was local compute. The Docker fleet harness exercises 50/100
containers with multiple coordinators and worker processes on one host. It checks
GEMM results and measures latency and throughput. That establishes a repeatable
container experiment; physical multi-machine scaling still needs a separate trial.

The next step was useful AI work: cleaning noisy Thai and English office notes.
The app can route to a local Meta model or an explicitly approved cloud backend.
Its Fireworks evaluation now asks a harder question: how many requests produce
usable, nonempty text when the load increases?

### What the latest evidence says

The **Fireworks Full White Paper v1.1** (28 October 2026) adds nine serverless
exports with 22 phases and 11,101 logical requests. Together with the historical
cohort, the audited corpus contains **11,221 unique requests**. The added cohort
records **9,007 nonempty outputs and 2,094 errors**: 1,841 HTTP 429 errors and 253
empty or unsupported responses.

At the requested label of 500, MiniMax and GPT-OSS each returned 500/500 nonempty
outputs. At 1,000, they returned 674/1,000 and 636/1,000 respectively. More submitted
work can therefore raise throughput while rejection grows. We report successful
outputs per second alongside errors and latency, rather than treating attempted
requests as useful capacity. Nonempty text is a transport/application result;
it is not a task-quality score.

These are individual observations under different model, output-budget and account
conditions. Client labels do not prove physical node counts or simultaneous network
connections. Every added request contains only 848 characters, so this update does
not establish long-context support. It also contains no fine-tuning outcome.

The next development step follows the evidence: capture actual HTTP status and
provider request IDs, retain finish reasons and retry-level timing, recover the
exact load driver, then repeat a controlled study with latency/error targets and a
labelled Thai/English quality set. A physical fleet trial remains a separate gate.

### Versioned research trail

Application releases and research white papers advance on explicit versioned trails, retaining earlier baselines for reproducibility. See the full [White Papers](#white-papers) table above and [docs/RESEARCH-RELEASES.md](docs/RESEARCH-RELEASES.md).

| Document series | Latest version | Evidence scope | Read |
|---|---|---|---|
| **PASADHI Platform White Paper** | **v1.1.0** | Hybrid Number-System Core (Sexagesimal `60^4` L3, Trit POPCNT/LUT-5 L4, Binary PQC, Thai LLM VPS) | [PDF](paper/PASADHI-v1.1-White-Paper.pdf) · [Markdown](paper/PASADHI-v1.1-White-Paper.md) |
| **Programming Language Benchmark** | **v1.0** | 6-language Windows orchestration + `GOGC=50` queue memory benchmark | [PDF](paper/PASADHI-Programming-Language-Benchmark-v1.0.pdf) · [Markdown](paper/PASADHI-Programming-Language-Benchmark-v1.0.md) · [ZIP](paper/PASADHI-Language-Benchmark-Reproduction-v1.0.zip) |
| **PSDI Encrypted Format** | **v1.2** | `.psdi` (`ML-KEM-768 + HKDF-SHA-256 + AES-256-GCM`) snapshots & RAM-only memory vault | [PDF](paper/PSDI-White-Paper-v1.2.pdf) · [Markdown](paper/PSDI-White-Paper-v1.2.md) |
| **Fireworks Serverless Audit** | **v1.1** | 37 run/phase IDs, 11,221 unique requests; 11 pages, 12 figures, 12 tables (v1.0 baseline retained) | [PDF](output/pdf/PASADHI-Fireworks-Full-White-Paper-v1.1.pdf) · [Markdown](paper/fireworks-v1.1/FULL_WHITE_PAPER_v1.1.md) |

### A day in the pool (`v1.1.5`)

Starting from the first multi-worker loopback queue introduced in `v0.2.21` and upgraded through `v1.0.0` → `v1.1.0` → `v1.1.4` → **`v1.1.5`**, teams can connect unlimited LAN machines, adjust CPU/RAM/VRAM/Disk quotas in real time (with instant hardware-fit evaluation across 59 PQC-signed local models, plus safe drive expand/shrink/cancel/wipe), orchestrate Multi-AI Agent Bot teams under a 6-tier Internal AI Constitution, query a local offline RAG VectorDB, host `*.pasadhi.local` LAN services, and submit work to a Coordinator over fresh **TLS 1.3 `X25519MLKEM768`** with optional per-hop **ML-KEM-768 + AES-256-GCM** envelopes.

- **Compute delegation:** The tuned Go Coordinator (`GOGC=50`) schedules jobs across opted-in Workers while respecting per-machine pause/quota toggles; Workers can delegate prime-range compute directly to the **Rust `pasadhi-core` v1.1.0** engine (`sum_primes(2..10,000) = 5,736,396`, zero-drift Sexagesimal splitting across up to 60 workers).
- **Native L4 kernels:** Local matrix jobs run on **C++20 `pasadhi-kernel` v1.1.0** supporting cache-blocked `f32`/`int8` GEMM plus **Trit `LUT-5`** (5× less RAM for legacy SSE2 PCs) and **Trit `POPCNT`** (119.7 GOPS on AVX2).
- **Offline Thai & global AI chat:** Work verifies the PQC-signed 59-model catalog (`ai_model_list.csv`), highlights runnable models based on active Share Resource sliders (Light Green Install / Light Blue Activate / Gray oversized), installs inside a `--network none` Docker/Ollama or native Ollama runtime (including **OpenThaiGPT, Typhoon, Pathumma, ThaiLLM, and THaLLE** plus frontier open-weight LLMs), and optionally remembers up to 32 exchanges per workspace in an encrypted `.psdi` vault searched via **Rust 512-trit POPCNT** over RAM-only pipes with workspace file tools disabled.

The research brings that scenario down to testable questions. Does the compute
kernel return the right result? Does adding workers improve completion time?
Does a model return text, and does that text preserve a Thai deadline or a purchase
amount? Each question needs its own evidence. The current experiments establish
parts of the path and expose the next bottlenecks: overload rejection, incomplete
observability and the need for task-level quality evaluation.

That is the development story behind PASADHI: start with equipment people already
own, measure what it can do, and let observed failures determine the next build.

## Docker fleet research

The supplied Docker experiment exercises 50/100 fleet containers with multiple
coordinators and worker processes on one host. It measures GEMM correctness,
latency and throughput. These results describe a container fleet on one machine,
separate from the serverless model evaluation above.

[Docker fleet benchmark PDF](output/pdf/PASADHI-docker-fleet-benchmark.pdf).

![The full system: devices feed the pool, the gateway holds policy, storage keeps the blocks](web/anatomy/pasadhi-system-fig.png)

*The whole system in one isometric view. Red tags are measured shares: 30 % of a machine is the usual
contribution, 88.7 % of prefixes hit the cache, 96.5 % of response time at C=50 is queueing, and the impact
weights are 98 % CPU / 42 % GPU.*

![Install in four moves: unpack, probe and set the five shares, autostart, join the pool](web/anatomy/pasadhi-install-fig.png)

*Installation in four moves — the same four on Windows, Linux, macOS and Android.*

## Why

Cloud GPUs are rented by the hour. Offices already own machines that idle for sixteen hours a day. SUAY proved
the control-plane half of that idea: a token gateway, a node plane, prefix caching, expert routing. PASADHI takes
the half that matters for compute: **the kernel, the pipeline and the scheduler** — and it is not only for LLMs.

## The three ideas

1. **Matrix processor first.** Everything is a matrix operation: dense GEMM, quantised GEMM, block-sparse,
   FFT-as-GEMM, convolution-as-GEMM. One optimised path, many workloads.
2. **Multi-Layer Process.** Work is split into layers (L1 transport, L2 policy, L3 scheduler, L4 kernel,
   L5 storage). Each layer is a process group with its own queue, so a slow layer degrades gracefully instead
   of stalling the machine.
3. **Old hardware is the target, not the excuse.** Haswell-era AVX2, 2–8 GB of usable RAM per box, SATA disks.
   The design budgets for it: int8 before fp32, blocking before threads, streaming before caching.

## Pitch presentation

[Web presentation](https://campong.co.th/projects/pasadhi/pitch/) · [PowerPoint](web/download/PASADHI-pitch-2026.pptx) · [Funding assumptions](web/pitch/funding-plan.md) · [Landing page](https://campong.co.th/projects/pasadhi/).

14 investor slides plus 10 research and financial appendix slides. Proposed $750,000 raise for a 24-month cash runway, with initial product and pilot gates in five months. Customer and revenue targets are hypotheses.

## The app (architecture notes)

One service, three roles, one installer. `python app/install.py` probes the machine, scores it, and
picks coordinator / worker / client; the settings page at 127.0.0.1:8765 has five sliders (CPU, GPU, RAM, HDD,
network), a live earnings estimate, the per-install device token and a boot-time autostart switch.

- Design and platform matrix: [docs/APP_SERVICE.th.md](docs/APP_SERVICE.th.md)
- Hardware and per-resource impact (Thai): [docs/RESOURCE_IMPACT.th.md](docs/RESOURCE_IMPACT.th.md)
- Group worker (100–200 machines, one id, internal/shared/hybrid): [docs/GROUP.th.md](docs/GROUP.th.md)
- Payout follows measured impact weights: [docs/IMPACT_PRICING.th.md](docs/IMPACT_PRICING.th.md)

## Commercial

PASADHI is sold as software and support, not as raw FLOPs — the measurements say why.

| | THB per delivered TFLOP |
|---|---:|
| PASADHI node (60 % duty) | **0.016** |
| Cloud CPU (4 vCPU) | 0.028 |
| Cloud GPU (1× A100) | 0.001 |

We lose to a GPU by 17× on price per FLOP and win against cloud CPU by 1.8×. The product is therefore
**residency, sunk hardware and small bursty jobs**, not a cheaper GPU.

- Business plan, pricing and unit economics (Thai): [`docs/BUSINESS.th.md`](docs/BUSINESS.th.md)
- Sales kit: one-pager, deck outline, objections, quote and SOW (Thai): [`docs/SALES_KIT.th.md`](docs/SALES_KIT.th.md)
- Token economy: credits, layer split and the liquidity reserve (Thai): [`docs/TOKEN_ECONOMY.th.md`](docs/TOKEN_ECONOMY.th.md)
- Public / orbital network: what survives the speed of light (Thai): [`docs/OPEN_NETWORK.th.md`](docs/OPEN_NETWORK.th.md)
- Calculator behind every number: `python commercial/pricing.py`

## GPU layer

Small second-hand cards are a different machine, not a faster node: 1 000 × GTX 1050 2 GB gives
**1.30 PFLOPS f32 (2.60 POPS int8)** for independent jobs, but only **0.16 PFLOPS** if a single GEMM
is sharded across them over 1 GbE — 91.5 % of the card's time would wait for data.

- Design, capacity model and the 1 000-machine reality check: [`docs/GPU_FLEET.md`](docs/GPU_FLEET.md)
- Run the model: `python bench/gpu_model.py`

## Public network

PASADHI is designed to be open to anyone, and eventually to links that are not on this planet. The rule that
survives the speed of light: **the inner loop stays local**. A 4 096³ GEMM sharded over an antipodal fibre link
keeps only **6.9 %** of the card's compute (10 collective rounds × 196 ms); over Earth–Mars it keeps 0.004 %.
Independent 10-minute jobs, by contrast, survive up to the Moon (99.6 %) and only break at Mars (18–62 %).

- Link budgets, DTN design, public-network trust: [`docs/OPEN_NETWORK.th.md`](docs/OPEN_NETWORK.th.md)
- Run it: `python bench/orbit_model.py`

## Mixed fleet

One scheduler from a 2 GB GTX 1050 to a 40 GB A100: 1 450 cards, **9.54 PFLOPS f32 / 47.7 POPS int8** at
143.5 kW. The simulation shows the tail, not the policy, owns the clock — and that splitting a job larger than
any spare card is worth more than buying another one.

- Results and operating notes: [`docs/HETERO_FLEET.md`](docs/HETERO_FLEET.md)
- Run it: `python bench/hetero_model.py`

## Research timeline

Newest first. Every entry names the number that came out of it; the full evidence is the
[full paper](https://campong.co.th/projects/pasadhi/download/PASADHI-full-paper.pdf).

| Date | Milestone | The number |
|---|---|---|
| 2026-12-12 | **v1.1.5 PQC-Signed AI Model Catalog, Hardware-Fit Color UI & Stability:** `PASADHI-PQC-CATALOG-V1` (`Ed25519` + `SHA3-512` + `AES-256-GCM` + `ML-KEM-768`), pinned GitHub catalog update, live CPU/RAM/GPU/TPU fit & green/blue/gray readiness buttons | `59` verified local models, `0` KEV hits, `86` tests pass |
| 2026-12-07 | **v1.1.4 Hybrid Core Fixes, Side Window, Terminal, Default Skills & Multi-Agent Org:** 7 Themes & Blind Mode, 19 Default Skills (4 admin-locked), Encrypted Audit Log, peer-migrated drives | `19` skills, `22` compilers, `7` themes, `21:1` contrast |
| 2026-12-06 | **v1.1.0 Hybrid Number-System Core:** Fixed-Point Sexagesimal (`60^4`) L3 + Bit-Sliced/LUT-5 Trit L4 + Binary PQC | `0` drift, 3.1–3.6× `f64`, 119.7 GOPS POPCNT, 5× RAM cut |
| 2026-12-06 | **v1.0.0 Polyglot Major Architecture & Thai LLM VPS:** Rust core, tuned Go `GOGC=50`, C++20 kernel, 5 Thai LLM families, deepened UI | 5.02 MiB RAM, −23.6% Go RAM, 10.48 GFLOP/s C++ f32, 20 VPS models |
| 2026-12-06 | **v0.2.25 Private Encrypted Chat Memory:** RAM-only `.psdi` vault + 7 new VPS models | 32 entries/WS, 1 MiB RAM-only pipe, 0 plaintext temp files |
| 2026-12-05 | **v0.2.24 & PSDI v1.2:** Encrypted directory snapshots, per-hop PQC envelopes, verified GitHub updater | `ML-KEM-768 + HKDF-SHA-256 + AES-256-GCM` |
| 2026-12-04 | Work v0.2.21 combines the desktop controls, local VPS model catalog and opt-in PQC work queue | 2 sharing Workers used on loopback, 1 paused Worker excluded |
| 2026-10-23 | Academic solution paper v1.1 + full paper, all figures on white | 29 pages, 46 figures |
| 2026-10-23 | Full-system isometric map with the measured shares in red | 30 / 88.7 / 96.5 / 98 / 42 % |
| 2026-10-23 | Portable build + release workflow for four operating systems | v0.1.0 artifacts |
| 2026-10-23 | Solution paper PDF + six-chapter build story with animated vignettes | 157× cache win retold |
| 2026-10-23 | Isometric pool and mesh scenes deployed | 12 devices, 7 GPUs, 30 links |
| 2026-10-22 23:58 | Isometric explainer animations for the system and its performance | 4 devices, 533 GFLOP/s |
| 2026-10-22 23:45 | Landing page re-themed light and redeployed | cream / mint / coral |
| 2026-10-22 19:37 | Landing page live; vhost installed for pasadhi.tech | HTTP 200 on all pages |
| 2026-10-22 19:23 | Share valuation switched to measured impact weights | CPU 98 %, GPU 42.2 % |
| 2026-10-22 18:57 | Group worker economics for one LAN under one group id | break-even ≈60 % or THB 350/machine |
| 2026-10-22 18:51 | Per-resource impact measured across a CPU sweep | +48.1 % per 10 pp CPU |
| 2026-10-22 18:32 | The app: three roles, five sliders, device token, autostart | 4 OSes, one installer |
| 2026-10-22 16:06 | Public and orbital network design; light speed as the ceiling | fibre 6.9 % → Mars 0.004 % |
| 2026-10-22 16:02 | Token economy model with credits and a 10 % reserve | 68.1 % margin, 43.5 % stressed |
| 2026-10-22 15:48 | Heterogeneous fleet model from 2 GB to 40 GB cards | 9.54 PFLOPS, 143.5 kW |
| 2026-10-22 15:44 | GPU sharing layer modelled for 1 000 small cards | 1.30 PFLOPS vs 0.16 sharded |
| 2026-10-22 15:29 | Commercial layer: pricing, unit economics, sales kit | THB 1,838/machine at 70 % |
| 2026-10-22 15:25 | **PASADHI begins** — M0 baseline measured on real hardware | 58–74 GFLOP/s f32 |
| 2026-10-22 11:40 | The base project's white paper compiled to PDF | 20 pages |
| 2026-10-21 15:01 | Ports extrapolated to 100 | 45 MiB each, no extra req/s |
| 2026-10-21 14:52 | Multi-port and parallel accept measured | 2 ports 26.5 / 28.8 req/s |
| 2026-10-21 14:41 | Gateway ceiling found: the event loop itself | raw loop 58.7–71.2 req/s |
| 2026-10-21 14:28 | Eight complexity classes costed per million calls | THB 1.77–88.66 |
| 2026-10-21 14:15 | Growth laws compared with measured factors | both cap at 15.7 req/s |
| 2026-10-21 14:12 | Best configuration of the base project | 15.0 → 22.3 / 24.8 req/s |
| 2026-10-21 13:56 | PostgreSQL on the hot path tried and rejected | 4.5 req/s with errors |
| 2026-10-21 13:15 | CPU share swept 10 % → 80 % across the fleet | throttle at 100 %: 32.35 GFLOP/s |
| 2026-10-21 12:28 | Prefix cache added and measured | TTFT 111.4 s → 0.71 s (157×) |
| 2026-10-21 04:18 | Map-reduce sharding measured | upload dominates the exchange |
| 2026-10-21 04:00 | Node plane separated from the gateway | heartbeats 44 → 161 req/s |
| 2026-10-21 03:17 | Expert routing by document domain | 90.15 % at 31.5 µs |
| 2026-10-21 02:33 | First empirical scatter of the fleet | 50 containers, 12 req/s |
| 2026-10-21 00:36 | First 50-container Docker fleet measurement | 96.5 % of time was queueing |
| 2026-10-21 00:17 | Token system simulated on the virtual machine | 14 / 14 tests passed |
| 2026-10-20 15:38 | The base project (SUAY) seeded | — |

## Fix Solutions & Community

- **Visual Fix Solutions & Troubleshooting (with Real Snapshots):** [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md) (English) · [docs/TROUBLESHOOTING.th.md](docs/TROUBLESHOOTING.th.md) (Thai)
- **Community Discussions (Q&A, Show & Tell, Ideas — Thai & English):** [github.com/camponggogo/pasadhi/discussions](https://github.com/camponggogo/pasadhi/discussions)
- **Bug Reports & Feature / Model Requests:** [github.com/camponggogo/pasadhi/issues/new/choose](https://github.com/camponggogo/pasadhi/issues/new/choose)
- **Community & Support Guides:** [COMMUNITY.md](COMMUNITY.md) · [docs/COMMUNITY.th.md](docs/COMMUNITY.th.md) · [SUPPORT.md](SUPPORT.md)
- **Official Website:** [campong.co.th/projects/pasadhi/](https://campong.co.th/projects/pasadhi/)

## Provenance

PASADHI is a fork-in-spirit of [SUAY](https://github.com/camponggogo/suay) (MIT). It keeps SUAY's measurement
discipline — medians, p95, negative results kept in — and replaces the AI-only framing with a general
matrix-compute plane. The 2026-10-20 → 10-21 entries above are that evidence base. Code is MIT; see `LICENSE`.

Named after *passaddhi* (Pali) — calm, settled, at rest. The machine should be quiet and the numbers should be boring.
