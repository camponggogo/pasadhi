"""Local offline OCR and PDF-to-Markdown reader for PASADHI Work.

All processing runs 100% locally on the user's machine (zero cloud uploads).
Supports PDF text extraction, scanned PDF OCR, and image OCR to clean Markdown.
"""
from __future__ import annotations

import base64
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import zlib

MAX_PDF_BYTES = 32 * 1024 * 1024
MAX_OCR_IMAGE_BYTES = 16 * 1024 * 1024
MAX_PDF_PAGES = 50
OCR_IMAGE_EXTENSIONS = {'.png', '.jpg', '.jpeg', '.webp', '.bmp', '.tif', '.tiff'}
PDF_EXTENSIONS = {'.pdf'}
DOCUMENT_EXTENSIONS = PDF_EXTENSIONS | OCR_IMAGE_EXTENSIONS


def find_tesseract():
    """Locate local Tesseract OCR binary across Windows, Linux, and macOS."""
    which = shutil.which('tesseract')
    if which:
        return which
    if os.name == 'nt':
        for candidate in (
            Path(r'C:\Program Files\Tesseract-OCR\tesseract.exe'),
            Path(r'C:\Program Files (x86)\Tesseract-OCR\tesseract.exe'),
            Path(os.environ.get('LOCALAPPDATA', '')) / 'Programs' / 'Tesseract-OCR' / 'tesseract.exe',
        ):
            if candidate.is_file():
                return str(candidate)
    else:
        for candidate in (
            Path('/usr/bin/tesseract'),
            Path('/usr/local/bin/tesseract'),
            Path('/opt/homebrew/bin/tesseract'),
        ):
            if candidate.is_file():
                return str(candidate)
    return None


def _run_tesseract(image_path: Path, lang: str = 'tha+eng') -> str:
    binary = find_tesseract()
    if not binary:
        return ''
    langs = [lang] if lang == 'eng' else [lang, 'eng']
    for current_lang in langs:
        try:
            proc = subprocess.run(
                [binary, str(image_path), 'stdout', '-l', current_lang, '--oem', '1', '--psm', '3'],
                capture_output=True,
                timeout=60,
                creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0),
            )
            if proc.returncode == 0:
                return proc.stdout.decode('utf-8', 'replace').strip()
        except (OSError, subprocess.SubprocessError):
            continue
    return ''


def _run_rapidocr(image_path: Path) -> str:
    try:
        from rapidocr_onnxruntime import RapidOCR
    except ImportError:
        return ''
    try:
        engine = RapidOCR()
        result, _ = engine(str(image_path))
        if not result:
            return ''
        lines = [str(item[1]).strip() for item in result if isinstance(item, (list, tuple)) and len(item) >= 2 and item[1]]
        return '\n'.join(lines).strip()
    except Exception:
        return ''


def ocr_image_file(image_path: Path, lang: str = 'tha+eng') -> tuple[str, str]:
    """Run local offline OCR on a single image file; returns (text, engine_name)."""
    if not image_path.is_file() or image_path.is_symlink():
        raise ValueError('ไม่พบไฟล์ภาพสำหรับทำ OCR')
    if image_path.stat().st_size > MAX_OCR_IMAGE_BYTES:
        raise ValueError('ไฟล์ภาพสำหรับ OCR ต้องไม่เกิน 16 MB')

    text = _run_tesseract(image_path, lang=lang)
    if text:
        return text, 'tesseract'
    text = _run_rapidocr(image_path)
    if text:
        return text, 'rapidocr'
    return '', 'none'


# Legacy Mac/Windows Thai PUA glyph block used by older Thai PDF exporters
_LEGACY_THAI_PUA = {
    0xF700: '\u0E10',  # THO THAN sans tail -> keep standard Thai
    0xF701: '\u0E34',
    0xF702: '\u0E35',
    0xF703: '\u0E36',
    0xF704: '\u0E37',
    0xF705: '\u0E48',
    0xF706: '\u0E49',
    0xF707: '\u0E4A',
    0xF708: '\u0E4B',
    0xF709: '\u0E4C',
    0xF70A: '\u0E48',
    0xF70B: '\u0E49',
    0xF70C: '\u0E4A',
    0xF70D: '\u0E4B',
    0xF70E: '\u0E4C',
    0xF70F: '\u0E0D',
    0xF710: '\u0E31',
    0xF711: '\u0E4D',
    0xF712: '\u0E47',
    0xF713: '\u0E48',
    0xF714: '\u0E49',
    0xF715: '\u0E4A',
    0xF716: '\u0E4B',
    0xF717: '\u0E4C',
    0xF718: '\u0E38',
    0xF719: '\u0E39',
    0xF71A: '\u0E3A',
}


