# PASADHI Work

`pasadhi-work` เป็นหน้าต่างสำหรับคุยกับโมเดล ทำงานกับไฟล์ และสร้างสื่อ ส่วน `pasadhi-cli` เรียกใช้ความสามารถเดียวกันจาก command line เปิด **ตั้งค่าในเครื่อง** ใน GUI เพื่อจัดการโควตาทรัพยากรบนเครื่องนี้

## เปิดและปิดแอป

เปิด **pasadhi-work** เพื่อใช้หน้าต่างแอป WebView บนเครื่อง ตัวแอปฟังบน IPv4 loopback และสร้าง token ใหม่ทุกครั้ง **ปิดแอป** จะหยุดบริการบนเดสก์ท็อป
Windows 11 ใช้ system acrylic เมื่อ DWM รองรับ โดยต้องมี WebView2 Runtime และ macOS ใช้ WKWebView กับ vibrancy
Linux ใช้ GTK/WebKitGTK และความโปร่งใสขึ้นกับ compositor ส่วน Android ใช้ WebView และ window blur บน Android 12 ขึ้นไปเมื่อระบบเปิดไว้

ในหน้า **ตั้งค่าในเครื่อง** เลือก **ชื่อโมเดล Ollama** จากโมเดลที่ติดตั้งไว้ในคลังของ Ollama (`OLLAMA_MODELS` หรือ `~/.ollama/models`) หากเพิ่งติดตั้งโมเดลให้กด **โหลดรายการใหม่** การอ่านรายการทำได้แม้พัก Share Resource

ค่า **GPU (%)** ใน Share Resource กำหนดสัดส่วน VRAM ที่เสนอแชร์ โดยเริ่มที่ 0% ในการตั้งค่าใหม่ ตัวรันงาน AI ใน Work รุ่นนี้ใช้ CPU และยังไม่รองรับการบังคับโควตา GPU หรือ NPU
ปรับเปอร์เซ็นต์ CPU, RAM และ GPU ด้วยแถบเลื่อนหรือช่องตัวเลข แล้วกด **บันทึกการตั้งค่า** รุ่นและสเปกย่อใต้แต่ละหัวข้อมาจากระบบปฏิบัติการและไดรเวอร์บนเครื่อง

หน้าต่างมีปุ่ม **−** สำหรับย่อ **⛶** สำหรับเต็มจอ และ **×** สำหรับปิดที่มุมขวาบน บนเดสก์ท็อปใช้พื้นที่ Workspace ด้านบนเพื่อลากหน้าต่าง ลากขอบหรือมุมเพื่อปรับขนาดได้ และกด F11 เพื่อสลับเต็มจอหรือ Esc เพื่อออกจากเต็มจอ เปิดกลับหลังย่อจากไอคอน PASADHI ใน system tray หรือแถบเมนู หากระบบไม่มี tray backend ให้เปิดกลับจาก taskbar หรือ Dock ตามปกติ ส่วน Android เปิดกลับจากการแจ้งเตือนเมื่ออนุญาต หรือจากหน้ารวมแอปล่าสุด
fallback ใช้โทนกระจกขาวเทาเดิมในพื้นที่ที่ระบบไม่รองรับ หากต้องการเปิดในเบราว์เซอร์โดยตรงให้ใช้ `--browser`

ผลภาพและวิดีโอแสดงในแอปพร้อมปุ่มดาวน์โหลด ไฟล์ชั่วคราวจะถูกลบเมื่อปิดแอป ให้ดาวน์โหลดผลที่ต้องการเก็บก่อนปิด

### โมเดลและ Worker บน Pasadhi VPS

เปิด Docker Engine หรือ Docker Desktop โหมด Linux containers แล้วไปที่ **ตั้งค่าในเครื่อง → โมเดลสำหรับ Pasadhi VPS** เพื่อกด **Install** และ **Activate** แอปใช้ Docker บนเครื่องผ่าน Unix socket หรือ Windows named pipe จัดเก็บโมเดลใน volume ของ PASADHI และใช้ CPU/RAM ตาม Share Resource

Install ดาวน์โหลดอิมเมจและโมเดลที่เลือกจากรายการที่เผยแพร่ ส่วนแชตใช้คอนเทนเนอร์แบบตัดเครือข่าย (`--network none`) และเรียก Ollama ผ่าน loopback ภายในคอนเทนเนอร์ โมเดลยังอยู่ใน volume หลังจบงาน

