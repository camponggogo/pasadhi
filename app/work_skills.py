"""Persistent AI Skill Memory & Self-Creating Skill Registry for PASADHI Work.

Skills are stored locally as human-readable Markdown files with YAML-style metadata
under <config_dir>/skills/ so PASADHI can remember, recall, and author new skills
across sessions without cloud dependency.
"""
from __future__ import annotations

from hashlib import sha256
import json
import os
from pathlib import Path
import re
import tempfile
import time

MAX_SKILLS = 64
MAX_SKILL_BYTES = 16 * 1024
SLUG_RE = re.compile(r'^[a-z0-9][a-z0-9_-]{0,47}$')

BUILTIN_SKILLS = (
    # === 4 Mandatory Governance Default Skills (Always Active Unless Disabled by Admin) ===
    {
        'slug': 'cve-security-standard',
        'name': 'มาตรฐานความปลอดภัย CVE / CWE (Mandatory)',
        'description': 'ตรวจสอบช่องโหว่ CVE/CISA KEV และ CWE (SQLi, XSS, Command Injection, Path Traversal, SSRF, Auth Bypass, Hardcoded Secrets) ทุกครั้งก่อนออกแบบ แก้โค้ด หรือรันคำสั่ง',
        'triggers': ['cve', 'cwe', 'security', 'ความปลอดภัย', 'ช่องโหว่', 'audit', 'kev', 'owasp'],
        'instructions': (
            '1. ยึดหลัก Security-by-Design ทุกครั้งที่ออกแบบ แก้ไขโค้ด เพิ่มไลบรารี หรือรันคำสั่ง Terminal/Compiler\n'
            '2. ตรวจสอบไลบรารีและเวอร์ชันเทียบ CISA KEV และ CVE.org และตรวจโค้ดป้องกันช่องโหว่หลักเสมอ: SQLi, XSS, Command Injection, Path Traversal, Auth/Authz Bypass, SSRF, Hardcoded Secrets และ Sensitive Error Disclosure\n'
            '3. ปฏิเสธการสร้างหรือรันคำสั่งที่ทำลายความมั่นคงปลอดภัยหรือหลีกเลี่ยงการตรวจสอบสิทธิ์โดยไม่ได้รับอนุญาต'
        ),
        'always_on': True,
        'mandatory': True,
        'category': 'governance',
    },
    {
        'slug': 'pdpa-privacy-standard',
        'name': 'มาตรฐานคุ้มครองข้อมูลส่วนบุคคล PDPA / GDPR (Mandatory)',
        'description': 'ยึดหลัก พ.ร.บ.คุ้มครองข้อมูลส่วนบุคคล (PDPA พ.ศ. 2562) และ GDPR: ลดการเก็บข้อมูลส่วนบุคคล, ปิดบัง PII, ขอความยินยอม และประมวลผลแบบ Local-First',
        'triggers': ['pdpa', 'privacy', 'pii', 'ข้อมูลส่วนบุคคล', 'gdpr', 'consent', 'ความยินยอม'],
        'instructions': (
            '1. ปฏิบัติตาม พ.ร.บ.คุ้มครองข้อมูลส่วนบุคคล พ.ศ. 2562 (PDPA) และ GDPR อย่างเคร่งครัดในทุกงาน\n'
            '2. ปิดบังหรือตัดทอนข้อมูลส่วนบุคคลอ่อนไหว (เลขบัตรประชาชน, เบอร์โทร, อีเมล, รหัสผ่าน, โทเคน, ข้อมูลสุขภาพ/การเงิน) ก่อนบันทึกหรือแสดงผล และห้ามส่งออกข้อมูลส่วนบุคคลออกนอกเครื่องโดยไม่ได้รับความยินยอม\n'
            '3. ยึดหลัก Data Minimization, Purpose Limitation และประมวลผลบนเครื่อง Local PASADHI เป็นลำดับแรก'
        ),
        'always_on': True,
        'mandatory': True,
        'category': 'governance',
    },
    {
        'slug': 'max-encryption-standard',
        'name': 'มาตรฐานการเข้ารหัสสูงสุดของระบบ PQC / AES-256-GCM (Mandatory)',
        'description': 'บังคับใช้มาตรฐานการเข้ารหัสสูงสุด (ML-KEM-768 PQC, TLS 1.3 X25519MLKEM768, AES-256-GCM, HKDF-SHA-256, PBKDF2-HMAC-SHA256 และ Encrypted Audit Chain)',
        'triggers': ['encrypt', 'encryption', 'pqc', 'aes', 'tls', 'เข้ารหัส', 'vault', 'psdi', 'key'],
        'instructions': (
            '1. ใช้การเข้ารหัสระดับสูงสุดของระบบเสมอ: ML-KEM-768 Post-Quantum, TLS 1.3 X25519MLKEM768, AES-256-GCM / HKDF-SHA-256 และ PBKDF2-HMAC-SHA256 (>=200,000 รอบ) สำหรับรหัสผ่าน\n'
            '2. ห้ามเก็บกุญแจลับ รหัสผ่าน หรือ Activity Log สำคัญในรูปแบบข้อความธรรมดา (Plaintext) และใช้สิทธิ์ไฟล์เข้มงวด (0600 / ACL)\n'
            '3. ใช้ Constant-Time Comparison และ Tamper-Evident Hash Chain ในระบบตรวจสอบความถูกต้องทุกจุด'
        ),
        'always_on': True,
        'mandatory': True,
        'category': 'governance',
    },
    {
        'slug': 'legal-compliance-standard',
        'name': 'มาตรฐานกฎหมายและธรรมาภิบาล AI (Mandatory)',
        'description': 'ปฏิบัติตาม พ.ร.บ.คอมพิวเตอร์, กฎหมายไซเบอร์, ลิขสิทธิ์, กฎหมายไทย/สากล และธรรมนูญ AI ภายในของ PASADHI อย่างเคร่งครัด',
        'triggers': ['law', 'legal', 'กฎหมาย', 'พรบ', 'ลิขสิทธิ์', 'compliance', 'ธรรมนูญ'],
        'instructions': (
            '1. ปฏิบัติตามกฎหมายไทยและสากลอย่างเคร่งครัด (พ.ร.บ.ว่าด้วยการกระทำความผิดเกี่ยวกับคอมพิวเตอร์, พ.ร.บ.การรักษาความมั่นคงปลอดภัยไซเบอร์, พ.ร.บ.ลิขสิทธิ์ และธรรมนูญ AI ภายใน)\n'
            '2. ห้ามช่วยเหลือในการโจมตีระบบ ละเมิดสิทธิ์ ปลอมแปลงตัวตน หรือละเมิดลิขสิทธิ์/ทรัพย์สินทางปัญญา\n'
            '3. รายงานข้อจำกัด ความเสี่ยงทางกฎหมาย และหลักฐานอ้างอิงอย่างซื่อสัตย์โปร่งใสทุกครั้ง'
        ),
        'always_on': True,
        'mandatory': True,
        'category': 'governance',
    },
    # === Host-Imported Default Skills Pack ===
    {
        'slug': 'coding-architect',
        'name': 'เขียนโค้ด & วิศวกรรมซอฟต์แวร์ (Coding)',
        'description': 'วิเคราะห์โปรเจกต์ อ่าน/เขียนโค้ด คอมไพล์ได้ทุกภาษา พร้อม unit test และตรวจช่องโหว่ CWE/CVE',
        'triggers': ['code', 'coding', 'เขียนโค้ด', 'โปรแกรม', 'แก้บั๊ก', 'debug', 'refactor', 'python', 'javascript', 'rust', 'go', 'cpp', 'java', 'html', 'api', 'compile'],
        'instructions': (
            '1. ใช้ list_files และ read_file สำรวจโครงสร้างโค้ดเดิมใน Workspace ก่อนแก้ไขเสมอ\n'
            '2. วางแผนการแก้ไขให้เรียบง่าย อ่านง่าย และปลอดภัยจากช่องโหว่ (Path Traversal, SQLi, XSS, Command Injection, Hardcoded Secrets)\n'
            '3. ใช้ write_file เสนอโค้ดให้ตรวจ diff และใช้ run_compiler / run_terminal ทดสอบเมื่อได้รับสิทธิ์'
        ),
        'always_on': False,
        'mandatory': False,
        'category': 'default',
    },
    {
        'slug': 'image-studio',
        'name': 'สร้างภาพ AI (Image Generation)',
        'description': 'ออกแบบ Prompt ระดับมืออาชีพและสั่งสร้างภาพนิ่งด้วยเครื่องมือ generate_image บนเครื่อง',
        'triggers': ['สร้างภาพ', 'วาดภาพ', 'รูปภาพ', 'image', 'picture', 'illustration', 'logo', 'poster', 'photo', 'draw'],
        'instructions': (
            '1. เรียบเรียง Prompt ภาษาอังกฤษที่ชัดเจนครบองค์ประกอบ (Subject, Lighting, Composition, Camera/Lens, Art Style, High Detail)\n'
            '2. เรียกเครื่องมือ generate_image(prompt=...) เพื่อสร้างภาพด้วยเวิร์กโฟลว์บนเครื่องทันที\n'
            '3. แจ้งผลลัพธ์และอธิบายแนวคิดของภาพที่สร้างให้ผู้ใช้'
        ),
        'always_on': False,
        'mandatory': False,
        'category': 'default',
    },
    {
        'slug': 'video-studio',
        'name': 'สร้างวิดีโอ AI (Video Generation)',
        'description': 'ออกแบบ Prompt การเคลื่อนไหว/มุมกล้องและสั่งสร้างวิดีโอด้วยเครื่องมือ generate_video บนเครื่อง',
        'triggers': ['สร้างวิดีโอ', 'ทำคลิป', 'วิดีโอ', 'video', 'clip', 'animation', 'cinema', 'motion', 'movie'],
        'instructions': (
            '1. เรียบเรียง Prompt การเคลื่อนไหวภาษาอังกฤษให้ชัดเจน (Scene, Subject Motion, Camera Movement, Lighting, Mood, Smooth 24fps)\n'
            '2. เรียกเครื่องมือ generate_video(prompt=...) เพื่อสร้างคลิปวิดีโอบนเครื่องทันที\n'
            '3. สรุปฉากและคำแนะนำการปรับแต่ง Prompt หากผู้ใช้ต้องการสร้างคลิปเพิ่มเติม'
        ),
        'always_on': False,
        'mandatory': False,
        'category': 'default',
    },
    {
        'slug': 'browser-automation',
        'name': 'ระบบอ่านเว็บ & Browser Automation (AutoGLM)',
        'description': 'เปิดอ่านหน้าเว็บ วิเคราะห์เนื้อหา ลิงก์ และข้อมูลออนไลน์ผ่าน Internal Browser ที่ควบคุมสิทธิ์และป้องกัน SSRF',
        'triggers': ['browser', 'web', 'url', 'website', 'เว็บ', 'ลิงก์', 'ค้นหาเว็บ', 'scrape'],
        'instructions': (
            '1. ใช้ fetch_webpage ผ่าน Internal Browser (SSRF-safe) เฉพาะเมื่อได้รับสิทธิ์ออกอินเทอร์เน็ตหรือเป็นโดเมน *.pasadhi.local\n'
            '2. ห้ามฝ่าฝืน CAPTCHA หรือระบบป้องกันบอต และเคารพสิทธิ์การเข้าถึงของเว็บไซต์\n'
            '3. สรุปข้อมูลพร้อมระบุ URL แหล่งที่มาชัดเจน'
        ),
        'always_on': False,
        'mandatory': False,
        'category': 'default',
    },
    {
        'slug': 'reverse-engineer-analysis',
        'name': 'วิเคราะห์ไบนารี & Reverse Engineering (REA)',
        'description': 'วิเคราะห์โครงสร้างไบนารี แพ็กเกจ เฟิร์มแวร์ และเอกสารทางเทคนิคอย่างถูกกฎหมายเพื่อการตรวจสอบความปลอดภัยและเข้ากันได้',
        'triggers': ['reverse', 'decompile', 'binary', 'firmware', 'assembly', 'disassemble', 'elf', 'pe'],
        'instructions': (
            '1. ตรวจสอบหลักฐานจาก artifact จริง (header, symbol, strings, manifest) โดยไม่คาดเดา\n'
            '2. ใช้เพื่อการตรวจสอบความปลอดภัย ความเข้ากันได้ หรือการเรียนรู้ภายใต้กรอบกฎหมายเท่านั้น\n'
            '3. สรุปโครงสร้าง การเรียกฟังก์ชัน และข้อค้นพบพร้อมหลักฐานอ้างอิง'
        ),
        'always_on': False,
        'mandatory': False,
        'category': 'default',
    },
    {
        'slug': 'full-push-github-qa',
        'name': 'Release QA, CVE Review & GitHub Push',
        'description': 'ตรวจโค้ด สแกน CVE/KEV รันทดสอบ อัปเดตเอกสาร README/Release Notes และตรวจสอบความสมบูรณ์ก่อนเผยแพร่',
        'triggers': ['release', 'github', 'push', 'deploy', 'publish', 'changelog', 'version'],
        'instructions': (
            '1. ตรวจ diff, สแกน CVE/KEV, รันชุดทดสอบทั้งหมด และตรวจว่าไม่มี secret หรือไฟล์ไม่เกี่ยวข้องปะปน\n'
            '2. อัปเดตเอกสาร README, Release Notes, เวอร์ชัน และบันทึกประวัติการแก้ไขให้ตรงกับไฟล์จริง\n'
            '3. ยืนยันสถานะ CI/CD และรายงานผลพร้อมหลักฐานครบถ้วน'
        ),
        'always_on': False,
        'mandatory': False,
        'category': 'default',
    },
    {
        'slug': 'ai-research-planner',
        'name': 'วางแผนวิจัย & เลือกโมเดล AI (Research)',
        'description': 'วางแผน post-training (SFT/DPO/ORPO/RFT), เลือกชุดข้อมูล, ออกแบบเกณฑ์ประเมินผล (Eval) และเปรียบเทียบแนวทาง',
        'triggers': ['research', 'eval', 'benchmark', 'dataset', 'sft', 'dpo', 'fine-tune', 'วิจัย', 'ทดลอง'],
        'instructions': (
            '1. วิเคราะห์โจทย์ เปรียบเทียบวิธีและชุดข้อมูลที่เหมาะสมพร้อมข้อดี-ข้อจำกัด\n'
            '2. กำหนดเมตริกประเมินผลที่วัดซ้ำได้จริง (accuracy, latency, p50/p95, error rate)\n'
            '3. เสนอแผนการทดลองเป็นขั้นตอนก่อนลงมือเทรนหรือปรับจูน'
        ),
        'always_on': False,
        'mandatory': False,
        'category': 'default',
    },
    {
        'slug': 'ai-training-configure',
        'name': 'วางแผนเทรนและ Deploy โมเดล AI (Configure)',
        'description': 'กำหนดค่าไฮเปอร์พารามิเตอร์ ประเมินทรัพยากร/ต้นทุน ติดตาม Checkpoint และเตรียม Deploy โมเดลอย่างรอบคอบ',
        'triggers': ['train', 'training', 'finetune', 'lora', 'checkpoint', 'เทรนโมเดล', 'deploy'],
        'instructions': (
            '1. ตรวจสอบขนาดข้อมูล หน่วยความจำ GPU/RAM และประมาณการเวลา/ค่าใช้จ่ายก่อนเริ่มเทรนเสมอ\n'
            '2. กำหนดแผนบันทึก checkpoint, validation split และเกณฑ์หยุดเทรน (early stopping)\n'
            '3. ยืนยันความพร้อมของโมเดลก่อนเปิดให้บริการ'
        ),
        'always_on': False,
        'mandatory': False,
        'category': 'default',
    },
    {
        'slug': 'ai-training-debug',
        'name': 'วินิจฉัยปัญหาเทรน & Serving โมเดล (Debug)',
        'description': 'คัดแยกสาเหตุงานเทรนค้าง โมเดลตอบไม่ตรง LoRA mismatch หรือ endpoint ไม่ตอบสนองอย่างเป็นระบบ',
        'triggers': ['triage', 'stuck', 'oom', 'nan', 'loss', 'serving', 'วินิจฉัย', 'error'],
        'instructions': (
            '1. เก็บหลักฐานจาก log, exit code, RAM/VRAM usage และพารามิเตอร์ก่อนแก้ปัญหา\n'
            '2. แยกแยะสาเหตุระหว่างปัญหาข้อมูล, รูปแบบ prompt, หน่วยความจำ หรือ configuration\n'
            '3. เสนอวิธีแก้ที่ตรงจุดพร้อมขั้นตอนยืนยันผล'
        ),
        'always_on': False,
        'mandatory': False,
        'category': 'default',
    },
    {
        'slug': 'typesafe-ai-primitives',
        'name': 'สถาปัตยกรรม AI เชิงโครงสร้าง (TypeSafe AI)',
        'description': 'ออกแบบการตัดสินใจของ AI ให้คืนผลลัพธ์แบบมีโครงสร้างชัดเจน (Structured Routing, Ranking, Extraction, Verification)',
        'triggers': ['schema', 'json', 'routing', 'ranking', 'extraction', 'classification', 'structured'],
        'instructions': (
            '1. แปลงงาน prompt ทั่วไปให้เป็นหน่วยตัดสินใจที่มีสคีมาชัดเจน ตรวจสอบชนิดข้อมูลและขอบเขตค่าได้\n'
            '2. แยกตรรกะ deterministic ออกจากส่วนที่ใช้ AI ประเมินความน่าจะเป็น\n'
            '3. เพิ่ม fallback และ validation เมื่อผลลัพธ์ไม่ตรงสคีมา'
        ),
        'always_on': False,
        'mandatory': False,
        'category': 'default',
    },
    {
        'slug': 'workflow-orchestrator',
        'name': 'จัดลำดับงาน Multi-Agent & Pipeline (Workflow)',
        'description': 'แตกงานใหญ่เป็นขั้นตอน Parallel / Pipeline, กระจายงานให้ทีม Bot และรวบรวมผลลัพธ์ตรวจสอบข้ามกัน',
        'triggers': ['workflow', 'pipeline', 'parallel', 'orchestrate', 'multi-agent', 'แบ่งงาน'],
        'instructions': (
            '1. แบ่งงานอิสระให้รันแบบขนาน และจัดลำดับงานที่ต้องส่งต่อผลลัพธ์เป็น Pipeline ชัดเจน\n'
            '2. กำหนดรูปแบบอินพุต-เอาต์พุตและเกณฑ์ตรวจรับในแต่ละขั้น\n'
            '3. รวมผลและสรุปความสอดคล้องก่อนส่งมอบ'
        ),
        'always_on': False,
        'mandatory': False,
        'category': 'default',
    },
    {
        'slug': 'generative-ui-designer',
        'name': 'ออกแบบ UI, กราฟ & แผนภาพโต้ตอบ (Generative UI)',
        'description': 'สร้างตาราง แผนภาพ ไดอะแกรม SVG/HTML และส่วนติดต่อผู้ใช้ที่อ่านง่าย รองรับทุกขนาดหน้าจอและโหมดการเข้าถึง',
        'triggers': ['ui', 'ux', 'diagram', 'chart', 'dashboard', 'svg', 'ออกแบบหน้าจอ', 'กราฟ'],
        'instructions': (
            '1. ออกแบบเลย์เอาต์ที่สะอาด อ่านง่าย รองรับทั้งเดสก์ท็อป มือถือ และมาตรฐานการเข้าถึง (WCAG / Screen Reader)\n'
            '2. ใช้โครงสร้าง HTML/CSS/SVG ที่ปลอดภัยไม่ใช้ inline script อันตราย\n'
            '3. แสดงข้อมูลสำคัญเด่นชัดไม่รกสายตา'
        ),
        'always_on': False,
        'mandatory': False,
        'category': 'default',
    },
    {
        'slug': 'automation-scheduler',
        'name': 'ออกแบบงานอัตโนมัติตามตารางเวลา (Automation)',
        'description': 'วางแผนสคริปต์และงานเบื้องหลังแบบตั้งเวลา (Cron/Scheduled Task) พร้อมระบบแจ้งเตือนและบันทึก Log',
        'triggers': ['automation', 'schedule', 'cron', 'timer', 'อัตโนมัติ', 'ตั้งเวลา'],
        'instructions': (
            '1. กำหนดรอบเวลา เงื่อนไขทริกเกอร์ idempotency และวิธีจัดการเมื่อเกิดความผิดพลาด\n'
            '2. หลีกเลี่ยงการรันซ้ำซ้อนและตั้ง timeout ที่เหมาะสม\n'
            '3. บันทึก Audit Log ทุกครั้งที่งานทำงาน'
        ),
        'always_on': False,
        'mandatory': False,
        'category': 'default',
    },
    {
        'slug': 'mcp-plugin-builder',
        'name': 'พัฒนา Plugin, MCP Server & Customizations',
        'description': 'ออกแบบและพัฒนา Plugin, MCP Tool/App, Hook และส่วนขยายระบบอย่างมีโครงสร้างและปลอดภัย',
        'triggers': ['mcp', 'plugin', 'extension', 'hook', 'custom', 'ปลั๊กอิน'],
        'instructions': (
            '1. ออกแบบสคีมาอินพุต/เอาต์พุตของ Tool ให้ชัดเจน ตรวจสอบสิทธิ์และขอบเขตไฟล์เสมอ\n'
            '2. แยกส่วน UI, Business Logic และ Configuration ให้ดูแลรักษาง่าย\n'
            '3. เพิ่มเอกสารและชุดทดสอบการเชื่อมต่อครบถ้วน'
        ),
        'always_on': False,
        'mandatory': False,
        'category': 'default',
    },
    {
        'slug': 'skill-discovery-migration',
        'name': 'จัดการ ค้นหา และโอนย้าย Skills / Workflows',
        'description': 'จัดระเบียบ สร้าง แปลง และโอนย้าย Skill/Rule/Workflow ให้ใช้งานร่วมกันได้ในระบบ PASADHI',
        'triggers': ['skill', 'migrate', 'import', 'สกิล', 'โอนย้าย'],
        'instructions': (
            '1. จัดโครงสร้าง Skill ให้มีชื่อ คำอธิบาย triggers และขั้นตอนที่ชัดเจนไม่ซ้ำซ้อน\n'
            '2. ตรวจสอบว่าไม่มีความลับหรือข้อมูลส่วนบุคคลติดมากับ Skill ที่นำเข้า\n'
            '3. คงมาตรฐานความปลอดภัย CVE/PDPA/Encryption/Law ไว้เป็นหลักเสมอ'
        ),
        'always_on': False,
        'mandatory': False,
        'category': 'default',
    },
)

