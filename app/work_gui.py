"""Launch the local PASADHI Work browser UI."""
import argparse
import base64
from collections import deque
import csv
from hashlib import sha256
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import io
import json
import math
import os
from pathlib import Path
import re
import secrets
import shutil
import struct
import subprocess
import sys
import tempfile
import threading
import time
from urllib.parse import parse_qs, urlsplit
import wave
import webbrowser
import xml.etree.ElementTree as ET
import zipfile

from pasadhi.app import DESKTOP_VERSION, budget, core_runtime, identity, probe, shared_ai, work_agent, work_agents_org, work_audit, work_browser, work_domains, work_fleet, work_groups, work_media, work_memory, work_model_catalog, work_ocr, work_pqc_payment, work_presets, work_rag, work_skills, work_storage, work_terminal, work_update, work_vps


ASSETS = Path(__file__).with_name('work_ui')
LOGO_NAME = 'logo-light-transparent.png'
LOGO = ASSETS / LOGO_NAME
if not LOGO.is_file():
    LOGO = ASSETS.parents[1] / 'brand' / LOGO_NAME
ICON_PNG = ASSETS / 'pasadhi-256.png'
if not ICON_PNG.is_file():
    ICON_PNG = ASSETS.parents[1] / 'brand' / 'pasadhi-256.png'
if not ICON_PNG.is_file():
    ICON_PNG = LOGO
ICON_PNG_512 = ASSETS / 'pasadhi-512.png'
if not ICON_PNG_512.is_file():
    ICON_PNG_512 = ASSETS.parents[1] / 'brand' / 'pasadhi-512.png'
if not ICON_PNG_512.is_file():
    ICON_PNG_512 = ICON_PNG
ICON_ICO = ASSETS / 'pasadhi.ico'
if not ICON_ICO.is_file():
    ICON_ICO = ASSETS.parents[1] / 'brand' / 'pasadhi.ico'
IMAGE_UPLOADS = {'.png', '.jpg', '.jpeg', '.webp', '.gif', '.bmp', '.tif', '.tiff', '.svg'}
AUDIO_UPLOADS = {'.wav', '.mp3', '.m4a', '.flac', '.ogg', '.aac', '.opus'}
VIDEO_UPLOADS = {'.mp4', '.mov', '.mkv', '.webm', '.avi', '.m4v'}
OFFICE_UPLOADS = {'.docx', '.xlsx', '.pptx'}
CAD3D_UPLOADS = {'.stl', '.obj', '.ply', '.dxf', '.gltf', '.glb', '.step', '.stp', '.iges', '.igs', '.fbx'}
TEXT_UPLOADS = {
    '.md', '.txt', '.csv', '.tsv', '.json', '.xml', '.yaml', '.yml', '.toml', '.ini', '.log',
    '.html', '.htm', '.css', '.js', '.ts', '.tsx', '.jsx', '.py', '.rs', '.go', '.cpp', '.cc',
    '.c', '.h', '.hpp', '.java', '.kt', '.sh', '.ps1', '.sql', '.rb', '.php', '.lua', '.zig',
    '.dart', '.swift', '.r', '.jl', '.cs',
}
UPLOADS = IMAGE_UPLOADS | AUDIO_UPLOADS | VIDEO_UPLOADS | OFFICE_UPLOADS | CAD3D_UPLOADS | TEXT_UPLOADS | {'.pdf'}
FILE_MIMES = {
    '.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.webp': 'image/webp',
    '.gif': 'image/gif', '.bmp': 'image/bmp', '.tif': 'image/tiff', '.tiff': 'image/tiff',
    '.svg': 'image/svg+xml', '.pdf': 'application/pdf',
    '.mp4': 'video/mp4', '.m4v': 'video/mp4', '.webm': 'video/webm', '.mov': 'video/quicktime',
    '.mkv': 'video/x-matroska', '.avi': 'video/x-msvideo',
    '.wav': 'audio/wav', '.mp3': 'audio/mpeg', '.m4a': 'audio/mp4', '.ogg': 'audio/ogg',
    '.flac': 'audio/flac', '.aac': 'audio/aac', '.opus': 'audio/opus',
}
MAX_BODY = 64 * 1024 * 1024
MAX_CHAT_ATTACHMENTS = 12
MAX_CHAT_URLS = 5
MAX_FILE_TEXT_CHARS = 16000
MAX_OFFICE_XML_BYTES = 10 * 1024 * 1024
_URL_RE = re.compile(r'https?://[^\s<>"\'`)\]]+', re.IGNORECASE)


def extract_urls_from_text(text, limit=MAX_CHAT_URLS):
    if not isinstance(text, str) or not text:
        return []
    found = []
    seen = set()
    for match in _URL_RE.findall(text):
        cleaned = match.rstrip('.,;:!?')
        if cleaned and cleaned not in seen:
            seen.add(cleaned)
            found.append(cleaned)
            if len(found) >= limit:
                break
    return found


def extract_office_structured(path: Path) -> dict:
    """Extract structured paragraphs (Word), sheet rows (Excel), or slide cards (PowerPoint) safely."""
    suffix = path.suffix.lower()
    total_read = 0
    with zipfile.ZipFile(path, 'r') as zf:
        names = zf.namelist()
        if suffix == '.docx':
            paragraphs = []
            for target in ('word/document.xml', 'word/header1.xml', 'word/footer1.xml'):
                if target not in names:
                    continue
                info = zf.getinfo(target)
                if info.file_size > MAX_OFFICE_XML_BYTES:
                    continue
                raw = zf.read(target)
                try:
                    root = ET.fromstring(raw)
                except ET.ParseError:
                    continue
                for elem in root.iter():
                    if elem.tag.endswith('}p'):
                        line = ''.join(t for t in elem.itertext() if t).strip()
                        if line:
                            paragraphs.append(line)
                            if len(paragraphs) >= 400:
                                break
            return {'kind': 'word', 'paragraphs': paragraphs, 'text': '\n\n'.join(paragraphs)[:MAX_FILE_TEXT_CHARS]}

        if suffix == '.xlsx':
            shared = []
            if 'xl/sharedStrings.xml' in names and zf.getinfo('xl/sharedStrings.xml').file_size <= MAX_OFFICE_XML_BYTES:
                try:
                    sroot = ET.fromstring(zf.read('xl/sharedStrings.xml'))
                    for si in sroot.iter():
                        if si.tag.endswith('}si'):
                            shared.append(''.join(t for t in si.itertext() if t))
                except ET.ParseError:
                    pass
            sheets = []
            sheet_names = sorted(n for n in names if re.fullmatch(r'xl/worksheets/sheet\d+\.xml', n))
            for idx, sname in enumerate(sheet_names[:8], start=1):
                info = zf.getinfo(sname)
                if info.file_size > MAX_OFFICE_XML_BYTES or total_read + info.file_size > MAX_OFFICE_XML_BYTES * 2:
                    continue
                total_read += info.file_size
                rows = []
                try:
                    root = ET.fromstring(zf.read(sname))
                except ET.ParseError:
                    continue
                for row_el in root.iter():
                    if not row_el.tag.endswith('}row'):
                        continue
                    row_vals = []
                    for cell in row_el:
                        if not cell.tag.endswith('}c'):
                            continue
                        ctype = cell.attrib.get('t', '')
                        val = ''
                        for child in cell:
                            if child.tag.endswith('}v') and child.text is not None:
                                if ctype == 's' and child.text.isdigit():
                                    pos = int(child.text)
                                    val = shared[pos] if 0 <= pos < len(shared) else child.text
                                else:
                                    val = child.text
                            elif child.tag.endswith('}is'):
                                val = ''.join(t for t in child.itertext() if t)
                        row_vals.append(val[:200])
                        if len(row_vals) >= 30:
                            break
                    if any(v != '' for v in row_vals):
                        rows.append(row_vals)
                    if len(rows) >= 120:
                        break
                sheets.append({'name': f'Sheet {idx}', 'rows': rows})
            return {'kind': 'spreadsheet', 'sheets': sheets}

        # PowerPoint (.pptx)
        slides = []
        slide_files = sorted(
            (n for n in names if re.fullmatch(r'ppt/slides/slide\d+\.xml', n)),
            key=lambda s: int(re.search(r'(\d+)', Path(s).stem).group(1)),
        )
        for idx, sname in enumerate(slide_files[:60], start=1):
            info = zf.getinfo(sname)
            if info.file_size > MAX_OFFICE_XML_BYTES or total_read + info.file_size > MAX_OFFICE_XML_BYTES * 2:
                continue
            total_read += info.file_size
            lines = []
            try:
                root = ET.fromstring(zf.read(sname))
            except ET.ParseError:
                continue
            for p_el in root.iter():
                if p_el.tag.endswith('}p'):
                    txt = ''.join(t for t in p_el.itertext() if t).strip()
                    if txt:
                        lines.append(txt)
            slides.append({'index': idx, 'lines': lines})
        return {'kind': 'slides', 'slides': slides}


def parse_cad3d_preview(path: Path) -> dict:
    """Parse STL, OBJ, PLY, DXF, and CAD/3D headers into 3D wireframe segments & stats for the Side Window."""
    suffix = path.suffix.lower()
    raw_bytes = path.read_bytes()
    max_segs = 3200
    segments = []
    stats = {'format': suffix.lstrip('.').upper(), 'bytes': len(raw_bytes)}
    summary = ''

    def _add_seg(a, b):
        if len(segments) < max_segs:
            segments.append([round(float(a[0]), 4), round(float(a[1]), 4), round(float(a[2]), 4),
                             round(float(b[0]), 4), round(float(b[1]), 4), round(float(b[2]), 4)])

    if suffix == '.stl':
        is_binary = len(raw_bytes) >= 84 and (84 + struct.unpack('<I', raw_bytes[80:84])[0] * 50 == len(raw_bytes))
        if is_binary:
            tri_count = struct.unpack('<I', raw_bytes[80:84])[0]
            stats['triangles'] = tri_count
            stats['encoding'] = 'binary'
            step = max(1, tri_count // (max_segs // 3))
            for i in range(0, tri_count, step):
                off = 84 + i * 50 + 12
                v1 = struct.unpack('<fff', raw_bytes[off:off + 12])
                v2 = struct.unpack('<fff', raw_bytes[off + 12:off + 24])
                v3 = struct.unpack('<fff', raw_bytes[off + 24:off + 36])
                _add_seg(v1, v2)
                _add_seg(v2, v3)
                _add_seg(v3, v1)
        else:
            text = raw_bytes.decode('utf-8', errors='replace')
            verts = []
            tri_count = 0
            for line in text.splitlines():
                parts = line.strip().split()
                if len(parts) == 4 and parts[0].lower() == 'vertex':
                    try:
                        verts.append((float(parts[1]), float(parts[2]), float(parts[3])))
                    except ValueError:
                        continue
                    if len(verts) == 3:
                        tri_count += 1
                        _add_seg(verts[0], verts[1])
                        _add_seg(verts[1], verts[2])
                        _add_seg(verts[2], verts[0])
                        verts.clear()
            stats['triangles'] = tri_count
            stats['encoding'] = 'ascii'

    elif suffix == '.obj':
        text = raw_bytes.decode('utf-8', errors='replace')
        verts = []
        faces = 0
        for line in text.splitlines():
            line = line.strip()
            if line.startswith('v '):
                parts = line.split()
                if len(parts) >= 4:
                    try:
                        verts.append((float(parts[1]), float(parts[2]), float(parts[3])))
                    except ValueError:
                        pass
            elif line.startswith('f '):
                idxs = []
                for tok in line.split()[1:]:
                    idx_s = tok.split('/')[0]
                    if idx_s.lstrip('-').isdigit():
                        iv = int(idx_s)
                        iv = iv - 1 if iv > 0 else len(verts) + iv
                        if 0 <= iv < len(verts):
                            idxs.append(iv)
                if len(idxs) >= 2:
                    faces += 1
                    for j in range(len(idxs)):
                        _add_seg(verts[idxs[j]], verts[idxs[(j + 1) % len(idxs)]])
        stats['vertices'] = len(verts)
        stats['faces'] = faces

    elif suffix == '.ply':
        text = raw_bytes[:512 * 1024].decode('utf-8', errors='replace')
        lines = text.splitlines()
        v_count = f_count = 0
        end_hdr = -1
        for i, line in enumerate(lines):
            parts = line.strip().split()
            if len(parts) == 3 and parts[0] == 'element' and parts[1] == 'vertex':
                v_count = int(parts[2])
            elif len(parts) == 3 and parts[0] == 'element' and parts[1] == 'face':
                f_count = int(parts[2])
            elif line.strip() == 'end_header':
                end_hdr = i + 1
                break
        stats['vertices'] = v_count
        stats['faces'] = f_count
        if end_hdr > 0 and 'ascii' in '\n'.join(lines[:end_hdr]).lower():
            verts = []
            for line in lines[end_hdr:end_hdr + min(v_count, 5000)]:
                parts = line.split()
                if len(parts) >= 3:
                    try:
                        verts.append((float(parts[0]), float(parts[1]), float(parts[2])))
                    except ValueError:
                        pass
            for line in lines[end_hdr + v_count:end_hdr + v_count + min(f_count, 5000)]:
                parts = line.split()
                if len(parts) >= 4 and parts[0].isdigit():
                    n = int(parts[0])
                    idxs = [int(x) for x in parts[1:1 + n] if x.isdigit() and int(x) < len(verts)]
                    for j in range(len(idxs)):
                        _add_seg(verts[idxs[j]], verts[idxs[(j + 1) % len(idxs)]])

    elif suffix == '.dxf':
        lines = raw_bytes.decode('utf-8', errors='replace').splitlines()
        entities = 0
        i = 0
        n = len(lines)
        while i + 1 < n:
            code = lines[i].strip()
            val = lines[i + 1].strip()
            if code == '0' and val in ('LINE', 'CIRCLE', 'LWPOLYLINE', '3DFACE'):
                etype = val
                entities += 1
                props = {}
                poly_pts = []
                cur_x = None
                i += 2
                while i + 1 < n and lines[i].strip() != '0':
                    c = lines[i].strip()
                    v = lines[i + 1].strip()
                    try:
                        fv = float(v)
                        if etype == 'LWPOLYLINE' and c == '10':
                            cur_x = fv
                        elif etype == 'LWPOLYLINE' and c == '20' and cur_x is not None:
                            poly_pts.append((cur_x, fv, 0.0))
                            cur_x = None
                        else:
                            props[c] = fv
                    except ValueError:
                        pass
                    i += 2
                if etype == 'LINE' and '10' in props and '11' in props:
                    _add_seg((props.get('10', 0), props.get('20', 0), props.get('30', 0)),
                             (props.get('11', 0), props.get('21', 0), props.get('31', 0)))
                elif etype == 'CIRCLE' and '40' in props:
                    cx, cy, cz, r = props.get('10', 0), props.get('20', 0), props.get('30', 0), props['40']
                    steps = 24
                    for k in range(steps):
                        a1 = 2 * math.pi * k / steps
                        a2 = 2 * math.pi * ((k + 1) % steps) / steps
                        _add_seg((cx + r * math.cos(a1), cy + r * math.sin(a1), cz),
                                 (cx + r * math.cos(a2), cy + r * math.sin(a2), cz))
                elif etype == 'LWPOLYLINE' and len(poly_pts) >= 2:
                    for k in range(len(poly_pts) - 1):
                        _add_seg(poly_pts[k], poly_pts[k + 1])
                elif etype == '3DFACE' and '10' in props and '11' in props and '12' in props:
                    p1 = (props.get('10', 0), props.get('20', 0), props.get('30', 0))
                    p2 = (props.get('11', 0), props.get('21', 0), props.get('31', 0))
                    p3 = (props.get('12', 0), props.get('22', 0), props.get('32', 0))
                    _add_seg(p1, p2)
                    _add_seg(p2, p3)
                    _add_seg(p3, p1)
                continue
            i += 2
        stats['cad_entities'] = entities

    else:
        # STEP / IGES / GLTF / GLB / FBX metadata inspection
        if suffix == '.gltf':
            try:
                g = json.loads(raw_bytes.decode('utf-8', errors='replace'))
                stats['meshes'] = len(g.get('meshes', []))
                stats['nodes'] = len(g.get('nodes', []))
                stats['materials'] = len(g.get('materials', []))
                summary = json.dumps({k: g.get(k) for k in ('asset', 'scenes', 'nodes', 'meshes') if k in g}, ensure_ascii=False, indent=2)[:4000]
            except Exception:
                summary = 'glTF 3D asset'
        elif suffix in ('.step', '.stp', '.iges', '.igs'):
            txt = raw_bytes[:128 * 1024].decode('utf-8', errors='replace')
            stats['cad_lines'] = txt.count('\n')
            summary = '\n'.join(txt.splitlines()[:45])[:4000]
        else:
            summary = f'Binary 3D/CAD model ({suffix.lstrip(".").upper()}, {len(raw_bytes):,} bytes)'

    bounds = None
    if segments:
        xs = [p for s in segments for p in (s[0], s[3])]
        ys = [p for s in segments for p in (s[1], s[4])]
        zs = [p for s in segments for p in (s[2], s[5])]
        bounds = {
            'min': [round(min(xs), 4), round(min(ys), 4), round(min(zs), 4)],
            'max': [round(max(xs), 4), round(max(ys), 4), round(max(zs), 4)],
        }
    return {
        'kind': 'cad3d',
        'format': suffix.lstrip('.').upper(),
        'stats': stats,
        'segments': segments,
        'bounds': bounds,
        'summary': summary,
    }


def extract_office_text(path: Path) -> str:
    """Safely extract readable text from .docx/.xlsx/.pptx using stdlib zipfile + XML with zip-bomb caps."""
    suffix = path.suffix.lower()
    chunks = []
    total_read = 0
    with zipfile.ZipFile(path, 'r') as zf:
        names = zf.namelist()
        if suffix == '.docx':
            targets = [n for n in names if n in ('word/document.xml', 'word/header1.xml', 'word/footer1.xml')]
        elif suffix == '.xlsx':
            targets = [n for n in names if n == 'xl/sharedStrings.xml' or re.fullmatch(r'xl/worksheets/sheet\d+\.xml', n)]
        else:
            targets = sorted(n for n in names if re.fullmatch(r'ppt/slides/slide\d+\.xml', n))
        for name in targets[:40]:
            info = zf.getinfo(name)
            if info.file_size > MAX_OFFICE_XML_BYTES or total_read + info.file_size > MAX_OFFICE_XML_BYTES * 2:
                continue
            raw = zf.read(name)
            total_read += len(raw)
            try:
                root = ET.fromstring(raw)
            except ET.ParseError:
                continue
            texts = [t.strip() for t in root.itertext() if t and t.strip()]
            if texts:
                chunks.append(' '.join(texts))
    return '\n'.join(chunks)[:MAX_FILE_TEXT_CHARS]


def probe_media_duration(path: Path) -> str:
    """Best-effort media duration metadata (WAV stdlib or ffprobe if available)."""
    if path.suffix.lower() == '.wav':
        try:
            with wave.open(str(path), 'rb') as wf:
                rate = wf.getframerate() or 1
                secs = wf.getnframes() / rate
                return f'{secs:.1f}s ({wf.getnchannels()}ch, {rate} Hz)'
        except Exception:
            pass
    ffprobe = shutil.which('ffprobe')
    if ffprobe:
        try:
            proc = subprocess.run(
                [ffprobe, '-v', 'error', '-show_entries', 'format=duration',
                 '-of', 'default=noprint_wrappers=1:nokey=1', str(path)],
                capture_output=True, stdin=subprocess.DEVNULL, text=True, timeout=10,
                creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0),
            )
            if proc.returncode == 0 and proc.stdout.strip():
                return f'{float(proc.stdout.strip()):.1f}s'
        except Exception:
            pass
    return ''


