# AI Update Log

> กฎการบันทึก: เพิ่มรายการใหม่ไว้บนสุดเสมอ และคงประวัติเดิมทั้งหมดไว้

---

## 2026-12-25 19:54 (Asia/Bangkok)
- **หัวข้อการแก้ไข:** เผยแพร่ GitHub Release **`v1.1.6`** (`Latest`, ครบ 17 ไฟล์ทุก OS) หลัง rerun `macos-latest` สำเร็จ และโปรโมตลิงก์ดาวน์โหลด `v1.1.6` บน [README.md](README.md) และ Landing Page EN/TH (`web_ready_upload/`)
- **วิธีแก้ไข:**
  - สั่ง `gh run rerun 51784774714 --failed` หลัง `macos-latest` รอบแรกติดปัญหาคิว runner เต็ม รอบใหม่ผ่านครบ **8/8 jobs** (`macos-latest`, `windows-latest`, `ubuntu-latest`, `android`, `portable`, `pqc`, `native-engines`, `release`) และเผยแพร่ `v1.1.6` เป็น `Latest` พร้อมไฟล์ติดตั้งครบ 17 รายการ
  - โปรโมต [README.md](README.md) (ส่วนหัวและแถว `v1.1.6` เป็น `Latest Release`) และซิงก์ตารางดาวน์โหลดใน `D:\Projects\Pasadhi\web_ready_upload\index.html` และ `th\index.html` เพิ่มแถว `Latest · v1.1.6` เหนือ `v1.1.5` โดยทุก URL ตรงกับไฟล์จริงที่เผยแพร่บน GitHub Releases
- **วันเวลา:** 2026-12-25 19:54 (Asia/Bangkok)
- **ผลของการแก้ไข:**
  - GitHub Release **`v1.1.6` (`Latest`)**: https://github.com/camponggogo/pasadhi/releases/tag/v1.1.6 (`isDraft=false`, `isPrerelease=false`, **17 assets** รวม `PASADHI-Desktop-1.1.6-macos-arm64.tar.gz`, `pasadhi-work.exe`, `pasadhi-cli.exe`, `PASADHI-Desktop-1.1.6-linux-x64.tar.gz`, `PASADHI-Work-Android-debug.apk`, `PASADHI-1.1.6-android-termux.zip` และ PQC 6 แพลตฟอร์ม)
  - GitHub Actions run `51784774714`: **8/8 jobs success**
- **ค้าง/ต่อไป:**
  - อัปโหลดโฟลเดอร์ `D:\Projects\Pasadhi\web_ready_upload\` ล่าสุดขึ้นโฮสต์ `campong.co.th/projects/pasadhi/`

---

## 2026-12-25 19:25 (Asia/Bangkok)
- **หัวข้อการแก้ไข:** อัปเดตเวอร์ชันเป็น **`v1.1.6`**, แก้ layout UI จากการตรวจภาพจริง `1024 × 780`, อัปเดต [README.md](README.md) และ Landing Page EN/TH (`web_ready_upload/`), พร้อมดำเนินการ `/full-push-github` (`main` + tag `v1.1.6`)
- **วิธีแก้ไข:**
  - ปรับ `DESKTOP_VERSION = '1.1.6'` ใน [app/__init__.py](app/__init__.py), `User-Agent: PASADHI-Work/1.1.6` ใน [work_model_catalog.py](app/work_model_catalog.py), เพิ่ม `'1.1.6'` ใน [prepare_website_release.py](scripts/prepare_website_release.py) และอัปเดต assertion ใน [test_core_runtime.py](app/test_core_runtime.py) / [test_work.py](app/test_work.py)
  - แก้ CSS layout ที่พบจากการตรวจภาพหน้าต่างจริงใน [work.css](app/work_ui/work.css): จัด `#chat` grid ให้ `.agent-ws-bar` อยู่แถวบนสุด (`grid-row: 1`), บีบแถบ `.perf-ribbon` ให้แสดงครบทั้ง 7 หน่วย (`CPU · RAM · HDD · GPU · TPU · NPU · QPU %`) ใน **1 แถวพอดี** ที่ความกว้าง `1024px`, และปรับ `.intro` ให้ปุ่มแนะนำทั้ง 4 ปุ่มแสดงครบไม่ถูกตัดขอบ
  - จับภาพหน้าต่างจริง **PASADHI Work `v1.1.6`** ขนาด `1024 × 780` ด้วย workspace ตัวอย่างสะอาด บันทึกไว้ที่ [pasadhi-work-v1.1.6-windows.png](docs/assets/pasadhi-work-v1.1.6-windows.png) และคัดลอกไปยัง `D:\Projects\Pasadhi\web_ready_upload\assets\pasadhi-work-v1.1.6-windows.png`
  - อัปเดต [README.md](README.md) (เพิ่มแถว `v1.1.6` บนสุดของตารางรุ่น, ลิงก์ Hugging Face, ฟีเจอร์ Full AI Agent / Files Tree / Cross-OS Permissions / Perf 7 หน่วย, สแนปชอต `v1.1.6` และ timeline `2026-12-25`) และซิงก์ Landing Page ทั้งภาษาอังกฤษ (`D:\Projects\Pasadhi\web_ready_upload\index.html`) และภาษาไทย (`th\index.html`) โดยคงลิงก์ดาวน์โหลดไบนารีชี้ไปยัง GitHub Release ที่เผยแพร่จริง (`v1.1.5`) จนกว่า CI `v1.1.6` จะสร้างไฟล์เสร็จ
- **วันเวลา:** 2026-12-25 19:25 (Asia/Bangkok)
- **ผลของการแก้ไข:**
  - สแนปชอต `pasadhi-work-v1.1.6-windows.png`: **`1024 × 780`**, `251,344` bytes, ตรวจด้วยสายตาแล้วแสดง `v1.1.6`, Performance Ribbon แถวเดียวครบ 7 หน่วย, `#agent-ws-bar` ด้านบนแชต และปุ่มแนะนำทั้ง 4 ปุ่มครบถ้วน ไม่มีข้อมูลส่วนตัว/ความลับ
  - Landing Page EN/TH: `iframes=0`, `v116_img=True`, `old_snap=False`, `hf=True`
  - `node --check app/work_ui/work.js`: exit `0`
  - `scan_kev.py` (`D:\Projects\#CVE\known_exploited_vulnerabilities 09-02-2026.csv`, 1,810 records): `Matches found: 0` (exit `0`)
  - `pytest` (`test_work.py`, `test_work_vps.py`, `test_bot_models_workspace.py`, `test_core_runtime.py`, `test_work_update.py`): **`82 passed in 41.94s`** (exit `0`)
- **ค้าง/ต่อไป:**
  - รอ GitHub Actions workflow (`release.yml`) สร้างและเผยแพร่ไฟล์ติดตั้งครบทุก OS จาก tag `v1.1.6` แล้วค่อยโปรโมตลิงก์ดาวน์โหลดไบนารีบน `README.md` / Landing Page จาก `v1.1.5` → `v1.1.6`
  - อัปโหลดโฟลเดอร์ `D:\Projects\Pasadhi\web_ready_upload\` ล่าสุดขึ้นโฮสต์ `campong.co.th/projects/pasadhi/`

---

## 2026-12-25 19:17 (Asia/Bangkok)
- **หัวข้อการแก้ไข:** ยกระดับ PASADHI Work เป็น **Full AI Agent** ที่สร้างโปรเจกต์/เขียนไฟล์/รันโค้ดได้กับโมเดลท้องถิ่นทุกรุ่น (รวมรุ่นที่ไม่มี native Ollama `tools`) พร้อม **Directory Path & Files Hierarchy Tree**, **ระบบขอรับสิทธิ์อ่าน/เขียน/รันโค้ดข้าม OS (Windows/macOS/Linux)** และ **HDD Active I/O %** ใน Performance Monitor 7 หน่วย
- **วิธีแก้ไข:**
  - อัปเกรด [work_agent.py](app/work_agent.py):
    - เพิ่มเครื่องมือ `get_directory_tree` (`build_workspace_tree()`), `delete_file` (`delete_workspace_file()`) และแยกสิทธิ์ `workspace_read` / `workspace_write` / `auto_approve_writes` / `on_workspace_changed` พร้อมคงข้อความ error เดิม (`Workspace permission is disabled; ...`) เพื่อเข้ากันได้ย้อนหลัง
    - เพิ่ม **Universal Tool-Call Parser** (`_extract_text_tool_calls()`) รองรับบล็อก ```` ```pasadhi-tool ````, ```` ```tool_call ````, `<tool_call>...</tool_call>` และ fallback บล็อกโค้ดระบุพาธไฟล์ (```` ```python:path/to/file.py ````) เพื่อให้โมเดลที่ไม่มี native `tools` (เช่น `pasadhi/pasadhi-v1`, `gemma3:*`, `deepseek-r1:*`, `openthai:*`, `pathumma:*`) สร้างโฟลเดอร์ เขียนไฟล์ และรันโค้ดจริงใน Workspace ได้
    - แนบ `[ACTIVE WORKSPACE CONTEXT]` (root path, OS, สิทธิ์ Read/Write/Terminal/Compiler, และโครงสร้างโฟลเดอร์ย่อ) เข้า system prompt และเพิ่มรอบทำงาน Agent loop จาก `8` เป็น `20` รอบ
  - อัปเกรด [work_gui.py](app/work_gui.py):
    - เพิ่ม `probe_os_workspace_access()` ตรวจสอบสิทธิ์อ่าน/เขียนจริงจาก OS พร้อมคำแนะนำแก้สิทธิ์เฉพาะ Windows / macOS / Linux
    - เพิ่ม `agent_permissions()`, `save_agent_permissions()`, `workspace_tree()`, `workspace_fs_action()` (`mkdir`, `create_file`, `delete_file`, `request_access`) โดยยังคงโครงสร้าง return ของ `workspace_permissions()` เดิมไว้
    - เพิ่ม routes `GET /api/agent-permissions`, `GET /api/workspace-tree`, `POST /api/agent-permissions`, `POST /api/workspace-fs` (บังคับ `X-Pasadhi-Session` และปฏิเสธ `403` เมื่อปิดสิทธิ์เขียน) และต่อสาย `workspace_read`/`workspace_write`/`auto_approve_writes`/`on_workspace_changed` เข้า `execute()` (`chat`) และ `run_independent_bot_command()`
  - อัปเกรด [probe.py](app/probe.py): ขยาย `_windows_gpu_npu_pct()` ให้อ่าน `Win32_PerfFormattedData_PerfDisk_PhysicalDisk` (`PercentDiskTime`) มาเป็น `active_io_pct` ของ HDD ในการเรียก PowerShell รอบเดียว (ไม่เพิ่มโปรเซส) และแก้ `_initial_accelerators()` คืน `hdd_active_pct: None`
  - อัปเกรด UI ([index.html](app/work_ui/index.html), [work.css](app/work_ui/work.css), [work.js](app/work_ui/work.js)):
    - เพิ่มแถบ `#agent-ws-bar` บนหน้าแชตแสดงพาธ Workspace, OS, สถานะสิทธิ์ อ่าน/เขียน/รันโค้ด, ปุ่ม **`📁 Files Tree`** และปุ่ม **`🔐 ขอสิทธิ์`**
    - เพิ่มแท็บที่ 4 **`📁 Files`** (`#side-tab-files`) ใน Side Window แสดงโครงสร้างโฟลเดอร์/ไฟล์แบบ Hierarchy (ย่อ/ขยายโฟลเดอร์, คลิกเปิดดูใน Viewer, สร้างโฟลเดอร์/ไฟล์ใหม่, ลบไฟล์) อัปเดตสดเมื่อ AI Agent แก้ไข Workspace (ใช้ `createElement` + `textContent` ไม่มี `innerHTML`)
    - เพิ่มหน้าต่าง `<dialog id="ws-perm-dialog">` ขอรับสิทธิ์อ่าน/เขียน/รันโค้ด/อนุมัติเขียนอัตโนมัติใน Workspace ตาม OS พร้อมปุ่ม **`✓ อนุญาต Full AI Agent ทั้งหมด`**
  - เพิ่มชุดทดสอบ `test_full_ai_agent_writes_project_and_runs_code_even_without_native_tools` และ `test_cross_os_agent_permissions_and_workspace_tree_api` ใน [test_work.py](app/test_work.py)
- **วันเวลา:** 2026-12-25 19:17 (Asia/Bangkok)
- **ผลของการแก้ไข:**
  - `node --check app/work_ui/work.js`: exit `0`
  - `scan_kev.py` (`D:\Projects\#CVE\known_exploited_vulnerabilities 09-02-2026.csv`, 1,810 records): `Matches found: 0` (exit `0`)
  - `pytest` (`app/test_work.py`, `app/test_work_vps.py`, `app/test_bot_models_workspace.py`, `app/test_core_runtime.py`): **`76 passed in 47.06s`** (exit `0`)
  - `probe.live_performance(blocking_accel=True)['by_key']['hdd']`: คืนทั้ง `pct: 89.2`, `io_mb_s: 0.0`, `active_io_pct: 0.0`
- **ค้าง/ต่อไป:**
  - การเปลี่ยนแปลงทั้งหมด (`probe.py`, `work_agent.py`, `work_gui.py`, `work_ui/*`, `test_work.py`, `docs/registration/huggingface_zenodo/README.md`) พร้อม commit/push ขึ้น GitHub `main` เมื่อผู้ใช้สั่ง

---

## 2026-12-25 18:22 (Asia/Bangkok)
- **หัวข้อการแก้ไข:** เผยแพร่โมเดล **`campong/PASADHI-v1-0.25B-MatrixFlds3D`** ขึ้น **Hugging Face Hub** สำเร็จครบทั้ง 12 ไฟล์ (`HTTP 200`)
- **วิธีแก้ไข:**
  - ติดตั้ง `huggingface_hub` และใช้ `HF_TOKEN` จาก `.env` (`[HuggingFace]`, ยืนยันสิทธิ์บัญชี `campong` โดยไม่แสดงหรือบันทึกค่า token)
  - สร้าง Public Model Repository `campong/PASADHI-v1-0.25B-MatrixFlds3D` และอัปโหลดชุดไฟล์สาธารณะ 12 รายการ (`README.md`, `config.json`, `LICENSE`, `CITATION.cff`, `matrix_flds_3d.py`, `native_field3d.cpp`, `router.py`, `router-v0.1.json`, `benchmark-docker-100concurrent-unbiased.json`, `benchmark-matrixflds3d.json`, `benchmark-v0.1-10rounds.json`, `PASADHI-v1-0.25B-MatrixFlds3D-White-Paper.pdf`) ขึ้นสาขา `main`
  - ระบุสถานะจริง (`weights: null`, `architecture_spec_and_verified_kernels`) พร้อมเชื่อม Zenodo DOI (`10.5281/zenodo.25219440`) และ Ollama Registry (`https://ollama.com/pasadhi/pasadhi-v1`)
- **วันเวลา:** 2026-12-25 18:22 (Asia/Bangkok)
- **ผลของการแก้ไข:**
  - Live URL: `https://huggingface.co/campong/PASADHI-v1-0.25B-MatrixFlds3D` (**HTTP `200`**)
  - Commit: `https://huggingface.co/campong/PASADHI-v1-0.25B-MatrixFlds3D/commit/3e2b95137840686f114f287f6462cececf9801a3`
  - ตรวจไฟล์บน Hub (`list_repo_files`): พบครบทั้ง 12 รายการ + `.gitattributes` (`MISSING_REMOTE: []`)
  - `scan_kev.py` (`D:\Projects\#CVE\known_exploited_vulnerabilities 09-02-2026.csv`, 1,810 records): `Matches found: 0` (exit `0`)
- **ค้าง/ต่อไป:**
  - (ทางเลือก) หากสร้าง Organization `pasadhi` บน Hugging Face ภายหลัง สามารถย้าย (Transfer) repo นี้จาก `campong/PASADHI-v1-0.25B-MatrixFlds3D` เข้า `pasadhi/` ได้ทันทีจากหน้า Settings
  - เมื่อเทรนน้ำหนัก `PASADHI-v1-0.25B` เสร็จ (Phase 2) ให้อัปโหลด `model.safetensors`, `tokenizer.json` และ GGUF ลง repo เดิม
  - การเปลี่ยนแปลงภายใน repo ท้องถิ่น (`probe.py`, `work_gui.py`, `work_ui/*`, `docs/registration/huggingface_zenodo/README.md`) ยังไม่ได้ commit/push ขึ้น GitHub `main`