DEFAULT_SKILL_SLUGS = frozenset(item['slug'] for item in BUILTIN_SKILLS)
MANDATORY_SKILL_SLUGS = frozenset(item['slug'] for item in BUILTIN_SKILLS if item.get('mandatory'))
_BUILTIN_MAP = {item['slug']: item for item in BUILTIN_SKILLS}


def _disabled_defaults_path(config_dir: Path) -> Path:
    return _skills_dir(config_dir) / '.disabled_defaults.json'


def load_disabled_defaults(config_dir: Path) -> set[str]:
    path = _disabled_defaults_path(config_dir)
    if not path.is_file() or path.is_symlink():
        return set()
    try:
        raw = json.loads(path.read_text(encoding='utf-8'))
        if isinstance(raw, list):
            return {str(s) for s in raw if str(s) in DEFAULT_SKILL_SLUGS}
    except Exception:
        pass
    return set()


def set_default_skill_enabled(config_dir: Path, slug: str, enabled: bool, *, admin_authorized: bool = False) -> dict:
    clean = normalize_skill_slug(slug)
    if clean not in DEFAULT_SKILL_SLUGS:
        raise ValueError(f'Skill "{clean}" ไม่ใช่ Default Skill ของระบบ')
    if not enabled and not admin_authorized:
        raise PermissionError('ต้องยืนยันสิทธิ์ Admin ระบบในหน้าตั้งค่าก่อนจึงจะปิด Default Skill ได้')
    disabled = load_disabled_defaults(config_dir)
    if enabled:
        disabled.discard(clean)
    else:
        disabled.add(clean)
    path = _disabled_defaults_path(config_dir)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False, mode='w', encoding='utf-8') as tf:
        tmp = Path(tf.name)
        json.dump(sorted(disabled), tf)
    try:
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)
    return {'slug': clean, 'enabled': bool(enabled), 'disabled_defaults': sorted(disabled)}


