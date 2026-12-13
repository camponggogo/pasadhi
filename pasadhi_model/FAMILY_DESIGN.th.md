# แบบตระกูลโมเดล PASADHI · ภาษาและ Coding

## ขอบเขตและสถานะ

รุ่นโปรแกรม PASADHI Work v1.2.1 เริ่มทะเบียนโมเดลฐานเป้าหมายชื่อ `PASADHI-v1-0.25B` ใน [`models/PASADHI-v1-0.25B/model.json`](models/PASADHI-v1-0.25B/model.json) แต่ยังไม่มีน้ำหนัก, tokenizer ที่ฝึกแล้ว, corpus ที่ผ่านสิทธิการใช้งาน หรือผล benchmark โมเดลที่รันได้ในปัจจุบันยังมีเพียง `pasadhi-expert-router` ซึ่งเลือกหมวดงาน ไม่ได้สร้างคำตอบหรือโค้ด อย่าแสดง 0.25B เป็นโมเดลติดตั้งได้จนกว่าจะผ่าน release gate

เป้าหมายคือฝึกน้ำหนักและชุดข้อมูลที่ PASADHI สร้าง/ดูแลเอง ไม่คัดลอกโค้ด น้ำหนัก หรือชุดข้อมูลของ Pathumma, Typhoon, THaLLE, ThaiLLM หรือ coding models อื่นมาเป็นส่วนของ release การอ่านเอกสารเหล่านั้นใช้ศึกษาแนวทางฝึกและประเมินเท่านั้น

## สิ่งที่ศึกษาและนำมาประยุกต์

