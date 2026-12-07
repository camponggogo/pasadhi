"""Local offline OCR and PDF-to-Markdown reader for PASADHI Work.

All processing runs 100% locally on the user's machine (zero cloud uploads).
Supports PDF text extraction, scanned PDF OCR, and image OCR to clean Markdown.
"""
from __future__ import annotations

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


def _clean_markdown_text(text: str) -> str:
    """Normalize extracted PDF/OCR text into clean Markdown paragraphs."""
    if not text:
        return ''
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


def _unescape_pdf_literal(raw: bytes) -> str:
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
    try:
        return out.decode('utf-8')
    except UnicodeDecodeError:
        return out.decode('latin-1', 'replace')


def _extract_pdf_text_ops(stream_bytes: bytes) -> str:
    """Extract literal text from PDF BT...ET content streams (pure-Python stdlib fallback)."""
    chunks = []
    # Match TJ arrays [(...) -12 (...)] TJ and simple literal (...) Tj
    for match in re.finditer(rb'\((?:\\.|[^\\()])*\)\s*Tj|\[(.*?)\]\s*TJ', stream_bytes, re.S):
        token = match.group(0)
        if token.endswith(b'TJ') and match.group(1) is not None:
            parts = []
            for lit in re.finditer(rb'\(((?:\\.|[^\\()])*)\)', match.group(1), re.S):
                parts.append(_unescape_pdf_literal(lit.group(1)))
            if parts:
                chunks.append(''.join(parts))
        else:
            lit_m = re.match(rb'\(((?:\\.|[^\\()])*)\)', token, re.S)
            if lit_m:
                chunks.append(_unescape_pdf_literal(lit_m.group(1)))
    return '\n'.join(c for c in chunks if c.strip())


def _pure_python_pdf_pages(pdf_path: Path, max_pages: int) -> list[str]:
    """Zero-dependency stdlib PDF text extraction for standard uncompressed/FlateDecode PDFs."""
    raw = pdf_path.read_bytes()
    streams = []
    for match in re.finditer(rb'stream\r?\n(.*?)\r?\nendstream', raw, re.S):
        blob = match.group(1)
        decoded = None
        try:
            decoded = zlib.decompress(blob)
        except zlib.error:
            if b'BT' in blob and (b'Tj' in blob or b'TJ' in blob):
                decoded = blob
        if decoded and (b'Tj' in decoded or b'TJ' in decoded):
            text = _extract_pdf_text_ops(decoded)
            if text.strip():
                streams.append(text)
                if len(streams) >= max_pages:
                    break
    return streams


def _extract_with_pymupdf(pdf_path: Path, ocr: bool, lang: str, max_pages: int) -> tuple[list[str], str] | None:
    try:
        import fitz  # PyMuPDF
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