หน้า **Worker List** อ่านรายชื่อและทรัพยากรผ่าน Coordinator ด้วย PQC เมื่อกำหนด `pqc-client.json` คิวงาน CPU เป็นส่วนแยกจากแชตและใช้ชนิดงานที่ระบบรองรับตาม [คู่มือ PQC](PQC-TRANSPORT.th.md)

### กลุ่ม Worker และการอัปเดต

เพิ่มโปรไฟล์กลุ่มที่ได้รับอนุญาตในโฟลเดอร์ตั้งค่า PASADHI ที่ `pqc-groups/<group>.json` โดยใช้รูปแบบเดียวกับ PQC Client และพาธ absolute สำหรับใบรับรอง เมนู **Worker List → ค้นหากลุ่ม** ตรวจกลุ่มที่ตั้งไว้และนับ Worker ออนไลน์ผ่าน Coordinator กด **Join** เพื่อใช้โปรไฟล์ หรือ **Exit group** เพื่อหยุดอ่านและส่งงานผ่านกลุ่มนั้น การออกจากกลุ่มมีผลกับ Work บนเครื่องนี้

เมนู **Update** ตรวจ stable release จาก GitHub และเปิดให้ดาวน์โหลดเฉพาะรุ่นที่ใหม่กว่า Work ตรวจ SHA-256 ก่อนให้เปิดใช้ บน Windows แพ็กเกจ ZIP จะเปิดแอปรุ่นใหม่จากอีกโฟลเดอร์ ส่วน Linux, macOS และ Termux จะแสดงตำแหน่งไฟล์ที่ดาวน์โหลดและตรวจแล้ว

แพตช์ UI ใช้ asset `PASADHI-<version>-ui-patch.zip` ที่มีเพียง `manifest.json` และ `work.css` ใน manifest ระบุ `base`, `version` และ `files.work.css` เป็น SHA-256 ของ CSS ใช้รุ่นเต็มสำหรับการแก้โค้ด ปุ่ม **ข้ามรุ่นนี้** เก็บการแจ้งเตือนไว้เป็นไอคอนเล็กใน Work

สร้างแพตช์สำหรับรุ่นที่รองรับด้วย `python scripts/build_ui_patch.py <base> <version>` แล้วแนบ ZIP กับ GitHub Release รุ่นตรงกัน

## ตั้งค่าโมเดลและอุปกรณ์

ในหน้า **Assistant** เลือก **Local task** เพื่อสลับระหว่างแชต, Stable Diffusion 1.5 สำหรับภาพ PNG และ Wan 2.1 1.3B สำหรับวิดีโอ MP4 ประมาณ 3 วินาที พิมพ์ prompt แล้วกด **Send** กด **Check media models** เพื่อตรวจว่ามีไฟล์และโหนดครบใน ComfyUI บนเครื่อง

| โมเดล | ไฟล์ที่ ComfyUI ต้องเห็น |
| --- | --- |
| Stable Diffusion 1.5 | `models/checkpoints/v1-5-pruned-emaonly.safetensors` |
| Wan 2.1 1.3B | `models/diffusion_models/wan2.1_t2v_1.3B_fp16.safetensors`, `models/text_encoders/umt5_xxl_fp8_e4m3fn_scaled.safetensors`, `models/vae/wan_2.1_vae.safetensors` |

