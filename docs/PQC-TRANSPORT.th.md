# PASADHI PQC Transport · PASADHI 0.2.21

บริการ `pasadhi-pqc` ใช้ส่ง telemetry และงาน CPU ที่กำหนดไว้ระหว่างเครื่องเมื่อผู้ดูแลเปิดใช้โดยตั้งใจ บริการ PASADHI เดิม bind เฉพาะ loopback และ Work รันโมเดลแชตใน Pasadhi VPS บนเครื่องเดียวกับ Docker

| ขา | ปลายทาง | ตัวตนที่ต้องได้รับอนุญาต |
| --- | --- | --- |
| Client → Coordinator | HTTPS `GET /v1/fleet` | client ใน allowlist ของ coordinator และ coordinator ที่ client ระบุ |
| Coordinator → Worker | HTTPS `GET /v1/resource` | coordinator ใน allowlist ของ worker และ worker ที่ coordinator ระบุ |
| Worker gateway → PASADHI | HTTP `GET /api/node/resources` บน `127.0.0.1` ของ worker เท่านั้น | ขาภายในเครื่องเดียว |

TLS บังคับ **TLS 1.3 + X25519MLKEM768** ทั้งสองขาเครือข่าย และปิด session tickets กับการติดตาม redirect กลุ่มนี้ผสาน X25519 กับ ML-KEM-768 เพื่อป้องกันข้อมูลที่บันทึกไว้เพื่อถอดรหัสในอนาคต ใบรับรอง mTLS ตรวจ CA, DNS/IP SAN ของปลายทาง และ URI SAN เฉพาะบทบาท การเซ็นใบรับรองยังใช้ X.509 แบบเดิม ผู้ดูแล coordinator เข้าถึง telemetry ในหน่วยความจำได้ เพราะการเข้ารหัสแยกเป็นสองขา [RFC 10024](https://datatracker.ietf.org/doc/html/rfc10024) · [NIST FIPS 203](https://csrc.nist.gov/pubs/fips/203/final)

## ใบรับรอง

ใช้ CA เฉพาะคลัสเตอร์ โดยเก็บ private key ของ CA แยกจากทุกเครื่อง กำหนดใบรับรองคนละชุดต่อกระบวนการ และให้แต่ละใบมี URI SAN เพียงรายการเดียว

| ตัวตน | URI SAN | Extended Key Usage |
| --- | --- | --- |
| Worker | `urn:pasadhi:worker:w1` | serverAuth |
| Coordinator | `urn:pasadhi:coordinator:c1` | serverAuth และ clientAuth |
| Client | `urn:pasadhi:client:audit` | clientAuth |

ใบ worker และ coordinator ต้องมี DNS หรือ IP SAN ตรงกับ hostname หรือ IP ที่ใช้ใน URL จัดเก็บคีย์ของแต่ละ node ให้เข้าถึงได้เฉพาะบัญชีที่รันโปรเซส ใช้ใบอายุสั้น หากต้องเพิกถอน node ให้ลบ ID ของ node จาก allowlist หรือรายการ peer และรีสตาร์ต gateway ที่เกี่ยวข้อง หากคีย์ของ CA รั่ว ให้เปลี่ยน trust root และออกใบใหม่ทั้งหมด

## ตัวอย่างการตั้งค่า

แทน IP, DNS และชื่อไฟล์ด้วยค่าจริง เปิด TCP พอร์ต worker ให้เข้าได้จาก coordinator เท่านั้น และเปิดพอร์ต coordinator ให้เข้าได้จาก client ที่กำหนด Gateway ต้อง bind IP ที่ระบุโดยตรง

**worker.json**
```json
{
  "id": "worker:w1", "listen": "192.168.40.11:9443",
  "cert": "worker.pem", "key": "worker.key", "ca": "cluster-ca.pem",
  "allowed_peers": ["coordinator:c1"],
  "local": "http://127.0.0.1:8765"
}
```

**coordinator.json**
```json
{
  "id": "coordinator:c1", "listen": "192.168.40.10:9443",
  "cert": "coordinator.pem", "key": "coordinator.key", "ca": "cluster-ca.pem",
  "allowed_peers": ["client:audit"],
  "workers": [{"id": "worker:w1", "url": "https://worker1.internal:9443"}]
}
```

**client.json**
```json
{
  "id": "client:audit", "cert": "client.pem", "key": "client.key", "ca": "cluster-ca.pem",
  "coordinator": {"id": "coordinator:c1", "url": "https://coordinator.internal:9443"}
}
```

```sh
# Build from the repository with a supported, patched Go release (minimum 1.25).
cd transport/pqc
go test ./...
go build -trimpath -o pasadhi-pqc .

# On each respective machine:
pasadhi-pqc -role worker -config worker.json
pasadhi-pqc -role coordinator -config coordinator.json
pasadhi-pqc -role client -config client.json
```

## Worker List และคิวงาน

วางไฟล์ client JSON เป็น `pqc-client.json` ในโฟลเดอร์ตั้งค่าของ PASADHI เช่น `%LOCALAPPDATA%\pasadhi` บน Windows หรือ `~/.config/pasadhi` บน Linux ใช้พาธไฟล์ใบรับรองแบบ absolute เมื่อเรียกจาก Work โดยแอปจะอ่าน Coordinator และ Worker List ผ่าน PQC client ที่มากับแพ็กเกจ

บน Worker เปิด loopback telemetry ของ Work โดยกำหนด `PASADHI_WORKER_TELEMETRY=1` ก่อนเรียก `pasadhi-work --port 8765` แล้วชี้ค่า `local` ของ Worker gateway มาที่ `http://127.0.0.1:8765` การเปิดตัวเลือกนี้ให้ข้อมูลเปอร์เซ็นต์ที่คำนวณเป็น CPU, RAM และ VRAM ที่เสนอแชร์แก่โปรเซสในเครื่องผ่าน loopback ส่วนการอ่านจากเครื่องอื่นผ่าน mTLS และ allowlist ของ gateway

ค่าเริ่มต้นของ `compute` คือ `false` ทั้งสามบทบาท ตั้ง `"compute": true` ใน Coordinator และ Client เพื่อเปิดคิว และตั้งใน Worker แต่ละเครื่องที่ยินยอมเข้าร่วม Worker ต้องเพิ่ม `"share_config"` เป็นพาธ absolute ไปยัง `config.json` ในโฟลเดอร์ตั้งค่า PASADHI บันทึก Share Resource ของ Worker ก่อนใช้งาน Worker จะอ่านไฟล์นี้ใหม่ก่อนทำงาน และปฏิเสธเมื่อพักการแชร์, CPU หรือ RAM เป็นศูนย์, หรืออยู่นอกช่วงเวลาแชร์ที่กำหนด

คิวรุ่นนี้รับงานผลรวมจำนวนเฉพาะได้ถึง 100,000 โดยแบ่งช่วงตาม CPU ที่เสนอแชร์ รวมผลที่ Coordinator และส่งผลกลับให้เฉพาะ client ที่ส่งงาน คิวประมวลผลเบื้องหลังในโปรเซส Coordinator เก็บผล 10 นาทีในหน่วยความจำ งานจะหายเมื่อรีสตาร์ต Coordinator เส้นทางข้ามเครื่องรองรับเพียง telemetry และงานตามชนิดที่กำหนดไว้

```sh
pasadhi-pqc -role client -config client.json -job-limit 10000
pasadhi-pqc -role client -config client.json -job-status JOB_ID
```

การตั้งค่า HARDTEST_SERVERS อนุญาตปลายทางทดสอบแยกจาก gateway นี้ หากต้องการให้ทุกการเชื่อมต่อข้ามเครื่องใช้ PQC ให้จำกัด Hardtest ไว้บน loopback และเปิดเฉพาะพอร์ตของ gateway ให้กับ IP ตามบทบาทข้างต้น

## การห่อ payload เพิ่มเติม (v0.2.24)

สร้างกุญแจ ML-KEM คนละคู่ต่อบทบาทด้วยคำสั่ง `pasadhi-pqc -vault init -key <prefix>` ใช้กุญแจชุดนี้แยกจากกุญแจสำหรับเก็บไฟล์และจากใบรับรอง mTLS ส่งเฉพาะไฟล์ `.public` ให้คู่สื่อสารผ่านช่องทางที่ยืนยันตัวตนแล้ว

กำหนด `envelope_private` เป็นพาธไปยังไฟล์ `.private` ของบทบาทนั้น และกำหนด `envelope_peers` ให้จับคู่รหัสใน URI SAN กับไฟล์ `.public` ของทุก peer ขาเข้าและขาออก ตัวอย่างค่าที่เพิ่มใน Coordinator:

```json
{
  "envelope_private": "/protected/coordinator-envelope.private",
  "envelope_peers": {
    "client:audit": "/protected/client-envelope.public",
    "worker:w1": "/protected/worker-envelope.public"
  }
}
```

ตั้งค่าทั้ง Client, Coordinator และ Worker ในช่วงเดียวกัน Gateway ที่เปิดการห่อข้อมูลจะปฏิเสธ payload แบบ TLS อย่างเดียว เวลาของเครื่องควรตรงกันภายใน 120 วินาที และคำขอส่งงานที่ใช้รหัสซ้ำจะถูกปฏิเสธในช่วงที่มีผล

ML-KEM-768 และ AES-256-GCM ห่อ body แยกแต่ละช่วง Client ↔ Coordinator และ Coordinator ↔ Worker ภายใน TLS 1.3 แบบ hybrid กับ mTLS อีกชั้น Coordinator ถอดรหัสเพื่อกระจายงานได้ ส่วนเส้นทาง loopback ไปยังบริการ telemetry ภายในเครื่องใช้ขอบเขตเดิม