def _normalize_extracted_text(text: str) -> str:
    """Repair Thai decomposed SARA AM, legacy Thai PUA codes, and HarfBuzz PUA glyph artifacts."""
    if not text:
        return ''
    chars = []
    for ch in text:
        cp = ord(ch)
        if cp in _LEGACY_THAI_PUA:
            chars.append(_LEGACY_THAI_PUA[cp])
        elif 0xE000 <= cp <= 0xF8FF:
            # Strip font-private PUA codepoints (e.g. ReportLab HarfBuzz contextual glyphs) so LLM BPE isn't poisoned
            continue
        elif cp == 0xFFFD or cp == 0x0000:
            continue
        else:
            chars.append(ch)
    out = ''.join(chars)
    # Recompose Thai NIKHAHIT + (optional tone mark) + SARA AA -> SARA AM (\u0e33)
    out = re.sub(r'\u0e4d([\u0e48-\u0e4b])?\u0e32', lambda m: (m.group(1) or '') + '\u0e33', out)
    return out


def _clean_markdown_text(text: str) -> str:
    """Normalize extracted PDF/OCR text into clean Markdown paragraphs."""
    if not text:
        return ''
    text = _normalize_extracted_text(text)
    text = text.replace('\r\n', '\n').replace('\r', '\n')
    lines = [line.rstrip() for line in text.split('\n')]
    cleaned = []
    blank_run = 0
    for line in lines:
        if not line.strip():
            blank_run += 1
            if blank_run <= 1:
                cleaned.append('')
        else:
            blank_run = 0
            cleaned.append(line)
    return '\n'.join(cleaned).strip()


def _unescape_pdf_literal_bytes(raw: bytes) -> bytes:
    out = bytearray()
    i = 0
    n = len(raw)
    while i < n:
        ch = raw[i]
        if ch == 92 and i + 1 < n:  # backslash
            nxt = raw[i + 1]
            mapping = {ord('n'): 10, ord('r'): 13, ord('t'): 9, ord('b'): 8, ord('f'): 12,
                       ord('('): 40, ord(')'): 41, ord('\\'): 92}
            if nxt in mapping:
                out.append(mapping[nxt])
                i += 2
                continue
            if 48 <= nxt <= 55:
                oct_digits = raw[i + 1:i + 4]
                m = re.match(rb'[0-7]{1,3}', oct_digits)
                if m:
                    out.append(int(m.group(0), 8) & 0xFF)
                    i += 1 + len(m.group(0))
                    continue
        out.append(ch)
        i += 1
    return bytes(out)


def _unescape_pdf_literal(raw: bytes, cmap: dict[int, str] | None = None) -> str:
    raw_bytes = _unescape_pdf_literal_bytes(raw)
    if cmap:
        mapped = _decode_pdf_bytes_with_cmap(raw_bytes, cmap)
        if mapped:
            return mapped
    try:
        return raw_bytes.decode('utf-8')
    except UnicodeDecodeError:
        return raw_bytes.decode('latin-1', 'replace')


def _decode_pdf_hex_bytes(hex_bytes: bytes) -> bytes:
    clean = re.sub(rb'\s+', b'', hex_bytes)
    if len(clean) % 2 == 1:
        clean += b'0'
    try:
        return bytes.fromhex(clean.decode('ascii'))
    except ValueError:
        return b''


def _decode_pdf_bytes_with_cmap(raw_bytes: bytes, cmap: dict[int, str]) -> str:
    if not raw_bytes:
        return ''
    if raw_bytes.startswith(b'\xfe\xff'):
        return raw_bytes[2:].decode('utf-16-be', 'replace')
    out = []
    hits = 0
    for b in raw_bytes:
        if b in cmap:
            out.append(cmap[b])
            hits += 1
        elif 32 <= b <= 126 or b in (9, 10, 13):
            out.append(chr(b))
    if hits > 0:
        return ''.join(out)
    # Try 2-byte big-endian CID codes if no 1-byte hits
    if len(raw_bytes) >= 2 and len(raw_bytes) % 2 == 0:
        out2 = []
        hits2 = 0
        for i in range(0, len(raw_bytes), 2):
            code = (raw_bytes[i] << 8) | raw_bytes[i + 1]
            if code in cmap:
                out2.append(cmap[code])
                hits2 += 1
            elif 32 <= code <= 126:
                out2.append(chr(code))
        if hits2 > 0:
            return ''.join(out2)
    return ''