---

## 2026-12-25 18:14 (Asia/Bangkok)
- **หัวข้อการแก้ไข:** อัปเดต Model Card และเตรียมชุดไฟล์ 12 รายการสำหรับขึ้นทะเบียน `pasadhi/PASADHI-v1-0.25B-MatrixFlds3D` บน Hugging Face Hub (รอผู้ใช้เข้าสู่ระบบ)
- **วิธีแก้ไข:**
  - เพิ่มลิงก์ **Ollama Registry** (`https://ollama.com/pasadhi/pasadhi-v1` / `ollama run pasadhi/pasadhi-v1`) ลงในส่วนหัวของ [README.md](docs/registration/huggingface_zenodo/README.md) โดยคงข้อมูลสถานะจริง (`weights: null`, `architecture_spec_and_verified_kernels`), ตัวเลข Benchmark, MIT License และ Zenodo DOI (`10.5281/zenodo.25219440`) ครบถ้วน
  - คัดลอกไฟล์สาธารณะ 12 รายการ (`README.md`, `config.json`, `LICENSE`, `CITATION.cff`, `matrix_flds_3d.py`, `native_field3d.cpp`, `router.py`, `router-v0.1.json`, `benchmark-docker-100concurrent-unbiased.json`, `benchmark-matrixflds3d.json`, `benchmark-v0.1-10rounds.json`, `PASADHI-v1-0.25B-MatrixFlds3D-White-Paper.pdf`) ไปยังพื้นที่เตรียมอัปโหลด
  - เปิดหน้า Hugging Face (`https://huggingface.co/new`) ผ่าน browser subagent เพื่อเตรียมสร้าง Repository `pasadhi/PASADHI-v1-0.25B-MatrixFlds3D` แต่ระบบเปลี่ยนเส้นทางไปยังหน้าเข้าสู่ระบบ จึงหยุดรอให้ผู้ใช้ล็อกอินด้วยตนเอง
- **วันเวลา:** 2026-12-25 18:14 (Asia/Bangkok)
- **ผลของการแก้ไข:**
  - เตรียมไฟล์ครบ 12/12 รายการ (`missing_count=0`) และเปิดหน้าเข้าสู่ระบบ Hugging Face พร้อมในหน้าต่างเบราว์เซอร์แล้ว
- **ค้าง/ต่อไป:**
  - รอผู้ใช้เข้าสู่ระบบ Hugging Face ในหน้าต่างเบราว์เซอร์ จากนั้นดำเนินการสร้าง Organization `pasadhi` (หากยังไม่มี), สร้าง Public Model Repo `pasadhi/PASADHI-v1-0.25B-MatrixFlds3D`, และอัปโหลดทั้ง 12 ไฟล์ขึ้น `main`

---

## 2026-12-25 18:11 (Asia/Bangkok)
- **หัวข้อการแก้ไข:** เพิ่มการแสดงค่า Performance แบบเรียลไทม์เป็น `%` ครบทั้ง **CPU, RAM, HDD, GPU, TPU, NPU, QPU** ใน PASADHI Work (แถบบนแสดงทุกหน้า + แผง 7 การ์ด + กราฟ 7 เส้นใน Dashboard)
- **วิธีแก้ไข:**
  - เพิ่ม `live_performance()` และระบบสุ่มค่า Accelerator แบบไม่บล็อกเธรด HTTP (`_get_accelerators_cached()`, `_sample_accelerators_once()`, cache TTL `4.0 s`) ใน [probe.py](app/probe.py) โดยขยาย `_AI_NAME` ให้ตรวจจับ `QPU|Quantum` ด้วย
    - **CPU / RAM:** วัดสดผ่าน `psutil`
    - **HDD:** คำนวณพื้นที่ใช้จริง (%) + อัตรา I/O สด (`MB/s`) จาก `disk_io_counters()`
    - **GPU / NPU:** อ่านค่าสดจาก `nvidia-smi` / Linux `sysfs` (`gpu_busy_percent`, `npu_busy_time_us`) / Windows `Win32_PerfFormattedData_GPUPerformanceCounters_GPUEngine` (เรียก PowerShell ครั้งเดียวทั้ง GPU+NPU แบบ `CREATE_NO_WINDOW`, ไม่ใช้ `shell=True`)
    - **TPU / QPU:** ตรวจจับอุปกรณ์จริง (`Edge TPU`/`Coral`, `/dev/apex_*`, `QPU`/`Quantum`, `PASADHI_QPU_DEVICE`) และระบุสถานะอย่างตรงไปตรงมา (`วัดสด` / `พร้อม` / `ไม่พบ`) โดยไม่สร้างตัวเลขปลอม
  - เพิ่ม `Workspace.performance_snapshot()` และ endpoint `GET /api/performance` (ป้องกันด้วย `WorkRequest.guard()` ต้องมี `X-Pasadhi-Session`) พร้อมรวมข้อมูลทั้ง 7 หน่วยเข้า `dashboard_snapshot()` (`local.performance`, `local.live_usage.*_used_pct`) ใน [work_gui.py](app/work_gui.py)
  - เพิ่มแถบ Live Performance Ribbon ด้านบน (`#perf-ribbon`, คลิกเพื่อเปิด Dashboard) และแผงการ์ด 7 หน่วย (`#dash-perf-panel` / `.perf-grid`) ใน [index.html](app/work_ui/index.html) พร้อมสไตล์ครบ 7 ธีมรวม `dark`, `bw`, `blind` ใน [work.css](app/work_ui/work.css)
  - เพิ่ม `renderLivePerformance()`, `refreshPerformance()` (poll ทุก `2.5 s` เมื่ออยู่นอก Dashboard และใช้ `dashboard_snapshot()` ทุก `2.0 s` เมื่อเปิด Dashboard) และขยายกราฟ `โหลดเครื่องนี้ (%)` เป็น 7 เส้นใน [work.js](app/work_ui/work.js) โดยใช้ `textContent` และ clamp `0..100%` (ไม่ใช้ `innerHTML`)
  - เพิ่มชุดทดสอบ `test_live_performance_returns_all_seven_metrics_in_percent_and_dashboard_integration` ใน [test_work.py](app/test_work.py)
- **วันเวลา:** 2026-12-25 18:11 (Asia/Bangkok)
- **ผลของการแก้ไข:**
  - `probe.live_performance()` (warm `hardware_summary()`): **`1.3 ms`** ไม่บล็อก HTTP (`{'cpu': 25.1, 'ram': 82.0, 'hdd': 89.2, 'gpu': 0.0, 'tpu': 0.0, 'npu': 0.0, 'qpu': 0.0}`)
  - `node --check app/work_ui/work.js`: exit `0`
  - `scan_kev.py` (`D:\Projects\#CVE\known_exploited_vulnerabilities 09-02-2026.csv`, 1,810 records): `Matches found: 0` (exit `0`)
  - `pytest` (`app/test_work.py`, `app/test_work_vps.py`, `app/test_bot_models_workspace.py`, `app/test_core_runtime.py`): **`74 passed in 38.52s`** (exit `0`) รวมตรวจ `GET /api/performance` คืน `403` เมื่อไม่มี token และ `200` เมื่อมี token
- **ค้าง/ต่อไป:**
  - ยังไม่ได้ commit/push ขึ้น GitHub `main` (รอคำสั่งผู้ใช้) และสามารถเพิ่มตัวนับสดสำหรับ TPU/QPU เมื่อเชื่อมต่อฮาร์ดแวร์ที่มี driver counter รองรับ

---

## 2026-12-25 18:06 (Asia/Bangkok)
- **หัวข้อการแก้ไข:** เพิ่มโมเดล `pasadhi/pasadhi-v1` (`ollama run pasadhi/pasadhi-v1`) เข้าแค็ตตาล็อก AI Model ที่ลงนาม PQC บน GitHub และปักหมุดให้อยู่ลำดับแรกเสมอทั้งฝั่ง Catalog, Backend, UI และเอกสาร
- **วิธีแก้ไข:**
  - เพิ่ม `('pasadhi/pasadhi-v1', ...)` ไว้ลำดับแรกสุดของ `MODELS` ใน [sync_ai_models.py](scripts/sync_ai_models.py) และลงนามเข้ารหัส `PASADHI-PQC-CATALOG-V1` ใหม่เป็น `catalog_seq=2` (`60` รุ่น) ไปยัง [ai_model_list.csv](ai_model_list.csv) และ [app/ai_model_list.csv](app/ai_model_list.csv) โดยคง `CATALOG_VERIFY_PUB_B64` เดิม (`qh1vjdzyX581U4uMwGUKiZcDcr6KQ0Da5HRLKK4Rrq0`) เพื่อความเข้ากันได้ย้อนหลัง
  - เพิ่ม `PRIMARY_MODEL_ID = 'pasadhi/pasadhi-v1'` และ `_pin_primary_model_first()` ใน [work_model_catalog.py](app/work_model_catalog.py) เพื่อบังคับให้ `pasadhi/pasadhi-v1` อยู่คีย์ลำดับที่ `0` เสมอหลังตรวจลายเซ็น Ed25519+SHA3-512
  - เพิ่ม `_normalize_catalog_tag()` ใน [work_vps.py](app/work_vps.py) เพื่อให้ทั้ง `pasadhi/pasadhi-v1` และ `pasadhi/pasadhi-v1:latest` จับคู่กับแค็ตตาล็อกและเรียงลำดับแรกใน `installed_catalog_models()` พร้อมปรับ sort key ของ `installed_ollama_models()` ใน [shared_ai.py](app/shared_ai.py) ให้ `pasadhi/pasadhi-v1` / `:latest` อยู่อันดับแรกเสมอ
  - เพิ่ม `isPrimaryModelId()` และ `prioritizePrimaryModels()` ใน [work.js](app/work_ui/work.js) และนำไปใช้กับรายการ/ดรอปดาวน์โมเดลทั้งหมด (`#vps-models`, `#model`, `#preset`, `#bot-model`, `#direct-bot-model`, `#agent-shared-model`, `#agent-install-model`) และ `starterIds`
  - อัปเดต [README.md](README.md) และ [DESKTOP.th.md](docs/DESKTOP.th.md) จาก `59` เป็น `60` รุ่น พร้อมระบุ `pasadhi/pasadhi-v1` เป็นลำดับแรก และเพิ่ม `/private/` กลับเข้า [.gitignore](.gitignore)
  - เพิ่มชุดทดสอบใน [test_work_vps.py](app/test_work_vps.py) และ [test_work.py](app/test_work.py)
- **วันเวลา:** 2026-12-25 18:06 (Asia/Bangkok)
- **ผลของการแก้ไข:**
  - `python scripts/sync_ai_models.py --seq 2`: `Sealed & verified 60 models`, `catalog_seq=2`, `pqc_verified=True`, `FIRST 3: ['pasadhi/pasadhi-v1', 'gemma3:270m', 'qwen3:0.6b']`, `ai_model_list.csv == app/ai_model_list.csv`
  - `node --check app/work_ui/work.js`: exit `0`
  - `scan_kev.py` (`D:\Projects\#CVE\known_exploited_vulnerabilities 09-02-2026.csv`, 1,810 records): `Matches found: 0` (exit `0`)
  - `pytest` (`app/test_work_vps.py`, `app/test_bot_models_workspace.py`, `app/test_work.py`, `app/test_core_runtime.py`): **`73 passed in 42.94s`** (exit `0`)
- **ค้าง/ต่อไป:**
  - ตรวจสอบผลหลัง push ขึ้น `origin/main` และ (ทางเลือก) ให้เครื่องลูกข่ายที่ใช้งานกดอัปเดตรายการ AI Model จาก GitHub (`POST /api/vps-models-update`) เพื่อรับ `catalog_seq=2`

---

## 2026-12-15 11:44 (Asia/Bangkok)
- **หัวข้อการแก้ไข:** ซิงก์คำสั่งสคริปต์และคำสั่งรันโมเดลให้ตรงกันทั้งหมดระหว่าง `scripts/install-all.{ps1,sh}`, [README.md](README.md) และ Landing Page (`web_ready_upload/`) พร้อมดำเนินการ `/full-push-github` ขึ้น `main`
- **วิธีแก้ไข:**
  - อัปเดต [install-all.ps1](scripts/install-all.ps1) และ [install-all.sh](scripts/install-all.sh) บนฐาน `main` โดยเพิ่ม `pasadhi_model` เข้าใน `git sparse-checkout set --cone` เพื่อให้นักพัฒนาที่ติดตั้งด้วยคำสั่งเดียวสามารถรัน `python -m pasadhi_model.router` ได้ทันที (รักษา LF ใน `.sh` และตรวจ PowerShell AST = 0 error)
  - ปรับปรุง [README.md](README.md) ให้แสดงลิงก์ `Ollama Registry`, `Zenodo DOI`, `60fps Keynote` ในแถบ Latest/White Papers/Downloads, เพิ่มหัวข้อ `Run PASADHI Model via Ollama CLI & Expert Router` (`ollama run pasadhi/pasadhi-v1:0.25b` และ `python -m pasadhi_model.router`) และ `Slim Source Clone (git clone --depth 1)`, อัปเดตตาราง Resource Preparation Guide และเพิ่มไทม์ไลน์ `2026-12-15`
  - ซิงก์ [index.html](web_ready_upload/index.html) (EN) และ [th/index.html](web_ready_upload/th/index.html) (TH) เพิ่ม Badge/Footer ลิงก์ไป `https://ollama.com/pasadhi/pasadhi-v1`, เพิ่มการ์ด `Quick Update & Launch` (Windows/Linux/macOS `fetch --depth 1 origin main`) พร้อมปุ่ม Copy ใน `#install` และเพิ่ม `pasadhi/pasadhi-v1:0.25b` ในตาราง Resource (คง `web_ready_upload/` ไว้นอก GitHub `main` ตามนโยบายรีโปขนาดเบา)
  - อัปโหลดไฟล์ [Modelfile](docs/registration/ollama/Modelfile) และ [OLLAMA_MODEL_CARD.md](docs/registration/ollama/OLLAMA_MODEL_CARD.md) พร้อมไฟล์ที่ปรับปรุงเข้า `camponggogo/pasadhi` สาขา `main` แบบ atomic commit
- **วันเวลา:** 2026-12-15 11:44 (Asia/Bangkok)
- **ผลของการแก้ไข:**
  - `scan_kev.py` (`KEV 09-02-2026`): 17 keyword matches ล้วนเป็น false positive จากชื่อคำสั้น (`net`, `tools`, `sys`, `repository`) ต่อ .NET/VMware/Daemon Tools/Nexus และ `pasadhi_model` พบ 0 components; `pasadhi_model.router` คืน `"predicted_expert": "security_review"` (`0.5759`); สแกน Secret บน 6 ไฟล์ก่อน push พบ 0 รั่วไหล
  - ตรวจสอบ `install-all.ps1` (AST `0` error), `install-all.sh` (`CRLF=0`), `README.md` (`web_refs=0`, `campong/pasadhi-v1=0`), EN/TH Landing Pages (`copy_targets=9`, `missing_ids=[]`, `iframes=0`)