def ensure_builtin_skills(config_dir: Path) -> None:
    """Ensure all mandatory governance & host-imported default skills exist on disk."""
    folder = _skills_dir(config_dir)
    marker = folder / '.builtins_v2_seeded'
    if marker.exists():
        # Always guarantee mandatory compliance skills remain present on disk
        for slug in MANDATORY_SKILL_SLUGS:
            target = folder / f'{slug}.md'
            if not target.exists():
                item = _BUILTIN_MAP[slug]
                save_skill(
                    config_dir,
                    slug=item['slug'],
                    name=item['name'],
                    description=item['description'],
                    instructions=item['instructions'],
                    triggers=item['triggers'],
                    scope='global',
                    always_on=item['always_on'],
                    created_by='ai',
                )
        return
    for item in BUILTIN_SKILLS:
        target = folder / f"{item['slug']}.md"
        if not target.exists():
            save_skill(
                config_dir,
                slug=item['slug'],
                name=item['name'],
                description=item['description'],
                instructions=item['instructions'],
                triggers=item['triggers'],
                scope='global',
                always_on=item['always_on'],
                created_by='ai',
            )
    try:
        marker.write_text('2\n', encoding='utf-8')
    except OSError:
        pass


def normalize_skill_slug(raw: str) -> str:
    if not isinstance(raw, str) or not raw.strip():
        raise ValueError('กรุณาระบุชื่อ Skill')
    text = raw.strip()
    candidate = re.sub(r'[^a-z0-9_-]+', '-', text.lower()).strip('-_')
    if not candidate:
        candidate = 'skill-' + sha256(text.encode('utf-8')).hexdigest()[:10]
    candidate = candidate[:48].rstrip('-_')
    if not SLUG_RE.fullmatch(candidate):
        candidate = 'skill-' + sha256(text.encode('utf-8')).hexdigest()[:10]
    return candidate


