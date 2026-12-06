# AI Update Log

> กฎการบันทึก: เพิ่มรายการใหม่ไว้บนสุดเสมอ และคงประวัติเดิมทั้งหมดไว้

---

## 2026-12-06 11:36 (Asia/Bangkok)
- **หัวข้อการแก้ไข:** เพิ่มแค็ตตาล็อกโมเดลภาษาไทย (`OpenThaiGPT`, `Typhoon`, `Pathumma`, `ThaiLLM`, `THaLLE`) ใน Pasadhi VPS และจัดทำ White Paper ฉบับคัดสรรสำหรับ v1.0.0 (`PASADHI-v1.0-White-Paper.pdf`/`.md`)
- **วิธีแก้ไข:**
  - เพิ่ม 7 รายการโมเดลภาษาไทยที่ยืนยัน tag จริงบน Ollama / Hugging Face GGUF (`hf.co/...`) เข้า `app/work_vps.py::CATALOG` (รวมกับ `openthai/openthai-1.5-7b:latest` เดิมเป็น 8 รายการโมเดลไทย / 20 โมเดลรวมใน VPS ออฟไลน์): OpenThaiGPT 1.5 GGUF, Typhoon 2.1 Gemma3 4B, Typhoon 2 Llama3.1 8B, Pathumma-ThaiLLM 3.0 Think 8B, Pathumma 1.0 Text 7B, ThaiLLM 8B Instruct และ THaLLE 0.1 Finance 7B พร้อมแสดงชื่อและแท็ก `· ภาษาไทย` ใน `app/work_ui/work.js` และเพิ่มเทสต์ allowlist ใน `app/test_work_vps.py`
  - จัดทำ White Paper ฉบับหลักของ v1.0.0 ที่คัดเอาเฉพาะองค์ประกอบที่มีจริงในรุ่นนี้และสนับสนุนงาน v1.0.0 อย่างเต็มที่: `paper/PASADHI-v1.0-White-Paper.pdf` (4 หน้า, โทน Royal-Violet v1.0, แผนผังสถาปัตยกรรม + กราฟ RAM 6 ภาษาและคิว `GOGC=50` + ตาราง Thai LLM VPS + ตารางผลทดสอบจริง), `paper/PASADHI-v1.0-White-Paper.md` และสคริปต์สร้าง `scripts/build_v1_white_paper.py`
  - อัปเดต `README.md`, `docs/DESKTOP.th.md`, `docs/RESEARCH-RELEASES.md` และ `app/core_runtime.py` ให้เชื่อมโยง White Paper ฉบับ v1.0.0 เป็นเอกสารหลัก
- **วันเวลา:** 2026-12-06 11:36 (Asia/Bangkok)
- **ผลของการแก้ไข:**
  - `scripts/build_v1_white_paper.py`: สร้าง PDF 4 หน้าผ่านการตรวจ layout ทุกหน้าด้วย PyMuPDF
  - `pytest` (`test_work`, `test_work_vps`, `test_work_update`, `test_core_runtime`), `prepare_website_release.py --check`, และ CISA KEV scan ผ่านทั้งหมด
  - Push ขึ้น branch `gBrnach` บน GitHub
- **ค้าง/ต่อไป:**
  - เมื่อพร้อมปล่อย Release `v1.0.0`: บิลด์แพ็กเกจ `1.0.0` + จับภาพ Snapshot UI `1.0.0` (1024 × 780 PNG) + merge `gBrnach` → `main` และสร้าง GitHub Release `v1.0.0`

---

