"""Generate the curated PASADHI v1.1.0 Hybrid Number-System Technical White Paper PDF."""
from pathlib import Path
from xml.sax.saxutils import escape

import pymupdf
from reportlab.lib.colors import HexColor, white
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import Paragraph, Table, TableStyle

ROOT = Path(__file__).resolve().parents[1]
PDF_PATH = ROOT / 'paper' / 'PASADHI-v1.1-White-Paper.pdf'
PREVIEW_DIR = Path(r'C:\Users\campong\.gemini\antigravity\brain\6c17720e-cf74-45ec-b9da-23efe0e45e06\scratch\v1-1-paper-preview')

INK = HexColor('#1b182e')
DIM = HexColor('#504c68')
ACCENT = HexColor('#492d7c')
ACCENT_MID = HexColor('#7452ad')
ACCENT_SOFT = HexColor('#9d83c7')
LINE = HexColor('#d4cde4')
PALE = HexColor('#efeaf8')
ROW_ALT = HexColor('#f9f7fd')
LEFT = 46
COL = 520
TOTAL_PAGES = 4


def draw_p(c, text, y, size=10.0, leading=13.7, color=INK, font='Times-Roman', x=LEFT, width=COL):
    st = ParagraphStyle('body', fontName=font, fontSize=size, leading=leading, textColor=color)
    para = Paragraph(text, st)
    _, h = para.wrap(width, 792)
    para.drawOn(c, x, y - h)
    return y - h


def draw_header(c, title, kicker):
    c.setFillColor(ACCENT)
    c.setFont('Helvetica-Bold', 8.8)
    c.drawString(LEFT, 754, 'PASADHI RESEARCH & ENGINEERING')
    c.setFillColor(DIM)
    c.setFont('Helvetica', 8)
    c.drawRightString(LEFT + COL, 754, 'TECHNICAL WHITE PAPER  /  V1.1.0')
    c.setStrokeColor(LINE)
    c.setLineWidth(0.8)
    c.line(LEFT, 742, LEFT + COL, 742)
    y = draw_p(c, kicker, 725, 8.3, 10.5, ACCENT, 'Helvetica-Bold') - 6
    return draw_p(c, title, y, 22.0, 25.5, INK, 'Times-Bold') - 10


def draw_footer(c, page_num):
    c.setStrokeColor(LINE)
    c.setLineWidth(0.7)
    c.line(LEFT, 44, LEFT + COL, 44)
    c.setFont('Helvetica', 8)
    c.setFillColor(DIM)
    c.drawString(LEFT, 29, 'PASADHI v1.1.0 HYBRID CORE  /  6 DECEMBER 2026  /  MIT OPEN CORE')
    c.drawRightString(LEFT + COL, 29, f'{page_num} / {TOTAL_PAGES}')
    c.showPage()


def draw_section(c, title, y):
    return draw_p(c, title, y, 11.8, 14.8, ACCENT, 'Times-Bold') - 4


def draw_table(c, rows, widths, y, font_size=7.9, leading=10.3):
    style = ParagraphStyle('cell', fontName='Helvetica', fontSize=font_size, leading=leading, textColor=INK)
    data = [[Paragraph(('<b>' + escape(cell) + '</b>') if i == 0 else escape(cell), style)
             for cell in row] for i, row in enumerate(rows)]
    tbl = Table(data, colWidths=widths, hAlign='LEFT')
    tbl.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), PALE),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [white, ROW_ALT]),
        ('LINEBELOW', (0, 0), (-1, 0), 0.75, ACCENT_MID),
        ('LINEBELOW', (0, -1), (-1, -1), 0.7, LINE),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('TOPPADDING', (0, 0), (-1, -1), 4.0),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4.0),
        ('LEFTPADDING', (0, 0), (-1, -1), 5),
        ('RIGHTPADDING', (0, 0), (-1, -1), 5),
    ]))
    _, h = tbl.wrap(COL, 800)
    tbl.drawOn(c, LEFT, y - h)
    return y - h