def _parse_tounicode_cmaps(decoded_streams: list[bytes]) -> dict[int, str]:
    """Extract PDF ToUnicode CMap character mappings (bfchar & bfrange) in pure Python."""
    cmap: dict[int, str] = {}
    for blob in decoded_streams:
        if b'begincmap' not in blob and b'beginbfchar' not in blob and b'beginbfrange' not in blob:
            continue
        text = blob.decode('latin-1', 'replace')
        for block in re.finditer(r'beginbfchar\s*(.*?)\s*endbfchar', text, re.S):
            for m in re.finditer(r'<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>', block.group(1)):
                src = int(m.group(1), 16)
                dst_hex = m.group(2)
                if len(dst_hex) >= 4:
                    try:
                        dst = bytes.fromhex(dst_hex).decode('utf-16-be', 'replace').replace('\x00', '')
                        if dst:
                            cmap[src] = dst
                    except ValueError:
                        pass
        for block in re.finditer(r'beginbfrange\s*(.*?)\s*endbfrange', text, re.S):
            for m in re.finditer(r'<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>', block.group(1)):
                start = int(m.group(1), 16)
                end = int(m.group(2), 16)
                dst_start = int(m.group(3), 16)
                if 0 <= end - start <= 1024:
                    for offset in range(end - start + 1):
                        cmap[start + offset] = chr(dst_start + offset)
    return cmap


def _extract_pdf_text_ops(stream_bytes: bytes, cmap: dict[int, str] | None = None) -> str:
    """Extract literal and hex text from PDF BT...ET content streams (pure-Python stdlib fallback)."""
    chunks = []
    # Match TJ arrays [(...) -12 <...>] TJ and simple (...) Tj or <...> Tj
    pattern = re.compile(
        rb'\((?:\\.|[^\\()])*\)\s*Tj|<[0-9A-Fa-f\s]+>\s*Tj|\[(.*?)\]\s*TJ',
        re.S,
    )
    for match in pattern.finditer(stream_bytes):
        token = match.group(0)
        if token.endswith(b'TJ') and match.group(1) is not None:
            parts = []
            for item in re.finditer(rb'\(((?:\\.|[^\\()])*)\)|<([0-9A-Fa-f\s]+)>', match.group(1), re.S):
                if item.group(1) is not None:
                    parts.append(_unescape_pdf_literal(item.group(1), cmap=cmap))
                elif item.group(2) is not None:
                    raw_b = _decode_pdf_hex_bytes(item.group(2))
                    decoded = _decode_pdf_bytes_with_cmap(raw_b, cmap or {}) if cmap else raw_b.decode('utf-8', 'replace')
                    if decoded:
                        parts.append(decoded)
            if parts:
                chunks.append(''.join(parts))
        elif token.lstrip().startswith(b'<'):
            hex_m = re.match(rb'<([0-9A-Fa-f\s]+)>', token.strip(), re.S)
            if hex_m:
                raw_b = _decode_pdf_hex_bytes(hex_m.group(1))
                decoded = _decode_pdf_bytes_with_cmap(raw_b, cmap or {}) if cmap else raw_b.decode('utf-8', 'replace')
                if decoded:
                    chunks.append(decoded)
        else:
            lit_m = re.match(rb'\(((?:\\.|[^\\()])*)\)', token, re.S)
            if lit_m:
                chunks.append(_unescape_pdf_literal(lit_m.group(1), cmap=cmap))
    return '\n'.join(c for c in chunks if c.strip())


def _decompress_pdf_stream(header: bytes, blob: bytes) -> bytes:
    """Decode common stdlib-supported PDF stream filters (ASCII85Decode, FlateDecode)."""
    data = blob.strip(b'\r\n')
    is_a85 = b'/ASCII85Decode' in header or data.endswith(b'~>')
    if is_a85:
        try:
            a85_in = data if data.endswith(b'~>') else data + b'~>'
            data = base64.a85decode(a85_in, adobe=True)
        except Exception:
            pass
    if b'/FlateDecode' in header or not is_a85:
        try:
            return zlib.decompress(data)
        except zlib.error:
            pass
    return data


def _pure_python_pdf_pages(pdf_path: Path, max_pages: int) -> list[str]:
    """Zero-dependency stdlib PDF text extraction supporting FlateDecode, ASCII85, hex strings, and ToUnicode CMaps."""
    raw = pdf_path.read_bytes()
    decoded_streams = []
    for match in re.finditer(rb'<<(.*?)>>\s*stream\r?\n(.*?)endstream|stream\r?\n(.*?)endstream', raw, re.S):
        if match.group(2) is not None:
            header, blob = match.group(1), match.group(2)
        else:
            header, blob = b'', match.group(3)
        decoded_streams.append(_decompress_pdf_stream(header, blob))
    cmap = _parse_tounicode_cmaps(decoded_streams)
    streams = []
    for decoded in decoded_streams:
        if b'BT' in decoded and (b'Tj' in decoded or b'TJ' in decoded):
            text = _extract_pdf_text_ops(decoded, cmap=cmap)
            if text.strip():
                streams.append(text)
                if len(streams) >= max_pages:
                    break
    return streams