## 2026-12-06 11:30 (Asia/Bangkok)
- **หัวข้อการแก้ไข:** ปรับ Major Version เป็น `1.0.0` บน branch `gBrnach` — เปลี่ยนสถาปัตยกรรมเป็นแบบหลายภาษาตามผลเปรียบเทียบใน White Papers ทั้งหมด พร้อมปรับความเข้มสี UI
- **วิธีแก้ไข:**
  - **Rust Resource Core (`core/rust/Cargo.toml`, `core/rust/src/main.rs` -> `pasadhi-core`):** พัฒนา core แบบ std-only (ไม่มี dependency ภายนอก) สำหรับคำนวณงบทรัพยากรและน้ำหนักผลกระทบ (Solution Paper v1.1 §4.5: CPU 98% / GPU 42.2%), คิวแบบจำกัดขนาดพร้อม back-pressure (`sync_channel`), คำนวณ `prime-range` สำหรับ Worker, และ loopback AI dispatch ที่รายงาน `completed`/`errors`/`p50`/`p95` (Fireworks White Paper v1.1) ตามผล RAM ต่ำสุด (5.02 MiB / 56.84 MiB queue) ใน Programming Language Benchmark v1.0
  - **C++20 Isolated Matrix Kernel (`core/cpp/pasadhi_kernel.cpp` -> `pasadhi-kernel`):** พัฒนา kernel คูณเมทริกซ์แบบแบ่งบล็อก `f32` และ `int8` พร้อม `self-test` และเชื่อมเข้ากับ `core/matrix.py` (fallback เป็น NumPy อัตโนมัติ)
  - **Go PQC Transport & Coordinator (`transport/pqc/main.go`, `jobs.go`, `jobs_test.go`):** ปรับจูน `debug.SetGCPercent(50)` (`GOGC=50` ลด Peak RAM คิวลง ~23.6% คง p95 ต่ำสุด 673 ms) และเพิ่มการส่งต่อ `computePrimeRange` ไปยัง Rust `pasadhi-core` เมื่อตั้งค่า `PASADHI_CORE_BINARY` (พร้อม fallback เป็น Go)
  - **Python Host, CI & SemVer (`app/core_runtime.py`, `app/work_gui.py`, `app/__init__.py`, `android/app/build.gradle`, `scripts/prepare_website_release.py`, `.github/workflows/release.yml`, `.gitignore`):** บั๊มเวอร์ชันเป็น `1.0.0` (`versionCode 100`), รองรับ SemVer `major.minor.patch` ในสคริปต์ release, เพิ่ม job `native-engines` (Rust + C++20) ใน GitHub Actions และเพิ่มชุดทดสอบ `app/test_core_runtime.py`
  - **ปรับความเข้มสี UI (`app/work_ui/work.css`, `web/landing.css`):** ปรับโทนม่วงหลัก `#5b418a` → `#492d7c` (`--violet-deep: #3b2269`), ตัวอักษร `#27263a` → `#1b182e`, muted `#656477` → `#504c68`, เส้นขอบและพื้นหลังโทนลาเวนเดอร์ให้คมชัดและเข้มขึ้นรับ Major Version 1.0.0
  - **อ้างอิง White Papers ครบชุด (`docs/ARCHITECTURE-v1.0.md`, `paper/PASADHI-Programming-Language-Benchmark-v1.0.pdf`, `.md`, `.zip`, `README.md`, `docs/DESKTOP.th.md`, `docs/RESEARCH-RELEASES.md`):** เชื่อมโยง White Paper ทั้ง 5 ชุด (Language Benchmark v1.0, PSDI v1.2, Solution/Full Paper v1.1, Docker Fleet Benchmark, Fireworks v1.1) เข้ากับโมดูลโค้ดจริงทุกส่วน
- **วันเวลา:** 2026-12-06 11:30 (Asia/Bangkok)
- **ผลของการแก้ไข:**
  - `cargo +stable-x86_64-pc-windows-gnullvm test` & `--release`: 3 passed, ไบนารี 369 KB (`pasadhi-core.exe`)
  - `clang++ -O3 -std=c++20 -Wall -Wextra` & `pasadhi-kernel.exe self-test`: ผ่าน (`max_f32_err=0.000000`, `max_int8_err=0.000000`, `gemm-f32 256` = 10.48 GFLOP/s, ไบนารี 800 KB)
  - `go test -count=1 ./...` (`transport/pqc` พร้อม `PASADHI_CORE_BINARY` ชี้ไป Rust core): ผ่าน (`ok pasadhi.local/pqc 3.306s`)
  - `pytest` (`test_work`, `test_work_vps`, `test_work_update`, `test_core_runtime`): **18 passed**
  - `check-private-work-memory.py` & `prepare_website_release.py --check`: ผ่านทั้งหมด
  - CISA KEV scan (`known_exploited_vulnerabilities 09-02-2026.csv`, 1,810 รายการ): ไม่พบ KEV สำหรับ Rust/C++/Go/Python stdlib/`psutil`/`zeroconf` (พบเฉพาะ `CVE-2019-15752` ของ Docker Desktop CE บน host)