def draw_bars(c, y, title, items, max_val, step, fmt):
    y = draw_p(c, title, y, 10.4, 13.2, ACCENT, 'Times-Bold') - 5
    chart_left = LEFT + 124
    span = 334
    for i, (label, val, highlight) in enumerate(items):
        yy = y - i * 16.5
        c.setFillColor(INK)
        c.setFont('Helvetica-Bold' if highlight else 'Helvetica', 7.9)
        c.drawString(LEFT, yy - 8, label)
        c.setFillColor(ACCENT if highlight else ACCENT_SOFT)
        bar_w = max(2.0, span * val / max_val)
        c.roundRect(chart_left, yy - 10.5, bar_w, 9.0, 2, fill=1, stroke=0)
        c.setFillColor(INK if highlight else DIM)
        c.setFont('Helvetica-Bold' if highlight else 'Helvetica', 7.8)
        c.drawString(chart_left + bar_w + 5, yy - 8.0, fmt(val))
    y -= len(items) * 16.5
    c.setStrokeColor(LINE)
    c.setLineWidth(0.7)
    c.line(chart_left, y, chart_left + span, y)
    c.setFont('Helvetica', 7.0)
    c.setFillColor(DIM)
    for tick in range(0, int(max_val) + 1, step):
        x = chart_left + tick / max_val * span
        c.line(x, y, x, y - 3.5)
        c.drawCentredString(x, y - 11.5, str(tick))
    return y - 20


