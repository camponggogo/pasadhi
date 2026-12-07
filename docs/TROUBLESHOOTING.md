# PASADHI Fix Solutions & Visual Troubleshooting Guide

> **All fixes below are included in:** **`v1.1.3`** ([Latest Release](https://github.com/camponggogo/pasadhi/releases/tag/v1.1.3))
> **ภาษาไทย:** [docs/TROUBLESHOOTING.th.md](TROUBLESHOOTING.th.md) · **Community Hub:** [COMMUNITY.md](../COMMUNITY.md) · [GitHub Discussions](https://github.com/camponggogo/pasadhi/discussions)

---

## Quick Update to Latest `v1.1.3` (Solves Most Issues Immediately)

**Windows (PowerShell):**
```powershell
git -C "$env:USERPROFILE\pasadhi" fetch --depth 1 origin main; git -C "$env:USERPROFILE\pasadhi" checkout FETCH_HEAD; & "$env:USERPROFILE\pasadhi\start-pasadhi.cmd"
```

**Linux / macOS / Android Termux:**
```bash
git -C "$HOME/pasadhi" fetch --depth 1 origin main && git -C "$HOME/pasadhi" checkout FETCH_HEAD && "$HOME/pasadhi/start-pasadhi.sh"
```

---

## Quick Index (10 Real-World Issues & Verified Fixes)

| # | Symptom / Error Message | Platforms | Status |
|---|---|---|---|
| [1](#1-powershell-the-term-x64-is-not-recognized--go-multiple-vcs-detected) | `The term 'x64' is not recognized` & `Go multiple VCS detected` | Windows | Fixed in `v1.1.1+` |
| [2](#2-pyexe--no-suitable-python-runtime-found-on-python-314) | `py.exe : No suitable Python runtime found` (Python 3.14) | Windows | Fixed in `v1.1.1+` |
| [3](#3-arch-linux--cachyos-pacman-404--http2-protocol_error-or-gui-window-failure) | Arch / CachyOS `pacman` 404 / HTTP/2 `PROTOCOL_ERROR` or GTK/Qt window failure | Linux | Fixed in `v1.1.2+` |
| [4](#4-core-python-dependency-install-psutil-zeroconf-failed) | `Core Python dependency install (psutil, zeroconf) failed` | Windows / Linux | Fixed in `v1.1.2+` |
| [5](#5-worker-list-empty-no-pqc-group-profiles-on-this-machine) | Empty Worker List (no PQC group profiles on machine) | All OSes | Fixed in `v1.1.2–v1.1.3` |
| [6](#6-in-app-update-button-reports-no-sha-256-update-asset-available) | In-app Update says no SHA-256 verified update file for this machine | All OSes | Fixed in `v1.1.2–v1.1.3` |
| [7](#7-buy-credits-link-returns-404-projectpasadhipayment) | Buy Credits URL returns `404` (`/project/pasadhi/payment`) | All OSes | Fixed in `v1.1.2+` |
| [8](#8-lan-peers-ping-ok-but-telnet-9443-fails--urlopen-error-timed-out) | Multiple LAN machines: `ping` works, `telnet <IP> 9443` fails / `timed out` | All OSes | Fixed in `v1.1.3` |
| [9](#9-ai-model-install-fails-with-docker-api-npipe-or-permission-denied-on-varrundockersock) | Docker API error (`npipe://dockerDesktopLinuxEngine` or `permission denied` on `unix:///var/run/docker.sock`) | All OSes | Fixed in `v1.1.3` |
| [10](#10-storage-sharing-limited-to-c-only-multi-drive--nas--network-shares) | Disk sharing limited to `C:\` only (Multi-Drive + External + NAS / Share Drive) | All OSes | Fixed in `v1.1.3` |

---

## 1. PowerShell `The term 'x64' is not recognized` & Go `multiple VCS detected`

![PowerShell x64 error and Go multiple VCS detected](images/troubleshooting/01-windows-ps-x64-and-go-vcs.jpg)

### Root Cause
1. Windows PowerShell 5.1 mis-parses non-ASCII UTF-8 bytes without BOM, splitting installer lines mid-token (`x64`).
2. When both `.hg` (Mercurial) in `$HOME` and `.git` inside `pasadhi` exist, `go build` rejects VCS stamping.

### Fix Solution
- Permanently fixed in `scripts/install-all.ps1` (strict 7-bit ASCII, no BOM, and `-buildvcs=false` passed to `go build`).
- Re-run the latest one-line installer:
  ```powershell
  irm https://raw.githubusercontent.com/camponggogo/pasadhi/main/scripts/install-all.ps1 | iex
  ```

---

## 2. `py.exe : No suitable Python runtime found` (on Python 3.14)

![Windows py.exe No suitable Python runtime found on Python 3.14](images/troubleshooting/02-windows-python314-probe.jpg)

### Root Cause
Under PowerShell 5.1 `$ErrorActionPreference = 'Stop'`, probing `py -3.12` on a PC that only has Python 3.14 writes to stderr and aborts the script before falling back.

### Fix Solution
- Permanently fixed in `scripts/install-all.ps1` with `Invoke-NativeQuiet` and full Python `3.11–3.14` auto-detection.

---

## 3. Arch Linux / CachyOS `pacman` 404 / HTTP/2 `PROTOCOL_ERROR` or GUI Window Failure

![Arch Linux and CachyOS pacman 404 and HTTP/2 protocol error](images/troubleshooting/03-linux-arch-cachyos-pacman.png)

### Root Cause
1. Running `pacman -Syu` full system upgrades hits stale mirrors (`404`) or HTTP/2 `PROTOCOL_ERROR`.
2. Missing GTK WebKit2 or Qt WebEngine bindings caused `pywebview` to crash instead of falling back to the system browser.

### Fix Solution
- Permanently fixed in `scripts/install-all.sh`, `app/work_window.py`, and `app/work_gui.py`:
  - Avoids full OS upgrade (`pacman -Syu`) and creates `.venv --system-site-packages`.
  - Auto-detects GTK3/WebKit2 (`WEBKIT_DISABLE_DMABUF_RENDERER=1`) → Qt WebEngine → seamless system browser fallback.
- Launch directly in your system browser anytime:
  ```bash
  "$HOME/pasadhi/start-pasadhi.sh" --browser
  ```

---

## 4. `Core Python dependency install (psutil, zeroconf) failed`

![Core Python dependency install psutil zeroconf failed](images/troubleshooting/04-python-deps-psutil-zeroconf.jpg)

### Root Cause
Pinned wheel versions in `requirements.txt` lacked prebuilt wheels for Python 3.14.

### Fix Solution
- Permanently fixed in `install-all.ps1` / `install-all.sh` with automatic fallback to latest compatible binary wheels.
- Manual `.venv` repair command:
  ```powershell
  & "$env:USERPROFILE\pasadhi\.venv\Scripts\python.exe" -m pip install --upgrade pip psutil zeroconf pywebview pystray pillow
  ```

---

## 5. Worker List Empty (No PQC Group Profiles on This Machine)

![Worker List empty before creating PQC group](images/troubleshooting/05-worker-list-no-group.jpg)

### Fix Solution
- Use **`+ Create Group`** in **Worker List** to host a LAN PQC group (auto-broadcast via mDNS `_pasadhi-group._tcp.local.` + UDP `45871`).
- Starting in **`v1.1.3`**, all peer machines on the same LAN **auto-discover and auto-activate** the group immediately on launch (respecting explicit `Exit group`).

---

## 6. In-App Update Button Reports No SHA-256 Update Asset Available

![Update screen missing SHA-256 update asset](images/troubleshooting/06-auto-update-sha256.jpg)

### Fix Solution
- Permanently fixed in `app/work_update.py` (`v1.1.2+`): supports **1-click Git Auto-Update + Detached Auto-Restart** for full-stack installs and SHA-256 verified standalone `.exe` updates.
- Machines older than `v1.1.2` should run the Quick Update command at the top once; all future updates work directly from the **Update** screen.

---

## 7. Buy Credits Link Returns `404` (`/project/pasadhi/payment`)

![Payment URL 404 error on campong.co.th](images/troubleshooting/07-payment-url-404.jpg)

### Fix Solution
- Permanently fixed in `app/work_gui.py` and `app/work_pqc_payment.py`:
  - Corrected URL to `https://campong.co.th/projects/pasadhi/payment`.
  - Added two-way **ML-KEM-768 + AES-256-GCM PQC** binding for `device`, `machine_token`, and return pool tokens.
  - Billing buttons remain locked during **Free Beta testing** so all features are free to test.

---

## 8. LAN Peers: `ping` OK, but `telnet 9443` Fails / `<urlopen error timed out>`

| Discovered LAN Group | `ping` Succeeds | `telnet 9443` Blocked | Dashboard Timeout |
|---|---|---|---|
| ![Discovered LAN group](images/troubleshooting/08a-lan-discovered-group.jpg) | ![Ping succeeded](images/troubleshooting/08b-lan-ping-ok.png) | ![Telnet 9443 failed](images/troubleshooting/08c-lan-telnet-9443-failed.png) | ![Dashboard timeout 9443](images/troubleshooting/08d-dashboard-timeout-9443.jpg) |

### Root Cause
1. Real TCP Coordinator listener (`LanGroupServer` on `0.0.0.0:9443`) was introduced in `v1.1.2+` and unlocked for **unlimited machines** in `v1.1.3`.
2. Host firewall on the Coordinator blocks inbound **TCP `9443`** and **UDP `45871`** even when ICMP `ping` succeeds.

### Fix Solution
1. Update **all machines in the group** to **`v1.1.3`**.
2. Open Coordinator firewall ports:
   - **Linux (UFW — Ubuntu / Debian / Arch / CachyOS):**
     ```bash
     sudo ufw allow 9443/tcp
     sudo ufw allow 45871/udp
     sudo ufw reload
     ```
   - **Linux (firewalld — Fedora / RHEL / openSUSE):**
     ```bash
     sudo firewall-cmd --permanent --add-port=9443/tcp --add-port=45871/udp
     sudo firewall-cmd --reload
     ```
   - **Windows (Admin PowerShell):**
     ```powershell
     New-NetFirewallRule -DisplayName "PASADHI LAN Coordinator TCP 9443" -Direction Inbound -Protocol TCP -LocalPort 9443 -Action Allow
     New-NetFirewallRule -DisplayName "PASADHI LAN Discovery UDP 45871" -Direction Inbound -Protocol UDP -LocalPort 45871 -Action Allow
     ```
   - **macOS:** Allow `Python` / `PASADHI Work` incoming connections in **System Settings → Network → Firewall → Options**.

---

## 9. AI Model Install Fails with Docker API `npipe://` or `permission denied` on `unix:///var/run/docker.sock`

![Failed to connect to Docker API npipe error when installing AI model](images/troubleshooting/09-docker-api-npipe-and-sock.jpg)

### Symptoms
- **Windows:** `failed to connect to the docker API at npipe:////./pipe/dockerDesktopLinuxEngine ... The system cannot find the file specified`
- **Linux / macOS:** `permission denied while trying to connect to the docker API at unix:///var/run/docker.sock`

### Fix Solution
- Permanently fixed in **`app/work_vps.py` (`v1.1.3`)**:
  - **Zero Docker & Zero Admin required:** whenever Docker is stopped or socket permissions are denied on any OS, PASADHI automatically falls back to **Native Loopback Ollama (`127.0.0.1`)** and auto-provisions the SHA-256 verified portable runtime if needed.
  - All installed models are selectable immediately from the **Mode** dropdown on the **Chat** screen (with automatic activation).
- *(Optional Linux Docker mode)*: if you explicitly want container isolation via Docker, run once and re-login:
  ```bash
  sudo usermod -aG docker "$USER"
  ```

---

## 10. Storage Sharing Limited to `C:\` Only (Multi-Drive + NAS + Network Shares)

![Storage section showing only C drive before multi-drive NAS upgrade](images/troubleshooting/10-storage-single-drive-to-nas.png)

### Fix Solution
- Upgraded across **Windows, Linux, macOS, and Android** in **`app/work_storage.py` (`v1.1.3`)**:
  - Auto-discovers all local fixed drives, external USB/SD drives, mapped network drives (`Z:\`), Linux CIFS/SMB/NFS mounts, macOS `/Volumes/*`, and Android `/storage/*`.
  - Add any custom NAS / Share Drive path directly in **Settings → HDD / SSD / NAS (%)**:
    - Windows UNC: `\\192.168.1.10\pasadhi` or `Z:\`
    - Linux: `/mnt/nas/pasadhi`
    - macOS: `/Volumes/MyNAS`
    - Android: `/storage/emulated/0`
  - Uses NTFS VHDX where supported and seamlessly falls back to preallocated `.img` inside a dedicated `pasadhi-storage/` folder across all filesystems and NAS shares.

---

## Need More Help? Join the PASADHI Community

- 💬 **Q&A, Cluster Show & Tell, Ideas:** [GitHub Discussions](https://github.com/camponggogo/pasadhi/discussions)
- 🐛 **Bug Reports & Feature Requests:** [GitHub Issues](https://github.com/camponggogo/pasadhi/issues/new/choose)
- 🤝 **Full Community Guide:** [COMMUNITY.md](../COMMUNITY.md) · [docs/COMMUNITY.th.md](COMMUNITY.th.md)
- 🌐 **Official Website:** [https://campong.co.th/projects/pasadhi/](https://campong.co.th/projects/pasadhi/)
