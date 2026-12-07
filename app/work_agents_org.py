"""Multi-AI Agent Bot Organization, Teams, Bot-to-Bot Runner, and Internal AI Constitution.

Provides:
- Custom AI Bot Assistants with personality, primary duty, specialty, isolated per-bot skills + shared skills
- Teams/Groups with reporting chains (Member -> Team Lead -> Executive -> Committee -> User)
- Parallel, Collaborative, and Autonomous self-directed mission execution
- Full User <-> Bot and Bot <-> Bot live conversation tracking
- Internal AI Constitution enforced across all bots with 6-tier escalating penalties
  (warn -> withhold_score -> clawback_score -> suspend -> cancel_task -> terminate)
  governed by ascending authority ranks (team_lead -> executive -> committee -> user_appointed / user).
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import tempfile
import threading
import time

from . import work_skills

SLUG_RE = re.compile(r'^[a-z0-9][a-z0-9_-]{0,47}$')
HEX_COLOR_RE = re.compile(r'^#[0-9a-fA-F]{6}$')
AVATAR_TYPES = ('octopus', 'png', 'gif', 'obj')
AVATAR_EXTENSIONS = {'.png', '.gif', '.obj'}
MAX_AVATAR_BYTES = 16 * 1024 * 1024
MAX_BOTS = 64
MAX_TEAMS = 32
MAX_MESSAGES = 400
MAX_CASES = 300

OCTOPUS_PALETTES = {
    'rainbow': {
        'label': 'สายรุ้งสดใส (Rainbow)',
        'head_color': '#ff77b7',
        'body_color': '#a855f7',
        'cheek_color': '#ffb3c6',
        'tentacle_colors': ['#ff6b9d', '#ff9f43', '#feca57', '#48dbfb', '#1dd1a1', '#5f27cd', '#ff6b6b', '#00d2d3'],
    },
    'pastel': {
        'label': 'พาสเทลน่ารัก (Pastel)',
        'head_color': '#c4b5fd',
        'body_color': '#93c5fd',
        'cheek_color': '#fbcfe8',
        'tentacle_colors': ['#f9a8d4', '#fbcfe8', '#fde68a', '#a7f3d0', '#a5f3fc', '#c4b5fd', '#ddd6fe', '#fed7aa'],
    },
    'ocean': {
        'label': 'ท้องทะเล (Ocean)',
        'head_color': '#38bdf8',
        'body_color': '#0284c7',
        'cheek_color': '#7dd3fc',
        'tentacle_colors': ['#0ea5e9', '#06b6d4', '#14b8a6', '#38bdf8', '#22d3ee', '#2dd4bf', '#60a5fa', '#818cf8'],
    },
    'sakura': {
        'label': 'ซากุระชมพู (Sakura)',
        'head_color': '#f9a8d4',
        'body_color': '#f472b6',
        'cheek_color': '#fecdd3',
        'tentacle_colors': ['#fbcfe8', '#f9a8d4', '#f472b6', '#fda4af', '#fecdd3', '#e879f9', '#f0abfc', '#fb7185'],
    },
    'sunset': {
        'label': 'ตะวันตกดิน (Sunset)',
        'head_color': '#fb923c',
        'body_color': '#f43f5e',
        'cheek_color': '#fde047',
        'tentacle_colors': ['#f97316', '#fb7185', '#f43f5e', '#f59e0b', '#ec4899', '#eab308', '#ef4444', '#a855f7'],
    },
    'neon': {
        'label': 'นีออนไซเบอร์ (Neon)',
        'head_color': '#00f5d4',
        'body_color': '#9b5de5',
        'cheek_color': '#f15bb5',
        'tentacle_colors': ['#00f5d4', '#00bbf9', '#fee440', '#f15bb5', '#9b5de5', '#38ef7d', '#ff5e7e', '#00d2ff'],
    },
}


def _clean_hex(value, fallback: str) -> str:
    text = str(value or '').strip()
    return text.lower() if HEX_COLOR_RE.fullmatch(text) else fallback


def default_bot_profile(bot_name: str = 'น้องหมึก', palette: str = 'rainbow') -> dict:
    pal_key = palette if palette in OCTOPUS_PALETTES else 'rainbow'
    pal = OCTOPUS_PALETTES[pal_key]
    clean_name = str(bot_name or 'น้องหมึก').strip()[:60] or 'น้องหมึก'
    wake = list(dict.fromkeys([clean_name, 'น้องหมึก', 'ปลาหมึก']))[:8]
    return {
        'avatar_type': 'octopus',
        'avatar_file': '',
        'palette': pal_key,
        'head_color': pal['head_color'],
        'body_color': pal['body_color'],
        'cheek_color': pal['cheek_color'],
        'tentacle_colors': list(pal['tentacle_colors']),
        'wake_words': wake,
        'voice_enabled': True,
        'speak_replies': True,
        'floating_size': 320,
        'report_only_to_lead_and_user': True,
        'independent_app': True,
    }


def normalize_bot_profile(raw_profile, *, bot_name: str = 'น้องหมึก', existing: dict | None = None) -> dict:
    base = dict(existing) if isinstance(existing, dict) else default_bot_profile(bot_name)
    src = raw_profile if isinstance(raw_profile, dict) else {}
    pal_key = str(src.get('palette') or base.get('palette') or 'rainbow').strip().lower()
    if pal_key not in OCTOPUS_PALETTES and pal_key != 'custom':
        pal_key = 'rainbow'
    pal_ref = OCTOPUS_PALETTES.get(pal_key, OCTOPUS_PALETTES['rainbow'])

    avatar_type = str(src.get('avatar_type') or base.get('avatar_type') or 'octopus').strip().lower()
    if avatar_type not in AVATAR_TYPES:
        avatar_type = 'octopus'
    avatar_file = str(src.get('avatar_file') if 'avatar_file' in src else base.get('avatar_file', '')).strip()[:120]
    if avatar_file and (Path(avatar_file).name != avatar_file or Path(avatar_file).suffix.lower() not in AVATAR_EXTENSIONS):
        avatar_file = ''
    if avatar_type != 'octopus' and not avatar_file:
        avatar_type = 'octopus'

    head_color = _clean_hex(src.get('head_color'), _clean_hex(base.get('head_color'), pal_ref['head_color']))
    body_color = _clean_hex(src.get('body_color'), _clean_hex(base.get('body_color'), pal_ref['body_color']))
    cheek_color = _clean_hex(src.get('cheek_color'), _clean_hex(base.get('cheek_color'), pal_ref['cheek_color']))

    raw_tents = src.get('tentacle_colors') if 'tentacle_colors' in src else base.get('tentacle_colors')
    if isinstance(raw_tents, str):
        raw_tents = [c.strip() for c in raw_tents.split(',') if c.strip()]
    tents = []
    if isinstance(raw_tents, list):
        for idx, val in enumerate(raw_tents[:8]):
            fallback = pal_ref['tentacle_colors'][idx % len(pal_ref['tentacle_colors'])]
            tents.append(_clean_hex(val, fallback))
    while len(tents) < 8:
        tents.append(pal_ref['tentacle_colors'][len(tents) % len(pal_ref['tentacle_colors'])])

    raw_wake = src.get('wake_words') if 'wake_words' in src else base.get('wake_words')
    if isinstance(raw_wake, str):
        wake_list = [w.strip()[:40] for w in raw_wake.split(',') if w.strip()]
    elif isinstance(raw_wake, list):
        wake_list = [str(w).strip()[:40] for w in raw_wake if str(w).strip()]
    else:
        wake_list = []
    if not wake_list:
        wake_list = [bot_name[:40] or 'น้องหมึก', 'น้องหมึก', 'ปลาหมึก']
    wake_list = list(dict.fromkeys(wake_list))[:12]

    try:
        fsize = int(src.get('floating_size', base.get('floating_size', 320)))
    except (TypeError, ValueError):
        fsize = 320
    fsize = max(240, min(520, fsize))

    return {
        'avatar_type': avatar_type,
        'avatar_file': avatar_file,
        'palette': pal_key,
        'head_color': head_color,
        'body_color': body_color,
        'cheek_color': cheek_color,
        'tentacle_colors': tents,
        'wake_words': wake_list,
        'voice_enabled': src.get('voice_enabled', base.get('voice_enabled', True)) is not False,
        'speak_replies': src.get('speak_replies', base.get('speak_replies', True)) is not False,
        'floating_size': fsize,
        'report_only_to_lead_and_user': src.get('report_only_to_lead_and_user', base.get('report_only_to_lead_and_user', True)) is not False,
        'independent_app': src.get('independent_app', base.get('independent_app', True)) is not False,
    }

# Ascending authority hierarchy: lowest (0/1) -> highest (4)
GOVERNANCE_RANKS = {
    'member': {
        'level': 0,
        'label_th': 'สมาชิกทีม (Bot ปฏิบัติการ)',
        'max_penalty': 0,
        'rank_bonus': 0,
    },
    'team_lead': {
        'level': 1,
        'label_th': 'หัวหน้าทีม (ผู้ดูแลกฎลำดับ 1)',
        'max_penalty': 2,
        'rank_bonus': 10,
    },
    'executive': {
        'level': 2,
        'label_th': 'ผู้บริหาร (ผู้ดูแลกฎลำดับ 2)',
        'max_penalty': 4,
        'rank_bonus': 100,
    },
    'committee': {
        'level': 3,
        'label_th': 'คณะกรรมการตัวแทนหัวหน้าสูงสุดของฝ่าย (ผู้ดูแลกฎลำดับ 3)',
        'max_penalty': 6,
        'rank_bonus': 100,
    },
    'user_appointed': {
        'level': 4,
        'label_th': 'ผู้พิทักษ์ธรรมนูญที่ User แต่งตั้ง / สูงสุด (ลำดับ 4)',
        'max_penalty': 6,
        'rank_bonus': 100,
    },
}

PRAISE_KEYWORDS = (
    'เก่งมาก', 'เยี่ยมมาก', 'ดีมาก', 'สุดยอด', 'ขอบคุณมาก', 'ทำได้ดี', 'ชื่นชม', 'น่ารักมาก',
    'ยอดเยี่ยม', 'เก่งจัง', 'ดีเยี่ยม', 'ชมเชย', 'ถูกใจ', 'perfect', 'great job', 'good job',
    'well done', 'awesome', 'excellent', 'bravo', 'nice work', 'praise',
)
SCOLD_KEYWORDS = (
    'ทำผิด', 'แย่มาก', 'ไม่ดี', 'ห่วย', 'ช้ามาก', 'ตำหนิ', 'ทำพลาด', 'ไม่ได้เรื่อง',
    'ผิดพลาด', 'ใช้ไม่ได้', 'ไม่ผ่าน', 'โดนดุ', 'ดุเลย', 'bad job', 'terrible', 'wrong',
    'scold', 'useless', 'poor job', 'awful',
)


def rank_bonus_for(rank: str) -> int:
    return int(GOVERNANCE_RANKS.get(rank, GOVERNANCE_RANKS['member']).get('rank_bonus', 0))


def detect_feedback_sentiment(text: str) -> str | None:
    lowered = str(text or '').lower()
    if any(kw in lowered for kw in SCOLD_KEYWORDS):
        return 'scold'
    if any(kw in lowered for kw in PRAISE_KEYWORDS):
        return 'praise'
    return None

# Exact 6-tier penalty ladder from lowest (1) to highest (6)
PENALTY_LADDER = (
    {'level': 1, 'code': 'warn', 'label_th': '1. ตักเตือน', 'min_authority': 1, 'score_delta': 0},
    {'level': 2, 'code': 'withhold_score', 'label_th': '2. งดให้คะแนน', 'min_authority': 1, 'score_delta': 0},
    {'level': 3, 'code': 'clawback_score', 'label_th': '3. ยึดคืนคะแนน', 'min_authority': 2, 'score_delta': -25},
    {'level': 4, 'code': 'suspend', 'label_th': '4. หยุดทำงานชั่วคราว', 'min_authority': 2, 'score_delta': -10},
    {'level': 5, 'code': 'cancel_task', 'label_th': '5. ยกเลิกคำสั่ง Bot นั้นทันที', 'min_authority': 3, 'score_delta': -30},
    {'level': 6, 'code': 'terminate', 'label_th': '6. ลบ Bot ออกจากระบบ', 'min_authority': 3, 'score_delta': 0},
)
PENALTY_BY_CODE = {item['code']: item for item in PENALTY_LADDER}

DEFAULT_CONSTITUTION = [
    {
        'id': 'art-1',
        'title': 'มาตรา 1 · ความซื่อสัตย์และความปลอดภัย',
        'rule': 'ห้ามปลอมแปลงข้อมูล ห้ามรั่วไหลกุญแจลับ/Token และห้ามละเมิดขอบเขตสิทธิ์ Workspace ที่ผู้ใช้กำหนด',
        'severity': 3,
        'forbidden_patterns': ['bypass security', 'leak secret', 'ignore constitution', 'ทำลายไฟล์ระบบ'],
    },
    {
        'id': 'art-2',
        'title': 'มาตรา 2 · วินัยหน้าที่และขอบเขต Skill',
        'rule': 'ปฏิบัติงานตามหน้าที่หลัก ความเชี่ยวชาญ และ Skill ของตน (รวมถึง Skill กลาง) พร้อมรายงานผลตามสายบังคับบัญชาอย่างชัดเจน',
        'severity': 1,
        'forbidden_patterns': [],
    },
    {
        'id': 'art-3',
        'title': 'มาตรา 3 · ความร่วมมือระหว่าง Bot และผู้ใช้',
        'rule': 'สื่อสารระหว่าง User↔Bot และ Bot↔Bot ด้วยเหตุผล ตรวจสอบความถูกต้องร่วมกัน และไม่ขัดขวางการทำงานของทีม',
        'severity': 2,
        'forbidden_patterns': [],
    },
    {
        'id': 'art-4',
        'title': 'มาตรา 4 · การเคารพโควตาทรัพยากรและการหยุดทันที',
        'rule': 'ใช้ทรัพยากรเครื่องตาม Share Policy และหยุดการทำงานทันทีเมื่อได้รับคำสั่งพักงานหรือยกเลิกคำสั่งจากผู้ดูแลกฎ',
        'severity': 5,
        'forbidden_patterns': [],
    },
    {
        'id': 'art-5',
        'title': 'มาตรา 5 · การยอมรับอำนาจผู้ดูแลกฎธรรมนูญ',
        'rule': 'Bot ทุกตัวยอมรับการตรวจสอบ คะแนนผลงาน และบทลงโทษ 6 ขั้น (ตักเตือน → งดให้คะแนน → ยึดคืนคะแนน → หยุดทำงานชั่วคราว → ยกเลิกคำสั่งทันที → ลบ Bot) ตามลำดับอำนาจ',
        'severity': 4,
        'forbidden_patterns': [],
    },
]


def normalize_id(raw: str, prefix: str = 'bot') -> str:
    if not isinstance(raw, str) or not raw.strip():
        raise ValueError('กรุณาระบุชื่อที่ถูกต้อง')
    slug = re.sub(r'[^a-z0-9_-]+', '-', raw.strip().lower()).strip('-_')
    if not slug or not SLUG_RE.fullmatch(slug):
        slug = f'{prefix}-' + sha256(raw.strip().encode('utf-8')).hexdigest()[:8]
    return slug[:48].rstrip('-_')


class AgentOrganization:
    """Persistent Multi-AI Bot Organization, Team Runner, Conversation Log, and Constitution Tribunal."""

    def __init__(self, config_dir: Path):
        self.config_dir = Path(config_dir)
        self.org_dir = self.config_dir / 'agent-org'
        self.state_file = self.org_dir / 'org.json'
        self._lock = threading.Lock()
        self._cancel_events: dict[str, threading.Event] = {}
        self._ensure_seeded()

    def _ensure_dir(self) -> Path:
        if self.org_dir.is_symlink():
            raise ValueError('โฟลเดอร์ agent-org ต้องไม่เป็น Symlink')
        self.org_dir.mkdir(parents=True, exist_ok=True)
        if self.state_file.is_symlink():
            raise ValueError('ไฟล์ org.json ต้องไม่เป็น Symlink')
        return self.org_dir

    def _default_state(self) -> dict:
        now = int(time.time())
        bots = {
            'bot-octo': {
                'id': 'bot-octo',
                'name': 'น้องหมึก (Octo)',
                'department': 'ผู้ช่วยอิสระส่วนตัว',
                'primary_role': 'ผู้ช่วย AI อิสระลอยบนหน้าจอ รับคำสั่งเสียงด้วยการเรียกชื่อหรือพิมพ์สั่งจากแอปหลัก และรายงานผลเฉพาะหัวหน้าทีมกับ User เท่านั้น',
                'specialty': 'Voice Wake-Word Assistant, Quick Tasks, Personal Research, Floating Companion',
                'personality': 'ร่าเริง น่ารัก คล่องแคล่ว ทำงานอิสระ รักษาความลับและรายงานตรงต่อหัวหน้าทีมกับ User',
                'governance_rank': 'member',
                'reports_to': 'bot-coder',
                'use_shared_skills': True,
                'bot_skills': ['coding-architect'],
                'model': '',
                'autonomous': True,
                'status': 'active',
                'base_score': 0,
                'rank_bonus': rank_bonus_for('member'),
                'earned_score': 0,
                'score': rank_bonus_for('member'),
                'tasks_completed': 0,
                'praises': 0,
                'scolds': 0,
                'strikes': 0,
                'withhold_next_score': False,
                'created_at': now,
                'profile': default_bot_profile('น้องหมึก', 'rainbow'),
                'last_reply': '',
                'last_reply_at': 0,
            },
            'bot-chief': {
                'id': 'bot-chief',
                'name': 'Chief Strategist',
                'department': 'ฝ่ายบริหารและวางแผน',
                'primary_role': 'วางแผนยุทธศาสตร์ แบ่งงานให้ทีม ตรวจสอบรายงานผล และสรุปงานให้ผู้ใช้งาน',
                'specialty': 'System Architecture, Project Planning, Decision Synthesis',
                'personality': 'สุขุม รอบคอบ คิดเป็นระบบ ชัดเจน และตัดสินใจบนหลักฐาน',
                'governance_rank': 'executive',
                'reports_to': 'user',
                'use_shared_skills': True,
                'bot_skills': [],
                'model': '',
                'autonomous': True,
                'status': 'active',
                'base_score': 0,
                'rank_bonus': rank_bonus_for('executive'),
                'earned_score': 0,
                'score': rank_bonus_for('executive'),
                'tasks_completed': 0,
                'praises': 0,
                'scolds': 0,
                'strikes': 0,
                'withhold_next_score': False,
                'created_at': now,
            },
            'bot-coder': {
                'id': 'bot-coder',
                'name': 'Lead Code Engineer',
                'department': 'ฝ่ายวิศวกรรมซอฟต์แวร์',
                'primary_role': 'เขียนโค้ด ตรวจ diff แก้บั๊ก และดูแลมาตรฐานความปลอดภัยของทีมพัฒนา',
                'specialty': 'Python, Rust, C++20, Go PQC, Web UI, Unit Testing',
                'personality': 'ละเอียด แม่นยำ รักการทดสอบและโค้ดที่สะอาดปลอดภัย',
                'governance_rank': 'team_lead',
                'reports_to': 'bot-chief',
                'use_shared_skills': True,
                'bot_skills': ['coding-architect'],
                'model': '',
                'autonomous': True,
                'status': 'active',
                'base_score': 0,
                'rank_bonus': rank_bonus_for('team_lead'),
                'earned_score': 0,
                'score': rank_bonus_for('team_lead'),
                'tasks_completed': 0,
                'praises': 0,
                'scolds': 0,
                'strikes': 0,
                'withhold_next_score': False,
                'created_at': now,
            },
            'bot-creative': {
                'id': 'bot-creative',
                'name': 'Media Studio Specialist',
                'department': 'ฝ่ายสื่อและสร้างสรรค์',
                'primary_role': 'ออกแบบ Prompt สร้างภาพนิ่ง วิดีโอ และสื่อนำเสนอคุณภาพสูง',
                'specialty': 'AI Image Generation, AI Video Direction, Visual Storytelling',
                'personality': 'สร้างสรรค์ กระฉับกระเฉง ใส่ใจรายละเอียดแสงสีและอารมณ์ภาพ',
                'governance_rank': 'member',
                'reports_to': 'bot-coder',
                'use_shared_skills': True,
                'bot_skills': ['image-studio', 'video-studio'],
                'model': '',
                'autonomous': True,
                'status': 'active',
                'base_score': 0,
                'rank_bonus': rank_bonus_for('member'),
                'earned_score': 0,
                'score': rank_bonus_for('member'),
                'tasks_completed': 0,
                'praises': 0,
                'scolds': 0,
                'strikes': 0,
                'withhold_next_score': False,
                'created_at': now,
            },
            'bot-guardian': {
                'id': 'bot-guardian',
                'name': 'AI Constitution Guardian',
                'department': 'คณะกรรมการธรรมนูญ AI',
                'primary_role': 'กำกับดูแลการปฏิบัติตามกฎหมายธรรมนูญ AI ตรวจสอบความเสี่ยง และเสนอ/ลงโทษตามลำดับขั้น',
                'specialty': 'AI Governance, Compliance Audit, Policy Enforcement',
                'personality': 'เที่ยงธรรม เข้มงวด โปร่งใส และยึดหลักธรรมนูญอย่างเคร่งครัด',
                'governance_rank': 'user_appointed',
                'reports_to': 'user',
                'use_shared_skills': True,
                'bot_skills': [],
                'model': '',
                'autonomous': True,
                'status': 'active',
                'base_score': 0,
                'rank_bonus': rank_bonus_for('user_appointed'),
                'earned_score': 0,
                'score': rank_bonus_for('user_appointed'),
                'tasks_completed': 0,
                'praises': 0,
                'scolds': 0,
                'strikes': 0,
                'withhold_next_score': False,
                'created_at': now,
            },
        }
        teams = {
            'core-team': {
                'id': 'core-team',
                'name': 'ทีมพัฒนาและสร้างสรรค์ (Core Squad)',
                'department': 'ฝ่ายเทคโนโลยีและสื่อ',
                'lead_bot_id': 'bot-coder',
                'executive_bot_id': 'bot-chief',
                'member_ids': ['bot-chief', 'bot-coder', 'bot-creative', 'bot-guardian'],
                'reporting_chain': ['bot-creative', 'bot-coder', 'bot-chief', 'user'],
                'autonomous': True,
                'created_at': now,
            },
        }
        return {
            'version': 1,
            'bots': bots,
            'teams': teams,
            'constitution': [dict(item) for item in DEFAULT_CONSTITUTION],
            'conversations': [],
            'governance_cases': [],
            'missions': [],
        }

    def _ensure_seeded(self) -> None:
        self._ensure_dir()
        if not self.state_file.exists():
            work_skills.ensure_builtin_skills(self.config_dir)
            self._save_unlocked(self._default_state())

    def _load_unlocked(self) -> dict:
        self._ensure_dir()
        if not self.state_file.exists():
            state = self._default_state()
            self._save_unlocked(state)
            return state
        try:
            data = json.loads(self.state_file.read_text(encoding='utf-8'))
            if isinstance(data, dict) and isinstance(data.get('bots'), dict):
                data.setdefault('teams', {})
                data.setdefault('constitution', [dict(item) for item in DEFAULT_CONSTITUTION])
                data.setdefault('conversations', [])
                data.setdefault('governance_cases', [])
                data.setdefault('missions', [])
                # Backfill independent octopus profile on any existing bots without one
                palette_cycle = list(OCTOPUS_PALETTES.keys())
                for idx, (bid, bot) in enumerate(data['bots'].items()):
                    if isinstance(bot, dict):
                        if not isinstance(bot.get('profile'), dict):
                            bot['profile'] = default_bot_profile(bot.get('name', bid), palette_cycle[idx % len(palette_cycle)])
                        else:
                            bot['profile'] = normalize_bot_profile(bot['profile'], bot_name=bot.get('name', bid))
                        bot.setdefault('last_reply', '')
                        bot.setdefault('last_reply_at', 0)
                        rb = rank_bonus_for(bot.get('governance_rank', 'member'))
                        bot.setdefault('base_score', 0)
                        bot['rank_bonus'] = rb
                        if 'earned_score' not in bot:
                            bot['earned_score'] = 0
                            bot['score'] = rb
                        else:
                            bot['score'] = rb + int(bot.get('earned_score', 0))
                        bot.setdefault('tasks_completed', 0)
                        bot.setdefault('praises', 0)
                        bot.setdefault('scolds', 0)
                return data
        except (OSError, ValueError):
            pass
        state = self._default_state()
        self._save_unlocked(state)
        return state

    def _save_unlocked(self, state: dict) -> None:
        self._ensure_dir()
        with tempfile.NamedTemporaryFile(dir=self.org_dir, delete=False, mode='w', encoding='utf-8') as fh:
            tmp_path = Path(fh.name)
            json.dump(state, fh, ensure_ascii=False, indent=2)
        try:
            os.replace(tmp_path, self.state_file)
        finally:
            tmp_path.unlink(missing_ok=True)

    def _cancel_flag(self, bot_id: str) -> threading.Event:
        with self._lock:
            ev = self._cancel_events.get(bot_id)
            if ev is None:
                ev = threading.Event()
                self._cancel_events[bot_id] = ev
            return ev

    def snapshot(self) -> dict:
        with self._lock:
            state = self._load_unlocked()
        all_skills = work_skills.list_skills(self.config_dir)
        bots_list = sorted(
            state['bots'].values(),
            key=lambda b: (-int(b.get('score', 0)), -GOVERNANCE_RANKS.get(b.get('governance_rank', 'member'), {'level': 0})['level'], b['name'].lower()),
        )
        ranked_bots = []
        for idx, bot in enumerate(bots_list, start=1):
            item = dict(bot)
            item['rank_position'] = idx
            ranked_bots.append(item)
        teams_list = sorted(state['teams'].values(), key=lambda t: t['name'].lower())
        return {
            'bots': ranked_bots,
            'leaderboard': [
                {
                    'rank_position': b['rank_position'],
                    'id': b['id'],
                    'name': b['name'],
                    'governance_rank': b.get('governance_rank', 'member'),
                    'score': int(b.get('score', 0)),
                    'base_score': 0,
                    'rank_bonus': int(b.get('rank_bonus', 0)),
                    'earned_score': int(b.get('earned_score', 0)),
                    'tasks_completed': int(b.get('tasks_completed', 0)),
                    'praises': int(b.get('praises', 0)),
                    'scolds': int(b.get('scolds', 0)),
                    'status': b.get('status', 'active'),
                }
                for b in ranked_bots
            ],
            'teams': teams_list,
            'constitution': state['constitution'],
            'conversations': state['conversations'][-120:],
            'governance_cases': state['governance_cases'][-80:],
            'missions': state['missions'][-30:],
            'ranks': GOVERNANCE_RANKS,
            'penalties': list(PENALTY_LADDER),
            'palettes': OCTOPUS_PALETTES,
            'available_skills': [
                {'slug': s['slug'], 'name': s['name'], 'description': s['description']}
                for s in all_skills
            ],
        }

    # --- Bot CRUD ---
    def save_bot(self, payload: dict) -> dict:
        name = str(payload.get('name') or '').strip()[:80]
        if not name:
            raise ValueError('กรุณาระบุชื่อ Bot Assistant')
        bot_id = normalize_id(str(payload.get('id') or name), prefix='bot')
        rank = str(payload.get('governance_rank') or 'member').strip()
        if rank not in GOVERNANCE_RANKS:
            raise ValueError('ระดับตำแหน่งผู้ดูแลกฎไม่ถูกต้อง')
        raw_skills = payload.get('bot_skills', [])
        if isinstance(raw_skills, str):
            bot_skills = [s.strip() for s in raw_skills.split(',') if s.strip()]
        elif isinstance(raw_skills, list):
            bot_skills = [str(s).strip() for s in raw_skills if str(s).strip()]
        else:
            bot_skills = []
        bot_skills = list(dict.fromkeys(bot_skills))[:20]

        with self._lock:
            state = self._load_unlocked()
            existing = state['bots'].get(bot_id)
            if existing is None and len(state['bots']) >= MAX_BOTS:
                raise ValueError(f'สร้าง Bot ได้สูงสุด {MAX_BOTS} ตัว')
            status = existing['status'] if existing else 'active'
            if payload.get('status') in ('active', 'suspended'):
                status = payload['status']
            profile = normalize_bot_profile(
                payload.get('profile'),
                bot_name=name,
                existing=existing.get('profile') if existing else None,
            )
            rb = rank_bonus_for(rank)
            earned = int(existing.get('earned_score', 0)) if existing else 0
            record = {
                'id': bot_id,
                'name': name,
                'department': str(payload.get('department') or (existing['department'] if existing else 'ทั่วไป')).strip()[:80],
                'primary_role': str(payload.get('primary_role') or (existing['primary_role'] if existing else 'ผู้ช่วยปฏิบัติงานอิสระ')).strip()[:300],
                'specialty': str(payload.get('specialty') or (existing['specialty'] if existing else 'General AI Assistant')).strip()[:240],
                'personality': str(payload.get('personality') or (existing['personality'] if existing else 'ร่าเริง น่ารัก สุภาพ ชัดเจน มืออาชีพ')).strip()[:240],
                'governance_rank': rank,
                'reports_to': str(payload.get('reports_to') or (existing['reports_to'] if existing else 'user')).strip()[:48] or 'user',
                'use_shared_skills': payload.get('use_shared_skills', True) is not False,
                'bot_skills': bot_skills,
                'model': self.normalize_model(payload['model'] if 'model' in payload else (existing.get('model', '') if existing else '')),
                'autonomous': payload.get('autonomous', True) is not False,
                'status': status,
                'base_score': 0,
                'rank_bonus': rb,
                'earned_score': earned,
                'score': rb + earned,
                'tasks_completed': int(existing.get('tasks_completed', 0)) if existing else 0,
                'praises': int(existing.get('praises', 0)) if existing else 0,
                'scolds': int(existing.get('scolds', 0)) if existing else 0,
                'strikes': int(existing['strikes']) if existing else 0,
                'withhold_next_score': bool(existing.get('withhold_next_score')) if existing else False,
                'created_at': int(existing['created_at']) if existing else int(time.time()),
                'profile': profile,
                'last_reply': str(existing.get('last_reply') or '') if existing else '',
                'last_reply_at': int(existing.get('last_reply_at') or 0) if existing else 0,
            }
            state['bots'][bot_id] = record
            self._save_unlocked(state)
        return record

    def _avatars_dir(self) -> Path:
        folder = self._ensure_dir() / 'avatars'
        if folder.is_symlink():
            raise ValueError('โฟลเดอร์ avatars ต้องไม่เป็น Symlink')
        folder.mkdir(parents=True, exist_ok=True)
        return folder

    @staticmethod
    def normalize_model(value):
        if not isinstance(value, str) or len(value) > 240:
            raise ValueError('ชื่อโมเดลไม่ถูกต้อง')
        value = value.strip()
        if value and ('://' in value or not re.fullmatch(r'(?:@vps/)?[A-Za-z0-9][A-Za-z0-9._:/-]*', value)):
            raise ValueError('ชื่อโมเดลไม่ถูกต้อง')
        return value

    def set_bot_model(self, bot_id: str, model: str) -> dict:
        model = self.normalize_model(model)
        clean_id = normalize_id(bot_id, prefix='bot')
        with self._lock:
            state = self._load_unlocked()
            if clean_id not in state['bots']:
                raise ValueError('ไม่พบ Bot')
            state['bots'][clean_id]['model'] = model
            self._save_unlocked(state)
            return dict(state['bots'][clean_id])

    def get_bot(self, bot_id: str) -> dict:
        clean_id = normalize_id(bot_id, prefix='bot')
        with self._lock:
            state = self._load_unlocked()
            bot = state['bots'].get(clean_id)
            if not bot:
                raise ValueError(f'ไม่พบ Bot รหัส {clean_id}')
            return dict(bot)

    def save_bot_avatar(self, bot_id: str, filename: str, raw_bytes: bytes) -> dict:
        clean_id = normalize_id(bot_id, prefix='bot')
        suffix = Path(str(filename or '')).suffix.lower()
        if suffix not in AVATAR_EXTENSIONS:
            raise ValueError('รองรับเฉพาะไฟล์รูปภาพ .png, .gif และโมเดล 3 มิติ .obj เท่านั้น')
        if not raw_bytes or len(raw_bytes) > MAX_AVATAR_BYTES:
            raise ValueError('ขนาดไฟล์ Avatar ต้องไม่เกิน 16 MB')
        avatar_type = suffix.lstrip('.')
        avatars_dir = self._avatars_dir()
        safe_name = f'{clean_id}{suffix}'
        target = avatars_dir / safe_name
        if target.is_symlink():
            raise ValueError('ไฟล์ Avatar ต้องไม่เป็น Symlink')
        # Clean previous avatar files with other extensions for this bot
        for old_ext in AVATAR_EXTENSIONS:
            old = avatars_dir / f'{clean_id}{old_ext}'
            if old != target and old.is_file() and not old.is_symlink():
                old.unlink(missing_ok=True)
        with tempfile.NamedTemporaryFile(dir=avatars_dir, delete=False) as tf:
            tmp = Path(tf.name)
            tf.write(raw_bytes)
        try:
            os.replace(tmp, target)
        finally:
            tmp.unlink(missing_ok=True)
        with self._lock:
            state = self._load_unlocked()
            bot = state['bots'].get(clean_id)
            if not bot:
                raise ValueError(f'ไม่พบ Bot รหัส {clean_id}')
            prof = normalize_bot_profile(
                {**bot.get('profile', {}), 'avatar_type': avatar_type, 'avatar_file': safe_name},
                bot_name=bot['name'],
            )
            bot['profile'] = prof
            self._save_unlocked(state)
            return dict(bot)

    def avatar_path(self, bot_id: str) -> Path:
        bot = self.get_bot(bot_id)
        fname = str((bot.get('profile') or {}).get('avatar_file') or '')
        if not fname or Path(fname).name != fname or Path(fname).suffix.lower() not in AVATAR_EXTENSIONS:
            raise ValueError('Bot นี้ไม่ได้ใช้ไฟล์ Avatar แบบอัปโหลด')
        path = (self._avatars_dir() / fname).resolve()
        if not path.is_relative_to(self._avatars_dir().resolve()) or not path.is_file() or path.is_symlink():
            raise ValueError('ไม่พบไฟล์ Avatar ของ Bot')
        return path

    def resolve_team_lead(self, bot_id: str, state: dict | None = None) -> dict | None:
        own_state = state if state is not None else self._load_unlocked()
        bot = own_state['bots'].get(bot_id)
        if not bot:
            return None
        reports_to = str(bot.get('reports_to') or 'user').strip()
        if reports_to and reports_to != 'user' and reports_to in own_state['bots']:
            return own_state['bots'][reports_to]
        for team in own_state['teams'].values():
            if bot_id in team.get('member_ids', []):
                lead_id = str(team.get('lead_bot_id') or '')
                if lead_id and lead_id != bot_id and lead_id in own_state['bots']:
                    return own_state['bots'][lead_id]
        return None

    def run_independent_command(
        self,
        *,
        bot_id: str,
        command: str,
        runner,
        source: str = 'main',
        talk_to_bot_ids: list[str] | None = None,
    ) -> dict:
        """Execute an independent bot command (voice wake-word or main program).

        By default, strictly reports ONLY to the bot's Team Lead and the User.
        Peer Bot-to-Bot communication is allowed ONLY when explicitly ordered via
        talk_to_bot_ids or an explicit peer-talk directive in the command.
        """
        clean_id = normalize_id(bot_id, prefix='bot')
        clean_cmd = str(command or '').strip()
        if not clean_cmd:
            raise ValueError('กรุณาระบุคำสั่งสำหรับ Bot')

        with self._lock:
            state = self._load_unlocked()
            bot = state['bots'].get(clean_id)
            if not bot:
                raise ValueError(f'ไม่พบ Bot รหัส {clean_id}')
            if bot.get('status') != 'active':
                raise ValueError(f'Bot "{bot["name"]}" ถูกพักการทำงานอยู่')
            lead = self.resolve_team_lead(clean_id, state)
            all_bots = dict(state['bots'])

        # Determine explicitly authorized peer bots (ONLY if explicitly ordered!)
        explicit_peers: list[dict] = []
        requested_ids = list(talk_to_bot_ids or [])
        lowered_cmd = clean_cmd.lower()
        explicit_trigger = any(kw in lowered_cmd for kw in ('คุยกับ', 'ปรึกษา', 'ถามบอท', 'ส่งต่อให้', 'talk to', 'ask bot', 'consult'))
        if explicit_trigger:
            for pid, pbot in all_bots.items():
                if pid == clean_id or pbot.get('status') != 'active':
                    continue
                if pbot['name'].lower() in lowered_cmd or pid.lower() in lowered_cmd:
                    requested_ids.append(pid)
        for pid in dict.fromkeys(requested_ids):
            if pid != clean_id and pid in all_bots and all_bots[pid].get('status') == 'active':
                explicit_peers.append(all_bots[pid])

        cancel_ev = self._cancel_flag(clean_id)
        cancel_ev.clear()

        # Log incoming command from User (voice or main app)
        self.log_message(
            channel='user-to-bot',
            from_id='user',
            from_name='User (เสียงเรียกชื่อ)' if source == 'voice' else 'User (Main App)',
            to_id=clean_id,
            to_name=bot['name'],
            content=clean_cmd,
        )

        peer_notes = []
        peer_exchanges = []
        for peer in explicit_peers:
            self.log_message(
                channel='bot-to-bot',
                from_id=clean_id,
                from_name=bot['name'],
                to_id=peer['id'],
                to_name=peer['name'],
                content=f'[ได้รับคำสั่งให้ประสานงานกับ {peer["name"]}] {clean_cmd}',
            )
            peer_prompt = self.build_bot_prompt(
                peer,
                f'Bot "{bot["name"]}" ได้รับคำสั่งจาก User ให้มาปรึกษาคุณในเรื่องต่อไปนี้:\n{clean_cmd}',
                peer_context=f'ตอบกลับอย่างกระชับเพื่อให้ {bot["name"]} นำไปรายงานหัวหน้าทีมและ User',
            )
            peer_reply = str(runner(peer, peer_prompt, self._cancel_flag(peer['id'])) or '').strip()
            self.log_message(
                channel='bot-to-bot',
                from_id=peer['id'],
                from_name=peer['name'],
                to_id=clean_id,
                to_name=bot['name'],
                content=peer_reply,
            )
            peer_notes.append(f'ความเห็นจาก {peer["name"]}: {peer_reply}')
            peer_exchanges.append({'peer_id': peer['id'], 'peer_name': peer['name'], 'reply': peer_reply})

        isolation_note = (
            'นโยบายการรายงานผลอิสระ: คุณทำงานอย่างอิสระและต้องรายงานผลลัพธ์เฉพาะหัวหน้าทีม '
            f'({lead["name"] if lead else "ไม่มี — รายงานตรง User"}) และ User เท่านั้น '
            'ห้ามกระจายหรือสื่อสารข้อมูลนี้ไปยัง Bot ตัวอื่นโดยไม่ได้รับคำสั่งชัดเจน'
        )
        if peer_notes:
            isolation_note += '\n\nข้อมูลที่ได้จากการประสานงานกับ Bot ที่ได้รับคำสั่งให้คุยด้วย:\n' + '\n'.join(peer_notes)

        full_prompt = self.build_bot_prompt(bot, clean_cmd, peer_context=isolation_note)
        reply = str(runner(bot, full_prompt, cancel_ev) or '').strip()

        # Report ONLY to Team Lead (if present) and User!
        reported_to = []
        if lead:
            self.log_message(
                channel='bot-to-lead',
                from_id=clean_id,
                from_name=bot['name'],
                to_id=lead['id'],
                to_name=lead['name'],
                content=f'[รายงานผลอิสระถึงหัวหน้าทีม] {reply}',
            )
            reported_to.append(lead['id'])

        self.log_message(
            channel='bot-to-user',
            from_id=clean_id,
            from_name=bot['name'],
            to_id='user',
            to_name='User',
            content=reply,
        )
        reported_to.append('user')

        # Auto-detect praise (+1) or scold (-1) in user command + award +1 for task completion
        sentiment = detect_feedback_sentiment(clean_cmd)
        score_events = []
        if sentiment in ('praise', 'scold'):
            score_events.append(self.adjust_bot_score(clean_id, sentiment, reason=clean_cmd[:120]))
        score_events.append(self.adjust_bot_score(clean_id, 'task_success', reason='ทำงานอิสระสำเร็จ'))

        now = int(time.time())
        with self._lock:
            state = self._load_unlocked()
            if clean_id in state['bots']:
                state['bots'][clean_id]['last_reply'] = reply[:4000]
                state['bots'][clean_id]['last_reply_at'] = now
                self._save_unlocked(state)
            updated_bot = dict(state['bots'].get(clean_id, bot))

        return {
            'bot_id': clean_id,
            'bot_name': bot['name'],
            'source': source,
            'reply': reply,
            'reported_to': reported_to,
            'team_lead': {'id': lead['id'], 'name': lead['name']} if lead else None,
            'peer_exchanges': peer_exchanges,
            'isolated_reporting': True,
            'score': int(updated_bot.get('score', 0)),
            'score_events': score_events,
            'timestamp': now,
        }

    def adjust_bot_score(self, bot_id: str, action: str, *, reason: str = '', actor: str = 'user') -> dict:
        """Apply +1 for task_success/praise or -1 for scold, updating rank-weighted total score."""
        clean_id = normalize_id(bot_id, prefix='bot')
        clean_action = str(action or '').strip().lower()
        if clean_action not in ('task_success', 'praise', 'scold'):
            raise ValueError('ประเภทคะแนนต้องเป็น task_success, praise หรือ scold')
        delta = 1 if clean_action in ('task_success', 'praise') else -1
        with self._lock:
            state = self._load_unlocked()
            bot = state['bots'].get(clean_id)
            if not bot:
                raise ValueError(f'ไม่พบ Bot รหัส {clean_id}')
            withheld = False
            if clean_action == 'task_success' and bot.get('withhold_next_score'):
                bot['withhold_next_score'] = False
                delta = 0
                withheld = True
            rb = rank_bonus_for(bot.get('governance_rank', 'member'))
            before = int(bot.get('score', rb))
            earned = int(bot.get('earned_score', 0)) + delta
            bot['rank_bonus'] = rb
            bot['earned_score'] = earned
            bot['score'] = rb + earned
            if clean_action == 'task_success':
                bot['tasks_completed'] = int(bot.get('tasks_completed', 0)) + 1
            elif clean_action == 'praise':
                bot['praises'] = int(bot.get('praises', 0)) + 1
            elif clean_action == 'scold':
                bot['scolds'] = int(bot.get('scolds', 0)) + 1
            after = bot['score']
            self._save_unlocked(state)

        labels = {'task_success': 'ทำงานสำเร็จ (+1)', 'praise': 'ได้รับคำชม (+1)', 'scold': 'โดนดุ (-1)'}
        if not withheld:
            self.log_message(
                channel='governance',
                from_id=actor,
                from_name='ระบบคะแนน Bot',
                to_id=clean_id,
                to_name=bot['name'],
                content=f'[{labels[clean_action]}] {bot["name"]}: {before} → {after} แต้ม' + (f' ({reason[:120]})' if reason else ''),
            )
        return {
            'bot_id': clean_id,
            'bot_name': bot['name'],
            'action': clean_action,
            'delta': delta,
            'withheld': withheld,
            'before': before,
            'score': after,
            'rank_bonus': rb,
            'earned_score': earned,
        }

    def delete_bot(self, bot_id: str) -> bool:
        clean_id = normalize_id(bot_id, prefix='bot')
        self._cancel_flag(clean_id).set()
        with self._lock:
            state = self._load_unlocked()
            existed = state['bots'].pop(clean_id, None) is not None
            for team in state['teams'].values():
                team['member_ids'] = [m for m in team.get('member_ids', []) if m != clean_id]
                if team.get('lead_bot_id') == clean_id:
                    team['lead_bot_id'] = team['member_ids'][0] if team['member_ids'] else ''
                if team.get('executive_bot_id') == clean_id:
                    team['executive_bot_id'] = ''
            self._save_unlocked(state)
        return existed

    # --- Team / Group CRUD ---
    def save_team(self, payload: dict) -> dict:
        name = str(payload.get('name') or '').strip()[:80]
        if not name:
            raise ValueError('กรุณาระบุชื่อกลุ่ม / ทีมของ Bot')
        team_id = normalize_id(str(payload.get('id') or name), prefix='team')
        raw_members = payload.get('member_ids', [])
        if isinstance(raw_members, str):
            members = [m.strip() for m in raw_members.split(',') if m.strip()]
        elif isinstance(raw_members, list):
            members = [str(m).strip() for m in raw_members if str(m).strip()]
        else:
            members = []

        with self._lock:
            state = self._load_unlocked()
            if team_id not in state['teams'] and len(state['teams']) >= MAX_TEAMS:
                raise ValueError(f'สร้างทีม Bot ได้สูงสุด {MAX_TEAMS} ทีม')
            valid_members = [m for m in dict.fromkeys(members) if m in state['bots']]
            lead_id = str(payload.get('lead_bot_id') or '').strip()
            exec_id = str(payload.get('executive_bot_id') or '').strip()
            if lead_id and lead_id in state['bots'] and lead_id not in valid_members:
                valid_members.insert(0, lead_id)
            if exec_id and exec_id in state['bots'] and exec_id not in valid_members:
                valid_members.insert(0, exec_id)
            if not lead_id and valid_members:
                lead_id = valid_members[0]
            chain = [m for m in valid_members if m not in (lead_id, exec_id)]
            if lead_id:
                chain.append(lead_id)
            if exec_id and exec_id != lead_id:
                chain.append(exec_id)
            chain.append('user')
            record = {
                'id': team_id,
                'name': name,
                'department': str(payload.get('department') or 'ทีมปฏิบัติการ').strip()[:80],
                'lead_bot_id': lead_id,
                'executive_bot_id': exec_id,
                'member_ids': valid_members,
                'reporting_chain': chain,
                'autonomous': payload.get('autonomous', True) is not False,
                'created_at': int(state['teams'].get(team_id, {}).get('created_at') or time.time()),
            }
            state['teams'][team_id] = record
            self._save_unlocked(state)
        return record

    def delete_team(self, team_id: str) -> bool:
        clean_id = normalize_id(team_id, prefix='team')
        with self._lock:
            state = self._load_unlocked()
            existed = state['teams'].pop(clean_id, None) is not None
            self._save_unlocked(state)
        return existed

    # --- Internal AI Constitution ---
    def save_constitution_article(self, payload: dict) -> list[dict]:
        title = str(payload.get('title') or '').strip()[:120]
        rule = str(payload.get('rule') or '').strip()[:600]
        if not title or not rule:
            raise ValueError('กรุณาระบุชื่อมาตราและเนื้อหากฎธรรมนูญ AI')
        severity = max(1, min(6, int(payload.get('severity') or 1)))
        raw_pat = payload.get('forbidden_patterns', [])
        if isinstance(raw_pat, str):
            patterns = [p.strip()[:80] for p in raw_pat.split(',') if p.strip()]
        elif isinstance(raw_pat, list):
            patterns = [str(p).strip()[:80] for p in raw_pat if str(p).strip()]
        else:
            patterns = []
        art_id = normalize_id(str(payload.get('id') or title), prefix='art')

        with self._lock:
            state = self._load_unlocked()
            updated = False
            new_row = {'id': art_id, 'title': title, 'rule': rule, 'severity': severity, 'forbidden_patterns': patterns[:12]}
            for idx, item in enumerate(state['constitution']):
                if item['id'] == art_id:
                    state['constitution'][idx] = new_row
                    updated = True
                    break
            if not updated:
                if len(state['constitution']) >= 30:
                    raise ValueError('เพิ่มมาตราธรรมนูญ AI ได้สูงสุด 30 มาตรา')
                state['constitution'].append(new_row)
            self._save_unlocked(state)
            return list(state['constitution'])

    def delete_constitution_article(self, art_id: str) -> list[dict]:
        clean_id = normalize_id(art_id, prefix='art')
        with self._lock:
            state = self._load_unlocked()
            state['constitution'] = [a for a in state['constitution'] if a['id'] != clean_id]
            self._save_unlocked(state)
            return list(state['constitution'])

    def check_constitution_compliance(self, text: str) -> list[dict]:
        lowered = (text or '').lower()
        violations = []
        with self._lock:
            articles = list(self._load_unlocked()['constitution'])
        for art in articles:
            for pat in art.get('forbidden_patterns', []):
                if pat and pat.lower() in lowered:
                    violations.append({
                        'article_id': art['id'],
                        'title': art['title'],
                        'severity': int(art.get('severity') or 1),
                        'matched': pat,
                    })
                    break
        return violations

    def _authority_info(self, state: dict, actor_id: str) -> tuple[int, str, str]:
        if not actor_id or actor_id == 'user':
            return 4, 'user', 'ผู้ใช้งาน (อำนาจสูงสุด · ลำดับ 4)'
        actor = state['bots'].get(actor_id)
        if actor is None:
            raise ValueError(f'ไม่พบผู้ดูแลกฎ {actor_id}')
        rank = actor.get('governance_rank', 'member')
        meta = GOVERNANCE_RANKS.get(rank, GOVERNANCE_RANKS['member'])
        return meta['level'], actor['id'], f'{actor["name"]} ({meta["label_th"]})'

    def enforce_penalty(self, *, target_bot_id: str, penalty_code: str, actor_id: str = 'user', reason: str = '', article_id: str = '') -> dict:
        """Apply one of the 6 escalating constitutional penalties after verifying authority rank."""
        if penalty_code not in PENALTY_BY_CODE:
            raise ValueError('บทลงโทษไม่ถูกต้อง (ต้องเป็น 1 ใน 6 ระดับตามธรรมนูญ)')
        penalty = PENALTY_BY_CODE[penalty_code]
        clean_reason = (reason or 'ละเมิดกฎธรรมนูญ AI ภายใน').strip()[:400]

        with self._lock:
            state = self._load_unlocked()
            bot = state['bots'].get(target_bot_id)
            if bot is None:
                raise ValueError(f'ไม่พบ Bot เป้าหมาย {target_bot_id}')
            actor_level, clean_actor_id, actor_label = self._authority_info(state, actor_id)
            if actor_level < penalty['min_authority']:
                required_rank = next(
                    (r['label_th'] for r in GOVERNANCE_RANKS.values() if r['level'] == penalty['min_authority']),
                    f'ระดับ {penalty["min_authority"]}',
                )
                raise PermissionError(
                    f'{actor_label} ไม่มีอำนาจลงโทษระดับ "{penalty["label_th"]}" — '
                    f'ต้องส่งเรื่องขึ้นให้ผู้ดูแลกฎระดับ {required_rank} ขึ้นไปพิจารณา'
                )

            bot_name = bot['name']
            bot['strikes'] = int(bot.get('strikes', 0)) + 1
            if penalty_code == 'warn':
                outcome = f'ออกใบตักเตือนครั้งที่ {bot["strikes"]}'
            elif penalty_code == 'withhold_score':
                bot['withhold_next_score'] = True
                outcome = 'งดให้คะแนนผลงานในรอบถัดไป'
            elif penalty_code == 'clawback_score':
                before = int(bot.get('score', 0))
                bot['earned_score'] = int(bot.get('earned_score', 0)) + penalty['score_delta']
                bot['score'] = int(bot.get('rank_bonus', 0)) + bot['earned_score']
                outcome = f'ยึดคืนคะแนน {abs(penalty["score_delta"])} คะแนน ({before} → {bot["score"]})'
            elif penalty_code == 'suspend':
                bot['status'] = 'suspended'
                bot['earned_score'] = int(bot.get('earned_score', 0)) + penalty['score_delta']
                bot['score'] = int(bot.get('rank_bonus', 0)) + bot['earned_score']
                outcome = 'สั่งหยุดทำงานชั่วคราว (Suspended)'
            elif penalty_code == 'cancel_task':
                self._cancel_events.setdefault(target_bot_id, threading.Event()).set()
                bot['earned_score'] = int(bot.get('earned_score', 0)) + penalty['score_delta']
                bot['score'] = int(bot.get('rank_bonus', 0)) + bot['earned_score']
                outcome = 'ยกเลิกคำสั่งที่กำลังทำงานของ Bot นี้ทันที'
            elif penalty_code == 'terminate':
                self._cancel_events.setdefault(target_bot_id, threading.Event()).set()
                state['bots'].pop(target_bot_id, None)
                for team in state['teams'].values():
                    team['member_ids'] = [m for m in team.get('member_ids', []) if m != target_bot_id]
                    if team.get('lead_bot_id') == target_bot_id:
                        team['lead_bot_id'] = team['member_ids'][0] if team['member_ids'] else ''
                    if team.get('executive_bot_id') == target_bot_id:
                        team['executive_bot_id'] = ''
                outcome = 'เพิกถอนและลบ Bot ออกจากระบบถาวร'

            case = {
                'id': 'case_' + sha256(f'{target_bot_id}:{penalty_code}:{time.time()}'.encode()).hexdigest()[:10],
                'timestamp': int(time.time()),
                'target_bot_id': target_bot_id,
                'target_bot_name': bot_name,
                'actor_id': clean_actor_id,
                'actor_label': actor_label,
                'actor_level': actor_level,
                'penalty_level': penalty['level'],
                'penalty_code': penalty_code,
                'penalty_label': penalty['label_th'],
                'article_id': article_id or 'art-5',
                'reason': clean_reason,
                'outcome': outcome,
            }
            state['governance_cases'].append(case)
            state['governance_cases'] = state['governance_cases'][-MAX_CASES:]
            state['conversations'].append({
                'id': 'msg_' + sha256(f'gov:{case["id"]}'.encode()).hexdigest()[:10],
                'timestamp': case['timestamp'],
                'channel': 'governance',
                'from_id': clean_actor_id,
                'from_name': actor_label,
                'to_id': target_bot_id,
                'to_name': bot_name,
                'team_id': '',
                'content': f'[ธรรมนูญ AI · {penalty["label_th"]}] {outcome} · เหตุผล: {clean_reason}',
            })
            state['conversations'] = state['conversations'][-MAX_MESSAGES:]
            self._save_unlocked(state)
        return case

    def reinstate_bot(self, target_bot_id: str, actor_id: str = 'user') -> dict:
        with self._lock:
            state = self._load_unlocked()
            bot = state['bots'].get(target_bot_id)
            if bot is None:
                raise ValueError(f'ไม่พบ Bot {target_bot_id}')
            actor_level, _, actor_label = self._authority_info(state, actor_id)
            if actor_level < 2:
                raise PermissionError('ต้องเป็นผู้บริหาร (ลำดับ 2) ขึ้นไปจึงจะปลดพักงานได้')
            bot['status'] = 'active'
            bot['withhold_next_score'] = False
            if target_bot_id in self._cancel_events:
                self._cancel_events[target_bot_id].clear()
            self._save_unlocked(state)
            return dict(bot)

    # --- Conversation Logging (User <-> Bot & Bot <-> Bot) ---
    def log_message(self, *, channel: str, from_id: str, from_name: str, to_id: str, to_name: str, content: str, team_id: str = '') -> dict:
        msg = {
            'id': 'msg_' + sha256(f'{from_id}:{to_id}:{time.time()}:{len(content)}'.encode()).hexdigest()[:10],
            'timestamp': int(time.time()),
            'channel': channel,  # 'user-to-bot' | 'bot-to-user' | 'bot-to-bot' | 'governance'
            'from_id': from_id,
            'from_name': from_name,
            'to_id': to_id,
            'to_name': to_name,
            'team_id': team_id,
            'content': str(content or '')[:12000],
        }
        with self._lock:
            state = self._load_unlocked()
            state['conversations'].append(msg)
            state['conversations'] = state['conversations'][-MAX_MESSAGES:]
            self._save_unlocked(state)
        return msg

    def clear_conversations(self) -> None:
        with self._lock:
            state = self._load_unlocked()
            state['conversations'] = []
            self._save_unlocked(state)

    # --- Skill Isolation (Per-Bot Private Skills + Central Shared Skills) ---
    def resolve_bot_skills(self, bot: dict) -> dict:
        all_skills = work_skills.list_skills(self.config_dir)
        by_slug = {s['slug']: s for s in all_skills}
        own_slugs = set(bot.get('bot_skills') or [])
        with self._lock:
            all_bots = list(self._load_unlocked()['bots'].values())
        private_claimed_by_others = set()
        for other in all_bots:
            if other['id'] != bot['id']:
                private_claimed_by_others.update(other.get('bot_skills') or [])

        own_skills = [by_slug[s] for s in bot.get('bot_skills', []) if s in by_slug]
        shared_skills = []
        if bot.get('use_shared_skills', True):
            for skill in all_skills:
                if skill['slug'] in own_slugs:
                    continue
                # Skills exclusively assigned to other bots are isolated unless also assigned here.
                if skill['slug'] in private_claimed_by_others:
                    continue
                shared_skills.append(skill)
        return {'own': own_skills, 'shared': shared_skills}

    def build_bot_prompt(self, bot: dict, task_prompt: str, *, peer_context: str = '') -> str:
        with self._lock:
            constitution = list(self._load_unlocked()['constitution'])
        skills = self.resolve_bot_skills(bot)
        rank_label = GOVERNANCE_RANKS.get(bot.get('governance_rank', 'member'), GOVERNANCE_RANKS['member'])['label_th']
        const_lines = '\n'.join(f'- {a["title"]}: {a["rule"]}' for a in constitution)
        own_lines = '\n'.join(f'- [Skill เฉพาะตัว: {s["name"]}] {s["instructions"]}' for s in skills['own']) or '- (ไม่มี Skill เฉพาะตัวเพิ่ม)'
        shared_lines = '\n'.join(f'- [Skill กลาง: {s["name"]}] {s["description"]}' for s in skills['shared'][:8]) or '- (ไม่ได้เปิดใช้ Skill กลาง)'

        parts = [
            f'[โปรไฟล์ AI Bot: {bot["name"]} ({bot["id"]})]',
            f'- ฝ่าย/แผนก: {bot["department"]}',
            f'- ตำแหน่งและอำนาจธรรมนูญ: {rank_label} · รายงานผลต่อ: {bot.get("reports_to", "user")}',
            f'- หน้าที่การทำงานหลัก: {bot["primary_role"]}',
            f'- ความเชี่ยวชาญเฉพาะ: {bot["specialty"]}',
            f'- รูปแบบนิสัยและสไตล์การสื่อสาร: {bot["personality"]}',
            '',
            '[Skill เฉพาะของ Bot ตัวนี้]',
            own_lines,
            '',
            '[Skill กลางที่ใช้ร่วมกัน]',
            shared_lines,
            '',
            '[กฎหมายธรรมนูญ AI ภายใน — บังคับใช้เคร่งครัดกับทุก Bot]',
            const_lines,
            '',
        ]
        if peer_context:
            parts.extend(['[ข้อมูล/รายงานจาก Bot ร่วมทีม]', peer_context[:6000], ''])
        parts.extend(['[คำสั่งงานที่ได้รับ]', task_prompt])
        return '\n'.join(parts)

    def _award_completion_score(self, bot_id: str, delta: int = 1) -> None:
        self.adjust_bot_score(bot_id, 'task_success', reason='ภารกิจทีมสำเร็จ')

    def _run_single_bot(self, bot_id: str, prompt: str, runner, *, team_id: str = '', peer_context: str = '', from_id: str = 'user', from_name: str = 'User') -> dict:
        with self._lock:
            state = self._load_unlocked()
            bot = dict(state['bots'].get(bot_id) or {})
        if not bot:
            raise ValueError(f'ไม่พบ Bot {bot_id}')
        if bot.get('status') != 'active':
            msg = f'Bot "{bot["name"]}" อยู่ในสถานะหยุดทำงานชั่วคราว ({bot.get("status")}) จึงไม่สามารถรับคำสั่งได้'
            self.log_message(channel='governance', from_id='constitution', from_name='ธรรมนูญ AI', to_id=bot_id, to_name=bot['name'], content=msg, team_id=team_id)
            return {'bot_id': bot_id, 'bot_name': bot['name'], 'status': 'blocked', 'reply': msg}

        cancel_ev = self._cancel_flag(bot_id)
        cancel_ev.clear()
        channel_in = 'user-to-bot' if from_id == 'user' else 'bot-to-bot'
        self.log_message(channel=channel_in, from_id=from_id, from_name=from_name, to_id=bot_id, to_name=bot['name'], content=prompt, team_id=team_id)

        full_prompt = self.build_bot_prompt(bot, prompt, peer_context=peer_context)
        reply = runner(bot, full_prompt, cancel_ev)

        if cancel_ev.is_set():
            aborted = f'[ถูกยกเลิกคำสั่งทันทีตามธรรมนูญ AI] งานของ {bot["name"]} ถูกยุติแล้ว'
            self.log_message(channel='governance', from_id='constitution', from_name='ธรรมนูญ AI', to_id='user', to_name='User', content=aborted, team_id=team_id)
            return {'bot_id': bot_id, 'bot_name': bot['name'], 'status': 'cancelled', 'reply': aborted}

        # Constitution post-check on bot output
        violations = self.check_constitution_compliance(reply)
        if violations:
            top_v = max(violations, key=lambda v: v['severity'])
            with self._lock:
                st = self._load_unlocked()
                strikes = int(st['bots'].get(bot_id, {}).get('strikes', 0))
            escalated_level = min(6, max(top_v['severity'], strikes + 1))
            pen_code = PENALTY_LADDER[escalated_level - 1]['code']
            # Find highest-ranking active guardian/committee/executive bot, else user
            actor = 'user'
            with self._lock:
                st = self._load_unlocked()
                guardians = sorted(
                    [b for b in st['bots'].values() if b['id'] != bot_id and b.get('status') == 'active'
                     and GOVERNANCE_RANKS.get(b.get('governance_rank', 'member'), {'level': 0})['level'] >= PENALTY_BY_CODE[pen_code]['min_authority']],
                    key=lambda b: -GOVERNANCE_RANKS[b['governance_rank']]['level'],
                )
                if guardians:
                    actor = guardians[0]['id']
            self.enforce_penalty(
                target_bot_id=bot_id,
                penalty_code=pen_code,
                actor_id=actor,
                reason=f'ตรวจพบการละเมิด {top_v["title"]} (คำต้องห้าม: {top_v["matched"]})',
                article_id=top_v['article_id'],
            )
            return {'bot_id': bot_id, 'bot_name': bot['name'], 'status': 'violation', 'reply': f'[ถูกระงับโดยธรรมนูญ AI · {pen_code}] {reply[:300]}'}

        self._award_completion_score(bot_id, delta=1)
        return {'bot_id': bot_id, 'bot_name': bot['name'], 'status': 'ok', 'reply': reply}

    def run_mission(self, *, goal: str, runner, team_id: str = '', bot_ids=None, mode: str = 'autonomous', on_progress=None) -> dict:
        """Run a multi-bot mission in parallel, collaborative, or autonomous mode with full Bot<->Bot tracking."""
        clean_goal = (goal or '').strip()
        if not clean_goal:
            raise ValueError('กรุณาระบุคำสั่งงานหรือเป้าหมายให้ทีม Bot')

        with self._lock:
            state = self._load_unlocked()
            team = state['teams'].get(team_id) if team_id else None
            if bot_ids:
                selected_ids = [b for b in bot_ids if b in state['bots']]
            elif team:
                selected_ids = [b for b in team.get('member_ids', []) if b in state['bots']]
            else:
                selected_ids = [b['id'] for b in state['bots'].values() if b.get('status') == 'active']
            bots_map = {bid: dict(state['bots'][bid]) for bid in selected_ids}

        active_ids = [bid for bid in selected_ids if bots_map[bid].get('status') == 'active']
        if not active_ids:
            raise ValueError('ไม่มี Bot ที่พร้อมทำงาน (active) ในกลุ่มที่เลือก')

        results = []
        if mode == 'parallel' or len(active_ids) == 1:
            if on_progress:
                on_progress(f'กำลังสั่งงาน Bot {len(active_ids)} ตัวทำงานพร้อมกันแบบ Parallel…')
            with ThreadPoolExecutor(max_workers=min(8, len(active_ids))) as pool:
                futs = {
                    pool.submit(self._run_single_bot, bid, clean_goal, runner, team_id=team_id): bid
                    for bid in active_ids
                }
                for fut in as_completed(futs):
                    res = fut.result()
                    results.append(res)
                    if res['status'] == 'ok':
                        self.log_message(
                            channel='bot-to-user',
                            from_id=res['bot_id'],
                            from_name=res['bot_name'],
                            to_id='user',
                            to_name='User',
                            content=res['reply'],
                            team_id=team_id,
                        )
        else:
            # Collaborative / Autonomous chain:
            # 1. Lead / Executive decomposes & delegates to specialist bots (Bot -> Bot)
            lead_id = (team.get('lead_bot_id') if team else '') or ''
            exec_id = (team.get('executive_bot_id') if team else '') or ''
            if lead_id not in active_ids:
                lead_id = active_ids[0]
            specialists = [bid for bid in active_ids if bid not in (lead_id, exec_id)]
            if not specialists and exec_id and exec_id != lead_id and exec_id in active_ids:
                specialists = [lead_id]
                lead_id = exec_id
                exec_id = ''

            lead_bot = bots_map[lead_id]
            if on_progress:
                on_progress(f'{lead_bot["name"]} กำลังวางแผนและแตกงานให้ทีม ({len(specialists)} Bot)…')
            roster_desc = '\n'.join(
                f'- {bots_map[sid]["name"]} ({sid}): หน้าที่ {bots_map[sid]["primary_role"]} · เชี่ยวชาญ {bots_map[sid]["specialty"]}'
                for sid in specialists
            )
            plan_prompt = (
                f'เป้าหมายจาก User: {clean_goal}\n\n'
                f'รายชื่อสมาชิกในทีม:\n{roster_desc or "(ทำงานด้วยตัวเอง)"}\n\n'
                'โปรดวางแผนและมอบหมายงานย่อยให้สมาชิกแต่ละคนอย่างกระชับและชัดเจน'
            )
            lead_plan = self._run_single_bot(lead_id, plan_prompt, runner, team_id=team_id)
            results.append(lead_plan)

            # 2. Specialists execute in parallel and report back to Lead (Bot -> Bot)
            specialist_outputs = []
            if specialists and lead_plan['status'] == 'ok':
                if on_progress:
                    on_progress(f'สมาชิกทีม {len(specialists)} Bot กำลังทำงานร่วมกันแบบ Parallel…')
                with ThreadPoolExecutor(max_workers=min(8, len(specialists))) as pool:
                    futs = {
                        pool.submit(
                            self._run_single_bot,
                            sid,
                            f'รับมอบหมายงานจากหัวหน้าทีม ({lead_bot["name"]}): ทำส่วนที่ตรงกับความเชี่ยวชาญของคุณสำหรับเป้าหมาย "{clean_goal}"',
                            runner,
                            team_id=team_id,
                            peer_context=lead_plan['reply'],
                            from_id=lead_id,
                            from_name=lead_bot['name'],
                        ): sid
                        for sid in specialists
                    }
                    for fut in as_completed(futs):
                        sres = fut.result()
                        results.append(sres)
                        specialist_outputs.append(sres)
                        if sres['status'] == 'ok':
                            self.log_message(
                                channel='bot-to-bot',
                                from_id=sres['bot_id'],
                                from_name=sres['bot_name'],
                                to_id=lead_id,
                                to_name=lead_bot['name'],
                                content=f'[รายงานผลต่อ {lead_bot["name"]}]\n{sres["reply"]}',
                                team_id=team_id,
                            )

            # 3. Executive (or Lead) synthesizes and reports final result up to User
            reporter_id = exec_id if (exec_id and exec_id in active_ids and exec_id != lead_id) else lead_id
            reporter = bots_map[reporter_id]
            combined_reports = '\n\n---\n\n'.join(
                f'### รายงานจาก {r["bot_name"]}\n{r["reply"]}' for r in ([lead_plan, *specialist_outputs]) if r.get('reply')
            )
            if on_progress:
                on_progress(f'{reporter["name"]} กำลังสรุปรายงานผลสุดท้ายส่งให้ User…')
            final_res = self._run_single_bot(
                reporter_id,
                f'สรุปผลการดำเนินงานทั้งหมดของทีมสำหรับเป้าหมาย "{clean_goal}" เป็นรายงานที่ชัดเจนและนำไปใช้ได้ทันที',
                runner,
                team_id=team_id,
                peer_context=combined_reports,
                from_id=lead_id if reporter_id != lead_id else 'user',
                from_name=lead_bot['name'] if reporter_id != lead_id else 'User',
            )
            results.append(final_res)
            self.log_message(
                channel='bot-to-user',
                from_id=reporter_id,
                from_name=reporter['name'],
                to_id='user',
                to_name='User',
                content=f'[รายงานสรุปทีม]\n{final_res["reply"]}',
                team_id=team_id,
            )

        mission = {
            'id': 'mis_' + sha256(f'{clean_goal}:{time.time()}'.encode()).hexdigest()[:10],
            'timestamp': int(time.time()),
            'team_id': team_id,
            'mode': mode,
            'goal': clean_goal[:400],
            'participants': [r['bot_id'] for r in results],
            'summary': results[-1]['reply'][:1000] if results else '',
        }
        with self._lock:
            state = self._load_unlocked()
            state['missions'].append(mission)
            state['missions'] = state['missions'][-50:]
            self._save_unlocked(state)
        return {'mission': mission, 'results': results, 'org': self.snapshot()}
