# PASADHI v1.1.2 — Verified OS & Version Compatibility Matrix

Every row marked **Verified Pass** below was tested end-to-end on clean OS containers or clean runners using the real one-line installer (`scripts/install-all.sh` / `scripts/install-all.ps1`), compiling and self-testing **Rust `pasadhi-core`** (Sexagesimal `60^4` + 512-trit POPCNT), **C++20 `pasadhi-kernel`** (`f32`/`int8` + `Trit` LUT-5 & POPCNT `self-test`), **Go `pasadhi-pqc`** (`TLS 1.3 X25519MLKEM768` tests + build), and verifying `start-pasadhi-cli --help`.

- **Live Multi-OS CI Verification Run (12/12 Passed):** https://github.com/camponggogo/pasadhi/actions/runs/47641227668 *(2026-12-06, commit `18b8a45`)*
- **All-OS Release Packages (`v1.1.2`):** https://github.com/camponggogo/pasadhi/releases/tag/v1.1.2
- **Local Docker Reproduction Harness:** `python scripts/test_install_matrix.py`

---

## 1. Full OS & Version Compatibility Table

| OS Family | Tested Version / Image | Arch | Install Method | Native Core (Rust + C++20 + Go PQC) | Desktop UI Mode | Result & Duration | Notes |
|---|---|---|---|---|---|---|---|
| **Windows** | Windows 10 / 11 / Server (`PowerShell 5.1`) | x64 / ARM64 | `install-all.ps1` / ZIP | Pass (auto-selects `gnullvm`/`msvc`/`gnu`) | WebView2 (auto browser fallback) | **Verified Pass** (2m18s) | Works bare-PC without `winget`, Visual Studio, or Admin; Python 3.11–3.14+ supported |
| **Windows** | Windows 10 / 11 / Server (`PowerShell 7+`) | x64 / ARM64 | `install-all.ps1` / ZIP | Pass | WebView2 (auto browser fallback) | **Verified Pass** (2m49s) | Pure ASCII no-BOM `irm \| iex` safe |
| **macOS** | macOS 15 Sequoia (`macos-15`) | ARM64 (Apple Silicon) | `install-all.sh` / `.app` tar.gz | Pass | Native WebKit `.app` | **Verified Pass** (2m04s) | Also supports Intel x64 via portable bundle or `install-all.sh` |
| **Ubuntu** | **Ubuntu 24.04 LTS** (`ubuntu:24.04`) | x64 / ARM64 | `install-all.sh` / Linux tar.gz | Pass | GTK3/WebKit2 or Browser | **Verified Pass** (3m03s) | Recommended Ubuntu LTS baseline |
| **Ubuntu** | **Ubuntu 22.04 LTS** (`ubuntu:22.04`) | x64 / ARM64 | `install-all.sh` / Linux tar.gz | Pass | GTK3/WebKit2 or Browser | **Verified Pass** (2m24s) | Supports Git 2.34 sparse-checkout (`--cone` + synthetic package loader) |
| **Debian** | **Debian 13 Trixie** (`debian:13`) | x64 / ARM64 | `install-all.sh` | Pass | GTK3/WebKit2 or Browser | **Verified Pass** (3m08s) | Modern GCC/Python 3.13+ supported |
| **Debian** | **Debian 12 Bookworm** (`debian:12`) | x64 / ARM64 | `install-all.sh` / Linux tar.gz | Pass | GTK3/WebKit2 or Browser | **Verified Pass** (2m23s) | Recommended Debian stable baseline |
| **Arch Linux** | **Arch Linux / CachyOS / Manjaro / EndeavourOS** (`archlinux:latest`) | x64 | `install-all.sh` | Pass | GTK3/WebKit2 (optional) or Browser | **Verified Pass** (2m28s) | Never runs full-OS `pacman -Syu`; installs only missing core tools |
| **Fedora** | **Fedora 41** (`fedora:41`, also 40/42) | x64 / ARM64 | `install-all.sh` | Pass | GTK3/WebKit2 or Browser | **Verified Pass** (3m27s) | Handles `curl-minimal` without conflict |
| **RHEL / Rocky** | **Rocky Linux 9** (`rockylinux:9`, RHEL 9 / AlmaLinux 9) | x64 / ARM64 | `install-all.sh` | Pass | Browser (GTK optional) | **Verified Pass** (2m31s) | Enterprise server & workstation ready |
| **openSUSE** | **openSUSE Leap 15.6** (`opensuse/leap:15.6`) | x64 / ARM64 | `install-all.sh` | Pass | Browser (GTK optional) | **Verified Pass** (3m50s) | Automatically installs `gcc13-c++` & `python311` for C++20/Python 3.11+ |
| **Alpine Linux** | **Alpine 3.21** (`alpine:3.21`, musl libc) | x64 / ARM64 | `install-all.sh` | Pass | CLI / Headless / Browser | **Verified Pass** (2m14s) | Uses musl-native `apk` Rust, Cargo, and Go toolchains |
| **Android** | Android 8.0–15 (API 26–35) | ARM64 | APK + Termux ZIP | Pass (Go PQC ARM64) | Native Android WebView APK | **Verified Build** (`v1.1.1`) | `PASADHI-1.1.1-android-debug.apk` + `PASADHI-1.1.1-android-termux.zip` |
| **Debian (EOL)** | Debian 11 Bullseye (`debian:11`) | x64 | `install-all.sh` | — | — | **Not Supported** | EOL (Aug 2026) security repo 404 + Python 3.9 (< 3.10 minimum) |

