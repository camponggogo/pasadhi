# คู่มืออัปโหลดหน้าชำระเงิน PASADHI Global Center (`web/payment/`)

โฟลเดอร์นี้ถูกออกแบบให้เป็น **Standalone Package** พร้อมอัปโหลดขึ้นปลายทาง:
`https://campong.co.th/projects/pasadhi/payment/`

## ขั้นตอนการติดตั้งขึ้นเว็บ (3 ขั้นตอน)

1. **ตั้งค่าข้อมูลผู้รับเงินใน `payment-config.js`:**
   - กรอก `merchantName`, `promptPayId`, `bankName`, `bankAccountName`, `bankAccountNo`, `supportEmail`
   - *(ไม่จำเป็นต้องใส่ API Secret ใด ๆ ในไฟล์นี้ — ไฟล์นี้เป็นฝั่ง Frontend)*
2. **วางภาพ Thai QR PromptPay (ถ้ามี):**
   - วางไฟล์ภาพ QR ชื่อ **`qr-promptpay.png`** ไว้ในโฟลเดอร์เดียวกับ `index.html` ระบบจะแสดง QR อัตโนมัติ
3. **อัปโหลดทั้งโฟลเดอร์ `web/payment/` ขึ้นโฮสต์:**
   - อัปโหลดไฟล์ทั้งหมด (`index.html`, `payment.css`, `payment.js`, `payment-config.js`, `pasadhi-logo.png`, และ `qr-promptpay.png`) ไปยังพาธ `/projects/pasadhi/payment/` บนเซิร์ฟเวอร์ `campong.co.th`

## การเชื่อมต่อ Backend / Payment Gateway ในอนาคต
- **รับสลิปเข้าเซิร์ฟเวอร์อัตโนมัติ:** ตั้งค่า `orderEndpoint: 'https://campong.co.th/api/pasadhi/orders'` ใน `payment-config.js` (รองรับ `POST multipart/form-data` พร้อมฟิลด์ `order_ref`, `plan`, `credits`, `total_thb`, `email`, `device_id`, `slip`)
- **รับบัตรเครดิตผ่าน Omise / Stripe / 2C2P:** ตั้งค่า `gatewayCheckoutEndpoint` ชี้ไปยัง endpoint ฝั่งเซิร์ฟเวอร์ที่สร้าง Hosted Checkout Session (ปลอดภัยตาม PCI-DSS ไม่เก็บเลขบัตรบนหน้า static HTML)
- **การเชื่อมต่อจากแอป PASADHI Work:** เมื่อผู้ใช้กดเมนู **ซื้อเครดิต** ในแอป ระบบจะเปิด URL `https://campong.co.th/projects/pasadhi/payment?plan=<starter|pro|team|enterprise>&source=pasadhi-work&v=1.1.0` และหน้าเว็บจะเลือกแพ็กเกจนั้นให้อัตโนมัติ