def _extract_with_pymupdf(pdf_path: Path, ocr: bool, lang: str, max_pages: int) -> tuple[list[str], str] | None:
    try:
        import pymupdf as fitz  # PyMuPDF (>=1.24 avoids deprecation warning)
    except ImportError:
        try:
            import fitz  # legacy PyMuPDF alias
        except ImportError:
            return None
    pages = []
    used_ocr = False
    with fitz.open(str(pdf_path)) as doc:
        count = min(len(doc), max_pages)
        with tempfile.TemporaryDirectory(prefix='pasadhi-ocr-') as tmp:
            for idx in range(count):
                page = doc[idx]
                text = (page.get_text('text') or '').strip()
                if ocr and len(text) < 20:
                    pix = page.get_pixmap(dpi=200)
                    img_file = Path(tmp) / f'page-{idx + 1}.png'
                    pix.save(str(img_file))
                    ocr_text, engine = ocr_image_file(img_file, lang=lang)
                    if ocr_text:
                        text = ocr_text
                        used_ocr = True
                pages.append(text)
    return pages, ('pymupdf+ocr' if used_ocr else 'pymupdf')


def _extract_with_pypdf(pdf_path: Path, max_pages: int) -> tuple[list[str], str] | None:
    reader_cls = None
    for mod_name in ('pypdf', 'PyPDF2'):
        try:
            mod = __import__(mod_name, fromlist=['PdfReader'])
            reader_cls = mod.PdfReader
            break
        except ImportError:
            continue
    if reader_cls is None:
        return None
    reader = reader_cls(str(pdf_path))
    pages = []
    for page in reader.pages[:max_pages]:
        pages.append((page.extract_text() or '').strip())
    return pages, 'pypdf'


def _extract_with_pdftotext(pdf_path: Path) -> tuple[list[str], str] | None:
    exe = shutil.which('pdftotext')
    if not exe:
        return None
    try:
        proc = subprocess.run(
            [exe, '-layout', str(pdf_path), '-'],
            capture_output=True,
            timeout=60,
            creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0),
        )
        if proc.returncode != 0:
            return None
        raw = proc.stdout.decode('utf-8', 'replace')
        pages = [chunk.strip() for chunk in raw.split('\x0c') if chunk.strip()]
        return pages, 'pdftotext'
    except (OSError, subprocess.SubprocessError):
        return None


def _ocr_pdf_via_pdftoppm(pdf_path: Path, lang: str, max_pages: int) -> tuple[list[str], str] | None:
    ppm = shutil.which('pdftoppm')
    if not ppm:
        return None
    with tempfile.TemporaryDirectory(prefix='pasadhi-pdf-ocr-') as tmp:
        prefix = Path(tmp) / 'page'
        try:
            proc = subprocess.run(
                [ppm, '-png', '-r', '200', '-f', '1', '-l', str(max_pages), str(pdf_path), str(prefix)],
                capture_output=True,
                timeout=120,
                creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0),
            )
            if proc.returncode != 0:
                return None
        except (OSError, subprocess.SubprocessError):
            return None
        images = sorted(Path(tmp).glob('page-*.png'))
        if not images:
            return None
        pages = []
        engine_used = 'ocr'
        for img in images:
            text, eng = ocr_image_file(img, lang=lang)
            if eng != 'none':
                engine_used = f'pdftoppm+{eng}'
            pages.append(text)
        return pages, engine_used