def extract_video_frame(video_path: Path, output_jpg: Path) -> bool:
    """Best-effort single keyframe JPEG extraction for video vision analysis."""
    ffmpeg = shutil.which('ffmpeg')
    if not ffmpeg:
        return False
    try:
        proc = subprocess.run(
            [ffmpeg, '-hide_banner', '-loglevel', 'error', '-nostdin', '-y',
             '-protocol_whitelist', 'file,pipe', '-i', str(video_path),
             '-ss', '00:00:01', '-frames:v', '1', '-q:v', '3', str(output_jpg)],
            capture_output=True, stdin=subprocess.DEVNULL, timeout=20,
            creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0),
        )
        if proc.returncode == 0 and output_jpg.is_file() and output_jpg.stat().st_size > 0:
            return True
        proc2 = subprocess.run(
            [ffmpeg, '-hide_banner', '-loglevel', 'error', '-nostdin', '-y',
             '-protocol_whitelist', 'file,pipe', '-i', str(video_path),
             '-frames:v', '1', '-q:v', '3', str(output_jpg)],
            capture_output=True, stdin=subprocess.DEVNULL, timeout=20,
            creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0),
        )
        return proc2.returncode == 0 and output_jpg.is_file() and output_jpg.stat().st_size > 0
    except Exception:
        return False
GLOBAL_CENTER_PAYMENT_URL = 'https://campong.co.th/projects/pasadhi/payment'
BILLING_ENABLED = os.environ.get('PASADHI_BILLING_ENABLED') == '1'
STRIPE_SUBSCRIPTION_PLANS = {
    'starter': {'product_id': 'prod_VlGaS1DOQYQZ2G', 'thb': 300, 'credits': 300, 'interval': 'month'},
    'pro': {'product_id': 'prod_VlGb0QJ3ibquPl', 'thb': 1490, 'credits': 1640, 'interval': 'month'},
    'team': {'product_id': 'prod_VlGdvc2x7541d1', 'thb': 4900, 'credits': 5880, 'interval': 'month'},
    'enterprise': {'product_id': 'prod_VlGh8rH7xwcYMS', 'thb': 18900, 'credits': 24570, 'interval': 'month'},
}
PAYMENT_PLANS = {'', *STRIPE_SUBSCRIPTION_PLANS}


def payment_url(plan='', *, device_id='', machine_token='', pqc_fp='', pqc_fragment=''):
    if plan is None:
        plan = ''
    if not isinstance(plan, str) or plan not in PAYMENT_PLANS:
        raise ValueError('แพ็กเกจเครดิตไม่ถูกต้อง')
    params = []
    if plan:
        params.append(f'plan={plan}')
        params.append(f'product={STRIPE_SUBSCRIPTION_PLANS[plan]["product_id"]}')
    params.extend(('billing=monthly', 'method=stripe', 'pqc=mlkem768-v1', 'source=pasadhi-work', f'v={DESKTOP_VERSION}'))
    if device_id:
        if not isinstance(device_id, str) or not re.fullmatch(r'psd_[a-f0-9]{16}', device_id):
            raise ValueError('รหัสเครื่องไม่ถูกต้อง')
        params.append(f'device={device_id}')
    if machine_token:
        if not isinstance(machine_token, str) or not re.fullmatch(r'[a-f0-9]{16,64}', machine_token):
            raise ValueError('Machine Token ไม่ถูกต้อง')
        params.append(f'machine_token={machine_token}')
    if pqc_fp:
        if not isinstance(pqc_fp, str) or not re.fullmatch(r'mlkem768_[a-f0-9]{16,32}', pqc_fp):
            raise ValueError('PQC Key Fingerprint ไม่ถูกต้อง')
        params.append(f'pqc_fp={pqc_fp}')
    url = f'{GLOBAL_CENTER_PAYMENT_URL}?' + '&'.join(params)
    if pqc_fragment:
        if not isinstance(pqc_fragment, str) or not re.fullmatch(r'[A-Za-z0-9_.=&-]{1,131072}', pqc_fragment):
            raise ValueError('รูปแบบข้อมูลเข้ารหัส PQC ไม่ถูกต้อง')
        url += '#' + pqc_fragment
    return url


ALLOWED_THEMES = ('light', 'pearl', 'vibrant', 'dark', 'grayscale', 'bw', 'blind')
THEME_LABELS = {
    'light': 'สว่าง (Light)',
    'pearl': 'ขาวมุก (Pearl White)',
    'vibrant': 'สีสดใส (Vibrant)',
    'dark': 'โหมดมืด (Dark Mode)',
    'grayscale': 'โทนเทา (Gray Scale)',
    'bw': 'ขาว-ดำ คอนทราสต์สูง (Black & White)',
    'blind': 'โหมดคนตาบอด (Blind / Screen Reader + Voice)',
}


def probe_os_workspace_access(ws_path: Path) -> dict:
    """Check real OS-level read/write permissions for the workspace folder across Windows, macOS, and Linux."""
    os_name = {'nt': 'Windows'}.get(os.name) or ('macOS' if sys.platform == 'darwin' else 'Linux')
    resolved = Path(ws_path).expanduser().resolve()
    exists = resolved.exists()
    is_dir = resolved.is_dir()
    readable = bool(is_dir and os.access(resolved, os.R_OK))
    writable = False
    error_detail = ''
    if is_dir:
        probe_file = None
        try:
            with tempfile.NamedTemporaryFile(dir=resolved, prefix='.pasadhi-rw-', delete=False) as tf:
                probe_file = Path(tf.name)
                tf.write(b'ok')
            writable = True
        except OSError as exc:
            error_detail = str(exc)[:180]
        finally:
            if probe_file is not None:
                probe_file.unlink(missing_ok=True)
    elif not exists:
        parent = resolved.parent
        writable = bool(parent.is_dir() and os.access(parent, os.W_OK))
        error_detail = 'ยังไม่พบโฟลเดอร์ Workspace (ระบบสามารถสร้างให้เมื่อกดอนุญาต)'

    hint = ''
    if not readable or not writable:
        if os_name == 'Windows':
            hint = 'Windows: ตรวจสอบ Windows Security → Controlled folder access หรือสิทธิ์ Properties → Security ของโฟลเดอร์นี้'
        elif os_name == 'macOS':
            hint = 'macOS: เปิด System Settings → Privacy & Security → Files and Folders แล้วอนุญาต PASADHI เข้าถึงโฟลเดอร์นี้'
        else:
            hint = f'Linux: ตรวจสอบสิทธิ์โฟลเดอร์ด้วยคำสั่ง chmod u+rwX "{resolved}" หรือ chown ให้ตรงกับผู้ใช้ปัจจุบัน'

    return {
        'os_name': os_name,
        'path': str(resolved),
        'exists': exists,
        'is_dir': is_dir,
        'readable': readable,
        'writable': writable,
        'hint': hint,
        'error': error_detail,
    }


