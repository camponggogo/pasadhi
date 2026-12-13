# แผนพัฒนา PASADHI-v1-0.25B ให้เป็นโมเดลที่ฝึกและใช้งานได้จริง

สถานะ ณ PASADHI Work v1.2.1: **เพิ่งกำหนด model ID และ architecture candidate** ยังไม่มี corpus ที่ตรวจสิทธิ์แล้ว, tokenizer, training runtime, checkpoint หรือน้ำหนักที่ติดตั้งได้ ตัวเลขใน manifest เป็นเป้าหมายเพื่อวางแผน ไม่ใช่ผล training

## เป้าหมายเริ่มต้น

เริ่มจากโมเดลภาษาแบบ decoder-only ราว 250M parameters และเน้นงานที่ PASADHI ตรวจผลได้บนเครื่อง local ก่อน เช่น สรุป/จัดหมวด/ตอบจากบริบทที่ให้มา ภาษาไทยและอังกฤษเป็นชุดแรก; เพิ่มภาษาไตและ coding เมื่อมี corpus และผู้ประเมินแต่ละภาษา งานสร้างภาพ/วิดีโอและเสียงเป็นคนละสถาปัตยกรรมและไม่ควรนับรวมใน 0.25B text model

ถ้าใช้ compute-optimal scaling เป็นจุดตั้งต้นที่ประมาณ 20 training tokens ต่อ parameter จะได้ข้อมูลประมาณ **5 พันล้าน tokens** สำหรับ 250M parameters. นี่เป็น heuristic จากงาน Chinchilla ไม่ใช่กฎตายตัวหรือการรับประกันความสามารถ; ความหลากหลาย/สิทธิ์/คุณภาพข้อมูลและต้นทุน inference อาจทำให้เลือกโมเดลเล็กกว่าที่ train ได้นานกว่าได้ [Hoffmann et al., NeurIPS 2022](https://proceedings.neurips.cc/paper_files/paper/2022/hash/c1e2faff6f588870935f114ebe04a3e5-Abstract-Conference.html)

ประมาณการเบื้องต้นจากสูตร dense training FLOPs ≈ 6 × parameters × tokens:

| รายการ | เป้าหมายโดยประมาณ | สถานะ |
|---|---:|---|
| Parameters | 250.04M | คำนวณจาก architecture candidate ใน manifest |
| Pretraining tokens ที่ 20:1 | 5.0B | ต้องประกอบ corpus ที่มีสิทธิ์ใช้จริง |
| Training compute | 7.5 × 10^18 FLOPs | estimate เชิงทฤษฎี ยังไม่รวม overhead |
| Weights FP32 / BF16 / INT8 / INT4 | 0.93 / 0.47 / 0.23 / 0.12 GiB | ไม่รวม KV cache, activation, runtime และ quantization metadata |
| KV cache ต่อ 2,048-token sequence, BF16 | ~36 MiB | GQA 4 KV heads ตาม config candidate |
| Trainable artifact ที่มี | ไม่มี | ยังไม่เริ่ม training |

เวลา training ต้องวัด sustained tokens/s และ energy บนเครื่องจริงก่อน ห้ามแปลง peak FLOPs เป็น ETA โดยตรง

## สิ่งที่ต้องเสริม เรียงตามลำดับ

### 1. ข้อมูลที่เรามีสิทธิ์ใช้

- สร้าง registry ต่อ collection: owner/source, license/permission, consent, language/script/dialect, date range, checksum และวิธีลบข้อมูลเมื่อเพิกถอน
- เริ่มจากข้อมูลของ PASADHI/ผู้ใช้ที่ opt-in, เนื้อหาที่บริษัทสร้างเอง และข้อมูล public-domain/มี license ที่ตรวจครบ; **ห้ามใช้ private chat memory หรือ workspace เป็น training data โดยปริยาย**
- ทำ PII/secret scan, malware/content filtering, deduplication ระหว่างเอกสารและ near-duplicates และเก็บ provenance ให้ย้อนถึง source ได้
- ทำ train/validation/test แยกตาม source และเวลา; กัน test ไม่ให้รั่วเข้า prompt/template หรือชุดสังเคราะห์
- วัดจำนวน tokens หลัง tokenizer แยก Thai, English, code, ลาว/อีสาน, คำเมือง, ใต้, ไทลื้อ/ไทใหญ่ ไม่ใช้จำนวน bytes เป็นตัวแทน token balance
- ก่อนมีข้อมูลที่เคลียร์สิทธิ์และครอบคลุมจริง อย่าเริ่ม full 250M run; ให้ทำ scaling pilot บน 5M/20M/50M parameters เพื่อวัด loss ต่อ compute และภาษา

### 2. Tokenizer และ corpus pipeline

- ฝึก tokenizer ของ PASADHI เองจาก corpus ที่ผ่านสิทธิ์, มี byte fallback, ไม่ตัด code identifiers และไม่ทำ Unicode normalization ที่ทำลายรูปสะกดภาษา/เครื่องหมาย
- ทำ deterministic pipeline สำหรับ normalize แบบรักษาข้อความต้นฉบับ, shard, pack sequences, shuffle ด้วย seed, dedup และ audit sample ที่มนุษย์ตรวจได้
- รายงาน tokens/byte, unknown/byte-fallback rate, truncation และ code tokenization แยกตามภาษา/สคริปต์
- บันทึก hash และรุ่นของ corpus manifest, tokenizer config/vocab และ preprocessing code ทุก checkpoint

### 3. Training runtime ที่เหมาะกับทรัพยากรเก่า

- ปัจจุบัน PASADHI มี matrix/fragment primitives และ typed CPU operation pilot แต่ **ยังไม่มี transformer trainer, autograd, optimizer, mixed precision, checkpoint/resume หรือ inference engine**
- เพิ่ม operation registry แบบ versioned สำหรับ `tokenize`, `dedup/filter`, `pack-sequences`, `evaluate` และ inference kernels; Worker รับ operation ID/shape/resource cap ที่ allowlist เท่านั้น ไม่รับ Python, shell หรือ module จาก Coordinator
- ให้ CPU worker เครื่องเก่าทำ preprocessing, held-out evaluation และ independent inference requests; อย่ากระจาย activation/optimizer state ข้าม LAN โดยไม่วัด communication cost
- ให้ training run แรกอยู่บน node ที่มี RAM/accelerator พอ แล้วใช้ worker pool ช่วยงานข้างเคียงที่แบ่งอิสระได้ก่อน การ data-parallel training ต้องวัด byte/step และ convergence หลัง gradient aggregation; throughput รวม FLOPs อย่างเดียวไม่พอ
- เพิ่ม checkpoint ที่ atomic/resumable, seed, optimizer state, progress, loss curve, abort, resource limits, thermal pause และ validation ก่อน resume
- ทำ inference runtime CPU-first พร้อม INT8/INT4 quantization, streaming weights, KV cache limit, context cap และ cancellation; quantization ต้องเทียบ quality regression กับ BF16 checkpoint ก่อนเปิดเป็น default
- ใช้ third-party weights ไม่ได้ตามทิศทาง “ฝึกโมเดลของ PASADHI เอง”; สำหรับ math/runtime libraries ให้บันทึก dependency, license, SBOM และ CVE status หรือแยก audit หากจะเขียน kernel เอง การเขียนทุก compiler/BLAS/runtime ใหม่เองจะทำให้ความปลอดภัยและ portability แย่ลงโดยไม่เพิ่มคุณภาพโมเดล

### 4. ขั้นฝึกที่ไม่เผาทรัพยากร

1. ทำ data/rights audit และ benchmark tokenizer ก่อน
2. train โมเดลขนาด 5M–20M บน sample corpus; พิสูจน์ loss ลด, resume ตรง, ไม่มี data leakage
3. train 50M และ 100M ที่ token budget หลายระดับ เพื่อ fit scaling curve ของข้อมูล PASADHI เอง
4. เลือก architecture/data ratio จาก validation loss, downstream task และ inference cost; ถ้า 250M ไม่คุ้ม ให้หยุดหรือปรับชื่อ/ขนาดก่อนฝึกเต็ม
5. ขยาย 250M เมื่อ data, compute, memory และ reproducibility ถึงเกณฑ์; เก็บ intermediate checkpoint และ run metadata
6. instruction-tune จากตัวอย่างที่ PASADHI มีสิทธิ์ใช้และมนุษย์ตรวจ; แยก adapter ตาม domain หลัง base ผ่าน quality gate
7. release เฉพาะ checkpoint ที่มี signature/hash, model card, data provenance summary, license, SBOM, security review และ benchmark ที่ทำซ้ำได้

### 5. เกณฑ์ว่า “ถึง v1-0.25B” จริง

- checkpoint มี parameter count ที่นับซ้ำได้ใกล้ target และ hash ตรงกับ signed manifest
- tokenizer/corpus/training code/config/seed/checkpoint lineage ตรวจสอบย้อนกลับได้ โดยไม่เผยข้อมูลลับหรือข้อมูลที่ไม่มีสิทธิ์
- ทำ deterministic smoke inference ได้ offline บน CPU และเริ่ม/หยุด/resume บน worker ตาม share cap
- รายงาน validation loss/perplexity แยก language/script และผล task-specific ที่มี held-out, sample size, confidence intervals และ baseline ที่เหมาะสม
- code output ผ่าน sandbox tests ตามภาษาโปรแกรมที่อ้างว่ารองรับ; Thai/Tai output ตรวจโดยผู้ใช้ภาษาแต่ละกลุ่ม
- มี hallucination, prompt-injection, PII memorization, unsafe code และ data extraction evaluations; confidence ต่ำให้ abstain หรือส่งให้ user
- เปิด model ใน UI ได้ต่อเมื่อ manifest เป็น `installable:true`, artifact hash ตรวจผ่าน, resource minima ผ่าน hardware probe และ dependency/security checks ผ่าน
- ห้ามใช้ “accuracy 100%” เป็นเกณฑ์ของ general LLM; ใช้ per-task metric, error analysis, selective abstention และ regression tests ที่แยกจาก training set

## แนวทาง resource sharing ที่เหมาะกับ PASADHI

โมเดลที่ inference ได้ต้องมี weights และ runtime อยู่บน worker เครื่องใดเครื่องหนึ่ง; ไม่สามารถเอา VRAM/RAM ของทุกเครื่องมารวมเป็น address space เดียวได้ Workers ที่เก่าช่วยงานที่เป็น interpreters แบบมีขอบเขต เช่น tokenize, dedup, rank, validate shards และรัน inference คำขออิสระบน CPU รุ่นเล็กได้ Coordinator วางงานและรับผลเท่านั้น Worker ไม่เห็น filesystem/shell ของกันและกัน

ก่อนส่ง batch ของข้อมูลไป worker ต้องให้เจ้าของ resource และเจ้าของข้อมูลอนุมัติแยกกัน การเข้ารหัส PQC/TLS ช่วยตอนส่งแต่ worker จะเห็นข้อมูล plaintext ขณะคำนวณ; memory ส่วนตัวของ chatbot ต้องอยู่ local ตามข้อกำหนด PASADHI

## แหล่งศึกษา method (ไม่ใช่ dependency, training data หรือ model weights)

- [Chinchilla / compute-optimal training, NeurIPS 2022](https://proceedings.neurips.cc/paper_files/paper/2022/hash/c1e2faff6f588870935f114ebe04a3e5-Abstract-Conference.html)
- [OLMo 2, Ai2: training data/code/evaluation transparency](https://allenai.org/olmo2)
- [OLMo training repository and reproducible configs](https://github.com/allenai/OLMo)
- [Tokenizer design concepts, Hugging Face documentation](https://huggingface.co/docs/transformers/main/custom_tokenizers)

การอ้างอิงงานเหล่านี้ใช้เรียนรู้วิธีประเมินและบันทึกการฝึกเท่านั้น ไม่ได้หมายความว่าจะนำ code, tokenizer, weights หรือ datasets มาเป็นส่วนของ PASADHI release