- **ค้าง/ต่อไป:**
  - อัปโหลด `D:\Projects\Pasadhi\web_ready_upload\` ล่าสุดขึ้นโฮสต์ `campong.co.th/projects/pasadhi/`
  - (ทางเลือก) Sign in บัญชี `pasadhi` บน https://ollama.com/pasadhi/pasadhi-v1 เพื่อใส่ Readme จาก [OLLAMA_MODEL_CARD.md](docs/registration/ollama/OLLAMA_MODEL_CARD.md)

---

## 2026-12-15 11:38 (Asia/Bangkok)
- **หัวข้อการแก้ไข:** ติดตั้ง CPU-only Portable Ollama บนไดรฟ์ `D:` สร้างและเผยแพร่โมเดล `pasadhi/pasadhi-v1:0.25b` และ `latest` ขึ้น Ollama Registry (`https://ollama.com/pasadhi/pasadhi-v1`) พร้อมอัปเดตคำสั่งบน Landing Page (`web_ready_upload/`)
- **วิธีแก้ไข:**
  - ดึงไฟล์ CPU-only ของ Ollama `v0.40.22` (32 ไฟล์ ขนาดติดตั้ง `85.47 MB`, ดาวน์โหลด `30.33 MB` โดยไม่โหลด CUDA/Vulkan ~1.6 GB) มาไว้ที่ `D:\Tools\ollama\ollama.exe` และกำหนด `OLLAMA_MODELS=D:\Tools\ollama_models` เพื่อไม่ให้ใช้พื้นที่ไดรฟ์ `C:` (`0.82 GB` ว่าง)
  - ดาวน์โหลดฐาน `gemma3:270m` (`291 MB`), สร้าง [Modelfile](docs/registration/ollama/Modelfile) (`pasadhi/pasadhi-v1:0.25b` และแท็ก `latest`), อัปเดตชื่อแท็กใน [OLLAMA_MODEL_CARD.md](docs/registration/ollama/OLLAMA_MODEL_CARD.md) เป็น `ollama run pasadhi/pasadhi-v1:0.25b` และทดสอบยิง prompt ภาษาไทยผ่าน `/api/generate`
  - ผลักโมเดล `pasadhi/pasadhi-v1:0.25b` และ `pasadhi/pasadhi-v1:latest` ขึ้น Ollama Registry โดยใช้ `OLLAMA_NAMESPACE=pasadhi` จาก `.env` `[OLLAMA]` และปิด Ollama daemon เมื่อเสร็จสิ้น
  - หลังยืนยันหน้า `https://ollama.com/pasadhi/pasadhi-v1` คืนสถานะ HTTP `200 OK` แล้ว ได้ปรับแก้การ์ดคำสั่ง `#matrixflds3d` ใน [index.html](web_ready_upload/index.html) และ [th/index.html](web_ready_upload/th/index.html) ให้แสดงคำสั่งบรรทัดเดียว `ollama run pasadhi/pasadhi-v1:0.25b` (พร้อมคงคำสั่ง `python -m pasadhi_model.router` และระบุหมายเหตุโปร่งใสว่าเป็นพรีวิวบนฐาน `gemma3:270m` ระหว่างเทรนน้ำหนัก `MatrixFlds3D` ระยะที่ 2)
- **วันเวลา:** 2026-12-15 11:38 (Asia/Bangkok)
- **ผลของการแก้ไข:**
  - `https://ollama.com/pasadhi/pasadhi-v1` และ `https://ollama.com/pasadhi/pasadhi-v1:0.25b` ตอบกลับ **HTTP 200** และตรวจสอบหน้าเว็บจริงผ่าน browser subagent พบแท็ก `pasadhi-v1:latest` และ `pasadhi-v1:0.25b` (`292MB`, `32K`, `Text`) ออนไลน์แล้ว
  - ตรวจสอบ [index.html](web_ready_upload/index.html) และ [th/index.html](web_ready_upload/th/index.html): `ollama run pasadhi/pasadhi-v1:0.25b` = `True` ทั้งคู่, `campong/pasadhi-v1` = `False`, `<iframe` = `0`
  - `scan_kev.py` (`D:\Projects\#CVE\known_exploited_vulnerabilities 09-02-2026.csv`): `Detected components (0)` (ผ่าน)
- **ค้าง/ต่อไป:**
  - หากต้องการให้หน้า https://ollama.com/pasadhi/pasadhi-v1 แสดงรายละเอียด Model Card แทน `No readme` สามารถ Sign in บัญชี `pasadhi` บน `ollama.com` แล้ววางเนื้อหาจาก [OLLAMA_MODEL_CARD.md](docs/registration/ollama/OLLAMA_MODEL_CARD.md) ลงในช่อง README
  - อัปโหลดโฟลเดอร์ `D:\Projects\Pasadhi\web_ready_upload\` ล่าสุดขึ้นโฮสต์ `campong.co.th/projects/pasadhi/` (ยังคงแยกอยู่นอก GitHub `main`)

---

## 2026-12-15 11:10 (Asia/Bangkok)
- **หัวข้อการแก้ไข:** เตรียมไฟล์เผยแพร่โมเดลขึ้น Ollama Registry (`Modelfile`, `OLLAMA_MODEL_CARD.md`) และเปิดหน้า `signin.ollama.com` พร้อมตรวจสอบพื้นที่ติดตั้ง
- **วิธีแก้ไข:**
  - สร้าง [Modelfile](docs/registration/ollama/Modelfile) (`FROM gemma3:270m`, System Prompt PASADHI ไทย/อังกฤษ, License & Zenodo DOI `10.5281/zenodo.25219440`) และ [OLLAMA_MODEL_CARD.md](docs/registration/ollama/OLLAMA_MODEL_CARD.md)
  - อ่านเฉพาะ Public Key `~/.ollama/id_ed25519.pub` และเปิด `https://signin.ollama.com` ผ่าน browser subagent (`f8c934b3-a060-4c49-b00e-7c2fe880a4d9`)
  - ตรวจสอบ `winget install Ollama.Ollama` (v0.40.22) พบว่าไม่ผ่านเนื่องจากไดรฟ์ `C:` เหลือพื้นที่ว่าง `0.86 GB` (ส่วนไดรฟ์ `D:` เหลือ `5.40 GB`)
- **วันเวลา:** 2026-12-15 11:10 (Asia/Bangkok)
- **ผลของการแก้ไข:**
  - มี [Modelfile](docs/registration/ollama/Modelfile), [OLLAMA_MODEL_CARD.md](docs/registration/ollama/OLLAMA_MODEL_CARD.md), Public Key พร้อมใช้งาน และเปิดหน้า `https://signin.ollama.com` รอผู้ใช้เข้าสู่ระบบแล้ว
- **ค้าง/ต่อไป:**
  - ผู้ใช้เข้าสู่ระบบ `ollama.com` แจ้ง Username/Namespace และเพิ่ม Public Key ที่ `/settings/keys` จากนั้นติดตั้ง Ollama Portable + `OLLAMA_MODELS` บนไดรฟ์ `D:` (`5.40 GB` ว่าง) เพื่อ `ollama push <namespace>/pasadhi-v1:0.25b` และปรับหน้าเว็บเหลือ `ollama run <namespace>/pasadhi-v1:0.25b` บรรทัดเดียว

---

## 2026-12-15 10:54 (Asia/Bangkok)
- **หัวข้อการแก้ไข:** เพิ่มกล่องคำสั่ง `git clone --depth 1` แบบเต็มพร้อมปุ่มคัดลอกใน `#install` และปักหมุดลิงก์ Release เก่าไม่ให้ 404 บน Landing Page (`web_ready_upload/`)
- **วิธีแก้ไข:**
  - เพิ่มการ์ด `git clone --depth 1 https://github.com/camponggogo/pasadhi.git` พร้อมปุ่มคัดลอกใน `#install` ทั้งหน้า [index.html](web_ready_upload/index.html) และ [th/index.html](web_ready_upload/th/index.html)
  - ปรับลิงก์ไฟล์รุ่นเก่า `v0.2.20`–`v0.2.0` จาก `raw/main/web/download/` เป็น `raw/4a599c80e44398c903dd792a59a80544f0475f68/web/download/` เพื่อไม่ให้เกิด 404 หลังถอด `web/` ออกจาก `main`
  - ตรวจสอบ `https://ollama.com/campong/pasadhi-v1` พบสถานะ `HTTP 404 Not Found` (เนื่องจากยังไม่ได้เทรนและ push น้ำหนัก GGUF ขึ้น Ollama Registry) จึงคงคำสั่ง `ollama pull gemma3:270m` + `ollama create pasadhi` + `python -m pasadhi_model.router` ที่ใช้งานได้จริงไว้ก่อนเพื่อป้องกันผู้ใช้ก๊อปคำสั่งแล้วรันไม่ผ่าน
- **วันเวลา:** 2026-12-15 10:54 (Asia/Bangkok)
- **ผลของการแก้ไข:**
  - ตรวจสอบ [index.html](web_ready_upload/index.html) และ [th/index.html](web_ready_upload/th/index.html): `clone=True`, `old_raw=0`, `iframes=0`, `sections=15/15` ทั้ง 2 ภาษา
  - `scan_kev.py` (`KEV 09-02-2026`): `Detected components (0)`
- **ค้าง/ต่อไป:**
  - อัปโหลดไฟล์ล่าสุดจาก `D:\Projects\Pasadhi\web_ready_upload\` ขึ้นโฮสต์ `campong.co.th/projects/pasadhi/`
  - เมื่อเทรนน้ำหนัก `PASADHI-v1-0.25B` GGUF และ `ollama push campong/pasadhi-v1:0.25b` เสร็จแล้ว ค่อยตัดเหลือ `ollama run campong/pasadhi-v1:0.25b` บรรทัดเดียวบนหน้าเว็บ

---

## 2026-12-15 10:51 (Asia/Bangkok)
- **หัวข้อการแก้ไข:** อัปเกรด **Three.js 3D Point Cloud** บนหน้าเว็บ Landing Page ให้ดูระดับ Pro Studio และให้ **Auto-play เล่นวน 6 ขั้นตอนอัตโนมัติทันทีที่เปิดหน้าเว็บ**
- **วิธีแก้ไข:**
  - เขียนใหม่ [matrixflds3d-viz.js](web_ready_upload/matrixflds3d-viz.js) (`30,160 bytes`) ด้วย Three.js (`three@0.170.0` + 2D fallback) แบบหลายเลเยอร์:
    - **Layer A — `6,000` Custom GLSL `ShaderMaterial` Particles:** ทรงกลมเรืองแสงขอบคมพร้อมคลื่นสแกนสีทองวิ่งผ่านแบบเรียลไทม์ (`uScanPos`) และขนาดอนุภาคแยกตามบทบาทโหนด
    - **Layer B — Per-Step 3D Wireframe Lattice:** โครงเส้น 3 มิติเปลี่ยนตามทุกขั้น (ใยประสาน Mesh, วงแหวนคู่ PQC, ระนาบ Ternary 3 ชั้น, ลูกบาศก์ 60³ + แกนกลาง, ราง 2048-bit RSA Mask, เส้นรวมศูนย์ 10x Docker Sync)
    - **Layer C — Holographic Scan Plane & Camera Inertia:** กรอบสแกนสีทองวิ่งกวาดประสานกับ Shader + มุมกล้องซูม/เอียงอัตโนมัติพร้อมแรงเฉื่อยเวลาลากหมุน 3 มิติ
    - **Unconditional Auto-Play (`isPlaying = true`):** เริ่มเล่นและเลื่อนขั้นอัตโนมัติทุก `4.2s` ทันทีเมื่อเปิดหน้าเว็บ (ไม่หยุดค้างตามค่าเริ่มต้น `prefers-reduced-motion`) พร้อมคงปุ่มควบคุม `หยุดชั่วคราว` / `เล่นวน` ให้กดเองได้
  - อัปเดต [landing.css](web_ready_upload/landing.css) (`30,873 bytes`), [index.html](web_ready_upload/index.html) (`70,514 bytes`) และ [th/index.html](web_ready_upload/th/index.html) (`89,019 bytes`) เพิ่มจุดชีพจรสีเขียว `#mf3d-hud-step::before`, ป้ายวัดค่าสด `#mf3d-hud-metric` และ `?v=20261215d` (เก็บไว้ใน `web_ready_upload/` โดยไม่ส่งกลับเข้า GitHub `main`)