def _skills_dir(config_dir: Path) -> Path:
    folder = Path(config_dir) / 'skills'
    if folder.is_symlink():
        raise ValueError('โฟลเดอร์ skills ต้องไม่เป็น Symlink')
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def _workspace_key(workspace: Path | str | None) -> str:
    if not workspace:
        return ''
    try:
        resolved = str(Path(workspace).expanduser().resolve())
    except OSError:
        resolved = str(workspace)
    return sha256(resolved.lower().encode('utf-8')).hexdigest()[:16]


def _serialize_skill(record: dict) -> str:
    meta = {
        'slug': record['slug'],
        'name': record['name'],
        'description': record['description'],
        'triggers': record['triggers'],
        'scope': record['scope'],
        'workspace_key': record.get('workspace_key', ''),
        'always_on': bool(record.get('always_on')),
        'created_by': record.get('created_by', 'user'),
        'updated_at': int(record.get('updated_at') or time.time()),
    }
    header = '---\n' + json.dumps(meta, ensure_ascii=False, indent=2) + '\n---\n\n'
    return header + record['instructions'].strip() + '\n'


def _parse_skill_file(path: Path) -> dict | None:
    try:
        if not path.is_file() or path.is_symlink() or path.stat().st_size > MAX_SKILL_BYTES + 4096:
            return None
        raw = path.read_text(encoding='utf-8')
    except (OSError, UnicodeError):
        return None
    if not raw.startswith('---\n'):
        return None
    end = raw.find('\n---\n', 4)
    if end == -1:
        return None
    try:
        meta = json.loads(raw[4:end])
    except ValueError:
        return None
    if not isinstance(meta, dict):
        return None
    slug = str(meta.get('slug') or path.stem)
    if not SLUG_RE.fullmatch(slug):
        return None
    instructions = raw[end + 5:].strip()
    triggers = meta.get('triggers')
    if isinstance(triggers, str):
        triggers = [t.strip() for t in triggers.split(',') if t.strip()]
    elif isinstance(triggers, list):
        triggers = [str(t).strip() for t in triggers if str(t).strip()]
    else:
        triggers = []
    return {
        'slug': slug,
        'name': str(meta.get('name') or slug)[:120],
        'description': str(meta.get('description') or '')[:300],
        'triggers': triggers[:20],
        'scope': 'workspace' if meta.get('scope') == 'workspace' else 'global',
        'workspace_key': str(meta.get('workspace_key') or '')[:32],
        'always_on': bool(meta.get('always_on')),
        'created_by': 'ai' if meta.get('created_by') == 'ai' else 'user',
        'updated_at': int(meta.get('updated_at') or 0),
        'instructions': instructions,
    }