def pdf_to_markdown(pdf_path: Path, *, ocr: bool = True, lang: str = 'tha+eng', max_pages: int = MAX_PDF_PAGES) -> dict:
    """Convert a local PDF file into structured Markdown (with automatic OCR fallback for scanned pages)."""
    pdf_path = Path(pdf_path)
    if not pdf_path.is_file() or pdf_path.is_symlink():
        raise ValueError('ไม่พบไฟล์ PDF ที่ระบุ')
    size = pdf_path.stat().st_size
    if size <= 0 or size > MAX_PDF_BYTES:
        raise ValueError('ไฟล์ PDF ต้องมีขนาดไม่เกิน 32 MB')
    with pdf_path.open('rb') as handle:
        header = handle.read(5)
    if header != b'%PDF-':
        raise ValueError('ไฟล์ที่เลือกไม่ใช่รูปแบบ PDF ที่ถูกต้อง')

    max_pages = max(1, min(int(max_pages), MAX_PDF_PAGES))
    pages = None
    engine = 'stdlib-pdf'

    for extractor in (
        lambda: _extract_with_pymupdf(pdf_path, ocr=ocr, lang=lang, max_pages=max_pages),
        lambda: _extract_with_pypdf(pdf_path, max_pages=max_pages),
        lambda: _extract_with_pdftotext(pdf_path),
    ):
        result = extractor()
        if result is not None:
            pages, engine = result
            break

    if pages is None:
        pages = _pure_python_pdf_pages(pdf_path, max_pages=max_pages)
        engine = 'stdlib-pdf'

    # If pages had almost no selectable text (scanned PDF), try pdftoppm + OCR.
    non_empty_chars = sum(len(p.strip()) for p in pages)
    if ocr and non_empty_chars < 20 and 'ocr' not in engine:
        ocr_res = _ocr_pdf_via_pdftoppm(pdf_path, lang=lang, max_pages=max_pages)
        if ocr_res is not None and any(p.strip() for p in ocr_res[0]):
            pages, engine = ocr_res

    title = pdf_path.stem.replace('_', ' ').replace('-', ' ').strip() or pdf_path.name
    sections = [
        f'# {title}',
        '',
        f'> Source: `{pdf_path.name}` · Pages: {max(1, len(pages))} · Engine: `{engine}`',
        '',
    ]
    if not any(p.strip() for p in pages):
        sections.append(
            '> ไม่พบข้อความที่ดึงได้จาก PDF นี้ (อาจเป็นไฟล์สแกนภาพ) — '
            'ติดตั้ง Tesseract OCR (`tesseract-ocr` + `tha`) หรือ `pip install pymupdf rapidocr-onnxruntime` '
            'เพื่อเปิดใช้งาน OCR ภาษาไทย/อังกฤษแบบออฟไลน์'
        )
    else:
        for idx, page_text in enumerate(pages, start=1):
            cleaned = _clean_markdown_text(page_text)
            if not cleaned:
                continue
            sections.append(f'## Page {idx}')
            sections.append('')
            sections.append(cleaned)
            sections.append('')

    markdown = '\n'.join(sections).strip() + '\n'
    return {
        'filename': pdf_path.name,
        'pages': len(pages),
        'engine': engine,
        'markdown': markdown,
    }


def image_to_markdown(image_path: Path, *, lang: str = 'tha+eng') -> dict:
    """Convert a local image file into Markdown via local offline OCR."""
    image_path = Path(image_path)
    if image_path.suffix.lower() not in OCR_IMAGE_EXTENSIONS:
        raise ValueError('รองรับไฟล์ภาพ PNG, JPG, WebP, BMP หรือ TIFF สำหรับ OCR')
    text, engine = ocr_image_file(image_path, lang=lang)
    title = image_path.stem.replace('_', ' ').replace('-', ' ').strip() or image_path.name
    cleaned = _clean_markdown_text(text)
    if not cleaned:
        cleaned = (
            '> ไม่พบข้อความจาก OCR บนภาพนี้ (หรือยังไม่ได้ติดตั้ง Tesseract OCR / RapidOCR บนเครื่อง) — '
            'ติดตั้ง Tesseract (`winget install UB-Mannheim.TesseractOCR` / `sudo apt install tesseract-ocr tesseract-ocr-tha` / `brew install tesseract-lang`) '
            'หรือแนบภาพให้โมเดล Vision โดยตรง'
        )
    markdown = f'# {title}\n\n> Source: `{image_path.name}` · OCR Engine: `{engine}`\n\n{cleaned}\n'
    return {
        'filename': image_path.name,
        'pages': 1,
        'engine': engine,
        'markdown': markdown,
    }


def document_to_markdown(path: Path, *, ocr: bool = True, lang: str = 'tha+eng', max_pages: int = MAX_PDF_PAGES) -> dict:
    """Unified entry point converting PDF or image files to Markdown locally."""
    path = Path(path)
    suffix = path.suffix.lower()
    if suffix in PDF_EXTENSIONS:
        return pdf_to_markdown(path, ocr=ocr, lang=lang, max_pages=max_pages)
    if suffix in OCR_IMAGE_EXTENSIONS:
        return image_to_markdown(path, lang=lang)
    raise ValueError('รองรับเฉพาะไฟล์ PDF หรือภาพ (PNG, JPG, WebP, BMP, TIFF)')