def build():
    PDF_PATH.parent.mkdir(parents=True, exist_ok=True)
    c = Canvas(str(PDF_PATH), pagesize=(612, 792), pageCompression=1)
    c.setTitle('PASADHI v1.1 Hybrid Number-System Core White Paper')
    c.setAuthor('PASADHI Project')

    # ---------------- PAGE 1 ----------------
    y = draw_header(c, 'PASADHI v1.1: Hybrid Number-System Core', '01  /  EXECUTIVE SUMMARY AND LAYER ALLOCATION')
    y = draw_p(c, 'Combining Fixed-Point Sexagesimal (60^4), Bit-Sliced Trit (POPCNT/LUT-5), and Binary PQC for legacy and modern CPUs', y, 11.0, 14.6, DIM) - 9
    y = draw_p(
        c,
        '<b>Core thesis.</b> Binary hardware (x86-64 / ARM) excels at native 2-state arithmetic and SIMD, yet different layers of a distributed local-AI pool suffer from distinct bottlenecks: floating-point drift during resource splitting (L3), memory-bandwidth starvation on old 3-8 MB L3 caches (L4), and strict binary standards for post-quantum cryptography (L1/L2/L5). <b>PASADHI v1.1.0</b> pairs each layer with both its optimal <i>programming language</i> and its optimal <i>number system</i> — verified end-to-end on real hardware with zero external native dependencies.',
        y, 9.7, 13.4
    ) - 10

    y = draw_section(c, '1. Implemented Hybrid Number-System Matrix (v1.1.0)', y)
    y = draw_table(c, [
        ['Layer & Role', 'Language', 'Number System', 'Implemented Engine & Measured Advantage'],
        ['L3 Scheduler, Quotas & Impact Accounting', 'Rust (std-only)', 'Fixed-Point Sexagesimal (i64 x 60^4)', 'pasadhi-core (sexa-split, budget): zero drift on 2,3,4,5,6,10,12,15,20,30,60 workers; 3.1x-3.6x faster than f64; i128 overflow-safe.'],
        ['L4 Private Chat Recall & Routing', 'Rust (std-only)', 'Bit-Sliced Trit (512 trits = 128 B)', 'pasadhi-core (trit-recall) + work_memory.py: bitwise AND/OR + POPCNT over RAM-only pipe; supports unspaced Thai & English.'],
        ['L4 Low-RAM / Legacy Matrix Kernels', 'C++20 (-O3)', 'Balanced Ternary Trit (LUT-5 / POPCNT)', 'pasadhi-kernel: 4x-5x less RAM than INT8 (fits old L3 cache); LUT-5 beats INT8 on SSE2; POPCNT hits 119.7 GOPS (5.3x AVX2 INT8).'],
        ['L4 Standard & Thai LLM Inference', 'C++20 + Ollama VPS', 'Binary (f32 / int8 / Q4_K_M)', 'Preserves full model quality for 20 offline VPS models including OpenThaiGPT, Typhoon, Pathumma, ThaiLLM, and THaLLE.'],
        ['L1/L2/L5 PQC Transport & .psdi Vault', 'Go 1.27 (GOGC=50)', 'Binary (stdlib crypto/mlkem)', 'TLS 1.3 X25519MLKEM768 mTLS, ML-KEM-768 + AES-256-GCM envelopes & RAM-only .psdi vaults; 23.6% lower Go queue peak RAM.'],
    ], [104, 72, 108, 236], y, font_size=7.6, leading=9.9) - 11

    y = draw_section(c, '2. Why a single non-binary base fails on real CPUs', y)
    y = draw_p(
        c,
        'Naive software emulation of non-binary bases pays a steep ALU penalty on binary silicon. Our live Intel Core i7-8550U measurements prove that: (a) naive Base-3 unpacking (<b>div/mod 3</b>) runs <b>4.2x slower than INT8</b> on SSE2; (b) digit-wise Base-60 arrays run <b>20x-25x slower</b> than Fixed-Point Sexagesimal <b>i64 x 60^4</b>; and (c) Base-60 6-bit matrix packing runs <b>3.3x-6.2x slower than INT8</b> while saving only 25% RAM. By restricting Sexagesimal to native-integer fixed-point L3 scheduling, Trit to bitwise POPCNT/LUT-5 L4 workloads, and Binary to PQC and standard LLMs, v1.1.0 captures every gain with zero emulation penalty.',
        y, 9.6, 13.2
    )
    assert y > 52, f'Page 1 overflow: {y}'
    draw_footer(c, 1)

    # ---------------- PAGE 2 ----------------
    y = draw_header(c, 'Legacy &amp; modern CPU benchmarks', '02  /  EMPIRICAL BINARY VS TRIT VS SEXAGESIMAL MEASUREMENTS')
    y = draw_p(
        c,
        'All kernel benchmarks ran single-threaded on an Intel Core i7-8550U (8 MB L3 cache) compiled under two targets: <b>SSE2-only (-march=x86-64)</b> simulating 2006-2012 legacy PCs without AVX2, and <b>AVX2+POPCNT (-march=native)</b> representing 2013-2019 office PCs. Every output was verified for zero arithmetic mismatch against reference implementations.',
        y, 9.5, 13.0
    ) - 9

    y = draw_section(c, '3. L3 Resource / Quota Splitting (1,000,000 splits across divisors of 60)', y)
    y = draw_table(c, [
        ['Scheduler Arithmetic', 'SSE2 (2006-2012)', 'AVX2 (2013-2019)', 'Exactness / Drift', 'v1.1 Verdict'],
        ['IEEE-754 double (f64)', '14.13 ms', '18.58 ms', 'Drift 1.817e-10 (imperfect)', 'Replaced in L3'],
        ['Base-60 Digit-wise (BCS array)', '92.43 ms', '129.63 ms', '0 drift (exact)', 'Rejected (20x slower)'],
        ['Fixed-Point Sexagesimal (i64 x 60^4)', '4.59 ms', '5.17 ms', '0 drift (100% exact)', 'Adopted in pasadhi-core'],
    ], [148, 82, 82, 114, 94], y, font_size=7.7, leading=10.0) - 10

    y = draw_section(c, '4. L4 LLM-Decode GEMV (4096 x 4096 weights, single-thread CPU)', y)
    y = draw_table(c, [
        ['Kernel Representation', 'Weight RAM', 'SSE2 (ms / GOPS)', 'AVX2 (ms / GOPS)', 'v1.1 Role'],
        ['FP32 (32 bits/wt)', '64.00 MiB', '20.81 ms / 1.61', '20.56 ms / 1.63', 'Reference / high precision'],
        ['INT8 (8 bits/wt)', '16.00 MiB', '3.87 ms / 8.67', '1.48 ms / 22.66', 'Standard & Thai LLM baseline'],
        ['Sexa 6-bit packed (6.0 b/wt)', '12.00 MiB', '13.54 ms / 2.48', '4.82 ms / 6.96', 'Not used in L4 (3.3x slower)'],
        ['Sexa Base-60 div/mod (6.0 b/wt)', '12.00 MiB', '18.06 ms / 1.86', '9.11 ms / 3.68', 'Not used in L4 (6.2x slower)'],
        ['Trit Base-3 naive (1.6 b/wt)', '3.20 MiB', '16.40 ms / 2.05', '6.42 ms / 5.23', 'Not used (div/mod 3 penalty)'],
        ['Trit Base-3 LUT-5 (1.6 b/wt)', '3.20 MiB', '3.15 ms / 10.64', '3.44 ms / 9.74', 'Adopted: legacy SSE2 & 5x RAM cut'],
        ['Trit x Trit POPCNT (2.0 b/wt)', '4.00 MiB', '0.63 ms / 53.19', '0.28 ms / 119.71', 'Adopted: L4 recall & ternary kernel'],
    ], [132, 62, 92, 92, 142], y, font_size=7.4, leading=9.8) - 12

    y = draw_bars(
        c, y,
        'Fig. 1. Weight memory footprint at 4096 x 4096 (MiB, lower fits legacy 3-8 MB L3 cache)',
        [('Trit LUT-5 (1.6b, 5x < INT8)', 3.20, True), ('Trit POPCNT (2.0b, 4x < INT8)', 4.00, True),
         ('Sexa 6-bit (6.0b)', 12.00, False), ('INT8 (8.0b)', 16.00, False), ('FP32 (32.0b)', 64.00, False)],
        64, 16, lambda v: f'{v:.2f} MiB'
    ) - 4

    y = draw_bars(
        c, y,
        'Fig. 2. Throughput on AVX2 office CPU at 4096 x 4096 (GOPS, higher is better)',
        [('Trit x Trit POPCNT (v1.1)', 119.71, True), ('INT8 AVX2 (v1.1)', 22.66, True),
         ('Trit LUT-5 scalar', 9.74, False), ('Sexa 6-bit packed', 6.96, False), ('FP32 baseline', 1.63, False)],
        125, 25, lambda v: f'{v:.2f} GOPS'
    )
    assert y > 50, f'Page 2 overflow: {y}'
    draw_footer(c, 2)

    # ---------------- PAGE 3 ----------------
    y = draw_header(c, 'Post-quantum security &amp; Thai LLM VPS', '03  /  CRYPTOGRAPHY, TRIT MEMORY RECALL, AND OFFLINE AI')
    y = draw_section(c, '5. Post-quantum transport and RAM-only Trit private memory', y)
    y = draw_p(
        c,
        'PASADHI v1.1.0 retains strict binary post-quantum cryptography in tuned Go (<b>GOGC=50</b>, -23.6% queue RAM, 673 ms p95): fresh <b>TLS 1.3 X25519MLKEM768</b> mutual TLS with peer allowlists, optional per-hop <b>ML-KEM-768 + HKDF-SHA-256 + AES-256-GCM</b> payload envelopes, and <b>.psdi</b> encrypted directory/memory vaults (backward-compatible with .psdx) [2].',
        y, 9.6, 13.1
    ) - 8
    y = draw_p(
        c,
        '<b>Upgrade in v1.1.0 — Rust Bit-Sliced Trit Recall for Private Chat Memory.</b> Opt-in per-workspace chat memory (<b>private-chat-memory/&lt;sha256&gt;.psdi</b>, max 32 entries, off by default, offline VPS only) now invokes <b>pasadhi-core trit-recall</b> over a bounded RAM-only stdin/stdout pipe (1 MiB cap, zero disk temp files). Each Thai or English message is projected via character trigrams into a <b>512-trit bit-sliced signature (128 bytes)</b> and scored via hardware <b>POPCNT</b> cosine similarity. Workspace file tools remain disabled whenever private memory is active, with automatic fallback to Python trigram cosine when the native binary is absent.',
        y, 9.6, 13.1
    ) - 10

    y = draw_section(c, '6. Hardened offline Docker/Ollama VPS &amp; Thai LLM catalog', y)
    y = draw_p(
        c,
        'All 20 allowlisted VPS models run inside hardened containers (<b>--network none</b>, <b>--read-only</b>, <b>--cap-drop ALL</b>, <b>OLLAMA_NO_CLOUD=1</b>) with live share-quota revocation. Alongside 12 global models (Gemma 3, Qwen3, DeepSeek R1, Llama 3.2, Phi-4 Mini, Mistral, gpt-oss:20b), v1.1.0 ships 8 verified Thai LLM entries across all 5 major Thai open-weight families:',
        y, 9.5, 13.0
    ) - 8

    y = draw_table(c, [
        ['Thai LLM Family', 'Allowlisted Catalog Tag (app/work_vps.py)', 'Size / Quant', 'Focus'],
        ['OpenThaiGPT / OpenThai', 'openthai/openthai-1.5-7b:latest', '7B (Ollama)', 'General Thai-English'],
        ['OpenThaiGPT (GGUF)', 'hf.co/openthaigpt/openthaigpt1.5-7b-instruct-GGUF:Q4_K_M', '4.7 GB (7B Q4_K_M)', 'Local instruction'],
        ['Typhoon 2.1 (SCB 10X)', 'scb10x/typhoon2.1-gemma3-4b:latest', '4B (Ollama)', 'Compact laptop model'],
        ['Typhoon 2 (SCB 10X)', 'scb10x/llama3.1-typhoon2-8b-instruct:latest', '8B (Ollama)', 'General bilingual'],
        ['Pathumma-ThaiLLM', 'hf.co/nectec/pathumma-thaillm-8b-think-3.0.0-GGUF:Q4_K_M', '8B Q4_K_M (NECTEC)', 'Thai reasoning / think'],
        ['Pathumma 1.0 (NECTEC)', 'hf.co/nectec/Pathumma-llm-text-1.0.0:Q4_K_M', '7B Q4_K_M (NECTEC)', 'Thai text generation'],
        ['ThaiLLM', 'hf.co/mradermacher/ThaiLLM-8B-Instruct-GGUF:Q4_K_M', '8B Q4_K_M', 'National ThaiLLM'],
        ['THaLLE (KBTG Labs)', 'hf.co/KBTG-Labs/THaLLE-0.1-7B-fa-GGUF:Q4_K_M', '7B Q4_K_M (KBTG)', 'Thai finance & analysis'],
    ], [96, 224, 92, 108], y, font_size=7.4, leading=9.8) - 8

    y = draw_p(
        c,
        '<b>Why Thai LLMs stay Binary Q4_K_M while L4 adds Trit.</b> Standard models trained in FP16/BF16 lose accuracy if quantized post-training to 1.58-bit trits. PASADHI v1.1.0 therefore keeps Q4_K_M/INT8 for existing Thai LLMs while adding native Trit kernels for Bit-Sliced memory recall and future natively trained 1.58-bit (BitNet) models on 2-4 GB RAM machines.',
        y, 9.2, 12.6, DIM
    )
    assert y > 50, f'Page 3 overflow: {y}'
    draw_footer(c, 3)

    # ---------------- PAGE 4 ----------------
    y = draw_header(c, 'Verification, security &amp; references', '04  /  v1.1.0 EVIDENCE MATRIX AND SUPPORTING CORPUS')
    y = draw_section(c, '7. Verified v1.1.0 build, test, and security evidence', y)
    y = draw_table(c, [
        ['Component / Gate', 'Command / Harness', 'Measured v1.1.0 Result'],
        ['Rust Hybrid Core', 'cargo test & --release (core/rust)', '5/5 tests pass (zero warnings): zero-drift Sexagesimal split across all 12 divisors of 60, Thai/English 512-trit recall, bounded queue, prime-range.'],
        ['C++20 Hybrid Kernel', 'clang++ -O3 -std=c++20; self-test', '0 warnings; self-test exact (max_f32_err=0.000000, max_int8_err=0.000000, max_trit_lut5_err=0, max_trit_popcnt_err=0); 2048x2048 POPCNT = 76.9 GOPS (0.11 ms).'],
        ['Go PQC + Rust Core', 'go test -count=1 ./... (PASADHI_CORE_BINARY)', 'TLS 1.3 X25519MLKEM768, envelopes, .psdi vaults, and Rust compute delegation pass with GOGC=50 tuning.'],
        ['Python Work & Hybrid Bridge', 'pytest (test_work, _vps, _update, _core_runtime)', 'All unit tests pass: Sexagesimal zero-drift checks, Thai/English Rust Trit recall, C++ Binary+Trit kernels, and 8 Thai LLM allowlist checks.'],
        ['Private Memory Security', 'check-private-work-memory.py', 'Passes PQC .psdi store/recall (with Rust Trit engine), workspace isolation, tamper rejection, disabled file tools, and RAM-only IPC.'],
        ['CVE & Supply-Chain Audit', 'CISA KEV CSV (09-02-2026, 1,810 records)', 'Zero third-party crates/libs in Rust, C++20, and Go engines; zero KEV hits on native/Python deps (host Docker Desktop CE CVE-2019-15752 noted).'],
    ], [104, 152, 264], y, font_size=7.6, leading=10.0) - 12

    y = draw_section(c, '8. Honest boundaries and next validation gates', y)
    y = draw_p(
        c,
        'Single-host CPU measurements do not establish multi-machine WAN throughput, GPU kernel acceleration, or end-to-end Thai LLM accuracy scores. Explicit AVX2 vpshufb register-LUTs (TL2) for Trit x INT8 models, resident-daemon steady-state concurrency benchmarks (1/2/8 jobs), and labelled Thai/English task evaluations remain next validation milestones.',
        y, 9.5, 13.1
    ) - 10

    y = draw_section(c, '9. Supporting PASADHI white paper corpus', y)
    refs = [
        ('[1]', 'PASADHI Programming Language Benchmark v1.0', 'paper/PASADHI-Programming-Language-Benchmark-v1.0.pdf — six-language & GOGC=50 queue study.'),
        ('[2]', 'PSDI: An Encrypted Directory Snapshot Format v1.2', 'paper/PSDI-White-Paper-v1.2.pdf — ML-KEM-768 + HKDF-SHA-256 + AES-256-GCM snapshots & RAM-only memory vault.'),
        ('[3]', 'PASADHI Solution Paper v1.1 & Full Paper', 'paper/SOLUTION.md — L1-L5 Multi-Layer Process, bounded queues, local inner loop, and CPU/GPU impact weights.'),
        ('[4]', 'PASADHI Docker Fleet Benchmark', 'output/pdf/PASADHI-docker-fleet-benchmark.pdf — multi-coordinator/worker GEMM verification.'),
        ('[5]', 'PASADHI Fireworks Full White Paper v1.1', 'paper/fireworks-v1.1/FULL_WHITE_PAPER_v1.1.md — useful-completion, error, and p95 evaluation rigor.'),
        ('[6]', 'PASADHI v1.1 Hybrid Number-System Notes', 'docs/HYBRID-NUMBER-SYSTEM-v1.1.md — Binary vs Trit vs Fixed-Point Sexagesimal layer design.'),
    ]
    for num, title, desc in refs:
        y = draw_p(c, f'<b>{num} {escape(title)}.</b> {escape(desc)}', y, 8.7, 11.8, DIM) - 3.5

    assert y > 52, f'Page 4 overflow: {y}'
    draw_footer(c, 4)
    c.save()

    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)
    with pymupdf.open(PDF_PATH) as doc:
        assert len(doc) == TOTAL_PAGES
        for idx, page in enumerate(doc, 1):
            assert len(page.get_text()) > 600
            page.get_pixmap(matrix=pymupdf.Matrix(1.25, 1.25)).save(PREVIEW_DIR / f'v1-1-paper-{idx}.png')
    print(f'Built {PDF_PATH} ({PDF_PATH.stat().st_size} bytes, {TOTAL_PAGES} pages)')


if __name__ == '__main__':
    build()
