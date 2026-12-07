# PASADHI Fix Solutions & คู่มือแก้ปัญหาครบทุกเคส (พร้อมภาพตัวอย่างจริง)

> **เวอร์ชันล่าสุดที่รวมทุกการแก้ไขแล้ว:** **`v1.1.3`** ([ดาวน์โหลด Release](https://github.com/camponggogo/pasadhi/releases/tag/v1.1.3))
> **English Version:** [docs/TROUBLESHOOTING.md](TROUBLESHOOTING.md) · **ช่องทางชุมชน (Community):** [docs/COMMUNITY.th.md](COMMUNITY.th.md) · [GitHub Discussions](https://github.com/camponggogo/pasadhi/discussions)

---

## คำสั่งอัปเดตด่วนเป็นเวอร์ชันล่าสุด (แก้ได้เกือบทุกปัญหาทันที)

**Windows (PowerShell):**
```powershell
git -C "$env:USERPROFILE\pasadhi" fetch --depth 1 origin main; git -C "$env:USERPROFILE\pasadhi" checkout FETCH_HEAD; & "$env:USERPROFILE\pasadhi\start-pasadhi.cmd"
```

**Linux / macOS / Android Termux:**
```bash
git -C "$HOME/pasadhi" fetch --depth 1 origin main && git -C "$HOME/pasadhi" checkout FETCH_HEAD && "$HOME/pasadhi/start-pasadhi.sh"
```

---

## สารบัญปัญหาและวิธีแก้ไขทั้งหมด (10 เคสหลัก)

| # | อาการที่พบ / ข้อความ Error | แพลตฟอร์ม | สถานะ |
|---|---|---|---|
| [1](#1-powershell-the-term-x64-is-not-recognized--go-multiple-vcs-detected) | `The term 'x64' is not recognized` และ `Go multiple VCS detected` | Windows | แก้แล้วใน `v1.1.1+` |
| [2](#2-pyexe--no-suitable-python-runtime-found-เมอใช-python-314) | `py.exe : No suitable Python runtime found` (Python 3.14) | Windows | แก้แล้วใน `v1.1.1+` |
| [3](#3-arch-linux--cachyos-ตดตง-pacman-404--http2-protocol_error-หรอเปดหนาตาง-gui-ไมได) | Arch / CachyOS `pacman` 404 / HTTP/2 `PROTOCOL_ERROR` หรือเปิด GTK/Qt ไม่ได้ | Linux | แก้แล้วใน `v1.1.2+` |
| [4](#4-core-python-dependency-install-psutil-zeroconf-failed) | `Core Python dependency install (psutil, zeroconf) failed` | Windows / Linux | แก้แล้วใน `v1.1.2+` |
| [5](#5-worker-list-วางเปลา-ยงไมมโปรไฟลกลม-pqc-บนเครองน) | Worker List ว่าง (`ยังไม่มีโปรไฟล์กลุ่ม PQC บนเครื่องนี้`) | ทุก OS | แก้แล้วใน `v1.1.2–v1.1.3` |
| [6](#6-กด-update-แลวไมยอมอปเดต-หรอขน-ยงไมมไฟลอปเดตทตรวจสอบ-sha-256-ได) | กด Update แล้วขึ้น `ยังไม่มีไฟล์อัปเดตที่ตรวจสอบ SHA-256 ได้สำหรับเครื่องนี้` | ทุก OS | แก้แล้วใน `v1.1.2–v1.1.3` |
| [7](#7-หนา-ซอเครดต-เปดแลวขน-404-projectpasadhipayment) | ลิงก์ซื้อเครดิตขึ้น `404` (`/project/pasadhi/payment`) และไม่ส่ง Device Token | ทุก OS | แก้แล้วใน `v1.1.2+` |
| [8](#8-เปดหลายเครองใน-lan-ping-เจอ-แต-telnet-9443-ไมเจอ--urlopen-error-timed-out) | เปิดหลายเครื่องใน LAN แล้ว `ping` เจอ แต่ `telnet <IP> 9443` ไม่เจอ / `timed out` | ทุก OS | แก้แล้วใน `v1.1.3` |
| [9](#9-ตดตง-ai-model-แลวขน-docker-api-error-npipe-หรอ-permission-denied-ท-varrundockersock) | Docker API error (`npipe://dockerDesktopLinuxEngine` / `permission denied` `unix:///var/run/docker.sock`) | ทุก OS | แก้แล้วใน `v1.1.3` |
| [10](#10-แชรพนท-hddssd-ไดแคไดรฟ-c-ตองการแชรทกไดรฟ-external-และ-nas--share-drive) | แชร์พื้นที่ดิสก์ได้แค่ไดรฟ์ `C:\` ต้องการแชร์ทุกไดรฟ์ + NAS + Share Drive | ทุก OS | แก้แล้วใน `v1.1.3` |

---

## 1. PowerShell `The term 'x64' is not recognized` & Go `multiple VCS detected`

![PowerShell x64 error and Go multiple VCS detected](images/troubleshooting/01-windows-ps-x64-and-go-vcs.jpg)

### สาเหตุ
1. Windows PowerShell 5.1 อ่านไฟล์สคริปต์ที่มีอักขระ Non-ASCII / UTF-8 without BOM ผิดเพี้ยน (เช่น em-dash `—`) ทำให้แยกคำสั่งผิดจนขึ้น `The term 'x64' is not recognized`
2. เครื่องที่มีทั้งโฟลเดอร์ `.hg` (Mercurial) ในโฮมโฟลเดอร์และ `.git` ในโฟลเดอร์ `pasadhi` ทำให้ `go build` ปฏิเสธการ stamp VCS

### วิธีแก้ไข (Fix Solution)
- แก้ไขถาวรแล้วใน `scripts/install-all.ps1` (แปลงเป็น pure 7-bit ASCII ไม่มี BOM และส่ง `-buildvcs=false` ให้ `go build`)
- รันตัวติดตั้งล่าสุดใหม่ได้ทันที:
  ```powershell
  irm https://raw.githubusercontent.com/camponggogo/pasadhi/main/scripts/install-all.ps1 | iex
  ```
- หากสั่ง build Go เองด้วยมือ ให้เพิ่มแฟล็ก `-buildvcs=false`:
  ```powershell
  go build -buildvcs=false -trimpath -o pasadhi-pqc.exe .
  ```

---

## 2. `py.exe : No suitable Python runtime found` (เมื่อใช้ Python 3.14)

![Windows py.exe No suitable Python runtime found on Python 3.14](images/troubleshooting/02-windows-python314-probe.jpg)

### สาเหตุ
บนเครื่อง Windows ที่ติดตั้ง **Python 3.14** ไว้เพียงรุ่นเดียว เมื่อสคริปต์เรียก `py -3.12` ภายใต้ `$ErrorActionPreference = 'Stop'` ข้อความ stderr ของ `py.exe` ทำให้ PowerShell 5.1 หยุดทำงานทันทีแทนที่จะ fallback ไปใช้ Python 3.14

### วิธีแก้ไข (Fix Solution)
- แก้ไขถาวรแล้วใน `scripts/install-all.ps1` ด้วย wrapper `Invoke-NativeQuiet` ที่จับ exit code อย่างปลอดภัย และรองรับ **Python 3.11 / 3.12 / 3.13 / 3.14** อัตโนมัติ
- รันคำสั่งติดตั้งใหม่อีกครั้ง:
  ```powershell
  irm https://raw.githubusercontent.com/camponggogo/pasadhi/main/scripts/install-all.ps1 | iex
  ```

---

## 3. Arch Linux / CachyOS ติดตั้ง `pacman` 404 / HTTP/2 `PROTOCOL_ERROR` หรือเปิดหน้าต่าง GUI ไม่ได้

![Arch Linux and CachyOS pacman 404 and HTTP/2 protocol error](images/troubleshooting/03-linux-arch-cachyos-pacman.png)

### สาเหตุ
1. การรัน `pacman -Syu` อัปเกรดทั้งระบบปฏิบัติการบน Arch/CachyOS อาจชน mirror ที่หมดอายุ (404) หรือ HTTP/2 stream error
2. บนเครื่อง Linux ที่ไม่มี GTK WebKit2 หรือ Qt WebEngine หน้าต่าง `pywebview` เดิมโยน `WebViewException` แล้วปิดตัวเอง

### วิธีแก้ไข (Fix Solution)
- แก้ไขถาวรแล้วใน `scripts/install-all.sh`, `app/work_window.py` และ `app/work_gui.py`:
  - ข้ามการรัน `pacman -Syu` อัปเกรดทั้ง OS และใช้ `--system-site-packages` กับ `.venv`
  - ตรวจจับทั้ง **GTK3 + WebKit2** (พร้อม `WEBKIT_DISABLE_DMABUF_RENDERER=1`) และ **Qt WebEngine (PyQt6/PySide6)** อัตโนมัติ
  - หากไม่มี GUI backend ให้ **เปิดในเบราว์เซอร์หลักของเครื่องอัตโนมัติ** แทนการปิดแอป
- เปิดใช้งานในเบราว์เซอร์โดยตรงได้ทุกเมื่อ:
  ```bash
  "$HOME/pasadhi/start-pasadhi.sh" --browser
  ```
- หาก mirror ของ CachyOS/Arch 404 ให้รีเฟรชฐานข้อมูลแพ็กเกจก่อน:
  ```bash
  sudo pacman -Syy --needed git curl gcc make python python-pip
  ```

---

## 4. `Core Python dependency install (psutil, zeroconf) failed`

![Core Python dependency install psutil zeroconf failed](images/troubleshooting/04-python-deps-psutil-zeroconf.jpg)

### สาเหตุ
บางรุ่นของ Python ใหม่ (เช่น Python 3.14) ยังไม่มี prebuilt binary wheel สำหรับเวอร์ชัน `psutil` / `zeroconf` ที่ pin ไว้ใน `requirements.txt` และเครื่องยังไม่มี C compiler ใน PATH ตอนติดตั้ง pip

### วิธีแก้ไข (Fix Solution)
- แก้ไขถาวรแล้วใน `scripts/install-all.ps1` และ `scripts/install-all.sh`: สลับ fallback ไปติดตั้ง wheel รุ่นล่าสุดที่เข้ากันได้กับ Python บนเครื่องให้อัตโนมัติ
- หากต้องการซ่อม `.venv` ด้วยตัวเองทันที:
  ```powershell
  # Windows
  & "$env:USERPROFILE\pasadhi\.venv\Scripts\python.exe" -m pip install --upgrade pip psutil zeroconf pywebview pystray pillow
  ```
  ```bash
  # Linux / macOS
  "$HOME/pasadhi/.venv/bin/python" -m pip install --upgrade pip psutil zeroconf pywebview pystray pillow
  ```

---

## 5. Worker List ว่างเปล่า (`ยังไม่มีโปรไฟล์กลุ่ม PQC บนเครื่องนี้`)

![Worker List empty before creating PQC group](images/troubleshooting/05-worker-list-no-group.jpg)

### สาเหตุ
รุ่นก่อน `v1.1.2` ไม่มีปุ่มสร้างกลุ่มใน UI ทำให้เครื่องใหม่ต้องสร้างไฟล์ JSON โปรไฟล์กลุ่มด้วยมือ และต้องกดปุ่มค้นหากลุ่มเองทุกครั้ง

### วิธีแก้ไข (Fix Solution)
- เพิ่มปุ่ม **`+ สร้าง Group`** ในหน้า **Worker List** พร้อมประกาศกลุ่มอัตโนมัติในวง LAN ผ่าน **mDNS (`_pasadhi-group._tcp.local.`) + UDP Broadcast พอร์ต `45871`**
- ตั้งแต่ **`v1.1.3`** เครื่องลูกข่ายในวง LAN เดียวกันจะ **ค้นหากลุ่มและเข้าร่วม (Auto-Activate) อัตโนมัติทันทีที่เปิดแอป** โดยไม่ต้องกดค้นหากลุ่มเอง (และไม่บังคับเข้าซ้ำหากผู้ใช้กด `Exit group`)

---

## 6. กด Update แล้วไม่ยอมอัปเดต หรือขึ้น `ยังไม่มีไฟล์อัปเดตที่ตรวจสอบ SHA-256 ได้`

![Update screen missing SHA-256 update asset](images/troubleshooting/06-auto-update-sha256.jpg)

### สาเหตุ
การติดตั้งผ่าน `install-all.ps1` / `install-all.sh` รันจาก Git checkout (ไม่ใช่ไฟล์ `.exe` เดี่ยว) ทำให้ตัวอัปเดตเดิมหาไฟล์ binary SHA-256 ไม่เจอและไม่ยอมรีสตาร์ตโปรแกรมให้อัตโนมัติ

### วิธีแก้ไข (Fix Solution)
- แก้ไขถาวรแล้วใน **`app/work_update.py` (`v1.1.2+`)**:
  - เพิ่มปุ่ม **`อัปเดตอัตโนมัติและรีสตาร์ต`** รองรับทั้งการอัปเดตจาก Git (`origin/main`) และไฟล์ standalone `pasadhi-work.exe` ที่ตรวจ SHA-256
  - เมื่ออัปเดตเสร็จโปรแกรมจะ **รีสตาร์ตตัวเองอัตโนมัติทันที**
- สำหรับเครื่องที่ยังอยู่รุ่นเก่ากว่า `v1.1.2` ให้รันคำสั่งอัปเดตด่วนด้านบนสุด 1 ครั้ง หลังจากนั้นจะกดปุ่ม Update ในแอปได้ตลอดไป

---

## 7. หน้าซื้อเครดิตเปิดแล้วขึ้น `404` (`/project/pasadhi/payment`)

![Payment URL 404 error on campong.co.th](images/troubleshooting/07-payment-url-404.jpg)

### สาเหตุ
URL ใน `v1.1.1` ขาดตัว `s` (`/project/` แทน `/projects/`) และยังไม่ได้แนบ Device ID, Machine Token และกล่องเข้ารหัส PQC

### วิธีแก้ไข (Fix Solution)
- แก้ไขถาวรแล้วใน **`app/work_gui.py`** และ **`app/work_pqc_payment.py`**:
  - แก้ URL ทั้งหมดเป็น `https://campong.co.th/projects/pasadhi/payment`
  - ส่ง `device`, `machine_token`, `pqc_fp` และ `#pqc_box` ที่เข้ารหัส **PQC 2 ฝั่ง (ML-KEM-768 + AES-256-GCM)**
  - ช่วงทดสอบระบบเปิดให้ **ใช้งานฟรีทั้งหมด (Free Beta)** โดยล็อกปุ่มซื้อเครดิตชั่วคราวจนกว่าจะประกาศเปิดใช้งานจริง

---

## 8. เปิดหลายเครื่องใน LAN `ping` เจอ แต่ `telnet 9443` ไม่เจอ / `<urlopen error timed out>`

| ค้นพบกลุ่มใน LAN แล้ว | `ping` เจอปกติ | `telnet 9443` ไม่ผ่าน | Dashboard แจ้ง `timed out` |
|---|---|---|---|
| ![Discovered LAN group](images/troubleshooting/08a-lan-discovered-group.jpg) | ![Ping succeeded](images/troubleshooting/08b-lan-ping-ok.png) | ![Telnet 9443 failed](images/troubleshooting/08c-lan-telnet-9443-failed.png) | ![Dashboard timeout 9443](images/troubleshooting/08d-dashboard-timeout-9443.jpg) |

### สาเหตุ
1. รุ่นก่อน `v1.1.2` ยังไม่ได้เปิด TCP Listener จริงบนพอร์ต `9443` บนเครื่อง Coordinator
2. **Firewall ของเครื่อง Coordinator** บล็อกการเชื่อมต่อขาเข้าพอร์ต `TCP 9443` และ `UDP 45871` (ICMP `ping` ผ่านแต่ TCP ถูกบล็อก)
3. รุ่นก่อน `v1.1.3` จำกัดจำนวนเครื่องไว้ที่ 64 เครื่อง และกราฟแสดงแค่ 8 เครื่อง

### วิธีแก้ไข (Fix Solution)
1. **อัปเดตทุกเครื่องในกลุ่มเป็น `v1.1.3` ล่าสุด** (เปิด `LanGroupServer` จริงบน `0.0.0.0:9443` + ส่ง Heartbeat ทุก 5 วินาที + **รองรับจำนวนเครื่องไม่จำกัด** รวมถึงกรณีชื่อเครื่องซ้ำกันบนคนละ IP)
2. **เปิดพอร์ต Firewall บนเครื่อง Coordinator** (เครื่องที่กด `+ สร้าง Group`):
   - **Linux (Ubuntu / Debian / CachyOS / Arch ใช้ UFW):**
     ```bash
     sudo ufw allow 9443/tcp
     sudo ufw allow 45871/udp
     sudo ufw reload
     ```
   - **Linux (Fedora / RHEL / openSUSE ใช้ firewalld):**
     ```bash
     sudo firewall-cmd --permanent --add-port=9443/tcp --add-port=45871/udp
     sudo firewall-cmd --reload
     ```
   - **Windows (Run PowerShell as Administrator):**
     ```powershell
     New-NetFirewallRule -DisplayName "PASADHI LAN Coordinator TCP 9443" -Direction Inbound -Protocol TCP -LocalPort 9443 -Action Allow
     New-NetFirewallRule -DisplayName "PASADHI LAN Discovery UDP 45871" -Direction Inbound -Protocol UDP -LocalPort 45871 -Action Allow
     ```
   - **macOS:** ไปที่ **System Settings → Network → Firewall → Options** แล้วอนุญาต `Python` / `PASADHI Work` รับการเชื่อมต่อขาเข้า
3. ตรวจสอบจากเครื่องอื่นอีกครั้ง:
   ```bash
   # Linux / macOS
   nc -zv <COORDINATOR_IP> 9443
   ```
   ```powershell
   # Windows PowerShell
   Test-NetConnection -ComputerName <COORDINATOR_IP> -Port 9443
   ```

---

## 9. ติดตั้ง AI Model แล้วขึ้น Docker API Error (`npipe://` หรือ `permission denied` ที่ `unix:///var/run/docker.sock`)

![Failed to connect to Docker API npipe error when installing AI model](images/troubleshooting/09-docker-api-npipe-and-sock.jpg)

### อาการที่พบในแต่ละ OS
- **Windows:** `failed to connect to the docker API at npipe:////./pipe/dockerDesktopLinuxEngine ... The system cannot find the file specified`
- **Linux / CachyOS / macOS:** `permission denied while trying to connect to the docker API at unix:///var/run/docker.sock`

### วิธีแก้ไข (Fix Solution)
- แก้ไขถาวรแล้วใน **`app/work_vps.py` (`v1.1.3`)**:
  - **ไม่ต้องติดตั้งหรือเปิด Docker Desktop และไม่ต้องใช้ `sudo`!**
  - เมื่อ Docker ไม่ได้เปิดหรือไม่มีสิทธิ์เข้าถึง `docker.sock` / `npipe://` ระบบจะ **สลับไปใช้ Native Ollama Runtime บน `127.0.0.1` ให้อัตโนมัติ** (หากยังไม่มี Ollama ในเครื่อง PASADHI จะดาวน์โหลดและตรวจ SHA-256 ให้อัตโนมัติโดยไม่ต้องใช้สิทธิ์ Admin)
  - เมื่อติดตั้งโมเดลเสร็จ (รองรับทั้ง **OpenThaiGPT, Typhoon, Pathumma, ThaiLLM, THaLLE, Qwen3, Gemma3, DeepSeek R1**) สามารถเลือกสลับโมเดลได้ทันทีจากช่อง **โหมด** ในหน้า **แชต**
- *(ทางเลือกเฉพาะ Linux)* หากต้องการรันในโหมด Docker Container จริง ให้เพิ่มสิทธิ์ user เข้ากลุ่ม `docker` ครั้งเดียวแล้ว logout/login ใหม่:
  ```bash
  sudo usermod -aG docker "$USER"
  ```

---

## 10. แชร์พื้นที่ HDD/SSD ได้แค่ไดรฟ์ `C:\` (ต้องการแชร์ทุกไดรฟ์ + External + NAS / Share Drive)

![Storage section showing only C drive before multi-drive NAS upgrade](images/troubleshooting/10-storage-single-drive-to-nas.png)

### สาเหตุ
รุ่นก่อน `v1.1.3` จำกัดไฟล์จองไว้ที่โฟลเดอร์ตั้งค่าในไดรฟ์ระบบ (`C:\` หรือ `/`) เท่านั้น และไม่รองรับพาธเครือข่าย UNC / NAS / SMB / NFS

### วิธีแก้ไข (Fix Solution)
- อัปเกรดครบทุก OS แล้วใน **`app/work_storage.py` (`v1.1.3`)**:
  1. ไปที่ **ตั้งค่าในเครื่อง → Share Resource → HDD / SSD / NAS (%)**
  2. กด **สแกนไดรฟ์ใหม่** แล้วติ๊กเลือกหลายไดรฟ์พร้อมกันได้ทันที (`C:\`, `D:\`, `E:\`, USB, Mapped Drive `Z:\`, Linux `/mnt/*`, macOS `/Volumes/*`, Android `/storage/*`)
  3. สำหรับ **NAS / Share Drive** ให้กรอกพาธในช่อง **`+ เพิ่มไดรฟ์ / NAS`**:
     - **Windows (UNC/SMB หรือ Mapped Drive):** `\\192.168.1.10\pasadhi` หรือ `Z:\`
     - **Linux (CIFS/SMB/NFS mount):** `/mnt/nas/pasadhi`
     - **macOS (SMB/AFP/NFS volume):** `/Volumes/MyNAS`
     - **Android / Termux:** `/storage/emulated/0` หรือ SD card ใน `/storage/<ID>`
  4. กด **จองไดรฟ์นี้** แยกรายไดรฟ์ หรือ **จองพื้นที่ดิสก์ (ทั้งหมดที่เลือก)** — ระบบจะสร้างไฟล์ในโฟลเดอร์ย่อย `pasadhi-storage/` อย่างปลอดภัย (ไม่แตะไฟล์เดิมของผู้ใช้) และรวมความจุทั้งหมดขึ้นหน้า **Dashboard** อัตโนมัติ

---

## ยังติดปัญหาอื่น? ติดต่อชุมชน PASADHI ได้เลย!

- 💬 **ถาม-ตอบ / แชร์วิธีแก้ / โชว์คลัสเตอร์คอมเก่า:** [GitHub Discussions (ชุมชน PASADHI)](https://github.com/camponggogo/pasadhi/discussions)
- 🐛 **แจ้งบั๊ก / ขอฟีเจอร์ใหม่ (พร้อมฟอร์มแนบภาพและ OS):** [GitHub Issues](https://github.com/camponggogo/pasadhi/issues/new/choose)
- 🌐 **หน้าเว็บไซต์หลักและข่าวสาร:** [https://campong.co.th/projects/pasadhi/](https://campong.co.th/projects/pasadhi/)
- 🤝 **รายละเอียดช่องทางชุมชนและการมีส่วนร่วมทั้งหมด:** [docs/COMMUNITY.th.md](COMMUNITY.th.md)
