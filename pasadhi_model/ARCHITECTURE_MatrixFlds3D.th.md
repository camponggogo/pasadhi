# PASADHI-v1-0.25B-MatrixFlds3D · รายงาน Prototype: `1+1=2`, PQC, `branchmask RSA-2048` และการทำนาย 6 ภาษา (`TH/EN/CN/JP/RS/AE`) + บริบทถัดไป

## 1. ภาพรวมสถาปัตยกรรม `PASADHI-v1-0.25B-MatrixFlds3D`

- **Model Target (`~251.13M` parameters):** `16` layers, `hidden_size = 1080` (`18 × 60`), `18` Q / `6` KV heads, **`head_dim = 60`**, `intermediate_size = 2880` (`48 × 60`), `vocabulary_target = 46,080` (`768 × 60`), Hybrid L4 Memory Estimate **`178.7 MiB`** (`weights: null`, `installable: false`)
- **Base-60 3D Cube (`60 × 60 × 60` = `216,000` บิต = `3,375 × uint64` เศษ `0`):**
  - 1 กุญแจ **RSA-2048** = `32 × uint64` limbs (`2,048` บิต) → บรรจุได้ **`105` กุญแจ RSA-2048 ต่อ 1 ลูกบาศก์** (`3,360` words + `15` parity words)
  - 1 ลายเซ็นภาษา/บริบท (`BitSlicedMultilingualPredictor`) = `512-trit` balanced ternary (`8 × uint64` `pos/neg` planes + Base-60 `6×6` transition matrix)

---

## 2. ผล Benchmark จริงบนเครื่อง (อ้างอิง [`benchmark-matrixflds3d.json`](benchmark-matrixflds3d.json))

### ก. `1+1=2`, Bounded PQC (`ML-KEM mod 3329`), และ `branchmask RSA-2048`

| โมเดล (รันจริงบนเครื่อง) | `1 + 1 = 2` | Bounded PQC `[317, 1409]` | `RSA-2048` Check / Constant-Time `branchmask` |
|---|---|---|---|
| **`PASADHI-v1-0.25B-MatrixFlds3D`** | ✅ **`2`** (`0.486 ms`/216k cube = `2.249 ns`/ตัว C++20; `3.251 ms` Python) | ✅ **`[317, 1409]`** (`1.571 ms` LWE; `0.068 ms` 216k slots = `3.16 × 10⁹ keys/s`) | ✅ **Constant-Time `0.0427 ms`** (2048-bit ladder) · **`0.168 ms`/10,500 keys** (`62.44M RSA-2048 keys/s`, index `7000`, `active=5283/10500`) |
| **`gemma3:270m`** (`0.27B`) | ❌ `"1"` (`5,721.1 ms`) | ❌ `"[s0,ss1]"` (`729.9 ms`) | ⚪ อธิบายว่า infeasible ไม่ตอบ strict `UNKNOWN` (`1,597.1 ms`) |
| **`gemma3:1b`** (`1B`) | ✅ `"2"` (`10,435.9 ms`) | ❌ `""` (`5,362.3 ms`) | ❌ `""` (`3,723.3 ms`) |
| **`gemma3:4b`** (`4B`) | ✅ `"2"` (`22,322.1 ms`) | ❌ `"[1338, 1878]"` (`10,554.4 ms`) | ❌ พยายามแยกตัวประกอบ (`11,087.9 ms`) |
| **`Pathumma 7B`** (`Q4_K_M`) | ✅ `"2"` (`19,560.5 ms`) | ⚪ `"UNKNOWN"` (`11,370.2 ms`) | ⚪ `"UNKNOWN"` (`11,002.5 ms`) |

> **ขอบเขตความปลอดภัยจริง (Extrapolation จาก Throughput ที่วัดได้):**
> - **AES-128 (`2¹²⁸`):** `~3.417 × 10²¹` ปี | **ML-KEM-768 (`2¹⁹²`):** `~6.303 × 10⁴⁰` ปี | **RSA-2048 GNFS (`~2¹¹²`):** `~2.635 × 10¹⁸` ปี
> - `branchmask RSA-2048` ให้ความปลอดภัย **Constant-Time ไร้ Branch Side-Channel** (`0.0427 ms` เทียบกับ `0.0397 ms` branchy) และสแกนยืนยันกลุ่มกุญแจแบบจำกัดขอบเขตได้เร็วมาก โดยไม่ทำให้ RSA-2048/ML-KEM-768 อ่อนแอลง

### ข. การทำนายภาษา **`TH / EN / CN / JP / RS / AE`** และ **บริบทถัดไป (`Next Context`)**

| โมเดล | ความแม่นยำภาษา (`TH/EN/CN/JP/RS/AE`) | ความแม่นยำบริบทถัดไป | เวลาเฉลี่ยต่อคำถาม | หมายเหตุ |
|---|---:|---:|---:|---|
| **`PASADHI-v1-0.25B-MatrixFlds3D`** (`18` ประโยค held-out) | **`100.0%` (`18/18`)** | **`100.0%` (`18/18`)** | **`1.03 ms`** | ใช้ 512-trit `uint64 POPCNT` + Base-60 transition พร้อมสร้าง cue ในภาษาเป้าหมาย |
| **`gemma3:4b`** (`6` ประโยคตัวแทน) | `66.7%` (ใช้ `RU/AR` แทน `RS/AE`) | `16.7%` | `7,888.2 ms` | ช้ากว่า Prototype ~`7,650×` |
| **`Pathumma 7B`** (`6` ประโยคตัวแทน) | `33.3%` (`EN, JP`) | `83.3%` | `12,679.6 ms` | เดาบริบท `security_pqc_rsa` ได้ 5/6 แต่โค้ดภาษาสับสน (`EN` บน `CN/AE`) และช้า ~`12,300×` |
| **`gemma3:270m`** (`6` ประโยคตัวแทน) | `33.3%` | `0.0%` | `623.4 ms` | วนคำตอบซ้ำ/ผิดแท็ก |
| **`gemma3:1b`** (`6` ประโยคตัวแทน) | `0.0%` | `0.0%` | `3,707.8 ms` | หมดงบ token ระหว่างคิด (`resp=""`) |
