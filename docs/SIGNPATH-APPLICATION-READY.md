# คู่มือยื่นขออนุมัติ Windows Publisher (พร้อมข้อความกรอกใบสมัครใน 2 นาที)

ระบบใน repository และ GitHub Actions (`.github/workflows/release.yml`, `CODE_SIGNING_POLICY.md`, `PRIVACY.md`, `scripts/sign_windows.ps1`, Windows PE `VSVersionInfo`) **ถูกเตรียมพร้อมไว้ครบ 100% แล้ว** เหลือเพียงขั้นตอนยืนยันตัวตนเจ้าของโครงการจริง (KYC) ที่คุณต้องกดส่งเองตาม 3 ช่องทางด้านล่างครับ

---

## ช่องทางที่ 1 (แนะนำสุด · ฟรี 100%): SignPath Foundation Open Source Program
- **ลิงก์สมัคร:** https://about.signpath.io/product/open-source (หรือ https://signpath.org/)
- **คุณสมบัติของ PASADHI ที่ผ่านครบแล้ว:** MIT License, Public GitHub Repo, มี Release ใช้งานจริง (`v1.1.1`), บิลด์บน GitHub-hosted runner, มี `CODE_SIGNING_POLICY.md` และ `PRIVACY.md` พร้อมลิงก์ใน `README.md`

### ข้อความพร้อมคัดลอกกรอกใบสมัคร SignPath:
- **Project Name:** `PASADHI`
- **Project Website:** `https://campong.co.th/projects/pasadhi/`
- **Repository URL:** `https://github.com/camponggogo/pasadhi`
- **License:** `MIT`
- **Code Signing Policy URL:** `https://github.com/camponggogo/pasadhi/blob/main/CODE_SIGNING_POLICY.md`
- **Privacy Policy URL:** `https://github.com/camponggogo/pasadhi/blob/main/PRIVACY.md`
- **Contact / Maintainer:** `Supakrit Wapakpetch (campong@gmail.com, GitHub: @camponggogo)`
- **Project Description:**
  > PASADHI is an MIT-licensed open-source local AI and virtual distributed compute desktop application designed for legacy office hardware. It combines zero-dependency native engines in Rust (Fixed-Point Sexagesimal scheduling & Trit recall), C++20 (low-RAM binary/Trit matrix kernels), Go (TLS 1.3 X25519MLKEM768 PQC transport and `.psdi` encrypted vaults), and Python/WebView2. All official Windows binaries (`pasadhi-work.exe`, `pasadhi-cli.exe`) are built transparently via GitHub Actions (`windows-latest`).

### หลังได้รับอนุมัติจาก SignPath (ตั้งค่าครั้งเดียว 1 นาที — เซ็นอัตโนมัติตลอดไป):
ไปที่ GitHub Repo → **Settings → Secrets and variables → Actions**:
1. เพิ่ม **Secret** ชื่อ `SIGNPATH_API_TOKEN`
2. เพิ่ม **Variable** ชื่อ `SIGNPATH_ORGANIZATION_ID` (และ `SIGNPATH_PROJECT_SLUG` = `pasadhi` หากชื่อ slug ต่างไป)
3. จากนั้นทุกครั้งที่ติด tag Release ใหม่ `.github/workflows/release.yml` จะส่งไฟล์ `PASADHI-windows` ไปเซ็นชื่อกับ SignPath Foundation อัตโนมัติทันที!

---

## ช่องทางที่ 2 (ฟรี · ทำได้ทันทีวันนี้): ส่งไฟล์ `v1.1.1` ให้ Microsoft Security Intelligence ตรวจสอบ
- **ลิงก์ส่งไฟล์:** https://www.microsoft.com/en-us/wdsi/filesubmission
- เลือก **Software developer** → อัปโหลดไฟล์ `PASADHI-1.1.1-windows-x64.zip` (หรือ `pasadhi-work.exe`) จาก Release `v1.1.1`
- **SHA-256 ของ `PASADHI-1.1.1-windows-x64.zip`:** `097038922b7dfb806a0d4c668269e95e1fa5c01e9bee52e301ad975e4a9b879b`
- **ข้อความอธิบาย (Additional Information):**
  > Official open-source release v1.1.1 of PASADHI Work (MIT License, public source at https://github.com/camponggogo/pasadhi). Built transparently from source with zero third-party native dependencies. Requesting Defender/SmartScreen clean classification for false-positive Unknown Publisher warning.

---

## ช่องทางที่ 3 (สำหรับชื่อ Publisher เป็นชื่อบริษัทไทยโดยตรง · ~$9.99/เดือน): Microsoft Trusted Signing
- **ลิงก์สมัคร:** https://azure.microsoft.com/en-us/products/trusted-signing (ต้องใช้บัญชี Azure + ยืนยันตัวตนบุคคลหรือนิติบุคคล)
- เมื่อได้ Certificate / PFX หรือ Azure Trusted Signing Profile แล้ว สามารถใช้ `scripts/sign_windows.ps1` หรือเพิ่ม Secret `PASADHI_SIGN_PFX_BASE64` + `PASADHI_SIGN_PASSWORD` ใน GitHub Actions เพื่อให้เซ็นชื่ออัตโนมัติได้ทันทีเช่นกัน