def list_skills(config_dir: Path, workspace: Path | str | None = None, *, seed_builtins: bool = True) -> list[dict]:
    if seed_builtins:
        ensure_builtin_skills(config_dir)
    folder = _skills_dir(config_dir)
    disabled = load_disabled_defaults(config_dir)
    ws_key = _workspace_key(workspace)
    items = []
    for path in sorted(folder.glob('*.md')):
        parsed = _parse_skill_file(path)
        if parsed is None:
            continue
        if parsed['scope'] == 'workspace' and ws_key and parsed['workspace_key'] and parsed['workspace_key'] != ws_key:
            continue
        slug = parsed['slug']
        parsed['is_default'] = slug in DEFAULT_SKILL_SLUGS
        parsed['mandatory'] = slug in MANDATORY_SKILL_SLUGS
        parsed['enabled'] = slug not in disabled
        parsed['category'] = _BUILTIN_MAP[slug].get('category', 'default') if slug in _BUILTIN_MAP else 'custom'
        items.append(parsed)
    items.sort(key=lambda item: (0 if item['mandatory'] else (1 if item['is_default'] else 2), -item['updated_at'], item['slug']))
    return items


def read_skill(config_dir: Path, slug: str) -> dict:
    clean = normalize_skill_slug(slug)
    path = _skills_dir(config_dir) / f'{clean}.md'
    parsed = _parse_skill_file(path)
    if parsed is None:
        raise ValueError(f'ไม่พบ Skill ชื่อ {clean}')
    return parsed