- **ค้าง/ต่อไป:**
  - หากพร้อมออก Release `v1.0.0` จริง: บิลด์แพ็กเกจ Windows/Linux/macOS/Android + จับภาพ Snapshot UI `v1.0.0` (1024 × 780 PNG) ตาม `/full-push-github` แล้ว merge `gBrnach` → `main` และสร้าง GitHub Release `v1.0.0`

---

## 2026-12-06 11:13 (Asia/Bangkok)
- **หัวข้อการแก้ไข:** เผยแพร่ PASADHI Work v0.2.25 ขึ้น GitHub (`main`, tag `v0.2.25` และ GitHub Release `v0.2.25`) พร้อมฟีเจอร์หน่วยความจำแชตส่วนตัวแบบเข้ารหัส PQC และขยายแค็ตตาล็อกโมเดล VPS
- **วิธีแก้ไข:**
  - รวบรวมการพัฒนา v0.2.25 ทั้งหมด ได้แก่ ระบบหน่วยความจำส่วนตัวต่อ Workspace (`app/work_memory.py`), โหมด PQC Vault ใน RAM (`transport/pqc/memory_vault.go`, `transport/pqc/vault.go`), การสื่อสาร VPS แบบไม่เขียนไฟล์ชั่วคราวและเพิ่ม 7 โมเดลใหม่ในแค็ตตาล็อก (`app/work_vps.py`), ปิดการใช้เครื่องมือไฟล์เมื่อเปิดหน่วยความจำส่วนตัว (`app/work_agent.py`), ส่วนควบคุม UI (`app/work_gui.py`, `app/work_ui/index.html`, `app/work_ui/work.js`), บั๊มเวอร์ชัน (`app/__init__.py`, `android/app/build.gradle`) และเอกสาร (`docs/DESKTOP.th.md`)
  - สร้างแพ็กเกจ `PASADHI-0.2.25-PQC.zip` และ `PASADHI-0.2.25-PQC.tar.gz` ให้ครบชุดเดียวกับ v0.2.24 แล้วรัน `scripts/prepare_website_release.py --version 0.2.25 --verify` เพื่ออัปเดต `web/download/v0.2.25/`, `web/download/latest/`, `README.md`, `web/index.html` และ `web/th/index.html`
  - อัปเดตส่วนสรุปล่าสุดใน `README.md` เป็น v0.2.25 และตรวจความปลอดภัยตามกฎ CVE/KEV (`known_exploited_vulnerabilities 09-02-2026.csv`, 1,810 รายการ) และ CWE-22/59/78/200/312
- **วันเวลา:** 2026-12-06 11:13 (Asia/Bangkok)
- **ผลของการแก้ไข:**
  - `go test -count=1 ./...` (`transport/pqc`): ผ่าน (`ok pasadhi.local/pqc`)
  - `pytest` (`app/test_work.py`, `app/test_work_vps.py`, `app/test_work_update.py`): 13 passed
  - `paper/_build/check/check-private-work-memory.py`: ผ่านครบทุกเคส (PQC store/recall, workspace isolation, tamper rejection, RAM-only IPC)
  - `scripts/prepare_website_release.py --check`: ผ่าน (`Verified 24 download versions, download tables and latest v0.2.25.`)
  - KEV scan: พบ 1 keyword match คือ `CVE-2019-15752` (Docker Desktop CE บน host, PASADHI ไม่ได้ bundle Docker Desktop) และไม่พบ KEV สำหรับ Go stdlib/Python stdlib/psutil/zeroconf
- **ค้าง/ต่อไป:**
  - ตรวจสอบ GitHub Actions workflow (`build` บน tag `v0.2.25`) และหากต้องการพัฒนาต่อบน branch `gBrnach` สามารถ rebase/merge `main` เข้าไปได้
