# Checklist การขึ้นทะเบียนระดับโลก (Zenodo DOI, Hugging Face, Ollama, Leaderboards)

> ใช้ไฟล์ในโฟลเดอร์นี้คู่กับ White Paper และโค้ดจริงในโปรเจกต์ เพื่อขึ้นทะเบียนให้โลกอ้างอิงและดาวน์โหลดได้ **ฟรี 100%**

---

## ส่วนที่ 1: Zenodo — รับเลข DOI งานวิจัยถาวร (ทำได้ทันทีใน 5 นาที · ฟรี)
1. เข้า https://zenodo.org → สมัคร/เข้าสู่ระบบด้วยบัญชี **GitHub (`camponggogo`)** (เพื่อผูก Repo โดยตรงได้ด้วย)
2. กด **New upload** → อัปโหลดไฟล์ White Paper:
   - `D:/Projects/Pasadhi/paper/PASADHI-v1-0.25B-MatrixFlds3D-White-Paper.pdf`
3. กรอกข้อมูลตามไฟล์ [`zenodo.json`](zenodo.json):
   - **Title / Description / Creators / Keywords / License (`MIT`) / Related identifiers** (`https://github.com/camponggogo/pasadhi`)
4. กด **Publish** → จะได้เลข **DOI** ถาวรทันที (เช่น `10.5281/zenodo.xxxxxxx`)
5. **สำคัญ:** นำเลข DOI ที่ได้ไปเติมใน [`CITATION.cff`](../../../CITATION.cff) (ช่อง `doi:`) และหน้าหลัก `README.md` รวมถึงใบคำขอ DIP และเอกสารขอทุน NIA/depa

---

## ส่วนที่ 2: Hugging Face Hub — ขึ้นทะเบียน Organization & Model Card (ทำได้ทันที · ฟรี)
1. เข้า https://huggingface.co → สร้าง **Organization** ชื่อ `pasadhi` (หรือ `campong-innovation`) และยืนยันตัวตนเบื้องต้น
2. สร้าง Model Repository ชื่อ `pasadhi/PASADHI-v1-0.25B-MatrixFlds3D`
3. อัปโหลดไฟล์ชุดเริ่มต้นขึ้น Hub ด้วย CLI (หรือผ่านหน้าเว็บ):
   ```powershell
   pip install -U huggingface_hub
   hf auth login
   hf repo create PASADHI-v1-0.25B-MatrixFlds3D --repo-type model
   # คัดลอก README.md และ config.json จาก docs/registration/huggingface_zenodo/
   # พร้อมโค้ดต้นแบบ matrix_flds_3d.py, native_field3d.cpp และ benchmark-docker-100concurrent-unbiased.json ขึ้นไป
   ```
4. **เปิด Hugging Face Space (CPU Basic · ฟรี):**
   - สร้าง Space (Gradio / Static HTML) แสดงเครื่องคิดเลข Base-60 Matrix Field / `PASADHI Expert Router 0.1.0` Demo + ปุ่มดาวน์โหลดชี้กลับมาที่ `https://github.com/camponggogo/pasadhi/releases/latest`

---

## ส่วนที่ 3: หลังเทรนน้ำหนัก `PASADHI-v1-0.25B` เสร็จ (Phase 2)
> *ห้ามอัปโหลดขึ้นเป็นโมเดลแชตทั่วไปจนกว่าการเทรน Weights จริงและ Held-out Evaluation จะเสร็จสมบูรณ์*

1. **เพิ่มไฟล์ Weights จริงลง Hugging Face Repo เดิม:**
   - `model.safetensors`, `tokenizer.json`, `tokenizer_config.json`, `generation_config.json`
   - แปลงเป็น GGUF (`Q4_K_M`, `Q8_0`, `F16`) เพื่อรองรับเครื่องสเปกเก่า
2. **ขึ้นทะเบียน Ollama Registry (`ollama run`):**
   ```dockerfile
   # Modelfile สำหรับ PASADHI-v1-0.25B-MatrixFlds3D (หลังเทรน Weights เสร็จ)
   FROM ./PASADHI-v1-0.25B-MatrixFlds3D-Q4_K_M.gguf
   PARAMETER temperature 0.3
   PARAMETER num_ctx 2048
   SYSTEM "You are PASADHI, a local-first Thai & multilingual edge assistant."
   ```
   ```bash
   ollama create campong/pasadhi-v1:0.25b -f Modelfile
   ollama push campong/pasadhi-v1:0.25b
   ```
3. **ส่งประเมินผลเข้า Leaderboards:**
   - **Open LLM Leaderboard** (Hugging Face)
   - **Thai LLM Benchmarks / SeaExam** (สำหรับการประเมินภาษาไทยโดยเฉพาะ)
