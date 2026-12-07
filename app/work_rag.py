"""Local Offline RAG VectorDB for PASADHI VPS (SQLite + 512-dim Hybrid Sparse/Dense Vectors).

Runs 100% locally inside PASADHI VPS with zero cloud APIs and zero external database daemon.
Supports Thai & English semantic chunking, cosine similarity retrieval, PDF/OCR ingestion,
and knowledge base analytics.
"""
from __future__ import annotations

from collections import Counter
from hashlib import sha256
import json
import math
from pathlib import Path
import re
import sqlite3
import time

from . import work_ocr

VECTOR_DIM = 512
CHUNK_SIZE = 720
CHUNK_OVERLAP = 120
MAX_DOC_CHARS = 400_000
MAX_DOCUMENTS = 500


def _db_path(config_dir: Path) -> Path:
    folder = Path(config_dir) / 'rag'
    if folder.is_symlink():
        raise ValueError('โฟลเดอร์ RAG VectorDB ต้องไม่เป็น Symlink')
    folder.mkdir(parents=True, exist_ok=True)
    db = folder / 'pasadhi-rag.sqlite3'
    if db.is_symlink():
        raise ValueError('ไฟล์ RAG VectorDB ต้องไม่เป็น Symlink')
    return db


def _connect(config_dir: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(str(_db_path(config_dir)), timeout=15)
    conn.row_factory = sqlite3.Row
    conn.execute('PRAGMA foreign_keys = ON')
    conn.execute('PRAGMA journal_mode = WAL')
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS documents (
            id TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            source TEXT NOT NULL,
            tags TEXT NOT NULL DEFAULT '',
            content_hash TEXT NOT NULL UNIQUE,
            char_count INTEGER NOT NULL,
            chunk_count INTEGER NOT NULL,
            created_at INTEGER NOT NULL
        );
        CREATE TABLE IF NOT EXISTS chunks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            doc_id TEXT NOT NULL,
            chunk_index INTEGER NOT NULL,
            text TEXT NOT NULL,
            vector_json TEXT NOT NULL,
            norm REAL NOT NULL,
            FOREIGN KEY (doc_id) REFERENCES documents(id) ON DELETE CASCADE
        );
        CREATE INDEX IF NOT EXISTS idx_chunks_doc_id ON chunks(doc_id);
        """
    )
    return conn


def _tokenize(text: str) -> list[str]:
    lowered = re.sub(r'\s+', ' ', (text or '').lower()).strip()
    words = re.findall(r'[a-z0-9_]{2,}|[\u0e00-\u0e7f]{2,}', lowered)
    tokens = list(words)
    # Overlapping 3-char grams give high recall for Thai phrases (which have no word spaces) and English stems.
    for word in words:
        if len(word) >= 3:
            limit = min(len(word) - 2, 60)
            for i in range(limit):
                tokens.append(word[i:i + 3])
    return tokens


def _vectorize(text: str) -> tuple[dict[str, float], float]:
    counts = Counter()
    for tok in _tokenize(text):
        digest = sha256(tok.encode('utf-8')).digest()
        bucket = str(int.from_bytes(digest[:2], 'little') % VECTOR_DIM)
        weight = 1.6 if len(tok) > 3 else 1.0
        counts[bucket] += weight
    if not counts:
        return {}, 0.0
    vec = {k: round(1.0 + math.log(v), 4) for k, v in counts.items()}
    norm = math.sqrt(sum(val * val for val in vec.values()))
    return vec, norm


def _cosine(vec_a: dict[str, float], norm_a: float, vec_b: dict[str, float], norm_b: float) -> float:
    if norm_a <= 0.0 or norm_b <= 0.0:
        return 0.0
    if len(vec_a) > len(vec_b):
        vec_a, vec_b = vec_b, vec_a
    dot = sum(val * vec_b.get(k, 0.0) for k, val in vec_a.items())
    return dot / (norm_a * norm_b)


def _chunk_text(text: str) -> list[str]:
    cleaned = re.sub(r'\r\n?', '\n', (text or '').strip())
    if not cleaned:
        return []
    if len(cleaned) <= CHUNK_SIZE:
        return [cleaned]
    chunks = []
    start = 0
    n = len(cleaned)
    while start < n:
        end = min(n, start + CHUNK_SIZE)
        if end < n:
            split = cleaned.rfind('\n', start + CHUNK_SIZE // 2, end)
            if split == -1:
                split = cleaned.rfind(' ', start + CHUNK_SIZE // 2, end)
            if split > start:
                end = split
        piece = cleaned[start:end].strip()
        if piece:
            chunks.append(piece)
        if end >= n:
            break
        start = max(end - CHUNK_OVERLAP, start + 1)
    return chunks


def ingest_text(
    config_dir: Path,
    *,
    title: str,
    content: str,
    source: str = 'manual',
    tags: str = '',
) -> dict:
    """Chunk, vectorize, and store knowledge into the local SQLite RAG VectorDB."""
    clean_title = (title or '').strip()[:160]
    clean_content = (content or '').strip()
    if not clean_title:
        raise ValueError('กรุณาระบุชื่อเอกสารหรือหัวข้อความรู้ที่จะบันทึกเข้า RAG')
    if not clean_content:
        raise ValueError('กรุณาระบุเนื้อหาที่จะบันทึกเข้า RAG VectorDB')
    if len(clean_content) > MAX_DOC_CHARS:
        clean_content = clean_content[:MAX_DOC_CHARS]
    clean_source = (source or 'manual').strip()[:160]
    clean_tags = ', '.join(t.strip()[:40] for t in str(tags or '').split(',') if t.strip())[:240]
    content_hash = sha256(clean_content.encode('utf-8')).hexdigest()

    chunks = _chunk_text(clean_content)
    if not chunks:
        raise ValueError('ไม่พบข้อความที่สามารถสร้างเวกเตอร์ได้')

    now = int(time.time())
    with _connect(config_dir) as conn:
        existing = conn.execute(
            'SELECT id, title, source, tags, char_count, chunk_count, created_at FROM documents WHERE content_hash = ?',
            (content_hash,),
        ).fetchone()
        if existing is not None:
            return {
                'id': existing['id'],
                'title': existing['title'],
                'source': existing['source'],
                'tags': existing['tags'],
                'char_count': existing['char_count'],
                'chunk_count': existing['chunk_count'],
                'created_at': existing['created_at'],
                'duplicate': True,
            }
        total_docs = conn.execute('SELECT COUNT(*) FROM documents').fetchone()[0]
        if total_docs >= MAX_DOCUMENTS:
            raise ValueError(f'RAG VectorDB เก็บเอกสารได้สูงสุด {MAX_DOCUMENTS} รายการ (ลบเอกสารเก่าก่อนเพิ่มใหม่)')

        doc_id = 'rag_' + sha256(f'{clean_title}:{content_hash}:{now}'.encode('utf-8')).hexdigest()[:14]
        conn.execute(
            'INSERT INTO documents (id, title, source, tags, content_hash, char_count, chunk_count, created_at) '
            'VALUES (?, ?, ?, ?, ?, ?, ?, ?)',
            (doc_id, clean_title, clean_source, clean_tags, content_hash, len(clean_content), len(chunks), now),
        )
        rows = []
        for idx, chunk in enumerate(chunks):
            vec, norm = _vectorize(chunk)
            rows.append((doc_id, idx, chunk, json.dumps(vec, separators=(',', ':')), norm))
        conn.executemany(
            'INSERT INTO chunks (doc_id, chunk_index, text, vector_json, norm) VALUES (?, ?, ?, ?, ?)',
            rows,
        )
    return {
        'id': doc_id,
        'title': clean_title,
        'source': clean_source,
        'tags': clean_tags,
        'char_count': len(clean_content),
        'chunk_count': len(chunks),
        'created_at': now,
        'duplicate': False,
    }


def ingest_file(config_dir: Path, file_path: Path, *, title: str = '', tags: str = '') -> dict:
    """Ingest a local text/markdown/code file or PDF/image (via offline OCR) into RAG VectorDB."""
    path = Path(file_path)
    if not path.is_file() or path.is_symlink():
        raise ValueError('ไม่พบไฟล์ที่จะนำเข้าสู่ RAG VectorDB')
    suffix = path.suffix.lower()
    if suffix in work_ocr.DOCUMENT_EXTENSIONS:
        res = work_ocr.document_to_markdown(path)
        content = res['markdown']
        source = f'ocr:{path.name} ({res["engine"]})'
    else:
        raw = path.read_bytes()
        if len(raw) > MAX_DOC_CHARS * 2 or b'\0' in raw:
            raise ValueError('รองรับไฟล์ข้อความ UTF-8, Markdown, โค้ด, PDF หรือภาพสำหรับ OCR')
        content = raw.decode('utf-8', 'replace')
        source = f'file:{path.name}'
    return ingest_text(config_dir, title=title or path.name, content=content, source=source, tags=tags)


def query(config_dir: Path, query_text: str, *, top_k: int = 5) -> list[dict]:
    """Semantic vector search across all learned chunks in the local RAG VectorDB."""
    q_text = (query_text or '').strip()
    if not q_text:
        return []
    top_k = max(1, min(int(top_k), 20))
    q_vec, q_norm = _vectorize(q_text)
    if q_norm <= 0.0:
        return []
    q_lower = q_text.lower()

    with _connect(config_dir) as conn:
        rows = conn.execute(
            """
            SELECT c.doc_id, c.chunk_index, c.text, c.vector_json, c.norm,
                   d.title, d.source, d.tags
            FROM chunks c
            JOIN documents d ON d.id = c.doc_id
            """
        ).fetchall()

    scored = []
    for row in rows:
        try:
            c_vec = json.loads(row['vector_json'])
        except ValueError:
            continue
        score = _cosine(q_vec, q_norm, c_vec, float(row['norm'] or 0.0))
        if q_lower in row['text'].lower() or q_lower in row['title'].lower():
            score = min(1.0, score + 0.18)
        if score >= 0.06:
            scored.append((
                round(score, 4),
                {
                    'doc_id': row['doc_id'],
                    'title': row['title'],
                    'source': row['source'],
                    'tags': row['tags'],
                    'chunk_index': row['chunk_index'],
                    'score': round(score, 4),
                    'text': row['text'],
                },
            ))
    scored.sort(key=lambda pair: pair[0], reverse=True)
    return [item for _, item in scored[:top_k]]


def list_documents(config_dir: Path) -> list[dict]:
    with _connect(config_dir) as conn:
        rows = conn.execute(
            'SELECT id, title, source, tags, char_count, chunk_count, created_at '
            'FROM documents ORDER BY created_at DESC LIMIT 200'
        ).fetchall()
    return [dict(row) for row in rows]


def delete_document(config_dir: Path, doc_id: str) -> bool:
    if not isinstance(doc_id, str) or not re.fullmatch(r'rag_[a-f0-9]{14}', doc_id.strip()):
        raise ValueError('รหัสเอกสาร RAG ไม่ถูกต้อง')
    with _connect(config_dir) as conn:
        cur = conn.execute('DELETE FROM documents WHERE id = ?', (doc_id.strip(),))
        return cur.rowcount > 0


def analyze(config_dir: Path) -> dict:
    """Analyze the local RAG VectorDB: counts, sources, storage footprint, and top recurring concepts."""
    db = _db_path(config_dir)
    with _connect(config_dir) as conn:
        doc_count, total_chars, chunk_total = conn.execute(
            'SELECT COUNT(*), COALESCE(SUM(char_count), 0), COALESCE(SUM(chunk_count), 0) FROM documents'
        ).fetchone()
        source_rows = conn.execute(
            'SELECT source, COUNT(*) AS cnt FROM documents GROUP BY source ORDER BY cnt DESC LIMIT 12'
        ).fetchall()
        sample_chunks = conn.execute(
            'SELECT text FROM chunks ORDER BY id DESC LIMIT 200'
        ).fetchall()
        docs = conn.execute(
            'SELECT id, title, source, tags, char_count, chunk_count, created_at '
            'FROM documents ORDER BY created_at DESC LIMIT 50'
        ).fetchall()

    stop = {
        'the', 'and', 'for', 'with', 'that', 'this', 'from', 'are', 'was', 'were',
        'have', 'has', 'not', 'but', 'you', 'your', 'page', 'source', 'http', 'https',
    }
    term_counts = Counter()
    for row in sample_chunks:
        for tok in re.findall(r'[a-z][a-z0-9_-]{2,}|[\u0e00-\u0e7f]{3,}', row['text'].lower()):
            if tok not in stop:
                term_counts[tok] += 1

    db_bytes = db.stat().st_size if db.is_file() else 0
    return {
        'documents_count': int(doc_count or 0),
        'chunks_count': int(chunk_total or 0),
        'total_chars': int(total_chars or 0),
        'vector_dim': VECTOR_DIM,
        'db_bytes': db_bytes,
        'sources': [{'source': r['source'], 'count': int(r['cnt'])} for r in source_rows],
        'top_keywords': [{'term': term, 'count': count} for term, count in term_counts.most_common(12)],
        'documents': [dict(d) for d in docs],
    }