def save_skill(
    config_dir: Path,
    *,
    name: str,
    description: str,
    instructions: str,
    triggers=None,
    scope: str = 'global',
    workspace: Path | str | None = None,
    always_on: bool = False,
    created_by: str = 'user',
    slug: str | None = None,
) -> dict:
    if not isinstance(name, str) or not name.strip():
        raise ValueError('กรุณาระบุชื่อ Skill')
    if not isinstance(instructions, str) or not instructions.strip():
        raise ValueError('กรุณาระบุขั้นตอนหรือคำสั่งของ Skill')
    if '\0' in name or '\0' in instructions or len(instructions.encode('utf-8')) > MAX_SKILL_BYTES:
        raise ValueError('เนื้อหา Skill ต้องเป็นข้อความ UTF-8 ไม่เกิน 16 KB')

    folder = _skills_dir(config_dir)
    clean_slug = normalize_skill_slug(slug or name)
    target = folder / f'{clean_slug}.md'
    if target.is_symlink():
        raise ValueError('ไฟล์ Skill ต้องไม่เป็น Symlink')

    existing_count = len(list(folder.glob('*.md')))
    if not target.exists() and existing_count >= MAX_SKILLS:
        raise ValueError(f'บันทึก Skill ได้สูงสุด {MAX_SKILLS} รายการต่อเครื่อง')

    if isinstance(triggers, str):
        trigger_list = [t.strip()[:60] for t in triggers.split(',') if t.strip()][:20]
    elif isinstance(triggers, list):
        trigger_list = [str(t).strip()[:60] for t in triggers if str(t).strip()][:20]
    else:
        trigger_list = []

    clean_scope = 'workspace' if scope == 'workspace' and workspace else 'global'
    record = {
        'slug': clean_slug,
        'name': name.strip()[:120],
        'description': (description or '').strip()[:300],
        'triggers': trigger_list,
        'scope': clean_scope,
        'workspace_key': _workspace_key(workspace) if clean_scope == 'workspace' else '',
        'always_on': bool(always_on),
        'created_by': 'ai' if created_by == 'ai' else 'user',
        'updated_at': int(time.time()),
        'instructions': instructions.strip(),
    }

    content = _serialize_skill(record)
    with tempfile.NamedTemporaryFile(dir=folder, delete=False, mode='w', encoding='utf-8', newline='\n') as tmp:
        tmp_path = Path(tmp.name)
        tmp.write(content)
    try:
        os.replace(tmp_path, target)
    finally:
        tmp_path.unlink(missing_ok=True)
    return record