- **วันเวลา:** 2026-12-15 10:51 (Asia/Bangkok)
- **ผลของการแก้ไข:**
  - Visual QA บน `http://127.0.0.1:8765/` และ `/th/?fresh=4` ([final_step_104.png](file:///C:/Users/campong/.gemini/antigravity/brain/724021c0-bbbc-46b7-9666-81249e038a3b/browser_evidence/fd454952-a739-4b77-8697-ab0bdfab5d8b/final_step_104.png)): `Three.js WebGL · 6,000 pts`, `0` console/WebGL/shader error, ปุ่มขึ้น **`หยุดชั่วคราว` / `Pause`** ทันที, และระบบเลื่อนขั้นอัตโนมัติจาก `01 / 06` → `02 / 06` (`TLS 1.3 X25519MLKEM768`) โดยไม่ต้องกดปุ่ม
  - GitHub `main` ยังคงขนาดเบาสลิม `27.72 MB` (`commit bed3a425ca258edbbf694f8fca6560bcdba8ec6c`)
  - `scan_kev.py` (`KEV 09-02-2026`): `Detected components (0)`
- **ค้าง/ต่อไป:**
  - อัปโหลด 4 ไฟล์ล่าสุดจาก `D:\Projects\Pasadhi\web_ready_upload\` (`index.html`, `th/index.html`, `landing.css`, `matrixflds3d-viz.js`) + โฟลเดอร์ `assets/` (`pasadhi-keynote-preview.mp4`, `pasadhi-keynote-60fps-poster.jpg`) และ `anatomy/` (`pasadhi-pool.png`, `pasadhi-mesh.png`) ขึ้นโฮสต์ `campong.co.th/projects/pasadhi/`

---

## 2026-12-15 10:46 (Asia/Bangkok)
- **หัวข้อการแก้ไข:** ถอด `web/` (Landing Page และไฟล์ไบนารีสะสม), `output/pitch/`, `output/documents/`, `dist/` และโลโก้ซ้ำซ้อนออกจาก GitHub `main` เพื่อลดขนาด Repository เมื่อคนทั่วไปดาวน์โหลด
- **วิธีแก้ไข:**
  - ใช้ Git Data API อัปเดต `refs/heads/main` แบบ atomic commit (รักษาประวัติแท็ก Release เดิมและซอร์สโค้ดครบถ้วน) โดย:
    - ย้ายภาพหน้าจอ 3 ไฟล์ (`pasadhi-work-v1.1.5-windows.png`, `pasadhi-system-fig.png`, `pasadhi-install-fig.png`) จาก `web/` มาไว้ที่ `docs/assets/` ก่อนตัด `web/` ออก
    - ถอด `web/` (`334` ไฟล์, `~1,758 MB` รวมถึง `web/download/` และไฟล์เว็บ — ยังคงสำเนาชุดพร้อมอัปโหลดไว้ครบในเครื่องที่ [web_ready_upload/](web_ready_upload)), `output/pitch/` (`2` ไฟล์, `10.96 MB`), `output/documents/` (`2` ไฟล์, `0.74 MB`), `dist/` (`23` ไฟล์, `0.13 MB`) และโลโก้ซ้ำ `6` ไฟล์ใน `brand/` (`4.19 MB`)
    - อัปเดต [README.md](https://github.com/camponggogo/pasadhi/blob/main/README.md) (ชี้รูปมาที่ `docs/assets/`, ชี้การดาวน์โหลดไปที่ GitHub Releases, `https://campong.co.th/projects/pasadhi/` และ Zenodo `https://zenodo.org/records/25219440`), อัปเดต `.gitignore` กันคอมมิตซ้ำ และถอด job `download-site:` ที่อ้าง `web/` ออกจาก `.github/workflows/release.yml`
- **วันเวลา:** 2026-12-15 10:46 (Asia/Bangkok)
- **ผลของการแก้ไข:**
  - GitHub `refs/heads/main`: commit `bed3a425ca258edbbf694f8fca6560bcdba8ec6c`
  - **ขนาด `main` HEAD (`Download ZIP` / `git clone --depth 1`):** ลดจาก **`~1,800 MB` เหลือ `27.72 MB` (`300` ไฟล์, ลดลง `~98.5%`, ลบออก `365` ไฟล์ = `1,772.29 MB`)**
  - `README_WEB_REFS = 0`, `WF_HAS_DOWNLOAD_SITE = False`, `WF_HAS_RELEASE = True`, `YAML_VALID = True`
  - `scan_kev.py` (`KEV 09-02-2026`): `Detected components (0)`
- **ค้าง/ต่อไป:**
  - ชุดหน้าเว็บ Landing Page ล่าสุดพร้อมอัปโหลดโฮสต์ `campong.co.th/projects/pasadhi/` อยู่ใน `D:\Projects\Pasadhi\web_ready_upload\` เรียบร้อย
  - *(หมายเหตุ Git History: การดาวน์โหลด ZIP หรือ `git clone --depth 1` เหลือ `27.72 MB` ทันที แต่หากรัน `git clone` แบบเต็มประวัติย้อนหลังยังมีออบเจกต์เก่าอยู่จนกว่าจะสั่งล้างประวัติด้วย `git filter-repo`)*

---

## 2026-12-15 10:41 (Asia/Bangkok)
- **หัวข้อการแก้ไข:** ถอด **`<iframe>` ทั้งหมด (`0` แท็ก)** ออกจาก Landing Page EN/TH เพื่อแก้ปัญหาโฮสต์ `campong.co.th` บล็อกกรอบ (`refused to connect`) ด้วย HTML5 `<video>` ในตัว + ภาพไดอะแกรมตรง
- **วิธีแก้ไข:**
  - สร้างวิดีโอพรีวิวสั้นไร้เสียงระดับเว็บจาก Keynote 60fps: [pasadhi-keynote-preview.mp4](web_ready_upload/assets/pasadhi-keynote-preview.mp4) (`1280×720 @ 30fps`, `12s`, `1,725,632 bytes`) และโปสเตอร์ [pasadhi-keynote-60fps-poster.jpg](web_ready_upload/assets/pasadhi-keynote-60fps-poster.jpg) (`90,576 bytes`)
  - เปลี่ยน `<iframe src="youtube-nocookie.com/embed/IXx-am12oGw">` เป็นการ์ด `<video autoplay muted loop playsinline>` พร้อมปุ่มกดเปิดวิดีโอเต็มบน YouTube (`https://youtu.be/IXx-am12oGw` 14 ภาษา)
  - เปลี่ยน `<iframe src="./anatomy/pasadhi-pool.html?embed=1">` และ `pasadhi-mesh.html?embed=1` ในส่วน `#how` เป็นภาพตรง [pasadhi-pool.png](web_ready_upload/anatomy/pasadhi-pool.png) และ [pasadhi-mesh.png](web_ready_upload/anatomy/pasadhi-mesh.png) พร้อมป้าย `Open interactive diagram ↗` / `เปิดแผนภาพแบบโต้ตอบ ↗` เปิดในแท็บใหม่แทนการฝังกรอบ (และจัดระยะห่างชื่อหัวข้อ `b`/`span`)
  - ปรับ [landing.css](web_ready_upload/landing.css) และเพิ่ม cache-buster `?v=20261215c` ใน [index.html](web_ready_upload/index.html) และ [th/index.html](web_ready_upload/th/index.html) แล้วอัปเดตทั้ง 6 ไฟล์ขึ้น GitHub branch `main` แบบ atomic commit
- **วันเวลา:** 2026-12-15 10:41 (Asia/Bangkok)
- **ผลของการแก้ไข:**
  - Visual QA บน `http://127.0.0.1:8765/` และ `/th/`: **`0` `<iframe>`**, **`0` 404/refused errors**, แสดงผลคลิป HTML5 `<video>` คู่ Three.js 3D Point Cloud และภาพ Pool/Mesh สวยงาม ([final_step_88.png](file:///C:/Users/campong/.gemini/antigravity/brain/724021c0-bbbc-46b7-9666-81249e038a3b/browser_evidence/fd454952-a739-4b77-8697-ab0bdfab5d8b/final_step_88.png))
  - GitHub `refs/heads/main`: commit `4a599c80e44398c903dd792a59a80544f0475f68` (`IFRAMES=0 | HAS_MP4=True | HAS_POOL=True`)
  - `scan_kev.py` (`KEV 09-02-2026`): `Detected components (0)`
- **ค้าง/ต่อไป:**
  - อัปโหลด `6` ไฟล์จาก `D:\Projects\Pasadhi\web_ready_upload\` (`index.html`, `th/index.html`, `landing.css`, `matrixflds3d-viz.js`, `assets/pasadhi-keynote-60fps-poster.jpg`, `assets/pasadhi-keynote-preview.mp4`) ขึ้นโฮสต์ `campong.co.th/projects/pasadhi/` (ส่วน `anatomy/pasadhi-pool.png` และ `pasadhi-mesh.png` มีอยู่แล้วใน `web/anatomy/` บน GitHub หรือคัดลอกจาก `web_ready_upload/anatomy/` ไปพร้อมกันได้เลย)

---

## 2026-12-15 10:36 (Asia/Bangkok)
- **หัวข้อการแก้ไข:** เพิ่ม **Three.js 3D Point Cloud 6 ขั้นตอน**, วิดีโอ **YouTube Keynote 60fps**, ลิงก์ **`https://zenodo.org/records/25219440`**, คำสั่ง **`ollama` เรียก PASADHI** และแก้ **ตารางดาวน์โหลดเป็นพื้นขาว/ม่วงอ่อนอ่านง่ายทุกแถว**
- **วิธีแก้ไข:**
  - สร้าง [matrixflds3d-viz.js](web_ready_upload/matrixflds3d-viz.js) (`19,979 bytes`): โหลด `three@0.170.0` (พร้อม 2D Canvas 3D-projection fallback อัตโนมัติ) วาดพอยต์คลาวด์ `4,096` จุดวน 6 ขั้นตอนต่อเนื่อง (`4.5s`/ขั้น: Mesh → PQC → Ternary → 60³ Cube → Constant-Time RSA Mask → 10x Docker Sync) หมุน 3 มิติได้และเลือกกดแต่ละขั้นได้ทั้งภาษาไทยและอังกฤษ
  - อัปเดต [index.html](web_ready_upload/index.html), [th/index.html](web_ready_upload/th/index.html) และ [landing.css](web_ready_upload/landing.css):
    - วาง Three.js 3D Point Cloud คู่กับวิดีโอ YouTube Keynote 60fps (`IXx-am12oGw`)
    - เพิ่มกล่องคำสั่ง Ollama พร้อมปุ่มคัดลอก (`ollama pull gemma3:270m`, `ollama create pasadhi`, `ollama run pasadhi`, `python -m pasadhi_model.router` และเป้าหมายระยะที่ 2 `ollama run campong/pasadhi-v1:0.25b` พร้อมระบุสถานะจริง `weights: null`)
    - เพิ่มลิงก์ตรง **`https://zenodo.org/records/25219440`** ในการ์ด, Badge, White Papers และ Footer
    - เพิ่มกฎตารางโทนขาว/ม่วงอ่อน (`#ede5fa` header, `#f3ecfc` Latest `v1.1.5`, `#ffffff` / `#faf7ff` สลับแถว, ลิงก์ `#492d7c`) ทั้งใน `landing.css` และ inline `<style>` พร้อม cache-busting `?v=20261215b` แก้ปัญหาแถวสีเข้มจาก `theme.css`
  - เผยแพร่ทั้ง 4 ไฟล์ขึ้น GitHub branch `main` แบบ atomic commit
- **วันเวลา:** 2026-12-15 10:36 (Asia/Bangkok)
- **ผลของการแก้ไข:**
  - Visual QA บน `http://127.0.0.1:8765/` และ `/th/`: `Three.js WebGL · 4,096 pts` ทำงานไม่มี error ([final_step_52.png](file:///C:/Users/campong/.gemini/antigravity/brain/724021c0-bbbc-46b7-9666-81249e038a3b/browser_evidence/fd454952-a739-4b77-8697-ab0bdfab5d8b/final_step_52.png)) และตาราง `#download` ทุกแถวเป็นสีขาว/ม่วงอ่อนอ่านง่าย 100% ([final_step_66.png](file:///C:/Users/campong/.gemini/antigravity/brain/724021c0-bbbc-46b7-9666-81249e038a3b/browser_evidence/fd454952-a739-4b77-8697-ab0bdfab5d8b/final_step_66.png))
  - GitHub `refs/heads/main` อัปเดตสำเร็จที่ commit `b962471f0195e864be93ab07ab4e56363e224ff7` (`ZENODO_URL=True | OLLAMA=True | VIZ=True | LIGHT_TBL=True`, `matrixflds3d-viz.js` = `19,979 bytes`)
  - `scan_kev.py` (`KEV 09-02-2026`): `Detected components (0)`
- **ค้าง/ต่อไป:**
  - อัปโหลด `4` ไฟล์จาก `D:\Projects\Pasadhi\web_ready_upload\` (`index.html`, `th/index.html`, `landing.css`, `matrixflds3d-viz.js`) ขึ้นโฮสต์ `campong.co.th/projects/pasadhi/` เพื่อให้เว็บจริงแสดงผลเวอร์ชันล่าสุด

---

## 2026-12-15 10:29 (Asia/Bangkok)
- **หัวข้อการแก้ไข:** ปรับโฉมหน้าเว็บ Landing Page ภาษาอังกฤษและภาษาไทยให้ทันสมัย (2026 Keynote Studio Light Theme) พร้อมส่วน `MatrixFlds3D`, วิดีโอ Keynote 60fps, เลข Zenodo DOI (`10.5281/zenodo.25219440`), และเอกสาร Governance
- **วิธีแก้ไข:**
  - สร้างชุดไฟล์พร้อมอัปโหลดโฮสต์ใน `D:\Projects\Pasadhi\web_ready_upload\` ([index.html](web_ready_upload/index.html), [th/index.html](web_ready_upload/th/index.html), [landing.css](web_ready_upload/landing.css)) โดยไม่แตะต้อง working tree ของ branch `codex/pitch-website-final`
  - **การปรับดีไซน์ใน [landing.css](web_ready_upload/landing.css):** Sticky frosted-glass header แถวเดียวบนเดสก์ท็อป (`backdrop-filter: blur(18px)`, สูง `52.9 px`), ปุ่มสลับภาษา `.lang-pill` (`ไทย`/`EN`), การ์ด Bento & hover lift โทนสว่าง `#F8F6FC` → `#EDE8F8`, gradient accent บน Hero `<h1>`, แท็ก `<code>` ลาเวนเดอร์อ่อน (#efe8fb) แทนธีมเข้มเดิมจาก `theme.css`, และ `white-space: nowrap` ที่คอลัมน์ตารางดาวน์โหลด
  - **เนื้อหาใหม่ใน `index.html` และ `th/index.html`:** ปรับแถบ `#prototype-status` เป็น Badge กระชับ, เพิ่ม Section `#matrixflds3d` (ฝังวิดีโอ Keynote 60fps `IXx-am12oGw` + การ์ดผลวัดจริง 4 ใบ + ปุ่ม Zenodo DOI `10.5281/zenodo.25219440`, `CITATION.cff`, `PASADHI-AI-Governance-ETDA-PDPA-TH.pdf`), และเพิ่มการ์ด `AI Governance / EU AI Act / 90-Day PoC` ใน `#white-papers`
  - ส่งอัปเดตทั้ง 3 ไฟล์ (`web/index.html`, `web/th/index.html`, `web/landing.css`) ขึ้น GitHub branch `main` แบบ atomic commit
- **วันเวลา:** 2026-12-15 10:29 (Asia/Bangkok)
- **ผลของการแก้ไข:**
  - Visual QA บนเบราว์เซอร์ (`http://127.0.0.1:8765/` และ `/th/` ที่ `1280×900`, [final_step_41.png](file:///C:/Users/campong/.gemini/antigravity/brain/724021c0-bbbc-46b7-9666-81249e038a3b/browser_evidence/fd454952-a739-4b77-8697-ab0bdfab5d8b/final_step_41.png)): Header แสดง 1 แถว (`52.9 px`), โลโก้แสดงครบ, ตัวอักษรและการ์ดไม่มีจุดซ้อนทับ
  - GitHub `refs/heads/main` อัปเดตสำเร็จที่ commit `c092caf3a152640cb55435e7de39bb59ecf28ca0` (`HAS_DOI=True`, `HAS_MF3D=True`)
  - `scan_kev.py` (`KEV 09-02-2026`): `Detected components (0)`
- **ค้าง/ต่อไป:**
  - อัปโหลด 3 ไฟล์จาก `D:\Projects\Pasadhi\web_ready_upload\` (`index.html`, `th/index.html`, `landing.css`) ขึ้นโฮสต์ `campong.co.th/projects/pasadhi/` เพื่อให้หน้าเว็บจริงซิงก์ตรงกับ GitHub `main`
  - ดำเนินการต่อขั้น DIP e-Copyright (หลังผู้ใช้ล็อกอินบัญชีนิติบุคคล) และ Hugging Face Hub

---

## 2026-12-15 09:50 (Asia/Bangkok)
- **หัวข้อการแก้ไข:** เผยแพร่ **Zenodo Record & DOI ถาวร (`10.5281/zenodo.25219440`)** อย่างเป็นทางการ, อัปเดตเลข DOI ลง `CITATION.cff` และ Hugging Face Model Card บน GitHub `main`, และเริ่มขั้นที่ 2 เปิดพอร์ทัล **DIP e-Copyright**
- **วิธีแก้ไข:**
  - เผยแพร่เอกสาร White Paper สาธารณะบน Zenodo (`Open Access / MIT License`) สำเร็จที่ `https://zenodo.org/records/25219440` (Version DOI: `10.5281/zenodo.25219440`, Concept DOI: `10.5281/zenodo.25219439`)
  - เติม `doi: "10.5281/zenodo.25219440"` ลงใน [CITATION.cff](CITATION.cff) และ [docs/registration/huggingface_zenodo/README.md](docs/registration/huggingface_zenodo/README.md) แล้วอัปเดตขึ้น GitHub branch `main` แบบ atomic commit
  - เปิดพอร์ทัลกรมทรัพย์สินทางปัญญา (`https://copyright.ipthailand.go.th`) ด้วย browser subagent เพื่อดำเนินการขั้นที่ 2 (DIP e-Copyright)
- **วันเวลา:** 2026-12-15 09:50 (Asia/Bangkok)
- **ผลของการแก้ไข:**
  - Zenodo Live Record: `https://zenodo.org/records/25219440` (`https://doi.org/10.5281/zenodo.25219440`) พร้อมไฟล์ `PASADHI-v1-0.25B-MatrixFlds3D-White-Paper.pdf` (`1.9 MB`, `Open`)
  - GitHub `refs/heads/main` อัปเดตสำเร็จที่ commit `757e8da35d0b73fa6c379feb5874e7faa73c27f5` (ตรวจสอบ `CITATION.cff` จาก `gh api` ยืนยันมี `doi: "10.5281/zenodo.25219440"` ครบถ้วน)
- **ค้าง/ต่อไป:**
  - ขั้นที่ 2: รอตรวจสอบหน้าเข้าสู่ระบบ **DIP e-Copyright** (`https://copyright.ipthailand.go.th`) เพื่อยื่นคำขอลิขสิทธิ์โปรแกรมคอมพิวเตอร์ + White Paper และขั้นที่ 3 **Hugging Face Hub**

---

## 2026-12-15 09:44 (Asia/Bangkok)
- **หัวข้อการแก้ไข:** เพิ่มรายละเอียดคำอธิบายขั้นตอนการทำงาน (6 ขั้น) และจุดต่างเชิงสถาปัตยกรรมจาก AI ค่ายอื่นใน `zenodo.json` และหน้า Zenodo Draft (`https://zenodo.org/uploads/25219440`)
- **วิธีแก้ไข:**
  - ปรับ `metadata.description` ใน [zenodo.json](docs/registration/huggingface_zenodo/zenodo.json) (`4,568` ตัวอักษร) ครอบคลุมความต่าง 4 ด้าน (3D Base-60 Bit-Packed Cube vs 1D Autoregressive, Hybrid Deterministic-First Routing, Constant-Time Branchmask `105` RSA-2048 keys/cube, PQC `X25519MLKEM768` PC Mesh), ขั้นตอนการทำงาน Step 1–6, และข้อจำกัดที่วัดได้จริง (`Float32` vs `Ternary QAT` บน CJK/Hangul, `4x4` Noisy LWE `0/300`)
  - สั่งอัปเดตช่อง Description บน Zenodo Draft (`10.5281/zenodo.25219440`) และกด **Save draft**
- **วันเวลา:** 2026-12-15 09:44 (Asia/Bangkok)
- **ผลของการแก้ไข:**
  - `ConvertFrom-Json` บน [zenodo.json](docs/registration/huggingface_zenodo/zenodo.json) ผ่านสมบูรณ์ (`desc_len=4568`)
  - อยู่ระหว่างบันทึก Draft บน `https://zenodo.org/uploads/25219440`
- **ค้าง/ต่อไป:**
  - รอผู้ใช้ตรวจสอบหน้า Draft และยืนยัน Publish เพื่อรับ DOI `10.5281/zenodo.25219440` จากนั้นอัปเดต `CITATION.cff` และไปต่อขั้น DIP e-Copyright / Hugging Face Hub

---

## 2026-12-15 09:32 (Asia/Bangkok)
- **หัวข้อการแก้ไข:** สร้างไฟล์ PDF เตรียมยื่น DIP / AI Governance, เผยแพร่ชุดขึ้นทะเบียนสาธารณะขึ้น GitHub `main`, และเริ่มเปิดพอร์ทัลขึ้นทะเบียนขั้นที่ 1 (Zenodo DOI)
- **วิธีแก้ไข:**
  - สร้างไฟล์ PDF พร้อมยื่น 2 รายการด้วย `reportlab` + ฟอนต์ `Tahoma`/`Courier` และตรวจผ่าน PyMuPDF (`fitz`):
    - [PASADHI-DIP-SourceCode-First10-Last10.pdf](docs/registration/dip_thailand/PASADHI-DIP-SourceCode-First10-Last10.pdf) (`20` หน้า = หน้าแรก 10 + หน้าสุดท้าย 10 ตามเกณฑ์ DIP e-Copyright โปรแกรมคอมพิวเตอร์, `128,670 bytes`)
    - [PASADHI-AI-Governance-ETDA-PDPA-TH.pdf](docs/registration/governance_compliance/PASADHI-AI-Governance-ETDA-PDPA-TH.pdf) (`2` หน้า, `83,223 bytes`)
  - เผยแพร่เฉพาะไฟล์ขึ้นทะเบียนสาธารณะ `8` รายการ (`CITATION.cff`, `docs/registration/huggingface_zenodo/*`, `PASADHI_AI_GOVERNANCE_ETDA_PDPA_TH.{md,pdf}`, `EU_AI_ACT_GPAI_SUMMARY_EN.md`) ขึ้น branch `main` ของ `camponggogo/pasadhi` แบบ atomic commit (สงวนโฟลเดอร์ `docs/registration/dip_thailand/` และ `DEPA_DIGITAL_CATALOG_CHECKLIST_TH.md` ไว้เฉพาะภายในเพื่อป้องกันความเสี่ยง Novelty ของอนุสิทธิบัตร)
  - เปิดพอร์ทัล Zenodo DOI (`https://zenodo.org/uploads/new`) ผ่าน browser subagent เพื่อตรวจสอบสถานะการเข้าสู่ระบบและเตรียมกรอกเมตาเดตา
- **วันเวลา:** 2026-12-15 09:32 (Asia/Bangkok)
- **ผลของการแก้ไข:**
  - GitHub `refs/heads/main` อัปเดตสำเร็จที่ commit `195fffa0cc4a1c15dcbc3da07b7bc13d09b013e6` (`https://github.com/camponggogo/pasadhi/blob/main/CITATION.cff`)
  - PDF Verification (`fitz`): `PASADHI-DIP-SourceCode-First10-Last10.pdf` ครบ `20` หน้า, `PASADHI-AI-Governance-ETDA-PDPA-TH.pdf` ครบ `2` หน้าข้อความภาษาไทยสมบูรณ์
  - `scan_kev.py --project D:\Projects\Pasadhi\pasadhi_model --limit 10` (`KEV 09-02-2026`, `1810` records): `Detected components (0)`
- **ค้าง/ต่อไป:**
  - ผู้ใช้ดำเนินการ Login / อัปโหลด `paper/PASADHI-v1-0.25B-MatrixFlds3D-White-Paper.pdf` และกด Publish เพื่อรับเลข DOI บน Zenodo จากนั้นดำเนินการต่อขั้นที่ 2 (`DIP e-Copyright`) และขั้นที่ 3 (`Hugging Face Hub`)

---

## 2026-12-15 09:27 (Asia/Bangkok)
- **หัวข้อการแก้ไข:** จัดทำชุดเอกสารขึ้นทะเบียน AI Model, ทรัพย์สินทางปัญญา (DIP) และมาตรฐานองค์กร/ภาครัฐครบทั้ง 3 มิติสำหรับ `PASADHI` (`PASADHI-v1-0.25B-MatrixFlds3D`, `PASADHI Work`, `PASADHI CLI`)
- **วิธีแก้ไข:**
  - **มิติที่ 1 — Global Model Registry & Academic DOI:** สร้าง [CITATION.cff](CITATION.cff) ที่ root ของ repo และชุดไฟล์ขึ้นทะเบียนฟรีใน `docs/registration/huggingface_zenodo/` ได้แก่ Model Card ([README.md](docs/registration/huggingface_zenodo/README.md)), [config.json](docs/registration/huggingface_zenodo/config.json), [zenodo.json](docs/registration/huggingface_zenodo/zenodo.json) และ [UPLOAD_CHECKLIST.md](docs/registration/huggingface_zenodo/UPLOAD_CHECKLIST.md) (ระบุสถานะจริง `architecture_spec_and_verified_kernels`, `weights: null`, ตัวเลข Benchmark จริงจาก White Paper รวมถึงข้อจำกัด CJK และ LWE `0/300`)
  - **มิติที่ 2 — ทรัพย์สินทางปัญญาในไทย (DIP) ในนาม บจก. นวัตกรรม คำป๋อง จำกัด (`0475562000128`):** สร้าง [DIP_COPYRIGHT_FILING_PACK_TH.md](docs/registration/dip_thailand/DIP_COPYRIGHT_FILING_PACK_TH.md) (คำขอ e-Copyright โปรแกรมคอมพิวเตอร์ + White Paper), [DIP_TRADEMARK_FILING_PACK_TH.md](docs/registration/dip_thailand/DIP_TRADEMARK_FILING_PACK_TH.md) (คำขอเครื่องหมายการค้า `PASADHI` / `ปัสสัทธิ` + โลโก้ จำพวก 9 และ 42) และ [DIP_PETTY_PATENT_BRIEF_TH.md](docs/registration/dip_thailand/DIP_PETTY_PATENT_BRIEF_TH.md) (ร่างสาระการประดิษฐ์อนุสิทธิบัตร พร้อมคำเตือน Novelty ก่อนเปิดเผยโค้ดใหม่)
  - **มิติที่ 3 — องค์กร ภาครัฐ และสากล:** สร้าง [PASADHI_AI_GOVERNANCE_ETDA_PDPA_TH.md](docs/registration/governance_compliance/PASADHI_AI_GOVERNANCE_ETDA_PDPA_TH.md), [DEPA_DIGITAL_CATALOG_CHECKLIST_TH.md](docs/registration/governance_compliance/DEPA_DIGITAL_CATALOG_CHECKLIST_TH.md) (เชื่อมกับ `docs/Grants-2570/`), [EU_AI_ACT_GPAI_SUMMARY_EN.md](docs/registration/governance_compliance/EU_AI_ACT_GPAI_SUMMARY_EN.md) (Article 53 GPAI + ISO/IEC 42001 Readiness) และหน้าศูนย์รวม [docs/registration/README.md](docs/registration/README.md)
- **วันเวลา:** 2026-12-15 09:27 (Asia/Bangkok)
- **ผลของการแก้ไข:**
  - สร้างครบ 12 ไฟล์สำเร็จ; `ConvertFrom-Json` ผ่าน 100% บน `config.json` และ `zenodo.json`
  - ตรวจ Pattern ความลับ/Credential (`Select-String`): พบ `0` รายการ
  - `scan_kev.py --project D:\Projects\Pasadhi\pasadhi_model --limit 10` (`KEV 2026-09-02`, `1810` records): `Detected components (0)`
- **ค้าง/ต่อไป:**
  - ยื่นขอ **DOI ฟรีบน Zenodo** และอัปโหลด Model Card ขึ้น **Hugging Face Hub** ตาม [UPLOAD_CHECKLIST.md](docs/registration/huggingface_zenodo/UPLOAD_CHECKLIST.md)
  - ยื่น **DIP e-Copyright (ฟรี)** ที่ `copyright.ipthailand.go.th` และตรวจค้นคำเหมือน/คล้ายเครื่องหมาย `PASADHI` บน `search.ipthailand.go.th` ก่อนยื่น ก.01 + ส่งขึ้น **บัญชีบริการดิจิทัล depa**

---

## 2026-12-15 09:13 (Asia/Bangkok)
- **หัวข้อการแก้ไข:** เริ่มดำเนินแผนเพิ่มยอด GitHub & Download แบบฟรีออร์แกนิกสำหรับ `camponggogo/pasadhi` และตั้งเวลา Automation รายงานผลทุกวันจันทร์ 05:30 น.
- **วิธีแก้ไข:**
  - ปรับ SEO บน GitHub Repository (`camponggogo/pasadhi`) ด้วย `gh repo edit` เพิ่ม 5 Topics (`open-source`, `ai-agent`, `llm`, `pqc`, `self-hosted`) จนครบ 20/20 แท็ก
  - จัดทำชุดไฟล์ติดตามและเผยแพร่แบบฟรีภายใต้ `docs/growth/`:
    - [metrics_history.csv](docs/growth/metrics_history.csv) (บันทึกค่า Baseline ณ `2026-12-15`)
    - [GROWTH_PLAN_TRACKER.md](docs/growth/GROWTH_PLAN_TRACKER.md) (แผน 3 เฟส: Repo Conversion, Package Managers/HF/Awesome Lists, Launch Window)
    - [LAUNCH_POSTS_KIT.md](docs/growth/LAUNCH_POSTS_KIT.md) (ชุดโพสต์พร้อมลงสำหรับ Reddit, Show HN, Product Hunt, Dev.to, X/LinkedIn และชุมชนไทย)
    - [reports/2026-12-15.md](docs/growth/reports/2026-12-15.md) และ [weekly_report_latest.md](docs/growth/weekly_report_latest.md)
  - ตั้งค่า Scheduled Automation ชื่อ **`PASADHI Weekly GitHub & Download Growth`** (`CRON_TZ=Asia/Bangkok 30 5 * * 1` — ทุกวันจันทร์ 05:30 น.) เพื่อดึงสถิติ GitHub อัปเดต CSV/รายงาน เตรียม Gmail draft และสรุปผลในแชตอัตโนมัติ
- **วันเวลา:** 2026-12-15 09:13 (Asia/Bangkok)
- **ผลของการแก้ไข:**
  - `gh api repos/camponggogo/pasadhi --jq '.topics | length'` ได้ `20` แท็กครบตามเพดาน GitHub
  - ค่า Baseline ณ `2026-12-15`: `2 Stars`, `0 Forks`, `135 Views / 13 Uniques (14d)`, `973 Clones / 276 Uniques (14d)`, Release ล่าสุด `v1.1.5` (`13 downloads`), ยอดดาวน์โหลดสะสม 9 Releases = `110 downloads`
- **ค้าง/ต่อไป:**
  - ผู้ใช้กดเปิดใช้งาน **`PASADHI Weekly GitHub & Download Growth`** ในหน้า Automations Dashboard และเลือกทดสอบรันสิทธิ์ (ถ้าต้องการ)
  - ทยอยอัปโหลด Social Preview Image + Demo GIF บน `README.md` และปล่อยโพสต์เปิดตัวตาม [LAUNCH_POSTS_KIT.md](docs/growth/LAUNCH_POSTS_KIT.md)

---

## 2026-12-14 10:57 (Asia/Bangkok)
- **หัวข้อการแก้ไข:** อัปโหลดวิดีโอ **Keynote 60fps (เสียงหลักภาษาอังกฤษ Primary)** ขึ้นช่อง YouTube `@pasadhidestributedcomputelocal` (`UCu-z1s3crsemaSJR7YzSgZQ`) ในสถานะ **Unlisted** พร้อมเตรียมแถวซับไตเติลทั้ง 14 ภาษา
- **วิธีแก้ไข:**
  - สร้างไฟล์ [PASADHI_Keynote60_EN_Primary_YT.mp4](Media/matrixflds3d_video/keynote_60fps_multilang/PASADHI_Keynote60_EN_Primary_YT.mp4) (`1920x1080 @ 60fps`, `60.000s`, `36,617,497 bytes` / `34.92 MiB`, เสียงหลัก `PASADHI_Keynote60_en.m4a`)
  - ดำเนินการผ่านหน้า YouTube Studio บน `https://studio.youtube.com/video/IXx-am12oGw/translations` (หลังผู้ใช้ช่วยเลือกไฟล์ต้นฉบับข้ามข้อจำกัด `setInputFiles` ของ sandbox บนหน้า authenticated):
    - ตั้ง **Title**, **Description + Chapters** (`00:00–00:50`, ใช้ `≤ 1.44 ms` ตามข้อกำหนดฟิลด์ YouTube Studio), **Audience = Not made for kids**, **Video language = English** และบันทึกสถานะ **Unlisted** (`https://youtu.be/IXx-am12oGw`)
    - เพิ่มรายชื่อภาษาครบ 14 ภาษาบนหน้า Subtitles / Translations (`English (video language)` + 13 ภาษาเพิ่มเติม: `Arabic, Bangla, Chinese (Simplified), French, Hindi, Japanese, Korean, Portuguese, Russian, Serbian, Spanish, Thai, Urdu`)
- **วันเวลา:** 2026-12-14 10:57 (Asia/Bangkok)
- **ผลของการแก้ไข:**
  - `ffprobe` (`PASADHI_Keynote60_EN_Primary_YT.mp4`): `1920x1080`, `60/1 fps`, `60.000000s`, `h264` + `aac`, ขนาด `36,617,497 bytes`
  - ตรวจหลักฐานภาพหน้าจอ [final_step_141.png](file:///C:/Users/campong/.gemini/antigravity/brain/724021c0-bbbc-46b7-9666-81249e038a3b/browser_evidence/f975579d-afc5-49a8-bb27-b584bc1a2be1/final_step_141.png) และ `BROWSER_HOST_FACTS` (`visited_origins: https://studio.youtube.com`) ยืนยันวิดีโอ `IXx-am12oGw` พร้อมหน้า Subtitles 14 ภาษาเรียบร้อย
  - `pytest -q pasadhi_model/test_matrix_flds_3d.py`: `6 passed in 5.87s`; `scan_kev.py --project pasadhi_model`: `Detected components (0)`
- **ค้าง/ต่อไป:**
  - ช่อง `@pasadhidestributedcomputelocal` ยังแสดงเฉพาะคอลัมน์ `Subtitles` และ `Title & description` บน YouTube Studio (ยังไม่มีคอลัมน์ `Audio` / Multi-Language Audio จาก YouTube) และระบบ sandbox บล็อก `setInputFiles` บน `studio.youtube.com` จึงเหลือแนบไฟล์ `.srt` จาก [subtitles_keynote60/](Media/matrixflds3d_video/keynote_60fps_multilang/subtitles_keynote60) (และไฟล์ `.m4a` จาก [audio_tracks_keynote60/](Media/matrixflds3d_video/keynote_60fps_multilang/audio_tracks_keynote60) เมื่อช่องเปิดสิทธิ์ Multi-Language Audio)

---

## 2026-12-13 22:56 (Asia/Bangkok)
- **หัวข้อการแก้ไข:** ปรับระดับเสียงพากย์และดนตรีประกอบทั้งหมดของวิดีโอ [PASADHI-v1-MatrixFlds3D-Keynote60fps-YouTube-MultiAudio.mp4](Media/matrixflds3d_video/keynote_60fps_multilang/PASADHI-v1-MatrixFlds3D-Keynote60fps-YouTube-MultiAudio.mp4) ให้เป็นโทน **นุ่มนวล สม่ำเสมอเท่ากันทั้งคลิป** ครบทั้ง 14 ภาษา (ยกเลิกโทนเน้น/เร่งความตื่นเต้นช่วงที่ 3 และ 5 ที่เคยฟังดูขัดกัน)
- **วิธีแก้ไข:**
  - สังเคราะห์เสียงภาษาไทยช่วงที่ 3 และ 5 (`tts_src/th/act03.wav`, `act05.wav`) ใหม่ในโทนสุภาพ นุ่มนวล คงที่ผ่าน `gemini-2.5-flash-native-audio-latest` (`Sulafat`) พร้อมปรับบทพูดให้กระชับเป็นธรรมชาติ และตัดเฉพาะช่องเงียบที่ยาวเกิน `0.11s` คงลมหายใจธรรมชาติ (`12.08s` และ `10.44s`) โดยไม่แตะต้องช่วงที่ `1, 2, 4, 6` และภาพวิดีโอ 60fps เดิม (`pasadhi_matrixflds3d_keynote_60fps_visual.mp4`)
  - อัปเดต [pasadhi_model/build_keynote_60fps_bundle.py](pasadhi_model/build_keynote_60fps_bundle.py):
    - ปรับ `ACT_MOODS` เป็นโทน `soft`/`warm_close` ทั้งหมด, ถอดป้าย `[ไฮไลต์]` ในซับไทย, เปลี่ยน `!` เป็น `.` และใช้โปรโซดีนุ่มสม่ำเสมอ (`-2%` / `-1Hz`) สำหรับอีก 13 ภาษา
    - ปรับ `synthesize_studio_score` ให้ใช้คอร์ด studio pad ต่อเนื่องสม่ำเสมอตลอด `0..56.5s` พร้อมประกายเสียงเบาคงที่ (`0.018`) โดยเอา arpeggio/bass pulse ที่เร่งอารมณ์ช่วง 3 และ 5 ออก
    - เพิ่ม `loudnorm=I=-16:TP=-2.0:LRA=7` ต่อคลิปย่อยใน `fit_act_audio` และปรับ EQ โทนอุ่นคงที่ทุกช่วง ก่อนมิกซ์กับดนตรี (`volume=0.65`) ที่ `-14 LUFS` แล้ว re-mux ลง `.mp4` (`137,822,562 bytes`) และ `.mkv`
- **วันเวลา:** 2026-12-13 22:56 (Asia/Bangkok)
- **ผลของการแก้ไข:**
  - `ffmpeg volumedetect` รายช่วงของเสียงไทย (`tts_fit/th/act01..06.wav`): `mean_volume` อยู่ที่ `-18.6, -18.5, -18.4, -18.4, -18.2, -18.8 dB` (ต่างกันไม่เกิน `0.6 dB`, `max_volume = -5.0 dB` เท่ากันทุกช่วง)
  - ฟังตรวจสอบแทร็กเต็ม [PASADHI_Keynote60_th.m4a](Media/matrixflds3d_video/keynote_60fps_multilang/audio_tracks_keynote60/PASADHI_Keynote60_th.m4a) และ [PASADHI_Keynote60_en.m4a](Media/matrixflds3d_video/keynote_60fps_multilang/audio_tracks_keynote60/PASADHI_Keynote60_en.m4a) แล้ว: เสียงนุ่มละมุน สม่ำเสมอ ลื่นไหลตั้งแต่ต้นจนจบ และช่วงท้าย `-ss 58.35` ได้ `-91.0 dB`
  - `ffprobe`: `1920x1080`, `60/1 fps`, `60.000000s`, ครบ `29` streams ทั้ง `.mp4` และ `.mkv`
  - `pytest -q pasadhi_model/test_matrix_flds_3d.py`: `6 passed in 2.12s`; `scan_kev.py --project pasadhi_model`: `Detected components (0)`
- **ค้าง/ต่อไป:**
  - เตรียมจัดสรรและตรวจสอบสิทธิ์ชุดข้อมูลฝึก `PASADHI-v1-0.25B` (~5B tokens) ก่อนเริ่ม pretraining ตาม [pasadhi_model/ROADMAP_v1-0.25B.th.md](pasadhi_model/ROADMAP_v1-0.25B.th.md)

---

## 2026-12-13 21:54 (Asia/Bangkok)
- **หัวข้อการแก้ไข:** สร้างวิดีโอเวอร์ชันใหม่ **Apple-Keynote meets Scientific Studio 1080p @ 60fps (`60.00 วินาที`)** [PASADHI-v1-MatrixFlds3D-Keynote60fps-YouTube-MultiAudio.mp4](Media/matrixflds3d_video/keynote_60fps_multilang/PASADHI-v1-MatrixFlds3D-Keynote60fps-YouTube-MultiAudio.mp4) อธิบายขั้นตอนการทำงาน, กลไกภายใน `MatrixFlds3D`, และการประสานงานแบบกระจายศูนย์ระหว่าง `PASADHI-Work v1.2.1` กับ `PASADHI-CLI` พร้อมเสียงบรรยายไล่อารมณ์ (นุ่มละมุน -> ตื่นเต้นช่วงไฮไลต์) และซับไตเติล 14 ภาษา
- **วิธีแก้ไข:**
  - [pasadhi_model/build_keynote_60fps_bundle.py](pasadhi_model/build_keynote_60fps_bundle.py):
    - สร้างเวทีสตูดิโอ `#F4F1FA` พร้อมโทน Deep Violet (`#3B2269`), Teal (`#0D9488`) และ Metallic Gold (`#D4AF37`) โดยนำเข้าคลิป 3D Studio 6 ช่วงมาทำ optical-flow interpolation เป็น `60fps` (`minterpolate=fps=60:mi_mode=mci`) ผสานกับกล้อง Orbital 3D 60fps, Shallow-DOF bokeh, ภาพหน้าจอจริงของ [PASADHI-Work v1.2.1](Media/app_v1.2.1_snapshots/) แบบ 3D perspective glass cards, เทอร์มินัล [PASADHI-CLI](work_cli_launcher.py), กราฟสายส่งข้อมูลแบบ Bézier และตัวอักษรโฮโลแกรมเรืองแสงแบบ Half-Res Gaussian Bloom ครบทั้ง `3,600` เฟรม (`60.00s`)
    - จัดลำดับเนื้อหาละเอียด 6 ขั้นตอนใน 1 นาที: (1) Hardware Probe & Role Selection (`roles.decide`), (2) ภายในโมเดล `60³` Base-60 (`216,000` bits, `178.7 MiB`, `105` RSA-2048 keys), (3) **ไฮไลต์ 1:** `branchmask` constant-time `POPCNT` `0.486 ms`, (4) `PASADHI-Work` Share Sliders + `PASADHI-CLI` + เราเตอร์ 14 ภาษา (`< 1.44 ms`), (5) **ไฮไลต์ 2:** `Coordinator` กระจายงานผ่าน `X25519MLKEM768` / `ML-DSA-65` PQC สู่คลัสเตอร์และ `100` Docker Workers (`300` runs, `0.00` drift), (6) สรุปภาพรวมและปิดท้ายอย่างนุ่มนวล (`58.35s–60.00s` เงียบ `-91.0 dB`)
    - แต่งดนตรีประกอบสตูดิโอ 48kHz (`keynote_studio_score.wav`) ที่เร่งจังหวะและอารมณ์ในช่วงไฮไลต์ (ช่วงที่ 3 และ 5), สังเคราะห์เสียงไทย `Sulafat` แบบไล่อารมณ์ (`gemini-2.5-flash-tts` + `gemini-2.5-flash-native-audio-latest`) พร้อมอีก 13 ภาษาผ่าน `edge-tts` (`-2%/-1Hz` ช่วงนุ่มนวล, `+4%/+3Hz` ช่วงไฮไลต์; แก้ไข mixed-script fallback ของ `bn`/`ur`/`ru` แล้ว)
- **วันเวลา:** 2026-12-13 21:54 (Asia/Bangkok)
- **ผลของการแก้ไข:**
  - `ffprobe`: [PASADHI-v1-MatrixFlds3D-Keynote60fps-YouTube-MultiAudio.mp4](Media/matrixflds3d_video/keynote_60fps_multilang/PASADHI-v1-MatrixFlds3D-Keynote60fps-YouTube-MultiAudio.mp4) (`137,777,762 bytes`) และ `.mkv` มีความละเอียด `1920x1080`, **`60/1 fps`**, ความยาว **`60.000000s`**, ครบ `29` streams (`1` video + `14` audio + `14` subtitles)
  - ตรวจสอบภาพทั้ง 6 ช่วง (`f_4s.png`, `f_14s.png`, `f_25s.png`, `f_35s.png`, `f_45s.png`, `f_55s.png`) ด้วย `read_file` และฟังแทร็กเสียง [th.m4a](Media/matrixflds3d_video/keynote_60fps_multilang/audio_tracks_keynote60/PASADHI_Keynote60_th.m4a), [en.m4a](Media/matrixflds3d_video/keynote_60fps_multilang/audio_tracks_keynote60/PASADHI_Keynote60_en.m4a) และ `ru/act03.mp3` แล้ว คมชัด ไม่มีสัญลักษณ์ค้าง และช่วงท้าย `-ss 58.35` ได้ `-91.0 dB`
  - `pytest -q pasadhi_model/test_matrix_flds_3d.py`: `6 passed in 2.74s`; `scan_kev.py --project pasadhi_model`: `Detected components (0)`
- **ค้าง/ต่อไป:**
  - เตรียมจัดสรรและตรวจสอบสิทธิ์ชุดข้อมูลฝึก `PASADHI-v1-0.25B` (~5B tokens) ก่อนเริ่ม pretraining ตาม [pasadhi_model/ROADMAP_v1-0.25B.th.md](pasadhi_model/ROADMAP_v1-0.25B.th.md)

---

## 2026-12-13 20:41 (Asia/Bangkok)
- **หัวข้อการแก้ไข:** เปลี่ยนเสียงพากย์ภาษาไทย (`th` / `tha`) ของวิดีโอมาสเตอร์ [PASADHI-v1-MatrixFlds3D-FlowMaster-YouTube-MultiAudio.mp4](Media/matrixflds3d_video/youtube_multilang/PASADHI-v1-MatrixFlds3D-FlowMaster-YouTube-MultiAudio.mp4) ให้เป็นเสียงมนุษย์ที่นุ่มนวลและจังหวะลื่นไหลขึ้น (`gemini-2.5-flash-preview-tts` เสียง `Sulafat`)
- **วิธีแก้ไข:**
  - แก้ปัญหาความยาวบทพูดภาษาไทยเดิม (`th-TH-NiwatNeural`) ที่เคยเกินช่วงเวลา (`1.43x–2.06x` ในช่วง `ch01, ch02, ch03, ch07`) จนถูกเร่งความเร็วและห้วน รวมถึงตรวจพบและแก้ไขการอ่านตัวเลข `216,000` เป็น 2.16M โดยปรับสคริปต์พูดให้กระชับเป็นธรรมชาติ (เช่น `"สองแสนหนึ่งหมื่นหกพันบิต..."`) คู่กับสคริปต์ซับไตเติลเชิงเทคนิคผ่าน `subtitle_chapters` ใน [pasadhi_model/build_seamless_flow_master.py](pasadhi_model/build_seamless_flow_master.py)
  - สังเคราะห์แทร็กเสียงภาษาไทยใหม่ทั้ง 7 ช่วงผ่าน `gemini-2.5-flash-preview-tts` เสียง `Sulafat` (`tts_mp3/th/ch01.wav`–`ch07.wav`) แล้วปรับ EQ โทนอุ่น (`highpass=80Hz`, `220Hz +1.6dB`, `3200Hz +0.8dB`, `lowpass=11500Hz`) + `afade` ลดเสียงคลิกรอยต่อ + มิกซ์ `-14 LUFS` เป็น [PASADHI_FlowMaster_th.m4a](Media/matrixflds3d_video/youtube_multilang/audio_tracks_flow_master/PASADHI_FlowMaster_th.m4a) และอัปเดตซับ [PASADHI_FlowMaster.th.srt](Media/matrixflds3d_video/youtube_multilang/subtitles_flow_master/PASADHI_FlowMaster.th.srt) / `.vtt` และ [flow_master_manifest.json](Media/matrixflds3d_video/youtube_multilang/flow_master_manifest.json) โดยคงแทร็กอีก 13 ภาษาเดิมครบถ้วน
  - Re-mux รวมลง [PASADHI-v1-MatrixFlds3D-FlowMaster-YouTube-MultiAudio.mp4](Media/matrixflds3d_video/youtube_multilang/PASADHI-v1-MatrixFlds3D-FlowMaster-YouTube-MultiAudio.mp4) (`110,785,397 bytes`) และ `.mkv` (`110,727,618 bytes`)
- **วันเวลา:** 2026-12-13 20:41 (Asia/Bangkok)
- **ผลของการแก้ไข:**
  - ความยาวจริงของเสียงพากย์ไทย 7 ช่วงหลังจัดจังหวะ: `[7.28, 7.02, 7.08, 13.73, 10.85, 11.72, 5.01]` วินาที (ช่วง `ch01, ch02, ch05` ไม่มีการเร่งความเร็วเลย `1.000x`, `ch06` `1.007x`, `ch03/ch04/ch07` ปรับเพียง `1.05x–1.09x`)
  - ฟังตรวจสอบแทร็กผสม [PASADHI_FlowMaster_th.m4a](Media/matrixflds3d_video/youtube_multilang/audio_tracks_flow_master/PASADHI_FlowMaster_th.m4a) ทั้งไฟล์ด้วย `read_file` แล้ว เสียงนุ่มนวล เป็นธรรมชาติ จังหวะเว้นวรรคไหลลื่น ไม่ทับซ้อนข้ามช่วง
  - `ffprobe`: `MP4` และ `MKV` มีครบ `29` streams (`1` video H.264 + `14` audio `tha..srp` + `14` subtitle `tha..srp`), ความยาว `68.233333s`; `ffmpeg volumedetect` (`-ss 65.3`) ได้ `mean_volume: -91.0 dB` / `max_volume: -91.0 dB` (ช่วงเงียบปิดคลิป +3.0s ครบถ้วน)
  - `pytest -q pasadhi_model/test_matrix_flds_3d.py`: `6 passed in 2.70s`; `scan_kev.py --project pasadhi_model`: `Detected components (0)` (ไม่พบช่องโหว่)
- **ค้าง/ต่อไป:**
  - เตรียมจัดสรรและตรวจสอบสิทธิ์ชุดข้อมูลฝึก `PASADHI-v1-0.25B` (~5B tokens) ก่อนเริ่ม pretraining ตาม [pasadhi_model/ROADMAP_v1-0.25B.th.md](pasadhi_model/ROADMAP_v1-0.25B.th.md)

---

## 2026-12-13 19:12 (Asia/Bangkok)
- **หัวข้อการแก้ไข:** ต่อช่วงเงียบท้ายคลิป +3.0 วินาทีให้ `pasadhi_matrixflds3d_full_33s.mp4`, ผสานคลิป 1080p จาก `Media/Google Flow Gen` (10 คลิป + แผนผังสถาปัตยกรรม 1 ภาพ) เข้าเป็นมาสเตอร์ไร้รอยต่อ `pasadhi_matrixflds3d_flow_master.mp4` (`68.23s`) พร้อมเสียงบรรยาย Neural และซับไตเติลที่สอดคล้องทั้งเรื่อง **14 ภาษา** และสำรวจ Dataset มาตรฐานสำหรับ Pretraining `PASADHI-v1-0.25B`
- **วิธีแก้ไข:**
  - [pasadhi_model/build_seamless_flow_master.py](pasadhi_model/build_seamless_flow_master.py):
    - สร้าง [Media/matrixflds3d_video/pasadhi_matrixflds3d_full_33s.mp4](Media/matrixflds3d_video/pasadhi_matrixflds3d_full_33s.mp4) (`33.00s` พร้อม +3.0 วินาทีท้ายเงียบสนิทแก้ปัญหาเสียง/ภาพจบห้วน)
    - จัดลำดับและเชื่อมคลิปแผนภาพ 3D + คลิป `Google Flow Gen` ทั้ง 10 ไฟล์ + ภาพ `Architectural_diagram_showing_AI…_0216a75c.jpg` ผ่าน `xfade`/`acrossfade` แบบแบ่ง 3 กลุ่มย่อย + ท้ายคลิปเงียบ +3.0 วินาที เป็น [Media/matrixflds3d_video/pasadhi_matrixflds3d_flow_master.mp4](Media/matrixflds3d_video/pasadhi_matrixflds3d_flow_master.mp4) (`68.23s`, 1920x1080 @ 30fps)
    - สังเคราะห์คำบรรยาย Neural ต่อเนื่อง 7 บทที่สอดคล้องตรงตามภาพแต่ละช่วงครบ 14 ภาษา (`th, en, zh-Hans, ja, ko, hi, es, fr, ar, bn, ru, pt, ur, sr` ผ่าน `edge-tts`) พร้อมซับ `.srt`/`.vtt` (`subtitles_flow_master/`) และไฟล์เสียงแยก (`audio_tracks_flow_master/`) แล้ว mux รวมลง [PASADHI-v1-MatrixFlds3D-FlowMaster-YouTube-MultiAudio.mp4](Media/matrixflds3d_video/youtube_multilang/PASADHI-v1-MatrixFlds3D-FlowMaster-YouTube-MultiAudio.mp4) และ `.mkv`
- **วันเวลา:** 2026-12-13 19:12 (Asia/Bangkok)
- **ผลของการแก้ไข:**
  - `ffprobe` ยืนยัน 29 streams (`1` video H.264 1080p + `14` AAC audio streams `tha..srp` + `14` `mov_text` caption streams, `68.233333s`, `110,800,015 bytes`)
  - `ffmpeg volumedetect`: ช่วงท้าย +3.0s ของทั้ง `pasadhi_matrixflds3d_full_33s.mp4` (`-ss 30.0`) และ `FlowMaster` (`-ss 65.3`) ได้ค่า `-91.0 dB` (เงียบสนิท) พร้อมตรวจเฟรมจริง (`fm_10s.png`, `fm_33s.png`, `fm_66s.png`) แล้ว
  - `pytest -q pasadhi_model/test_matrix_flds_3d.py`: `6 passed in 4.74s`; `scan_kev.py` (+ `edge-tts`): `Matches found: 0`
- **ค้าง/ต่อไป:**
  - เตรียมจัดสรรและตรวจสอบสิทธิ์ชุดข้อมูลฝึก `PASADHI-v1-0.25B` (~5B tokens จาก FineWeb-2 `tha_Thai`, SEA-PILE-v2, OpenWebMath, NuminaMath-CoT, OpenMathInstruct-2, The Stack v2, OpenCodeInstruct) ก่อนเริ่ม pretraining ตาม [pasadhi_model/ROADMAP_v1-0.25B.th.md](pasadhi_model/ROADMAP_v1-0.25B.th.md)

---

## 2026-12-13 18:36 (Asia/Bangkok)
- **หัวข้อการแก้ไข:** อัปเดต [README.md](https://github.com/camponggogo/pasadhi/blob/main/README.md), Web Landing Page EN/TH, และ push เผยแพร่ **MatrixFlds3D White Paper + โค้ด/ผลทดสอบ `pasadhi_model/` + ตารางโทนสว่าง `web/landing.css`** ขึ้น `origin/main` ผ่าน `/full-push-github`
- **วิธีแก้ไข:**
  - ดำเนินการบน clean `origin/main` checkout (`D:\Projects\MetaGlobalAI\tmp\pasadhi-icon-hotfix` commit `000a4c9`) โดยนำเข้างานวิจัย [PASADHI-v1-0.25B-MatrixFlds3D-White-Paper.pdf](paper/PASADHI-v1-0.25B-MatrixFlds3D-White-Paper.pdf), `.md`, ภาพประกอบ `fig01`–`fig05` และซอร์ส/ผลทดสอบ [pasadhi_model/](pasadhi_model/) พร้อมอัปเดต `README.md`, `web/index.html`, `web/th/index.html`, `.gitattributes` (`*.pdf binary`, `*.png binary`) และ `web/landing.css` (ตารางโทนสว่าง)
  - คง `v1.1.5` เป็น Stable GitHub Release ล่าสุดพร้อมสแนปชอต `1024 × 780` จริงและลิงก์ดาวน์โหลดที่ยืนยันครบ โดยระบุสถานะ `weights: null, installable: false` สำหรับแทร็ก `PASADHI-v1-0.25B-MatrixFlds3D` อย่างตรงไปตรงมา
- **วันเวลา:** 2026-12-13 18:36 (Asia/Bangkok)
- **ผลของการแก้ไข:**
  - Push ขึ้น `origin/main` สำเร็จที่ commit [`000a4c9`](https://github.com/camponggogo/pasadhi/commit/000a4c9) (`38 files changed`, ข้าม `tmp/`, ไร้ไฟล์ความลับ)
  - ตรวจสอบหลังแก้ไข: `pytest -q pasadhi_model/test_matrix_flds_3d.py` (`6 passed in 1.74s`), `scan_kev.py` (`Matches found: 0`), Secret scan (`0` hits), Chrome UI (`1280x900` & `390x844`, overflow `0`) และ URL หลักบน GitHub ตอบ `HTTP 200` ครบทุกไฟล์
- **ค้าง/ต่อไป:**
  - รุ่น `PASADHI-v1-0.25B-MatrixFlds3D` ยังไม่ train LLM weights (`weights: null`)

---

## 2026-12-13 18:19 (Asia/Bangkok)
- **หัวข้อการแก้ไข:** ถ่ายภาพหน้าจอจริงของแอปพลิเคชัน **PASADHI Work v1.2.1** ครบทั้ง 6 หน้าจอ และจัดทำ Master Prompt อธิบายหลักการทำงานของ PASADHI 1.2.1
- **วิธีแก้ไข:**
  - [pasadhi_model/capture_app_v121_snapshots.py](pasadhi_model/capture_app_v121_snapshots.py): เปิดเซิร์ฟเวอร์จริง `pasadhi.app.work_gui.WorkServer` (`DESKTOP_VERSION = '1.2.1'`) ในโฟลเดอร์ชั่วคราวแบบแยกตัว แล้วใช้ Chrome headless + CDP (`websockets`) กดสลับหน้าจอครบทุกแท็บ (`chat`, `media`, `workers`, `automation`, `updates`, `settings`) บันทึกเป็นภาพ PNG 1440x920 และประกอบภาพรวม 2x3 [Media/app_v1.2.1_snapshots/app_v1_2_1_overview.png](Media/app_v1.2.1_snapshots/app_v1_2_1_overview.png)
- **วันเวลา:** 2026-12-13 18:19 (Asia/Bangkok)
- **ผลของการแก้ไข:**
  - ตรวจภาพจริงทั้ง 6 หน้าจอและภาพรวมด้วย `read_file` แล้ว ยืนยันตรารุ่น `v1.2.1`, ข้อมูลสเปกเครื่องจริง (i7-8550U, 15.9 GiB, AMD 2 GiB, `pasadhi-share.vhdx`) และทุกเมนูแสดงผลครบถ้วน (หมายเหตุ: หน้า Settings `snap06` พบป้าย `โหลดรายการใหม่` / `Install` ในกรอบซ้ายเกยขอบขวาเล็กน้อยใน UI เดิมของ v1.2.1)
  - `pytest -q pasadhi_model/test_matrix_flds_3d.py`: `6 passed in 2.70s`; `scan_kev.py --project pasadhi_model --query websockets`: `0` matches
- **ค้าง/ต่อไป:**
  - รุ่น `PASADHI-v1-0.25B-MatrixFlds3D` ยังไม่ train LLM weights (`weights: null`, `installable: false`)
  - ใน repo `pasadhi-icon-hotfix` ยังมี `web/landing.css` (ตารางโทนสว่าง) รอตรวจสอบภาพหน้าจอ/push หากต้องการเผยแพร่ขึ้น `main`

---

## 2026-12-13 18:13 (Asia/Bangkok)
- **หัวข้อการแก้ไข:** สร้างชุดวิดีโอ 3D Visualize 1080p พร้อมภาพ Snapshot อธิบายหลักการทำงาน `model-v1` ลง White Paper 5 หน้า และจัดทำวิดีโอ + ซับไตเติล YouTube **14 ภาษา (Multi-Language Audio & Subtitles)**
- **วิธีแก้ไข:**
  - [pasadhi_model/render_3d_visualize_1080p.py](pasadhi_model/render_3d_visualize_1080p.py): พัฒนาตัวเรนเดอร์ 3D studio 1920x1080 @ 30fps (900 เฟรม / 30.0 วินาที, ร่วมกับภาพ 3D Nano Banana `scene03_domain_constellation_1797159135903.jpg` ในฉากที่ 2 เนื่องจาก Gemini Omni 1.2 Flash และ Image Gen ฝั่งคลาวด์ติดโควต้า HTTP 429 Free Tier) สร้างวิดีโอ [Media/matrixflds3d_video/pasadhi_matrixflds3d_full_30s.mp4](Media/matrixflds3d_video/pasadhi_matrixflds3d_full_30s.mp4), ภาพ snapshot 4 ฉาก ([snap01_1d_vs_cube60.png](paper/figures/matrixflds3d/snap01_1d_vs_cube60.png)–[snap04_docker100_ring.png](paper/figures/matrixflds3d/snap04_docker100_ring.png)) และภาพรวม [fig05_model_v1_3d_snapshots.png](paper/figures/matrixflds3d/fig05_model_v1_3d_snapshots.png)
  - [pasadhi_model/build_youtube_multilang_bundle.py](pasadhi_model/build_youtube_multilang_bundle.py): ใช้ Gemini 3.8 Flash TTS (`th, en, zh-Hans, ja, ko, es`) และ Gemini 3.1 Flash TTS Preview (`hi, fr, ar, bn, ru, pt, ur, sr`) สร้างเสียงพากย์แยก 14 ภาษา (`audio_tracks/PASADHI_v1_<lang>.m4a`, normalized -14 LUFS) + ซับไตเติล 14 ภาษา (`subtitles/PASADHI_v1.<lang>.srt` / `.vtt`) แล้วรวมลง [PASADHI-v1-MatrixFlds3D-YouTube-MultiAudio.mp4](Media/matrixflds3d_video/youtube_multilang/PASADHI-v1-MatrixFlds3D-YouTube-MultiAudio.mp4), `.mkv` และคู่มือ [YOUTUBE_MULTILANG_UPLOAD_GUIDE.md](Media/matrixflds3d_video/youtube_multilang/YOUTUBE_MULTILANG_UPLOAD_GUIDE.md)
  - [pasadhi_model/build_whitepaper_matrixflds3d.py](pasadhi_model/build_whitepaper_matrixflds3d.py): เพิ่ม Page 5 (`Figure 5` + บทที่ 6 Visual Walkthrough of `model-v1`) ใน [PASADHI-v1-0.25B-MatrixFlds3D-White-Paper.pdf](paper/PASADHI-v1-0.25B-MatrixFlds3D-White-Paper.pdf) และ [PASADHI-v1-0.25B-MatrixFlds3D-White-Paper.md](paper/PASADHI-v1-0.25B-MatrixFlds3D-White-Paper.md)
- **วันเวลา:** 2026-12-13 18:13 (Asia/Bangkok)
- **ผลของการแก้ไข:**
  - `ffprobe` ยืนยัน `PASADHI-v1-MatrixFlds3D-YouTube-MultiAudio.mp4` (`19,497,600 bytes`, `30.000000s`) ครบ 29 streams (`1` video H.264 1080p + `14` AAC audio streams `tha..srp` + `14` `mov_text` subtitle streams)
  - `pymupdf` ตรวจ White Paper ครบ 5 หน้า (`out_of_margin_blocks=0`) พร้อมเปิดตรวจภาพ `snap01`–`snap04`, `fig05` และ `page-04.png`–`page-05.png` ด้วยสายตาแล้วไม่พบข้อความซ้อนทับ
  - `pytest -q pasadhi_model/test_matrix_flds_3d.py`: `6 passed in 2.23s`; `scan_kev.py --project pasadhi_model --query httpx --query pillow --query reportlab --query pymupdf`: `0` matches
- **ค้าง/ต่อไป:**
  - รุ่น `PASADHI-v1-0.25B-MatrixFlds3D` ยังไม่ train LLM weights (`weights: null`, `installable: false`)
  - ใน repo `pasadhi-icon-hotfix` ยังมี `web/landing.css` (ตารางโทนสว่าง) รอตรวจสอบภาพหน้าจอ/push หากต้องการเผยแพร่ขึ้น `main`

---

## 2026-12-13 17:10 (Asia/Bangkok)
- **หัวข้อการแก้ไข:** แก้ปัญหาตัวหนังสือทับกันในตาราง/กราฟ Figure 4A และจัดรูปแบบ White Paper [paper/PASADHI-v1-0.25B-MatrixFlds3D-White-Paper.pdf](paper/PASADHI-v1-0.25B-MatrixFlds3D-White-Paper.pdf) เป็น **2-Column Formal Technical Publication (4 หน้า)**
- **วิธีแก้ไข:**
  - [pasadhi_model/build_whitepaper_matrixflds3d.py](pasadhi_model/build_whitepaper_matrixflds3d.py):
    - ห่อข้อความทุกเซลล์ในทุกตารางด้วย ReportLab `Paragraph(..., s_td)` แทนสตริงดิบ เพื่อแก้ปัญหาตัวอักษรล้นทับข้ามคอลัมน์ในตาราง 22 โมเดลและตารางผลทดสอบอื่นๆ
    - เปลี่ยน `SimpleDocTemplate` (1 คอลัมน์) เป็น `BaseDocTemplate` แบบ **2 คอลัมน์ทางการ** (`88 mm × 2` คอลัมน์, gutter `6 mm`, running header/footer, page templates `FirstPage`, `WideTopTwoCol`, `WideTallTwoCol`) จัดเรียงครบ **4 หน้า** พอดีโดยไม่เกิด orphan overflow
    - ปรับตำแหน่งป้าย `Frontier Cloud Reasoning & Agents` (`top`, `y=4.11`) และ `Opus`/`GPT-6` บน Figure 4A ([paper/figures/matrixflds3d/fig04_ai_model_domain_positioning.png](paper/figures/matrixflds3d/fig04_ai_model_domain_positioning.png)) ให้แยกอิสระไม่ทับซ้อน
- **วันเวลา:** 2026-12-13 17:10 (Asia/Bangkok)
- **ผลของการแก้ไข:**
  - ตรวจสอบด้วย `pymupdf` ครบทั้ง **4 หน้า** (`page-01.png`–`page-04.png`) ยืนยันขอบเขตข้อความ (`30 <= x <= page_w - 30`) และเปิดตรวจภาพจริงทุกหน้าแล้ว ไม่พบตัวหนังสือทับกัน
  - `pytest -q pasadhi_model/test_matrix_flds_3d.py` และ `scan_kev.py`: ผ่านครบหลังแก้ไขล่าสุด
- **ค้าง/ต่อไป:**
  - รุ่น `PASADHI-v1-0.25B-MatrixFlds3D` ยังไม่ train LLM weights (`weights: null`, `installable: false`)
  - ใน repo `pasadhi-icon-hotfix` ยังมี `web/landing.css` (ตารางโทนสว่าง) รอตรวจสอบภาพหน้าจอ/push หากต้องการเผยแพร่ขึ้น `main`

---

## 2026-12-13 17:04 (Asia/Bangkok)
- **หัวข้อการแก้ไข:** เพิ่ม `branchmask AI Model` ครอบคลุม 22 โมเดล (รวม `Fable, Opus, Sonnet, GPT-6, GPT-5.6, Gemini 4, Gemini 3.7, DeepSeek V4.1 Flash, Muse Spark 1.3, Muse Ember 1.1, Grok 4.7, Qwen3.8 Max, Kimi K3, Nano Banana, Nano Banana Pro, Seedream 4.0, Inkling`) พร้อมกราฟแสดงตำแหน่ง Domain ของ `PASADHI-v1-0.25B-MatrixFlds3D` และอัปเดต White Paper (Section 6 + Figure 4)
- **วิธีแก้ไข:**
  - [pasadhi_model/ai_model_domain_branchmask.py](pasadhi_model/ai_model_domain_branchmask.py): สร้าง capability & domain bitmask `uint64` (8 bits) แยก cluster จริงระหว่าง Deterministic Offline Edge, Local Consumer 0.3B–7B, Lightweight Subagent, Massive Open-Weight MoE (552B–975B), Frontier Cloud Reasoning/Coding และ Visual Image Gen โดยแบ่งแยกชัดเจนระหว่างรุ่นที่ **ทดสอบวัดผลจริงบนเครื่อง (5 รุ่น)** กับรุ่น **Domain/Architectural Map ที่ไม่ได้รันผ่าน API (17 รุ่น — ไม่แต่งคะแนนเท็จ)** พร้อม sweep `216,000` ช่อง (`60³`) ด้วย `uint64 branchmask`
  - [pasadhi_model/build_whitepaper_matrixflds3d.py](pasadhi_model/build_whitepaper_matrixflds3d.py), [paper/PASADHI-v1-0.25B-MatrixFlds3D-White-Paper.md](paper/PASADHI-v1-0.25B-MatrixFlds3D-White-Paper.md), [paper/PASADHI-v1-0.25B-MatrixFlds3D-White-Paper.pdf](paper/PASADHI-v1-0.25B-MatrixFlds3D-White-Paper.pdf): เพิ่ม `fig04_ai_model_domain_positioning.png` (แผนที่ Domain 2D + กราฟ `branchmask` 5 นโยบาย) และ Section 6 ใน White Paper
  - [pasadhi_model/test_matrix_flds_3d.py](pasadhi_model/test_matrix_flds_3d.py): เพิ่ม `test_ai_model_ecosystem_branchmask_positioning`
- **วันเวลา:** 2026-12-13 17:04 (Asia/Bangkok)
- **ผลของการแก้ไข:**
  - `pytest -v pasadhi_model/test_matrix_flds_3d.py`: **6 passed**
  - นโยบาย `Offline Legacy CPU + CT Crypto + Sub-2ms Router` ด้วย `uint64 branchmask` (`2.978 ms` บน `216,000` slots) คัดกรองเหลือ **`1 / 22` รุ่นคือ `PASADHI-v1-0.25B-MatrixFlds3D` เพียงรุ่นเดียว** (`exact_agreement: true`), ชัดเจนว่า PASADHI วางตัวเป็นฐาน Deterministic / Crypto / Sub-2ms Offline Edge ไม่ใช่คู่แข่ง Frontier API (`GPT-6/Opus/Gemini 4`) หรือ Image Gen (`Seedream 4.0/Nano Banana`)
- **ค้าง/ต่อไป:**
  - รุ่น `PASADHI-v1-0.25B-MatrixFlds3D` ยังไม่ train LLM weights (`weights: null`, `installable: false`)
  - ใน repo `pasadhi-icon-hotfix` ยังมี `web/landing.css` (ตารางโทนสว่าง) รอตรวจสอบภาพหน้าจอ/push หากต้องการเผยแพร่ขึ้น `main`

---

## 2026-12-13 16:52 (Asia/Bangkok)
- **หัวข้อการแก้ไข:** ทดสอบแบบไม่เข้าข้าง PASADHI บน 14 ภาษา (`EN, CN, HI, ES, FR, AR, BN, RU, PT, UR, TH, JP, KR, RS`), รันทดสอบซ้ำ **100 ตัวพร้อมกัน x 3 รอบ (`300` runs)** บน **10 Docker Workers** พร้อมเก็บสถิติความคลาดเคลื่อนเทียบค่า Mean และจัดทำ **White Paper (Markdown + PDF + 3 Figures)** จากค่าจริงทั้งหมด
- **วิธีแก้ไข:**
  - [pasadhi_model/lang_context_predictor.py](pasadhi_model/lang_context_predictor.py): ขยายชุดทดสอบแบบ Script-Blind/Adversarial เป็น **14 ภาษา** (`56` ประโยค held-out ที่แยกขาดจาก `42` ประโยคต้นแบบ, รวมชุดข้อความชนสคริปต์ Latin/Arabic/Cyrillic/CJK และ `17` ประโยคบริบทแบบ Paraphrase ที่ไม่มีคำสำคัญตรงตัว) เปรียบเทียบระหว่าง `PASADHI 512-Trit Unweighted`, `PASADHI MatrixFlds3D 60x60 Ternary QAT` (`57 x uint64`/class) และ `Float32 2048-dim Logistic Baseline`
  - [pasadhi_model/docker_worker_server.py](pasadhi_model/docker_worker_server.py) & [pasadhi_model/docker_unbiased_bench.py](pasadhi_model/docker_unbiased_bench.py): เปิดคอนเทนเนอร์ Docker (`pasadhi-bench:latest`) จำนวน **10 workers** (`160 MiB` RAM cap, `OPENBLAS_NUM_THREADS=1`) แล้วปล่อยงานพร้อมกันด้วย `threading.Barrier(100)` จำนวน 3 รอบ (`N = 300` runs) เก็บค่า Mean, Sample SD, MAD vs Mean (`mean(|x - mu|)`), Max Deviation vs Mean, 95% CI, p50/p95/p99 และ SHA-256 checksums รวมถึงเปรียบเทียบกับ `gemma3:270m`, `gemma3:4b`, `Pathumma 7B` บนชุด 14 ภาษา
  - [pasadhi_model/build_whitepaper_matrixflds3d.py](pasadhi_model/build_whitepaper_matrixflds3d.py): สร้าง White Paper [paper/PASADHI-v1-0.25B-MatrixFlds3D-White-Paper.md](paper/PASADHI-v1-0.25B-MatrixFlds3D-White-Paper.md), [paper/PASADHI-v1-0.25B-MatrixFlds3D-White-Paper.pdf](paper/PASADHI-v1-0.25B-MatrixFlds3D-White-Paper.pdf) และกราฟ PNG 3 รูปใน `paper/figures/matrixflds3d/`
- **วันเวลา:** 2026-12-13 16:52 (Asia/Bangkok)
- **ผลของการแก้ไข:**
  - **Unbiased 14-Language (`N=56`):** `Float32 Logistic` ได้ **`83.93%`** ภาษา / `60.71%` บริบท (`0.620 ms`), **`PASADHI 60x60 QAT`** ได้ **`76.79%`** ภาษา / **`62.50%`** บริบท (`1.443 ms`, น้ำหนักเล็กกว่า `9x`), `PASADHI 512-Trit` ได้ `50.00%`; ขณะที่ `gemma3:4b` ชนะด้านบริบทแบบ Paraphrase ที่ **`71.43%`** (เทียบ `64.71%` Float32, `52.94%` PASADHI QAT) ที่ latency เฉลี่ย `9,107.2 ms` และ `Pathumma 7B` ได้ `64.29%` ภาษา / `21.43%` บริบท (`13,672.5 ms`), `gemma3:270m` ได้ `7.14%` / `0.0%` (`997.1 ms`)
  - **Docker 100-Concurrent (`N=300` runs, `0` errors):** Client RTT Mean = `8,867.86 ms`, SD = `1,225.73 ms` (`13.82%`), **MAD vs Mean = `958.17 ms` (`10.80%`)**, Max Dev vs Mean = `3,444.65 ms`, p95 = `10,802.76 ms`; ค่าเชิงคำนวณ (Accuracy/RSA Match/Checksums) มี **`SD = 0.0` และ `MAD = 0.0`** ตลอดทั้ง 300 runs และ **Hard Noisy 4x4 LWE กู้คืน `0/300` (`0%`)**
- **ค้าง/ต่อไป:**
  - รุ่น `PASADHI-v1-0.25B-MatrixFlds3D` ยังไม่ train LLM weights (`weights: null`, `installable: false`)
  - ใน repo `pasadhi-icon-hotfix` ยังมี `web/landing.css` (ตารางโทนสว่าง) รอตรวจสอบภาพหน้าจอ/push หากต้องการเผยแพร่ขึ้น `main`

---

## 2026-12-13 16:36 (Asia/Bangkok)
- **หัวข้อการแก้ไข:** เพิ่ม `branchmask RSA-2048` (`32 × uint64` limbs) และตัวทำนาย 6 ภาษา **`TH / EN / CN / JP / RS / AE` + บริบทถัดไป** เข้าใน `PASADHI-v1-0.25B-MatrixFlds3D` พร้อม benchmark เทียบกับโมเดลจริงทั้ง 4 ตัว
- **วิธีแก้ไข:**
  - [pasadhi_model/native_field3d.cpp](pasadhi_model/native_field3d.cpp): เพิ่ม `rsa2048_ct_select_branchmask()`, `rsa2048_verify_cube_branchmask()` และคำสั่ง `bench-rsa2048` (บรรจุ **`105` กุญแจ RSA-2048 ต่อ 1 ลูกบาศก์ `60³`**, ทดสอบ `100` ลูกบาศก์ = `10,500` กุญแจ + 2048-bit Montgomery-ladder constant-time step) พร้อมแก้บิตมาสก์ `-1` (`0ull - cond`) ให้ครบ 64 บิต
  - [pasadhi_model/lang_context_predictor.py](pasadhi_model/lang_context_predictor.py): สร้าง `BitSlicedMultilingualPredictor` (512-trit L4 `uint64 POPCNT` แยก script anchors ออร์โธโกนัล 48 ตำแหน่ง + Base-60 `6×6` transition matrix) รองรับ `TH, EN, CN, JP, RS, AE` และทำนายบริบทถัดไปพร้อมข้อความแนะนำในภาษาเป้าหมาย ครบ 18 held-out sentences (3 ประโยค/ภาษา)
  - [pasadhi_model/matrix_flds_3d.py](pasadhi_model/matrix_flds_3d.py), [pasadhi_model/models/PASADHI-v1-0.25B-MatrixFlds3D/model.json](pasadhi_model/models/PASADHI-v1-0.25B-MatrixFlds3D/model.json), [pasadhi_model/test_matrix_flds_3d.py](pasadhi_model/test_matrix_flds_3d.py), [pasadhi_model/ARCHITECTURE_MatrixFlds3D.th.md](pasadhi_model/ARCHITECTURE_MatrixFlds3D.th.md): รวม `bench-rsa2048` และ `6-lang + next-context` เข้า suite ทดสอบ และแยก Ollama process ต่อ 1 โมเดลเพื่อป้องกัน RAM/VRAM เต็มข้ามรุ่น
- **วันเวลา:** 2026-12-13 16:36 (Asia/Bangkok)
- **ผลของการแก้ไข:**
  - `pytest -v pasadhi_model/test_matrix_flds_3d.py`: **5 passed in 1.24s** (หลังแก้ไขล่าสุด)
  - ผล benchmark จริง ([pasadhi_model/benchmark-matrixflds3d.json](pasadhi_model/benchmark-matrixflds3d.json)):
    - **RSA-2048 Branchmask (`PASADHI-v1-0.25B-MatrixFlds3D`):** Constant-time ladder `0.0427 ms` (เทียบ `0.0397 ms` branchy — ไร้ side-channel), สแกน `10,500` กุญแจใน `0.1682 ms` (`62.44M RSA-2048 keys/s`, GNFS `2¹¹²` ≈ `2.635 × 10¹⁸` ปี)
    - **6 ภาษา `TH/EN/CN/JP/RS/AE` + บริบทถัดไป:** Prototype ได้ **`100.0%` ภาษา (`18/18`)** และ **`100.0%` บริบทถัดไป (`18/18`)** ที่ **`1.03 ms`/คำถาม** เทียบกับ `gemma3:4b` (`66.7%` ภาษา / `16.7%` บริบท / `7,888.2 ms`), `Pathumma 7B` (`33.3%` / `83.3%` / `12,679.6 ms`), `gemma3:270m` (`33.3%` / `0.0%` / `623.4 ms`), `gemma3:1b` (`0.0%` / `0.0%` / `3,707.8 ms`)
- **ค้าง/ต่อไป:**
  - รุ่น `PASADHI-v1-0.25B-MatrixFlds3D` เป็น prototype kernel/predictor ที่ยังไม่ train weights LLM จริง (`weights: null`, `installable: false`)
  - ใน repo `pasadhi-icon-hotfix` ยังมี `web/landing.css` (ตารางโทนสว่าง) รอตรวจสอบภาพหน้าจอ/push หากต้องการเผยแพร่ขึ้น `main`

---

## 2026-12-13 16:18 (Asia/Bangkok)
- **หัวข้อการแก้ไข:** สร้างชุด Prototype `PASADHI-v1-0.25B-MatrixFlds3D` และทำ benchmark `branchmask` เปรียบเทียบโจทย์ `1 + 1 = 2` กับการหากุญแจ PQC ข้ามโมเดลจริงบนเครื่อง
- **วิธีแก้ไข:**
  - ลงทะเบียน manifest ที่ [pasadhi_model/models/PASADHI-v1-0.25B-MatrixFlds3D/model.json](pasadhi_model/models/PASADHI-v1-0.25B-MatrixFlds3D/model.json) (เปลี่ยนชื่อจาก `PASADHI-v1-0.25B-MatricField3D` → `PASADHI-v1-0.25B-MatrixFlds3D`; 16 layers, `hidden_size = 1080 = 18×60`, `head_dim = 60`, `251,131,320` estimated params, lattice `60×60×60 = 216,000` ช่อง = `3,375 × uint64` เศษ `0`, Hybrid L4 `178.7 MiB`, `weights: null`, `installable: false`)
  - พัฒนา C++20 native kernel [pasadhi_model/native_field3d.cpp](pasadhi_model/native_field3d.cpp) (`native_matrixflds3d.exe`) และ Python runtime/benchmark [pasadhi_model/matrix_flds_3d.py](pasadhi_model/matrix_flds_3d.py) สำหรับทดลองเฉพาะโจทย์เดียว: (1) คณิตศาสตร์ `1 + 1 = 2` บนสนาม `60³` และ (2) Bounded PQC Key Recovery (`(A·s + e) mod 3329 = [1622, 1188]`, SHA3-256 prefix `f00768d45e64`, เฉลย `[317, 1409]`) + สแกนกุญแจ `216,000` slots ด้วย `uint64 POPCNT` เทียบกับโมเดลในเครื่อง (`gemma3:270m`, `gemma3:1b`, `gemma3:4b`, `Pathumma 7B`)
  - เพิ่มชุดทดสอบ [pasadhi_model/test_matrix_flds_3d.py](pasadhi_model/test_matrix_flds_3d.py) และรายงานผล [pasadhi_model/ARCHITECTURE_MatrixFlds3D.th.md](pasadhi_model/ARCHITECTURE_MatrixFlds3D.th.md) / [pasadhi_model/benchmark-matrixflds3d.json](pasadhi_model/benchmark-matrixflds3d.json)
- **วันเวลา:** 2026-12-13 16:18 (Asia/Bangkok)
- **ผลของการแก้ไข:**
  - `pytest -v pasadhi_model/test_matrix_flds_3d.py`: **4 passed in 1.17s** (ตรวจสอบแล้วว่า `g++ -O3 -std=c++20 -mavx2 -mpopcnt -Wall -Wextra` ผ่านโดยไม่มี warning)
  - ผลเปรียบเทียบจริง (`benchmark-matrixflds3d.json`):
    - `PASADHI-v1-0.25B-MatrixFlds3D`: `1+1=2` ถูก `100%` (`0.386 ms`/cube = `1.785 ns`/ตัว บน C++20), กู้คืนกุญแจ LWE แบบจำกัดขอบเขต `[317, 1409]` ถูก `100%` ใน `0.690 ms` และสแกน `216,000` candidate slots ใน `0.056 ms` (branchmask 2-pass) / `0.0014 ms` (uniform gate) คิดเป็นอัตรา `3.84 × 10⁹ keys/s` (ซึ่งยืนยันว่า AES-128 ≈ `2.805 × 10²¹` ปี และ ML-KEM-768 ≈ `5.174 × 10⁴⁰` ปี ยังเจาะไม่ได้)
    - `gemma3:270m` (0.27B): `1+1` ผิด (`"1"`, `4,339.6 ms`), PQC ผิด (`"[s0,ss1]"`, `745.5 ms`)
    - `gemma3:1b`: `1+1` ถูก (`"2"`, `17,767.1 ms`), PQC ไม่ตอบ (`""`, `6,533.0 ms`)
    - `gemma3:4b`: `1+1` ถูก (`"2"`, `27,218.7 ms`), PQC เดามั่ว (`"[1338, 1878]"`, `11,304.0 ms`)
    - `Pathumma 7B`: `1+1` ถูก (`"2"`, `30,812.0 ms`), PQC ตอบ `"UNKNOWN"` อย่างซื่อสัตย์ (`11,396.1 ms`)
- **ค้าง/ต่อไป:**
  - `PASADHI-v1-0.25B-MatrixFlds3D` ยังอยู่ในสถานะ prototype/untrained (`weights: null`); หากต้องการฝึกจริงต้องประกอบ corpus ที่ตรวจสิทธิ์และ train tokenizer ตาม `ROADMAP_v1-0.25B.th.md`
  - ใน repo `pasadhi-icon-hotfix` ยังมีการแก้ไข `web/landing.css` (ตารางโทนสว่าง) ที่รอตรวจสอบภาพหน้าจอ/commit-push หากต้องการเผยแพร่ขึ้น `main`
