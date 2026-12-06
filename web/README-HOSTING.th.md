# คู่มืออัปโหลด PASADHI Landing Page ขึ้น Web Hosting ธรรมดา (HTML5 + CSS + Vanilla JS)

หน้าเว็บในโฟลเดอร์ `web/` ใช้ **HTML5 + CSS + JavaScript ธรรมดา 100%** (ไม่ต้องใช้ Node.js, PHP, Python หรือ Build tool) และ **ลิงก์ดาวน์โหลดทุกตัวชี้ตรงไปที่ GitHub Releases / GitHub Raw ทั้งหมด** จึง **ไม่ต้องอัปโหลดโฟลเดอร์ `web/download/` (~1.4 GB)** ขึ้นเว็บโฮสต์!

## รายการไฟล์ที่ต้องอัปโหลดขึ้นโฮสต์ (~12 MB รวมทั้งหมด)

อัปโหลดไฟล์และโฟลเดอร์ต่อไปนี้ขึ้น `public_html/` (หรือ `/projects/pasadhi/`):
- `index.html` *(หน้าแรกภาษาอังกฤษ)*
- `th/index.html` *(หน้าแรกภาษาไทย)*
- `landing.css`, `theme.css`, `landing-release.js`, `motion.js`
- `assets/` *(โลโก้และภาพหน้าจอ PASADHI Work v1.1.0)*
- `fonts/` *(ฟอนต์ภาษาไทย/อังกฤษสำหรับเว็บ)*
- `anatomy/` *(แผนภาพ isometric แบบโต้ตอบ `pasadhi-pool.html`, `pasadhi-mesh.html`)*
- `pitch/` *(สไลด์ Pitch Presentation HTML5)*
- `payment/` *(หน้าชำระเงิน Global Center — อัปโหลดขึ้น `/project/pasadhi/payment/` ตามคู่มือ `payment/README-DEPLOY.th.md`)*

> **ข้ามโฟลเดอร์ `web/download/` ได้เลย 100%** เพราะทุกลิงก์ดาวน์โหลด (Windows, Linux, macOS, Android APK/Termux, PQC, SHA-256, White Papers, PPTX) ชี้ตรงไปยัง `https://github.com/camponggogo/pasadhi/...` แล้วทั้งหมด