---

## 2. Minimum Requirements Summary

- **Architecture:** 64-bit `x86_64` (SSE2+ from ~2006 onwards; AVX2 recommended for local 4B–8B LLMs) or `ARM64` (`aarch64`).
- **Python:** `>= 3.10` (`3.11`, `3.12`, `3.13`, and `3.14` verified).
- **C++ Compiler:** C++20-capable `g++ >= 11` or `clang++ >= 14` (automatically provisioned by the one-line installer on Windows via LLVM-MinGW UCRT and on openSUSE Leap 15.6 via `gcc13-c++`).
- **Go:** `>= 1.25` (installer automatically provisions Go `1.27.4` in user space if system Go is older or absent).
- **Rust:** Stable toolchain (`rustup --profile minimal`, zero external crates).

---

## 3. Real Installer Bugs Caught & Fixed During Multi-OS Matrix Testing

1. **Windows PowerShell 5.1 UTF-8 BOM (`irm | iex`):** Stripped BOM and made `scripts/install-all.ps1` pure 7-bit ASCII so line 1 is never misparsed as a command.
2. **Windows PowerShell 5.1 `NativeCommandError` on stderr + Python 3.14:** Added `Invoke-NativeQuiet` / `Invoke-Native` (`| Out-Host` + `[int]$LASTEXITCODE`) so stderr from `py -3.12`, `git`, `rustup`, `cargo`, and `pip` stdout never trigger false failures.
3. **Windows Rust Linker Selection (`gnullvm` vs `msvc` vs `gnu`):** Added `Select-RustTriple` to match the linker actually installed on the machine (Visual Studio `link.exe`, MinGW `gcc`, or zero-admin `LLVM-MinGW`).
4. **Go VCS Stamping with Parent `.hg`/`.git`:** Added `-buildvcs=false` to `go build` in both `install-all.ps1` and `install-all.sh`.
5. **Arch Linux / CachyOS Live ISO `pacman -Syu` 2.5 GiB Failure:** Replaced full-system upgrade with minimal missing-package install (`git`, `curl`, `python`, `gcc`) and optional GTK/WebKit fallback.
6. **Ubuntu 22.04 LTS (Git 2.34 sparse-checkout):** Added `--cone` and replaced `__init__.py` file loading in `pasadhi_run.py` with a synthetic `types.ModuleType('pasadhi')` package loader.
7. **openSUSE Leap 15.6 (GCC 7.5 / Python 3.6 default):** Installed `gcc13-c++` + `python311` from official Leap repos and prioritized `g++-14`/`g++-13`/`g++-12` and `python3.12`/`3.13`/`3.11`.
8. **Alpine 3.21 (musl) & Rocky Linux 9 (`curl-minimal`):** Added `apk` native musl toolchain path, `DEBIAN_FRONTEND=noninteractive`, and `curl` presence check before `dnf install`.
9. **Linux GTK/Qt Desktop UI Fallback (`WebViewException`):** Added `_detect_linux_gui()` (auto-detects GTK3+WebKit2 with `WEBKIT_DISABLE_DMABUF_RENDERER=1` or Qt WebEngine), catches `WebViewException` in `work_gui.py` to fall back cleanly to the system browser while printing the loopback URL, and creates Linux `.venv` with `--system-site-packages`.

---

## 4. Quick Update & Launch Commands (Existing Installs)

```bash
# Linux / macOS: update to latest main and launch (auto GTK/Qt or browser fallback)
git -C "$HOME/pasadhi" fetch --depth 1 origin main && git -C "$HOME/pasadhi" checkout FETCH_HEAD && "$HOME/pasadhi/start-pasadhi.sh"

# Linux / macOS: open directly in system browser
"$HOME/pasadhi/start-pasadhi.sh" --browser
```

```powershell
# Windows (PowerShell): update to latest main and launch
git -C "$env:USERPROFILE\pasadhi" fetch --depth 1 origin main; git -C "$env:USERPROFILE\pasadhi" checkout FETCH_HEAD; & "$env:USERPROFILE\pasadhi\start-pasadhi.cmd"
```
