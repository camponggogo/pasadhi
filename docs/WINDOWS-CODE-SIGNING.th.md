# คู่มือแก้ปัญหา Windows SmartScreen "Unknown Publisher" อย่างถูกต้องตามมาตรฐาน

## ทำไม Windows ถึงแจ้งเตือน "Unknown Publisher / Windows protected your PC"
1. **ไฟล์ `.exe` ที่ดาวน์โหลดจากอินเทอร์เน็ตโดยไม่มีลายเซ็น Authenticode (`Code Signing Certificate`)** จะถูก Windows SmartScreen แจ้งเตือนทุกครั้งสำหรับผู้ใช้ใหม่
2. **ไฟล์ PyInstaller `--onefile` ที่ไม่ได้เซ็นชื่อ** มักถูก Windows Defender ตรวจเข้มกว่าปกติเพราะแตกไฟล์ชั่วคราวเข้า `%TEMP%` ตอนรัน
3. การแก้ปัญหาให้ผู้ใช้ทั่วไปเปิดใช้ได้โดยไม่ขึ้นคำเตือน **ไม่สามารถใช้ทริกหลบเลี่ยง OS ได้** ต้องใช้ **ใบรับรอง Code Signing ที่ Windows เชื่อถือ** หรือใช้การติดตั้งผ่านสคริปต์ที่ใช้ `python.exe` ที่เซ็นชื่อโดย Python Software Foundation (`scripts/install-all.ps1`)

---

## 3 แนวทางแก้ปัญหาอย่างถาวร (เรียงจากถูก/ฟรีที่สุดไปสู่ระดับองค์กร)

### แนวทางที่ 1: ใช้สคริปต์ติดตั้ง One-Line (`scripts/install-all.ps1`) — **ใช้ได้ทันทีวันนี้ ฟรี 100%**
- สคริปต์เวอร์ชันใหม่ (`v1.1.0+`) ทำงานได้แม้บน **เครื่องใหม่ที่ไม่มี `winget`, ไม่มี Visual Studio และไม่มีสิทธิ์ Admin** (ดาวน์โหลด MinGit, Python 3.12 จาก Python Software Foundation, Go 1.27.4, Rustup, LLVM-MinGW UCRT ลงโฟลเดอร์ผู้ใช้ `%LOCALAPPDATA%\pasadhi-toolchains\`)
- ตัวเปิด `start-pasadhi.cmd` เรียกใช้ **`python.exe` ที่มีลายเซ็นทางการของ Python Software Foundation** และคอมไพล์ `pasadhi-core.exe` / `pasadhi-kernel.exe` / `pasadhi-pqc.exe` บนเครื่องของผู้ใช้เอง จึง **ไม่ติด Mark-of-the-Web SmartScreen** เหมือนไฟล์ `.exe` ที่ไม่ได้เซ็นชื่อ

### แนวทางที่ 2: ขอรับ Code Signing ฟรีสำหรับโครงการ Open Source (MIT) ผ่าน **SignPath.io** — **แนะนำสำหรับ GitHub Releases!**
- เนื่องจาก PASADHI ใช้สัญญาอนุญาต **MIT** และมีโค้ดเปิดเผยบน GitHub (`camponggogo/pasadhi`) สามารถสมัคร **SignPath Foundation (ฟรี)** ได้ที่: https://signpath.org/
- เมื่อได้รับอนุมัติ สามารถเชื่อมเข้ากับ `.github/workflows/release.yml` ให้เซ็นชื่อ `pasadhi-work.exe` และ `pasadhi-cli.exe` อัตโนมัติทุกครั้งที่ออก Release ใหม่ ทำให้ชื่อ Publisher แสดงชัดเจนใน Windows

### แนวทางที่ 3: **Microsoft Trusted Signing** (~$9.99/เดือน) หรือ OV/EV Certificate (DigiCert / Sectigo)
- **Microsoft Trusted Signing (Azure):** ยืนยันตัวตนนิติบุคคลไทย (บริษัทจำกัด) หรือบุคคลธรรมดา ค่าใช้จ่ายต่ำกว่า EV Certificate เดิมมาก (~$9.99/เดือน) และเซ็นชื่อบน GitHub Actions ผ่าน `azure/trusted-signing-action` ได้ทันที โดย **Windows SmartScreen ให้ความเชื่อถือแทบจะทันที (Instant Reputation)**
- **หากมีใบรับรอง PFX หรือ USB Token HSM อยู่แล้ว:** ใช้สคริปต์ `scripts/sign_windows.ps1` เพื่อเซ็นและ timestamp ด้วย SHA-256 RFC 3161 ได้ทันที
- **ส่งตัวอย่างไฟล์ให้ Microsoft Security Intelligence ตรวจสอบ (ฟรี):** หลังออก Release ทุกครั้ง สามารถส่ง `pasadhi-work.exe` ที่ https://www.microsoft.com/en-us/wdsi/filesubmission (เลือก Software Developer) เพื่อให้ Microsoft Defender & SmartScreen จดจำแฮชว่าเป็นซอฟต์แวร์ปลอดภัย

---

## สิ่งที่ปรับปรุงเพิ่มในโค้ดเรียบร้อยแล้ว
1. **`scripts/build_desktop.py`:** ฝัง Windows PE `VersionInfo` ครบถ้วน (`CompanyName`, `FileDescription`, `ProductName`, `ProductVersion`, `LegalCopyright`) ใน `pasadhi-work.exe` และ `pasadhi-cli.exe`
2. **`app/work_gui.py`:** เพิ่มระบบ fallback อัตโนมัติไปเปิดในเบราว์เซอร์หลัก หากเครื่อง Windows 10 รุ่นเก่าไม่มี Microsoft Edge WebView2 Runtime
3. **`scripts/install-all.ps1`:** รองรับเครื่องใหม่เปล่า 100% (มี fallback ดาวน์โหลดตรงจาก HTTPS ทางการทุกคอมโพเนนต์โดยไม่ต้องใช้ `winget` หรือสิทธิ์ Admin) พร้อมสร้างชอร์ตคัตบน Desktop ให้ใช้งานง่าย