แพ็กเกจมี workflow และตัวเลือกโมเดล ติดตั้ง ComfyUI และไฟล์น้ำหนักแยกก่อนใช้งาน [ไฟล์ Stable Diffusion 1.5](https://huggingface.co/stable-diffusion-v1-5/stable-diffusion-v1-5/blob/main/v1-5-pruned-emaonly.safetensors) · [ไฟล์ Wan 2.1](https://comfyanonymous.github.io/ComfyUI_examples/wan/)

- **ข้อความและโค้ด** ติดตั้ง Ollama และดาวน์โหลดโมเดลไว้ก่อน ให้ ollama.exe อยู่ใน PATH ของแอป PASADHI จะเปิด Ollama instance ของงานเอง เลือก Workspace และกรอกชื่อโมเดลที่รองรับ tool calling ตัว agent อ่านไฟล์ข้อความที่รองรับภายใน workspace และเสนอ diff ให้ตรวจทีละไฟล์ก่อนเขียน [Ollama Chat API](https://docs.ollama.com/api/chat)
- **ภาพและกล้อง** ใช้ **Attach image** หรือ **Camera** แล้วส่ง prompt ไปยังโมเดลที่รองรับภาพ การส่งภาพใช้โหมดวิเคราะห์ภาพ ส่วนการแก้ไฟล์ให้ส่งข้อความโดยถอดภาพออกด้วย **Clear chat**
- **พิมพ์ด้วยเสียง** ติดตั้ง FFmpeg และ whisper-cli พร้อมโมเดล Whisper GGML ในเครื่อง ระบุพาธโมเดลใน **ตั้งค่าในเครื่อง** และเปิด Share Resource จากนั้นกด **พิมพ์ด้วยเสียง** อนุญาตให้เบราว์เซอร์ใช้ไมค์ และกดอีกครั้งเพื่อถอดเสียง รอบหนึ่งอัดได้สูงสุด 60 วินาที เสียงส่งผ่าน loopback ไปยัง Whisper ที่รันบนเครื่อง
- **คำสั่งเสียง** พูดคำสั่งเดี่ยว ๆ เช่น “ขึ้นบรรทัดใหม่” “เว้นวรรค” “จุลภาค” “จุด” หรือ “เครื่องหมายคำถาม” ข้อความและเครื่องหมายจะแทรกที่เคอร์เซอร์เพื่อให้ตรวจแก้ก่อนส่ง ส่วน **ไฟล์เสียง** จะแทรกข้อความที่ถอดได้ตามเดิม [whisper.cpp](https://github.com/ggml-org/whisper.cpp)
- **อุปกรณ์** หน้า Work เลือกกล้องและไมโครโฟนเริ่มต้นของเครื่องผ่านเบราว์เซอร์โดยอัตโนมัติ อนุญาตเมื่อกดใช้ครั้งแรกเพื่อดูรายชื่อและสลับอุปกรณ์ได้ใน **ตั้งค่าในเครื่อง** ส่วน CLI ใช้ชื่ออุปกรณ์ FFmpeg เช่น DirectShow บน Windows, AVFoundation บน macOS หรือ V4L2/PulseAudio บน Linux [FFmpeg Devices](https://ffmpeg.org/ffmpeg-devices.html)
- **สร้างภาพหรือวิดีโอ** ติดตั้ง ComfyUI และกำหนดตำแหน่งโปรแกรมตามด้านล่าง ใช้ workflow ที่เชื่อถือได้และใช้โมเดล/โหนดภายในเครื่อง ตั้งค่า text input ที่ต้องการให้เป็น `{{PASADHI_PROMPT}}` แล้ว export เป็น API workflow JSON เลือก workflow ที่มี output node บันทึกชนิดไฟล์ตรงกับปลายทาง เช่น PNG หรือ MP4 ในแท็บ **Image & Video** [ComfyUI Server API](https://docs.comfy.org/development/comfyui-server/comms_routes)
- **Short clip** ใช้ **Create short MP4 from image** แปลงภาพนิ่งเป็นวิดีโอ 8 วินาทีผ่าน FFmpeg หากต้องการสร้างภาพเคลื่อนไหวจาก prompt ให้เลือก workflow วิดีโอใน ComfyUI

ตัวอย่างคำสั่ง เปลี่ยนชื่อโมเดลและ path ให้ตรงกับเครื่อง

```sh
pasadhi-cli --version
pasadhi-cli chat "ปรับโค้ดใน README.md" --model PATH_TO_INSTALLED_MODEL_NAME --workspace .
pasadhi-cli chat "อธิบายภาพนี้" --model PATH_TO_VISION_MODEL_NAME --image frame.jpg
pasadhi-cli transcribe voice.wav --model ggml-small.bin --language th
pasadhi-cli generate "ภาพสวนในตอนเช้า" --workflow image-api.json result.png
pasadhi-cli generate "ภาพสวนตอนเช้าที่มีใบไม้ไหว" --workflow video-api.json result.mp4
pasadhi-cli clip result.png short.mp4 --seconds 8
```

เมื่อใช้แพ็กเกจจากซอร์ส เรียก CLI ด้วย `python3 work_cli_launcher.py` บน Windows เรียก `./pasadhi-cli.exe` ใน PowerShell จากโฟลเดอร์ release และเปิด `pasadhi-work.exe` สำหรับ GUI

| ระบบ | วิธีเปิด |
| --- | --- |
| Windows | เปิด `pasadhi-work.exe` หรือรัน `pasadhi-cli.exe` ใน Terminal |
| Linux | แตกไฟล์ native แล้วเปิด `pasadhi-work` จาก desktop session หรือรัน `pasadhi-cli` |
| macOS | เปิด `pasadhi-work.app` หรือรัน `pasadhi-cli` บิลด์สำหรับแจกภายในต้องผ่านขั้นตอนการลงนามและ notarization ตามที่เครื่องปลายทางกำหนด |
| Linux / macOS จากซอร์ส | ติดตั้ง Python 3.10+ พร้อม Tkinter แตกไฟล์ source แล้วรัน `sh PASADHI.command` จากโฟลเดอร์ที่แตกไฟล์ |
| Android | ติดตั้ง APK ของ PASADHI Work แล้วเปิด backend ผ่าน Termux |

แอปเดสก์ท็อปมีปุ่ม **เปิดการแชร์** / **ปิดการแชร์** บันทึกสถานะและใช้โควตาเดิมเมื่อเปิดแชร์อีกครั้ง
กด **เปิดแดชบอร์ด** เพื่อตั้งโควตา หากพอร์ต 8765 ถูกใช้โดย PASADHI รุ่นก่อน ให้ปิด instance เดิมก่อน

## ใช้ Share Resource รัน AI

เปิด **ตั้งค่าในเครื่อง** แล้วเปิดการแชร์ กำหนด CPU และ RAM ให้มากกว่า 0
บน Windows งาน Chat, Vision, Generate และถอดเสียงเริ่มเป็นโปรเซสของ PASADHI ภายใต้ Windows Job Object
เพดาน CPU เป็นเปอร์เซ็นต์ของ CPU ทั้งเครื่อง และเพดาน RAM เป็น committed memory รวมของโปรเซสงานและลูก
มีงาน AI ได้ครั้งละหนึ่งงานต่อโฟลเดอร์การตั้งค่า เมื่อปิดแชร์หรือเปลี่ยนโควตา งานจะหยุดและเริ่มใหม่ได้ตามโควตาใหม่
รุ่นนี้ใช้ CPU สำหรับ AI และยังเปิดโควตา GPU, ดิสก์ และแบนด์วิดท์ระดับงานไม่ได้
มีตัวบังคับโควตา AI เฉพาะ Windows ส่วนการจับภาพและแปลงคลิปด้วย FFmpeg เป็นเครื่องมือ local แยกต่างหาก

หากใช้ ComfyUI ให้ตั้ง **PASADHI_COMFY_MAIN** เป็น path ของ **main.py** และ
**PASADHI_COMFY_PYTHON** เป็น Python executable ใน environment ของ ComfyUI ก่อนเปิดแอป
PASADHI จะเปิดบริการเฉพาะบน loopback ของงานและตรวจ PID ของ listener
ใช้ workflow ที่ประกอบด้วยโหนด built-in และ weights ในเครื่อง

## โหมดแยกเครื่อง

บริการฟังเฉพาะ `127.0.0.1` แดชบอร์ดแสดงเฉพาะทรัพยากรของเครื่องนี้ และเครื่องมือ Shell, SSH, Docker และ Kubernetes ถูกปิดจากหน้าแอป โหมดนี้ยุติการประมวลผลร่วมกันระหว่าง worker ผ่าน PASADHI

**Worker Firewall** มีไว้ export กฎสำหรับ Linux gateway เลือกอินเทอร์เฟซ worker ตามเครื่องจริงและคง `rules: []` หากต้องการบล็อกทราฟฟิก IP ทุกทิศทางผ่านอินเทอร์เฟซ worker ที่จัดการ ตรวจไฟล์ด้วย `sudo nft --check -f pasadhi-worker.nft` ก่อนโหลดด้วย `sudo nft -f pasadhi-worker.nft` บน gateway ควบคุมทุกเส้นทางระหว่างเครื่องด้วย host firewall และแยก VLAN/โซนเครือข่ายหากเครื่องมีทางเชื่อมระดับ L2 โดยตรง รวม IPv4 และ IPv6 และยกเลิก proxy หรือ tunnel เดิมที่เผยแพร่พอร์ตของ PASADHI

## Share Resource · HDD / SSD และ Vault

ตั้ง **HDD / SSD (%)** แล้วบันทึก Work คำนวณจากพื้นที่ว่างบนโวลุ่มที่เก็บการตั้งค่า เมื่อกด **จองพื้นที่ดิสก์** บน Windows จะสร้าง `pasadhi-share.vhdx` แบบ fixed ผ่าน Windows Virtual Disk API ส่วน Linux จะจองบล็อกด้วย `posix_fallocate` เมื่อระบบไฟล์รองรับ แอปแสดงพาธและขนาดที่จองแล้ว การพักแชร์หยุดเสนอพื้นที่แก่ Coordinator โดยเก็บไฟล์ดิสก์ไว้

บน Windows เปิด VHDX ที่แอปแสดงใน Disk Management เพื่อ attach จากนั้นตั้งค่าเฉพาะดิสก์เสมือนใหม่และฟอร์แมตเป็น NTFS ก่อนใช้งานครั้งแรก Work สร้างเฉพาะไฟล์ VHDX จึงใช้สิทธิ์ผู้ดูแลระบบของ Windows สำหรับขั้นตอน attach และฟอร์แมตตามที่ระบบกำหนด

ให้บันทึกผลจาก `pasadhi-pqc -vault seal` ลงไดรฟ์เสมือนเพื่อเก็บไฟล์แบบเข้ารหัส Vault ใช้ ML-KEM-768 สร้างกุญแจร่วมสำหรับแต่ละไฟล์ แล้วเข้ารหัสและยืนยันความถูกต้องด้วย AES-256-GCM ตัวอย่างเมื่อ VHDX ถูก mount เป็น `X:`:

```powershell
pasadhi-pqc -vault init -key C:/private/pasadhi-vault
pasadhi-pqc -vault seal -key C:/private/pasadhi-vault.public -input C:/source/report.pdf -output X:/report.pdf.psdi
pasadhi-pqc -vault open -key C:/private/pasadhi-vault.private -input X:/report.pdf.psdi -output C:/restore/report.pdf
```

สร้างโฟลเดอร์กุญแจส่วนตัวไว้บนพื้นที่ที่บัญชีอื่นเข้าไม่ถึงและสำรองกุญแจไว้ก่อนใช้งาน การเข้ารหัสครอบคลุมเนื้อหาในไฟล์ `.psdi` ส่วนชื่อไฟล์และโครงสร้าง VHDX ยังอ่านได้ คำสั่งถอดรหัสจะสร้างไฟล์ใหม่ที่พาธที่ระบุ

## แอป Android และ backend Termux

ใน Termux ติดตั้ง Python และ unzip จากนั้นแตก ZIP ใน home ของ Termux แล้วเปิดบริการ เช่น เมื่อดาวน์โหลด ZIP ลงใน Downloads

```sh
pkg install python unzip
termux-setup-storage
version=0.2.23
mkdir -p "$HOME/pasadhi-$version"
cd "$HOME/pasadhi-$version"
unzip "$HOME/storage/downloads/PASADHI-$version-android-termux.zip"
sh pasadhi-work.sh
```

ติดตั้ง APK ของ PASADHI Work ก่อนเปิด backend เมื่อ Termux เปิดหน้าต่างแอป ให้ยืนยัน session และคง Termux ไว้ขณะใช้งาน กด Ctrl+C ใน Termux เพื่อหยุดบริการ ส่วนงาน AI ที่บังคับโควตายังรองรับเฉพาะ Windows
APK แบบ debug สร้างได้จากโฟลเดอร์โปรเจกต์ด้วย `gradle -p android :app:assembleDebug` โดยใช้ JDK 17, Gradle 8.9 และ Android SDK 35

## สร้างแพ็กเกจ

บนเครื่องที่ตรงกับระบบปลายทาง ติดตั้ง Python 3.10+ พร้อม Tkinter จากนั้นรัน

```sh
python -m pip install pyinstaller psutil pywebview==6.2.1 pystray==0.19.5
python scripts/build_desktop.py native
python scripts/build_desktop.py source
```

ผลลัพธ์อยู่ใน `output/releases` คำสั่ง `source` สร้างแพ็กเกจสำหรับ Linux, macOS และ Android Termux จากระบบใดก็ได้
GitHub Actions workflow ชื่อ **build** สร้างไฟล์ native บน runner ของแต่ละระบบ และเก็บแพ็กเกจจากการรัน workflow ไว้ใน Artifacts

สำหรับ Linux ติดตั้ง GTK 3, WebKitGTK 4.1 และ Python bindings PyGObject/Pycairo ก่อนสร้าง native build การซ่อนลง tray ต้องใช้เดสก์ท็อปที่แสดง AppIndicator หรือไอคอน tray ได้ ดูรายการแพ็กเกจใน workflow build ของโปรเจกต์

## PSDI Directory PoC (v0.2.24)

หน้า **ตั้งค่า → Share Resource → PSDI Vault** เปิดให้สร้างกุญแจ สร้าง PSDI จากโฟลเดอร์ และกู้คืนไปยังโฟลเดอร์ใหม่ โดยกรอกพาธสัมพัทธ์กับ Workspace หรือใช้ CLI ต่อไปนี้:

```powershell
pasadhi-pqc -vault pack -key C:/private/pasadhi-vault.public -input C:/workspace/documents -output C:/workspace/documents.psdi
pasadhi-pqc -vault unpack -key C:/private/pasadhi-vault.private -input C:/workspace/documents.psdi -output C:/workspace/restored
```

ชื่อและโครงสร้างโฟลเดอร์อยู่ใน payload ที่เข้ารหัส ชื่อไฟล์คอนเทนเนอร์และขนาดภายนอกยังสังเกตได้ ตัวต้นแบบใช้ snapshot ทั้งโฟลเดอร์และเผยแพร่ผลเมื่อผ่านการตรวจความถูกต้องครบถ้วน จึงยังไม่มีไดรฟ์เลตเตอร์ การแก้บล็อกแบบสุ่ม journal หรือการตรวจ rollback ข้าม snapshot ใช้ปลายทางกู้คืนในพื้นที่ที่เชื่อถือได้เพราะโฟลเดอร์กู้คืนมีข้อมูล plaintext

ไฟล์ใหม่ใช้สกุล `.psdi` ตัวอ่านยังเปิดไฟล์ `.psdx` เดิมที่สร้างด้วย Pasadhi ได้ตามโหมดเดิม โดยตรวจ magic และความถูกต้องของข้อมูลจากเนื้อหาไฟล์


## แชตพร้อมหน่วยความจำส่วนตัว (v0.2.25)

เปิดตัวเลือก **จดจำแชตแบบเข้ารหัสในเครื่อง (VPS)** เมื่อต้องการให้ Work บันทึกบางส่วนของคำถามและคำตอบไว้ใช้ข้ามการเปิดแอป Work เก็บย้อนหลังได้สูงสุด 32 รายการต่อ Workspace และค้นคืนได้ไม่เกิน 3 รายการต่อคำถาม ด้วยดัชนีเวกเตอร์อักขระที่สร้างในเครื่อง ตัวเลือกเริ่มต้นเป็นปิด แยกข้อมูลจากงานที่ส่งไปยัง Worker และปิดเครื่องมืออ่านหรือเขียนไฟล์ในโหมดนี้

ทั้งดัชนีและข้อความอยู่ในไฟล์ .psdi ภายในโปรไฟล์ระบบปฏิบัติการของผู้ใช้ เข้ารหัสด้วย ML-KEM-768, HKDF-SHA-256 และ AES-256-GCM การค้นคืนและการส่งไปยังคอนเทนเนอร์ VPS ที่ปิดเครือข่ายใช้หน่วยความจำของโปรเซส กุญแจอยู่ในโปรไฟล์เดียวกัน จึงอาศัยการควบคุมสิทธิ์ของระบบปฏิบัติการและความปลอดภัยของเครื่อง ปุ่ม **ล้างหน่วยความจำ Workspace** แทนที่ข้อมูลปัจจุบันด้วยคลังเปล่าที่เข้ารหัส ผลไม่ได้ครอบคลุมสำเนาสำรองหรือ snapshot ของระบบไฟล์

แค็ตตาล็อก VPS รุ่นนี้ปักหมุด **`pasadhi/pasadhi-v1`** (`ollama run pasadhi/pasadhi-v1`) ไว้เป็นโมเดลหลักลำดับแรกเสมอในแค็ตตาล็อก PQC (`ai_model_list.csv`, **60 รุ่น**) และเพิ่ม DeepSeek R1, Llama, Phi, Mistral, gpt-oss และ OpenThai นอกเหนือจาก Qwen และ Gemma ไฟล์โมเดลมาจากผู้เผยแพร่และดาวน์โหลดเมื่อติดตั้ง การรันโมเดลใช้ Docker/Ollama บนเครื่อง และอัปเดตรายการที่ลงนาม PQC จาก GitHub ได้เมื่อผู้ใช้กดอัปเดต โมเดลขนาดใหญ่ต้องใช้ RAM ตามสเปกของผู้เผยแพร่


## สถาปัตยกรรมหลายภาษาตามหลักฐานงานวิจัย (v1.0.0)

PASADHI v1.0.0 ปรับโครงสร้างเป็นสถาปัตยกรรมหลายภาษาโดยเลือกภาษาที่ทำงานได้ดีที่สุดในแต่ละหน้าที่ตามผลวัดในเอกสารวิจัยของโครงการ ([แผนผังสถาปัตยกรรมและงานวิจัยอ้างอิง](ARCHITECTURE-v1.0.md)):

- **Core จัดการทรัพยากร, คิวแบบจำกัดขนาด และ Worker Compute (`core/rust` -> `pasadhi-core`):** พัฒนาด้วย **Rust** (stdlib ล้วน ไม่มี dependency ภายนอก) ตามผล [Programming Language Benchmark v1.0](../paper/PASADHI-Programming-Language-Benchmark-v1.0.pdf) (ใช้ RAM ต่ำสุด 5.02 MiB, คิว 56.84 MiB เทียบ Go 118.81 MiB) และ [Solution Paper v1.1](../paper/SOLUTION.md) (คิวแบบ back-pressure และน้ำหนักผลกระทบ CPU 98% / GPU 42.2%)
- **Coordinator, PQC Transport และคลัง `.psdi` (`transport/pqc` -> `pasadhi-pqc`):** ใช้ **Go** ปรับจูน `GOGC=50` (ลด Peak RAM ลง 23.6% คงค่า p95 ต่ำสุด 673 ms และรองรับ `X25519MLKEM768` / `ML-KEM-768` ตาม [PSDI White Paper v1.2](../paper/PSDI-White-Paper-v1.2.pdf)) พร้อมส่งต่องานคำนวณให้ Rust core ได้เมื่อติดตั้งไบนารี
- **Native Matrix Kernel (`core/cpp` -> `pasadhi-kernel`):** พัฒนาด้วย **C++20** สำหรับงานคูณเมทริกซ์แบบแบ่งบล็อก `f32`/`int8` พร้อม self-test ตาม [Solution Paper v1.1](../paper/SOLUTION.md) และ [Docker Fleet Benchmark](../output/pdf/PASADHI-docker-fleet-benchmark.pdf)
- **แอปเดสก์ท็อป Work, VPS โมเดลไทย และการรายงานผล (`app/`):** คง **Python + WebView2** สำหรับเชื่อม UI/VPS/เสียง/สื่อ และยึดหลักแยกอัตราสำเร็จจริงออกจากข้อผิดพลาดและ p95 ตาม [Fireworks Full White Paper v1.1](../paper/fireworks-v1.1/FULL_WHITE_PAPER_v1.1.md) พร้อมปรับโทนสี UI ให้เข้มและคมชัดขึ้นรับการปรับ Major Version 1.0.0 และเพิ่มแค็ตตาล็อกโมเดลภาษาไทย (**OpenThaiGPT**, **Typhoon**, **Pathumma**, **ThaiLLM**, **THaLLE**) สำหรับรันออฟไลน์ใน Docker/Ollama VPS อ่านสรุปฉบับเต็มเฉพาะฟีเจอร์ที่มีจริงในรุ่นนี้ได้ที่ [PASADHI v1.0 White Paper](../paper/PASADHI-v1.0-White-Paper.pdf)


## Hybrid Number-System Core (v1.1.0)

รุ่น **v1.1.0** ต่อยอดสถาปัตยกรรมหลายภาษาด้วย **ระบบเลขผสม (Hybrid Number-System Core)** เพื่อรีดประสิทธิภาพสูงสุดบนคอมพิวเตอร์รุ่นเก่าและคงมาตรฐานความปลอดภัย PQC ([รายละเอียดการออกแบบ](HYBRID-NUMBER-SYSTEM-v1.1.md) · [White Paper v1.1](../paper/PASADHI-v1.1-White-Paper.pdf)):

- **L3 Scheduler & โควตาทรัพยากร — Fixed-Point Sexagesimal (`i64 × 60^4 = 12,960,000`):** แบ่งงาน/โควตา/เวลาให้ `2, 3, 4, 5, 6, 10, 12, 15, 20, 30, 60` Workers ลงตัวเป๊ะ (`drift = 0`) เร็วกว่า `double` 3.1×–3.6× บนทั้งเครื่อง SSE2 เก่าและ AVX2
- **L4 ค้นคืนความจำส่วนตัว — Bit-Sliced Trit (512-trit POPCNT):** Rust `pasadhi-core trit-recall` เข้ารหัสข้อความไทย/อังกฤษเป็นเวกเตอร์ 128 ไบต์และคำนวณความคล้ายผ่าน `AND`/`OR` + `POPCNT` ใน RAM ล้วน ๆ
- **L4 Matrix Kernel — Balanced Ternary Trit (`LUT-5` / `POPCNT`) + Binary (`f32`/`int8`):** C++20 `pasadhi-kernel` เพิ่ม `gemv-trit-lut5` (ลด RAM 5× ชนะ INT8 บน SSE2 เก่า) และ `gemv-trit-popcnt` (119.7 GOPS, เร็วกว่า AVX2 INT8 5.3×) ควบคู่กับ `Q4_K_M`/`INT8` สำหรับโมเดลไทยปกติ
- **L1/L2/L5 ความปลอดภัย — Binary PQC (Go `GOGC=50`):** คง `TLS 1.3 X25519MLKEM768`, `ML-KEM-768` และ `.psdi` RAM-only vault เป็นฐาน 2 ล้วนตามมาตรฐานสากล

## โมเดลแยกตาม Bot และ Workspace ที่จำค่า

- หน้า AI Bots เลือกโมเดลของ Bot แต่ละตัวจากรายการที่ติดตั้ง หรือเลือกใช้โมเดลกลางได้ ค่านี้บันทึกแยกถาวร รวมทั้ง Bot ลอยนอกแอปและภารกิจทีม
- คลัง AI Models กลางในหน้าเดียวกันมีปุ่ม Install และรีเฟรช ใช้รายชื่อที่อนุญาตเดิม การรัน Bot ไม่เปลี่ยนโมเดลกลาง
- Workspace เริ่มต้นอยู่ที่ `%USERPROFILE%\PASADHI_Workspace` บน Windows และ `~/PASADHI_Workspace` บน Linux/macOS ใช้ home ของผู้ใช้จริงตาม OS
- หากตั้งค่า path เอง จะโหลดค่าที่บันทึกไว้ก่อนเสมอ ไม่มีการย้ายไฟล์เก่าให้อัตโนมัติ หากหาโฟลเดอร์ไม่พบจะแจ้งให้แก้ path แทนการทำงานในโฟลเดอร์ config

## รายการกลุ่มใน Worker List

โปรไฟล์ที่บันทึกไว้จะแสดงเป็นการ์ดเสมอ รวมกับกลุ่มที่พบจาก LAN. การค้นหาไม่พบประกาศหรือ Coordinator timeout ไม่ได้ลบโปรไฟล์. อ่านสถานะแต่ละการ์ดและกดลองเชื่อมต่อใหม่ได้. หาก TCP 9443 timeout ต้องตรวจ Coordinator/เส้นทางเครือข่าย/ไฟร์วอลล์แยกต่างหาก; การมีโปรไฟล์หรือพบประกาศไม่ได้ยืนยันว่า TCP ใช้งานได้.
