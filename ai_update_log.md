# AI Update Log

> กฎการบันทึก: เพิ่มรายการใหม่ไว้บนสุดเสมอ และคงประวัติเดิมทั้งหมดไว้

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