- **Pathumma** เผยแพร่แยกเป็น text, vision และ audio และมีชุดโมเดลข้อความ/เอกสารภาพ/เสียงภาษาไทย แนวคิดที่นำมาใช้คือจัดตระกูลตามงานและ modality พร้อมประเมินแยก ไม่บังคับให้โมเดลเดียวทำทุกอย่าง [Pathumma](https://www.pathumma.in.th/)
- **Typhoon** รายงานการทำ Thai-focused continual pretraining, supervised/domain-specific post-training และมี text, vision, audio เป็นตระกูล แนวคิดที่นำมาใช้คือเพิ่มคุณภาพภาษาไทยใน shared foundation และมี benchmark/ชุดข้อมูลแยกตามความสามารถ [Typhoon 2 paper](https://arxiv.org/abs/2412.13702)
- **ThaiLLM** เป็นโครงสร้างร่วมและแสดงโมเดลจากหลายทีม เช่น Typhoon-S, Pathumma และ THaLLE; รายงาน THaLLE ศึกษาการรวมความสามารถทั่วไปกับโดเมนเฉพาะ แนวคิดที่นำมาใช้คือใช้ shared base ลดการเก็บน้ำหนักซ้ำ และติดตั้ง adapter/expert ตามความต้องการ ทั้งนี้การรวม weights จะทำเฉพาะเมื่อ base, license และ evaluation เข้ากัน [ThaiLLM](https://www.thaillm.or.th/) · [THaLLE technical report](https://arxiv.org/abs/2601.04597)
- **Coding model**: Qwen3-Coder แสดงแนวทางฝึกกับ code, งานแก้ repository, tool-use และ feedback จาก environment แต่รุ่น MoE ขนาดใหญ่มีน้ำหนักรวมมาก แม้เปิดใช้พารามิเตอร์เพียงส่วนหนึ่งต่อ token จึงไม่เหมาะกับเครื่องส่วนตัวที่มีทรัพยากรจำกัดโดยอัตโนมัติ สิ่งที่ PASADHI ควรยืมคือชุดงานที่ตรวจผลได้และ sandbox ทดสอบ ไม่ใช่ขนาดหรือโค้ด [Qwen3-Coder](https://qwenlm.github.io/blog/qwen3-coder/) · [Qwen3-Coder-Next model card](https://huggingface.co/Qwen/Qwen3-Coder-Next)

## โครงสร้างที่เสนอ

```text
PASADHI Router (เล็ก, typed output, ขอให้คนตรวจเมื่อไม่มั่นใจ)
        │ เลือก capability ตาม task + language + hardware
        ├── PASADHI Language Core
        │     ├── Thai pack
        │     ├── English pack
        │     └── Tai-family packs (แยกชุดข้อมูล/ผลประเมินตามภาษา)
        └── PASADHI Coding Expert
              ├── code understanding / explanation
              ├── patch proposal
              └── sandboxed build-and-check loop
```

แพ็กที่จะพัฒนาตามลำดับนี้เป็น **สถานะออกแบบ ยังติดตั้งไม่ได้**:

| Pack ID | หน้าที่ | สิ่งที่ต้องฝึก/ตรวจ |
|---|---|---|
| `pasadhi-language-core` | ภาษาไทยและอังกฤษทั่วไป ใช้เป็นฐานร่วม | token efficiency, Thai/English instruction following, held-out language eval |
| `pasadhi-tai-lo` | ลาวและอีสาน | แยกภาษาพูด/เขียนและสคริปต์, ผู้ตรวจเจ้าของภาษา |
| `pasadhi-tai-north-south` | คำเมืองและภาษาใต้ | ต้องแยก dialect และบริบท ไม่รวมคะแนนเป็นกลุ่มเดียว |
| `pasadhi-tai-lue-shan` | ไทลื้อและไทใหญ่ | ตรวจสคริปต์/การสะกด/ความครอบคลุมกับชุมชนผู้ใช้ |
| `pasadhi-code` | อธิบายโค้ด, เสนอ patch, แก้ bug | repository-level task, compile/test ใน sandbox, no-host-access |

แต่ละ language pack ควรเป็น adapter ที่ผูกกับ hash ของ `pasadhi-language-core`; ถ้าไม่มี base version ตรงกัน ให้ปฏิเสธการ Activate แทนการลองโหลดแบบไม่ตรวจ compatibility

เริ่มด้วย **shared base เดียวและ adapter ที่ติดตั้ง/ถอดแยกได้** แทนการเก็บ base model หลายชุด การถอด adapter ต้องหยุด route ใหม่และรอให้งานที่กำลังใช้จบก่อน ส่วน base จะลบได้เมื่อไม่มี adapter อ้างอิงอยู่

ภาษาไตเป็นตระกูลภาษา ไม่ใช่ภาษาชุดเดียว รุ่นแรกควรเลือกชุดภาษาที่มีผู้ตรวจภาษาและข้อมูลใช้งานได้จริง เช่น ไทยกลาง, ลาว/อีสาน, คำเมือง, ภาษาใต้, ไทลื้อ และไทใหญ่ โดยแยกป้ายภาษา สคริปต์ และ split ประเมิน อย่ารวมทั้งหมดเป็น label “Thai” แล้วอ้างว่ารองรับภาษาไตโดยไม่มีผลวัด

## ขั้นฝึกเพื่อใช้ compute เท่าที่จำเป็น

1. ทำทะเบียนข้อมูลก่อนฝึก: แหล่งที่มา, สิทธิ์, ภาษา/ถิ่น, license, การยินยอม, deduplication, PII scan และ split กัน train/evaluation
2. ฝึก tokenizer ร่วมที่เก็บหน่วยภาษาไทยและสคริปต์ของภาษาไตได้มีประสิทธิภาพ พร้อม byte fallback; ตรวจจำนวน token/ข้อความและอัตราการสูญเสียอักขระรายภาษา
3. ฝึก shared base ขนาดเล็กแบบ causal language modeling บนข้อมูลที่ PASADHI มีสิทธิ์ใช้ แล้วทำ instruction tuning ด้วยตัวอย่างที่ตรวจโดยเจ้าของภาษา
4. ฝึก Thai, Tai-family, English และ Coding adapters แยกกัน ใช้ข้อมูลเฉพาะงานและเก็บ base เดียวในเครื่อง ลดพื้นที่ซ้ำและให้ผู้ใช้เลือกติดตั้งได้
5. Coding Expert ใช้ repository/task ที่มีสิทธิ์ชัดเจน; สร้าง patch ใน workspace ชั่วคราว, รันเฉพาะคำสั่งที่อนุญาตใน sandbox และรายงาน compile/test result ห้ามเข้าถึง host หรือเครื่อง Worker โดยตรง
6. ประเมินแต่ละ pack ก่อน merge/quantize: คุณภาพภาษา, code correctness, safety, memory, latency และ regression ต่อภาษาอื่น ถ้ารุ่น quantized ตกเกณฑ์ให้ rollback
7. กระจาย training เฉพาะงานที่ผู้ใช้ Worker เปิด consent: แบ่ง shard ของข้อมูลที่อนุมัติแล้วและรวมผล/gradient ตามรอบ การเข้ารหัส PQC ป้องกันข้อมูลระหว่างทาง แต่ Worker ที่คำนวณข้อมูล plaintext ยังเห็นข้อมูลนั้นได้ ห้ามส่ง private user prompts เป็น training data โดยปริยาย

สำหรับ LAN/บ้านหลายเครื่อง ให้กระจาย **งานฝึกเป็น shard หรือ inference ทั้งคำขอไปยัง Worker ที่ถือ pack นั้น** ก่อน ไม่ควรเริ่มจากแบ่ง layer/MoE expert ข้ามเครื่องที่เชื่อมต่อช้า เพราะ activation traffic และ synchronization อาจแพงกว่าการคำนวณ

## สิ่งที่ต้องทำก่อนปล่อยให้ติดตั้งได้

- สร้าง corpus ที่มีที่มาและสิทธิ์ชัดเจนสำหรับไทย, อังกฤษ, ภาษาไตแต่ละภาษา และ code
- มีผู้ตรวจเจ้าของภาษาอย่างน้อยต่อภาษาหลัก รวม dialect holdout ที่ไม่ปะปน train
- แยก coding benchmark ตามภาษาโปรแกรม; รัน code ใน container ที่ network ปิดและไม่มี mount ไฟล์ส่วนตัว
- manifest ต้องมี model/base/adapter version, SHA-256, signer, license, dataset hash, runtime compatibility, resource minima, SBOM และผล CVE scan
- route score ของโมเดลปัจจุบันยังไม่ calibrated; ห้ามใช้อนุมัติการแก้ไฟล์หรือให้สิทธิ์ agent โดยอัตโนมัติ

ข้อจำกัดสำคัญ: การฝึกโมเดลภาษา/โค้ดจากศูนย์ด้วย 8-thread CPU เครื่องเดียวไม่สามารถให้คุณภาพทั่วไปใกล้โมเดลขนาดใหญ่ได้ในเวลาและข้อมูลน้อย วิธีประหยัดที่สมเหตุผลคือแชร์ base, ใช้ expert adapters, ฝึกเฉพาะงานที่วัดได้ และเพิ่มข้อมูล/compute ที่ผู้ใช้ยินยอมให้ใช้ โดยไม่อ้างผลเทียบโมเดลใหญ่จนกว่าจะมี benchmark อิสระขนาดเพียงพอ
