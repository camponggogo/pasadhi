# ช่องทางชุมชน PASADHI (PASADHI Community)

ยินดีต้อนรับสู่ชุมชนโอเพนซอร์ส **PASADHI** — พื้นที่รวมตัวของผู้ใช้งาน นักพัฒนา โรงเรียน ออฟฟิศ และนักวิจัย ที่ร่วมกันเปลี่ยนคอมพิวเตอร์เก่าให้กลายเป็นระบบ AI และ Virtual Distributed Compute แบบออฟไลน์ที่ปลอดภัยด้วย Post-Quantum Cryptography (PQC)

> **คู่มือแก้ปัญหาพร้อมภาพจริง (Fix Solutions):** [docs/TROUBLESHOOTING.th.md](TROUBLESHOOTING.th.md) · **English:** [COMMUNITY.md](../COMMUNITY.md)

---

## ช่องทางชุมชนและขอความช่วยเหลืออย่างเป็นทางการ

| ช่องทาง | เหมาะสำหรับ | ลิงก์ |
|---|---|---|
| **GitHub Discussions (ชุมชนหลัก)** | ถาม-ตอบ (รองรับ **ภาษาไทยและอังกฤษ**), ขอความช่วยเหลือการติดตั้ง, **Show & Tell** โชว์คลัสเตอร์คอมเก่า/NAS, เสนอไอเดีย และติดตามประกาศรุ่นใหม่ | [github.com/camponggogo/pasadhi/discussions](https://github.com/camponggogo/pasadhi/discussions) |
| **GitHub Issues (แจ้งบั๊ก / ขอฟีเจอร์)** | รายงานบั๊กพร้อมแบบฟอร์มระบุ OS/เวอร์ชัน/ภาพหน้าจอ หรือเสนอขอเพิ่มโมเดล AI / ฟีเจอร์ใหม่ | [github.com/camponggogo/pasadhi/issues](https://github.com/camponggogo/pasadhi/issues/new/choose) |
| **คลัง Fix Solutions (พร้อมภาพจริง)** | วิธีแก้ปัญหา 10 เคสพบบ่อยทันที (Windows, Linux/CachyOS, macOS, Android, Docker/Ollama, LAN พอร์ต 9443, Multi-Drive/NAS) | [docs/TROUBLESHOOTING.th.md](TROUBLESHOOTING.th.md) |
| **เว็บไซต์หลัก PASADHI** | ข่าวสารโครงการ เอกสาร White Paper และลิงก์ดาวน์โหลด | [campong.co.th/projects/pasadhi/](https://campong.co.th/projects/pasadhi/) |
| **แจ้งช่องโหว่ความปลอดภัย (Security)** | รายงานช่องโหว่ด้านความปลอดภัยหรือ PQC แบบส่วนตัว (ไม่โพสต์สาธารณะ) | [GitHub Security Advisories](https://github.com/camponggogo/pasadhi/security/advisories/new) · [PRIVACY.md](../PRIVACY.md) |

---

## หมวดหมู่ใน GitHub Discussions

- **Announcements:** ประกาศอัปเดตเวอร์ชันใหม่ (`v1.1.3+`) และ Roadmap
- **Q&A (ถาม-ตอบ & แก้ปัญหา):** โพสต์ถามได้ทั้งภาษาไทยและภาษาอังกฤษ (แนะนำเช็ก [Fix Solutions](TROUBLESHOOTING.th.md) ก่อนเพื่อคำตอบทันที)
- **Show and Tell:** แชร์ภาพหน้าจอ **Dashboard**, การต่อหลายเครื่องในวง LAN, การแชร์ NAS หรือผลทดสอบรัน AI ภาษาไทยบนคอมเก่า!
- **Ideas:** เสนอไอเดียฟีเจอร์ใหม่หรือโมเดลภาษาไทย/สากลที่อยากให้เพิ่มเข้าแค็ตตาล็อก

---

## วิธีโพสต์ถามเพื่อให้ได้คำตอบเร็วที่สุด

1. ระบุ **เวอร์ชัน PASADHI** (ดูมุมซ้ายล่างของแอป เช่น `v1.1.3`)
2. ระบุ **ระบบปฏิบัติการ (OS)** เช่น Windows 11, Linux CachyOS/Ubuntu, macOS, หรือ Android Termux
3. แนบ **ภาพหน้าจอ (Screenshot)** หรือข้อความ Error ที่พบ (กรุณาปิดบังรหัสลับ/Token ส่วนตัวก่อนโพสต์)
4. แจ้งขั้นตอนที่ลองไปแล้ว (เช่น รันคำสั่งอัปเดตด่วน, เปิดพอร์ต Firewall `9443`)

---

## มาร่วมพัฒนา PASADHI ด้วยกัน

- **ทดสอบบนเครื่องจริงและหลาย OS:** ช่วยทดสอบตัวติดตั้ง การต่อกลุ่ม LAN หลายเครื่อง และ NAS บน Windows / Linux / macOS / Android
- **ทดสอบและเสนอโมเดล AI ภาษาไทย:** ช่วยทดสอบ OpenThaiGPT, Typhoon, Pathumma, ThaiLLM, THaLLE หรือเสนอโมเดล GGUF/Ollama คุณภาพดี
- **ร่วมเขียนโค้ด (MIT Open Source):** Rust (`core/rust`), C++20 (`core/cpp`), Go PQC (`transport/pqc`), Python & UI (`app/`)
- **เขียนเอกสารและแชร์วิธีแก้ปัญหา:** ช่วยเพิ่มเคสใน `docs/TROUBLESHOOTING.th.md` เพื่อช่วยผู้ใช้งานคนอื่น
