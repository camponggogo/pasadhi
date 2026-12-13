# AI Update Log

> กฎการบันทึก: เพิ่มรายการใหม่ไว้บนสุดเสมอ และคงประวัติเดิมทั้งหมดไว้

---

## 2026-12-13 18:35 (Asia/Bangkok)
- **หัวข้อการแก้ไข:** อัปเดต [README.md](README.md), Web Landing Page EN/TH ([web/index.html](web/index.html), [web/th/index.html](web/th/index.html), [web/landing.css](web/landing.css)), เผยแพร่ **MatrixFlds3D White Paper (5 หน้า · 2 คอลัมน์)** พร้อมภาพประกอบ 5 รูป และผลทดสอบ/โค้ด [pasadhi_model/](pasadhi_model/) ขึ้น `origin/main` ผ่านเวิร์กโฟลว์ `/full-push-github`
- **วิธีแก้ไข:**
  - เพิ่มงานวิจัย `PASADHI-v1-0.25B-MatrixFlds3D Empirical White Paper` (`paper/PASADHI-v1-0.25B-MatrixFlds3D-White-Paper.pdf`, `.md`, และ `paper/figures/matrixflds3d/fig01..fig05`) และซอร์สโค้ด/เบนช์มาร์ก `pasadhi_model/` ลง `main` โดยระบุสถานะ `weights: null, installable: false` อย่างตรงไปตรงมา และคง `v1.1.5` เป็น Stable GitHub Release ล่าสุด (17 assets ครบทุก OS + สแนปชอต `1024 × 780` รุ่น `v1.1.5`)
  - ปรับตารางบน [web/landing.css](web/landing.css) เป็นโทนสว่าง (#ffffff / #ede5fa / #f8f5fd) อ่านชัดทั้งตารางราคา ทรัพยากร และดาวน์โหลด พร้อมอัปเดตการ์ด White Paper บน [web/index.html](web/index.html), [web/th/index.html](web/th/index.html) และ [README.md](README.md)
- **วันเวลา:** 2026-12-13 18:35 (Asia/Bangkok)
- **ผลของการแก้ไข:**
  - `pytest -q pasadhi_model/test_matrix_flds_3d.py`: `6 passed in 1.74s`
  - `scan_kev.py` (ตรวจซอร์สและ dependencies ทั้งหมด): `Matches found: 0`; Secret scan: `0` hits
  - ตรวจหน้าเว็บผ่าน Headless Chrome (`1280x900` และมือถือ `390x844`): ตารางโทนสว่างคมชัด ไร้ horizontal overflow
- **ค้าง/ต่อไป:**
  - รุ่น `PASADHI-v1-0.25B-MatrixFlds3D` ยังไม่ train LLM weights (`weights: null`)

---

## 2026-12-12 11:28 (Asia/Bangkok)
- **หัวข้อการแก้ไข:** เผยแพร่ GitHub Release `v1.1.5` (17 assets ครบทุก OS) และโปรโมตลิงก์ดาวน์โหลด `v1.1.5` ใน [README.md](README.md), [web/index.html](web/index.html), [web/th/index.html](web/th/index.html) และ [scripts/prepare_website_release.py](scripts/prepare_website_release.py)
- **วิธีแก้ไข:**
  - Trigger และติดตาม GitHub Actions workflow `build` บน tag `v1.1.5` (Run `#48929565806`) จนผ่านครบทุก job (`pqc`, `native-engines`, `android`, `desktop`, `portable`, `download-site`, `release`)
  - ยืนยัน GitHub Release `v1.1.5` (`isDraft: false`, `isPrerelease: false`, 17 assets) และอัปเดตตารางดาวน์โหลด + CTA ใน `README.md`, `web/index.html`, `web/th/index.html` รวมถึงเพิ่ม `'1.1.5'` ใน `PUBLISHED_RELEASES` ของ `scripts/prepare_website_release.py`
- **วันเวลา:** 2026-12-12 11:28 (Asia/Bangkok)
- **ผลของการแก้ไข:**
  - `gh release view v1.1.5` แสดง assets ครบทั้ง Windows (`pasadhi-work.exe`, `pasadhi-cli.exe`), Linux (`tar.gz`, `source`), macOS (`arm64.tar.gz`, `source`), Android (`APK`, `Termux ZIP`) และ `pasadhi-pqc-*`
  - เตรียม commit และ push การอัปเดตลิงก์ล่าสุดขึ้น `origin/main` และตรวจสอบ HTTP status ของ URL หลัก

---

## 2026-12-12 11:20 (Asia/Bangkok)
- **หัวข้อการแก้ไข:** อัปเดต [README.md](README.md), Web Landing Page EN/TH ([web/index.html](web/index.html), [web/th/index.html](web/th/index.html)), สแนปชอต UI จริงรุ่น `v1.1.5` ([pasadhi-work-v1.1.5-windows.png](web/assets/pasadhi-work-v1.1.5-windows.png)) และแพ็กเกจ PyInstaller ([scripts/build_desktop.py](scripts/build_desktop.py)) ตามเวิร์กโฟลว์ `/full-push-github`
- **วิธีแก้ไข:**
  - `scripts/build_desktop.py`: เพิ่ม `--add-data` สำหรับ `pasadhi/app/ai_model_list.csv` เข้าในการ build ทั้ง `pasadhi-work` และ `pasadhi-cli` เพื่อให้ไฟล์ `.exe`/binary แบบ standalone จาก GitHub Actions โหลดรายการ AI Model เข้ารหัส PQC ได้ครบ
  - `web/assets/pasadhi-work-v1.1.5-windows.png`: เปิด PASADHI Work `v1.1.5` ด้วยโปรไฟล์สะอาดที่ขนาดหน้าต่าง `1024 × 780` px ตรวจสอบว่าไม่มี horizontal overflow (`scrollWidth = 1024`) และแสดงเวอร์ชัน `v1.1.5` ชัดเจน ก่อนบันทึกสแนปชอต PNG
  - `README.md`, `web/index.html`, `web/th/index.html`: อัปเดตเนื้อหาและเรื่องราวรุ่น `v1.1.5` (คลัง Open-Weight AI 59 รุ่นเข้ารหัส PQC `AES-256-GCM + SHA3-512 + Ed25519 + ML-KEM-768`, อัปเดตจาก GitHub แบบปักหมุด, วิเคราะห์สเปค CPU/RAM/GPU/TPU พร้อมปุ่มสีเขียวอ่อน/ฟ้าอ่อน/เทา และแก้บั๊กตั้งค่า/Terminal/PDF ภาษาไทย) พร้อมเปลี่ยนภาพสแนปชอตหลักทั้งใน README และเว็บ EN/TH เป็นรุ่น `v1.1.5`
- **วันเวลา:** 2026-12-12 11:20 (Asia/Bangkok)
- **ผลของการแก้ไข:**
  - ตรวจสอบ asset references ใน `web/index.html` (9 รายการ) และ `web/th/index.html` (9 รายการ) ผ่านครบ
  - ตรวจสอบ Responsive บน Headless Edge (`390px` และ `1280px`) ไม่พบ unintended horizontal overflow และภาพ `1024 × 780` ย่อขยายพอดีหน้าจอมือถือ (`356px`)
  - ตรวจสอบ `node --check` บน `web/landing-release.js`, `app/work_ui/work.js`, `app/work_ui/bot_float.js` และสแกน CISA KEV `scan_kev.py` (**0 matches**)
- **ค้าง/ต่อไป:** รัน `pytest` อีกรอบ Push ขึ้น `main` แล้ว tag `v1.1.5` เพื่อสร้างและเผยแพร่ Release assets ครบทุก OS บน GitHub จากนั้นอัปเดตตารางดาวน์โหลดเป็น `v1.1.5` หลัง Release เผยแพร่สำเร็จ.

---

## 2026-12-12 10:45 (Asia/Bangkok)
- **หัวข้อการแก้ไข:** PASADHI Work **v1.1.5** — อัปเกรดคลัง AI Models โลคัลครบทุกค่ายระดับสูง (**59 รุ่น**) ใน `ai_model_list.csv` แบบเข้ารหัส/ลงนาม **PQC** ห้ามแก้ไขจากภายนอก, รองรับอัปเดตลิสต์จาก GitHub, คำนวณสเปค CPU / RAM / GPU / TPU และจัดสีปุ่มตาม Resource (`Install` เขียวอ่อน / `Activate/Active` ฟ้าอ่อน / เกินสเปค สีเทา)
- **วิธีแก้ไข:**
  - `app/work_model_catalog.py` & `scripts/sync_ai_models.py`:
    - รวบรวมและตรวจสอบโมเดล open-weight สำหรับดาวน์โหลดรันบน Local ข้ามค่ายใหญ่ (Google Gemma 3/4 E2B..31B, Alibaba Qwen 3/3.5 0.6B..122B & Qwen3-Coder 30B/480B, OpenAI GPT-OSS 20B/120B, DeepSeek-R1 1.5B..70B & V3.1 671B, Meta Llama 3.2/3.3/Llama 4 Scout & Maverick, Microsoft Phi-4, Mistral/Devstral/Magistral, NVIDIA Nemotron 3 Nano/Super, Z.AI GLM-4.7/5, Cohere Command R/R+, IBM Granite 4, AllenAI OLMo 3, HuggingFace SmolLM2 และ Thai LLMs 8 รุ่น) อ้างอิง `traictory.com/model-list`, `benchlm.ai`, `models.dev` พร้อมตัด `:cloud`/pointer ที่ไม่มี weights ออกทั้งหมด
    - เข้ารหัสและลงนามไฟล์ `ai_model_list.csv` และ `app/ai_model_list.csv` ด้วยรูปแบบ **`PASADHI-PQC-CATALOG-V1`** (`AES-256-GCM` + `SHA3-512` + `Ed25519` asymmetric signature จาก `PASADHI-Authority` นอก git; ฝังเฉพาะ public verifying key ในแอป) และซีลแคชการอัปเดตบนเครื่อง `<config_dir>/ai_model_list.csv.pqc` ด้วย **ML-KEM-768 + AES-256-GCM** (หรือ HKDF-SHA3-512) พร้อม `validate_model_tag` ป้องกันการฉีดโมเดลปลอม/`:cloud`/registry อื่น
    - เพิ่ม `update_catalog_from_github()` ปักหมุด `https://raw.githubusercontent.com/camponggogo/pasadhi/main/app/ai_model_list.csv` ห้าม redirect + anti-downgrade `catalog_seq`, และ `assess_hardware_fit()` ประเมิน CPU cores, RAM (GiB), GPU VRAM, TPU/NPU TOPS และ Disk จาก Share Resource จริง
  - `app/work_vps.py`, `app/work_gui.py`, `app/work_ui/{work.css,work.js}`:
    - โหลด `CATALOG` จาก PQC-verified `ai_model_list.csv`, เพิ่ม API `POST /api/vps-models-update` และปุ่ม `🔄 อัปเดต List จาก GitHub`, แสดงป้ายสถานะ `🔒 PQC Signed`, แถบเตือนสเปค Resource ปัจจุบัน (`#vps-resource-summary`), สเปคแนะนำ CPU/RAM/GPU/TPU ต่อโมเดล และจัดสีปุ่ม: `.btn-install-ready` (เขียวอ่อน), `.btn-activate-ready` (ฟ้าอ่อน), `.btn-model-heavy` (เทา) โดยอัปเดตสีทันทีเมื่อปรับสไลเดอร์ Share Resource
  - **ปรับ Version (`1.1.4` → `1.1.5`):** `app/__init__.py`, `app/work_browser.py`, `app/test_core_runtime.py`, `app/test_work.py` พร้อมเพิ่ม 2 ชุดทดสอบ PQC tamper/tamper-rejection/GitHub update/hardware-fit/UI classes
- **วันเวลา:** 2026-12-12 10:45 (Asia/Bangkok)
- **ผลของการแก้ไข:**
  - `node --check` ผ่านทั้ง `app/work_ui/work.js` และ `app/work_ui/bot_float.js`
  - `pytest` 7 ชุด (`test_work.py`, `test_work_vps.py`, `test_core_runtime.py`, `test_bot_models_workspace.py`, `test_window_icon.py`, `test_group_inventory.py`, `test_work_update.py`): **86 passed in 48.22s** (0 failed, 0 skipped)
  - ตรวจบน Microsoft Edge Headless + CDP (`#settings` เปิดคลังโมเดล 59 รุ่น): `overlap_cols=false`, `total_models=59`, `green_install_btns=9`, `blue_activate_btns=3`, `gray_heavy_btns=51`, `has_update_btn=true`, แสดงคำเตือน `Resource ปัจจุบัน ... รันได้ 8/59 รุ่น` ชัดเจน
- **Security/CVE:** `scan_kev.py` เทียบ `D:\Projects\#CVE\known_exploited_vulnerabilities 09-02-2026.csv` (1,810 records) → **0 matches**. CWE-345/CWE-494/CWE-321/CWE-918: private signing key เก็บนอก repo (`%LOCALAPPDATA%\PASADHI-Authority\catalog-signing.key`), ไฟล์ `ai_model_list.csv` fail-closed เมื่อแก้ไขแม้ 1 ไบต์, GitHub update ปักหมุด `raw.githubusercontent.com/camponggogo/pasadhi` + ป้องกัน downgrade และบล็อก tag `:cloud`/URL.
- **ค้าง/ต่อไป:** Push ขึ้น `origin/main`; หากต้องการแจกจ่ายไฟล์ติดตั้ง `.exe` รุ่น v1.1.5 ให้รัน `scripts/build_windows.py`.

---

## 2026-12-12 04:08 (Asia/Bangkok)
- **หัวข้อการแก้ไข:** Fix bug PASADHI Work v1.1.4 บน `origin/main`: Layout ตั้งค่า Column 1 ซ้อนหลัง Column 2, ติดตั้ง AI Model (manifest sync + streaming + batch), Terminal รองรับ Local PASADHI VPS ใน Interactive Shell จริง, Share Resource Win32 Job Object บน Native Ollama VPS และแก้ระบบอ่าน PDF ภาษาไทย (ASCII85/ToUnicode/PUA/Context/Tools)
- **วิธีแก้ไข:**
  - `app/work_ui/{work.css,work.js,index.html}`: แก้ CSS Grid `.form-stack` (`minmax(0, 1fr)`) + `overflow: hidden` บน `.settings-grid > .plate` + max-width/text-overflow บน `select`/`input`/`.vps-catalog` เพื่อกันคอลัมน์ซ้อนทับ; เพิ่มแถบ batch install โมเดลและตัวเลือกเป้าหมาย `#side-term-target` (`🚀 Local VPS` / `🖥️ OS Workspace`) บน Side Window Terminal Emulator ของ `origin/main` (`aa42b85`).
  - `app/work_vps.py`, `app/shared_ai.py`, `app/work_gui.py`: เพิ่ม `installed_catalog_models()` sync จาก `vps-models/manifests`, `_stream_native_pull()` รายงาน NDJSON progress และ timeout 3600s, `vps-install-batch`, และผูก child `ollama.exe` ของ `_native_ollama_runtime` กับ `shared_ai.attach_process_job()` (Win32 Job Object บังคับ CPU%/RAM%).
  - `app/work_terminal.py`: รวมความสามารถ `target='vps'` (Docker VPS container `--network none` หรือ Native Local VPS env/PATH) เข้ากับ `InteractiveTerminalSession`, `TerminalSessionManager` และ `open_native_os_terminal()` ของ `aa42b85`.
  - `app/work_ocr.py`, `app/work_agent.py`: เพิ่ม `_decompress_pdf_stream()` (`/ASCII85Decode` + `/FlateDecode`), `_parse_tounicode_cmaps()`, hex string ops `<...> Tj/TJ`, `_normalize_extracted_text()` (ล้าง `\uE000-\uF8FF` + รวม `สระอำ`) และกำหนด `num_ctx: 8192`, `repeat_penalty: 1.15`, `stop`, และไม่ส่ง schema 18 tools เมื่อเป็นการอ่าน/สรุปเอกสารแนบโดยตรง.
  - `app/test_work.py`: คงเทสต์ทั้งหมดของ `aa42b85` และเพิ่ม 4 เทสต์ใหม่ (`test_pdf_pure_python_tounicode_ascii85_and_pua_cleanup`, `test_interactive_terminal_vps_target_env_and_docker_option`, `test_vps_batch_install_and_manifest_reconciliation`, `test_work_agent_pdf_qa_sets_num_ctx_stop_and_omits_tools`).
- **วันเวลา:** 2026-12-12 04:08 (Asia/Bangkok)
- **ผลของการแก้ไข:** ยืนยัน `node --check` (`work.js`, `bot_float.js`), KEV CVE scan (0 matches จาก 1,810 records), และ `pytest` 6 ชุด (`test_work.py`, `test_work_vps.py`, `test_core_runtime.py`, `test_bot_models_workspace.py`, `test_window_icon.py`, `test_group_inventory.py`) ผ่านทั้งหมด **78 passed** ใน 38.41s บน `main` หลังรวมกับ `aa42b85` แล้ว push ขึ้น `origin/main`.
- **Security/CVE:** `scan_kev.py` กับ `D:\Projects\#CVE\known_exploited_vulnerabilities 09-02-2026.csv` (1,810 records) → 0 matches; คง Docker `--network none` + `--cap-drop ALL`, session/origin guard, destructive command guardrail และล้าง `PASADHI_SESSION`/`PASADHI_TOKEN` จาก subprocess env.
- **ค้าง/ต่อไป:** รัน `scripts/build_windows.py` เพื่อ rebuild `.exe` เมื่อพร้อมออก release binary ใหม่.

---

## 2026-12-11 13:03 (Asia/Bangkok)
- **หัวข้อการแก้ไข:** อัปเกรด Side Window (`Terminal จริงของ OS`, `เปิดไฟล์/Workspace ใน VS Code`, `Tab Browser เปิดใน OS Browser`, `📸 Capture to Chat`) และอัปเกรดการวาง Clipboard ใน Chat (`Text`, `Image`, `URL`)
- **วิธีแก้ไข:**
  - `app/work_terminal.py`:
    - เพิ่ม `detect_os_shells()` ดึง Shell จริงที่ติดตั้งบน OS (`pwsh 7+`, `powershell`, `cmd`, `bash`, `sh`, `zsh`) และตรวจสอบ Native Terminal ของ OS (`wt`/`Terminal.app`/`gnome-terminal` เป็นต้น)
    - เพิ่ม `InteractiveTerminalSession` และ `TerminalSessionManager` รัน Interactive Shell แบบ Stateful (จำกัดสูงสุด 6 session, ป้องกัน destructive command และบังคับสิทธิ์ `terminal_permissions`) พร้อม `open_native_os_terminal()`
    - เพิ่ม `detect_vscode()`, `open_in_vscode()` (เปิดไฟล์/โฟลเดอร์ Workspace ใน VS Code โดยเช็ค symlink และใช้ `shell=False`), `detect_os_browsers()` และ `open_in_os_browser()` (บังคับ allowlist เฉพาะ `http://` และ `https://` ป้องกัน `javascript:`/`file://`)
  - `app/work_gui.py`:
    - ผูก `TerminalSessionManager` เข้ากับ `Workspace` (ปิดเซสชันอัตโนมัติใน `Workspace.close()`), เพิ่ม API `GET /api/side-tools`, `GET /api/terminal-session/poll`, `POST /api/terminal-session/{start,input,close}`, `POST /api/terminal-open-native`, `POST /api/open-vscode`, `POST /api/open-os-browser` พร้อมบันทึก Encrypted Audit Log
    - เพิ่มข้อมูล `attachment`, `workspace_path`, `openable_in_vscode` ใน `preview_file()` และเปิด CSP `frame-src` สำหรับ Live Frame
  - `app/work_ui/index.html`, `app/work_ui/work.css`, `app/work_ui/work.js`:
    - เปลี่ยน Side Window Tab `Terminal` เป็น Terminal Emulator จริงที่เชื่อมต่อ Interactive Shell ของ OS พร้อมปุ่ม `🖥 เปิด OS Terminal`, ประวัติคำสั่ง (`↑/↓`), `Ctrl+L` ล้างจอ และเก็บ Compiler ไว้ใน Drawer
    - เพิ่มปุ่ม `📝 เปิดไฟล์นี้ใน VS Code` / `📁 เปิด Workspace ใน VS Code` ใน Side Viewer, เพิ่ม Tab `🌐 Browser` (พร้อม Safe Reader / Live Frame และปุ่มเปิดใน Browser ของ OS ทั้งใน Side Window และหน้า Browser หลัก), เพิ่มปุ่ม `📸 Capture to Chat` จับภาพ Canvas/Image/Video/Terminal/Viewer/Browser เป็น `.png` แนบเข้าช่อง Chat ทันที
    - อัปเกรด `onpaste` และปุ่ม `📋 วาง Clipboard` รองรับทั้ง Text, Image (จาก Clipboard Screenshot/Items ที่ไม่มีชื่อไฟล์) และ URL (`text/plain`, `text/uri-list`, `<a href>`) พร้อมแสดงใน `#chat-url-bar`
  - `app/test_work.py`: เพิ่ม 4 ชุดทดสอบ (`test_detect_os_shells_vscode_and_os_browsers`, `test_interactive_terminal_session_manager_lifecycle`, `test_workspace_side_tools_vscode_browser_and_terminal_session_api`, `test_side_window_capture_and_clipboard_ui_elements_present`)
- **วันเวลา:** 2026-12-11 13:03 (Asia/Bangkok)
- **ผลของการแก้ไข:**
  - **CVE / CISA KEV Audit:** สแกนด้วย `scan_kev.py` เทียบ `D:\Projects\#CVE\known_exploited_vulnerabilities 09-02-2026.csv` (1,810 records) → **0 matches**; ตรวจ scheme allowlist (`http`/`https` เท่านั้น) ใน `open_in_os_browser`, ป้องกัน Symlink และไม่ใช้ `shell=True` ใน `open_in_vscode` / `InteractiveTerminalSession`
  - **Tests & Syntax:** `node --check` ผ่านทั้ง `work.js` และ `bot_float.js`; ตรวจรวมหลัง rebase บน `origin/main` ครบทุกชุดทดสอบ
- **ค้าง/ต่อไป:**
  - Push ขึ้น `origin/main` และอัปเดต tag `v1.1.4` เพื่อทริกเกอร์ GitHub Actions Release Build

---

## 2026-12-07 19:31 (Asia/Bangkok)
- **หัวข้อการแก้ไข:** Worker List ไม่แสดง UI รายการกลุ่มเมื่อไม่พบ LAN announcement หรือ Coordinator timeout แม้ dropdown ยังมีโปรไฟล์.
- **วิธีแก้ไข:** เพิ่ม local-only `profile_summaries()` แบบเลือกคืนเฉพาะ metadata ที่จำเป็น และแนบ `profiles` ใน `/api/fleet-groups` (ยังเก็บ `groups` เดิมเพื่อ compatibility). UI รวม saved profiles + discovered endpoints + local broadcasts, แสดง count/empty state ชัดเจน และ deduplicate ตาม ID/host/port เพื่อไม่ซ่อนกลุ่มชื่อเดียวคนละ endpoint. Scan ว่างหรือ TCP failure ไม่ล้าง saved group cards. กลุ่มที่เลือกยังคงชื่อและมีปุ่มลองเชื่อมต่อใหม่; ระบุแยกว่าพบประกาศ / ยังไม่พบประกาศ / ติดต่อ Coordinator ไม่ได้ โดยไม่อ้างว่าออนไลน์จาก announcement อย่างเดียว.
- **วันเวลา:** 2026-12-07 19:31 (Asia/Bangkok).
- **ผลของการแก้ไข:** `node --check app/work_ui/work.js` ผ่าน; pytest ชุด Group Inventory/Bot Models/Work/VPS/Update/Core/Icon รวม **76 passed**. ทดสอบ metadata ไม่มี key/token, ไม่ query Coordinator ระหว่างอ่าน inventory, HTTP inventory ยังคืนโปรไฟล์เมื่อ fleet timeout, UI คง cards หลัง empty scan/timeout และกลุ่ม ID ซ้ำต่าง endpoint. ตรวจ browser จริงใน preview แยก: จำลอง saved groups abcd/ccc/wapakpetch, ccc timeout ที่ 192.168.1.47:9443, กดค้นหาแล้ว discovery ว่าง ยังแสดงครบ 3 การ์ดกับปุ่มลองเชื่อมต่อใหม่. ไม่แตะโปรไฟล์จริงหรือเปลี่ยน firewall.
- **Security/CVE:** review ตามสกิล cve ใช้ KEV snapshot เดิม `known_exploited_vulnerabilities 09-02-2026.csv` (mtime 2 ธันวาคม 2026). ไม่มี dependency/runtime หรือ network exposure ใหม่. CWE-200: ไม่คืน cert/key/token หรือ raw profile; CWE-79: render metadata ด้วย textContent; session/origin guard เดิมยังครอบ API และเส้นทาง join ของ saved/discovered groups ยังใช้ validator เดิม. เป็น review เฉพาะโค้ด ไม่ใช่การยืนยัน patch level ของ runtime ทั้งเครื่อง.
- **ไฟล์/หลักฐาน:** `app/work_fleet.py`, `app/work_gui.py`, `app/work_ui/{index.html,work.js}`, `app/test_group_inventory.py`.
- **ค้าง/ต่อไป:** แก้ UI ไม่ให้รายการหายแล้ว; สาเหตุ TCP 9443 timeout บนเครื่องจริงยังไม่ได้ยืนยัน/แก้ในรอบนี้. คงเวอร์ชัน 1.1.4; binary release assets เดิมยังไม่ rebuild. งานค้างอื่นไม่ถูกทับ.

---

## 2026-12-07 18:55 (Asia/Bangkok)
- **หัวข้อการแก้ไข:** เลือก AI Model แยกอิสระต่อ Bot / ติดตั้งโมเดลกลางในหน้า AI Bots และตั้ง default Workspace ใต้ home ของผู้ใช้ทุก OS พร้อมโหลด custom path ที่บันทึกไว้ก่อนเสมอ.
- **วิธีแก้ไข:** เพิ่ม dropdown ในหน้าสั่งงานและจัดการ Bot, endpoint `/api/bot-model` ที่ผ่าน session/origin guard เดิม และบันทึกเฉพาะ model ของ Bot เป้าหมาย. ค่าโมเดลว่างหมายถึงใช้โมเดลกลางและล้าง override เดิมได้จริง. งาน Bot อิสระและภารกิจทีม verify โมเดลที่เลือกโดยไม่สลับ active model กลาง. เพิ่มคลังเลือก/Install/รีเฟรชโมเดลจาก allowlist เดิมในหน้าเดียวกัน และรายงานสถานะติดตั้งทั้งสองหน้า. Workspace default ใช้ `Path.home()/PASADHI_Workspace`; server profile มีลำดับเหนือ browser session cache, ปิดช่อง path จนโหลดค่าเสร็จ, บันทึกภายใต้ config lock, ปฏิเสธ relative/null/เกินขนาด และไม่ fallback ไป config เมื่อ custom directory หาไม่พบ. เพิ่ม README และคู่มือ Desktop ภาษาไทย.
- **วันเวลา:** 2026-12-07 18:55 (Asia/Bangkok).
- **ผลของการแก้ไข:** `node --check app/work_ui/work.js` ผ่าน; pytest ชุด Work/VPS/Update/Core/Icon และเทสต์ใหม่รวม **73 passed**. ครอบคลุม parallel Bot ใช้คนละโมเดลโดยไม่เปลี่ยน shared model, เปลี่ยนกลับไปใช้ shared, persistence ข้าม Workspace instance, install allowlist/unknown-tag rejection, HTTP 403 เมื่อไม่มี session และ default/custom path. ตรวจ UI จริงผ่าน preview loopback แยก: ตั้งน้องหมึกเป็น Qwen โดย Lead Code Engineer ไม่เปลี่ยน, กลับมาเลือกน้องหมึกแล้วได้ค่าเดิม, มีปุ่ม Install สำหรับรายการยังไม่ติดตั้ง, default path แสดง home ของ Windows, เปลี่ยน custom path แล้ว reload ยังได้ค่าเดิม. Preview ใช้ installed-model fixtures เท่านั้น ไม่ได้ดาวน์โหลดโมเดล/ทำ inference จริง. ทดสอบบน Windows; Linux/macOS ใช้ Path.home เดียวกันแต่ไม่ได้ทำ native UI test ในรอบนี้.
- **Security/CVE:** ใช้สกิล cve และ KEV `D:\Projects\#CVE\known_exploited_vulnerabilities 09-02-2026.csv` (mtime 2 ธันวาคม 2026, 1,810 records): query Ollama ไม่มี KEV candidate. ตรวจ official CVE-2024-37032 (PUBLISHED; กระทบ Ollama ก่อน 0.1.34); ไม่เปลี่ยน dependency/runtime และยังไม่ยืนยัน native Ollama version ของเครื่องปลายทาง จึงไม่อ้างว่า audit runtime ครบถ้วน. CWE-20/22/306: ปฏิเสธ URL scheme/ชื่อโมเดลผิดรูปแบบ, ใช้ catalog/install transport เดิม, ทดสอบ auth guard ของ endpoint ใหม่, ไม่เพิ่มการเปิดพอร์ตหรือสิทธิ์ Workspace โดยอัตโนมัติ. อ้างอิง https://cveawg.mitre.org/api/cve/CVE-2024-37032 .
- **ไฟล์/หลักฐาน:** `app/work_agents_org.py`, `app/work_gui.py`, `app/work_ui/{index.html,work.js}`, `app/test_bot_models_workspace.py`, `README.md`, `docs/DESKTOP.th.md`.
- **ค้าง/ต่อไป:** คง DESKTOP_VERSION 1.1.4; source main รับการปรับปรุงนี้ แต่ไม่ได้ rebuild/เปลี่ยน tag ของ binary release เดิม. งาน Terminal/VS Code/OS Browser/Capture to Chat ที่ค้างใน checkout เดิมไม่ถูกทับหรือรวมมาในงานนี้.

---

## 2026-12-07 18:35 (Asia/Bangkok)
- **หัวข้อการแก้ไข:** Windows startup hotfix: `System.ArgumentException: Argument 'picture' must be a picture that can be used as a Icon` เมื่อรัน source checkout v1.1.4 (`f6cbbe1`).
- **วิธีแก้ไข:** `app/work_window.py` เลือกและตรวจรูปแบบ ICO ก่อนส่ง `webview.start(icon=...)` บน Windows; ไม่ส่ง PNG เข้า WinForms `System.Drawing.Icon`. ไอคอนหาย/เสีย/PNG ปลอมเป็น ICO ให้ใช้ไอคอนเริ่มต้นของ backend แทน. Linux คง PNG และ macOS ใช้ bundled/dock icon. ไม่เพิ่ม dependency, network listener หรือสิทธิ์. แยก checkout hotfix เพื่อไม่แตะงานค้าง Terminal/Clipboard.
- **วันเวลา:** 2026-12-07 18:35 (Asia/Bangkok).
- **ผลของการแก้ไข:** ทำซ้ำ error เดิมด้วย System.Drawing.Icon(PNG) ได้; ICO ที่เลือกโหลดผ่านบน runtime ผู้ใช้ (pywebview 6.2.1, pythonnet 3.2.1, Pillow 13.0.0). เปิด hidden EdgeChromium/WinForms จริง รับ loaded event และปิดปกติ. `pytest app/test_window_icon.py app/test_work.py app/test_work_vps.py app/test_work_update.py app/test_core_runtime.py`: 67 passed. เทสต์แรกพบ Android tracked assets ถูก sparse checkout ข้าม; restore เฉพาะ assets จาก HEAD แล้วรันซ้ำผ่าน โดยไม่แก้ Android source.
- **Security/CVE:** CWE-20/CWE-248: ตรวจ format ของ bundled icon ก่อนข้าม native UI-thread boundary, ทดสอบ missing/corrupt/disguised PNG. ใช้ CISA KEV `D:\Projects\#CVE\known_exploited_vulnerabilities 09-02-2026.csv` (แก้ไขล่าสุด 2 ธันวาคม 2026; 1,810 records); scoped queries pywebview/pythonnet/Pillow ไม่พบ candidate. Reviewed upstream pywebview security page (ไม่มี published advisories ที่หน้าเพจ) และ API icon formats. Broad project scan มี .NET candidates; ตรวจ official CVE Services record CVE-2024-29059 (PUBLISHED) แต่ยังไม่ยืนยัน Windows/.NET patch level จึงไม่อ้างว่า runtime ทั้งระบบปลอด CVE. ไม่มีการอัปเดต dependencies ใน hotfix นี้.
- **หลักฐาน/อ้างอิง:** `app/test_window_icon.py`; https://pywebview.flowrl.com/api/ ; https://github.com/r0x0r/pywebview/security ; https://cveawg.mitre.org/api/cve/CVE-2024-29059 .
- **ค้าง/ต่อไป:** งาน Terminal จริง / VS Code / OS Browser / Capture to Chat / clipboard ใน checkout เดิมยังคงอยู่ ไม่รวมใน hotfix นี้. Binary release assets เดิมยังไม่ถูก rebuild; source startup รับ hotfix ผ่าน main.

---

## 2026-12-07 12:42 (Asia/Bangkok)
- **หัวข้อการแก้ไข:** อัปเกรดระบบ **คะแนนและการจัดอันดับ AI Bot (Leaderboard มากไปหาน้อย)**: ฐานเริ่มต้น `0` ทุกตัว + โบนัสตามลำดับชั้น (`+0`, `+10`, `+100`, `+100`), ทำงานสำเร็จ `+1`, ได้รับคำชม `+1`, โดนดุ `-1`
- **วิธีแก้ไข:**
  - `app/work_agents_org.py`:
    - กำหนด `base_score = 0` ทุกตัว + `rank_bonus` ตามลำดับชั้น (`member: +0`, `team_lead: +10`, `executive: +100`, `committee: +100`, `user_appointed: +100`) และคำนวณคะแนนรวม `score = rank_bonus + earned_score`
    - เพิ่ม `adjust_bot_score()` และ `detect_feedback_sentiment()`: มอบ `+1` ทุกครั้งที่ทำงานสำเร็จ (`task_success`) หรือได้รับคำชม (`praise`), หัก `-1` เมื่อโดนดุ (`scold`) พร้อมตรวจจับคำชม/คำดุอัตโนมัติในคำสั่งผู้ใช้
    - ปรับ `snapshot()` เรียงอันดับ Bot และ `leaderboard` จากคะแนนมากไปหาน้อย (`rank_position` `#1, #2, #3...`)
  - `app/work_gui.py`: เพิ่ม `POST /api/bot-score` พร้อมบันทึก Encrypted Activity Audit Log และส่ง `rank_position` ใน `GET /api/bot-profile/<id>`
  - `app/work_ui/index.html`, `app/work_ui/work.js`, `app/work_ui/bot_float.html`, `app/work_ui/bot_float.js`: แสดงเหรียญอันดับ (`🥇 #1, 🥈 #2, 🥉 #3`), รายละเอียดคะแนน และปุ่ม `👍 ชม (+1)` / `👎 ดุ (-1)` ทั้งในโปรแกรมหลักและหน้าต่างแอปน้องหมึกลอยแยก
  - `app/test_work.py`: เพิ่ม `test_bot_scoring_rank_tiers_praise_scold_and_leaderboard_order`
- **วันเวลา:** 2026-12-07 12:42 (Asia/Bangkok)
- **ผลของการแก้ไข:**
  - **CVE / CISA KEV Audit:** สแกนด้วย `scan_kev.py` เทียบ `D:\Projects\#CVE\known_exploited_vulnerabilities 09-02-2026.csv` (1,810 records) → **0 matches**; ตรวจ allowlist action (`task_success`/`praise`/`scold`) และบันทึก Audit Log ครบ
  - **Tests:** `pytest` ผ่าน **61/61**, `node --check` ผ่านทั้ง `work.js` และ `bot_float.js`
  - Commit บน `main`, push ขึ้น `origin/main` และอัปเดต tag `v1.1.4` กระตุ้น GitHub Actions All-OS Release Build
- **ค้าง/ต่อไป:**
  - รอ GitHub Actions Release Build ของ tag `v1.1.4` อัปเดตไบนารีทุก OS ขึ้นหน้า Release

---

## 2026-12-07 12:34 (Asia/Bangkok)
- **หัวข้อการแก้ไข:** สร้างระบบ **Independent Floating Bot App & Profile** — ค่าเริ่มต้นเป็นตัวการ์ตูนปลาหมึกน่ารักตาโตหัวโตตัวกลมหนวด 8 เส้นเคลื่อนไหวอิสระหลากสี ปรับสีเอง/แทรก `.png` `.gif` `.obj` ได้, ลอยเป็นแอปแยกนอก App แม่, ทำงานอิสระรายงานผลเฉพาะหัวหน้าทีมและ User เท่านั้น (เว้นแต่ถูกสั่งให้ไปคุยกับ Bot อื่น), และรับคำสั่งเสียงด้วยการเรียกชื่อ (Wake-Word) หรือพิมพ์จาก Main Program
- **วิธีแก้ไข:**
  - `app/work_agents_org.py`:
    - เพิ่ม Profile อิสระประจำ Bot ทุกตัว (`OCTOPUS_PALETTES` 6 ชุดสี + กำหนดสีหัว/ตัว/แก้ม/หนวดทั้ง 8 เส้นเอง + `wake_words` + `avatar_type` `octopus|png|gif|obj` + `report_only_to_lead_and_user=True`) และ Starter Bot `bot-octo` (`น้องหมึก (Octo)`)
    - เพิ่ม `save_bot_avatar()` / `avatar_path()` รองรับอัปโหลด `.png`, `.gif`, `.obj` (allowlist + max 16 MB + ป้องกัน symlink/traversal)
    - เพิ่ม `run_independent_command()` บังคับนโยบายรายงานผลอิสระเฉพาะหัวหน้าทีม (`resolve_team_lead`) และ `User` เท่านั้น (ไม่สื่อสารกับ Bot อื่นโดยพลการ) ยกเว้นเมื่อถูกสั่งให้คุยกับ Bot อื่นอย่างชัดเจนผ่าน `talk_to_bot_ids` หรือคำสั่งระบุชื่อ Bot
  - `app/work_bot_window.py`: สร้างตัวเปิดแอปหน้าต่างลอยแยกอิสระนอก App แม่ (`frameless`, `on_top`, `transparent`, `easy_drag` ผ่าน `pywebview` พร้อม fallback เป็น Chrome/Edge `--app` floating window)
  - `app/work_ui/bot_float.html`: สร้างหน้าต่าง Bot ลอยแยกพร้อม Canvas แอนิเมชัน 60fps ตัวการ์ตูนปลาหมึกตาโตกะพริบตาและมองตามเมาส์ + หนวด 8 เส้นขยับอิสระหลากสี, รองรับแสดงผล `.png`/`.gif` และโมเดล 3D `.obj` หมุนได้, ระบบ Wake-Word Voice Recognition ฟังเสียงเรียกชื่อไทย/อังกฤษ + TTS ตอบกลับ + ซิงก์คำสั่งจาก Main Program แบบสด ๆ
  - `app/work_gui.py`: เพิ่มเส้นทาง `GET /bot/<id>`, `GET /api/bot-profile/<id>`, `GET/POST /api/bot-avatar`, `POST /api/bot-launch`, `POST /api/bot-command` พร้อมบันทึก Encrypted Audit Log
  - `app/work_ui/index.html`, `app/work_ui/work.css`, `app/work_ui/work.js`: เพิ่มตัวแต่งสีปลาหมึกพร้อมพรีวิวขยับหนวดสด ๆ, อัปโหลด `.png`/`.gif`/`.obj`, ปุ่ม `🐙 ลอยนอก App` และแผงสั่งงาน Bot อิสระจากโปรแกรมหลัก
  - `app/test_work.py`: เพิ่ม `test_independent_octopus_bot_profile_avatars_and_strict_lead_user_reporting`
- **วันเวลา:** 2026-12-07 12:34 (Asia/Bangkok)
- **ผลของการแก้ไข:**
  - **CVE / CISA KEV Audit:** สแกนด้วย `scan_kev.py` เทียบ `D:\Projects\#CVE\known_exploited_vulnerabilities 09-02-2026.csv` (1,810 records) → **0 matches**; ตรวจ allowlist avatar `.png/.gif/.obj`, strict hex color regex, loopback-only floating URL และ reporting isolation ผ่านครบ
  - **Tests:** `pytest` ผ่าน **60/60**, `node --check app/work_ui/work.js` **OK**, ตรวจภาพหน้าต่างแอป Bot ปลาหมึกลอยแยกจริงแล้ว
  - Commit บน `main`, push ขึ้น `origin/main` และอัปเดต tag `v1.1.4` กระตุ้น GitHub Actions All-OS Release Build
- **ค้าง/ต่อไป:**
  - รอ GitHub Actions Release Build ของ tag `v1.1.4` อัปเดตไบนารีทุก OS ขึ้นหน้า Release (~6 นาที)

---

## 2026-12-07 12:19 (Asia/Bangkok)
- **หัวข้อการแก้ไข:** แก้บั๊ก **Workspace และโมเดล AI ไม่จำค่าเมื่อปิดเปิดโปรแกรมใหม่** — บันทึกถาวรลง `config.json` (`work_profile`) และแก้ race condition ตอนโหลดรายการโมเดล
- **วิธีแก้ไข:**
  - `app/work_gui.py`: เพิ่ม `Workspace.work_profile()` และ `Workspace.save_work_profile()` บันทึกค่า `workspace`, `model`, `whisper_model`, `whisper`, `language` แบบ atomic ลง `config.json['work_profile']` พร้อมตรวจสอบ null-byte/ความยาว, เพิ่ม API `GET/POST /api/work-profile`, ส่งคืน `work_profile` ใน `GET /api/settings`, และรองรับบันทึกควบคู่ใน `POST /api/settings`
  - `app/work_ui/work.js`: เพิ่ม `applyWorkProfile()` และ `persistWorkProfile()` บันทึกอัตโนมัติทันทีเมื่อแก้ไขพาธ Workspace, เลือกโมเดลใน Settings หรือเลือกโมเดลจากหน้าแชต (`#preset`), Activate โมเดล VPS, ส่งข้อความแชต หรือกดบันทึกตั้งค่า พร้อมจัดลำดับ boot ให้โหลด `api('settings')` → `applyWorkProfile()` ก่อนเรียก `api('vps-models')` และ `refreshModels()` เพื่อไม่ให้รายการโมเดลที่โหลดทีหลังทับค่าที่ผู้ใช้บันทึกไว้
  - `app/test_work.py`: เพิ่ม `test_workspace_and_model_settings_persist_across_restarts` จำลองปิดเปิดโปรแกรมใหม่ด้วย instance ใหม่และยืนยันว่าค่า `workspace` และ `model` ถูกกู้คืนครบถ้วน
- **วันเวลา:** 2026-12-07 12:19 (Asia/Bangkok)
- **ผลของการแก้ไข:**
  - **CVE / CISA KEV Audit:** สแกนด้วย `scan_kev.py` เทียบ `D:\Projects\#CVE\known_exploited_vulnerabilities 09-02-2026.csv` (1,810 records) → **0 matches**; ตรวจปฏิเสธ null-byte injection และบันทึก Encrypted Audit Log ทุกครั้งที่เปลี่ยน `work_profile`
  - **Tests:** `pytest` ผ่าน **59/59**, `node --check app/work_ui/work.js` **OK**
  - Commit บน `main`, push ขึ้น `origin/main` และอัปเดต tag `v1.1.4` กระตุ้น GitHub Actions All-OS Release Build
- **ค้าง/ต่อไป:**
  - ผู้ใช้ที่ติดตั้งแล้วสามารถกดปุ่ม **Update** ในแอป หรือรัน `git pull` เพื่อรับการแก้ไขนี้ได้ทันที

---

## 2026-12-07 11:51 (Asia/Bangkok)
- **หัวข้อการแก้ไข:** เพิ่ม **สิทธิ์รัน Terminal / PowerShell / Command & Compiler ทุกภาษา (22 ภาษา)**, **หน้าต่าง Side Window** (แสดงรูปภาพ, เว็บ, วิดีโอ/เสียง, PDF, TXT, MD, Word, Excel, PowerPoint, โค้ด, **CAD & 3D Models แบบหมุน/ซูม 3 มิติ** และ Terminal/Compiler), **Default Skills ครบ 19 ชุด (4 มาตรฐานบังคับ CVE / PDPA / การเข้ารหัสสูงสุด / กฎหมาย + 15 Default Skills จากเครื่องนี้) พร้อมล็อกสิทธิ์ Admin**, **Encrypted Activity Audit Log ระดับสูงสุด** และ **ดับเบิ้ลคลิกหัวโปรแกรมขยายหน้าต่างเต็มจอทันที**
- **วิธีแก้ไข:**
  - `app/work_terminal.py`: สร้างโมดูลควบคุมสิทธิ์ Terminal/PowerShell/CMD/Bash และ Polyglot Compiler 22 ภาษา (`python`, `javascript`, `typescript`, `c`, `cpp`, `rust`, `go`, `java`, `csharp`, `php`, `ruby`, `perl`, `lua`, `zig`, `dart`, `swift`, `kotlin`, `r`, `julia`, `powershell`, `bash`, `batch`) พร้อมตัวป้องกันคำสั่งทำลายระบบหลัก (destructive guardrail), workspace cwd containment, timeout สูงสุด 120 วินาที และการข้าม `WindowsApps\python3.exe` stub บน Windows
  - `app/work_audit.py`: สร้างระบบ **Encrypted Activity Audit Log** (`activity-audit.enc.jsonl`) เข้ารหัสก่อนเขียนลงดิสก์ด้วย machine key (`0600`) + ML-KEM-768 fingerprint binding + HKDF-SHA-256 + AES-256-GCM/CTR-HMAC + SHA-256 Hash Chain ตรวจจับการแก้ไขย้อนหลัง และ `AdminGovernor` ใช้รหัสผ่าน Admin แบบ `PBKDF2-HMAC-SHA256` 200,000 รอบ + constant-time verify
  - `app/work_skills.py`: เพิ่ม Default Skills ครบ 19 ชุด (4 มาตรฐานบังคับ `cve-security-standard`, `pdpa-privacy-standard`, `max-encryption-standard`, `legal-compliance-standard` + 15 Default Skills จากเครื่องนี้) พร้อมล็อกสิทธิ์ไม่ให้ลบหรือปิดได้หากไม่ได้ยืนยันสิทธิ์ Admin
  - `app/work_agent.py`: เพิ่ม `TERMINAL_TOOLS` (`run_terminal`, `run_compiler`) ให้ AI ใช้งานเมื่อเปิดสิทธิ์ในตั้งค่า
  - `app/work_gui.py`: เพิ่ม API `/api/terminal-status`, `/api/terminal-permissions`, `/api/terminal-run`, `/api/compiler-run`, `/api/admin-status`, `/api/admin-auth`, `/api/default-skill-toggle`, `/api/audit-logs`, `/api/preview-file` (รองรับ Word `.docx`, Excel `.xlsx`/`.csv`, PowerPoint `.pptx`, PDF+OCR, CAD/3D `.stl/.obj/.ply/.dxf/.step/.gltf`), เสิร์ฟ MIME type จริงบน `/api/file/...` และบันทึก Encrypted Audit Log ทุกกิจกรรมสำคัญ
  - `app/work_ui/index.html`, `app/work_ui/work.css`, `app/work_ui/work.js`: เพิ่มปุ่ม `◨ Side Window` และ split-pane `<aside id="side-window">` พร้อมตัวแสดงผลครบทุกไฟล์ + Interactive HTML5 Canvas 3D/CAD Orbit Viewer + แท็บ Terminal/Compiler, เพิ่มแผงตั้งค่า Terminal/Admin/Default Skills/Encrypted Audit Logs และเพิ่ม `dblclick` บน `#app-titlebar` เพื่อขยายหน้าต่างเต็มจอ/ย่อกลับทันที
  - `app/test_work.py`: เพิ่ม 3 test ใหม่ (`test_terminal_compiler_permissions_and_guardrails`, `test_side_window_preview_docs_office_cad_3d_web`, `test_default_skills_admin_lock_and_encrypted_audit_chain`)
  - จับภาพหน้าจอจริง `web/assets/pasadhi-work-v1.1.4-windows.png` (`1024 × 780`) ใหม่ และอัปเดต `README.md`, `web/index.html`, `web/th/index.html`
- **วันเวลา:** 2026-12-07 11:51 (Asia/Bangkok)
- **ผลของการแก้ไข:**
  - **CVE / CISA KEV Audit:** สแกนด้วย `scan_kev.py` เทียบ `D:\Projects\#CVE\known_exploited_vulnerabilities 09-02-2026.csv` (1,810 records) → **0 matches**; ตรวจ PBKDF2 200k, Encrypted Audit Log ไร้ plaintext บนดิสก์, Hash Chain Tamper Detection, Terminal destructive guardrails และ Admin override lock ผ่านครบ
  - **Tests:** `pytest` ผ่าน **58/58**, `node --check app/work_ui/work.js` **OK**, `README.md` **0 Thai chars**
  - Commit บน `main`, push ขึ้น `origin/main` และอัปเดต tag `v1.1.4` กระตุ้น GitHub Actions All-OS Release Build
- **ค้าง/ต่อไป:**
  - รอ GitHub Actions Release Build ของ tag `v1.1.4` คอมไพล์ไบนารีทุกแพลตฟอร์มอัปโหลดขึ้นหน้า Release (~7 นาที)

---

## 2026-12-07 11:36 (Asia/Bangkok)
- **หัวข้อการแก้ไข:** เพิ่ม **Drag & Drop Multi-Files บนช่องแชต** (อ่านเอกสาร, โค้ด, Office `.docx/.xlsx/.pptx`, PDF/OCR, รูปภาพ, เสียง และวิดีโอ ได้พร้อมกันสูงสุด 12 ไฟล์) และ **อ่านเนื้อหาจาก URL/Link ที่วางในแชต** เพื่อรวมบริบทดำเนินการตาม Prompt ต่อเนื่องเป็นชุดเดียวกัน
- **วิธีแก้ไข:**
  - `app/work_gui.py`:
    - ขยาย allowlist ไฟล์ที่แนบได้ (`IMAGE_UPLOADS`, `AUDIO_UPLOADS`, `VIDEO_UPLOADS`, `OFFICE_UPLOADS`, `TEXT_UPLOADS`, `.pdf`) พร้อมจำกัดขนาด body (`64 MiB`), จำนวนไฟล์ต่อครั้ง (`MAX_CHAT_ATTACHMENTS = 12`), จำนวน URL ต่อครั้ง (`MAX_CHAT_URLS = 5`) และ zip-bomb guard (`MAX_OFFICE_XML_BYTES`)
    - เพิ่ม `extract_urls_from_text()`, `extract_office_text()`, `probe_media_duration()`, `extract_video_frame()` และ `Workspace.prepare_chat_inputs()` ที่อ่านเอกสาร/โค้ด/Office/PDF OCR/รูปภาพ (ส่งเข้า vision + OCR)/เสียง (Whisper transcript หรือ WAV/ffprobe metadata)/วิดีโอ (ดึง keyframe เข้า vision + ถอดเสียงถ้ามี ffmpeg/Whisper) และดึงเนื้อหา URL ผ่าน `browse_url()` (SSRF-safe) มารวมเป็นบริบทเดียวส่งต่อให้ `work_agent.chat()` ทำงานต่อเนื่องตาม Prompt ในครั้งเดียว
  - `app/work_ui/index.html`, `app/work_ui/work.css`, `app/work_ui/work.js`:
    - เพิ่ม Dropzone overlay (`#drop-overlay`), รองรับ Drag & Drop หลายไฟล์หรือวางลิงก์เว็บลงบน `#chat-form`, รองรับ `Ctrl+V` วางภาพ/ไฟล์จาก Clipboard, และปุ่มเลือกหลายไฟล์ (`multiple`)
    - เพิ่มแถบชิปไฟล์แนบ (`#attachments-tray`) แสดงไอคอนตามประเภทไฟล์ ขนาดไฟล์ ปุ่มลบรายไฟล์ และล้างทั้งหมด
    - เพิ่มแถบตรวจจับลิงก์เว็บอัตโนมัติ (`#chat-url-bar`) แสดงลิงก์ที่จะอ่านพร้อมสวิตช์ `อนุญาตอ่านลิงก์เว็บภายนอก (Internet)` ซิงก์ตรงกับ `browser_permissions`
  - `app/test_work.py`: เพิ่ม `test_multi_file_drag_drop_and_inline_url_continuous_chat` ทดสอบครบ 5 ประเภทไฟล์ (`.md`, `.docx`, `.png`, `.wav`, `.mp4`) + อ่านลิงก์ URL รวมเข้า Prompt เดียวกัน
  - จับภาพหน้าต่างจริง `web/assets/pasadhi-work-v1.1.4-windows.png` (`1024 × 780`) ใหม่ และอัปเดต `README.md`, `web/index.html`, `web/th/index.html`
- **วันเวลา:** 2026-12-07 11:36 (Asia/Bangkok)
- **ผลของการแก้ไข:**
  - **CVE / CISA KEV Audit:** สแกนด้วย `scan_kev.py` เทียบ `D:\Projects\#CVE\known_exploited_vulnerabilities 09-02-2026.csv` (1,810 records) → **0 matches**; ตรวจ allowlist นามสกุลไฟล์, zip-bomb cap, `-protocol_whitelist file,pipe` สำหรับ `ffmpeg` และ SSRF-safe `browse_url` ผ่านครบ
  - **Tests:** `pytest` ผ่าน **55/55** (`25.91s`), `node --check app/work_ui/work.js` **OK**, `README.md` **0 Thai chars**
  - Commit บน `main`, push ขึ้น `origin/main` และอัปเดต tag `v1.1.4` กระตุ้น GitHub Actions All-OS Release Build
- **ค้าง/ต่อไป:**
  - รอ GitHub Actions Release Build ของ tag `v1.1.4` คอมไพล์ไบนารีทุกแพลตฟอร์มอัปโหลดขึ้นหน้า Release (~7 นาที)

---

## 2026-12-07 11:26 (Asia/Bangkok)
- **หัวข้อการแก้ไข:** เพิ่มระบบ **Theme & Accessibility ครบทั้ง 7 โหมด** (`สว่าง`, `ขาวมุก`, `สีสดใส`, `Dark Mode`, `Gray Scale`, `ขาว-ดำ คอนทราสต์สูง 21:1 สำหรับผู้มีความผิดปกติทางการมองเห็น` และ `โหมดคนตาบอดพร้อมเสียงอ่านอัตโนมัติ + Screen Reader + คีย์ลัด`) ในรุ่น `v1.1.4` พร้อมจับภาพหน้าจอใหม่, อัปเดต `README.md` + หน้าเว็บ (EN/TH) และรัน `/full-push-github`
- **วิธีแก้ไข:**
  - `app/work_gui.py`: เพิ่ม `ALLOWED_THEMES = ('light', 'pearl', 'vibrant', 'dark', 'grayscale', 'bw', 'blind')`, `ui_preferences()`, `save_ui_preferences()` (allowlist theme + clamp `speech_rate` `0.5..2.0` + auto-enable `tts_enabled` & `focus_announce` ใน `blind` mode) และ API `GET/POST /api/ui-preferences` พร้อมส่งคืนใน `GET /api/settings`
  - `app/work_ui/index.html`: เพิ่ม Skip Link (`ข้ามไปยังเนื้อหาหลัก`), `#a11y-announcer` (`aria-live="assertive"`), ตัวสลับธีมด่วน 7 โหมดบนแถบหัวข้อ (`#theme-quick`), แถบควบคุมโหมดคนตาบอด (`#blind-bar`: อ่านออกเสียง / หยุดเสียง / พูดสั่งงาน / คีย์ลัด), และการ์ด `ธีมสีและการเข้าถึง (Theme & Accessibility · 7 โหมด)` ในหน้าตั้งค่าพร้อมปรับความเร็วเสียงอ่านและทดสอบเสียง
  - `app/work_ui/work.css`: เพิ่ม CSS variables และชุดสีครบทั้ง 7 โหมด (`light`, `pearl`, `vibrant`, `dark`, `grayscale`, `bw` คอนทราสต์ 21:1 ปราศจากเงา/กราเดียนต์รบกวน และ `blind` ขยายขนาดปุ่ม/ตัวอักษร + focus ring สีเหลือง `#ffeb3b` เด่นชัด)
  - `app/work_ui/work.js`: เพิ่ม `applyUiPreferences()`, `saveUiPreferences()`, `speakText()` (Web Speech TTS รองรับไทย/อังกฤษอัตโนมัติ), `announceA11y()`, อ่านคำตอบ AI และการสลับหน้าอัตโนมัติ, focus-announce สำหรับการกด `Tab`, และคีย์ลัดครบทั้งแอป (`Alt+1..0`, `Alt+C`, `Alt+M`, `Alt+R`, `Alt+S`, `Alt+H`)
  - `app/test_work.py`: เพิ่ม `test_seven_themes_and_blind_accessibility_preferences` ทดสอบครบทั้ง 7 ธีม, การบันทึกถาวร, การเปิด TTS อัตโนมัติในโหมดคนตาบอด และการปฏิเสธค่า theme ที่ไม่อยู่ใน allowlist
  - จับภาพหน้าต่างจริง `web/assets/pasadhi-work-v1.1.4-windows.png` (`1024 × 780`) ใหม่พร้อมตัวเลือกธีมบนแถบหัวข้อ และอัปเดต `README.md`, `web/index.html`, `web/th/index.html`
- **วันเวลา:** 2026-12-07 11:26 (Asia/Bangkok)
- **ผลของการแก้ไข:**
  - **CVE / CISA KEV Audit:** สแกนด้วย `scan_kev.py` เทียบ `D:\Projects\#CVE\known_exploited_vulnerabilities 09-02-2026.csv` (1,810 records) → **0 matches**; ตรวจ allowlist theme ป้องกัน XSS/Injection ผ่านครบ
  - **Tests & Checks:** `pytest` ผ่าน **54/54** (`22.35s`), `node --check app/work_ui/work.js` & `web/landing-release.js` **OK**, `README.md` **0 Thai chars**, ภาพหน้าจอจริง `1024 × 780` ตรวจยืนยันแล้ว
  - Commit บน `main`, push ขึ้น `origin/main` และอัปเดต tag `v1.1.4` กระตุ้น GitHub Actions All-OS Release Build
- **ค้าง/ต่อไป:**
  - รอ GitHub Actions Release Build ล่าสุดของ tag `v1.1.4` สร้างและอัปเดตไบนารีทุกแพลตฟอร์มขึ้นหน้า Release (~7 นาที)

---

## 2026-12-07 11:20 (Asia/Bangkok)
- **หัวข้อการแก้ไข:** เพิ่ม **Real-Time Hardware Resource Adjustment + Non-Disruptive Drive Management** (ย่อ/ขยาย/ยกเลิก/ล้างไดรฟ์โดยย้ายข้อมูลไปเครื่องอื่นในกลุ่มก่อน ขอขยายดิสก์เพื่อนในกลุ่มได้ และยืนยันข้อมูลสูญหายถาวร) พร้อม **อัปเดตภาพหน้าจอจริง `v1.1.4` (1024×780)**, **`README.md`**, **หน้าเว็บ Landing Page (EN/TH)**, ทดสอบ **Cross-OS Build** และรัน **`/full-push-github`**
- **วิธีแก้ไข:**
  - **Real-Time Hardware & Non-Disruptive Drive Management:**
    - `app/work_storage.py`: เพิ่ม `plan_drive_operation()` และ `execute_drive_operation()` รองรับ `expand`, `shrink`, `cancel`, `wipe` สำหรับไดรฟ์ภายใน/USB/NAS โดยไม่กระทบการทำงานของระบบอื่น: ตรวจปริมาณข้อมูลและย้ายไปเครื่องอื่นในกลุ่มก่อน (`peer_migration`), ส่งคำขออนุมัติขยายดิสก์ไปยังเครื่องอื่นในกลุ่มหากพื้นที่กลุ่มไม่พอ, และบังคับปฏิเสธ (`requires_confirmation: True`) จนกว่าผู้ใช้จะยืนยัน `confirm_permanent_data_loss=True` เมื่อเสี่ยงข้อมูลสูญหายหรือสั่งล้างดิสก์ พร้อม allowlist เฉพาะ backing file ที่ปลอดภัย (`ALLOWED_BACKING_NAMES = {'pasadhi-share.img', 'pasadhi-share.vhdx'}`)
    - `app/work_groups.py`: เพิ่มเส้นทาง LAN Coordinator `/v1/lan/disk-expand-request`, `/v1/lan/disk-requests`, `/v1/lan/disk-expand-approve` ใน `LanGroupServer` และ `_LanGroupHandler`
    - `app/work_gui.py`: กระตุ้น `lan_heartbeat.beat_once()` ทันทีใน `save_settings()` เพื่อให้ค่าทรัพยากรอัปเดตแบบเรียลไทม์ทั้งกลุ่ม LAN และเพิ่ม API `POST /api/storage-manage`, `GET /api/storage-expand-requests`, `POST /api/storage-expand-approve`
    - `app/work_ui/index.html`, `app/work_ui/work.js`, `app/work_ui/work.css`: เพิ่ม auto-save แบบ debounce 300ms เมื่อปรับสไลเดอร์/เช็กบ็อกซ์ฮาร์ดแวร์, ปุ่ม `ขยาย / ย่อ / ล้างข้อมูล / ยกเลิก` ประจำแต่ละไดรฟ์, `<dialog id="drive-op-dialog">` พร้อมปุ่มขออนุมัติขยายดิสก์ในกลุ่ม + ช่องยืนยันยอมรับข้อมูลสูญหายถาวร (`#drive-op-confirm-loss`), รายการอนุมัติคำขอขยายดิสก์เพื่อนในกลุ่ม (`#storage-expand-requests`), และปรับระยะ `.rail` sidebar ให้แสดงครบ 10 เมนู + Share Resource + `v1.1.4` พอดีในหน้าต่าง `1024 × 780`
    - `app/test_work.py`: เพิ่ม `test_realtime_drive_expand_shrink_wipe_cancel_with_peer_migration_and_loss_confirm`
  - **Live Snapshot, Web Landing Pages & README (`/full-push-github`):**
    - จับภาพหน้าต่างจริง PASADHI Work `v1.1.4` ขนาด `1024 × 780` (`web/assets/pasadhi-work-v1.1.4-windows.png`) แสดงครบทั้ง 10 เมนู, ตัวเลือกโมเดลแชต, Skills, Share Resource และเลขรุ่น `v1.1.4`
    - อัปเดต `web/index.html` (EN) และ `web/th/index.html` (TH) ให้เป็น `v1.1.4` ครบทั้ง hero, ฟีเจอร์ Multi-AI Agent Org + ธรรมนูญ AI 6 ระดับ + ปรับฮาร์ดแวร์/ไดรฟ์เรียลไทม์, ภาพหน้าต่างจริง `v1.1.4`, ตารางดาวน์โหลดอ้างอิงชื่อไฟล์จริงบน GitHub Release `v1.1.4`, และลิงก์ Fix Solutions + Community Discussions
    - อัปเดต `README.md` (0 อักขระไทย) เพิ่มรายละเอียด Real-Time Hardware & Drive Management, ภาพหน้าต่างจริง `v1.1.4`, และตารางดาวน์โหลด `v1.1.4` อ้างอิงไฟล์จริงบน GitHub Release
- **วันเวลา:** 2026-12-07 11:20 (Asia/Bangkok)
- **ผลของการแก้ไข:**
  - **CVE / CISA KEV Security Audit:** สแกนด้วย `scan_kev.py` เทียบ `D:\Projects\#CVE\known_exploited_vulnerabilities 09-02-2026.csv` (1,810 records): **0 matches**; ตรวจ CWE (allowlist backing filenames, zero path traversal, mandatory permanent-data-loss confirmation, no hardcoded secrets, loopback-only API) ผ่านครบ
  - **Unit & Regression Tests:** `pytest app/test_work_vps.py app/test_work.py app/test_work_update.py app/test_core_runtime.py`: **53 passed**, `node --check app/work_ui/work.js` & `web/landing-release.js`: **OK**, `README.md`: **0 Thai chars**, รูปภาพอ้างอิงครบทุกไฟล์
  - **Cross-OS Verification Builds:**
    - Go `pasadhi-pqc` 7/7 เป้าหมาย (`windows-amd64/arm64`, `linux-amd64/arm64`, `darwin-arm64/amd64`, `android-arm64`): **PASS**
    - Rust `pasadhi-core v1.1.4` release (`sexa_scale=12960000`, `trit_dims=512`): **PASS** (unit tests 5/5)
    - Desktop Source Bundles (`PASADHI-1.1.4-android-termux.zip`, `PASADHI-Desktop-1.1.4-linux-source.tar.gz`, `PASADHI-Desktop-1.1.4-macos-source.tar.gz`): **PASS**
  - Commit บน `main`, push ขึ้น `origin/main` และอัปเดต tag `v1.1.4` เพื่อกระตุ้น GitHub Actions Release Build ทุก OS (Windows, Linux, macOS, Android, PQC)
- **ค้าง/ต่อไป:**
  - รอ GitHub Actions Release workflow ของ `v1.1.4` คอมไพล์ไบนารีรุ่นล่าสุดครบทุก OS และอัปโหลดทับ asset บน `https://github.com/camponggogo/pasadhi/releases/tag/v1.1.4` (~7 นาที)

---

## 2026-12-07 11:00 (Asia/Bangkok)
- **หัวข้อการแก้ไข:** อัปเกรดเป็น **`v1.1.4`** — เพิ่มระบบ **Multi-AI Agent Bot Assistant**, **กลุ่มและทีม Bot + สายรายงานผล + เดินงานด้วยตัวเอง (Parallel & Collaborative)**, **ติดตามบทสนทนา User↔Bot และ Bot↔Bot แบบเรียลไทม์**, **แยก Skill เฉพาะ Bot / Skill กลาง**, และ **กฎหมายธรรมนูญ AI ภายในพร้อมบทลงโทษ 6 ขั้นและลำดับอำนาจผู้ดูแลกฎ**
- **วิธีแก้ไข:**
  - `app/work_agents_org.py`:
    - สร้าง `AgentOrganization` (เก็บสถานะ atomic ใน `<config_dir>/agent-org/org.json` ป้องกัน Symlink) พร้อม Starter Organization 4 Bot (`bot-chief`, `bot-coder`, `bot-creative`, `bot-guardian`) และ `core-team`
    - รองรับการสร้าง Bot เองครบถ้วน: **รูปแบบนิสัย** (`personality`), **หน้าที่การทำงานหลัก** (`primary_role`), **ความเชี่ยวชาญเฉพาะ** (`specialty`), **ฝ่าย/แผนก**, **รายงานผลต่อ** (`reports_to`), **Skill เฉพาะของแต่ละ Bot** (แยกอิสระไม่รั่วข้าม Bot) + **Skill กลางใช้ร่วมกัน** (`resolve_bot_skills`), และโมเดล AI ประจำตัว
    - รองรับ **กลุ่มและทีมของ Bot** (`save_team` / `delete_team`) พร้อมสายการรายงานผล (`Member → Team Lead → Executive → User`) และ `run_mission()` ทั้งแบบ **Parallel** (รันหลาย Bot พร้อมกันผ่าน `ThreadPoolExecutor`) และ **Autonomous / Collaborative** (หัวหน้าทีมแตกงาน → สมาชิกรันพร้อมกัน → รายงานผล `Bot ↔ Bot` → ผู้บริหารสรุปรายงานส่ง `User`)
    - **กฎหมายธรรมนูญ AI ภายใน (`DEFAULT_CONSTITUTION` + แก้ไข/เพิ่มมาตราได้):** บังคับใช้ใน system prompt ทุก Bot + ตรวจจับการละเมิดอัตโนมัติ พร้อม **บทลงโทษ 6 ขั้นจากต่ำสุดไปสูงสุด**:
      1. `warn` (ตักเตือน) → 2. `withhold_score` (งดให้คะแนน) → 3. `clawback_score` (ยึดคืนคะแนน) → 4. `suspend` (หยุดทำงานชั่วคราว) → 5. `cancel_task` (ยกเลิกคำสั่ง Bot นั้นทันทีผ่าน cancel event) → 6. `terminate` (ลบ Bot ออกจากระบบถาวร)
    - **ลำดับชั้นผู้ดูแลกฎจากน้อยไปสูงสุด:** `team_lead` (หัวหน้าทีม · ลำดับ 1) → `executive` (ผู้บริหาร · ลำดับ 2) → `committee` (คณะกรรมการตัวแทนหัวหน้าสูงสุดของฝ่าย · ลำดับ 3) → `user_appointed` / `User` (Bot ที่ User แต่งตั้ง / สูงสุด · ลำดับ 4) พร้อมบันทึกคำตัดสิน Audit Log ทุกเคส
  - `app/work_gui.py`: เพิ่ม endpoint `/api/agent-org`, `/api/agent-bot`, `/api/agent-team`, `/api/agent-constitution`, `/api/agent-enforce`, `/api/agent-clear-log` และ task `agent-mission`
  - `app/work_ui/index.html`, `app/work_ui/work.js`, `app/work_ui/work.css`: เพิ่มเมนู **`❖ AI Bots & ธรรมนูญ`** พร้อม 4 แท็บย่อย (สั่งงาน & ติดตามสนทนาสด `User↔Bot` / `Bot↔Bot`, จัดการ Bot, กลุ่ม & ทีม, ธรรมนูญ AI & บังคับใช้โทษ 6 ขั้น)
  - อัปเวอร์ชันเป็น **`1.1.4`** ครบทุกแพลตฟอร์ม (`app/__init__.py`, `app/work_browser.py`, `app/test_core_runtime.py`, `android/app/build.gradle` `versionCode 114`, `core/rust/Cargo.toml`, `core/rust/src/main.rs`, `scripts/install-all.ps1`, `scripts/install-all.sh`, `scripts/prepare_website_release.py`, `README.md`, `docs/OS-COMPATIBILITY-MATRIX.md`)
  - `app/test_work.py`: เพิ่ม `test_multi_agent_org_parallel_collaborative_skills_and_constitution_tribunal`
- **วันเวลา:** 2026-12-07 11:00 (Asia/Bangkok)
- **ผลของการแก้ไข:**
  - `pytest app/test_work_vps.py app/test_work.py app/test_work_update.py app/test_core_runtime.py -v`: **52 passed in 22.16s**
  - `cargo +stable-x86_64-pc-windows-gnullvm test` (`pasadhi-core v1.1.4`): **5 passed; 0 failed**
  - `node --check app/work_ui/work.js`: **OK**, `install-all.ps1` pure 7-bit ASCII + PS 5.1 AST OK, `install-all.sh` LF-only OK, `README.md` 0 Thai chars OK
  - Push `main` และสร้าง annotated tag **`v1.1.4`** ขึ้น GitHub เรียบร้อย
- **ค้าง/ต่อไป:**
  - ติดตาม GitHub Actions Release Build ของ tag `v1.1.4` ที่ https://github.com/camponggogo/pasadhi/actions

---

## 2026-12-07 10:47 (Asia/Bangkok)
- **หัวข้อการแก้ไข:** เพิ่ม 4 ความสามารถหลักเข้าสู่ **`PASADHI Work v1.1.3`**: (1) **Internal Browser แบบควบคุมสิทธิ์ออกอินเทอร์เน็ต**, (2) **Built-in Skills เขียนโค้ด / สร้างภาพ / สร้างวิดีโอ + เครื่องมือ Agent**, (3) **Local Offline RAG VectorDB ภายใน PASADHI VPS**, และ (4) **Local Domain (`*.pasadhi.local`) & LAN Reverse-Proxy / TCP IP:Port Gateway** ให้ทุกเครื่อง Worker เข้าใช้งานแอปใน VPS ผ่านเว็บเบราว์เซอร์ได้ทันที
- **วิธีแก้ไข:**
  - **1. Internal Browser (`app/work_browser.py`):**
    - โหมดออฟไลน์เป็นค่าเริ่มต้น (`browser_permissions.internet_enabled = False`): เปิด `*.pasadhi.local` และ LAN IP ได้ทันที และออกอินเทอร์เน็ตได้เมื่อผู้ใช้อนุญาต (พร้อมตัวเลือกจำกัดโดเมนที่อนุญาต)
    - ป้องกัน SSRF (บล็อก `169.254.169.254`, link-local, DNS rebinding ชี้เข้า private IP, โปรโตคอล `file://`/`javascript:`, จำกัดขนาด 2 MiB, ตัด `<script>`/`<iframe>` และเรนเดอร์ปลอดภัยผ่าน `textContent` เท่านั้น)
    - ปุ่ม **บันทึกเข้า RAG** ในหน้า Browser และเครื่องมือ `browse_url(url)` ให้ AI อ่านเว็บ/แอปใน VPS ได้ตรงจากแชต
  - **2. Built-in Skills เขียนโค้ด / สร้างภาพ / สร้างวิดีโอ (`app/work_skills.py`, `app/work_agent.py`, `app/work_gui.py`):**
    - เพิ่ม 3 Core Skills อัตโนมัติ (`coding-architect`, `image-studio`, `video-studio`) ใน `work_skills.py`
    - เพิ่มเครื่องมือ `generate_image(prompt)` และ `generate_video(prompt)` ให้ AI สั่งสร้างภาพและวิดีโอบนเครื่องแล้วแสดงผลตรงในห้องแชตได้ทันที
  - **3. Local Offline RAG VectorDB (`app/work_rag.py`):**
    - ฐานข้อมูลเวกเตอร์ SQLite (`<config_dir>/rag/pasadhi-rag.sqlite3`, WAL mode, parameterized SQL ป้องกัน SQLi) พร้อมเวกเตอร์ **512-dim Hybrid Thai+EN Trigram/Word Cosine Similarity** ทำงานออฟไลน์ 100% ภายใน PASADHI VPS
    - รองรับการเรียนรู้จากข้อความ, Markdown, โค้ด, PDF/ภาพ (ผ่าน `work_ocr`), และหน้าเว็บจาก Internal Browser, ค้นหาเชิงความหมาย (`query`), วิเคราะห์ฐานความรู้ (`analyze`: จำนวนเอกสาร/chunks/ขนาด/คำสำคัญเด่น), และดึงบริบท RAG เข้าแชตอัตโนมัติ + เครื่องมือ `rag_learn`, `rag_search`, `rag_analyze`
  - **4. Local Domain & TCP IP:Port Gateway (`app/work_domains.py`):**
    - เซิร์ฟเวอร์ Gateway (`0.0.0.0:8088`, กรองเฉพาะ LAN peers เท่านั้น) + ประกาศ **mDNS (`*.pasadhi.local`)**
    - ทุกแอปที่ลงทะเบียนใน PASADHI VPS จะเข้าถึงได้จาก **ทุกเครื่อง Worker ใน LAN** ทั้งแบบ:
      - Local Domain (`http://<slug>.pasadhi.local:8088/`)
      - Zero-DNS LAN URL (`http://<LAN_IP>:8088/app/<slug>/` ไม่ต้องแก้ hosts)
      - Direct TCP IP:Port (`<LAN_IP>:<port>`)
      - หน้า Portal รวมแอปทั้งหมด (`http://<LAN_IP>:8088/`)
  - **UI & API (`app/work_gui.py`, `app/work_ui/index.html`, `work.js`, `work.css`):** เพิ่มแท็บ **`◎ Browser & Domain`** และ **`⬡ RAG VectorDB`** พร้อม endpoint `/api/browser-permissions`, `/api/browser-fetch`, `/api/local-domains`, `/api/rag`, `/api/rag-ingest`, `/api/rag-query`, `/api/rag-delete`
  - **Unit Tests (`app/test_work.py`):** เพิ่ม `test_internal_browser_permission_gate_and_ssrf_protection`, `test_local_domain_gateway_reverse_proxy_and_browser_resolution`, และ `test_rag_vectordb_learn_search_analyze_pdf_and_agent_tools`
- **วันเวลา:** 2026-12-07 10:47 (Asia/Bangkok)
- **ผลของการแก้ไข:**
  - `pytest app/test_work_vps.py app/test_work.py app/test_work_update.py app/test_core_runtime.py -v`: **51 passed in 19.57s**
  - `node --check app/work_ui/work.js`: **OK**
  - Push `main` และอัปเดต tag `v1.1.3` ขึ้น GitHub เรียบร้อย
- **ค้าง/ต่อไป:**
  - ไม่มีงานค้าง (หากต้องการให้ Worker เครื่องอื่นใน LAN เข้าหน้า Portal พอร์ต `8088` ให้เปิดไฟร์วอลล์ `TCP 8088` เพิ่มบนเครื่องโฮสต์เช่นเดียวกับพอร์ต `9443`)

---

## 2026-12-07 10:38 (Asia/Bangkok)
- **หัวข้อการแก้ไข:** อัปเกรด **Chat & Local AI Agent (`v1.1.3`)** ครบ 3 ฟีเจอร์: (1) **กด Enter ส่งทันทีเมื่อข้อความมีบรรทัดเดียว**, (2) **สิทธิ์ Workspace สร้าง/อ่านไฟล์ + Local Offline OCR PDF/Image → Markdown**, และ (3) **ระบบจดจำ Skill และให้ AI สร้าง Skill เองได้ (`work_skills.py`)**
- **วิธีแก้ไข:**
  - **Single-Line Enter Submit (`app/work_ui/work.js`, `app/work_ui/index.html`):**
    - หากช่อง `#prompt` มีเพียงบรรทัดเดียว (`!value.includes('\n')`) เมื่อกด `Enter` (ไม่กด `Shift`/`Alt` และไม่อยู่ระหว่างพิมพ์ IME) จะส่งข้อความทันที; `Shift+Enter` ขึ้นบรรทัดใหม่; ข้อความหลายบรรทัดใช้ `Ctrl+Enter` / `Cmd+Enter` ส่ง
  - **Workspace Permissions + Local Offline OCR & PDF-to-Markdown (`app/work_ocr.py`, `app/work_agent.py`, `app/work_gui.py`, `app/work_ui/*`):**
    - สร้าง `app/work_ocr.py` แปลงไฟล์ **PDF และภาพ (PNG/JPG/WebP/BMP/TIFF) เป็น Markdown แบบออฟไลน์ 100%** รองรับหลาย engine ตามที่มีบนเครื่อง (`PyMuPDF/fitz` + `pypdf` + `pdftotext` + pure-Python stdlib FlateDecode PDF extractor + `Tesseract OCR tha+eng` / `RapidOCR` สำหรับ PDF สแกนและภาพ)
    - เพิ่มเครื่องมือ Agent ใน `app/work_agent.py`: `list_files`, `read_file`, `write_file` (สร้าง/แก้ไขไฟล์พร้อมตรวจ diff), `create_directory`, และ `ocr_pdf_to_markdown(path, output_path='')` ซึ่งทำงานเฉพาะเมื่อเปิดสิทธิ์ Workspace (`workspace_permissions.granted`)
    - รองรับแนบไฟล์ `.pdf` ในหน้าแชต (`UPLOADS` + ปุ่ม **แนบภาพ / PDF** + ปุ่ม **OCR → Markdown** แปลงทันทีผ่าน `POST /api/ocr` และส่งข้อความ Markdown ให้โมเดลที่ไม่ใช่ Vision อ่านได้ทันที)
    - เพิ่มสวิตช์ `#workspace-granted` (`POST /api/workspace-permissions`) ในหน้าตั้งค่า
  - **Persistent AI Skill Memory & Self-Creating Skills (`app/work_skills.py`, `app/work_agent.py`, `app/work_gui.py`, `app/work_ui/*`):**
    - สร้าง `app/work_skills.py` เก็บ Skill เป็นไฟล์ Markdown (`<config_dir>/skills/<slug>.md`, สูงสุด 64 skills, 16 KB/skill, ป้องกัน Symlink/Path Traversal) พร้อม `recall_skills()` ดึง Skill ที่ตรงกับคำถามทั้งไทยและอังกฤษ (trigram + trigger + always_on) เข้า system prompt อัตโนมัติทุกแชต
    - เพิ่มเครื่องมือให้ AI จัดการ Skill เองได้: `list_skills`, `read_skill`, `save_skill` (AI สร้าง/อัปเดต Skill เองและอัปเดต UI แบบเรียลไทม์), `delete_skill`
    - เพิ่มแผง **`★ Skills (N)`** ในหน้าแชต (`GET/POST /api/skills`) ดูรายการ Skill ที่ AI จดจำ/สร้างเอง เพิ่มเอง หรือลบได้ทันที
  - `app/test_work.py`: เพิ่ม `test_ocr_pdf_to_markdown_and_workspace_permissions` และ `test_ai_skill_memory_recall_and_self_creation`
- **วันเวลา:** 2026-12-07 10:38 (Asia/Bangkok)
- **ผลของการแก้ไข:**
  - `pytest app/test_work_vps.py app/test_work.py app/test_work_update.py app/test_core_runtime.py -v`: **48 passed in 20.68s**
  - `node --check app/work_ui/work.js`: **OK**
  - Push `main` และอัปเดต tag `v1.1.3` ขึ้น GitHub เรียบร้อย
- **ค้าง/ต่อไป:**
  - ไม่มีงานค้าง (สำหรับ PDF สแกนภาพ หากต้องการ OCR ภาษาไทยเพิ่มบนเครื่อง ให้ติดตั้ง `tesseract-ocr` + ภาษา `tha` หรือ `pip install pymupdf rapidocr-onnxruntime`)

---

## 2026-12-07 10:30 (Asia/Bangkok)
- **หัวข้อการแก้ไข:** สร้าง **คู่มือ Fix Solutions พร้อมภาพหน้าจอจริงครบทุกเคส (EN & TH)** และเปิด **ช่องทางชุมชน PASADHI Community** บน GitHub (GitHub Discussions + Issue Forms + Community/Support Guides)
- **วิธีแก้ไข:**
  - `docs/images/troubleshooting/`: รวบรวมและจัดระเบียบภาพตัวอย่างปัญหาจริง 13 ภาพ (`01`–`10` ครอบคลุม PowerShell x64 / Go VCS, Python 3.14 probe, Arch/CachyOS pacman, pip wheel, Worker List, Auto-Update SHA-256, Payment 404, LAN `ping`/`telnet 9443`/timeout, Docker `npipe`/`docker.sock`, และ Multi-Drive/NAS โดยคัดแยกไม่รวมหน้า Stripe admin เพื่อความปลอดภัย)
  - `docs/TROUBLESHOOTING.th.md` & `docs/TROUBLESHOOTING.md`: คู่มือแก้ปัญหาครบ 10 เคสหลักทั้งภาษาไทยและอังกฤษ พร้อมภาพหน้าจอจริง สาเหตุ และคำสั่ง copy-paste แก้ไขครบ Windows / Linux / macOS / Android
  - **ช่องทางชุมชน (Community):**
    - เปิดใช้งาน **GitHub Discussions** (`https://github.com/camponggogo/pasadhi/discussions`) บน repo `camponggogo/pasadhi`
    - สร้าง `COMMUNITY.md` (EN), `docs/COMMUNITY.th.md` (TH) และ `SUPPORT.md` (GitHub standard support health file)
    - สร้าง `.github/ISSUE_TEMPLATE/config.yml`, `bug_report.yml`, และ `feature_request.yml` (รองรับทั้งไทยและอังกฤษ พร้อมลิงก์ตรงไป Discussions & Fix Solutions)
  - `README.md`: เพิ่มลิงก์ **Fix Solutions** และ **Community Discussions** ทั้งบนแบนเนอร์ด้านบนและหัวข้อ **Fix Solutions & Community** (ยังคงเงื่อนไข 0 อักขระไทยใน `README.md`)
- **วันเวลา:** 2026-12-07 10:30 (Asia/Bangkok)
- **ผลของการแก้ไข:**
  - ตรวจสอบ `README.md`: **0 Thai chars OK**
  - ตรวจสอบลิงก์ภาพทั้ง 13 ภาพใน `docs/TROUBLESHOOTING.md` และ `docs/TROUBLESHOOTING.th.md`: **verified OK**
  - ตรวจสอบ YAML ทั้ง 3 ไฟล์ใน `.github/ISSUE_TEMPLATE/`: **valid OK**
  - เปิด `hasDiscussionsEnabled: true` บน `camponggogo/pasadhi` และ push `main` + อัปเดต tag `v1.1.3` เรียบร้อย
- **ค้าง/ต่อไป:**
  - ไม่มีงานค้าง (สามารถแชร์ลิงก์ Discussions และ Fix Solutions ให้ผู้ใช้งานได้ทันที)

---

## 2026-12-07 10:19 (Asia/Bangkok)
- **หัวข้อการแก้ไข:** แก้ error `permission denied while trying to connect to the docker API at unix:///var/run/docker.sock` ทุก OS (Linux / CachyOS / macOS / Windows) — fallback อัตโนมัติไปใช้ **Native Ollama Runtime** เมื่อไม่มีสิทธิ์เข้าถึง Docker socket หรือ Docker ไม่ได้เปิด โดยไม่ต้องใช้ `sudo` / `docker` group
- **วิธีแก้ไข:**
  - `app/work_vps.py`:
    - ขยาย `_is_docker_daemon_unavailable()` ให้ครอบคลุม error Docker socket ทุก OS (`permission denied`, `docker.sock`, `unix:///`, `connect to the docker`, `access is denied`, `operation not permitted`, `connection refused`, `dial unix`, `no such file or directory`) โดยยังคงบล็อก remote `tcp://` Docker endpoint ตามกฎความปลอดภัยเดิม
    - อัปเกรด `find_ollama_binary()` ให้รองรับ `/usr/bin/ollama` และ symlink ของ package manager (Homebrew `/opt/homebrew/bin/ollama`, Arch/CachyOS/Ubuntu) โดยยังคงตรวจไม่ให้ symlink อยู่ในโฟลเดอร์ `ollama-runtime` ของแอป
    - เพิ่ม `_ollama_asset_candidates()` บน Linux ให้รองรับทั้ง `ollama-linux-<arch>.tgz` (แตกไฟล์ด้วย Python stdlib ได้เลยไม่ต้องมี `zstd`) และ `ollama-linux-<arch>.tar.zst`
  - `app/test_work_vps.py`: เพิ่ม parameterized test `test_docker_socket_permission_denied_falls_back_to_native_ollama_all_os` ทดสอบ 4 รูปแบบ error (`unix:///var/run/docker.sock` permission denied, daemon socket denied, macOS `.docker/run/docker.sock`, Windows `Access is denied`) + ยืนยันว่า remote Docker host ยังถูกปฏิเสธ
- **วันเวลา:** 2026-12-07 10:19 (Asia/Bangkok)
- **ผลของการแก้ไข:**
  - `pytest app/test_work_vps.py app/test_work.py app/test_work_update.py app/test_core_runtime.py -v`: **46 passed in 20.94s**
  - Push `main` และอัปเดต tag `v1.1.3` ขึ้น GitHub เรียบร้อย
- **ค้าง/ต่อไป:**
  - ไม่มีงานค้าง (อัปเดตแล้วกด Install/Chat โมเดล AI ได้เลยทุก OS โดยไม่ติดสิทธิ์ `docker.sock`)

---

## 2026-12-07 09:40 (Asia/Bangkok)
- **หัวข้อการแก้ไข:** อัปเกรดช่อง **โหมด** บนหน้า **แชต** ให้สามารถเลือก **AI Model ที่ติดตั้งไว้ทั้งหมด** (ทั้งโมเดลที่ติดตั้งบน PASADHI และโมเดล Ollama บนเครื่อง) ได้ทันทีโดยไม่ต้องเข้าไปสลับหรือกด Activate ในหน้าตั้งค่า
- **วิธีแก้ไข:**
  - `app/work_ui/index.html`, `app/work_ui/work.css`: เพิ่มปุ่มรีเฟรชรายการโมเดล (`#chat-refresh-models`, `↻`) ข้างตัวเลือก **โหมด** (`#preset`) ในแถบ composer พร้อมจัด layout รองรับชื่อโมเดลที่ยาวได้สวยงาม
  - `app/work_ui/work.js`:
    - อัปเกรด `syncChatModeOptions()` จัดกลุ่ม `<optgroup>` ใน `#preset` เป็น **แชต · AI Model ที่ติดตั้งแล้ว** (แสดงครบทุกโมเดล PASADHI ที่ติดตั้งไว้ + ทุกโมเดล Ollama ในเครื่อง) และ **สร้างภาพและวิดีโอ**
    - อัปเกรด `addActiveVps()` ให้แสดงโมเดล PASADHI ที่ติดตั้งแล้วทั้งหมด (ไม่ใช่เฉพาะตัวที่ Active ตัวเดียว) และซิงก์ค่าสองทางระหว่าง `#preset` ในหน้าแชตกับ `#model` ในหน้าตั้งค่าทันที
  - `app/work_gui.py`: อัปเกรด `Workspace.execute()` สำหรับ `kind == 'chat'` (`runtime == 'vps'`) ให้สามารถแชตกับ **โมเดลใดก็ได้ที่ติดตั้งไว้แล้ว** โดยตรวจ `verify_local` และ auto-activate ให้อัตโนมัติในรอบเดียวกัน (และยังคงบล็อกโมเดลที่ยังไม่ได้ติดตั้งเพื่อความปลอดภัย)
  - `app/test_work.py`: เพิ่ม unit test `test_chat_auto_activates_any_installed_vps_model` ทดสอบการแชตทันทีด้วยโมเดลไทย `scb10x/typhoon2.1-gemma3-4b:latest` ที่ติดตั้งไว้แต่ยังไม่ได้กด Activate
- **วันเวลา:** 2026-12-07 09:40 (Asia/Bangkok)
- **ผลของการแก้ไข:**
  - `pytest app/test_work_vps.py app/test_work.py app/test_work_update.py app/test_core_runtime.py -v`: **42 passed in 19.79s**
  - `node --check app/work_ui/work.js`: **OK**
  - Push `main` และอัปเดต tag `v1.1.3` ขึ้น GitHub เรียบร้อย
- **ค้าง/ต่อไป:**
  - ไม่มีงานค้าง (เปิดหน้าแชตแล้วคลิกช่อง **โหมด** เลือกสลับโมเดล AI ที่ติดตั้งไว้ทั้งหมดได้ทันที)

---

## 2026-12-07 03:44 (Asia/Bangkok)
- **หัวข้อการแก้ไข:** เติมเต็ม **ไอคอนแอป PASADHI ครบทุกแพลตฟอร์มและ OS** เพิ่ม **Android Adaptive Launcher Icon (APK + Termux)**, **PWA Web App Manifest (`/manifest.webmanifest`)**, **macOS Retina 512px `.icns`** และ **Linux `.desktop` Auto-Sync**
- **วิธีแก้ไข:**
  - `brand/pasadhi-512.png`: สร้างไอคอนสี่เหลี่ยมจัตุรัสความละเอียดสูง `512x512` สำหรับ Android `xxxhdpi`, macOS Retina `.icns` และ PWA
  - **Android APK:** เพิ่ม `android/app/src/main/res/mipmap-anydpi-v26/ic_launcher.xml`, `ic_launcher_round.xml`, `values/colors.xml` (`#F4F0FA`), อัปเดต `AndroidManifest.xml` (`@mipmap/ic_launcher` + `@mipmap/ic_launcher_round`) และ `android/app/build.gradle` ให้คัดลอก `pasadhi-512.png` ลงทั้ง `drawable` และ `mipmap-xxxhdpi`
  - **Android Termux:** อัปเดต `scripts/setup-android-shortcuts.sh` ให้ใช้ `pasadhi-256.png` / `pasadhi-512.png` กับ `Termux:Widget`
  - **Linux (GNOME / KDE / CachyOS / XFCE):** เพิ่มการอัปเกรดไฟล์ `pasadhi-work.desktop` เดิมอัตโนมัติใน `app/work_window.py` (`StartupWMClass=pasadhi-work` + ไอคอนสี่เหลี่ยม `pasadhi-256.png`) เมื่อเปิดแอปหลังอัปเดต
  - **macOS:** อัปเดต `scripts/install-all.sh` และ `scripts/build_desktop.py` ให้สร้าง `.icns` / `.app` จาก `pasadhi-512.png`
  - **Web / PWA (Chrome, Edge, Safari, Android, iOS):** เพิ่ม `/manifest.webmanifest` และ `/pasadhi-icon-512.png` ใน `app/work_gui.py` + `app/work_ui/index.html`
  - `app/test_work.py`: ขยาย `test_app_icon_assets_and_favicon_ready` ตรวจครบทั้ง `.ico`, `256px`, `512px` และ Android Adaptive Icon XML
- **วันเวลา:** 2026-12-07 03:44 (Asia/Bangkok)
- **ผลของการแก้ไข:**
  - `pytest app/test_work_vps.py app/test_work.py app/test_work_update.py app/test_core_runtime.py -v`: **41 passed in 14.57s**
  - `scripts/install-all.sh` & `scripts/setup-android-shortcuts.sh`: LF-only **OK**
  - Push `main` และอัปเดต tag `v1.1.3` ขึ้น GitHub เรียบร้อย
- **ค้าง/ต่อไป:**
  - ไม่มีงานค้าง (ไอคอนแอป PASADHI พร้อมแสดงครบทั้ง Windows, Linux, macOS, Android APK, Android Termux และ Web/PWA)

---

## 2026-12-07 03:42 (Asia/Bangkok)
- **หัวข้อการแก้ไข:** เพิ่มและผูก **ไอคอนแอป PASADHI** ให้แสดงครบทั้งบน **Desktop Shortcut, Start Menu, Application Bar / Taskbar / Dock, System Tray และ Browser Tab** ทุก OS (Windows, Linux, macOS, Android)
- **วิธีแก้ไข:**
  - `brand/pasadhi.ico`, `brand/pasadhi-256.png`: สร้างไอคอนสี่เหลี่ยมจัตุรัสตัดขอบโปร่งแสงจาก `brand/logo-light-transparent.png` แบบ multi-size (`16`–`256px` `.ico` + `256x256` `.png`) เพื่อให้คมชัดไม่เบี้ยว
  - `app/work_window.py`:
    - **Windows:** เรียก `SetCurrentProcessExplicitAppUserModelID('th.co.campong.pasadhi.work')` แยกแอปออกจากไอคอน Python, ตั้ง `window.native.Icon` + `WM_SETICON` (`ICON_SMALL` / `ICON_BIG`) ให้ Taskbar / Alt+Tab / Titlebar และ `native_tray.Icon` (System Tray) ใช้ `pasadhi.ico` แทน `python.exe` พร้อม `_sync_windows_shortcut_icons()` อัปเกรดไอคอนให้ `PASADHI Work.lnk` เดิมบน Desktop / Start Menu / Startup อัตโนมัติเมื่อเปิดแอป
    - **Linux (GTK & Qt / KDE / GNOME):** ซิงก์ไอคอนลง `~/.local/share/icons/hicolor/256x256/apps/pasadhi-work.png`, ตั้ง `GLib.set_prgname('pasadhi-work')` + `Gtk.Window.set_default_icon_from_file()` / `QApplication.setWindowIcon()` + `setDesktopFileName('pasadhi-work')` และส่ง `icon=` ให้ `webview.start()`
    - **macOS:** ตั้งไอคอน Dock ด้วย `NSApplication.setApplicationIconImage_`
  - `app/work_gui.py`, `app/work_ui/index.html`: เพิ่ม endpoint `/favicon.ico` และ `/pasadhi-icon.png` พร้อมลิงก์ favicon + apple-touch-icon
  - `scripts/install-all.ps1`: ตั้ง `$lnk.IconLocation = "$iconIco,0"` ให้ Desktop Shortcut, Start Menu Programs และ Windows Startup Shortcut
  - `scripts/install-all.sh`: ติดตั้งไอคอน XDG hicolor + `StartupWMClass=pasadhi-work` บน Linux, สร้าง macOS `.app` bundle พร้อม `AppIcon.icns` (`sips` + `iconutil`) ใน `~/Applications` & `~/Desktop`, และใช้ `pasadhi-256.png` กับ Android Termux:Widget
  - `scripts/build_desktop.py`: แนบ `pasadhi.ico` + `pasadhi-256.png` ลงแพ็กเกจและส่ง `--icon` ให้ทั้ง Windows `.exe` และ macOS `.app`
  - `app/test_work.py`: เพิ่ม unit test `test_app_icon_assets_and_favicon_ready`
- **วันเวลา:** 2026-12-07 03:42 (Asia/Bangkok)
- **ผลของการแก้ไข:**
  - `pytest app/test_work_vps.py app/test_work.py app/test_work_update.py app/test_core_runtime.py -v`: **41 passed in 14.80s**
  - `scripts/install-all.ps1`: pure 7-bit ASCII (no BOM) + PowerShell 5.1 AST OK
  - `scripts/install-all.sh`: LF-only OK
  - Push `main` และอัปเดต tag `v1.1.3` ขึ้น GitHub เรียบร้อย
- **ค้าง/ต่อไป:**
  - ไม่มีงานค้าง (เมื่ออัปเดตและเปิดแอปบน Windows/Linux/macOS ไอคอนบน Taskbar, System Tray, Desktop และ Browser tab จะเปลี่ยนเป็นไอคอน PASADHI อัตโนมัติ)

---

## 2026-12-07 03:37 (Asia/Bangkok)
- **หัวข้อการแก้ไข:** ปลดล็อกจำนวนเครื่องในกลุ่มเป็น **ไม่จำกัดจำนวนเครื่อง** (ลบ limit เดิม 64 เครื่องใน backend และลบการตัดที่ 8 เครื่องบนกราฟ Dashboard) พร้อมแก้ข้อความ UI ที่เคยเขียน `"ทั้ง 2 เครื่อง"` / `"เทียบทั้ง 2 ฝั่ง"`
- **วิธีแก้ไข:**
  - `app/work_groups.py`:
    - ปลดล็อก `MAX_LAN_WORKERS = None` (รองรับเครื่องเข้าร่วมกลุ่มได้ไม่จำกัดจำนวน และเก็บเฉพาะเครื่องที่ยัง active โดย prune เครื่องที่ขาดการติดต่อเกิน `PEER_PRUNE_TTL` อัตโนมัติ)
    - เปลี่ยนคีย์เก็บ peer เป็น `f'{worker_id}@{peer_ip}'` เพื่อให้หลายเครื่องที่มีชื่อ hostname ซ้ำกันบน IP คนละเบอร์เข้าร่วมกลุ่มพร้อมกันได้ไม่ทับกัน
    - ลบเพดาน 64 รายการใน `discover_lan_groups()` และขยายบัฟเฟอร์อ่าน `fetch_lan_fleet()` เป็น `16 MiB` เพื่อรองรับรายการเครื่องจำนวนมาก
  - `app/work_gui.py`: แก้ข้อความแจ้งเตือนเชื่อมต่อ Coordinator จาก `"อัปเดตทั้ง 2 เครื่องเป็นเวอร์ชันล่าสุด"` → `"อัปเดตทุกเครื่องในกลุ่มเป็นเวอร์ชันล่าสุด"`
  - `app/work_ui/index.html`, `app/work_ui/work.js`, `app/work_ui/work.css`:
    - แก้ปุ่มสลับมุมมองบน Dashboard จาก `"เทียบทั้ง 2 ฝั่ง"` → `"ภาพรวมทั้งหมด"`
    - ลบ `.slice(0, 8)` ใน `drawNodesGraph()` เพื่อให้กราฟแท่งแสดง **ทุกเครื่องในเครือข่าย** พร้อมคำนวณยอดรวมจากทุกเครื่องจริง และขยายความสูง canvas อัตโนมัติแบบเลื่อนดูได้ (`canvas-box-scroll`, CSP-safe ไม่มี inline style)
  - `app/test_work.py`: เพิ่ม unit test `test_unlimited_machines_in_lan_group_including_duplicate_hostnames` ทดสอบเชื่อมต่อ 121 เครื่องพร้อมกัน (รวมกรณี hostname ซ้ำต่าง IP)
- **วันเวลา:** 2026-12-07 03:37 (Asia/Bangkok)
- **ผลของการแก้ไข:**
  - `pytest app/test_work_vps.py app/test_work.py app/test_work_update.py app/test_core_runtime.py -v`: **40 passed in 15.66s**
  - `node --check app/work_ui/work.js`: **OK**
  - Push `main` และอัปเดต tag `v1.1.3` ขึ้น GitHub เรียบร้อย
- **ค้าง/ต่อไป:**
  - ไม่มีงานค้าง (หากเครื่องอื่นขึ้น `<urlopen error timed out>` ให้เปิดพอร์ต TCP `9443` ในไฟร์วอลล์ของเครื่อง Coordinator)

---

## 2026-12-07 03:18 (Asia/Bangkok)
- **หัวข้อการแก้ไข:** อัปเกรด `v1.1.3` รองรับการแชร์พื้นที่เก็บข้อมูล **ทุกไดรฟ์ในเครื่อง + External USB + Mapped Network Drive + NAS / Share Drive ข้ามทุก OS** (Windows, Linux, macOS, Android/Termux)
- **วิธีแก้ไข:**
  - `app/work_storage.py`:
    - เพิ่ม `discover_drives()` สแกนไดรฟ์อัตโนมัติครบทุก OS:
      - **Windows:** สแกนทุกไดรฟ์ `A:`–`Z:` ด้วย `psutil` + `GetLogicalDrives`/`GetDriveTypeW` (แยก `Local Drive`, `USB/External`, `NAS/Network` เช่น `Z:\`) และรองรับพาธ **UNC/SMB** โดยตรง (เช่น `\\192.168.1.10\pasadhi`)
      - **Linux:** สแกนพาร์ทิชันจริง + ไดรฟ์ต่อเพิ่ม + เมานต์เครือข่าย `cifs`/`smb3`/`nfs`/`nfs4`/`sshfs`/`fuse` (ข้าม pseudo-FS อย่าง `proc`/`sysfs`/`tmpfs`/`squashfs`/`overlay`)
      - **macOS:** สแกน `/` และทุกโวลุ่มใน `/Volumes/*` (APFS/ExFAT/SMB/AFP/NFS)
      - **Android / Termux:** สแกน `/storage/emulated/0`, SD card/USB ใน `/storage/*` และ `$HOME`
    - เพิ่ม `validate_storage_target()` ตรวจความปลอดภัยพาธเข้มงวด (ป้องกัน CWE-22 Path Traversal `..`, บล็อกอักขระควบคุม, บล็อกโฟลเดอร์ระบบ `C:\Windows`, `/etc`, `/proc`, `/System`, ป้องกัน Symlink CWE-59, จำกัดสูงสุด 16 เป้าหมาย และแยกเก็บไฟล์จองในโฟลเดอร์ `pasadhi-storage/` ไม่แตะไฟล์ผู้ใช้)
    - อัปเกรด `reserve()` ให้ทำงานได้ทุก OS และทุกระบบไฟล์ (NTFS VHDX / Linux `posix_fallocate` / และ fallback อัตโนมัติเป็น preallocated `.img` แบบ chunked zero-fill + `fsync` + `_publish_file` สำหรับ NAS/SMB/NFS/ExFAT/macOS APFS/Android ที่ไม่รองรับ VHDX หรือ hard link)
    - รวมยอด `free_bytes`, `reserved_bytes`, `requested_bytes` จากทุกไดรฟ์/NAS ที่เลือกเข้าด้วยกัน เพื่อให้ `worker_resources()` และหน้า **Dashboard** แสดงความจุรวมทุกไดรฟ์/NAS ทันที
  - `app/work_gui.py`: เพิ่ม `Workspace.storage_config()`, `storage_info()`, `update_storage_paths()` และ endpoint `POST /api/storage-paths` (เพิ่ม/ติ๊กเลือก/เอาออก โดยไม่ลบไฟล์จริงบน NAS) พร้อมรองรับ `disk-reserve` ทั้งแบบจองทุกไดรฟ์ที่เลือกและเจาะจงรายไดรฟ์
  - `app/work_ui/index.html`, `app/work_ui/work.js`, `app/work_ui/work.css`: เพิ่มแผง **ไดรฟ์ในเครื่อง · External · NAS / Share Drive (ทุก OS)** ในหน้าตั้งค่า `HDD / SSD / NAS (%)` พร้อม checkbox ติ๊กเลือกหลายไดรฟ์พร้อมกัน, ช่อง `+ เพิ่มไดรฟ์ / NAS`, ปุ่ม `สแกนไดรฟ์ใหม่`, ปุ่ม `จองไดรฟ์นี้` แยกรายไดรฟ์ และปุ่ม `จองพื้นที่ดิสก์ (ทั้งหมดที่เลือก)` (CSP-safe 100%, ใช้ `textContent` ทั้งหมด)
  - `app/test_work.py`: เพิ่ม unit test `test_storage_target_validation_cross_os_and_security` และ `test_multi_drive_and_nas_storage_status_and_reservation`
- **วันเวลา:** 2026-12-07 03:18 (Asia/Bangkok)
- **ผลของการแก้ไข:**
  - `pytest app/test_work_vps.py app/test_work.py app/test_work_update.py app/test_core_runtime.py -v`: **39 passed in 12.87s**
  - `node --check app/work_ui/work.js`: **OK**
  - Live drive scan บนเครื่องทดสอบ Windows: ตรวจพบ `C:\` (`NTFS`, `9.79 GiB`) และ `D:\` (`NTFS`, `8.77 GiB`) อัตโนมัติครบถ้วน
  - Push `main` และอัปเดต tag `v1.1.3` ขึ้น GitHub เรียบร้อย
- **ค้าง/ต่อไป:**
  - ไม่มีงานค้าง (อัปเดตเครื่องเป็น `v1.1.3` ล่าสุดแล้วเลือกติ๊กไดรฟ์ `C:\`, `D:\`, `E:\` หรือเพิ่มพาธ NAS/Share Drive ได้ทันทีในหน้า ตั้งค่าในเครื่อง → HDD / SSD / NAS)

---

## 2026-12-07 03:11 (Asia/Bangkok)
- **หัวข้อการแก้ไข:** แก้ error `failed to connect to the docker API at npipe:////./pipe/dockerDesktopLinuxEngine` ตอนกด **Install AI Model** ใน `v1.1.3` — เพิ่ม **Dockerless Native Ollama Runtime & Auto-Provisioner** (ติดตั้งและรันโมเดล AI ทั้ง 20 รุ่นบนเครื่องได้ทันทีโดย **ไม่ต้องเปิดหรือติดตั้ง Docker Desktop**)
- **วิธีแก้ไข:**
  - `app/work_vps.py`:
    - เพิ่ม `_is_docker_daemon_unavailable()` ตรวจจับเมื่อ Docker Desktop/Engine ไม่ได้เปิด (`dockerDesktopLinuxEngine`, `npipe://`, `Cannot connect to the Docker daemon`) แล้ว fallback อัตโนมัติไปใช้ `_native_ollama_runtime()`
    - เพิ่ม `find_ollama_binary()` ค้นหา Ollama บนเครื่อง (PATH, `%LOCALAPPDATA%\Programs\Ollama`, `<config_dir>/ollama-runtime`, `/usr/local/bin/ollama`)
    - เพิ่ม `provision_native_ollama()` ดาวน์โหลด Ollama portable archive ทางการจาก `ollama/ollama` GitHub Releases (ตรวจ allowlist HTTPS + ตรวจ SHA-256 + `_safe_extract_zip()` ป้องกัน zip-slip) ลง `<config_dir>/ollama-runtime/` โดย **ไม่ต้องใช้สิทธิ์ Admin หรือ Docker**
    - รัน `ollama serve` บน `127.0.0.1:<ephemeral>` เท่านั้น (`OLLAMA_NO_CLOUD=1`, `OLLAMA_MODELS=<config_dir>/vps-models`, คุมโควตา `OLLAMA_NUM_THREADS` ตาม Share Policy และปิดโปรเซสสะอาดใน `finally`)
  - `app/work_gui.py`, `app/work_ui/index.html`, `app/work_ui/work.js`: ส่ง `runtime` status (`docker` / `native-ollama` / `auto-provision`) มาแสดงในหน้าตั้งค่า **ติดตั้ง AI Model บน PASADHI**
  - `app/test_work_vps.py`: เพิ่ม unit test `test_docker_npipe_unavailable_falls_back_to_native_ollama` และ `test_ollama_zip_extract_blocks_path_traversal`
- **วันเวลา:** 2026-12-07 03:11 (Asia/Bangkok)
- **ผลของการแก้ไข:**
  - `pytest app/test_work_vps.py app/test_work.py app/test_work_update.py app/test_core_runtime.py -v`: **37 passed in 15.00s**
  - `node --check app/work_ui/work.js`: **OK**
  - Push `main` และอัปเดต tag `v1.1.3` ขึ้น GitHub เรียบร้อย
- **ค้าง/ต่อไป:**
  - ไม่มีงานค้าง (กด Update ในแอป หรือรันคำสั่งอัปเดต แล้วกด **Install** โมเดลไทย/สากลได้เลยทันทีโดยไม่ต้องเปิด Docker)

---

## 2026-12-07 03:07 (Asia/Bangkok)
- **หัวข้อการแก้ไข:** เพิ่มหน้า **Interactive Resource Dashboard** (แสดงทรัพยากรรวมทั้งระบบ Pool + ทรัพยากรเครื่องนี้ที่แชร์ พร้อม **SVG Radial Gauges แบบ Interactive** + สไลเดอร์ปรับโควตาสด + **Live Graphs บน HTML5 Canvas**) และอัปเวอร์ชันระบบทั้งหมดเป็น **`v1.1.3`** พร้อมติด tag `v1.1.3`
- **วิธีแก้ไข:**
  - `app/work_gui.py`: เพิ่ม `Workspace.dashboard_snapshot()` และ endpoint `GET /api/dashboard` คืนข้อมูลแบบเรียลไทม์ทั้งทรัพยากรรวมของ Pool (รวมทุกเครื่องออนไลน์ในกลุ่ม, per-node breakdown) และเครื่องนี้ (ความจุฮาร์ดแวร์, โควตาที่แชร์, โหลด CPU/RAM จริงจาก `psutil`, Sexagesimal `60^4` impact)
  - `app/work_ui/index.html`, `app/work_ui/work.js`, `app/work_ui/work.css`:
    - เพิ่มเมนู **`◫ Dashboard`** ในแถบข้างพร้อมปุ่มสลับมุมมอง (`เทียบทั้ง 2 ฝั่ง` / `รวมทั้งระบบ` / `เฉพาะเครื่องนี้`) และปุ่ม `พัก / เปิดแชร์` สด
    - เพิ่มการ์ด KPI รวมทั้งระบบ 4 ช่อง (CPU คอร์, RAM GiB, GPU VRAM GiB, Storage GiB)
    - เพิ่ม **4 Interactive SVG Radial Gauges** (CPU, RAM, GPU, Disk) พร้อมสไลเดอร์ปรับโควตาสดใต้เกจที่ซิงก์กับหน้าตั้งค่าและอัปเดตกราฟทันที
    - เพิ่ม **2 Live HTML5 Canvas Graphs** (100% CSP-safe offline): กราฟเส้น/พื้นที่เรียลไทม์อัปเดตทุก 2 วินาทีพร้อม hover tooltip และกราฟแท่งสัดส่วนทรัพยากรแยกตามเครื่องใน LAN (สลับ CPU/RAM/VRAM/Disk ได้)
  - อัปเวอร์ชันเป็น **`1.1.3`** ครบทุกไฟล์ (`app/__init__.py`, `app/test_core_runtime.py`, `android/app/build.gradle` `versionCode 113`, `core/rust/Cargo.toml`, `core/rust/src/main.rs`, `scripts/install-all.ps1`, `scripts/install-all.sh`, `scripts/prepare_website_release.py`, `README.md`, `docs/OS-COMPATIBILITY-MATRIX.md`) และเพิ่ม unit test `test_dashboard_snapshot_combines_pool_and_local_resources`
- **วันเวลา:** 2026-12-07 03:07 (Asia/Bangkok)
- **ผลของการแก้ไข:**
  - `pytest app/test_work.py app/test_work_update.py app/test_core_runtime.py -v`: **32 passed in 11.26s**
  - `cargo +stable-x86_64-pc-windows-gnullvm test` (`pasadhi-core v1.1.3`): **5 passed; 0 failed**
  - `node --check app/work_ui/work.js`: **OK**, `install-all.ps1` pure 7-bit ASCII + PS 5.1 AST OK, `install-all.sh` LF-only, `README.md` 0 Thai chars, `prepare_website_release.py --check` ผ่านครบ
  - Push `main` และ annotated tag `v1.1.3` ขึ้น GitHub เรียบร้อย
- **ค้าง/ต่อไป:**
  - ติดตาม GitHub Actions `build` workflow ของ tag `v1.1.3` ที่ https://github.com/camponggogo/pasadhi/actions

---

## 2026-12-07 03:02 (Asia/Bangkok)
- **หัวข้อการแก้ไข:** เพิ่มระบบ **Auto-Discover & Auto-Activate Group** ในหน้า **Worker List** ให้ค้นหากลุ่มในเครือข่าย LAN อัตโนมัติและเข้าร่วมทันทีเมื่อค้นเจอ โดยไม่ต้องกดปุ่ม "ค้นหากลุ่ม"
- **วิธีแก้ไข:**
  - `app/work_gui.py`: เพิ่ม `Workspace.discover_groups(auto_join=True)` ใน `/api/fleet-discover` — เมื่อพบกลุ่มที่ประกาศใน LAN และเครื่องนี้ยังไม่ได้เป็น Coordinator เอง (และไม่ได้กด `Exit group` ออกมา) จะเรียก `join_group()` เข้าร่วมและเริ่มส่ง heartbeat ทันทีโดยอัตโนมัติ (รวมถึงสลับอัตโนมัติหาก Coordinator เดิมเปลี่ยน IP/หายไป)
  - `app/work_ui/work.js`: เรียก `discoverGroups({silent: true, autoJoin: true})` อัตโนมัติทันทีตอนเปิดแอป, ตอนเปิดแท็บ **Worker List**, และสแกนเบื้องหลังทุก 12 วินาที (เคารพปุ่ม `Exit group` ไม่ดึงกลับหากผู้ใช้ตั้งใจออก และลบ interval ซ้ำออก)
  - `app/test_work.py`: เพิ่ม `test_auto_discover_activates_group_immediately_and_respects_exit`
- **วันเวลา:** 2026-12-07 03:02 (Asia/Bangkok)
- **ผลของการแก้ไข:**
  - `pytest app/test_work.py app/test_work_update.py app/test_core_runtime.py -v`: **31 passed in 10.42s**
  - `node --check app/work_ui/work.js`: **OK**
  - Push ขึ้น `origin/main` เรียบร้อย
- **ค้าง/ต่อไป:**
  - ไม่มีงานค้าง

---

## 2026-12-07 02:47 (Asia/Bangkok)
- **หัวข้อการแก้ไข:** แก้สาเหตุ `telnet <IP> 9443` ไม่ติดและ 2 เครื่องใน LAN มองไม่เห็นกันใน Worker List — เพิ่ม **TCP LAN Coordinator Server จริงบนพอร์ต `9443`** (`LanGroupServer`), **Worker Heartbeat อัตโนมัติ** (`LanHeartbeatRunner`), และแก้บั๊กกดเข้าร่วมกลุ่มชื่อซ้ำกัน (`wapakpetch`)
- **วิธีแก้ไข:**
  - `app/work_groups.py`:
    - เพิ่ม `LanGroupServer` เปิดฟัง TCP จริงบน `0.0.0.0:<port>` (เช่น `9443`, กั้นเฉพาะ private LAN IP / loopback ปฏิเสธ public IP ด้วย 403) พร้อม endpoint `GET /v1/lan/health`, `GET /v1/lan/fleet?group=...`, `POST /v1/lan/heartbeat`
    - เพิ่ม `send_lan_heartbeat`, `fetch_lan_fleet`, และ `LanHeartbeatRunner` ส่งสถานะทรัพยากร (CPU/RAM/VRAM/Disk) ทุก 5 วินาทีเมื่อเข้าร่วมกลุ่มของเครื่องอื่น
    - ปรับ key ของ `discover_lan_groups()` เป็น `(group, host, port)` เพื่อไม่ให้กลุ่มชื่อเดียวกันจาก 2 เครื่องทับกัน
  - `app/work_fleet.py` & `app/work_gui.py`:
    - เปิด `LanGroupServer` อัตโนมัติเมื่อสร้าง/ประกาศกลุ่ม และกู้คืนอัตโนมัติทุกครั้งที่เปิดแอป (`_restore_active_lan_group`)
    - แก้ `join_group(group, discovered=...)` ให้อัปเดตโปรไฟล์ `pqc-groups/<slug>.json` ชี้ไปที่ Coordinator ปลายทางแม้มีชื่อกลุ่มเดียวกันอยู่แล้วในเครื่อง พร้อมหยุด broadcast ตัวซ้ำและเริ่มส่ง heartbeat ทันที
    - อัปเดต `fleet_view()` ให้ดึงรายชื่อ Worker สดจาก Coordinator (แสดงครบ `2/2 ออนไลน์` พร้อมรวม CPU/RAM/VRAM/Disk ทั้งสองเครื่อง และแจ้งเตือนชัดเจนหากไฟร์วอลล์บล็อก TCP 9443)
  - `app/work_ui/work.js`: แสดงสถานะ `TCP พร้อมรับเครื่องลูกข่าย` และ auto-refresh หน้า **Worker List** ทุก 5 วินาทีขณะเปิดหน้านี้อยู่
  - `app/test_work.py`: เพิ่ม `test_two_machine_lan_tcp_coordinator_and_same_name_group_join` ทดสอบ TCP connect จริง, 2-node heartbeat + fleet รวม 2/2 ออนไลน์, และการเข้าร่วมกลุ่มชื่อซ้ำกัน
- **วันเวลา:** 2026-12-07 02:47 (Asia/Bangkok)
- **ผลของการแก้ไข:**
  - `pytest app/test_work.py app/test_work_update.py app/test_core_runtime.py -v`: **30 passed in 10.31s**
  - `node --check app/work_ui/work.js`: **OK**
  - Push ขึ้น `origin/main` เรียบร้อย
- **ค้าง/ต่อไป:**
  - อัปเดตโค้ดทั้ง 2 เครื่อง (Windows และ CachyOS) หาก CachyOS เปิด `ufw`/`firewalld` ให้เปิดพอร์ต `9443/tcp` และ `45871/udp` จากนั้นกด `เข้าร่วมกลุ่มนี้` บน Windows จะเห็น `2/2 ออนไลน์` ทั้งสองเครื่องทันที

---

## 2026-12-07 02:31 (Asia/Bangkok)
- **หัวข้อการแก้ไข:** แก้ URL หน้าซื้อเครดิตทั้งหมดเป็น **`https://campong.co.th/projects/pasadhi/payment`** (แก้ `/project/` → `/projects/` ทุกไฟล์) พร้อมเพิ่มการส่ง **Device ID + Machine Token + เข้ารหัส PQC ทั้ง 2 ฝั่ง (ML-KEM-768 + AES-256-GCM + WebCrypto PQC Fragment Box)**
- **วิธีแก้ไข:**
  - แก้ URL `campong.co.th/project/pasadhi/payment` → **`campong.co.th/projects/pasadhi/payment`** ครบทุกไฟล์ (`app/work_gui.py`, `app/work_ui/index.html`, `web/index.html`, `web/th/index.html`, `web/payment/*`, `README.md`, `app/test_work.py`) เหลือ 0 จุด
  - สร้าง `app/work_pqc_payment.py`:
    - สร้างคู่กุญแจ **ML-KEM-768 (NIST FIPS 203)** ประจำเครื่อง (`payment-keys/machine.{private,public}`, `chmod 0o600`) ผ่าน `pasadhi-pqc -vault init`
    - **ขาออก (App → `campong.co.th/projects/pasadhi/payment`):** ส่ง `device`, `machine_token`, `pqc=mlkem768-v1`, `pqc_fp` และเข้ารหัส payload พร้อม `client_mlkem768_pub` ใน URL fragment `#pqc_box=...` (SHA-256-CTR + Encrypt-then-MAC HMAC-SHA-256, ไม่หลุดเข้า server access logs) + รองรับ `#pqc_sealed=...` (ML-KEM-768 + AES-256-GCM) เมื่อตั้งค่า public key ของเซิร์ฟเวอร์
    - **ขาเข้า (Payment → App `POST /api/pool-token`):** รองรับ **`pqc1.<base64url>`** ที่ Global Center เข้ารหัส ML-KEM-768 + AES-256-GCM เฉพาะ `client_mlkem768_pub` ของเครื่องนี้ ถอดรหัสด้วย `pasadhi-pqc -vault open` และตรวจจับคู่ `device_id` + `machine_token` (ปฏิเสธ Token ที่มาจากเครื่องอื่นทันที)
  - อัปเดต `web/payment/payment.js` & `web/payment/index.html`: ถอดรหัสและตรวจ HMAC-SHA-256 ของ `#pqc_box=...` ผ่าน WebCrypto `crypto.subtle` ในเบราว์เซอร์, ลบ fragment ออกจาก URL bar ทันที, แสดง `PQC Verified` + `ML-KEM-768 Public Key Fingerprint`, และส่งต่อ `client_mlkem768_pub` + `pqc_fp` ไปกับ Checkout
  - เพิ่ม unit test `test_two_way_pqc_payment_encryption_and_mlkem768_return` ใน `app/test_work.py` ทดสอบทั้ง PQC Box tamper rejection, ML-KEM-768 seal/open จริง และ Python ↔ WebCrypto interop
- **วันเวลา:** 2026-12-07 02:31 (Asia/Bangkok)
- **ผลของการแก้ไข:**
  - `pytest app/test_work.py app/test_work_update.py app/test_core_runtime.py -v` (พร้อมไบนารีจริง `pasadhi-pqc-windows-amd64.exe`): **29 passed in 6.99s**
  - `Python <-> Browser WebCrypto PQC Box Interop`: **OK**, `node --check` ผ่านทุกไฟล์ JS
  - `python scripts/prepare_website_release.py --check`: **Verified 26 download versions** และตรวจเหลือ 0 จุดของ `/project/pasadhi/payment`
  - Push ขึ้น `origin/main` เรียบร้อย
- **ค้าง/ต่อไป:**
  - อัปโหลดโฟลเดอร์ `web/payment/` ล่าสุดขึ้นพาธ `/projects/pasadhi/payment/` บนเซิร์ฟเวอร์ `campong.co.th`

---

## 2026-12-07 02:22 (Asia/Bangkok)
- **หัวข้อการแก้ไข:** แก้ระบบ **Update** ให้กดแล้ว **Auto-Update ทันทีใน 1 คลิก และ Restart โปรแกรมอัตโนมัติ** รองรับทั้งเครื่องที่ติดตั้งผ่าน Git (`install-all.ps1` / `install-all.sh`) และแพ็กเกจ Windows standalone `pasadhi-work.exe` / `.zip` บน GitHub Releases
- **วิธีแก้ไข:**
  - `app/work_update.py`:
    - เพิ่ม `pasadhi-work.exe` ใน `platform_names()` (รองรับไฟล์เดี่ยวที่ CI อัปโหลดขึ้น Release `v1.1.2` พร้อมตรวจ SHA-256 และ header `MZ`)
    - เพิ่ม `git_install_root()` ตรวจโฟลเดอร์ติดตั้ง Git และ allowlist เฉพาะ `origin` ของ `camponggogo/pasadhi` เท่านั้น
    - เพิ่มโหมด `kind='auto'` / `'git'` (`_git_fetch` + `checkout --force FETCH_HEAD`) พร้อม `_spawn_restarted_git_app()` เปิดโปรเซสใหม่แบบ detached (`DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP` บน Windows / `start_new_session=True` บน POSIX) แล้วคืน `{'restart': True}`
  - `app/work_gui.py`: เพิ่มดีเลย์ `0.35s` ก่อนสั่งปิดเซิร์ฟเวอร์เก่าใน `/api/update-apply` เพื่อให้ UI รับคำตอบ JSON เสร็จเรียบร้อยก่อนรีสตาร์ตเข้าโปรเซสใหม่
  - `app/work_ui/index.html` & `app/work_ui/work.js`: เพิ่มปุ่มหลัก **`อัปเดตเป็น v... และรีสตาร์ตอัตโนมัติ`** (`#auto-update`) ที่กดครั้งเดียวดึงอัปเดต → เมื่อ `state === 'ready'` เรียก `applyDownloadedUpdate()` ให้อัตโนมัติทันทีโดยไม่ต้องกดซ้ำ
  - `app/test_work_update.py`: อัปเดต test `work_fleet.discover` และเพิ่ม unit test ใหม่ 2 ตัว (`test_windows_updater_accepts_standalone_exe_asset`, `test_git_auto_update_and_restart_flow`)
- **วันเวลา:** 2026-12-07 02:22 (Asia/Bangkok)
- **ผลของการแก้ไข:**
  - `pytest app/test_work.py app/test_work_update.py app/test_core_runtime.py -v`: **28 passed in 6.20s**
  - `node --check app/work_ui/work.js`: **OK**
  - Push ขึ้น `origin/main` เรียบร้อย
- **ค้าง/ต่อไป:**
  - เครื่องที่เปิดรุ่นเก่าก่อนหน้าให้ดึงอัปเดตครั้งนี้ 1 ครั้ง จากนั้นในอนาคตสามารถกดปุ่ม **อัปเดตทันทีและรีสตาร์ต** ในหน้า Update ของแอปได้เลยตลอดไป

---

## 2026-12-07 02:18 (Asia/Bangkok)
- **หัวข้อการแก้ไข:** ปรับหน้า Payment เป็นหน้าเลือกแพ็กเกจเครดิตที่รับ **Machine Binding Token ประจำเครื่อง** + คืน **Internet Pool Token** กลับเข้าแอป PASADHI Work เพื่อออนไลน์ทรัพยากรเข้าสู่ Internet Pool, และ **ปิดปุ่มซื้อเครดิตชั่วคราวในช่วงทดสอบฟรี (Free Beta)** ทั้งในแอปและบนหน้าเว็บจนกว่าจะแจ้งอัปเดต
- **วิธีแก้ไข:**
  - `app/work_gui.py`: เพิ่ม `BILLING_ENABLED = False` (เปิดได้ด้วย `PASADHI_BILLING_ENABLED=1` หรืออัปเดตรุ่นถัดไป), เพิ่ม `machine_binding()` ส่งเฉพาะ `device_id` (`psd_...`) และแฮช `machine_token` (`token_hash[:32]` ไม่เปิดเผย secret token จริง) ใน `payment_url()`, ปิดการเปิด URL จาก `/api/open-payment` ระหว่างช่วงทดสอบฟรี, และเพิ่ม `GET /api/credits-status` + `POST /api/pool-token` สำหรับบันทึก/ล้าง **Internet Pool Token** ลง `config.json`
  - `app/work_ui/index.html`, `app/work_ui/work.js`, `app/work_ui/work.css`: เพิ่มแบนเนอร์ **ช่วงทดสอบ (Free Beta) · ใช้งานฟรีทั้งหมด**, แสดง `Device ID` + `Machine Binding Token` ประจำเครื่อง, ปิดการกดปุ่มซื้อเครดิตทั้งหมด (`disabled`), และเพิ่มฟอร์มวาง **Internet Pool Token** เพื่อออนไลน์ทรัพยากรเข้าสู่ Internet Pool
  - `web/payment/payment-config.js`, `web/payment/index.html`, `web/payment/payment.js`, `web/payment/payment.css`: เพิ่ม `freeTestingMode: true` (ปิดปุ่มชำระเงินชั่วคราว), แสดงกล่อง `Device ID` + `Machine Binding Token` ที่ส่งมาจากแอป, ผูก `client_reference_id = <device_id>__<machine_token>__<orderRef>` เข้า Stripe Checkout, และเพิ่มกล่องแสดง **Internet Pool Token** (`?pool_token=...`) พร้อมปุ่มคัดลอกกลับไปวางในแอป
  - `app/test_work.py`: เพิ่ม test ตรวจ `payment_url` พร้อม `device_id`/`machine_token`, ตรวจว่าไม่รั่ว secret token จริง, ตรวจ Free Beta lock (`billing_enabled=False`) และ `save_pool_token` validation
- **วันเวลา:** 2026-12-07 02:18 (Asia/Bangkok)
- **ผลของการแก้ไข:**
  - `pytest app/test_work.py app/test_core_runtime.py -v`: **22 passed in 6.06s**
  - `node --check app/work_ui/work.js`, `web/payment/payment-config.js`, `web/payment/payment.js`: **OK**
  - Push ขึ้น `origin/main` เรียบร้อย
- **ค้าง/ต่อไป:**
  - อัปโหลดโฟลเดอร์ `web/payment/` ขึ้นโฮสติ้งที่ `https://campong.co.th/project/pasadhi/payment/` เพื่อไม่ให้ขึ้น 404 เมื่อพร้อมเปิดขายจริง (เปลี่ยน `freeTestingMode: false` + ใส่ 4 ลิงก์ `buy.stripe.com/...` และเปิด `BILLING_ENABLED = True` ในอัปเดตถัดไป)

---

## 2026-12-07 02:11 (Asia/Bangkok)
- **หัวข้อการแก้ไข:** เชื่อมต่อ **Stripe Monthly Recurring Subscription** ทั้ง 4 แพ็กเกจ (`prod_VlGaS1DOQYQZ2G`, `prod_VlGb0QJ3ibquPl`, `prod_VlGdvc2x7541d1`, `prod_VlGh8rH7xwcYMS`) ลงในแอป PASADHI Work (`app/work_gui.py`, `app/work_ui/index.html`) และหน้าชำระเงิน `web/payment/` พร้อมรองรับ `https://buy.stripe.com/...` Payment Links แบบปลอดภัย
- **วิธีแก้ไข:**
  - `app/work_gui.py`: เพิ่ม `STRIPE_SUBSCRIPTION_PLANS` (allowlist ครบทั้ง 4 Stripe Product ID รายเดือน: Starter ฿300/300 Credits, Pro ฿1,490/1,640 Credits, Team ฿4,900/5,880 Credits, Enterprise ฿18,900/24,570 Credits) และส่ง `?plan=...&billing=monthly&method=stripe&product=prod_...` ไปยัง `https://campong.co.th/project/pasadhi/payment`
  - `app/work_ui/index.html`: อัปเดตหน้า **ซื้อเครดิต · Global Center** ให้แสดงราคาแบบรายเดือน (`/ เดือน`), จำนวน Credits (1 unit = 1 Credit) และ Stripe Product ID ทั้ง 4 แพ็กเกจ
  - `web/payment/payment-config.js`, `web/payment/index.html`, `web/payment/payment.js`: เพิ่ม `stripeProducts` ทั้ง 4 รหัส + ช่อง `stripePaymentLinks` (ตรวจ origin เข้มงวดเฉพาะ `https://buy.stripe.com` ป้องกัน open redirect), แสดง Stripe Product ID ในสรุปรายการ, เปิดแท็บ Stripe อัตโนมัติเมื่อรับ `?method=stripe` และส่ง `client_reference_id` + `prefilled_email` ไป Stripe Checkout
  - `app/test_work.py`: อัปเดต `test_global_center_payment_url_allowlist` ให้ตรวจครบทั้ง 4 Stripe Product ID และ `billing=monthly`
- **วันเวลา:** 2026-12-07 02:11 (Asia/Bangkok)
- **ผลของการแก้ไข:**
  - `pytest app/test_work.py app/test_core_runtime.py -v`: **21 passed in 6.48s**
  - `node --check web/payment/payment-config.js` & `web/payment/payment.js`: **OK**
  - Push ขึ้น `origin/main` เรียบร้อย
- **ค้าง/ต่อไป:**
  - ใน Stripe Dashboard ของแต่ละ Product กด `... → Create payment link` แล้วนำ URL `https://buy.stripe.com/...` ทั้ง 4 ลิงก์มาวางใน `web/payment/payment-config.js` (หรือส่งมาให้ผมใส่และ push ให้ทันที)

---

## 2026-12-07 01:40 (Asia/Bangkok)
- **หัวข้อการแก้ไข:** อัปเวอร์ชันระบบเป็น **`v1.1.2`** ครบทุกแพลตฟอร์ม (`app/__init__.py`, `android/app/build.gradle`, `core/rust`, `scripts/install-all.*`, `README.md`, `docs/OS-COMPATIBILITY-MATRIX.md`) พร้อม push `main` และติด tag `v1.1.2` ให้ GitHub Actions สร้าง Release อัตโนมัติ
- **วิธีแก้ไข:**
  - ปรับ `DESKTOP_VERSION = '1.1.2'` ใน `app/__init__.py` และอัปเดต `test_patch_version_is_1_1_2` ใน `app/test_core_runtime.py`
  - ปรับ `versionCode 112` / `versionName '1.1.2'` ใน `android/app/build.gradle`
  - ปรับ `version = "1.1.2"` ใน `core/rust/Cargo.toml` และ `VERSION = "1.1.2"` ใน `core/rust/src/main.rs`
  - ปรับสคริปต์ติดตั้ง `scripts/install-all.ps1` (pure 7-bit ASCII, no BOM) และ `scripts/install-all.sh` (LF-only) เป็น `v1.1.2`, เพิ่ม `'1.1.2'` ใน `PUBLISHED_RELEASES` ของ `scripts/prepare_website_release.py`
  - เพิ่มตารางเวอร์ชัน **`v1.1.2`** ใน `README.md` (100% ภาษาอังกฤษ) และอัปเดต `docs/OS-COMPATIBILITY-MATRIX.md`
  - ติด annotated tag `v1.1.2` และ push ขึ้น `origin` เพื่อทริกเกอร์ `.github/workflows/release.yml` สร้างแพ็กเกจทุก OS อัตโนมัติ
- **วันเวลา:** 2026-12-07 01:40 (Asia/Bangkok)
- **ผลของการแก้ไข:**
  - `pytest app/test_work.py app/test_core_runtime.py -v`: **21 passed in 5.54s**
  - `cargo +stable-x86_64-pc-windows-gnullvm test` (`pasadhi-core v1.1.2`): **5 passed; 0 failed**
  - `scripts/install-all.ps1` pure 7-bit ASCII + PowerShell 5.1 AST OK, `scripts/install-all.sh` LF-only, `README.md` 0 Thai chars, `prepare_website_release.py --check` ผ่านครบ
  - Push `main` และ tag `v1.1.2` ขึ้น GitHub เรียบร้อย
- **ค้าง/ต่อไป:**
  - ติดตาม GitHub Actions `build` workflow ของ tag `v1.1.2` ให้สร้างและอัปโหลด Release assets ครบทุก OS ที่ https://github.com/camponggogo/pasadhi/actions

---

## 2026-12-07 01:33 (Asia/Bangkok)
- **หัวข้อการแก้ไข:** แก้บั๊ก `RuntimeError: pasadhi-core-windows-amd64.exe failed (2)` บน `GET /api/fleet` เมื่อผู้ใช้ตั้งค่าแชร์ GPU (`gpu_pct`) เป็น `91–100%`
- **วิธีแก้ไข:**
  - `core/rust/src/main.rs`: ขยายเพดาน `--vram-pct` จาก `90` เป็น `100` ให้ตรงกับ `app/budget.py` (`Share.clamp()` `0..100`) และสไลเดอร์ GPU ในหน้าตั้งค่า
  - `app/core_runtime.py`: เพิ่มการ clamp ค่าอินพุตและครอบ `_run_json` ด้วย `try ... except (RuntimeError, OSError, ValueError)` เพื่อให้เครื่องที่มีไบนารี `pasadhi-core` รุ่นเก่า (ที่ยังไม่คอมไพล์ใหม่) fallback มาใช้สูตร Sexagesimal ใน Python ได้ทันทีโดยไม่ crash
  - `app/work_gui.py`: เพิ่ม `RuntimeError` ใน `except` ของ `do_GET` เพื่อไม่ให้เกิด traceback หลุดออก HTTP server
  - `app/test_work.py`: เพิ่ม regression test `test_evaluate_budget_handles_gpu_100_and_binary_fallback`
- **วันเวลา:** 2026-12-07 01:33 (Asia/Bangkok)
- **ผลของการแก้ไข:**
  - `pytest app/test_work.py app/test_core_runtime.py -v`: **21 passed in 6.82s**
  - `cargo +stable-x86_64-pc-windows-gnullvm test`: **5 passed; 0 failed**
  - Push ขึ้น `origin/main` เรียบร้อย
- **ค้าง/ต่อไป:**
  - ไม่มีงานค้าง

---

## 2026-12-07 01:18 (Asia/Bangkok)
- **หัวข้อการแก้ไข:** เพิ่มปุ่ม **`+ สร้าง Group`** พร้อมระบบประกาศกลุ่มให้ทุกเครื่องในเครือข่าย LAN มองเห็นอัตโนมัติ (mDNS `_pasadhi-group._tcp.local.` + UDP Broadcast พอร์ต `45871`) และกดเข้าร่วมได้ใน 1 คลิกในหน้า **Worker List**
- **วิธีแก้ไข:**
  - สร้าง `app/work_groups.py`: โมดูลสร้าง/บันทึกโปรไฟล์กลุ่ม (`pqc-groups/<slug>.json`, atomic write, `0o600`), ตรวจความปลอดภัย slug (รองรับชื่อภาษาไทยโดยแปลงเป็น slug DNS-safe อัตโนมัติ, ป้องกัน path traversal) และตรวจ private LAN IPv4 (ป้องกัน SSRF ไม่รับ public/loopback/link-local IP), พร้อมคลาส `GroupBroadcaster` (mDNS + UDP responder/beacon) และฟังก์ชัน `discover_lan_groups()`
  - อัปเดต `app/work_fleet.py` และ `app/work_gui.py`: เพิ่ม endpoint `POST /api/fleet-create` (สร้าง+บันทึก+ประกาศ LAN+เข้าร่วมอัตโนมัติ), `POST /api/fleet-broadcast` (เริ่ม/หยุดประกาศ), อัปเกรด `POST /api/fleet-discover` ให้สแกนหากลุ่มที่ประกาศใน LAN จริง, อัปเกรด `POST /api/fleet-join` ให้เข้าร่วมกลุ่มที่พบใน LAN ได้ใน 1 คลิก และปิด `broadcaster` อัตโนมัติเมื่อปิดเซิร์ฟเวอร์
  - อัปเดต `app/work_ui/index.html`, `app/work_ui/work.js`, `app/work_ui/work.css`: เพิ่มปุ่ม **`+ สร้าง Group`**, ฟอร์มสร้างและประกาศ Group, การ์ดแสดงกลุ่มที่กำลังประกาศ/พบในเครือข่าย LAN พร้อมปุ่ม **`เข้าร่วมกลุ่มนี้`** และ **`หยุดประกาศ`** (render ด้วย `textContent` ทั้งหมด ปลอด XSS)
  - เพิ่ม unit test 3 ตัวใน `app/test_work.py` ครอบคลุม slug/SSRF validation, create/broadcast/join workflow, และ UDP broadcast-discover round-trip จริง
- **วันเวลา:** 2026-12-07 01:18 (Asia/Bangkok)
- **ผลของการแก้ไข:**
  - `pytest app/test_work.py -v`: **13 passed in 4.81s**
  - `node --check app/work_ui/work.js`: **OK** (0 syntax errors)
  - Push ขึ้น `origin/main` เรียบร้อย
- **ค้าง/ต่อไป:**
  - ไม่มีงานค้าง (เครื่องที่ติดตั้งไว้แล้วรันคำสั่งอัปเดตด่วนเพื่อรับปุ่ม `+ สร้าง Group` ได้ทันที)

---

## 2026-12-07 01:06 (Asia/Bangkok)
- **หัวข้อการแก้ไข:** เพิ่มขั้นตอนสุดท้ายในสคริปต์ติดตั้งครบทั้ง 4 แพลตฟอร์ม (**Windows, Linux, macOS, Android Termux**) ให้ **ถามยืนยันก่อน** สร้าง Desktop/Home Screen Shortcut และ System Startup (รองรับ `curl | bash` ผ่าน `/dev/tty`, `irm | iex`, และ auto-skip ปลอดภัยใน CI พร้อมตัวแปร `PASADHI_DESKTOP_SHORTCUT` / `PASADHI_STARTUP`)
- **วิธีแก้ไข:**
  - `scripts/install-all.ps1` (Windows): ย้ายการสร้าง shortcut มาไว้ขั้นตอนสุดท้าย `Step 8/8`, เพิ่ม `Confirm-YesNo` + `New-PasadhiShortcut` ถามผู้ใช้ก่อนสร้าง `Desktop\PASADHI Work.lnk` และ `Startup\PASADHI Work.lnk` (`WindowStyle=7`, zero-admin), คงสภาพ pure 7-bit ASCII ไม่มี BOM
  - `scripts/install-all.sh` (Linux, macOS, Android Termux): เพิ่ม `IS_ANDROID` detection (`TERMUX_VERSION` / `com.termux`), `ask_yes_no` อ่านจาก `/dev/tty` (ไม่ค้างใน CI/Docker) และ `Step 8/8` สร้าง:
    - **Linux:** `Desktop/pasadhi-work.desktop` + App Menu (`~/.local/share/applications/pasadhi-work.desktop`) + Startup (`~/.config/autostart/pasadhi-work.desktop`)
    - **macOS:** `~/Desktop/PASADHI Work.command` + Startup LaunchAgent (`~/Library/LaunchAgents/co.th.campong.pasadhi.work.plist` สร้างด้วย `plistlib` ป้องกัน XML injection)
    - **Android (Termux):** `~/.shortcuts/PASADHI Work` + ไอคอน (Termux:Widget) และ `~/.termux/boot/start-pasadhi.sh` (Termux:Boot) สิทธิ์ `chmod 700`
  - `scripts/setup-android-shortcuts.sh` + `scripts/build_desktop.py`: สร้างสคริปต์ตั้งค่า shortcut & startup แยกสำหรับชุด `PASADHI-*-android-termux.zip` พร้อมตั้งสิทธิ์ executable `0o755` ใน ZIP
  - `README.md`: อัปเดตคำอธิบาย env overrides (`PASADHI_DESKTOP_SHORTCUT`, `PASADHI_STARTUP`) และรายการฟีเจอร์ทั้ง 4 แพลตฟอร์ม
- **วันเวลา:** 2026-12-07 01:06 (Asia/Bangkok)
- **ผลของการแก้ไข:**
  - `scripts/install-all.ps1`: pure 7-bit ASCII (no BOM, `30,084` bytes), PowerShell 5.1 AST parse 0 errors, ทดสอบสร้าง `.lnk` ผ่าน
  - `scripts/install-all.sh` (`21,024` bytes) & `scripts/setup-android-shortcuts.sh` (`2,968` bytes): LF-only, `bash -n` ผ่านทั้ง 2 ไฟล์, ทดสอบสร้างไฟล์ Termux shortcut/icon/boot จริงใน temp `HOME` ผ่านครบ
  - `python -m py_compile scripts/build_desktop.py` และ `python scripts/prepare_website_release.py --check` (`Verified 26 download versions, download tables and latest v1.1.1.`) ผ่านครบ และ push ขึ้น `origin/main`
- **ค้าง/ต่อไป:**
  - ไม่มีงานค้าง (Release `v1.1.2` ถัดไปจะรวม `setup-android-shortcuts.sh` ไว้ใน `PASADHI-*-android-termux.zip` อัตโนมัติ)

---

## 2026-12-06 22:44 (Asia/Bangkok)
- **หัวข้อการแก้ไข:** เพิ่มคำสั่ง **Quick Update & Launch** (Linux/macOS และ Windows PowerShell + `--browser` mode) ลงใน `README.md` และ `docs/OS-COMPATIBILITY-MATRIX.md` แล้ว push ขึ้น GitHub `main`
- **วิธีแก้ไข:**
  - เพิ่มหัวข้อ `Quick Update & Launch (Already Installed)` ใน `README.md` ใต้ส่วน One-Line Full-Stack Install (รวมคำสั่ง `git -C "$HOME/pasadhi" fetch --depth 1 origin main && git -C "$HOME/pasadhi" checkout FETCH_HEAD && "$HOME/pasadhi/start-pasadhi.sh"` และ `--browser` รวมถึงคำสั่ง PowerShell ของ Windows)
  - เพิ่มบันทึกบั๊กข้อ 9 (Linux GTK/Qt UI fallback) และส่วน `4. Quick Update & Launch Commands` ใน `docs/OS-COMPATIBILITY-MATRIX.md`
- **วันเวลา:** 2026-12-06 22:44 (Asia/Bangkok)
- **ผลของการแก้ไข:**
  - ตรวจ `python scripts/prepare_website_release.py --check` ผ่าน (`Verified 26 download versions, download tables and latest v1.1.1.`) และ push ขึ้น `origin/main` เรียบร้อย
- **ค้าง/ต่อไป:**
  - ไม่มีงานค้าง

---

## 2026-12-06 22:33 (Asia/Bangkok)
- **หัวข้อการแก้ไข:** แก้บั๊ก Linux GTK/Qt UI crash (`pywebview WebViewException`) ให้ตรวจจับทั้ง GTK+WebKit2 และ Qt WebEngine อัตโนมัติ, สลับเปิดเบราว์เซอร์อัตโนมัติพร้อมแสดง URL เมื่อไม่มี desktop webview backend, และเปิด `--system-site-packages` ใน Linux `.venv`
- **วิธีแก้ไข:**
  - `app/work_window.py`: เพิ่ม `_detect_linux_gui()` ตรวจ `DISPLAY`/`WAYLAND_DISPLAY` ก่อน, ลอง GTK 3 + WebKit2 4.1/4.0 (พร้อมตั้ง `WEBKIT_DISABLE_DMABUF_RENDERER=1` กันจอดำบน Wayland/NVIDIA/VM) และ fallback ไป Qt WebEngine (`PyQt6`/`PySide6`/`PyQt5`/`qtpy` สำหรับ KDE/CachyOS/Arch), แปลง exception จาก `webview.start()` เป็น `RuntimeError` และกัน `pystray` ไม่ให้ทำแอปค้าง
  - `app/work_gui.py`: เปลี่ยน `except (ImportError, OSError, RuntimeError)` เป็น `except Exception` เพื่อดัก `webview.errors.WebViewException` ได้ครบ, เพิ่ม `_open_browser_fallback()` + `_launch_system_browser()` (allowlist เบราว์เซอร์ปลอดภัย ไม่มี `shell=True`), ล้าง callback หน้าต่างเก่าและผูก `server.on_quit = stop_event.set` พร้อมพิมพ์ URL `http://127.0.0.1:<port>/#<token>` ออก terminal เสมอ
  - `scripts/install-all.sh`: สร้าง `.venv` บน Linux ด้วย `--system-site-packages` เพื่อให้มองเห็น `python-gobject` (GTK) หรือ `PyQt`/`PySide` (Qt) ของระบบทันทีโดยไม่ต้องคอมไพล์ `PyGObject` ใหม่
  - `app/test_work.py`: เพิ่ม regression test 2 ตัวสำหรับ Linux headless detection และ fallback เปิดเบราว์เซอร์เมื่อ `pywebview` โยน `WebViewException`
- **วันเวลา:** 2026-12-06 22:33 (Asia/Bangkok)
- **ผลของการแก้ไข:**
  - รัน `pytest app/test_work.py -v`: **10 passed in 0.86s (0 warnings)**
  - ตรวจ `scripts/install-all.sh` เป็น LF-only (`13,279` bytes, 0 CRLF) และ push ขึ้น `origin/main`
- **ค้าง/ต่อไป:**
  - บนเครื่อง Linux ที่ติดตั้งไว้แล้ว สามารถรัน `git -C ~/pasadhi fetch --depth 1 origin main && git -C ~/pasadhi checkout FETCH_HEAD` แล้วรัน `~/pasadhi/start-pasadhi.sh` (หรือรัน one-line installer ใหม่) เพื่อรับตัวแก้ทันที

---

## 2026-12-06 19:50 (Asia/Bangkok)
- **หัวข้อการแก้ไข:** เตรียมระบบขออนุมัติและเซ็นชื่อ Windows Publisher อัตโนมัติครบทุกเงื่อนไขของ **SignPath Foundation (ฟรีสำหรับ MIT)** และ **PFX/Trusted Signing** (`CODE_SIGNING_POLICY.md`, `PRIVACY.md`, `.github/workflows/release.yml`, `docs/SIGNPATH-APPLICATION-READY.md`) และ push ขึ้น `main`
- **วิธีแก้ไข:**
  - สร้าง `CODE_SIGNING_POLICY.md` และ `PRIVACY.md` ที่ root ของ repo ตามเงื่อนไขบังคับของ SignPath Foundation Open Source Program พร้อมใส่ลิงก์ชัดเจนที่หัว `README.md`
  - เพิ่มขั้นตอนเซ็นชื่อ Windows `.exe` อัตโนมัติใน `.github/workflows/release.yml` (ประกาศ `HAS_PFX` และ `SIGNPATH_READY` ที่ job-level `env:` ของ `desktop`, รองรับทั้ง `signpath/github-action-submit-signing-request@v3` โดยแยกชื่อ artifact `unsigned-PASADHI-windows` → เซ็นแล้วอัปโหลดเป็น `PASADHI-windows` เพื่อไม่ชนกับ `download-site`/`release`, และรองรับ `scripts/sign_windows.ps1` เมื่อตั้งค่า `PASADHI_SIGN_PFX_BASE64`) โดยกั้นเงื่อนไข `if` ไว้ปลอดภัยไม่กระทบ build ปัจจุบัน
  - สร้าง `docs/SIGNPATH-APPLICATION-READY.md` รวมข้อความพร้อมคัดลอกกรอกใบสมัคร SignPath Foundation, Microsoft Security Intelligence WDSI (พร้อม SHA-256 ของ `PASADHI-1.1.1-windows-x64.zip`) และ Microsoft Trusted Signing
- **วันเวลา:** 2026-12-06 19:52 (Asia/Bangkok)
- **ผลของการแก้ไข:**
  - ตรวจ `yaml.safe_load` ของ `.github/workflows/release.yml` ผ่าน (`YAML OK`, ครบ 7 jobs) และ `python scripts/prepare_website_release.py --check` ผ่าน (`Verified 26 download versions, download tables and latest v1.1.1.`) พร้อม push ขึ้น `origin/main` เพื่อให้หน้าเว็บตรวจสอบของ SignPath เห็น `CODE_SIGNING_POLICY.md` และ `PRIVACY.md` ทันที
- **ค้าง/ต่อไป:**
  - เจ้าของโครงการกดยื่นใบสมัครด้วยตนเอง (KYC/ข้อตกลงกฎหมาย) ที่ https://about.signpath.io/product/open-source หรือส่งไฟล์ `v1.1.1` ที่ https://www.microsoft.com/en-us/wdsi/filesubmission แล้วนำ Token ที่ได้มาวางใน GitHub Secrets

---

## 2026-12-06 18:03 (Asia/Bangkok)
- **หัวข้อการแก้ไข:** สร้างชุดจำลองทดสอบติดตั้งข้าม OS (Docker 9 Linux distros + macOS 15 + Windows PS 5.1/7), แก้ไขบั๊กจริงทุกจุดจนผ่านครบ **12/12 สภาพแวดล้อม (100% ALL GREEN)**, จัดทำตาราง OS Compatibility (`docs/OS-COMPATIBILITY-MATRIX.md` + `README.md`) และ push ขึ้น GitHub `main`
- **วิธีแก้ไข:**
  - สร้าง workflow `.github/workflows/install-matrix.yml` และสคริปต์รัน Docker บนเครื่อง `scripts/test_install_matrix.py` ทดสอบ `scripts/install-all.sh` และ `scripts/install-all.ps1` บนสภาพแวดล้อมจริง 12 เป้าหมาย
  - แก้ไขบั๊กจริงที่พบจากการทดสอบ 4 รอบจนผ่านครบทุก OS:
    1. **Windows Rust Linker Auto-Select (`Select-RustTriple`):** เลือก `gnullvm` / `msvc` / `gnu` ตรงกับ linker ที่มีจริงในเครื่อง (แก้ `linker x86_64-w64-mingw32-clang not found`)
    2. **Ubuntu 22.04 LTS (Git 2.34):** เพิ่ม `--cone` ใน `sparse-checkout` และเปลี่ยน `pasadhi_run.py` เป็น `types.ModuleType('pasadhi')` ไม่พึ่งไฟล์ว่าง `__init__.py`
    3. **openSUSE Leap 15.6:** ติดตั้ง `gcc13-c++` + `python311` และให้ `install-all.sh` เลือก `g++-14/13/12` และ `python3.12/3.13/3.11` ก่อนค่าเริ่มต้นรุ่นเก่า
    4. **Alpine 3.21 / Rocky Linux 9 / Debian / Arch / CachyOS:** เพิ่ม `apk` (musl), `zypper`, `DEBIAN_FRONTEND=noninteractive`, เช็ก `curl` ก่อน `dnf install`, และยกเลิก `pacman -Syu`
  - จัดทำเอกสารตารางความเข้ากันได้ฉบับเต็ม `docs/OS-COMPATIBILITY-MATRIX.md` (ระบุครบทั้ง 12 OS ที่ผ่าน + Android + ข้อจำกัด Debian 11 EOL) และเพิ่มตารางสรุปใน `README.md`
- **วันเวลา:** 2026-12-06 18:03 (Asia/Bangkok)
- **ผลของการแก้ไข:**
  - GitHub Actions `install-matrix` run **`47641227668`**: **12 / 12 PASSED (100% GREEN)** — Windows PS 5.1 (2m18s), Windows PS 7 (2m49s), macOS 15 (2m04s), Ubuntu 24.04 (3m03s), Ubuntu 22.04 (2m24s), Debian 13 (3m08s), Debian 12 (2m23s), Arch/CachyOS (2m28s), Fedora 41 (3m27s), Rocky Linux 9 (2m31s), openSUSE Leap 15.6 (3m50s), Alpine 3.21 (2m14s)
  - `python scripts/prepare_website_release.py --check`: `Verified 26 download versions, download tables and latest v1.1.1.`
  - Push ขึ้น `origin/main` เรียบร้อย
- **ค้าง/ต่อไป:**
  - ไม่มีงานค้างสำหรับตัวติดตั้งและตารางความเข้ากันได้

---

## 2026-12-06 17:38 (Asia/Bangkok)
- **หัวข้อการแก้ไข:** แก้บั๊กฟังก์ชัน `Invoke-Native` ใน `scripts/install-all.ps1` ที่ PowerShell ดึง stdout ของ `pip` เข้าไปรวมกับค่า return จนทำให้ `if ((Invoke-Native ...) -ne 0)` มองว่า `pip install` ล้มเหลวทั้งที่ exit code เป็น 0
- **วิธีแก้ไข:**
  - เพิ่ม `| Out-Host` ใน `& $Exe @ArgList | Out-Host` และ cast `return [int]$LASTEXITCODE` ใน `Invoke-Native` เพื่อให้ stdout แสดงผลบนหน้าจอและฟังก์ชันคืนค่าเป็นจำนวนเต็ม `[int]` เพียงค่าเดียว
  - ทดสอบจริงบน PowerShell 5.1 ด้วยคำสั่งที่พ่น stdout แล้วตรวจ `((Invoke-Native ...) -ne 0) -eq $false` และตรวจ pure ASCII (no BOM) + AST parse 0 errors ก่อน push ขึ้น `origin/main`
- **วันเวลา:** 2026-12-06 17:38 (Asia/Bangkok)
- **ผลของการแก้ไข:**
  - ผ่านการทดสอบสดบน Windows PowerShell 5.1 (`stdout` แสดงปกติ, `Invoke-Native` คืนค่า `[int]0` แม่นยำ), ASCII no-BOM ผ่าน, AST 0 errors, และ push ขึ้น `origin/main` เรียบร้อย
- **ค้าง/ต่อไป:**
  - ทดสอบรันคำสั่ง One-Line บนเครื่อง Windows อีกครั้ง

---

## 2026-12-06 17:34 (Asia/Bangkok)
- **หัวข้อการแก้ไข:** แก้ไข `scripts/install-all.sh` บน Arch Linux และ CachyOS (เลิกสั่ง `pacman -Syu` อัปเกรดทั้งระบบ 828 แพ็กเกจ / 2.5 GiB และแยก GTK/WebKit เป็น optional พร้อมรองรับ Python 3.13/3.14)
- **วิธีแก้ไข:**
  - เปลี่ยนบล็อก `pacman` ใน `scripts/install-all.sh` จาก `pacman -Syu base-devel ...` เป็นการตรวจเฉพาะเครื่องมือหลักที่ขาดจริง (`git`, `curl`, `python`, `gcc`) แล้วติดตั้งเฉพาะตัวที่ขาดด้วย `pacman -S --noconfirm --needed` (fallback `-Sy`) ไม่ดึง `base-devel` (`flex` ฯลฯ) และไม่อัปเกรด OS ทั้งเครื่อง (ป้องกัน 404/HTTP2 mirror error บน CachyOS Live ISO)
  - แยกการติดตั้ง GTK3/WebKit2 (`gtk3`, `webkit2gtk-4.1`, `gobject-introspection`, `cairo`) และ `pywebview`/`pystray` เป็น optional best-effort บนทุก distro (Arch/CachyOS/Debian/Ubuntu/Fedora) เพื่อให้ติดตั้งจบสมบูรณ์และเปิดผ่านเบราว์เซอร์หลักได้เสมอแม้ไม่มี GTK desktop libs หรือใช้ Python รุ่นใหม่ล่าสุด
  - อัปเดตข้อความเวอร์ชันใน `install-all.sh` เป็น `v1.1.1` และตรวจ LF-only + `bash -n`
- **วันเวลา:** 2026-12-06 17:34 (Asia/Bangkok)
- **ผลของการแก้ไข:**
  - `bash -n scripts/install-all.sh` ผ่าน (`exit 0`), pure LF no-BOM, และ push ขึ้น `origin/main` เรียบร้อย
- **ค้าง/ต่อไป:**
  - ทดสอบรันคำสั่งบนเครื่อง CachyOS / Arch Linux ด้วย commit ล่าสุด

---

## 2026-12-06 17:24 (Asia/Bangkok)
- **หัวข้อการแก้ไข:** แก้ไข `scripts/install-all.ps1` ให้รันได้บนเครื่องที่มี Python 3.14+ (ไม่มี Python 3.12) และป้องกัน PowerShell 5.1 แครชจาก `NativeCommandError` เมื่อคำสั่ง native เขียนข้อความลง stderr
- **วิธีแก้ไข:**
  - เพิ่มฟังก์ชัน `Invoke-NativeQuiet` และ `Invoke-Native` ที่สลับ `$ErrorActionPreference = 'Continue'` ชั่วคราวและตรวจ `$LASTEXITCODE` เอง ป้องกันไม่ให้ `py -3.12`, `git`, `winget`, `rustup`, `cargo`, `pip`, `go`, `clang++` ที่พ่นข้อความไป stderr แครชกลางคันบน Windows PowerShell 5.1
  - ปรับ `Find-Python` ให้ตรวจจับ Python `3.12 / 3.13 / 3.11` และ `3.14+` (`py -3` และโฟลเดอร์มาตรฐาน) โดยไม่ล้มเหลวเมื่อเครื่องมีเฉพาะ Python 3.14.4
  - ปรับขั้นตอน `pip install` ให้มี fallback อัตโนมัติ (หาก Python 3.14 ยังไม่มี wheel ของ `pywebview` ให้ติดตั้ง core deps ต่อได้และเปิดแอปในเบราว์เซอร์หลักอย่างราบรื่น)
  - เพิ่ม fallback `-D_ALLOW_COMPILER_AND_STL_VERSION_MISMATCH` ให้ `clang++` กรณีเครื่องมี Visual Studio 18 + Clang 20, อัปเดตเวอร์ชันแบนเนอร์เป็น `v1.1.1`, และยืนยัน pure 7-bit ASCII (no BOM)
- **วันเวลา:** 2026-12-06 17:24 (Asia/Bangkok)
- **ผลของการแก้ไข:**
  - ตรวจ `byte[0] == '#'`, pure ASCII (0 BOM), PowerShell AST parse (0 errors), ทดสอบ `Invoke-NativeQuiet` กับ `py -3.99` (จำลองรุ่นที่ไม่มี) ผ่านโดยไม่ throw, และ push ขึ้น `origin/main` เรียบร้อย
- **ค้าง/ต่อไป:**
  - นำคำสั่งไปรันทดสอบซ้ำบนเครื่องที่มี Python 3.14.4

---

## 2026-12-06 15:59 (Asia/Bangkok)
- **หัวข้อการแก้ไข:** เปลี่ยนลิงก์ URL เว็บไซต์ทั้งหมดจาก `campong.online` เป็น `campong.co.th` ทั้งในโค้ด/เอกสาร/Landing Pages/Payment/Pitch, เอกสาร NIA และหน้า About ของ GitHub Repository
- **วิธีแก้ไข:**
  - แทนที่ลิงก์เว็บ `campong.online` → `campong.co.th` ครบทุกจุดใน `README.md`, `web/index.html`, `web/th/index.html`, `web/payment/index.html`, `web/pitch/index.html`, `scripts/build_web_pitch.py`, `scripts/check_live_pitch.py` และ `docs/nia/01-NIA-Open-Innovation-Proposal-PASADHI.md` (พร้อมสร้าง `.docx` ใหม่ด้วย `scripts/build_nia_docs.py`)
  - อัปเดต GitHub Repository About `homepage` เป็น `https://campong.co.th/projects/pasadhi/` ด้วย `gh repo edit`
  - คงประวัติเดิมใน `ai_update_log.md` และคง Android/macOS reverse-DNS bundle id (`online.campong.pasadhi`) ไว้เพื่อไม่ให้กระทบการอัปเกรดแอป
- **วันเวลา:** 2026-12-06 15:59 (Asia/Bangkok)
- **ผลของการแก้ไข:**
  - `git grep "campong\.online"` เหลือ 0 จุดนอกประวัติเดิมของ `ai_update_log.md`, ผ่าน `python scripts/prepare_website_release.py --check`, และ push ขึ้น `origin/main` เรียบร้อย
- **ค้าง/ต่อไป:**
  - ไม่มีงานค้าง

---

## 2026-12-06 15:57 (Asia/Bangkok)
- **หัวข้อการแก้ไข:** ปรับ Landing Page (`web/index.html`, `web/th/index.html`) และตัวสร้างตารางดาวน์โหลด (`scripts/prepare_website_release.py`) ให้เป็น HTML5 + CSS + Vanilla JS ล้วนพร้อมอัปโหลดขึ้น Web Hosting ธรรมดา โดยทุกลิงก์ดาวน์โหลดชี้ตรงไปที่ GitHub ทั้งหมด
- **วิธีแก้ไข:**
  - ปรับ `scripts/prepare_website_release.py` (`_github_download_url`, `tables`, `download_pages`, `--sync-tables`) ให้ลิงก์ดาวน์โหลดทุกตัวบนหน้าเว็บ (`web/index.html` และ `web/th/index.html`) ชี้ตรงไปยัง `https://github.com/camponggogo/pasadhi/releases/download/v<ver>/<file>` (สำหรับ GitHub Releases เช่น `v1.1.1`, `v1.1.0`, `v0.2.25`, `v0.2.24`, `v0.2.21`) และ `https://github.com/camponggogo/pasadhi/raw/main/web/download/...` (สำหรับรุ่นเก่าย้อนหลัง)
  - ปรับลิงก์ PPTX, Solution PDF, Full Paper PDF และ `release.json` บน `web/index.html` และ `web/th/index.html` ให้ชี้ตรงไปยัง GitHub ทั้งหมด, แก้ลิงก์ iframe `./anatomy/pool.html` → `./anatomy/pasadhi-pool.html` และ `./anatomy/mesh.html` → `./anatomy/pasadhi-mesh.html` ที่เดิมชื่อไฟล์ไม่ตรง, เพิ่มลิงก์เมนูไปหน้า `Buy Credits / ซื้อเครดิต`, เพิ่ม CSS fallback ใน `web/landing.css`, และสร้างคู่มืออัปโหลดขึ้นโฮสต์ธรรมดา `web/README-HOSTING.th.md` (ไม่ต้องอัปโหลดโฟลเดอร์ `web/download/` ~1.4 GB)
- **วันเวลา:** 2026-12-06 15:57 (Asia/Bangkok)
- **ผลของการแก้ไข:**
  - `python scripts/prepare_website_release.py --check`: `Verified 26 download versions, download tables and latest v1.1.1.`
  - สคริปต์ตรวจสอบลิงก์ทั้ง `web/index.html` และ `web/th/index.html`: **0 local download links, 0 broken local assets, 158 direct GitHub download links** ต่อหน้า
  - Push ขึ้น `origin/main` เรียบร้อย
- **ค้าง/ต่อไป:**
  - อัปโหลดไฟล์หน้าเว็บใน `web/` (ข้าม `web/download/`) ขึ้น shared web hosting ได้ทันที

---

## 2026-12-06 15:41 (Asia/Bangkok)
- **หัวข้อการแก้ไข:** บิลด์แพ็กเกจ **`v1.1.1`** ครบทุก OS (Windows x64, Linux, macOS, Android, PQC 6 แพลตฟอร์ม), stage ลง `web/download/v1.1.1/` + `latest/`, อัปเดต CI `.github/workflows/release.yml` ให้ฝัง Rust + C++20 ลง native desktop ทุก OS, และ push + tag `v1.1.1` สร้าง GitHub Release ล่าสุด
- **วิธีแก้ไข:**
  - ปรับเวอร์ชันเป็น `1.1.1` ใน `app/__init__.py`, `android/app/build.gradle` (`versionCode 111`), `app/test_core_runtime.py` และเพิ่มการคอมไพล์ Rust `pasadhi-core` + C++20 `pasadhi-kernel` พร้อม `-buildvcs=false` ใน `.github/workflows/release.yml` เพื่อให้ CI บิลด์ native app ครบทุก OS (Windows x64, Linux x64 native, macOS arm64 `.app`, Android debug APK + Termux, PQC 6 แพลตฟอร์ม)
  - บิลด์และทดสอบในเครื่องครบ: Rust (`5 passed`), C++20 `self-test` (`0 error`), Go PQC (`ok` + cross-compile 6 เป้าหมาย), `pytest` (`22 passed`), `pasadhi-cli.exe --help` (`OK`) และแพ็ก `PASADHI-1.1.1-windows-x64.zip` (ฝัง PE VersionInfo + Rust/C++20/Go PQC + เมนูซื้อเครดิต Global Center), `PASADHI-Desktop-1.1.1-{linux,macos}-source.tar.gz`, `PASADHI-1.1.1-android-termux.zip`, `PASADHI-1.1.1-PQC.{zip,tar.gz}`
  - รัน `scripts/prepare_website_release.py --version 1.1.1 --verify` และ `--check` อัปเดต `web/download/v1.1.1/`, `web/download/latest/`, `README.md`, `web/index.html`, `web/th/index.html`
  - Push `main` + tag `v1.1.1` ขึ้น GitHub เพื่อรัน workflow `build` สร้าง native build ทุก OS และเผยแพร่ GitHub Release `v1.1.1`
- **วันเวลา:** 2026-12-06 15:41 (Asia/Bangkok)
- **ผลของการแก้ไข:**
  - `prepare_website_release.py --check`: `Verified 26 download versions, download tables and latest v1.1.1.`
  - `pytest`: **22 passed** · Rust: **5 passed** · C++20: **0 error** · Go PQC: **ok (6 OS/arch)**
  - รวมไฟล์บิลด์ native ครบทุก OS จาก CI run `47629319973` + Windows x64 local build (ครบ **11 assets** บน GitHub Release `v1.1.1`: Windows x64 ZIP, Linux x64 native tar.gz + source, macOS arm64 native `.app` tar.gz + source, Android debug APK + Termux ZIP, PQC ZIP/tar.gz, `SHA256SUMS.txt`, `release.json`) และแก้ `windows-latest` C++ flag ใน `.github/workflows/release.yml` (`g++` / `-D_ALLOW_COMPILER_AND_STL_VERSION_MISMATCH`)
- **ค้าง/ต่อไป:**
  - อัปโหลด `web/payment/` ขึ้น `campong.co.th/project/pasadhi/payment/` หลังใส่เลขบัญชี/พร้อมเพย์จริงใน `payment-config.js`
  - พิจารณาสมัคร SignPath Foundation (ฟรีสำหรับ MIT Open Source) เพื่อเซ็นชื่อ Authenticode ให้ `pasadhi-work.exe` ในรุ่นถัดไป

---

## 2026-12-06 15:18 (Asia/Bangkok)
- **หัวข้อการแก้ไข:** แก้บั๊ก 2 จุดจากผลทดสอบจริงของสคริปต์ติดตั้ง One-Line (`scripts/install-all.ps1` และ `scripts/install-all.sh`): ลบ UTF-8 BOM ที่ทำให้ `irm | iex` แครช (`x64 is not recognized`) และเพิ่ม `-buildvcs=false` ให้ `go build` ผ่านเมื่อโฟลเดอร์แม่มี VCS อื่น (`.hg`)
- **วิธีแก้ไข:**
  - ลบ UTF-8 BOM (`U+FEFF`) และอักขระ non-ASCII (`—`) ออกจาก `scripts/install-all.ps1` ให้เป็น pure ASCII (no BOM) เพื่อป้องกัน Windows PowerShell 5.1 `Invoke-Expression` ตีความบรรทัดแรกที่มี BOM+`#` เป็นคำสั่งแทนคอมเมนต์
  - เพิ่ม `-buildvcs=false` ในคำสั่ง `go build` ทั้งใน `scripts/install-all.ps1` และ `scripts/install-all.sh` แก้ error `multiple VCS detected: git ... and hg ...`
  - เพิ่มการตรวจสอบ `byte[0] != 0xEF` (no BOM), pure ASCII check, PowerShell AST parse, `bash -n`, และ push ขึ้น `origin/main` ทันที
- **วันเวลา:** 2026-12-06 15:18 (Asia/Bangkok)
- **ผลของการแก้ไข:**
  - `scripts/install-all.ps1`: 0 BOM, 0 non-ASCII, 0 PowerShell parse errors; `scripts/install-all.sh`: `bash -n` exit 0
  - Push ขึ้น `origin/main` เรียบร้อย พร้อมรัน `irm ... | iex` ซ้ำได้ทันที
- **ค้าง/ต่อไป:**
  - ทดสอบรันคำสั่ง One-Line ซ้ำบนเครื่อง Windows เพื่อยืนยันจบครบ 7/7 ขั้นตอน

---

## 2026-12-06 15:02 (Asia/Bangkok)
- **หัวข้อการแก้ไข:** แก้ไขตัวติดตั้ง Windows (`scripts/install-all.ps1`) ให้รองรับเครื่องใหม่เปล่าที่ไม่มีคอมโพเนนต์/ไม่มี winget/ไม่มีสิทธิ์ Admin, เพิ่ม WebView2 fallback, ฝัง Windows PE VersionInfo และสร้างระบบ Code Signing เพื่อแก้ปัญหา Windows SmartScreen Unknown Publisher
- **วิธีแก้ไข:**
  - **ยกเครื่อง `scripts/install-all.ps1` (Bare-PC & Zero-Admin Resilient):**
    - เพิ่ม user-space toolchain root (`%LOCALAPPDATA%\pasadhi-toolchains\`) และตรวจ PATH ครบทุกตำแหน่งทั้ง machine/user scope
    - เพิ่มระบบ fallback ดาวน์โหลดตรงจาก HTTPS ทางการครบทุกตัวเมื่อไม่มี `winget` หรือ `winget` ล้มเหลว: **MinGit portable**, **Python 3.12.10** (ลงนามโดย Python Software Foundation, user-scope), **Go 1.27.4 portable zip**, **LLVM-MinGW UCRT** (C++20 + lld ไม่ต้องลง Visual Studio 5–6 GB), และ **rustup-init.exe** ทางการพร้อมติดตั้ง `stable-*-pc-windows-gnullvm` ทันที (แก้บั๊ก `winget install Rustlang.Rustup` ที่ไม่ติดตั้ง toolchain)
    - เพิ่มการตรวจ Microsoft Edge WebView2 Runtime, สร้าง Desktop shortcut `PASADHI Work.lnk`, และรันผ่าน `python.exe` ที่เซ็นชื่อทางการ + ไบนารี native ที่คอมไพล์บนเครื่องผู้ใช้เอง (ลดปัญหา Windows SmartScreen บล็อกไฟล์ `.exe` ที่ไม่ได้เซ็นชื่อ)
  - **เพิ่ม Graceful WebView2 Fallback ใน `app/work_gui.py`:** หากเครื่อง Windows 10 เก่าไม่มี WebView2 Runtime ให้สลับไปเปิด UI ผ่านเบราว์เซอร์หลักอัตโนมัติแทนการแครช
  - **เพิ่ม Windows PE `VersionInfo` ใน `scripts/build_desktop.py`** (`CompanyName`, `FileDescription`, `ProductName`, `ProductVersion`, `LegalCopyright`) พร้อมสร้างสคริปต์ **`scripts/sign_windows.ps1`** (SHA-256 Authenticode + RFC 3161 timestamp) และคู่มือ **`docs/WINDOWS-CODE-SIGNING.th.md`** (แนวทาง SignPath.io ฟรีสำหรับ MIT Open Source, Microsoft Trusted Signing, และ Microsoft Security Intelligence submission)
- **วันเวลา:** 2026-12-06 15:02 (Asia/Bangkok)
- **ผลของการแก้ไข:**
  - PowerShell AST parser: `install-all.ps1` และ `sign_windows.ps1` ผ่าน **0 parse errors**
  - `python -m py_compile app/work_gui.py scripts/build_desktop.py` ผ่าน
  - `pytest` (`test_work.py`, `test_work_vps.py`, `test_work_update.py`, `test_core_runtime.py`): **22 passed**
  - `prepare_website_release.py --check` ผ่าน และ push โค้ดตัวติดตั้ง/แอป/หน้าชำระเงินขึ้น `origin/main` เพื่อให้สคริปต์ One-Line ใช้งานได้จริงทันที
- **ค้าง/ต่อไป:**
  - สมัคร **SignPath Foundation (ฟรีสำหรับ MIT Open Source)** ที่ `https://signpath.org/` หรือ **Microsoft Trusted Signing** เพื่อเซ็นชื่อ `pasadhi-work.exe` ใน GitHub Actions Release รุ่นถัดไปให้ขึ้นชื่อ Publisher ทางการบน Windows 100%

---

## 2026-12-06 14:55 (Asia/Bangkok)
- **หัวข้อการแก้ไข:** สร้างชุดข้อความโฆษณา/ชี้ชวนสำหรับแชร์บน LINE (`output/marketing/LINE-PROMO-COPY.th.md`) พร้อมภาพ Infographic ความละเอียดสูง (`output/marketing/PASADHI-v1.1-LINE-Infographic.png`)
- **วิธีแก้ไข:**
  - สร้างเทมเพลต `output/marketing/pasadhi-line-infographic.html` และเรนเดอร์เป็นภาพ PNG ความละเอียดสูง `2160 × 2700 px` (อัตราส่วน 4:5 เหมาะกับ LINE มือถือ, ฟอนต์ Noto Sans Thai) ใส่โลโก้จริง, ภาพหน้าจอจริง PASADHI Work `v1.1.0`, ตัวเลขวัดจริง (`4×–5× Trit RAM`, `119.7 GOPS`, `20 โมเดล`, `0 ช่องโหว่ CISA KEV`), แค็ตตาล็อก Thai LLM 5 ตระกูล, ลิงก์ `github.com/camponggogo/pasadhi` และอีเมล `campong@gmail.com`
  - ตรวจสอบภาพผลลัพธ์ด้วยตาแล้วปรับแก้การตัดบรรทัดหัวเรื่องใน Hero และเรนเดอร์ซ้ำจนคมชัดไม่ล้นกรอบ
  - เขียนชุดข้อความโปรโมตพร้อมคัดลอกส่ง LINE 3 รูปแบบ (สั้นกระชับสำหรับกลุ่ม/OpenChat, สาย Dev/IT, และองค์กร/SME ชวนร่วม PoC ฟรี) ใน `output/marketing/LINE-PROMO-COPY.th.md`
- **วันเวลา:** 2026-12-06 14:55 (Asia/Bangkok)
- **ผลของการแก้ไข:**
  - ได้ภาพ `output/marketing/PASADHI-v1.1-LINE-Infographic.png` (2160 × 2700 px, 1.66 MB) ตรวจสอบด้วยตาแล้วคมชัดครบทุกองค์ประกอบ
- **ค้าง/ต่อไป:**
  - นำภาพและข้อความไปโพสต์ในกลุ่ม LINE / OpenChat / LINE OA เพื่อเก็บ engagement และยอดผู้ทดลองใช้งานจริง

---

## 2026-12-06 14:51 (Asia/Bangkok)
- **หัวข้อการแก้ไข:** เพิ่มเมนู **ซื้อเครดิต (Global Center)** ในแอป PASADHI Work ที่เชื่อมไปยัง `https://campong.co.th/project/pasadhi/payment` และสร้างหน้าเว็บรับชำระเงินแบบ Standalone (`web/payment/`) พร้อมอัปโหลดขึ้นเว็บ
- **วิธีแก้ไข:**
  - **ในแอป PASADHI Work (`app/work_ui/index.html`, `app/work_ui/work.js`, `app/work_ui/work.css`, `app/work_gui.py`):**
    - เพิ่มเมนูแถบข้าง `✦ ซื้อเครดิต` และหน้าวิว `ซื้อเครดิต · Global Center` แสดง 4 แพ็กเกจ (Starter ฿300, Pro ฿1,490, Team ฿4,900, Enterprise ฿18,900+) พร้อมย้ำชัดเจนว่าการใช้งาน Local/Offline และ LAN ฟรีเสมอ
    - เพิ่ม endpoint `POST /api/open-payment` ใน `app/work_gui.py` ที่บังคับ session guard และ allowlist เฉพาะปลายทาง `https://campong.co.th/project/pasadhi/payment` กับค่า `plan` ในชุดอนุญาตเท่านั้น (ป้องกัน CWE-601 Open Redirect) แล้วเปิดผ่านเบราว์เซอร์หลักของระบบ
    - เพิ่ม unit test `test_global_center_payment_url_allowlist` ใน `app/test_work.py`
  - **หน้าเว็บรับชำระเงินพร้อมอัปโหลด (`web/payment/`):**
    - สร้างชุดไฟล์ Standalone (`index.html`, `payment.css`, `payment.js`, `payment-config.js`, `pasadhi-logo.png`, `README-DEPLOY.th.md`) รองรับ 2 ภาษา (TH/EN), อ่าน `?plan=` ที่ยิงมาจากแอปอัตโนมัติ, ตัวเลือกแพ็กเกจ + กรอกยอดเอง + คำนวณ VAT 7% ใบกำกับภาษี, สร้าง Order Ref (`PSD-YYYYMMDD-XXXXXX`), รองรับ Thai QR PromptPay / โอนธนาคาร + แนบสลิป (ตรวจชนิดไฟล์และขนาด ≤ 5 MB) / ช่องทาง Payment Gateway ฝั่ง server (PCI-DSS safe ไม่เก็บเลขบัตรบนหน้า static HTML) และแยกข้อมูลบัญชีไว้ใน `payment-config.js` โดยไม่ hardcode ข้อมูลจริงลงโค้ด
- **วันเวลา:** 2026-12-06 14:51 (Asia/Bangkok)
- **ผลของการแก้ไข:**
  - `node --check` ผ่านทั้ง 3 ไฟล์ (`app/work_ui/work.js`, `web/payment/payment.js`, `web/payment/payment-config.js`)
  - `pytest` (`test_work.py`, `test_work_vps.py`, `test_work_update.py`, `test_core_runtime.py`): **22 passed in 2.25s**
  - `python scripts/prepare_website_release.py --check`: `Verified 25 download versions, download tables and latest v1.1.0.`
- **ค้าง/ต่อไป:**
  - กรอกเลข PromptPay / เลขบัญชีจริงใน `web/payment/payment-config.js` (และวางไฟล์ `qr-promptpay.png` ถ้ามี) แล้วอัปโหลดโฟลเดอร์ `web/payment/` ขึ้น `https://campong.co.th/project/pasadhi/payment/`
  - หากต้องการปล่อยขึ้น GitHub และบิลด์แพ็กเกจรุ่นถัดไป (`v1.1.1` / `v1.2.0`) สามารถสั่ง push/release ได้ทันที

---

## 2026-12-06 13:40 (Asia/Bangkok)
- **หัวข้อการแก้ไข:** จัดทำชุดเอกสารยื่นขอรับทุน **NIA Open Innovation** และ **แบบฟอร์มใบลงนามขอร่วมทดสอบ PoC (LOI)** ครบชุดทั้ง Markdown และ Word (`.docx` ฟอนต์ TH Sarabun New) พร้อมสคริปต์สร้างเอกสาร (`scripts/build_nia_docs.py`)
- **วิธีแก้ไข:**
  - สร้าง `docs/nia/01-NIA-Open-Innovation-Proposal-PASADHI.md` และ `.docx`: ข้อเสนอโครงการนวัตกรรมแบบเปิด (Open Innovation — วงเงินรวม 2,000,000 บาท: ขอทุน NIA 75% = 1,500,000 บาท + สมทบ 25% = 500,000 บาท, ระยะเวลา 12 เดือน) ครอบคลุมครบ 5 เกณฑ์ประเมิน NIA (Innovation `v1.1.0 Hybrid Number-System Core`, TRL 5–6 → TRL 8, แผนงาน 4 ไตรมาส, งบประมาณ 4 หมวด, Unit Economics & Commercial Impact) พร้อมระบุชัดว่าผลทดสอบกับลูกค้าจริงอยู่ระหว่างดำเนินการและแนบ LOI ประกอบการพิจารณาเบื้องต้น
  - สร้าง `docs/nia/02-PoC-LOI-Letter-of-Intent.th.md` และ `.docx`: หนังสือแสดงเจตจำนงเข้าร่วมทดสอบ PoC ฉบับทางการพร้อมพิมพ์ลงหัวจดหมายและลงนาม/ประทับตรา (ระบุปัญหาจริง, ขอบเขต 4 สัปดาห์ไม่มีค่าใช้จ่าย, การคุ้มครองข้อมูลความลับ PDPA/`--network none`, เกณฑ์ความสำเร็จ 3 ข้อ และเจตจำนงพิจารณาเช่าใช้เชิงพาณิชย์หากผ่านเกณฑ์)
  - สร้าง `docs/nia/03-NIA-MIS-Submission-Checklist.th.md`: เช็กลิสต์เอกสารนิติบุคคลสำหรับระบบ `https://mis.nia.or.th/` และแนวทางตอบคำถามกรรมการกรณีส่ง LOI ก่อนผลทดสอบภาคสนามจริง
  - สร้าง `scripts/build_nia_docs.py` เพื่อแปลงเอกสารเป็น `.docx` ขนาด A4 ฟอนต์ TH Sarabun New อัตโนมัติ (เก็บไว้ในเครื่องก่อน ยังไม่ push ขึ้น GitHub สาธารณะ)
- **วันเวลา:** 2026-12-06 13:40 (Asia/Bangkok)
- **ผลของการแก้ไข:**
  - รัน `python scripts/build_nia_docs.py` และตรวจอ่านด้วย `python-docx` ผ่านทั้ง 2 ไฟล์: `01-NIA-Open-Innovation-Proposal-PASADHI.docx` (57 paragraphs, 4 tables) และ `02-PoC-LOI-Letter-of-Intent.docx` (34 paragraphs, 1 signature table)
- **ค้าง/ต่อไป:**
  - กรอกชื่อบริษัทผู้ยื่นขอรับทุน + เลขทะเบียน + ปรับสัดส่วนงบให้ตรงใบเสนอราคาใน `01-NIA-Open-Innovation-Proposal-PASADHI.docx`
  - ส่ง `02-PoC-LOI-Letter-of-Intent.docx` ให้ลูกค้า/องค์กรพันธมิตรเป้าหมาย 1–3 แห่งลงนามและประทับตรา
  - รวบรวมเอกสารนิติบุคคล (หนังสือรับรอง, บอจ.5 ≥ 51% ไทย, CV, ใบเสนอราคา) แล้วอัปโหลดผ่าน `https://mis.nia.or.th/`

---

## 2026-12-06 13:36 (Asia/Bangkok)
- **หัวข้อการแก้ไข:** บันทึกกิจกรรมโครงการ **AiPASS 3.0: Developer Route** (`https://aipass.go.th/api-key`) และจัดทำแผนเตรียมความพร้อมเข้าแข่งขันระดับประเทศเพื่อต่อยอดทางธุรกิจ (`docs/AIPASS-NATIONAL-COMPETITION-2027.th.md`)
- **วิธีแก้ไข:**
  - ค้นข้อมูลทางการของ `https://aipass.go.th/api-key` (โครงการ TH-AI Passport / AiPASS 3.0: Developer Route โดย สดช. × NVIDIA แจก 50,000 API Keys โควตา 10M tokens/วัน นาน 3 เดือน 1 ก.พ.–30 เม.ย. 2570, คัดเลือก Max Key 30M tokens/วัน, National Hackathon พ.ค. 2570, Finals Day ก.ค. 2570)
  - สร้างเอกสารแผนเตรียมความพร้อมฉบับสมบูรณ์ `docs/AIPASS-NATIONAL-COMPETITION-2027.th.md` ครอบคลุม: (1) กำหนดการสำคัญเริ่ม 4 ม.ค. 2570 และเงื่อนไข active ≤ 14 วัน, (2) สถาปัตยกรรมจุดขาย **Sovereign Hybrid AI** (Tier 0 Local Old-PC + PQC/Trit/Sexagesimal + Tier 1 AiPASS Thailand GPU Cloud), (3) แผนพัฒนา `app/aipass_provider.py` พร้อมกรอบ Security-by-Design (ห้าม hardcode key, domain allowlist `aipass.go.th`, PII redaction, 14-day keep-alive monitor), (4) แผนต่อยอดเชิงพาณิชย์เชื่อมตรงกับ `docs/BUSINESS.th.md` (Pilot ฿49,000 → Fleet → On-Prem Enterprise + ทุน DEPA/NIA/TED Fund/NVIDIA Inception)
  - เก็บไว้ในเครื่องก่อน (ยังไม่ได้ push ขึ้น GitHub สาธารณะ รอการยืนยันจากผู้ใช้ว่าเป็นเอกสารภายในหรือสาธารณะ)
- **วันเวลา:** 2026-12-06 13:36 (Asia/Bangkok)
- **ผลของการแก้ไข:**
  - สร้าง `docs/AIPASS-NATIONAL-COMPETITION-2027.th.md` สำเร็จและเชื่อมโยงข้อมูลครบกับ `v1.1.0` และ `docs/BUSINESS.th.md`
- **ค้าง/ต่อไป:**
  - ลงทะเบียนและเรียนหลักสูตรที่ `https://aipass.go.th/api-key` วันที่ **4 ม.ค. 2570** (ปิด 31 ม.ค. 2570)
  - พัฒนา `app/aipass_provider.py` (BYOK Sovereign Adapter + PII filter + 14-day keep-alive alert) เป็นฐานสู่ `v1.2.0`
  - ทำวิดีโอ Demo 3 นาที + One-Pager PDF + อัปเดต Pitch Deck ให้รวม `v1.1.0` และ AiPASS Hybrid

---

## 2026-12-06 13:09 (Asia/Bangkok)
- **หัวข้อการแก้ไข:** แปลข้อความภาษาไทยที่เหลือทั้งหมดใน `README.md` เป็นภาษาอังกฤษทั้งไฟล์และ push ขึ้น GitHub `main`
- **วิธีแก้ไข:**
  - สแกนอักขระไทย (`[\u0E00-\u0E7F]`) ทั้งไฟล์ `README.md` พบ 10 บรรทัด และปรับเป็นภาษาอังกฤษทั้งหมด: หัวข้อ `# PASADHI`, ส่วน `## PASADHI Work` และลิงก์คู่มือ (`PASADHI Desktop Guide (Thai)`, `Worker, Coordinator & PQC Guide (Thai)`), สัญลักษณ์สกุลเงิน `฿` → `THB ` ในตาราง Timeline, และบรรทัด Provenance (`*passaddhi* (Pali)`)
  - คงกรอบ `PASADHI QUICK START` และ `PASADHI DOWNLOADS` ครบถ้วน และไม่มีการแก้ไขซอร์สโค้ดหรือ dependencies
- **วันเวลา:** 2026-12-06 13:09 (Asia/Bangkok)
- **ผลของการแก้ไข:**
  - ตรวจซ้ำพบอักขระไทยใน `README.md` = `0` บรรทัด, ผ่าน `python scripts/prepare_website_release.py --check`, และ push ขึ้น `origin/main` เรียบร้อย
- **ค้าง/ต่อไป:**
  - ไม่มีงานค้าง

---

## 2026-12-06 13:07 (Asia/Bangkok)
- **หัวข้อการแก้ไข:** อัปเดตหน้า Landing Page ทั้งภาษาอังกฤษ (`web/index.html`) และภาษาไทย (`web/th/index.html`) พร้อมสไตล์ (`web/landing.css`) และปุ่มคัดลอกคำสั่ง (`web/landing-release.js`) ให้สอดคล้องกับ `v1.1.0` ครบทุกส่วนและ push ขึ้น GitHub `main`
- **วิธีแก้ไข:**
  - อัปเดต Hero, Meta/OG tags, แถบสถานะ (`v1.1.0 Hybrid Number-System Core`) และเมนูนำทางให้เชื่อมไปส่วนจุดแข็ง, แกน v1.1.0, ติดตั้งคำสั่งเดียว และ White Papers
  - เพิ่มส่วน `Why PASADHI? Key Strengths` (จุดแข็ง 5 ข้อพร้อมตัวเลขจริง + การ์ดแค็ตตาล็อก Thai LLM 5 ตระกูลและโมเดลสากล), ส่วน `Major Version Upgrade (v0.2.x → v1.0.0 → v1.1.0)` อธิบายสถาปัตยกรรม Polyglot + Hybrid Number-System, และขยายส่วน `White Papers` ครบทั้ง 6 ชุดหลัก
  - เพิ่มส่วน `One-Line Full-Stack Install` (Windows PowerShell + Linux/macOS พร้อมปุ่มคัดลอกใน `web/landing-release.js` แบบปลอด inline JS) และตาราง `Resource Preparation Guide` ครบทั้ง 5 ระดับ + หมายเหตุ Android APK
  - แทนที่กล่อง `New in v0.1.3` เก่าในส่วน Download ด้วย `New in v1.1.0 · Hybrid Number-System Core, Offline Thai LLMs & PQC Transport` พร้อมปรับสีปุ่มหลักใน `web/landing.css` เป็น Royal-Violet เข้มขึ้น (`#6342a3` → `#442778`) และคงกรอบ `PASADHI DOWNLOADS` เดิมครบถ้วน
- **วันเวลา:** 2026-12-06 13:07 (Asia/Bangkok)
- **ผลของการแก้ไข:**
  - ตรวจ HTML parse + `python scripts/prepare_website_release.py --check` (`Verified 25 download versions, download tables and latest v1.1.0.`) ผ่าน และ push ขึ้น `origin/main` เรียบร้อย
- **ค้าง/ต่อไป:**
  - หากใช้งานเว็บไซต์จริงบน `pasadhi.tech` / `campong.online/projects/pasadhi/` สามารถ deploy โฟลเดอร์ `web/` ล่าสุดขึ้นโฮสต์ได้ทันที

---

## 2026-12-06 12:57 (Asia/Bangkok)
- **หัวข้อการแก้ไข:** ขยายรายละเอียดหัวข้อ `One-Line Full-Stack Install` และ `Resource Preparation Guide` ครบทั้ง 5 ระดับใน `README.md` และ push ขึ้น GitHub `main`
- **วิธีแก้ไข:**
  - เพิ่มคำสั่งแบบรวม Docker + auto-launch, ตัวแปร env (`PASADHI_DIR`, `PASADHI_REF`, `PASADHI_WITH_DOCKER`, `PASADHI_LAUNCH`), ขั้นตอน inspect-before-run เพื่อความปลอดภัย, รายการ 5 ขั้นตอนที่สคริปต์ทำให้โดยละเอียด (LLVM-MinGW ประหยัด 5–6 GB, sparse clone < 25 MB, pinned `.venv`, native build + self-test, launchers) และตาราง Resource Preparation Guide ครบทั้ง 5 ระดับ (รวม `gpt-oss:20b` และหมายเหตุ Android APK `+3–4 GB`) ใน `README.md`
  - ไม่มีการแก้ไขซอร์สโค้ดหรือ dependencies
- **วันเวลา:** 2026-12-06 12:57 (Asia/Bangkok)
- **ผลของการแก้ไข:**
  - ตรวจ `python scripts/prepare_website_release.py --check` ผ่าน และ push `README.md` + `ai_update_log.md` ขึ้น `origin/main` เรียบร้อย
- **ค้าง/ต่อไป:**
  - ไม่มีงานค้าง

---

## 2026-12-06 12:48 (Asia/Bangkok)
- **หัวข้อการแก้ไข:** สร้างสคริปต์ติดตั้งครบระบบในคำสั่งเดียว (`scripts/install-all.ps1` และ `scripts/install-all.sh`) พร้อมตารางประมาณการทรัพยากร (Disk / RAM / CPU / Download) ใน `README.md` และ push ขึ้น GitHub `main`
- **วิธีแก้ไข:**
  - สร้าง `scripts/install-all.ps1` (Windows PowerShell 5.1/7+ ใช้ `winget` ติดตั้ง Git, Python 3.12, Go >= 1.25, Rustup `stable-*-pc-windows-gnullvm`, LLVM-MinGW UCRT C++20 โดยไม่ต้องลง Visual Studio 5 GB, ตัวเลือก `PASADHI_WITH_DOCKER=1` และ `PASADHI_LAUNCH=1`)
  - สร้าง `scripts/install-all.sh` (Linux Ubuntu/Debian/Fedora/Arch และ macOS ติดตั้ง system libs/GTK/WebKit, C++20, Rustup, Go >= 1.25, Python venv + pinned deps)
  - ทั้งสองสคริปต์ใช้ `git clone --depth 1 --filter=blob:none --sparse` ข้ามโฟลเดอร์ archive เก่า (~1.3 GB เหลือโหลด source < 25 MB), คอมไพล์ + ทดสอบ Rust `pasadhi-core`, C++20 `pasadhi-kernel`, Go `pasadhi-pqc`, สร้าง `pasadhi_run.py` และตัวเปิด `start-pasadhi` / `start-pasadhi-cli` ที่ไม่ผูกกับชื่อโฟลเดอร์ พร้อมรัน `self-test` และ `--help` smoke check
  - เพิ่มหัวข้อ `One-Line Full-Stack Install (SDKs, Compilers & Native Build)` และตารางทรัพยากรที่ต้องเตรียมใน `README.md` (นอกกรอบ marker `PASADHI QUICK START`)
- **วันเวลา:** 2026-12-06 12:48 (Asia/Bangkok)
- **ผลของการแก้ไข:**
  - ตรวจ syntax: `install-all.ps1` (`Parser::ParseFile` 0 parse errors) และ `install-all.sh` (`bash -n` exit 0, UTF-8 LF)
  - ตรวจ CISA KEV (`known_exploited_vulnerabilities 09-02-2026.csv`, 1,810 รายการ) สำหรับ `pywebview`, `pystray`, `rustup`, `llvm-mingw`: `Matches found: 0`
  - ตรวจ `python scripts/prepare_website_release.py --check` ผ่าน และ push ขึ้น `origin/main` เพื่อให้คำสั่ง single-line ใช้งานได้จริงทันที
- **ค้าง/ต่อไป:**
  - ไม่มีงานค้าง

---

## 2026-12-06 12:38 (Asia/Bangkok)
- **หัวข้อการแก้ไข:** เพิ่มกฎ GitHub Linguist ใน `.gitattributes` เพื่อให้แถบ Languages บน GitHub แสดงภาษาจริงของสถาปัตยกรรม Polyglot `v1.1.0` (`Rust`, `C++`, `Go`, `Python`, `JavaScript`, `HTML`, `CSS`, `Java`) ครบถ้วน
- **วิธีแก้ไข:**
  - ตรวจสอบ `gh api repos/camponggogo/pasadhi/languages` พบว่าแคช Linguist บน GitHub ยังค้างสถิติเดิมก่อน merge `v1.1.0` (ยังไม่มี `Rust` 28 KB และ `C++` 18.6 KB) และไฟล์แพ็กเกจเก่าใน `web/download/` กับหน้าเว็บสแตติก (`web/anatomy/`, `web/pitch/`, `web/index.html`, `web/th/`) ทำให้ HTML/Python กลบ `C++` จนตกไปอยู่ใน `Other`
  - เพิ่มกฎ `.gitattributes` กำหนด `dist/**`, `web/download/**`, `web/fonts/**` เป็น `linguist-vendored`, `output/**` เป็น `linguist-generated`, หน้า landing/เอกสารสแตติก (`web/anatomy/**`, `web/pitch/**`, `web/th/**`, `web/index.html`, `web/*.css`, `web/*.js`, `brand/preview.html`, `paper/**`, `docs/**`) เป็น `linguist-documentation` และระบุ `linguist-detectable=true` สำหรับ `core/rust/**/*.rs`, `core/cpp/**/*.cpp`, `transport/pqc/**/*.go`
  - คงกฎ `*.sh` / `*.command` เดิมไว้ และไม่มีการแก้ไขซอร์สโค้ดหรือ dependencies
- **วันเวลา:** 2026-12-06 12:38 (Asia/Bangkok)
- **ผลของการแก้ไข:**
  - Push `.gitattributes` ขึ้น `origin/main` เพื่อกระตุ้นให้ GitHub Linguist คำนวณแถบ Languages ใหม่และตรวจผลผ่าน GitHub Languages API
- **ค้าง/ต่อไป:**
  - หาก GitHub Linguist ยังคำนวณแบบ asynchronous อยู่ ให้รีเฟรชหน้า GitHub อีกครั้งใน 1–3 นาที

---

## 2026-12-06 12:35 (Asia/Bangkok)
- **หัวข้อการแก้ไข:** เพิ่มส่วนสรุปจุดแข็งและจุดขายหลัก (`Why PASADHI? Key Strengths`) ใต้โลโก้และชื่อโปรเจคบนสุดของ `README.md` และ push ขึ้น GitHub `main`
- **วิธีแก้ไข:**
  - ปรับหัวเรื่องบนสุดของ `README.md` ให้กระชับ (คงลิงก์ Latest Release `v1.1.0`, v1.1 White Paper PDF และ Meta Global AI Developer Hackathon Gallery ในแถบเดียว) และเพิ่มหัวข้อ `Why PASADHI? Key Strengths` 5 ข้อสรุปจุดขายหลักที่อ้างอิงตัวเลขจริงจากระบบ `v1.1.0`: (1) รันบนเครื่องเก่าได้จริง/ประหยัด RAM 4×–5× และ 119.7 GOPS ด้วย Trit, (2) Hybrid Number-System + Polyglot Native Core ไร้ 3rd-party native deps (Rust Sexagesimal `60^4` + Trit POPCNT, C++20, Go `GOGC=50`, Python/WebView2), (3) Post-Quantum Security + RAM-only encrypted private chat memory, (4) Offline Thai & Global AI 20 โมเดล (OpenThaiGPT, Typhoon, Pathumma, ThaiLLM, THaLLE), (5) Evidence-Led & Open Core (MIT)
  - ไม่มีการแก้ไขซอร์สโค้ดหรือ dependencies (การตรวจสอบ CVE/CISA KEV สำหรับ `v1.1.0` เสร็จสมบูรณ์แล้ว)
- **วันเวลา:** 2026-12-06 12:35 (Asia/Bangkok)
- **ผลของการแก้ไข:**
  - ตรวจความถูกต้องของตารางดาวน์โหลดใน `README.md` ด้วย `python scripts/prepare_website_release.py --check` และ push ขึ้น `origin/main` เรียบร้อย
- **ค้าง/ต่อไป:**
  - ไม่มีงานค้างสำหรับเอกสารหน้าแรก

---

## 2026-12-06 12:25 (Asia/Bangkok)
- **หัวข้อการแก้ไข:** บิลด์แพ็กเกจ `v1.1.0` ครบทุกแพลตฟอร์มและดำเนินการ `/full-push-github` (merge `gBrnach` → `main`, tag `v1.1.0`, และ GitHub Release `v1.1.0`)
- **วิธีแก้ไข:**
  - Cross-compile Go PQC `v1.1.0` ครบ 6 แพลตฟอร์ม (`windows/amd64`, `linux/amd64`, `linux/arm64`, `darwin/amd64`, `darwin/arm64`, `android/arm64`) แพ็กเป็น `PASADHI-1.1.0-PQC.zip`/`.tar.gz`
  - ปรับปรุง `scripts/build_desktop.py` ให้ฝังไบนารี native Rust `pasadhi-core` + C++20 `pasadhi-kernel` + Go `pasadhi-pqc` เข้า Windows standalone `pasadhi-work.exe` และตัด `target/`/`*.exe` ออกจากชุด source bundles (Linux, macOS, Android Termux)
  - ปรับ `scripts/prepare_website_release.py` (`_release_dirs`) ให้รองรับ SemVer `v1.x+` ใน `--verify` และ `--check` แล้ว stage `web/download/v1.1.0/` + `web/download/latest/` พร้อมอัปเดต `README.md`, `web/index.html`, `web/th/index.html`
  - Merge `gBrnach` → `main` แบบ fast-forward, ติด tag `v1.1.0`, push ขึ้น GitHub และสร้าง GitHub Release `v1.1.0` (`Latest`) พร้อมอัปโหลดครบ 8 ไฟล์
- **วันเวลา:** 2026-12-06 12:25 (Asia/Bangkok)
- **ผลของการแก้ไข:**
  - `prepare_website_release.py --check`: `Verified 25 download versions, download tables and latest v1.1.0.`
  - `pytest` (`21 passed`), Rust (`5 passed`), C++20 (`self-test` 4 โหมด 0 error), Go PQC (`ok pasadhi.local/pqc`), `check-private-work-memory.py` (`passed`), `pasadhi-cli.exe --help` (`exit 0`), และ CISA KEV scan (`known_exploited_vulnerabilities 09-02-2026.csv`, 0 native dep KEV hits) ผ่านทั้งหมด
- **ค้าง/ต่อไป:**
  - ติดตามผล GitHub Actions workflow `build` บน tag `v1.1.0` (สร้าง Linux/macOS native & Android debug APK อัตโนมัติบน CI)

---

## 2026-12-06 12:14 (Asia/Bangkok)
- **หัวข้อการแก้ไข:** อัปเดตภาพ Snapshot จริงของ `v1.1.0` (1024 × 780 และ 390 × 844), ปรับส่วน `A day in the pool` และตาราง Paper List ใน `README.md` และหน้า Landing (`web/index.html`, `web/th/index.html`) ให้เป็น `v1.1.0` ทั้งหมด
- **วิธีแก้ไข:**
  - จับภาพ WebView2 จริงของ PASADHI Work `v1.1.0` ครบ 3 มุมมอง (`pasadhi-work-v1.1.0-windows.png`, `pasadhi-work-v1.1.0-english-preview.png`, `pasadhi-work-v1.1.0-mobile-english-preview.png`) แสดงเวอร์ชัน `v1.1.0`, โทนสี Royal-Violet เข้มขึ้น, ตัวเลือกความจำเข้ารหัส (VPS) และปุ่มล้างหน่วยความจำ Workspace
  - อัปเดต `README.md` ให้ส่วน `PASADHI Work v1.1.0 snapshots`, `A day in the pool (v1.1.0)` และตาราง `Versioned research trail` / `White Papers` สอดคล้องกันทั้งไฟล์ (ลบตาราง paper ซ้ำซ้อนเดิมออก)
  - อัปเดตภาพ snapshot และลิงก์ White Papers ใน `web/index.html` และ `web/th/index.html`
- **วันเวลา:** 2026-12-06 12:14 (Asia/Bangkok)
- **ผลของการแก้ไข:**
  - ตรวจภาพ PNG ทั้ง 3 ไฟล์ด้วยตาแล้วคมชัด ไม่ล้นกรอบ (`scrollWidth == innerWidth`)
  - รัน `python scripts/prepare_website_release.py --check` ผ่าน และ push ขึ้น `gBrnach` (และแจ้งให้ทราบว่าหน้าแรก GitHub ปัจจุบันแสดง branch `main` ซึ่งยังเป็น `v0.2.25` จนกว่าจะ merge `gBrnach` → `main`)

---

## 2026-12-06 12:02 (Asia/Bangkok)
- **หัวข้อการแก้ไข:** จัดเรียง `README.md` ฉบับอัปเกรด Major Version (`v1.0.0` → `v1.1.0`) โดยขึ้นคำอธิบายการเปลี่ยนแปลงหลักและประวัติ top-up เวอร์ชันใหม่ไว้ด้านบน คงตาราง Release/Downloads ครบ และย้าย Story เดิมไว้ด้านล่างสุด
- **วิธีแก้ไข:**
  - ปรับโครงสร้าง `README.md` เป็นลำดับ: (1) Major Version Upgrade (`v0.2.x` → `v1.0.0` → `v1.1.0`: What Changed — อธิบาย Polyglot Core, Hybrid Number-System Core, Thai LLM VPS, Private Memory และ UI ใหม่), (2) ตาราง Version History & Top-Up Highlights เรียงใหม่สุดบนสุด (`v1.1.0` → `v1.0.0` → `v0.2.25` → `v0.2.24` → `v0.2.21`), (3) White Papers, PASADHI Work, Quick Start & Downloads (คง markers `PASADHI QUICK START` และ `PASADHI DOWNLOADS` ครบ), (4) คง Project Story เดิมทั้งหมดไว้ด้านล่างสุดพร้อมอัปเดต Research timeline
- **วันเวลา:** 2026-12-06 12:02 (Asia/Bangkok)
- **ผลของการแก้ไข:**
  - `python scripts/prepare_website_release.py --check`: ผ่าน (`Verified 24 download versions, download tables and latest v0.2.25.`)
  - Commit และ push ขึ้น branch `gBrnach` เรียบร้อย
- **ค้าง/ต่อไป:**
  - หากพร้อมปล่อย Release `v1.1.0` ขึ้น `main` แจ้งให้รัน `/full-push-github` ได้ทันที

---

## 2026-12-06 11:57 (Asia/Bangkok)
- **หัวข้อการแก้ไข:** ปรับ Minor Version เป็น `1.1.0` บน branch `gBrnach` — พัฒนา **Hybrid Number-System Core** (Fixed-Point Sexagesimal L3 + Bit-Sliced/LUT-5 Trit L4 + Binary PQC L1/L2/L5) พร้อม White Paper `v1.1`
- **วิธีแก้ไข:**
  - **L3 Fixed-Point Sexagesimal Scheduler (`core/rust/src/main.rs` -> `pasadhi-core` v1.1.0):** เพิ่ม `sexa-split` และ `impact_sexa_ticks` สเกล `60^4 = 12,960,000` (ใช้ `i128` ระหว่างคำนวณป้องกัน overflow, แบ่งงานให้ `2, 3, 4, 5, 6, 10, 12, 15, 20, 30, 60` Workers ลงตัว 0 drift, เร็วกว่า `f64` 3.1×–3.6×)
  - **L4 Bit-Sliced Trit Recall (`core/rust/src/main.rs` `trit-recall` + `app/work_memory.py`):** เข้ารหัสข้อความไทย/อังกฤษเป็นเวกเตอร์ 512-trit (`128 B/entry`) คำนวณความคล้ายด้วย `AND`/`OR` + `u64::count_ones()` (`POPCNT`) ผ่าน RAM-only stdin/stdout pipe (จำกัด 1 MiB) พร้อม fallback เป็น Python trigram เมื่อไม่มีไบนารี
  - **L4 C++20 Balanced Ternary Kernels (`core/cpp/pasadhi_kernel.cpp` v1.1.0 + `core/matrix.py`):** เพิ่ม `gemv-trit-lut5` (1.60 b/wt, ลด RAM 5×, ชนะ INT8 บน SSE2 เก่า) และ `gemv-trit-popcnt` (2.0 b/wt, ~77–120 GOPS, ลด RAM 4×) พร้อมขยาย `self-test` ตรวจความถูกต้อง 0 error ครบทั้ง 4 โหมด
  - **Python Bridge, เวอร์ชัน `1.1.0`, CI และ White Paper v1.1:** บั๊ม `DESKTOP_VERSION = '1.1.0'`, `android/app/build.gradle` (`versionCode 110`), อัปเดต `app/core_runtime.py`, `app/work_gui.py`, `app/test_core_runtime.py`, `.github/workflows/release.yml`, จัดทำ `docs/HYBRID-NUMBER-SYSTEM-v1.1.md`, `paper/PASADHI-v1.1-White-Paper.pdf`/`.md`, `scripts/build_v1_1_white_paper.py` และอัปเดต `README.md`, `docs/DESKTOP.th.md`, `docs/RESEARCH-RELEASES.md`
- **วันเวลา:** 2026-12-06 11:57 (Asia/Bangkok)
- **ผลของการแก้ไข:**
  - Rust `cargo test` & `--release`: 5/5 passed, 0 warnings
  - C++20 `pasadhi-kernel self-test`: 0 warnings, `max_f32_err=0.000000`, `max_int8_err=0.000000`, `max_trit_lut5_err=0`, `max_trit_popcnt_err=0`
  - Go `transport/pqc` (`go test -count=1 ./...` พร้อม Rust `pasadhi-core` v1.1.0): ผ่านครบ
  - Python `pytest` + `check-private-work-memory.py` (พร้อม Rust Trit recall) + `prepare_website_release.py --check` + `build_v1_1_white_paper.py` + CISA KEV scan: ผ่านทั้งหมด
- **ค้าง/ต่อไป:**
  - เมื่อพร้อมปล่อย Release `v1.1.0`: บิลด์แพ็กเกจ + จับภาพ Snapshot UI `1.1.0` (1024 × 780 PNG) + merge `gBrnach` → `main` และสร้าง GitHub Release ตาม `/full-push-github`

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
