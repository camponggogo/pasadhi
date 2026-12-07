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
    {
        'slug': 'coding-architect',
        'name': 'เขียนโค้ด & วิศวกรรมซอฟต์แวร์ (Coding)',
        'description': 'วิเคราะห์โปรเจกต์ อ่าน/เขียนโค้ดอย่างปลอดภัย พร้อม unit test และตรวจช่องโหว่ CWE/CVE',
        'triggers': ['code', 'coding', 'เขียนโค้ด', 'โปรแกรม', 'แก้บั๊ก', 'debug', 'refactor', 'python', 'javascript', 'rust', 'html', 'api'],
        'instructions': (
            '1. ใช้ list_files และ read_file สำรวจโครงสร้างโค้ดเดิมใน Workspace ก่อนแก้ไขเสมอ\n'
            '2. วางแผนการแก้ไขให้เรียบง่าย อ่านง่าย และปลอดภัยจากช่องโหว่ (Path Traversal, SQLi, XSS, Command Injection, Hardcoded Secrets)\n'
            '3. ใช้ write_file เสนอโค้ดฉบับสมบูรณ์ให้ผู้ใช้ตรวจ diff ก่อนบันทึก และเพิ่ม unit test ที่รันตรวจสอบได้จริง'
        ),
        'always_on': False,
    },
    {
        'slug': 'image-studio',
        'name': 'สร้างภาพ AI (Image Generation)',
        'description': 'ออกแบบ Prompt ระดับมืออาชีพและสั่งสร้างภาพนิ่งด้วยเครื่องมือ generate_image บนเครื่อง',
        'triggers': ['สร้างภาพ', 'วาดภาพ', 'รูปภาพ', 'image', 'picture', 'illustration', 'logo', 'poster', 'photo', 'draw'],
        'instructions': (
            '1. เรียบเรียง Prompt ภาษาอังกฤษที่ชัดเจนครบองค์ประกอบ (Subject, Lighting, Composition, Camera/Lens, Art Style, High Detail)\n'
            '2. เรียกเครื่องมือ generate_image(prompt=...) เพื่อสร้างภาพด้วยเวิร์กโฟลว์บนเครื่องทันที\n'
            '3. แจ้งผลลัพธ์และอธิบายแนวคิดของภาพที่สร้างให้ผู้ใช้เป็นภาษาไทย/ภาษาที่ผู้ใช้ถาม'
        ),
        'always_on': False,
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
    },
)


def ensure_builtin_skills(config_dir: Path) -> None:
    """Seed core built-in skills (Coding, Image, Video) once on first launch without restoring deleted ones."""
    folder = _skills_dir(config_dir)
    marker = folder / '.builtins_v1_seeded'
    if marker.exists():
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
        marker.write_text('1\n', encoding='utf-8')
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
    ws_key = _workspace_key(workspace)
    items = []
    for path in sorted(folder.glob('*.md')):
        parsed = _parse_skill_file(path)
        if parsed is None:
            continue
        if parsed['scope'] == 'workspace' and ws_key and parsed['workspace_key'] and parsed['workspace_key'] != ws_key:
            continue
        items.append(parsed)
    items.sort(key=lambda item: (-item['updated_at'], item['slug']))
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


def delete_skill(config_dir: Path, slug: str) -> bool:
    clean = normalize_skill_slug(slug)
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
    """Match relevant saved skills for a user prompt and return both active matches and a skill index."""
    all_skills = list_skills(config_dir, workspace=workspace)
    if not all_skills:
        return {'matched': [], 'catalog': []}

    prompt_lower = (prompt or '').lower()
    prompt_grams = _ngrams(prompt)
    scored = []
    for skill in all_skills:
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
    matched = [item for _, item in scored[:limit]]
    catalog = [
        {'slug': s['slug'], 'name': s['name'], 'description': s['description'], 'triggers': s['triggers']}
        for s in all_skills[:32]
    ]
    return {'matched': matched, 'catalog': catalog}