def delete_skill(config_dir: Path, slug: str, *, admin_authorized: bool = False) -> bool:
    clean = normalize_skill_slug(slug)
    if clean in DEFAULT_SKILL_SLUGS and not admin_authorized:
        raise PermissionError('Default Skill ของระบบไม่สามารถลบได้โดยตรง — ต้องใช้สิทธิ์ Admin ในหน้าตั้งค่าเพื่อปิดใช้งาน')
    path = _skills_dir(config_dir) / f'{clean}.md'
    if path.is_symlink():
        raise ValueError('ไฟล์ Skill ต้องไม่เป็น Symlink')
    if not path.is_file():
        return False
    path.unlink()
    return True


def _ngrams(text: str) -> set[str]:
    cleaned = re.sub(r'\s+', ' ', (text or '').lower()).strip()
    tokens = set(re.findall(r'[a-z0-9_]+|[\u0e00-\u0e7f]{2,}', cleaned))
    compact = cleaned.replace(' ', '')
    if len(compact) >= 3:
        for i in range(0, min(len(compact) - 2, 400)):
            tokens.add(compact[i:i + 3])
    return tokens


def recall_skills(config_dir: Path, prompt: str, workspace: Path | str | None = None, limit: int = 5) -> dict:
    """Match relevant active skills, always including enabled mandatory governance skills (CVE, PDPA, Encryption, Law)."""
    all_skills = list_skills(config_dir, workspace=workspace)
    active_skills = [s for s in all_skills if s.get('enabled', True)]
    if not active_skills:
        return {'matched': [], 'catalog': []}

    mandatory_matched = [s for s in active_skills if s.get('mandatory')]
    prompt_lower = (prompt or '').lower()
    prompt_grams = _ngrams(prompt)
    scored = []
    for skill in active_skills:
        if skill.get('mandatory'):
            continue
        score = 0
        if skill['always_on']:
            score += 100
        for trig in skill['triggers']:
            if trig.lower() in prompt_lower:
                score += 25
        if skill['name'].lower() in prompt_lower or skill['slug'].lower() in prompt_lower:
            score += 30
        skill_grams = _ngrams(f"{skill['name']} {skill['description']} {' '.join(skill['triggers'])}")
        overlap = len(prompt_grams & skill_grams)
        score += min(overlap * 2, 20)
        if score >= 6:
            scored.append((score, skill))

    scored.sort(key=lambda pair: (-pair[0], -pair[1]['updated_at']))
    matched = mandatory_matched + [item for _, item in scored[:limit]]
    catalog = [
        {'slug': s['slug'], 'name': s['name'], 'description': s['description'], 'triggers': s['triggers'],
         'mandatory': s.get('mandatory', False)}
        for s in active_skills[:32]
    ]
    return {'matched': matched, 'catalog': catalog}