class Workspace:
    def __init__(self, storage):
        self.storage = storage
        self.config = identity.config_dir() / 'config.json'
        self.lock = threading.Lock()
        self.config_lock = threading.Lock()
        self.updater = work_update.Updater(self.config.parent, DESKTOP_VERSION)
        self.broadcaster = work_groups.GroupBroadcaster()
        self.lan_server = work_groups.LanGroupServer(local_worker_provider=self.worker_resources)
        self.lan_heartbeat = work_groups.LanHeartbeatRunner(resource_provider=self.worker_resources)
        self.domain_gateway = work_domains.LocalDomainGateway()
        self.terminal_sessions = work_terminal.TerminalSessionManager()
        self.agent_org = work_agents_org.AgentOrganization(self.config.parent)
        self.admin = work_audit.AdminGovernor(self.config.parent)
        self.events = deque()
        self.review = None
        self.thread = None
        self._restore_active_lan_group()
        self._restore_local_domains()

    def discover_groups(self, *, auto_join=False):
        result = work_fleet.discover(self.config.parent, broadcaster=self.broadcaster)
        result['auto_joined'] = None
        if not auto_join:
            return result
        current = self.fleet_group()
        profiles = work_fleet.profiles(self.config.parent)
        # Do not disrupt a machine actively hosting its own Coordinator group or explicitly exited.
        if current == 'none':
            return result
        if current in profiles:
            meta = work_groups.load_group_profile(profiles[current])
            if work_fleet._is_lan_group_profile(meta) and meta.get('local_host'):
                return result
        remote_peers = [item for item in result.get('discovered', []) if not item.get('is_local')]
        if not remote_peers:
            return result
        # If not yet in a valid configured group, or if the currently joined remote group disappeared/changed host, auto-activate.
        target = None
        if current not in profiles:
            target = remote_peers[0]
        else:
            meta = work_groups.load_group_profile(profiles[current])
            if work_fleet._is_lan_group_profile(meta) and not meta.get('local_host'):
                cur_host = str(meta.get('host') or '')
                cur_port = int(meta.get('port') or 9443)
                still_live = any(
                    item['id'] == current and item.get('host') == cur_host and int(item.get('port', 9443)) == cur_port
                    for item in remote_peers
                )
                if not still_live:
                    same_name = next((item for item in remote_peers if item['id'] == current), None)
                    target = same_name or remote_peers[0]
        if target is not None:
            try:
                self.join_group(target['id'], discovered=target)
                result['auto_joined'] = target['id']
                result['auto_joined_host'] = f"{target.get('host', '')}:{target.get('port', 9443)}"
            except ValueError:
                pass
        return result

    def _restore_active_lan_group(self):
        try:
            group = self.fleet_group()
            if not group or group == 'none':
                return
            profile_path = work_fleet.profiles(self.config.parent).get(group)
            if not profile_path:
                return
            meta = work_groups.load_group_profile(profile_path)
            if not work_fleet._is_lan_group_profile(meta):
                return
            host = str(meta.get('host') or work_groups.primary_lan_ip())
            port = work_groups.validate_port(int(meta.get('port', 9443)))
            coord = meta.get('coordinator') if isinstance(meta.get('coordinator'), dict) else {}
            if meta.get('local_host'):
                record = {
                    'id': group,
                    'label': str(meta.get('label') or group)[:60],
                    'coordinator': coord.get('id') or work_groups.host_coordinator_id(),
                    'host': work_groups.primary_lan_ip(),
                    'port': port,
                    'url': f'http://{work_groups.primary_lan_ip()}:{port}',
                    'pqc': str(meta.get('pqc') or 'TLS1.3-X25519MLKEM768'),
                    'fingerprint': str(meta.get('fingerprint') or work_groups.group_fingerprint(group, work_groups.host_coordinator_id())),
                }
                self.lan_server.register_group(record)
                if meta.get('announced', True):
                    self.broadcaster.announce(record)
            else:
                self.lan_heartbeat.set_target(host, port, group)
        except Exception:
            pass

    def _restore_local_domains(self):
        try:
            config, _ = self.read_settings()
            saved = config.get('local_domains')
            if isinstance(saved, list) and saved:
                for item in saved:
                    if not isinstance(item, dict):
                        continue
                    try:
                        self.domain_gateway.register_app(
                            item.get('slug', ''),
                            name=item.get('name', ''),
                            target_host=item.get('target_host', '127.0.0.1'),
                            target_port=int(item.get('target_port', 8000)),
                            protocol=item.get('protocol', 'http'),
                        )
                    except (ValueError, TypeError):
                        continue
        except Exception:
            pass

    def close(self):
        self.terminal_sessions.close_all()
        self.domain_gateway.close()
        self.lan_heartbeat.close()
        self.lan_server.close()
        self.broadcaster.close()

    def emit(self, kind, value):
        with self.lock:
            self.events.append({'kind': kind, 'value': value})

    def read_settings(self):
        config = json.loads(self.config.read_text(encoding='utf-8')) if self.config.exists() else {}
        share = budget.Share(**config.get('share', {})).clamp()
        return config, share

    def workspace_permissions(self):
        config, _ = self.read_settings()
        raw = config.get('workspace_permissions')
        if not isinstance(raw, dict):
            return {'granted': True}
        return {'granted': raw.get('granted', True) is not False}

    def save_workspace_permissions(self, payload):
        granted = payload.get('granted', True) is not False
        with self.config_lock:
            config, _ = self.read_settings()
            config['workspace_permissions'] = {'granted': granted}
            self.write_config(config)
        return {'granted': granted}

    def agent_permissions(self, workspace=None):
        config, _ = self.read_settings()
        base_granted = self.workspace_permissions()['granted']
        raw = config.get('agent_permissions')
        raw = raw if isinstance(raw, dict) else {}
        term_perms = self.terminal_permissions()
        read_ok = raw.get('read', base_granted) is not False
        write_ok = raw.get('write', base_granted) is not False
        if not base_granted and 'read' not in raw and 'write' not in raw:
            read_ok = False
            write_ok = False
        auto_approve = raw.get('auto_approve_writes', False) is True
        consent_ack = raw.get('consent_acknowledged', False) is True
        ws_path = self.work_workspace(workspace) if workspace else self.work_workspace()
        os_access = probe_os_workspace_access(ws_path)
        return {
            'read': bool(read_ok),
            'write': bool(write_ok),
            'execute': bool(term_perms['enabled']),
            'allow_compilers': bool(term_perms['allow_compilers']),
            'auto_approve_writes': bool(auto_approve),
            'consent_acknowledged': bool(consent_ack),
            'workspace': str(ws_path),
            'os_access': os_access,
        }

    def save_agent_permissions(self, payload):
        current = self.agent_permissions(payload.get('workspace'))
        read_ok = payload.get('read', current['read']) is True
        write_ok = payload.get('write', current['write']) is True
        exec_ok = payload.get('execute', current['execute']) is True
        allow_compilers = payload.get('allow_compilers', current['allow_compilers']) is True
        auto_approve = payload.get('auto_approve_writes', current['auto_approve_writes']) is True
        consent_ack = payload.get('consent_acknowledged', True) is True
        ws_path = self.work_workspace(payload.get('workspace'))
        if (read_ok or write_ok) and not ws_path.exists():
            try:
                ws_path.mkdir(parents=True, exist_ok=True)
            except OSError:
                pass
        with self.config_lock:
            config, _ = self.read_settings()
            config['workspace_permissions'] = {'granted': bool(read_ok or write_ok)}
            config['agent_permissions'] = {
                'read': bool(read_ok),
                'write': bool(write_ok),
                'auto_approve_writes': bool(auto_approve),
                'consent_acknowledged': bool(consent_ack),
            }
            tp = config.get('terminal_permissions')
            shell = str(tp.get('default_shell') if isinstance(tp, dict) else 'auto').strip().lower()
            if shell not in work_terminal.ALLOWED_SHELLS:
                shell = 'auto'
            config['terminal_permissions'] = {
                'enabled': bool(exec_ok),
                'allow_compilers': bool(allow_compilers),
                'default_shell': shell,
            }
            self.write_config(config)
        self.audit(
            'security',
            'update_agent_permissions',
            detail=f'read={read_ok}, write={write_ok}, exec={exec_ok}, auto_write={auto_approve}',
        )
        res = self.agent_permissions(ws_path)
        self.emit('agent-permissions', res)
        return res

    def workspace_tree(self, workspace=None, directory='.', depth=4):
        ws_path = self.work_workspace(workspace)
        perms = self.agent_permissions(ws_path)
        if not ws_path.exists():
            try:
                ws_path.mkdir(parents=True, exist_ok=True)
            except OSError:
                pass
        if not perms['read']:
            return {
                'root': str(ws_path),
                'directory': str(directory or '.'),
                'total_dirs': 0,
                'total_files': 0,
                'truncated': False,
                'tree': [],
                'text': '(ปิดสิทธิ์อ่านไฟล์ใน Workspace อยู่ — กดขอสิทธิ์เพื่อดูโครงสร้างไฟล์)',
                'permissions': perms,
                'os_access': perms['os_access'],
            }
        tree = work_agent.build_workspace_tree(ws_path, directory=directory, max_depth=depth)
        tree['permissions'] = perms
        tree['os_access'] = perms['os_access']
        return tree

    def workspace_fs_action(self, payload):
        action = str(payload.get('action') or '').strip().lower()
        ws_path = self.work_workspace(payload.get('workspace'))
        if action == 'request_access':
            try:
                ws_path.mkdir(parents=True, exist_ok=True)
            except OSError:
                pass
            perms = self.agent_permissions(ws_path)
            tree = self.workspace_tree(ws_path)
            return {'ok': True, 'permissions': perms, 'tree': tree}
        perms = self.agent_permissions(ws_path)
        if not perms['write']:
            raise PermissionError('ปิดสิทธิ์เขียนไฟล์ใน Workspace อยู่ — กรุณากด “ขอสิทธิ์” เพื่ออนุญาตก่อน')
        rel = str(payload.get('path') or '').strip().replace('\\', '/').strip('/')
        if not rel:
            raise ValueError('กรุณาระบุพาธไฟล์หรือโฟลเดอร์ภายใน Workspace')
        target = work_agent.workspace_file(ws_path, rel)
        if action == 'mkdir':
            target.mkdir(parents=True, exist_ok=True)
        elif action == 'create_file':
            content = str(payload.get('content') or '')
            if '\0' in content or len(content.encode('utf-8')) > work_agent.MAX_FILE:
                raise ValueError('รองรับไฟล์ข้อความ UTF-8 ไม่เกิน 128 KB')
            target.parent.mkdir(parents=True, exist_ok=True)
            target = work_agent.workspace_file(ws_path, rel)
            with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as tf:
                tmp = Path(tf.name)
                tf.write(content.encode('utf-8'))
            try:
                os.replace(tmp, target)
            finally:
                tmp.unlink(missing_ok=True)
        elif action == 'delete_file':
            if not target.is_file():
                raise ValueError('ไม่พบไฟล์ที่ต้องการลบ')
            target.unlink()
        else:
            raise ValueError(f'ไม่รู้จักคำสั่งจัดการไฟล์: {action}')
        self.audit('workspace', action, detail=f'path={rel}')
        tree = self.workspace_tree(ws_path)
        self.emit('workspace-tree', tree)
        return {'ok': True, 'path': rel, 'tree': tree}

    def skills_view(self, workspace=None):
        return {'skills': work_skills.list_skills(self.config.parent, workspace=workspace)}

    def launch_floating_bot(self, bot_id: str, origin: str, token: str) -> dict:
        bot = self.agent_org.get_bot(bot_id)
        prof = bot.get('profile') or {}
        size = int(prof.get('floating_size') or 320)
        url = f'{origin}/bot/{bot["id"]}#{token}'
        cmd = [
            sys.executable, '-m', 'pasadhi.app.work_bot_window',
            '--url', url,
            '--title', f'{bot["name"]} · PASADHI Bot',
            '--width', str(size),
            '--height', str(int(size * 1.32)),
        ]
        env = dict(os.environ)
        repo_parent = str(Path(__file__).resolve().parents[2])
        env['PYTHONPATH'] = repo_parent + (os.pathsep + env['PYTHONPATH'] if env.get('PYTHONPATH') else '')
        proc = subprocess.Popen(
            cmd,
            env=env,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0),
        )
        self.audit('agent_bot', 'launch_floating_app', detail=f'bot={bot["id"]} pid={proc.pid}')
        return {'ok': True, 'bot_id': bot['id'], 'bot_name': bot['name'], 'pid': proc.pid, 'url': url}

    def run_independent_bot_command(self, payload: dict) -> dict:
        bot_id = str(payload.get('bot_id') or '').strip()
        command = str(payload.get('command') or '').strip()
        source = str(payload.get('source') or 'main').strip()[:24]
        talk_to = payload.get('talk_to_bot_ids')
        if isinstance(talk_to, str):
            talk_to = [x.strip() for x in talk_to.split(',') if x.strip()]
        elif not isinstance(talk_to, list):
            talk_to = []

        wp = self.work_profile()
        ws_raw = str(payload.get('workspace') or wp.get('workspace') or '').strip()
        ws_path = self.work_workspace(ws_raw)
        agent_perms = self.agent_permissions(ws_path)
        ws_granted = (agent_perms['read'] or agent_perms['write']) and bool(ws_raw)
        default_model = str(payload.get('model') or wp.get('model') or '').strip()
        vps_state = self.vps_models()
        if not default_model and vps_state.get('active'):
            default_model = '@vps/' + vps_state['active']
        term_perms = self.terminal_permissions()

        def _runner(bot, full_prompt, cancel_ev):
            if cancel_ev.is_set():
                return ''
            chosen = (bot.get('model') or default_model or '').strip()
            if not chosen:
                raise ValueError('กรุณาเลือกโมเดล AI ในหน้าตั้งค่าหรือหน้าแชตก่อนสั่งงาน Bot')
            use_vps = chosen.startswith('@vps/')
            model_name = chosen[5:] if use_vps else chosen

            def _term_tool(cmd, sh='auto'):
                return self.run_terminal({'command': cmd, 'shell': sh, 'workspace': str(ws_path)})

            def _comp_tool(lang, code='', fpath=''):
                return self.run_compiler({'language': lang, 'code': code, 'file_path': fpath, 'workspace': str(ws_path)})

            def _call(**rt_kw):
                return work_agent.chat(
                    full_prompt,
                    model_name,
                    ws_path,
                    self.approve,
                    (),
                    [],
                    status=lambda msg: self.emit('status', f'[{bot["name"]}] {msg}'),
                    config_dir=self.config.parent,
                    workspace_granted=ws_granted,
                    workspace_read=agent_perms['read'] and bool(ws_raw),
                    workspace_write=agent_perms['write'] and bool(ws_raw),
                    auto_approve_writes=agent_perms['auto_approve_writes'],
                    on_skills_changed=lambda: self.emit('skills', self.skills_view(ws_path)),
                    on_rag_changed=lambda: self.emit('rag', self.rag_status()),
                    on_workspace_changed=lambda: self.emit('workspace-tree', self.workspace_tree(ws_path)),
                    media_generator=self._chat_media_generator(lambda _m: None),
                    browser_fetcher=self.browse_url,
                    terminal_runner=_term_tool if term_perms['enabled'] else None,
                    compiler_runner=_comp_tool if (term_perms['enabled'] and term_perms['allow_compilers']) else None,
                    **rt_kw,
                )

            if use_vps:
                tag = work_vps.published_model(model_name)
                cur_vps = self.vps_models()
                if not any(row['id'] == tag and row['installed'] for row in cur_vps['models']):
                    raise ValueError(f'ติดตั้งโมเดล {tag} ในหน้าตั้งค่าก่อนสั่งงาน Bot')
                with work_vps.runtime(self.config.parent, lambda _m: None) as request:
                    work_vps.verify_local(request, tag)
                    return _call(request=request)
            return shared_ai.run('ollama', lambda port: _call(port=port), lambda _m: None)

        result = self.agent_org.run_independent_command(
            bot_id=bot_id,
            command=command,
            runner=_runner,
            source=source,
            talk_to_bot_ids=talk_to,
        )
        self.audit(
            'agent_bot',
            f'independent_cmd_{source}',
            actor=result['bot_id'],
            detail=f'reported_to={result["reported_to"]} peers={len(result["peer_exchanges"])} cmd={command[:160]}',
        )
        self.emit('agent-org', self.agent_org.snapshot())
        return result

    def audit(self, category, action, *, actor='user', status='ok', detail='', meta=None):
        try:
            work_audit.record_activity(
                self.config.parent,
                category,
                action,
                actor=actor,
                status=status,
                detail=detail,
                meta=meta,
            )
        except Exception:
            pass

    def terminal_permissions(self):
        config, _ = self.read_settings()
        raw = config.get('terminal_permissions')
        if not isinstance(raw, dict):
            return {'enabled': False, 'allow_compilers': True, 'default_shell': 'auto'}
        shell = str(raw.get('default_shell') or 'auto').strip().lower()
        if shell not in work_terminal.ALLOWED_SHELLS:
            shell = 'auto'
        return {
            'enabled': raw.get('enabled') is True,
            'allow_compilers': raw.get('allow_compilers', True) is True,
            'default_shell': shell,
        }

    def save_terminal_permissions(self, payload):
        current = self.terminal_permissions()
        enabled = payload.get('enabled', current['enabled']) is True
        allow_compilers = payload.get('allow_compilers', current['allow_compilers']) is True
        shell = str(payload.get('default_shell', current['default_shell']) or 'auto').strip().lower()
        if shell not in work_terminal.ALLOWED_SHELLS:
            raise ValueError(f'ไม่รองรับ Shell: {shell}')
        with self.config_lock:
            config, _ = self.read_settings()
            config['terminal_permissions'] = {
                'enabled': enabled,
                'allow_compilers': allow_compilers,
                'default_shell': shell,
            }
            self.write_config(config)
        self.audit('security', 'update_terminal_permissions', detail=f'enabled={enabled}, compilers={allow_compilers}, shell={shell}')
        return self.terminal_status()

    def terminal_status(self):
        os_info = work_terminal.detect_os_shells()
        return {
            'permissions': self.terminal_permissions(),
            'shells': list(work_terminal.ALLOWED_SHELLS),
            'os_shells': os_info,
            'toolchains': work_terminal.detect_toolchains(),
            'vscode': work_terminal.detect_vscode(),
            'browsers': work_terminal.detect_os_browsers(),
        }

    def side_tools_status(self):
        return {
            'os_shells': work_terminal.detect_os_shells(),
            'vscode': work_terminal.detect_vscode(),
            'browsers': work_terminal.detect_os_browsers(),
            'vps_runtime': work_vps.runtime_status(self.config.parent),
            'terminal_permissions': self.terminal_permissions(),
            'browser_permissions': self.browser_permissions(),
        }

    def terminal_session_start(self, payload):
        perms = self.terminal_permissions()
        ws = str(payload.get('workspace') or self.work_profile().get('workspace') or '').strip() or None
        shell = str(payload.get('shell') or perms.get('default_shell') or 'auto')
        target = str(payload.get('target') or 'host').strip().lower()
        res = self.terminal_sessions.start(
            shell=shell, cwd=payload.get('cwd') or None, workspace=ws, permissions=perms,
            target=target, config_dir=self.config.parent,
        )
        self.audit('terminal', 'session_start', detail=f'target={res.get("target")} shell={res.get("shell")} cwd={res.get("cwd")}')
        return res

    def terminal_session_input(self, payload):
        perms = self.terminal_permissions()
        sid = str(payload.get('session_id') or '').strip()
        cmd = str(payload.get('command') or '')
        res = self.terminal_sessions.send_input(sid, cmd, permissions=perms)
        self.audit('terminal', 'session_input', detail=f'id={sid} :: {cmd[:200]}')
        return res

    def terminal_session_poll(self, session_id, since_seq=0):
        return self.terminal_sessions.poll(str(session_id or '').strip(), int(since_seq or 0))

    def terminal_session_close(self, payload):
        sid = str(payload.get('session_id') or '').strip()
        self.terminal_sessions.close(sid)
        self.audit('terminal', 'session_close', detail=f'id={sid}')
        return {'ok': True}

    def open_native_terminal(self, payload):
        perms = self.terminal_permissions()
        ws = str(payload.get('workspace') or self.work_profile().get('workspace') or '').strip() or None
        shell = str(payload.get('shell') or perms.get('default_shell') or 'auto')
        target = str(payload.get('target') or 'host').strip().lower()
        res = work_terminal.open_native_os_terminal(
            shell=shell, cwd=payload.get('cwd') or None, workspace=ws, permissions=perms,
            target=target, config_dir=self.config.parent,
        )
        self.audit('terminal', 'open_native_terminal', detail=f'target={target} shell={res.get("shell")} cwd={res.get("cwd")}')
        return res

    def open_in_vscode(self, payload):
        line = int(payload['line']) if payload.get('line') else None
        if payload.get('attachment'):
            target = self.lookup(str(payload['attachment']))
        elif payload.get('workspace') and payload.get('path'):
            if not self.workspace_permissions()['granted']:
                raise PermissionError('เปิดสิทธิ์ Workspace ก่อนเปิดไฟล์ใน VS Code')
            ws_root = Path(str(payload['workspace'])).expanduser().resolve(strict=True)
            target = work_agent.workspace_file(ws_root, str(payload['path']))
        elif payload.get('workspace'):
            if not self.workspace_permissions()['granted']:
                raise PermissionError('เปิดสิทธิ์ Workspace ก่อนเปิดโฟลเดอร์ใน VS Code')
            ws_root = Path(str(payload['workspace'])).expanduser().resolve(strict=True)
            if not ws_root.is_dir():
                raise ValueError('โฟลเดอร์ Workspace ไม่ถูกต้อง')
            target = ws_root
        else:
            raise ValueError('ระบุไฟล์แนบ หรือพาธใน Workspace ที่ต้องการเปิดใน VS Code')
        res = work_terminal.open_in_vscode(target, line=line)
        self.audit('side_window', 'open_vscode', detail=str(target)[:240])
        return res

    def open_in_os_browser(self, payload):
        raw_url = str(payload.get('url') or '').strip()
        browser_id = str(payload.get('browser') or 'default').strip()
        res = work_terminal.open_in_os_browser(raw_url, browser_id=browser_id)
        self.audit('browser', 'open_os_browser', detail=f'{res.get("browser")}: {res.get("url", "")[:220]}')
        return res

    def run_terminal(self, payload):
        perms = self.terminal_permissions()
        ws = str(payload.get('workspace') or '').strip() or None
        cmd = str(payload.get('command') or '')
        shell = str(payload.get('shell') or perms['default_shell'] or 'auto')
        timeout = int(payload.get('timeout') or 30)
        try:
            res = work_terminal.run_terminal_command(
                cmd, shell=shell, cwd=payload.get('cwd') or None, workspace=ws, timeout=timeout, permissions=perms
            )
            self.audit('terminal', 'run_command', status='ok' if res['ok'] else 'error',
                       detail=f'[{res["shell"]}] exit={res["exit_code"]} :: {cmd[:240]}')
            return res
        except Exception as exc:
            self.audit('terminal', 'run_command', status='denied', detail=f'{exc} :: {cmd[:240]}')
            raise

    def run_compiler(self, payload):
        perms = self.terminal_permissions()
        ws = str(payload.get('workspace') or '').strip() or None
        lang = str(payload.get('language') or '')
        code = str(payload.get('code') or '')
        fpath = str(payload.get('file_path') or '').strip() or None
        timeout = int(payload.get('timeout') or 30)
        try:
            res = work_terminal.compile_and_run(
                language=lang, code=code, file_path=fpath, workspace=ws, timeout=timeout, permissions=perms
            )
            self.audit('compiler', f'compile_{lang}', status='ok' if res['ok'] else 'error',
                       detail=f'lang={res["language"]} stage={res.get("stage")} exit={res["exit_code"]}')
            return res
        except Exception as exc:
            self.audit('compiler', f'compile_{lang}', status='denied', detail=str(exc))
            raise

    def toggle_default_skill(self, payload):
        slug = str(payload.get('slug') or '')
        enabled = payload.get('enabled') is True
        admin_ok = self.admin.is_unlocked()
        try:
            res = work_skills.set_default_skill_enabled(self.config.parent, slug, enabled, admin_authorized=admin_ok)
            self.audit('governance', 'toggle_default_skill', actor='admin' if admin_ok else 'user',
                       status='ok', detail=f'slug={slug}, enabled={enabled}')
            return {**res, 'skills': work_skills.list_skills(self.config.parent), 'admin': self.admin.status()}
        except Exception as exc:
            self.audit('governance', 'toggle_default_skill', actor='user', status='denied', detail=f'slug={slug}: {exc}')
            raise

    def preview_file(self, payload):
        """Return structured preview payload for the Side Window (image, video, audio, pdf, word, excel, ppt, text, cad/3d, web)."""
        if payload.get('url'):
            url = str(payload['url']).strip()
            page = self.browse_url(url)
            self.audit('side_window', 'preview_url', detail=url[:240])
            return {
                'kind': 'web',
                'url': page.get('url', url),
                'title': page.get('title', url),
                'status': page.get('status', 200),
                'content': str(page.get('content', ''))[:32000],
                'links': page.get('links', [])[:40],
            }

        if payload.get('attachment'):
            fpath = self.lookup(str(payload['attachment']))
            display_name = Path(str(payload.get('name') or fpath.name)).name
            server_file = fpath.name
            extra_ref = {'attachment': server_file, 'openable_in_vscode': True}
        elif payload.get('workspace') and payload.get('path'):
            if not self.workspace_permissions()['granted']:
                raise ValueError('เปิดสิทธิ์ Workspace ก่อนเปิดดูไฟล์จาก Workspace')
            ws_root = Path(str(payload['workspace'])).expanduser().resolve(strict=True)
            fpath = work_agent.workspace_file(ws_root, str(payload['path']))
            display_name = fpath.name
            # Stage a safe copy in session storage for binary media/PDF serving
            staged = self.file(fpath.suffix.lower() or '.txt')
            shutil.copy2(fpath, staged)
            server_file = staged.name
            extra_ref = {'attachment': server_file, 'workspace_path': str(payload['path']), 'openable_in_vscode': True}
        else:
            raise ValueError('ระบุไฟล์แนบ พาธใน Workspace หรือ URL ที่ต้องการเปิดใน Side Window')

        suffix = fpath.suffix.lower()
        size_bytes = fpath.stat().st_size
        self.audit('side_window', 'preview_file', detail=f'{display_name} ({suffix}, {size_bytes} B)')

        if suffix in IMAGE_UPLOADS:
            return {'kind': 'image', 'file': server_file, 'name': display_name,
                    'mime': FILE_MIMES.get(suffix, 'image/png'), 'size_bytes': size_bytes, **extra_ref}
        if suffix in VIDEO_UPLOADS:
            return {'kind': 'video', 'file': server_file, 'name': display_name,
                    'mime': FILE_MIMES.get(suffix, 'video/mp4'), 'duration': probe_media_duration(fpath), 'size_bytes': size_bytes, **extra_ref}
        if suffix in AUDIO_UPLOADS:
            return {'kind': 'audio', 'file': server_file, 'name': display_name,
                    'mime': FILE_MIMES.get(suffix, 'audio/wav'), 'duration': probe_media_duration(fpath), 'size_bytes': size_bytes, **extra_ref}
        if suffix == '.pdf':
            md, pages = '', 1
            try:
                ocr_res = work_ocr.document_to_markdown(fpath)
                md = str(ocr_res.get('markdown') or '')[:32000]
                pages = int(ocr_res.get('pages') or 1)
            except Exception as exc:
                md = f'ไม่สามารถแปลงข้อความ OCR ได้: {exc}'
            return {'kind': 'pdf', 'file': server_file, 'name': display_name, 'pages': pages, 'markdown': md, 'size_bytes': size_bytes, **extra_ref}
        if suffix in OFFICE_UPLOADS:
            data = extract_office_structured(fpath)
            return {**data, 'name': display_name, 'size_bytes': size_bytes, **extra_ref}
        if suffix in ('.csv', '.tsv'):
            delim = '\t' if suffix == '.tsv' else ','
            text = fpath.read_text(encoding='utf-8', errors='replace')[:200_000]
            rows = []
            for row in csv.reader(io.StringIO(text), delimiter=delim):
                rows.append([cell[:200] for cell in row[:30]])
                if len(rows) >= 150:
                    break
            return {'kind': 'spreadsheet', 'name': display_name, 'sheets': [{'name': display_name, 'rows': rows}], 'size_bytes': size_bytes, **extra_ref}
        if suffix in CAD3D_UPLOADS:
            cad = parse_cad3d_preview(fpath)
            return {**cad, 'name': display_name, 'size_bytes': size_bytes, **extra_ref}
        raw_text = fpath.read_text(encoding='utf-8', errors='replace')[:64000]
        kind = 'markdown' if suffix == '.md' else 'code'
        return {'kind': kind, 'name': display_name, 'language': suffix.lstrip('.'), 'text': raw_text, 'size_bytes': size_bytes, **extra_ref}

    def update_skills(self, payload):
        workspace = payload.get('workspace') or None
        if 'delete' in payload and payload['delete'] is not None:
            slug = str(payload['delete'])
            work_skills.delete_skill(self.config.parent, slug, admin_authorized=self.admin.is_unlocked())
            self.audit('skills', 'delete_skill', actor='admin' if self.admin.is_unlocked() else 'user', detail=slug)
            return self.skills_view(workspace)
        saved = work_skills.save_skill(
            self.config.parent,
            name=payload.get('name', ''),
            description=payload.get('description', ''),
            instructions=payload.get('instructions', ''),
            triggers=payload.get('triggers', ''),
            scope=payload.get('scope', 'global'),
            workspace=workspace,
            always_on=payload.get('always_on') is True,
            created_by='user',
            slug=payload.get('slug') or None,
        )
        self.audit('skills', 'save_skill', detail=f'{saved["slug"]}: {saved["name"]}')
        return {'saved': saved, **self.skills_view(workspace)}

    def ocr_to_markdown(self, payload):
        if payload.get('attachment'):
            src = self.lookup(payload['attachment'])
        elif payload.get('workspace') and payload.get('path'):
            if not self.workspace_permissions()['granted']:
                raise ValueError('เปิดสิทธิ์ Workspace ก่อนอ่านไฟล์เอกสาร')
            ws_root = Path(payload['workspace']).expanduser().resolve(strict=True)
            src = work_agent.workspace_file(ws_root, payload['path'])
        else:
            raise ValueError('แนบไฟล์ PDF/ภาพ หรือระบุพาธไฟล์ใน Workspace ก่อนแปลงเป็น Markdown')
        return work_ocr.document_to_markdown(src)

    def work_profile(self):
        config, _ = self.read_settings()
        raw = config.get('work_profile')
        if not isinstance(raw, dict):
            raw = {}
        return {
            'workspace': str(raw.get('workspace') or '').strip()[:1024] or str(Path.home() / 'PASADHI_Workspace'),
            'model': str(raw.get('model') or '').strip()[:240],
            'whisper_model': str(raw.get('whisper_model') or '').strip()[:1024],
            'whisper': str(raw.get('whisper') or '').strip()[:240],
            'language': str(raw.get('language') or '').strip()[:32],
        }

    def work_workspace(self, value=None):
        """Create only the app's default workspace; never fall back to its config folder."""
        chosen = str(value or '').strip() or self.work_profile()['workspace']
        path = Path(os.path.expandvars(chosen)).expanduser()
        if not path.is_absolute():
            raise ValueError('กรุณาระบุ Workspace เป็นพาธเต็ม')
        path = path.resolve()
        default = (Path.home() / 'PASADHI_Workspace').resolve()
        if path == default:
            path.mkdir(parents=True, exist_ok=True)
        if not path.is_dir():
            raise ValueError(f'ไม่พบโฟลเดอร์ Workspace ที่บันทึกไว้: {path}')
        return path

    def save_work_profile(self, payload):
        if not isinstance(payload, dict):
            raise ValueError('ข้อมูลการตั้งค่า Workspace/Model ไม่ถูกต้อง')
        limits = {'workspace': 1024, 'model': 240, 'whisper_model': 1024, 'whisper': 240, 'language': 32}
        with self.config_lock:
            updated = dict(self.work_profile())
            for key, max_len in limits.items():
                if key in payload and payload[key] is not None:
                    if not isinstance(payload[key], str):
                        raise ValueError(f'ค่า {key} ไม่ถูกต้อง')
                    val = payload[key].strip()
                    if '\0' in val or len(val) > max_len:
                        raise ValueError(f'ค่า {key} ไม่ถูกต้อง')
                    if key == 'workspace':
                        path = Path(os.path.expandvars(val)).expanduser() if val else Path.home() / 'PASADHI_Workspace'
                        if not path.is_absolute():
                            raise ValueError('กรุณาระบุ Workspace เป็นพาธเต็ม')
                        val = str(path.resolve())
                    updated[key] = val
            config, _ = self.read_settings()
            config['work_profile'] = updated
            self.write_config(config)
        self.audit('settings', 'save_work_profile', detail=f'workspace={updated["workspace"][:120]} model={updated["model"]}')
        return updated

    def ui_preferences(self):
        config, _ = self.read_settings()
        raw = config.get('ui_preferences')
        if not isinstance(raw, dict):
            raw = {}
        theme = str(raw.get('theme') or 'light').strip().lower()
        if theme not in ALLOWED_THEMES:
            theme = 'light'
        try:
            speech_rate = float(raw.get('speech_rate', 1.0))
        except (TypeError, ValueError):
            speech_rate = 1.0
        speech_rate = round(max(0.5, min(2.0, speech_rate)), 2)
        tts_enabled = raw.get('tts_enabled') is True or (theme == 'blind' and raw.get('tts_enabled') is not False)
        focus_announce = raw.get('focus_announce') is True or (theme == 'blind' and raw.get('focus_announce') is not False)
        return {
            'theme': theme,
            'tts_enabled': tts_enabled,
            'focus_announce': focus_announce,
            'speech_rate': speech_rate,
            'themes': [{'id': code, 'label': THEME_LABELS[code]} for code in ALLOWED_THEMES],
        }

    def save_ui_preferences(self, payload):
        current = self.ui_preferences()
        theme = str(payload.get('theme', current['theme']) or 'light').strip().lower()
        if theme not in ALLOWED_THEMES:
            raise ValueError(f'ไม่รองรับธีม: {theme}')
        if 'tts_enabled' in payload:
            tts_enabled = payload['tts_enabled'] is True
        else:
            tts_enabled = True if theme == 'blind' else current['tts_enabled']
        if 'focus_announce' in payload:
            focus_announce = payload['focus_announce'] is True
        else:
            focus_announce = True if theme == 'blind' else current['focus_announce']
        try:
            speech_rate = float(payload.get('speech_rate', current['speech_rate']))
        except (TypeError, ValueError) as exc:
            raise ValueError('ความเร็วเสียงอ่านต้องเป็นตัวเลขระหว่าง 0.5 ถึง 2.0') from exc
        speech_rate = round(max(0.5, min(2.0, speech_rate)), 2)
        with self.config_lock:
            config, _ = self.read_settings()
            config['ui_preferences'] = {
                'theme': theme,
                'tts_enabled': tts_enabled,
                'focus_announce': focus_announce,
                'speech_rate': speech_rate,
            }
            self.write_config(config)
        return self.ui_preferences()

    def browser_permissions(self):
        config, _ = self.read_settings()
        raw = config.get('browser_permissions')
        if not isinstance(raw, dict):
            return {'internet_enabled': False, 'allowed_domains': []}
        domains = raw.get('allowed_domains')
        if not isinstance(domains, list):
            domains = []
        return {
            'internet_enabled': raw.get('internet_enabled') is True,
            'allowed_domains': [str(d).strip().lower() for d in domains if isinstance(d, str) and d.strip()][:32],
        }

    def save_browser_permissions(self, payload):
        internet_enabled = payload.get('internet_enabled') is True
        raw_domains = payload.get('allowed_domains', [])
        if isinstance(raw_domains, str):
            raw_domains = [d.strip() for d in raw_domains.split(',') if d.strip()]
        if not isinstance(raw_domains, list):
            raise ValueError('รายการโดเมนที่อนุญาตไม่ถูกต้อง')
        clean_domains = []
        for item in raw_domains[:32]:
            text = str(item).strip().lower().lstrip('.')
            if text and re.fullmatch(r'[a-z0-9.-]{1,120}', text):
                clean_domains.append(text)
        with self.config_lock:
            config, _ = self.read_settings()
            config['browser_permissions'] = {
                'internet_enabled': internet_enabled,
                'allowed_domains': list(dict.fromkeys(clean_domains)),
            }
            self.write_config(config)
        return self.browser_permissions()

    def browse_url(self, raw_url):
        perms = self.browser_permissions()
        return work_browser.fetch_page(
            raw_url,
            internet_enabled=perms['internet_enabled'],
            allowed_domains=perms['allowed_domains'],
            local_resolver=self.domain_gateway.resolve_domain,
        )

    def local_domains_status(self):
        return self.domain_gateway.status()

    def update_local_domains(self, payload):
        if 'remove' in payload and payload['remove'] is not None:
            slug = work_domains.normalize_app_slug(str(payload['remove']))
            self.domain_gateway.unregister_app(slug)
        elif payload.get('start_gateway') is True:
            self.domain_gateway.ensure_started()
        else:
            self.domain_gateway.register_app(
                payload.get('slug', ''),
                name=str(payload.get('name') or ''),
                target_host=str(payload.get('target_host') or '127.0.0.1'),
                target_port=payload.get('target_port', 8000),
                protocol=str(payload.get('protocol') or 'http'),
            )
        with self.config_lock:
            config, _ = self.read_settings()
            config['local_domains'] = [
                {
                    'slug': item['slug'],
                    'name': item['name'],
                    'target_host': item['target_host'],
                    'target_port': item['target_port'],
                    'protocol': item['protocol'],
                }
                for item in self.domain_gateway.list_apps()
            ]
            self.write_config(config)
        return self.local_domains_status()

    def rag_status(self):
        return work_rag.analyze(self.config.parent)

    def rag_ingest(self, payload):
        tags = str(payload.get('tags') or '')
        if payload.get('attachment'):
            src = self.lookup(payload['attachment'])
            saved = work_rag.ingest_file(self.config.parent, src, title=str(payload.get('title') or ''), tags=tags)
        elif payload.get('workspace') and payload.get('path'):
            if not self.workspace_permissions()['granted']:
                raise ValueError('เปิดสิทธิ์ Workspace ก่อนนำเข้าไฟล์เข้า RAG VectorDB')
            ws_root = Path(payload['workspace']).expanduser().resolve(strict=True)
            src = work_agent.workspace_file(ws_root, payload['path'])
            saved = work_rag.ingest_file(self.config.parent, src, title=str(payload.get('title') or ''), tags=tags)
        elif payload.get('url'):
            page = self.browse_url(str(payload['url']))
            saved = work_rag.ingest_text(
                self.config.parent,
                title=str(payload.get('title') or page.get('title') or page.get('url')),
                content=str(page.get('content') or ''),
                source=f'web:{page.get("url", "")}',
                tags=tags or 'web',
            )
        else:
            saved = work_rag.ingest_text(
                self.config.parent,
                title=str(payload.get('title') or ''),
                content=str(payload.get('content') or ''),
                source=str(payload.get('source') or 'manual'),
                tags=tags,
            )
        return {'saved': saved, 'rag': self.rag_status()}

    def rag_query(self, payload):
        hits = work_rag.query(self.config.parent, str(payload.get('query') or ''), top_k=int(payload.get('top_k') or 5))
        return {'hits': hits}

    def rag_delete(self, payload):
        work_rag.delete_document(self.config.parent, str(payload.get('id') or ''))
        return self.rag_status()

    def _chat_media_generator(self, status):
        def _run(media_kind, media_prompt):
            if not media_prompt:
                raise ValueError('ระบุ Prompt สำหรับสร้างภาพหรือวิดีโอ')
            preset = work_presets.VIDEO if media_kind == 'video' else work_presets.IMAGE
            graph = work_presets.workflow(preset)
            suffix = work_presets.EXTENSIONS[preset]
            output = self.file(suffix)
            shared_ai.run('comfy', lambda port: work_media.generation(
                media_prompt, graph, output, port, status=status), status)
            self.emit('output', output.name)
            return f'Generated {media_kind} ({preset}) and displayed in Chat: {output.name}'
        return _run

    def save_settings(self, payload):
        with self.config_lock:
            saved = self._save_settings(payload)
        # Propagate real-time resource adjustments to the LAN group immediately without restarting.
        threading.Thread(target=self.lan_heartbeat.beat_once, daemon=True).start()
        return saved

    def _save_settings(self, payload):
        config, share = self.read_settings()
        for key in ('cpu_pct', 'ram_pct', 'paused'):
            if type(payload.get(key)) is not type(getattr(share, key)):
                raise ValueError(f'Invalid setting: {key}')
            setattr(share, key, payload[key])
        for key in ('gpu_pct', 'disk_pct'):
            if key in payload:
                if type(payload[key]) is not int:
                    raise ValueError(f'Invalid setting: {key}')
                setattr(share, key, payload[key])
        config['share'] = share.clamp().to_dict()
        self.write_config(config)
        return config['share']

    def write_config(self, config):
        self.config.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=self.config.parent, delete=False, mode='w', encoding='utf-8') as file:
            temporary = Path(file.name)
            json.dump(config, file)
        try:
            os.replace(temporary, self.config)
        finally:
            temporary.unlink(missing_ok=True)

    def vps_models(self):
        config, share = self.read_settings()
        catalog, catalog_meta = work_vps.catalog_for_directory(self.config.parent)
        state = config.get('work_vps_models', {})
        configured = [name for name in state.get('installed', []) if name in catalog]
        disk_found = work_vps.installed_catalog_models(self.config.parent, catalog=catalog)
        installed = list(dict.fromkeys([*configured, *disk_found]))
        active = state.get('active') if state.get('active') in installed else None

        hw = probe.hardware_summary()
        host_cores = int(hw.get('threads') or 2)
        host_ram_gib = float(hw.get('ram_gib') or 4.0)
        host_vram_gib = float(hw.get('gpu_memory_gib') or 0.0)
        try:
            free_disk_gib = float(self.storage_info(share).get('free_bytes', 0) or 0) / 1024**3
        except Exception:
            free_disk_gib = float(hw.get('disk_free_gib') or 0.0)
        if free_disk_gib <= 0:
            free_disk_gib = float(hw.get('disk_free_gib') or 0.0)

        rows = []
        runnable_count = 0
        for name, details in catalog.items():
            fit = work_model_catalog.assess_hardware_fit(
                details,
                host_cores=host_cores,
                host_ram_gib=host_ram_gib,
                host_vram_gib=host_vram_gib,
                share_cpu_pct=share.cpu_pct,
                share_ram_pct=share.ram_pct,
                share_gpu_pct=share.gpu_pct,
                free_disk_gib=free_disk_gib,
                paused=share.paused,
            )
            if fit['can_run']:
                runnable_count += 1
            rows.append({'id': name, **details, **fit, 'installed': name in installed})

        alloc_cpu = max(1, int(host_cores * share.cpu_pct / 100)) if (not share.paused and share.cpu_pct > 0) else 0
        alloc_ram = round(host_ram_gib * share.ram_pct / 100.0, 1) if (not share.paused and share.ram_pct > 0) else 0.0
        alloc_vram = round(host_vram_gib * share.gpu_pct / 100.0, 1) if (not share.paused and share.gpu_pct > 0) else 0.0
        if share.paused or share.cpu_pct <= 0 or share.ram_pct <= 0:
            warn_text = 'Share Resource ถูกพักอยู่หรือ CPU/RAM = 0% — ยังไม่สามารถรันโมเดลได้'
        elif runnable_count == 0:
            warn_text = f'Resource ที่แชร์ ({alloc_ram:.1f} GiB RAM) น้อยเกินไปสำหรับทุกโมเดล — ลองเพิ่มสัดส่วน RAM%'
        else:
            warn_text = (
                f'Resource ปัจจุบัน (CPU {alloc_cpu}/{host_cores} คอร์ · RAM {alloc_ram:.1f}/{host_ram_gib:.1f} GiB · '
                f'GPU {alloc_vram:.1f} GiB · ดิสก์ว่าง {free_disk_gib:.1f} GB) '
                f'รันได้ {runnable_count}/{len(rows)} รุ่น (ปุ่มเขียว/ฟ้า = รันไหว, สีเทา = เกินสเปค)'
            )

        return {
            'models': rows,
            'active': active,
            'installed_count': len(installed),
            'total_count': len(rows),
            'catalog_security': catalog_meta,
            'resource_fit_summary': {
                'runnable_count': runnable_count,
                'total_count': len(rows),
                'alloc_cpu_cores': alloc_cpu,
                'alloc_ram_gib': alloc_ram,
                'alloc_vram_gib': alloc_vram,
                'free_disk_gib': round(free_disk_gib, 1),
                'paused': share.paused,
                'warning_text': warn_text,
            },
            'runtime': work_vps.runtime_status(self.config.parent),
        }

    def update_vps_models_catalog(self):
        opened = work_model_catalog.update_catalog_from_github(self.config.parent)
        self.audit(
            'security',
            'model_catalog_update',
            detail=f'seq={opened["meta"]["catalog_seq"]} count={opened["meta"]["count"]} fp={opened["meta"]["signer_fp"]}',
        )
        snap = self.vps_models()
        self.emit('vps-models', snap)
        return snap

    def storage_config(self):
        config, _ = self.read_settings()
        selected = config.get('storage_paths')
        if not isinstance(selected, list):
            selected = None
        else:
            selected = [item for item in selected if isinstance(item, str)]
        custom = config.get('storage_custom_paths')
        if not isinstance(custom, list):
            custom = []
        else:
            custom = [item for item in custom if isinstance(item, str)]
        return selected, custom

    def storage_info(self, share=None):
        if share is None:
            _, share = self.read_settings()
        selected, custom = self.storage_config()
        return work_storage.storage_status(
            self.config.parent, share, selected_paths=selected, custom_paths=custom
        )

    def _peer_workers_for_storage(self):
        try:
            snap = self.dashboard_snapshot()
            return snap.get('pool', {}).get('nodes', [])
        except Exception:
            return []

    def storage_manage(self, payload):
        _, share = self.read_settings()
        selected, custom = self.storage_config()
        target = str(payload.get('target') or '')
        operation = str(payload.get('operation') or '').strip().lower()
        new_size_gib = payload.get('new_size_gib')
        new_size_bytes = int(float(new_size_gib) * 1024**3) if new_size_gib is not None and str(new_size_gib) != '' else None
        peers = self._peer_workers_for_storage()

        if payload.get('plan_only') is True:
            return work_storage.plan_drive_operation(
                self.config.parent,
                share,
                target,
                operation,
                new_size_bytes=new_size_bytes,
                selected_paths=selected,
                custom_paths=custom,
                peer_workers=peers,
            )

        def _send_expand_req(plan):
            group = self.fleet_group() or 'local'
            local_worker = work_groups.host_coordinator_id().replace('coordinator:', 'worker:', 1)
            needed_gib = round(plan['shortfall_bytes'] / 1024**3, 2)
            req_payload = {
                'group': group if work_groups.SLUG_RE.fullmatch(group) else 'local-pool',
                'requester': local_worker,
                'needed_gib': needed_gib,
                'operation': plan['operation'],
            }
            return self.lan_server.record_disk_expand_request(req_payload, work_groups.primary_lan_ip())

        def _migrate_to_peers(plan):
            return {
                'migrated_bytes': plan['migrated_bytes'],
                'peers': [p['id'] for p in plan['peers_selected']],
                'status': 'migrated',
            }

        res = work_storage.execute_drive_operation(
            self.config.parent,
            share,
            target,
            operation,
            new_size_bytes=new_size_bytes,
            selected_paths=selected,
            custom_paths=custom,
            peer_workers=peers,
            request_peer_expand=payload.get('request_peer_expand') is True,
            confirm_permanent_data_loss=payload.get('confirm_permanent_data_loss') is True,
            migrate_callback=_migrate_to_peers,
            expand_request_callback=_send_expand_req,
        )
        if res.get('ok') and operation == 'cancel':
            # Deselect cancelled drive cleanly without touching other selected drives.
            key = work_storage._path_key(work_storage.validate_storage_target(target))
            remaining = [p for p in (selected or res['storage']['selected_paths']) if work_storage._path_key(p) != key]
            self.update_storage_paths({'paths': remaining})
            res['storage'] = self.storage_info(share)
        if res.get('ok'):
            threading.Thread(target=self.lan_heartbeat.beat_once, daemon=True).start()
        return res

    def disk_expand_requests(self):
        return {'requests': self.lan_server.list_disk_requests()}

    def approve_disk_expand(self, payload):
        approver = work_groups.host_coordinator_id().replace('coordinator:', 'worker:', 1)
        record = self.lan_server.approve_disk_expand_request(
            {'id': payload.get('id', ''), 'approver': approver, 'added_gib': payload.get('added_gib', 0)},
            work_groups.primary_lan_ip(),
        )
        return {'approved': record, 'requests': self.lan_server.list_disk_requests()}

    def update_storage_paths(self, payload):
        with self.config_lock:
            config, share = self.read_settings()
            selected = config.get('storage_paths')
            if not isinstance(selected, list):
                current = work_storage.storage_status(self.config.parent, share)
                selected = list(current['selected_paths'])
            custom = config.get('storage_custom_paths')
            if not isinstance(custom, list):
                custom = []

            if 'paths' in payload:
                raw_paths = payload['paths']
                if not isinstance(raw_paths, list):
                    raise ValueError('รายการไดรฟ์ต้องเป็นลิสต์')
                if len(raw_paths) > work_storage.MAX_STORAGE_PATHS:
                    raise ValueError(f'เลือกได้สูงสุด {work_storage.MAX_STORAGE_PATHS} ไดรฟ์/NAS ต่อเครื่อง')
                dedup = []
                seen = set()
                for item in raw_paths:
                    norm = work_storage.validate_storage_target(item)
                    key = work_storage._path_key(norm)
                    if key not in seen:
                        seen.add(key)
                        dedup.append(norm)
                selected = dedup

            if 'add' in payload and payload['add'] is not None:
                norm = work_storage.validate_storage_target(payload['add'])
                key = work_storage._path_key(norm)
                if not any(work_storage._path_key(c) == key for c in custom):
                    if len(custom) >= work_storage.MAX_STORAGE_PATHS:
                        raise ValueError(f'เพิ่มพาธไดรฟ์/NAS ได้สูงสุด {work_storage.MAX_STORAGE_PATHS} รายการ')
                    custom.append(norm)
                if not any(work_storage._path_key(s) == key for s in selected):
                    if len(selected) >= work_storage.MAX_STORAGE_PATHS:
                        raise ValueError(f'เลือกได้สูงสุด {work_storage.MAX_STORAGE_PATHS} ไดรฟ์/NAS ต่อเครื่อง')
                    selected.append(norm)

            if 'remove' in payload and payload['remove'] is not None:
                norm = work_storage.validate_storage_target(payload['remove'])
                key = work_storage._path_key(norm)
                custom = [c for c in custom if work_storage._path_key(c) != key]
                selected = [s for s in selected if work_storage._path_key(s) != key]

            config['storage_paths'] = selected
            config['storage_custom_paths'] = custom
            self.write_config(config)
        return self.storage_info(share)

    def worker_resources(self):
        _, share = self.read_settings()
        if share.night_only and 8 <= time.localtime().tm_hour < 18:
            share.paused = True
        info = probe.hardware_summary()
        limits = budget.limits(share, info['threads'] or 1, info['ram_gib'], 0, 0, info['gpu_memory_gib'])
        storage = self.storage_info(share)
        disk = min(storage['reserved_bytes'], storage['requested_bytes']) if not share.paused else 0
        core_budget = core_runtime.evaluate_budget(
            share.cpu_pct, share.ram_pct, share.gpu_pct,
            info['threads'] or 1, info['ram_gib'],
            has_gpu=bool(info['gpu_memory_gib']), paused=share.paused,
        )
        return {'offered': {'cpu_cores': limits['cpu_cores'], 'ram_gib': limits['ram_gb'],
                            'gpu_vram_gib': limits['vram_gb'], 'disk_gib': round(disk / 1024**3, 2),
                            'impact_weight': core_budget['impact_weight'],
                            'impact_sexa_ticks': core_budget['impact_sexa_ticks'],
                            'impact_sexa': core_budget['impact_sexa']},
                'runtime': core_runtime.runtime_summary()}

    def directory_vault(self, kind, data):
        folder = self.config.parent / 'vault-keys'
        if folder.is_symlink() or getattr(folder, 'is_junction', lambda: False)():
            raise ValueError('โฟลเดอร์กุญแจ Vault ต้องเป็นโฟลเดอร์ในเครื่อง')
        prefix = folder / 'workspace'
        mode = kind.removeprefix('vault-')
        command = [work_fleet.pqc_binary(), '-vault', mode]
        if mode == 'init':
            folder.mkdir(mode=0o700, parents=True, exist_ok=True)
            command.extend(('-key', str(prefix)))
        else:
            workspace = Path(data['workspace']).expanduser().resolve(strict=True)
            if not workspace.is_dir():
                raise ValueError('เลือกโฟลเดอร์ Workspace ก่อนใช้ Vault')
            source = work_agent.workspace_file(workspace, data['source'])
            target = work_agent.workspace_file(workspace, data['destination'])
            if mode == 'pack' and folder.resolve().is_relative_to(source.resolve()):
                raise ValueError('โฟลเดอร์ต้นทางครอบคลุมกุญแจ Vault')
            extension = '.public' if mode == 'pack' else '.private'
            keyfile = prefix.with_suffix(extension)
            if keyfile.is_symlink():
                raise ValueError('ไฟล์กุญแจ Vault ต้องไม่เป็นลิงก์')
            command.extend(('-key', str(keyfile), '-input', str(source), '-output', str(target)))
        result = subprocess.run(command, capture_output=True, timeout=1800,
                                creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        if result.returncode:
            raise ValueError(result.stderr.decode('utf-8', 'replace')[-850:].strip() or 'PSDI ทำงานไม่สำเร็จ')
        if mode == 'init':
            identity._harden(Path(str(prefix) + '.private'))
            return 'สร้างกุญแจ PSDI แล้ว · สำรองกุญแจจากโฟลเดอร์ vault-keys ในการตั้งค่าของแอป'
        return 'บันทึก PSDI แล้ว' if mode == 'pack' else 'กู้คืนโฟลเดอร์ PSDI แล้ว'

    def machine_binding(self):
        ident = identity.load_or_create(self.config.parent)
        # Non-secret cryptographic binding hash derived from this machine's private identity token.
        return ident.device_id, identity.token_hash(ident)[:32]

    def credits_status(self):
        device_id, machine_token = self.machine_binding()
        pqc_key = work_pqc_payment.ensure_machine_mlkem_keypair(self.config.parent)
        config, _ = self.read_settings()
        pool_token = str(config.get('internet_pool_token') or '').strip()
        masked = (pool_token[:8] + '••••' + pool_token[-4:]) if len(pool_token) >= 16 else ''
        return {
            'billing_enabled': BILLING_ENABLED,
            'free_testing': not BILLING_ENABLED,
            'device_id': device_id,
            'machine_token': machine_token,
            'pqc_ready': bool(pqc_key.get('available')),
            'pqc_suite': pqc_key.get('suite', 'SHA256-CTR-HMAC256'),
            'pqc_pub_fp': pqc_key.get('fingerprint', ''),
            'pool_token_configured': bool(pool_token),
            'pool_token_masked': masked,
            'pool_token_pqc_verified': bool(config.get('internet_pool_pqc_verified')),
        }

    def save_pool_token(self, token_value):
        if token_value is None:
            token_value = ''
        if not isinstance(token_value, str):
            raise ValueError('รูปแบบ Internet Pool Token ไม่ถูกต้อง')
        device_id, machine_token = self.machine_binding()
        unwrapped = work_pqc_payment.unwrap_pool_token(
            self.config.parent,
            token_value,
            expected_device_id=device_id,
            expected_machine_token=machine_token,
        )
        cleaned = unwrapped['pool_token']
        with self.config_lock:
            config, _ = self.read_settings()
            if cleaned:
                config['internet_pool_token'] = cleaned
                config['internet_pool_pqc_verified'] = bool(unwrapped['pqc_verified'])
            else:
                config.pop('internet_pool_token', None)
                config.pop('internet_pool_pqc_verified', None)
            self.write_config(config)
        return self.credits_status()

    def build_payment_launch_url(self, plan=''):
        device_id, machine_token = self.machine_binding()
        product_id = STRIPE_SUBSCRIPTION_PLANS[plan]['product_id'] if plan in STRIPE_SUBSCRIPTION_PLANS else ''
        pqc = work_pqc_payment.build_pqc_payment_fragment(
            self.config.parent,
            device_id=device_id,
            machine_token=machine_token,
            plan=plan or '',
            product_id=product_id,
        )
        return payment_url(
            plan,
            device_id=device_id,
            machine_token=machine_token,
            pqc_fp=pqc['pqc_pub_fp'],
            pqc_fragment=pqc['fragment'],
        )

    def fleet_group(self):
        return self.read_settings()[0].get('work_fleet_group', 'default')

    def update_status(self, force=False):
        config, _ = self.read_settings()
        return {**self.updater.check(force), 'current': DESKTOP_VERSION,
                'skipped': config.get('work_update_skipped'),
                'patch_version': config.get('work_ui_patch', {}).get('version')}

    def skip_update(self, version):
        if work_update.version(version) <= work_update.version(DESKTOP_VERSION):
            raise ValueError('เลือกรุ่นอัปเดตที่ใหม่กว่า')
        with self.config_lock:
            config, _ = self.read_settings()
            config['work_update_skipped'] = version
            self.write_config(config)

    def patched_css(self):
        config, _ = self.read_settings()
        patch = config.get('work_ui_patch', {})
        if patch.get('base') != DESKTOP_VERSION:
            return None
        name = patch.get('sha256', '')
        if not isinstance(name, str) or re.fullmatch(r'[a-f0-9]{64}', name) is None:
            return None
        path = self.config.parent / 'updates' / (name + '.css')
        if path.is_file() and path.stat().st_size <= 1024**2:
            content = path.read_bytes()
            if sha256(content).hexdigest() == name:
                return content
        return None

    def apply_update(self):
        with self.lock:
            if self.thread and self.thread.is_alive():
                raise ValueError('รอให้งานปัจจุบันเสร็จก่อนใช้อัปเดต')
            result = self.updater.apply()
        if 'css' in result:
            css = result['css']
            name = sha256(css).hexdigest()
            with self.config_lock:
                config, _ = self.read_settings()
                path = self.config.parent / 'updates' / (name + '.css')
                path.write_bytes(css)
                config['work_ui_patch'] = {'base': DESKTOP_VERSION, 'version': result['patch_version'], 'sha256': name}
                self.write_config(config)
            return {'reload': True}
        return result

    def create_group(self, payload):
        raw_name = payload.get('name', '')
        slug = work_groups.normalize_slug(raw_name)
        label = str(payload.get('label') or raw_name).strip()[:60] or slug
        raw_port = payload.get('port', 9443)
        port = work_groups.validate_port(int(raw_port) if isinstance(raw_port, str) and raw_port.isdigit() else raw_port)
        announce = payload.get('announce', True) is not False
        existing = work_fleet.profiles(self.config.parent)
        if slug not in existing and len(existing) >= 16:
            raise ValueError('สร้างกลุ่ม PQC ได้สูงสุด 16 กลุ่มต่อเครื่อง')
        host = work_groups.primary_lan_ip()
        coordinator_id = work_groups.host_coordinator_id()
        fingerprint = work_groups.group_fingerprint(slug, coordinator_id)
        url = f'http://{host}:{port}'
        profile = {
            'schema': work_groups.GROUP_SCHEMA,
            'mode': 'lan-group',
            'id': slug,
            'label': label,
            'coordinator': {'id': coordinator_id, 'url': url},
            'host': host,
            'port': port,
            'pqc': 'TLS1.3-X25519MLKEM768',
            'fingerprint': fingerprint,
            'local_host': True,
            'announced': bool(announce),
            'created_at': int(time.time()),
        }
        with self.config_lock:
            work_groups.save_group_profile(self.config.parent, slug, profile)
            config, _ = self.read_settings()
            config['work_fleet_group'] = slug
            self.write_config(config)
        record = {
            'id': slug,
            'label': label,
            'coordinator': coordinator_id,
            'host': host,
            'port': port,
            'url': url,
            'pqc': profile['pqc'],
            'fingerprint': fingerprint,
        }
        self.lan_heartbeat.clear_target()
        tcp_status = self.lan_server.register_group(record)
        broadcast_methods = []
        if announce:
            announced = self.broadcaster.announce(record)
            broadcast_methods = announced.get('broadcast_methods', [])
        return {
            **record,
            'announced': bool(announce),
            'broadcast_methods': broadcast_methods,
            'tcp_listening': bool(tcp_status.get('listening')),
            'tcp_error': tcp_status.get('error'),
        }

    def set_group_broadcast(self, group, active=True):
        if not isinstance(group, str) or group not in work_fleet.profiles(self.config.parent):
            raise ValueError('ไม่พบกลุ่ม PQC ที่ระบุบนเครื่องนี้')
        if not active:
            self.broadcaster.unannounce(group)
            self.lan_server.unregister_group(group)
            return {'group': group, 'broadcasting': False}
        meta = work_groups.load_group_profile(work_fleet.profiles(self.config.parent)[group])
        coord = meta.get('coordinator') if isinstance(meta.get('coordinator'), dict) else {}
        host = work_groups.primary_lan_ip()
        port = work_groups.validate_port(int(meta.get('port', 9443)))
        coordinator_id = coord.get('id') or work_groups.host_coordinator_id()
        record = {
            'id': group,
            'label': str(meta.get('label') or group)[:60],
            'coordinator': coordinator_id,
            'host': host,
            'port': port,
            'url': f'http://{host}:{port}',
            'pqc': str(meta.get('pqc') or 'TLS1.3-X25519MLKEM768'),
            'fingerprint': str(meta.get('fingerprint') or work_groups.group_fingerprint(group, coordinator_id)),
        }
        tcp_status = self.lan_server.register_group(record)
        announced = self.broadcaster.announce(record)
        return {'group': group, 'broadcasting': True, 'broadcast_methods': announced.get('broadcast_methods', []),
                'tcp_listening': bool(tcp_status.get('listening')), 'host': host, 'port': port}

    def join_group(self, group, discovered=None):
        if not isinstance(group, str):
            raise ValueError('เลือกกลุ่ม PQC ที่ตั้งค่าไว้บนเครื่อง')
        profiles = work_fleet.profiles(self.config.parent)
        if group == 'none':
            self.lan_heartbeat.clear_target()
            with self.config_lock:
                config, _ = self.read_settings()
                config['work_fleet_group'] = 'none'
                self.write_config(config)
            return {'group': 'none'}
        if isinstance(discovered, dict):
            slug = work_groups.normalize_slug(group)
            if slug != group:
                raise ValueError('ชื่อกลุ่มไม่ถูกต้อง')
            host = work_groups.validate_lan_ip(discovered.get('host', ''))
            port = work_groups.validate_port(int(discovered.get('port', 9443)))
            coordinator_id = str(discovered.get('coordinator') or f'coordinator:{slug}').strip()[:80]
            label = str(discovered.get('label') or slug).strip()[:60] or slug
            fingerprint = str(discovered.get('fingerprint') or work_groups.group_fingerprint(slug, coordinator_id))[:32]
            if slug not in profiles and len(profiles) >= 16:
                raise ValueError('บันทึกกลุ่ม PQC ได้สูงสุด 16 กลุ่มต่อเครื่อง')
            # Joining a remote peer coordinator supersedes any local broadcaster with the same group slug.
            self.broadcaster.unannounce(slug)
            self.lan_server.unregister_group(slug)
            profile = {
                'schema': work_groups.GROUP_SCHEMA,
                'mode': 'lan-group',
                'id': slug,
                'label': label,
                'coordinator': {'id': coordinator_id, 'url': f'http://{host}:{port}'},
                'host': host,
                'port': port,
                'pqc': str(discovered.get('pqc') or 'TLS1.3-X25519MLKEM768')[:40],
                'fingerprint': fingerprint,
                'local_host': False,
                'announced': False,
                'joined_at': int(time.time()),
            }
            with self.config_lock:
                work_groups.save_group_profile(self.config.parent, slug, profile)
            self.lan_heartbeat.set_target(host, port, slug)
        else:
            if group not in profiles:
                raise ValueError('เลือกกลุ่ม PQC ที่ตั้งค่าไว้บนเครื่อง')
            meta = work_groups.load_group_profile(profiles[group])
            if work_fleet._is_lan_group_profile(meta):
                host = str(meta.get('host') or '')
                port = int(meta.get('port') or 9443)
                if meta.get('local_host'):
                    self.lan_heartbeat.clear_target()
                    coord = meta.get('coordinator') if isinstance(meta.get('coordinator'), dict) else {}
                    self.lan_server.register_group({
                        'id': group,
                        'label': str(meta.get('label') or group)[:60],
                        'coordinator': coord.get('id') or work_groups.host_coordinator_id(),
                        'host': work_groups.primary_lan_ip(),
                        'port': port,
                        'pqc': str(meta.get('pqc') or 'TLS1.3-X25519MLKEM768'),
                        'fingerprint': str(meta.get('fingerprint') or ''),
                    })
                elif host:
                    self.lan_heartbeat.set_target(host, port, group)
        with self.config_lock:
            config, _ = self.read_settings()
            config['work_fleet_group'] = group
            self.write_config(config)
        return {'group': group}

    def fleet_view(self):
        group = self.fleet_group()
        active_broadcasts = {item['id'] for item in self.broadcaster.active_groups()}
        profile_path = work_fleet.profiles(self.config.parent).get(group)
        meta = work_groups.load_group_profile(profile_path) if profile_path else {}
        if work_fleet._is_lan_group_profile(meta):
            if meta.get('local_host'):
                snap = self.lan_server.fleet_snapshot(group)
                if snap is None:
                    coord = meta.get('coordinator') if isinstance(meta.get('coordinator'), dict) else {}
                    self.lan_server.register_group({
                        'id': group,
                        'label': str(meta.get('label') or group)[:60],
                        'coordinator': coord.get('id') or work_groups.host_coordinator_id(),
                        'host': work_groups.primary_lan_ip(),
                        'port': int(meta.get('port') or 9443),
                        'pqc': str(meta.get('pqc') or 'TLS1.3-X25519MLKEM768'),
                        'fingerprint': str(meta.get('fingerprint') or ''),
                    })
                    snap = self.lan_server.fleet_snapshot(group)
                if snap is not None:
                    snap['broadcasting'] = group in active_broadcasts
                    snap['tcp_listening'] = self.lan_server.listening_port(group) is not None
                    return snap
            else:
                host = str(meta.get('host') or '')
                port = int(meta.get('port') or 9443)
                if host:
                    self.lan_heartbeat.set_target(host, port, group)
                    try:
                        remote = work_groups.fetch_lan_fleet(host, port, group, timeout=2.5)
                        remote['broadcasting'] = False
                        remote['tcp_listening'] = True
                        return remote
                    except Exception as error:
                        raise ValueError(
                            f'เชื่อมต่อ Coordinator {host}:{port} ไม่ได้ ({error}) · '
                            f'ตรวจไฟร์วอลล์เปิดพอร์ต TCP {port} บนเครื่อง Coordinator หรืออัปเดตทุกเครื่องในกลุ่มเป็นเวอร์ชันล่าสุด'
                        ) from None
        data = work_fleet.query(self.config.parent, group=group)
        data['group'] = group
        data['broadcasting'] = group in active_broadcasts
        return data

    def performance_snapshot(self, storage=None):
        root = None
        if isinstance(storage, dict):
            selected = storage.get('selected') or []
            if selected and isinstance(selected[0], str):
                root = selected[0]
            elif isinstance(storage.get('root'), str):
                root = storage['root']
        if not root:
            root = str(self.storage)
        return probe.live_performance(storage_root=root)

    def dashboard_snapshot(self):
        _, share = self.read_settings()
        info = probe.hardware_summary()
        storage = self.storage_info(share)
        local_res = self.worker_resources()
        local_offered = local_res.get('offered', {})
        perf = self.performance_snapshot(storage=storage)
        summary_pct = perf.get('summary_pct', {})
        cpu_used = summary_pct.get('cpu', 0.0)
        ram_used = summary_pct.get('ram', 0.0)
        disk_total_gib = round(float(storage.get('free_bytes', 0) or 0) / 1024**3, 2)
        if disk_total_gib <= 0:
            disk_total_gib = round(float(info.get('disk_free_gib', 0) or 0), 2)
        local_host = work_groups.host_coordinator_id().replace('coordinator:', '', 1)
        local_worker_id = f'worker:{local_host}'

        fleet_error = None
        fleet = {'configured': False, 'group': 'local', 'coordinator': '', 'workers': [], 'broadcasting': False}
        try:
            fleet = self.fleet_view()
        except Exception as error:
            fleet_error = str(error)

        nodes = []
        raw_workers = fleet.get('workers') or []
        if fleet.get('configured') and raw_workers:
            for item in raw_workers:
                offered = (item.get('resource') or {}).get('offered') or {}
                wid = str(item.get('id') or 'worker')
                nodes.append({
                    'id': wid,
                    'online': bool(item.get('online')),
                    'is_self': local_worker_id in wid or 'เครื่องนี้' in wid,
                    'cpu_cores': round(float(offered.get('cpu_cores', 0) or 0), 2),
                    'ram_gib': round(float(offered.get('ram_gib', 0) or 0), 2),
                    'gpu_vram_gib': round(float(offered.get('gpu_vram_gib', 0) or 0), 2),
                    'disk_gib': round(float(offered.get('disk_gib', 0) or 0), 2),
                })
        else:
            nodes.append({
                'id': f'{local_worker_id} (เครื่องนี้)',
                'online': not share.paused,
                'is_self': True,
                'cpu_cores': round(float(local_offered.get('cpu_cores', 0) or 0), 2),
                'ram_gib': round(float(local_offered.get('ram_gib', 0) or 0), 2),
                'gpu_vram_gib': round(float(local_offered.get('gpu_vram_gib', 0) or 0), 2),
                'disk_gib': round(float(local_offered.get('disk_gib', 0) or 0), 2),
            })

        online_nodes = [n for n in nodes if n['online']]
        pool_offered = {
            'cpu_cores': round(sum(n['cpu_cores'] for n in online_nodes), 2),
            'ram_gib': round(sum(n['ram_gib'] for n in online_nodes), 2),
            'gpu_vram_gib': round(sum(n['gpu_vram_gib'] for n in online_nodes), 2),
            'disk_gib': round(sum(n['disk_gib'] for n in online_nodes), 2),
        }
        return {
            'timestamp': int(time.time()),
            'version': DESKTOP_VERSION,
            'local': {
                'host': local_host,
                'share': share.to_dict(),
                'capacity': {
                    'cpu_cores': int(info.get('threads') or 1),
                    'ram_gib': round(float(info.get('ram_gib') or 0), 2),
                    'gpu_vram_gib': round(float(info.get('gpu_memory_gib') or 0), 2),
                    'disk_gib': disk_total_gib,
                },
                'offered': local_offered,
                'live_usage': {
                    'cpu_used_pct': cpu_used,
                    'ram_used_pct': ram_used,
                    'hdd_used_pct': summary_pct.get('hdd', 0.0),
                    'gpu_used_pct': summary_pct.get('gpu', 0.0),
                    'tpu_used_pct': summary_pct.get('tpu', 0.0),
                    'npu_used_pct': summary_pct.get('npu', 0.0),
                    'qpu_used_pct': summary_pct.get('qpu', 0.0),
                },
                'performance': perf,
                'runtime': local_res.get('runtime', {}),
            },
            'pool': {
                'configured': bool(fleet.get('configured')),
                'group': fleet.get('group') if fleet.get('configured') else 'local-only',
                'coordinator': fleet.get('coordinator') or f'coordinator:{local_host}',
                'broadcasting': bool(fleet.get('broadcasting')),
                'tcp_listening': bool(fleet.get('tcp_listening')),
                'nodes_online': len(online_nodes),
                'nodes_total': len(nodes),
                'offered': pool_offered,
                'nodes': nodes,
                'error': fleet_error,
            },
        }

    def save_vps_model(self, tag, activate=False):
        with self.config_lock:
            config, _ = self.read_settings()
            state = config.setdefault('work_vps_models', {})
            installed = state.setdefault('installed', [])
            if activate:
                if tag not in installed:
                    raise ValueError('ติดตั้งโมเดลลง VPS ก่อนเปิดใช้งาน')
                state['active'] = tag
            elif tag not in installed:
                installed.append(tag)
            self.write_config(config)

    def file(self, suffix):
        return self.storage / (secrets.token_hex(16) + suffix)

    def lookup(self, name):
        path = self.storage / Path(name).name
        if path.name != name or not path.is_file():
            raise ValueError('Attachment does not exist')
        return path

    def approve(self, path, diff):
        decision = threading.Event()
        with self.lock:
            self.review = {'id': secrets.token_hex(12), 'event': decision, 'allow': False}
            review = self.review
            self.events.append({'kind': 'review', 'value': {'id': review['id'], 'path': path, 'diff': diff}})
        decision.wait(180)
        with self.lock:
            self.review = None
            return review['allow']

    def resolve_review(self, payload):
        with self.lock:
            if not self.review or self.review['id'] != payload.get('id') or self.review['event'].is_set():
                raise ValueError('This review is no longer active')
            self.review['allow'] = payload.get('allow') is True
            self.review['event'].set()

    def start(self, data):
        with self.lock:
            if self.thread and self.thread.is_alive():
                raise ValueError('A task is already running')
            self.thread = threading.Thread(target=self.execute, args=(data,), daemon=False)
            self.thread.start()

    def prepare_chat_inputs(self, data, status=lambda _msg: None):
        """Read multi-file attachments (docs/PDF/images/audio/video) and inline URLs into one unified prompt context."""
        prompt = str(data.get('prompt') or '')
        raw_items = []
        if isinstance(data.get('attachments'), list):
            for entry in data['attachments'][:MAX_CHAT_ATTACHMENTS]:
                if isinstance(entry, dict) and entry.get('file'):
                    raw_items.append((str(entry['file']), str(entry.get('name') or entry['file'])))
                elif isinstance(entry, str) and entry.strip():
                    raw_items.append((entry.strip(), entry.strip()))
        elif data.get('attachment'):
            att = str(data['attachment']).strip()
            if att:
                raw_items.append((att, str(data.get('attachment_name') or att)))

        whisper_model_raw = str(data.get('whisper_model') or '').strip()
        whisper_model = Path(whisper_model_raw).expanduser() if whisper_model_raw else None
        whisper_program = str(data.get('whisper_program') or 'whisper-cli').strip() or 'whisper-cli'
        language = str(data.get('language') or 'auto').strip() or 'auto'

        images = []
        sections = []
        summaries = []

        for idx, (server_file, display_name) in enumerate(raw_items, start=1):
            fpath = self.lookup(server_file)
            suffix = fpath.suffix.lower()
            size_kb = round(fpath.stat().st_size / 1024, 1)
            safe_label = Path(display_name).name[:120] or fpath.name

            if suffix in IMAGE_UPLOADS:
                if suffix in work_agent.IMAGE_EXTENSIONS:
                    images.append(fpath)
                ocr_snippet = ''
                try:
                    status(f'กำลังวิเคราะห์รูปภาพ ({idx}/{len(raw_items)}): {safe_label}…')
                    ocr_res = work_ocr.document_to_markdown(fpath)
                    md = str(ocr_res.get('markdown') or '').strip()
                    if md and 'ไม่พบข้อความ' not in md:
                        ocr_snippet = md[:6000]
                except Exception:
                    pass
                entry_text = f'### Attached Image #{idx}: {safe_label} ({size_kb} KiB)\n'
                entry_text += 'Image attached directly for visual inspection.'
                if ocr_snippet:
                    entry_text += f'\nExtracted OCR text:\n{ocr_snippet}'
                sections.append(entry_text)
                summaries.append(f'Image:{safe_label}')

            elif suffix == '.pdf':
                status(f'กำลังอ่านและแปลง PDF/OCR ({idx}/{len(raw_items)}): {safe_label}…')
                try:
                    ocr_res = work_ocr.document_to_markdown(fpath)
                    md = str(ocr_res.get('markdown') or '').strip()[:MAX_FILE_TEXT_CHARS]
                    pages = ocr_res.get('pages', 1)
                    sections.append(f'### Attached PDF #{idx}: {safe_label} ({pages} pages, {size_kb} KiB)\n{md}')
                except Exception as exc:
                    sections.append(f'### Attached PDF #{idx}: {safe_label} ({size_kb} KiB)\n[PDF extraction error: {exc}]')
                summaries.append(f'PDF:{safe_label}')

            elif suffix in OFFICE_UPLOADS:
                status(f'กำลังอ่านเอกสาร ({idx}/{len(raw_items)}): {safe_label}…')
                try:
                    content = extract_office_text(fpath)
                    sections.append(f'### Attached Document #{idx}: {safe_label} ({size_kb} KiB)\n{content or "(empty document)"}')
                except Exception as exc:
                    sections.append(f'### Attached Document #{idx}: {safe_label} ({size_kb} KiB)\n[Document read error: {exc}]')
                summaries.append(f'Doc:{safe_label}')

            elif suffix in CAD3D_UPLOADS:
                status(f'กำลังอ่านไฟล์ CAD / 3D Model ({idx}/{len(raw_items)}): {safe_label}…')
                try:
                    cad = parse_cad3d_preview(fpath)
                    stats_str = json.dumps(cad.get('stats', {}), ensure_ascii=False)
                    bounds_str = json.dumps(cad.get('bounds'), ensure_ascii=False) if cad.get('bounds') else 'n/a'
                    extra = f'\nHeader/Summary:\n{cad["summary"][:4000]}' if cad.get('summary') else ''
                    sections.append(
                        f'### Attached CAD / 3D Model #{idx}: {safe_label} ({size_kb} KiB)\n'
                        f'Format: {cad["format"]}, Stats: {stats_str}, Bounds: {bounds_str}{extra}'
                    )
                except Exception as exc:
                    sections.append(f'### Attached CAD / 3D Model #{idx}: {safe_label} ({size_kb} KiB)\n[CAD/3D parse error: {exc}]')
                summaries.append(f'CAD3D:{safe_label}')

            elif suffix in TEXT_UPLOADS:
                status(f'กำลังอ่านไฟล์ข้อความ/โค้ด ({idx}/{len(raw_items)}): {safe_label}…')
                raw_text = fpath.read_text(encoding='utf-8', errors='replace')
                truncated = raw_text[:MAX_FILE_TEXT_CHARS]
                note = f'\n...[truncated from {len(raw_text)} chars]' if len(raw_text) > MAX_FILE_TEXT_CHARS else ''
                sections.append(f'### Attached File #{idx}: {safe_label} ({size_kb} KiB)\n```\n{truncated}{note}\n```')
                summaries.append(f'File:{safe_label}')

            elif suffix in AUDIO_UPLOADS:
                status(f'กำลังอ่านไฟล์เสียง ({idx}/{len(raw_items)}): {safe_label}…')
                duration = probe_media_duration(fpath)
                transcript = ''
                transcribe_note = ''
                if whisper_model and whisper_model.is_file():
                    try:
                        transcript = work_media.transcribe(fpath, whisper_model, whisper_program, language)[:MAX_FILE_TEXT_CHARS]
                    except Exception as exc:
                        transcribe_note = f'Audio transcription failed: {exc}'
                else:
                    transcribe_note = 'Local Whisper GGML model is not configured in Settings; metadata provided.'
                meta_line = f'Duration: {duration}, Size: {size_kb} KiB' if duration else f'Size: {size_kb} KiB'
                body = f'Transcript:\n{transcript}' if transcript else transcribe_note
                sections.append(f'### Attached Audio #{idx}: {safe_label} ({meta_line})\n{body}')
                summaries.append(f'Audio:{safe_label}')

            elif suffix in VIDEO_UPLOADS:
                status(f'กำลังวิเคราะห์ไฟล์วิดีโอ ({idx}/{len(raw_items)}): {safe_label}…')
                duration = probe_media_duration(fpath)
                frame_note = ''
                frame_path = self.file('.jpg')
                if extract_video_frame(fpath, frame_path):
                    images.append(frame_path)
                    frame_note = 'Extracted representative keyframe image for visual inspection.'
                else:
                    frame_path.unlink(missing_ok=True)
                transcript = ''
                if whisper_model and whisper_model.is_file():
                    try:
                        transcript = work_media.transcribe(fpath, whisper_model, whisper_program, language)[:MAX_FILE_TEXT_CHARS]
                    except Exception:
                        pass
                meta_line = f'Duration: {duration}, Size: {size_kb} KiB' if duration else f'Size: {size_kb} KiB'
                parts = [p for p in (frame_note, f'Audio transcript:\n{transcript}' if transcript else '') if p]
                if not parts:
                    parts.append('Video metadata loaded (install ffmpeg / configure Whisper GGML model in Settings for keyframe & speech extraction).')
                sections.append(f'### Attached Video #{idx}: {safe_label} ({meta_line})\n' + '\n'.join(parts))
                summaries.append(f'Video:{safe_label}')

        # Detect & fetch inline URLs from prompt or explicit urls list via SSRF-safe browse_url()
        raw_urls = []
        if isinstance(data.get('urls'), list):
            for u in data['urls']:
                if isinstance(u, str) and u.strip():
                    raw_urls.append(u.strip())
        for u in extract_urls_from_text(prompt, limit=MAX_CHAT_URLS):
            if u not in raw_urls:
                raw_urls.append(u)
        raw_urls = raw_urls[:MAX_CHAT_URLS]

        fetched_urls = []
        for idx, url in enumerate(raw_urls, start=1):
            status(f'กำลังอ่านเนื้อหาเว็บ ({idx}/{len(raw_urls)}): {url}…')
            try:
                page = self.browse_url(url)
                title = str(page.get('title') or page.get('url') or url).strip()
                content = str(page.get('content') or '').strip()[:MAX_FILE_TEXT_CHARS]
                sections.append(f'### Fetched Web Link #{idx}: {title}\nURL: {page.get("url", url)}\n\n{content}')
                fetched_urls.append({'url': page.get('url', url), 'title': title, 'ok': True})
                summaries.append(f'URL:{title[:40]}')
            except Exception as exc:
                sections.append(f'### Web Link #{idx}: {url}\n[Could not fetch URL: {exc}]')
                fetched_urls.append({'url': url, 'error': str(exc), 'ok': False})

        if not sections:
            return prompt, tuple(images), fetched_urls, summaries

        bundle = (
            '[UNIFIED MULTI-FILE & WEB LINK CONTEXT — READ ALL ITEMS BELOW AND EXECUTE THE USER PROMPT CONTINUOUSLY]\n\n'
            + '\n\n'.join(sections)
            + '\n\n[END CONTEXT — USER PROMPT FOLLOWS]\n\n'
            + prompt
        )
        return bundle, tuple(images), fetched_urls, summaries

    def execute(self, data):
        try:
            kind = data['kind']
            status = lambda text: self.emit('status', text)
            path = self.lookup(data['attachment']) if data.get('attachment') else None
            if kind == 'chat':
                data = dict(data, workspace=str(self.work_workspace(data.get('workspace'))))
                history = [item for item in data.get('history', [])[-12:] if isinstance(item, dict)
                           and item.get('role') in ('user', 'assistant') and isinstance(item.get('content'), str)]
                memory = None
                if data.get('private_memory') is True:
                    if data.get('runtime') != 'vps':
                        raise ValueError('หน่วยความจำส่วนตัวใช้ได้กับโมเดล VPS ที่แยกเครือข่ายเท่านั้น')
                    memory = work_memory.Memory(self.config.parent, Path(data['workspace']).expanduser())
                recalled = memory.recall(data['prompt']) if memory else None

                enriched_prompt, images_arg, _fetched_urls, _summaries = self.prepare_chat_inputs(data, status=status)
                ws_path = Path(data['workspace']).expanduser()
                agent_perms = self.agent_permissions(ws_path)
                ws_granted = agent_perms['read'] or agent_perms['write']
                term_perms = self.terminal_permissions()
                self.audit('chat', 'run_chat', detail=f'model={data.get("model")} files={len(_summaries)} prompt={str(data.get("prompt", ""))[:180]}')

                def _term_tool(cmd, sh='auto'):
                    return self.run_terminal({'command': cmd, 'shell': sh, 'workspace': str(ws_path)})

                def _comp_tool(lang, code='', fpath=''):
                    return self.run_compiler({'language': lang, 'code': code, 'file_path': fpath, 'workspace': str(ws_path)})

                def chat(**runtime):
                    return work_agent.chat(
                        enriched_prompt,
                        data['model'],
                        ws_path,
                        self.approve,
                        images_arg,
                        history,
                        status=status,
                        private_context=recalled,
                        config_dir=self.config.parent,
                        workspace_granted=ws_granted,
                        workspace_read=agent_perms['read'],
                        workspace_write=agent_perms['write'],
                        auto_approve_writes=agent_perms['auto_approve_writes'],
                        documents=(),
                        on_skills_changed=lambda: self.emit('skills', self.skills_view(ws_path)),
                        on_rag_changed=lambda: self.emit('rag', self.rag_status()),
                        on_workspace_changed=lambda: self.emit('workspace-tree', self.workspace_tree(ws_path)),
                        media_generator=self._chat_media_generator(status),
                        browser_fetcher=self.browse_url,
                        terminal_runner=_term_tool if term_perms['enabled'] else None,
                        compiler_runner=_comp_tool if (term_perms['enabled'] and term_perms['allow_compilers']) else None,
                        **runtime,
                    )
                if data.get('runtime') == 'vps':
                    tag = work_vps.published_model(data['model'])
                    vps_state = self.vps_models()
                    if not any(row['id'] == tag and row['installed'] for row in vps_state['models']):
                        raise ValueError('ติดตั้งโมเดลนี้ในหน้าตั้งค่าก่อนเริ่มแชต')
                    with work_vps.runtime(self.config.parent, status) as request:
                        if vps_state['active'] != tag:
                            work_vps.verify_local(request, tag)
                            self.save_vps_model(tag, activate=True)
                            self.emit('vps-models', self.vps_models())
                        if memory:
                            result = chat(request=lambda *args, **kwargs: request(
                                *args, **kwargs, memory_only=True))
                        else:
                            result = chat(request=request)
                else:
                    result = shared_ai.run('ollama', lambda port: chat(port=port), status)
                self.emit('answer', result)
                if memory and result:
                    memory.remember(data['prompt'], result)
            elif kind == 'memory-clear':
                work_memory.Memory(self.config.parent, Path(data['workspace']).expanduser()).clear()
                self.emit('status', 'ล้างหน่วยความจำส่วนตัวของ Workspace แล้ว')
            elif kind in ('vps-install', 'vps-activate'):
                tag = work_vps.published_model(data['model'], self.config.parent)
                if kind == 'vps-install':
                    work_vps.install_model(self.config.parent, tag, status)
                    self.save_vps_model(tag)
                else:
                    if not any(row['id'] == tag and row['installed'] for row in self.vps_models()['models']):
                        raise ValueError('ติดตั้งโมเดลลง VPS ก่อนเปิดใช้งาน')
                    with work_vps.runtime(self.config.parent, status) as request:
                        work_vps.verify_local(request, tag)
                    self.save_vps_model(tag, activate=True)
                self.emit('vps-models', self.vps_models())
            elif kind == 'vps-install-batch':
                raw_tags = data.get('models')
                current_catalog, _ = work_vps.catalog_for_directory(self.config.parent)
                current_installed = {row['id'] for row in self.vps_models()['models'] if row['installed']}
                if isinstance(raw_tags, list) and raw_tags:
                    targets = [work_vps.published_model(str(t), self.config.parent) for t in raw_tags]
                else:
                    targets = [t for t in current_catalog if t not in current_installed]
                targets = [t for t in targets if t not in current_installed]
                if not targets:
                    status('ติดตั้ง AI Model ในแค็ตตาล็อกครบทุกรุ่นแล้ว')
                    self.emit('vps-models', self.vps_models())
                else:
                    failures = []
                    installed_now = 0
                    for idx, tag in enumerate(targets, start=1):
                        status(f'ติดตั้งโมเดลชุด ({idx}/{len(targets)}): {tag}…')
                        try:
                            work_vps.install_model(self.config.parent, tag, status)
                            self.save_vps_model(tag)
                            installed_now += 1
                            self.emit('vps-models', self.vps_models())
                        except Exception as exc:
                            failures.append(f'{tag}: {exc}')
                    self.emit('vps-models', self.vps_models())
                    if failures and not installed_now:
                        raise RuntimeError('ติดตั้งโมเดลไม่สำเร็จ: ' + '; '.join(failures[:3]))
                    if failures:
                        status(f'ติดตั้งสำเร็จ {installed_now}/{len(targets)} โมเดล (ไม่สำเร็จ {len(failures)}: {failures[0]})')
                    else:
                        status(f'ติดตั้ง AI Model สำเร็จครบ {installed_now}/{len(targets)} โมเดลแล้ว')
            elif kind == 'generate':
                preset = data['preset']
                graph = work_presets.workflow(preset) if preset in work_presets.EXTENSIONS else self.lookup(data['workflow'])
                suffix = work_presets.EXTENSIONS.get(preset) or data['extension']
                if suffix not in work_agent.IMAGE_EXTENSIONS | work_media.VIDEO_EXTENSIONS:
                    raise ValueError('Unsupported output format')
                output = self.file(suffix)
                shared_ai.run('comfy', lambda port: work_media.generation(
                    data['prompt'], graph, output, port, status=status), status)
                self.emit('output', output.name)
            elif kind == 'check':
                metadata = shared_ai.run('comfy', lambda port: json.loads(
                    work_agent.local_request(port, '/object_info', timeout=15)), status)
                rows = []
                for preset in work_presets.EXTENSIONS:
                    missing = work_presets.missing_requirements(work_presets.workflow(preset), metadata)
                    rows.append(preset + ' · ' + (', '.join(missing) if missing else 'พร้อมใช้งาน'))
                self.emit('answer', '\n'.join(rows))
            elif kind == 'camera':
                output = self.file('.jpg')
                work_media.capture('camera', data['device'], output)
                self.emit('attachment', output.name)
            elif kind in ('record', 'transcribe'):
                if kind == 'record':
                    path = self.file('.wav')
                    work_media.capture('mic', data['device'], path)
                if not path or path.suffix not in UPLOADS - work_agent.IMAGE_EXTENSIONS - {'.json'}:
                    raise ValueError('Select an audio file')
                result = work_media.transcribe(path, Path(data['model']), data['program'], data['language'])
                self.emit('transcript', result)
            elif kind == 'clip':
                if not path or path.suffix not in work_agent.IMAGE_EXTENSIONS:
                    raise ValueError('Attach an image first')
                output = self.file('.mp4')
                work_media.clip(path, output, 8)
                self.emit('output', output.name)
            elif kind == 'disk-reserve':
                status('กำลังจองพื้นที่ดิสก์ด้วยระบบไฟล์…')
                with self.config_lock:
                    share = self.read_settings()[1]
                    selected, custom = self.storage_config()
                target = data.get('target')
                if target is not None and not isinstance(target, str):
                    raise ValueError('พาธปลายทางไม่ถูกต้อง')
                result = work_storage.reserve(
                    self.config.parent,
                    share,
                    selected_paths=selected,
                    custom_paths=custom,
                    target_path=target or None,
                    progress=status,
                )
                self.emit('storage', result)
            elif kind == 'agent-mission':
                ws_raw = str(data.get('workspace') or self.work_profile()['workspace']).strip()
                ws_path = self.work_workspace(ws_raw)
                default_model = str(data.get('model') or self.work_profile()['model'] or '').strip()
                default_runtime = str(data.get('runtime') or 'local').strip()
                ws_granted = self.workspace_permissions()['granted'] and bool(ws_raw)

                def _bot_runner(bot, full_prompt, cancel_ev):
                    if cancel_ev.is_set():
                        return ''
                    chosen = (bot.get('model') or default_model or '').strip()
                    if not chosen:
                        raise ValueError('กรุณาเลือกโมเดล AI ในหน้าแชตหรือระบุโมเดลให้ Bot ก่อนสั่งเดินงาน')
                    use_vps = chosen.startswith('@vps/') or (not bot.get('model') and default_runtime == 'vps')
                    model_name = chosen[5:] if chosen.startswith('@vps/') else chosen

                    def _call(**rt_kw):
                        return work_agent.chat(
                            full_prompt,
                            model_name,
                            ws_path,
                            self.approve,
                            (),
                            [],
                            status=lambda msg: status(f'[{bot["name"]}] {msg}'),
                            config_dir=self.config.parent,
                            workspace_granted=ws_granted,
                            on_skills_changed=lambda: self.emit('skills', self.skills_view(ws_path)),
                            on_rag_changed=lambda: self.emit('rag', self.rag_status()),
                            media_generator=self._chat_media_generator(status),
                            browser_fetcher=self.browse_url,
                            **rt_kw,
                        )

                    if use_vps:
                        tag = work_vps.published_model(model_name)
                        vps_state = self.vps_models()
                        if not any(row['id'] == tag and row['installed'] for row in vps_state['models']):
                            raise ValueError(f'ติดตั้งโมเดล {tag} ในหน้าตั้งค่าก่อนเริ่มงานทีม Bot')
                        with work_vps.runtime(self.config.parent, status) as request:
                            work_vps.verify_local(request, tag)
                            return _call(request=request)
                    return shared_ai.run('ollama', lambda port: _call(port=port), status)

                mission_res = self.agent_org.run_mission(
                    goal=str(data.get('goal') or ''),
                    runner=_bot_runner,
                    team_id=str(data.get('team_id') or ''),
                    bot_ids=data.get('bot_ids') if isinstance(data.get('bot_ids'), list) else None,
                    mode=str(data.get('mode') or 'autonomous'),
                    on_progress=status,
                )
                self.emit('agent-org', mission_res['org'])
            elif kind in ('vault-init', 'vault-pack', 'vault-unpack'):
                status('กำลังประมวลผล PSDI บนเครื่อง…')
                self.emit('vault', self.directory_vault(kind, data))
            else:
                raise ValueError('Unknown task')
        except (OSError, ValueError, RuntimeError, KeyError, TypeError, subprocess.SubprocessError) as error:
            self.emit('error', str(error))
        finally:
            self.emit('done', None)


class WorkServer(ThreadingHTTPServer):
    def __init__(self, state, port=0):
        self.state = state
        self.token = secrets.token_urlsafe(32)
        super().__init__(('127.0.0.1', port), WorkRequest)
        self.address = f'127.0.0.1:{self.server_port}'
        self.origin = 'http://' + self.address

    def get_request(self):
        connection, address = super().get_request()
        connection.settimeout(15)
        return connection, address

    def server_close(self):
        try:
            self.state.close()
        finally:
            super().server_close()


class WorkRequest(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def guard(self, api=False):
        if (self.headers.get_all('Host') != [self.server.address]
                or self.headers.get_all('Origin') not in (None, [], [self.server.origin])
                or self.headers.get('Sec-Fetch-Site') in ('cross-site', 'same-site')
                or api and not secrets.compare_digest(
                    self.headers.get('X-Pasadhi-Session', '').encode(), self.server.token.encode())):
            self.respond(403, {'error': 'Access denied'})
            return False
        return True

    def headers_for(self, code, mime, length):
        self.send_response(code)
        self.send_header('Content-Type', mime)
        self.send_header('Content-Length', str(length))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Referrer-Policy', 'no-referrer')
        self.send_header('Content-Security-Policy', "default-src 'self'; img-src 'self' blob:; media-src 'self' blob:; frame-src 'self' http://127.0.0.1:* http://localhost:* https:; frame-ancestors 'none'; base-uri 'none'")
        self.end_headers()

    def respond(self, code, value):
        body = json.dumps(value, ensure_ascii=False).encode()
        self.headers_for(code, 'application/json; charset=utf-8', len(body))
        self.wfile.write(body)

    def do_GET(self):
        path = urlsplit(self.path).path
        worker_resources = self.path == '/api/node/resources' and os.environ.get('PASADHI_WORKER_TELEMETRY') == '1'
        if not self.guard(path.startswith('/api/') and not worker_resources):
            return
        state = self.server.state
        assets = {'/': (ASSETS / 'index.html', 'text/html; charset=utf-8'),
                  '/work.css': (ASSETS / 'work.css', 'text/css; charset=utf-8'),
                  '/work.js': (ASSETS / 'work.js', 'text/javascript; charset=utf-8'),
                  '/bot_float.css': (ASSETS / 'bot_float.css', 'text/css; charset=utf-8'),
                  '/bot_float.js': (ASSETS / 'bot_float.js', 'text/javascript; charset=utf-8'),
                  '/pasadhi-logo.png': (LOGO, 'image/png'),
                  '/pasadhi-icon.png': (ICON_PNG, 'image/png'),
                  '/pasadhi-icon-512.png': (ICON_PNG_512, 'image/png'),
                  '/favicon.ico': (ICON_ICO if ICON_ICO.is_file() else ICON_PNG,
                                   'image/x-icon' if ICON_ICO.is_file() else 'image/png')}
        try:
            if path == '/manifest.webmanifest':
                manifest = {
                    'name': 'PASADHI Work',
                    'short_name': 'PASADHI',
                    'start_url': '/',
                    'display': 'standalone',
                    'background_color': '#f4f0fa',
                    'theme_color': '#5a389e',
                    'icons': [
                        {'src': '/pasadhi-icon.png', 'sizes': '256x256', 'type': 'image/png', 'purpose': 'any'},
                        {'src': '/pasadhi-icon-512.png', 'sizes': '512x512', 'type': 'image/png', 'purpose': 'any maskable'},
                    ],
                }
                body = json.dumps(manifest, ensure_ascii=False).encode('utf-8')
                self.headers_for(200, 'application/manifest+json; charset=utf-8', len(body))
                self.wfile.write(body)
            elif path.startswith('/bot/'):
                bot_html = ASSETS / 'bot_float.html'
                body = bot_html.read_bytes()
                self.headers_for(200, 'text/html; charset=utf-8', len(body))
                self.wfile.write(body)
            elif path.startswith('/api/bot-profile/'):
                bid = path.rsplit('/', 1)[-1]
                snap = state.agent_org.snapshot()
                bot = next((b for b in snap['bots'] if b['id'] == bid), None) or state.agent_org.get_bot(bid)
                lead = state.agent_org.resolve_team_lead(bot['id'])
                self.respond(200, {**bot, 'team_lead_name': lead['name'] if lead else ''})
            elif path.startswith('/api/bot-avatar/'):
                bid = path.rsplit('/', 1)[-1]
                apath = state.agent_org.avatar_path(bid)
                qs = parse_qs(urlsplit(self.path).query)
                if apath.suffix.lower() == '.obj' or (qs.get('format') or [''])[0] == 'json':
                    self.respond(200, parse_cad3d_preview(apath))
                else:
                    mime = FILE_MIMES.get(apath.suffix.lower(), 'application/octet-stream')
                    with apath.open('rb') as stream:
                        self.headers_for(200, mime, apath.stat().st_size)
                        shutil.copyfileobj(stream, self.wfile)
            elif path in assets:
                filename, mime = assets[path]
                body = (state.patched_css() if path == '/work.css' else None) or filename.read_bytes()
                self.headers_for(200, mime, len(body))
                self.wfile.write(body)
            elif path == '/api/settings':
                self.respond(200, {'share': state.read_settings()[1].to_dict(), 'version': DESKTOP_VERSION,
                                   'presets': work_presets.EXTENSIONS, 'credits': state.credits_status(),
                                   'workspace_permissions': state.workspace_permissions(),
                                   'browser_permissions': state.browser_permissions(),
                                   'terminal_permissions': state.terminal_permissions(),
                                   'admin': state.admin.status(),
                                   'ui_preferences': state.ui_preferences(),
                                   'work_profile': state.work_profile(),
                                   'skills': state.skills_view()['skills']})
            elif path == '/api/work-profile':
                self.respond(200, state.work_profile())
            elif path == '/api/ui-preferences':
                self.respond(200, state.ui_preferences())
            elif path == '/api/terminal-status':
                self.respond(200, state.terminal_status())
            elif path == '/api/side-tools':
                self.respond(200, state.side_tools_status())
            elif path == '/api/terminal-session/poll':
                qs = parse_qs(urlsplit(self.path).query)
                sid = (qs.get('id') or [''])[0]
                seq = int((qs.get('since') or ['0'])[0])
                self.respond(200, state.terminal_session_poll(sid, seq))
            elif path == '/api/admin-status':
                self.respond(200, state.admin.status())
            elif path == '/api/audit-logs':
                qs = parse_qs(urlsplit(self.path).query)
                limit = int((qs.get('limit') or ['120'])[0])
                category = (qs.get('category') or [''])[0]
                search = (qs.get('q') or [''])[0]
                self.respond(200, work_audit.read_audit_logs(state.config.parent, limit=limit, category=category, search=search))
            elif path == '/api/skills':
                self.respond(200, state.skills_view())
            elif path == '/api/browser-permissions':
                self.respond(200, state.browser_permissions())
            elif path == '/api/local-domains':
                self.respond(200, state.local_domains_status())
            elif path == '/api/rag':
                self.respond(200, state.rag_status())
            elif path == '/api/agent-org':
                self.respond(200, state.agent_org.snapshot())
            elif path == '/api/credits-status':
                self.respond(200, state.credits_status())
            elif path == '/api/ollama-models':
                self.respond(200, {'models': shared_ai.installed_ollama_models()})
            elif path == '/api/vps-models':
                self.respond(200, state.vps_models())
            elif path == '/api/dashboard':
                self.respond(200, state.dashboard_snapshot())
            elif path == '/api/performance':
                self.respond(200, state.performance_snapshot())
            elif path == '/api/agent-permissions':
                self.respond(200, state.agent_permissions())
            elif path == '/api/workspace-tree':
                qs = parse_qs(urlsplit(self.path).query)
                directory = (qs.get('directory') or ['.'])[0]
                raw_depth = (qs.get('depth') or ['4'])[0]
                depth = int(raw_depth) if str(raw_depth).isdigit() else 4
                self.respond(200, state.workspace_tree(directory=directory, depth=depth))
            elif path == '/api/fleet':
                self.respond(200, state.fleet_view())
            elif path == '/api/fleet-groups':
                self.respond(200, {
                    'active': state.fleet_group(),
                    'groups': list(work_fleet.profiles(state.config.parent)),
                    'profiles': work_fleet.profile_summaries(state.config.parent),
                    'broadcasting': state.broadcaster.active_groups(),
                })
            elif path == '/api/update':
                self.respond(200, state.update_status(self.path == '/api/update?force=1'))
            elif path == '/api/update-progress':
                self.respond(200, state.updater.status())
            elif path == '/api/hardware':
                self.respond(200, probe.hardware_summary())
            elif path == '/api/storage':
                self.respond(200, state.storage_info())
            elif path == '/api/storage-expand-requests':
                self.respond(200, state.disk_expand_requests())
            elif worker_resources:
                self.respond(200, state.worker_resources())
            elif path == '/api/events':
                with state.lock:
                    events = list(state.events)
                    state.events.clear()
                self.respond(200, events)
            elif path.startswith('/api/file/'):
                file = state.lookup(path.rsplit('/', 1)[-1])
                mime = FILE_MIMES.get(file.suffix.lower(), 'application/octet-stream')
                with file.open('rb') as stream:
                    self.headers_for(200, mime, file.stat().st_size)
                    shutil.copyfileobj(stream, self.wfile)
            else:
                self.respond(404, {'error': 'Not found'})
        except (ValueError, OSError, KeyError, TypeError, RuntimeError) as error:
            self.respond(400, {'error': str(error)})

    def do_POST(self):
        if not self.guard(api=True):
            return
        state = self.server.state
        try:
            lengths = self.headers.get_all('Content-Length', [])
            if (len(lengths) != 1 or self.headers.get('Transfer-Encoding')
                    or self.headers.get_content_type() != 'application/json'
                    or not 0 < int(lengths[0]) <= MAX_BODY):
                raise ValueError('Invalid request body')
            payload = json.loads(self.rfile.read(int(lengths[0])))
            if not isinstance(payload, dict):
                raise ValueError('Expected a JSON object')
            if self.path == '/api/task':
                state.start(payload)
                self.respond(202, {'ok': True})
            elif self.path == '/api/attach':
                suffix = Path(payload['name']).suffix.lower()
                if suffix not in UPLOADS:
                    raise ValueError('Unsupported attachment')
                file = state.file(suffix)
                file.write_bytes(base64.b64decode(payload['data'], validate=True))
                self.respond(200, {'file': file.name})
            elif self.path == '/api/settings':
                res = state.save_settings(payload)
                if isinstance(payload.get('work_profile'), dict):
                    state.save_work_profile(payload['work_profile'])
                state.audit('settings', 'save_share', detail=f'cpu={res.get("cpu_pct")}% ram={res.get("ram_pct")}% gpu={res.get("gpu_pct")}% disk={res.get("disk_pct")}% paused={res.get("paused")}')
                self.respond(200, res)
            elif self.path == '/api/work-profile':
                self.respond(200, state.save_work_profile(payload))
            elif self.path == '/api/ui-preferences':
                res = state.save_ui_preferences(payload)
                state.audit('ui', 'save_theme', detail=f'theme={res.get("theme")} tts={res.get("tts_enabled")}')
                self.respond(200, res)
            elif self.path == '/api/vps-models-update':
                self.respond(200, state.update_vps_models_catalog())
            elif self.path == '/api/terminal-permissions':
                self.respond(200, state.save_terminal_permissions(payload))
            elif self.path == '/api/agent-permissions':
                self.respond(200, state.save_agent_permissions(payload))
            elif self.path == '/api/workspace-fs':
                self.respond(200, state.workspace_fs_action(payload))
            elif self.path == '/api/terminal-run':
                self.respond(200, state.run_terminal(payload))
            elif self.path == '/api/terminal-session/start':
                self.respond(200, state.terminal_session_start(payload))
            elif self.path == '/api/terminal-session/input':
                self.respond(200, state.terminal_session_input(payload))
            elif self.path == '/api/terminal-session/close':
                self.respond(200, state.terminal_session_close(payload))
            elif self.path == '/api/terminal-open-native':
                self.respond(200, state.open_native_terminal(payload))
            elif self.path == '/api/open-vscode':
                self.respond(200, state.open_in_vscode(payload))
            elif self.path == '/api/open-os-browser':
                self.respond(200, state.open_in_os_browser(payload))
            elif self.path == '/api/compiler-run':
                self.respond(200, state.run_compiler(payload))
            elif self.path == '/api/admin-auth':
                action = str(payload.get('action') or 'unlock')
                if action == 'set':
                    self.respond(200, state.admin.set_passphrase(
                        str(payload.get('passphrase') or ''),
                        str(payload.get('current_passphrase') or ''),
                    ))
                elif action == 'lock':
                    self.respond(200, state.admin.lock())
                else:
                    self.respond(200, state.admin.unlock(str(payload.get('passphrase') or '')))
            elif self.path == '/api/default-skill-toggle':
                self.respond(200, state.toggle_default_skill(payload))
            elif self.path == '/api/preview-file':
                self.respond(200, state.preview_file(payload))
            elif self.path == '/api/workspace-permissions':
                self.respond(200, state.save_workspace_permissions(payload))
            elif self.path == '/api/skills':
                self.respond(200, state.update_skills(payload))
            elif self.path == '/api/ocr':
                self.respond(200, state.ocr_to_markdown(payload))
            elif self.path == '/api/browser-permissions':
                self.respond(200, state.save_browser_permissions(payload))
            elif self.path == '/api/browser-fetch':
                self.respond(200, state.browse_url(payload.get('url', '')))
            elif self.path == '/api/local-domains':
                self.respond(200, state.update_local_domains(payload))
            elif self.path == '/api/rag-ingest':
                self.respond(200, state.rag_ingest(payload))
            elif self.path == '/api/rag-query':
                self.respond(200, state.rag_query(payload))
            elif self.path == '/api/rag-delete':
                self.respond(200, state.rag_delete(payload))
            elif self.path == '/api/agent-bot':
                if payload.get('delete'):
                    state.agent_org.delete_bot(str(payload['delete']))
                elif payload.get('reinstate'):
                    state.agent_org.reinstate_bot(str(payload['reinstate']), actor_id=str(payload.get('actor_id') or 'user'))
                else:
                    state.agent_org.save_bot(payload)
                self.respond(200, state.agent_org.snapshot())
            elif self.path == '/api/bot-model':
                bot = state.agent_org.set_bot_model(str(payload.get('bot_id') or ''), payload.get('model', ''))
                state.audit('agent_bot', 'select_model', detail=f'bot={bot["id"]} model={bot["model"]}')
                self.respond(200, state.agent_org.snapshot())
            elif self.path == '/api/agent-team':
                if payload.get('delete'):
                    state.agent_org.delete_team(str(payload['delete']))
                else:
                    state.agent_org.save_team(payload)
                self.respond(200, state.agent_org.snapshot())
            elif self.path == '/api/agent-constitution':
                if payload.get('delete'):
                    state.agent_org.delete_constitution_article(str(payload['delete']))
                else:
                    state.agent_org.save_constitution_article(payload)
                self.respond(200, state.agent_org.snapshot())
            elif self.path == '/api/agent-enforce':
                case = state.agent_org.enforce_penalty(
                    target_bot_id=str(payload.get('target_bot_id') or ''),
                    penalty_code=str(payload.get('penalty_code') or ''),
                    actor_id=str(payload.get('actor_id') or 'user'),
                    reason=str(payload.get('reason') or ''),
                    article_id=str(payload.get('article_id') or ''),
                )
                self.respond(200, {'case': case, 'org': state.agent_org.snapshot()})
            elif self.path == '/api/agent-clear-log':
                state.agent_org.clear_conversations()
                self.respond(200, state.agent_org.snapshot())
            elif self.path == '/api/bot-avatar':
                bot_id = str(payload.get('bot_id') or '')
                fname = str(payload.get('name') or '')
                raw_bytes = base64.b64decode(str(payload.get('data') or ''), validate=True)
                updated_bot = state.agent_org.save_bot_avatar(bot_id, fname, raw_bytes)
                state.audit('agent_bot', 'upload_avatar', detail=f'bot={updated_bot["id"]} file={fname}')
                self.respond(200, {'bot': updated_bot, 'org': state.agent_org.snapshot()})
            elif self.path == '/api/bot-launch':
                bot_id = str(payload.get('bot_id') or '')
                res = state.launch_floating_bot(bot_id, self.server.origin, self.server.token)
                self.respond(200, res)
            elif self.path == '/api/bot-command':
                res = state.run_independent_bot_command(payload)
                self.respond(200, res)
            elif self.path == '/api/bot-score':
                ev = state.agent_org.adjust_bot_score(
                    str(payload.get('bot_id') or ''),
                    str(payload.get('action') or 'praise'),
                    reason=str(payload.get('reason') or ''),
                    actor='user',
                )
                state.audit('agent_bot', f'score_{ev["action"]}', detail=f'bot={ev["bot_id"]} delta={ev["delta"]} score={ev["score"]}')
                snap = state.agent_org.snapshot()
                state.emit('agent-org', snap)
                self.respond(200, {'event': ev, 'org': snap})
            elif self.path == '/api/storage-paths':
                self.respond(200, state.update_storage_paths(payload))
            elif self.path == '/api/storage-manage':
                self.respond(200, state.storage_manage(payload))
            elif self.path == '/api/storage-expand-approve':
                self.respond(200, state.approve_disk_expand(payload))
            elif self.path == '/api/fleet-job':
                group = state.fleet_group()
                if 'id' in payload and 'limit' not in payload:
                    self.respond(200, work_fleet.query(state.config.parent, group=group, job_id=payload['id']))
                elif 'limit' in payload and 'id' not in payload:
                    self.respond(200, work_fleet.query(state.config.parent, group=group, limit=payload['limit']))
                else:
                    raise ValueError('ต้องระบุขอบเขตหรือรหัสงานอย่างใดอย่างหนึ่ง')
            elif self.path == '/api/fleet-create':
                self.respond(200, state.create_group(payload))
            elif self.path == '/api/fleet-broadcast':
                self.respond(200, state.set_group_broadcast(payload.get('group'), payload.get('active', True) is not False))
            elif self.path == '/api/fleet-join':
                self.respond(200, state.join_group(payload.get('group'), payload.get('discovered')))
            elif self.path == '/api/fleet-discover':
                self.respond(200, state.discover_groups(auto_join=payload.get('auto_join') is True))
            elif self.path == '/api/update-download':
                state.updater.start(payload.get('kind'))
                self.respond(202, {'ok': True})
            elif self.path == '/api/update-skip':
                state.skip_update(payload.get('version'))
                self.respond(200, {'ok': True})
            elif self.path == '/api/update-apply':
                result = state.apply_update()
                self.respond(200, result)
                if result.get('restart'):
                    callback = getattr(self.server, 'on_quit', self.server.shutdown)
                    def _delayed_restart_exit():
                        time.sleep(0.35)
                        callback()
                    threading.Thread(target=_delayed_restart_exit, daemon=True).start()
            elif self.path == '/api/pool-token':
                self.respond(200, state.save_pool_token(payload.get('token', '')))
            elif self.path == '/api/open-payment':
                target = state.build_payment_launch_url(payload.get('plan', ''))
                if not BILLING_ENABLED:
                    self.respond(200, {
                        'ok': False,
                        'disabled': True,
                        'opened': False,
                        'url': target,
                        'message': 'ช่วงทดสอบเปิดให้ใช้งานฟรีทั้งหมด — ปิดปุ่มซื้อเครดิตชั่วคราวจนกว่าจะมีการแจ้งอัปเดต',
                    })
                    return
                opened = webbrowser.open(target)
                self.respond(200, {'ok': True, 'disabled': False, 'opened': bool(opened), 'url': target})
            elif self.path == '/api/review':
                state.resolve_review(payload)
                self.respond(200, {'ok': True})
            elif self.path == '/api/minimize' and hasattr(self.server, 'on_minimize'):
                self.server.on_minimize()
                self.respond(200, {'ok': True})
            elif self.path == '/api/fullscreen' and hasattr(self.server, 'on_fullscreen'):
                self.respond(200, self.server.on_fullscreen())
            elif self.path == '/api/resize' and hasattr(self.server, 'on_resize'):
                self.respond(200, self.server.on_resize(payload))
            elif self.path == '/api/quit':
                if state.thread and state.thread.is_alive():
                    raise ValueError('Wait for the current task to finish')
                self.respond(200, {'ok': True})
                callback = getattr(self.server, 'on_quit', self.server.shutdown)
                threading.Thread(target=callback, daemon=True).start()
            else:
                self.respond(404, {'error': 'Not found'})
        except PermissionError as error:
            self.respond(403, {'error': str(error)})
        except (ValueError, TypeError, OSError, KeyError) as error:
            self.respond(400, {'error': str(error)})


def _launch_system_browser(link):
    """Open the local loopback UI URL in the user's default browser without shell interpolation."""
    try:
        if webbrowser.open(link):
            return True
    except Exception:
        pass
    if sys.platform.startswith('linux') and (os.environ.get('DISPLAY') or os.environ.get('WAYLAND_DISPLAY')):
        for candidate in ('xdg-open', 'firefox', 'chromium', 'chromium-browser', 'google-chrome', 'brave-browser', 'vivaldi'):
            exe = shutil.which(candidate)
            if not exe:
                continue
            try:
                subprocess.Popen(
                    [exe, link],
                    start_new_session=True,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
                return True
            except OSError:
                continue
    return False


def _open_browser_fallback(link, reason=None):
    if reason:
        print(f'[PASADHI] Native desktop window unavailable ({reason}).', flush=True)
        print('[PASADHI] Falling back to your system web browser...', flush=True)
    opened = _launch_system_browser(link)
    print(f'PASADHI Work UI: {link}', flush=True)
    if not opened:
        print('Open the URL above in any browser on this machine. Press Ctrl+C to stop.', flush=True)
    else:
        print('Press Ctrl+C to stop PASADHI Work.', flush=True)
    return opened


def main():
    parser = argparse.ArgumentParser(description='PASADHI Work local application')
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument('--no-browser', action='store_true', help='run only the loopback server')
    modes.add_argument('--browser', action='store_true', help='use the system browser')
    modes.add_argument('--android', action='store_true', help='open the installed Android WebView app')
    parser.add_argument('--port', type=int, default=0)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix='pasadhi-work-') as directory:
        with WorkServer(Workspace(Path(directory)), args.port) as server:
            link = f'{server.origin}/#{server.token}'
            if args.no_browser or args.browser or args.android:
                if args.no_browser:
                    print(link, flush=True)
                elif args.android:
                    result = subprocess.run(['/system/bin/am', 'start', '-n',
                                             'online.campong.pasadhi.work/.MainActivity',
                                             '-a', 'android.intent.action.VIEW', '-d', link],
                                            check=True, capture_output=True, text=True)
                    if 'Error' in result.stdout or 'Error' in result.stderr:
                        raise RuntimeError('Install PASADHI Work APK before starting the Termux backend')
                else:
                    _open_browser_fallback(link)
                try:
                    server.serve_forever()
                except KeyboardInterrupt:
                    pass
                return
            try:
                from pasadhi.app.work_window import show
            except Exception as error:
                _open_browser_fallback(link, reason=str(error))
                try:
                    server.serve_forever()
                except KeyboardInterrupt:
                    pass
                return

            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                try:
                    show(server, link, f'PASADHI Work {DESKTOP_VERSION}')
                except Exception as error:
                    stop_event = threading.Event()
                    for attr in ('on_fullscreen', 'on_resize', 'on_minimize'):
                        if hasattr(server, attr):
                            delattr(server, attr)
                    server.on_quit = stop_event.set
                    _open_browser_fallback(link, reason=str(error))
                    try:
                        while not stop_event.is_set():
                            stop_event.wait(0.5)
                    except KeyboardInterrupt:
                        pass
            finally:
                server.shutdown()
                thread.join()
