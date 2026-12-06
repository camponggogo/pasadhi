"""Generate the curated PASADHI v1.0.0 Technical White Paper PDF."""
from pathlib import Path
from xml.sax.saxutils import escape

import pymupdf
from reportlab.lib.colors import HexColor, white
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import Paragraph, Table, TableStyle

ROOT = Path(__file__).resolve().parents[1]
PDF_PATH = ROOT / 'paper' / 'PASADHI-v1.0-White-Paper.pdf'
PREVIEW_DIR = Path(r'C:\Users\campong\.gemini\antigravity\brain\6c17720e-cf74-45ec-b9da-23efe0e45e06\scratch\v1-paper-preview')

# Deepened v1.0.0 Royal-Violet visual palette (matches work.css & landing.css)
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


def draw_p(c, text, y, size=10.2, leading=14.0, color=INK, font='Times-Roman', x=LEFT, width=COL):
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
    c.drawRightString(LEFT + COL, 754, 'TECHNICAL WHITE PAPER  /  V1.0.0')
    c.setStrokeColor(LINE)
    c.setLineWidth(0.8)
    c.line(LEFT, 742, LEFT + COL, 742)
    y = draw_p(c, kicker, 725, 8.3, 10.5, ACCENT, 'Helvetica-Bold') - 6
    return draw_p(c, title, y, 22.5, 26, INK, 'Times-Bold') - 10


def draw_footer(c, page_num):
    c.setStrokeColor(LINE)
    c.setLineWidth(0.7)
    c.line(LEFT, 44, LEFT + COL, 44)
    c.setFont('Helvetica', 8)
    c.setFillColor(DIM)
    c.drawString(LEFT, 29, 'PASADHI v1.0.0  /  6 DECEMBER 2026  /  MIT OPEN CORE')
    c.drawRightString(LEFT + COL, 29, f'{page_num} / {TOTAL_PAGES}')
    c.showPage()


def draw_section(c, title, y):
    return draw_p(c, title, y, 12.0, 15.0, ACCENT, 'Times-Bold') - 4


def draw_table(c, rows, widths, y, font_size=8.1, leading=10.6):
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
        ('TOPPADDING', (0, 0), (-1, -1), 4.2),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4.2),
        ('LEFTPADDING', (0, 0), (-1, -1), 5),
        ('RIGHTPADDING', (0, 0), (-1, -1), 5),
    ]))
    _, h = tbl.wrap(COL, 800)
    tbl.drawOn(c, LEFT, y - h)
    return y - h


def draw_arch_diagram(c, y):
    """Vector architecture diagram for PASADHI v1.0.0 polyglot runtime."""
    box_h = 108
    top = y - 4
    c.setFillColor(ROW_ALT)
    c.setStrokeColor(LINE)
    c.setLineWidth(0.8)
    c.roundRect(LEFT, top - box_h, COL, box_h, 7, fill=1, stroke=1)

    def node(x, yy, w, h, title, sub, fill=white, border=ACCENT_MID, title_color=ACCENT):
        c.setFillColor(fill)
        c.setStrokeColor(border)
        c.setLineWidth(0.9)
        c.roundRect(x, yy, w, h, 5, fill=1, stroke=1)
        c.setFillColor(title_color)
        c.setFont('Helvetica-Bold', 8.0)
        c.drawString(x + 7, yy + h - 13, title)
        c.setFillColor(DIM)
        c.setFont('Helvetica', 7.0)
        for idx, line in enumerate(sub):
            c.drawString(x + 7, yy + h - 23 - idx * 9, line)

    # Top row: Python Work Host -> Offline VPS + Private Memory
    node(LEFT + 10, top - 46, 152, 37, 'Work Desktop & CLI (Python)',
         ['WebView2 UI · Share controls', 'GitHub verified updater'], fill=PALE, border=ACCENT)
    node(LEFT + 184, top - 46, 162, 37, 'Offline AI VPS (Docker/Ollama)',
         ['--network none · 20 models', 'ThaiLLMs + Global GGUF'])
    node(LEFT + 366, top - 46, 144, 37, 'Private Chat Memory (.psdi)',
         ['32 entries/WS · Trigram recall', 'RAM-only IPC · Tools disabled'])

    # Bottom row: Rust Core, C++20 Kernel, Tuned Go PQC
    node(LEFT + 10, top - 98, 152, 37, 'Resource Core (Rust std-only)',
         ['Impact budget · Bounded queue', 'Worker prime-range · 369 KB'], fill=PALE, border=ACCENT)
    node(LEFT + 184, top - 98, 162, 37, 'Matrix Kernel (C++20 -O3)',
         ['Blocked f32 (10.48 GF/s) & int8', 'Deterministic self-test · 800 KB'])
    node(LEFT + 366, top - 98, 144, 37, 'PQC Transport & Vault (Go)',
         ['GOGC=50 · TLS 1.3 X25519MLKEM', 'ML-KEM-768 + AES-256-GCM'], fill=PALE, border=ACCENT)

    # Connector arrows
    c.setStrokeColor(ACCENT)
    c.setLineWidth(0.9)
    # Work -> VPS, VPS -> Memory
    c.line(LEFT + 162, top - 28, LEFT + 184, top - 28)
    c.line(LEFT + 346, top - 28, LEFT + 366, top - 28)
    # Work -> Rust Core, Rust -> C++, Go -> Rust (delegation)
    c.line(LEFT + 86, top - 46, LEFT + 86, top - 61)
    c.line(LEFT + 162, top - 80, LEFT + 184, top - 80)
    c.line(LEFT + 366, top - 80, LEFT + 346, top - 80)
    # Memory -> Go PQC Vault
    c.line(LEFT + 438, top - 46, LEFT + 438, top - 61)

    return top - box_h - 10


def draw_bars(c, y, title, items, max_val, step, fmt):
    y = draw_p(c, title, y, 10.6, 13.5, ACCENT, 'Times-Bold') - 6
    chart_left = LEFT + 94
    span = 374
    for i, (label, val, highlight) in enumerate(items):
        yy = y - i * 17.5
        c.setFillColor(INK)
        c.setFont('Helvetica-Bold' if highlight else 'Helvetica', 8.2)
        c.drawString(LEFT, yy - 8, label)
        c.setFillColor(ACCENT if highlight else ACCENT_SOFT)
        bar_w = max(2.0, span * val / max_val)
        c.roundRect(chart_left, yy - 11, bar_w, 9.5, 2, fill=1, stroke=0)
        c.setFillColor(INK if highlight else DIM)
        c.setFont('Helvetica-Bold' if highlight else 'Helvetica', 8.0)
        c.drawString(chart_left + bar_w + 6, yy - 8.2, fmt(val))
    y -= len(items) * 17.5
    c.setStrokeColor(LINE)
    c.setLineWidth(0.7)
    c.line(chart_left, y, chart_left + span, y)
    c.setFont('Helvetica', 7.0)
    c.setFillColor(DIM)
    for tick in range(0, int(max_val) + 1, step):
        x = chart_left + tick / max_val * span
        c.line(x, y, x, y - 3.5)
        c.drawCentredString(x, y - 12, str(tick))
    return y - 22


def build():
    PDF_PATH.parent.mkdir(parents=True, exist_ok=True)
    c = Canvas(str(PDF_PATH), pagesize=(612, 792), pageCompression=1)
    c.setTitle('PASADHI v1.0 Technical White Paper')
    c.setAuthor('PASADHI Project')

    # ---------------- PAGE 1 ----------------
    y = draw_header(c, 'PASADHI v1.0: Polyglot Local AI &amp; Compute', '01  /  EXECUTIVE SUMMARY AND ARCHITECTURE')
    y = draw_p(c, 'An evidence-driven multi-language runtime for local AI, post-quantum transport, and bounded resource sharing', y, 11.4, 15, DIM) - 10
    y = draw_p(
        c,
        '<b>Scope of this paper.</b> This white paper covers exclusively the architecture, cryptography, Thai/multilingual offline AI catalog, and measured verification artifacts present in <b>PASADHI v1.0.0</b>. Earlier exploratory concepts outside the v1.0 codebase (token billing, orbital links, and unbuilt cloud gateways) are intentionally omitted so every claim maps directly to verifiable source files and tests.',
        y, 9.8, 13.6
    ) - 10

    y = draw_section(c, '1. Why v1.0 transitions to a polyglot core', y)
    y = draw_p(
        c,
        'Prior 0.2.x releases validated local Work UX, Docker/Ollama offline isolation, and Go post-quantum transport. Our six-language benchmark [1] proved that no single runtime dominates every metric: <b>Rust</b> achieved the lowest memory and CPU footprint (5.02 MiB client peak RAM; 56.84 MiB queue peak vs 118.81 MiB default Go), <b>Go</b> achieved the tightest tail latency (673 ms p95) and ships native ML-KEM-768 / hybrid TLS 1.3, <b>C++20</b> matched Rust at 5.02 MiB RAM for isolated compute kernels, and <b>Python</b> keeps desktop/CLI integration agile. Version 1.0 assigns each subsystem to the language that won its role.',
        y, 9.8, 13.5
    ) - 9

    y = draw_table(c, [
        ['Subsystem', 'Language', 'Binary / Module', 'Primary Responsibility in v1.0.0'],
        ['Resource Core & Worker', 'Rust (std-only)', 'core/rust/ (pasadhi-core)', 'Impact-weighted budgeting (CPU 98% / GPU 42.2%), bounded L3 queue, prime-range compute, loopback dispatch telemetry.'],
        ['Coordinator, PQC & Vault', 'Go 1.27 (GOGC=50)', 'transport/pqc/ (pasadhi-pqc)', 'TLS 1.3 X25519MLKEM768 mTLS, per-hop PQC envelopes, .psdi/.psdx vaults, Rust compute delegation.'],
        ['Native Matrix Kernel', 'C++20 (-O3)', 'core/cpp/ (pasadhi-kernel)', 'Cache-blocked f32 & symmetric int8 GEMM with deterministic self-test; NumPy fallback in core/matrix.py.'],
        ['Work Desktop & VPS Host', 'Python 3.12 + UI', 'app/ (work_gui, work_vps)', 'Frameless WebView2 UI (v1.0 royal-violet theme), offline Docker/Ollama VPS (20 models), encrypted chat memory.'],
    ], [108, 78, 114, 220], y, font_size=7.9, leading=10.3) - 10

    y = draw_section(c, '2. System layout (v1.0.0 runtime boundaries)', y)
    y = draw_arch_diagram(c, y)
    y = draw_p(
        c,
        '<b>Figure 1.</b> Implemented v1.0.0 runtime boundaries. All three native components (Rust, C++20, Go) build with zero third-party packages, communicate over explicit argument vectors or loopback/mTLS boundaries, and fail closed on oversize payloads, symlinks, or tampered ciphertexts.',
        y, 8.9, 12.0, DIM
    )
    assert y > 50, f'Page 1 overflow: {y}'
    draw_footer(c, 1)

    # ---------------- PAGE 2 ----------------
    y = draw_header(c, 'Empirical language &amp; memory basis', '02  /  BENCHMARK EVIDENCE FOR v1.0 DECISIONS')
    y = draw_p(
        c,
        'Language assignments in v1.0.0 are anchored in two reproducible Windows x64 benchmarks (Intel Core i7-8550U, CPU-only): (a) six orchestration clients driving one fixed <b>llama.cpp b13023</b> server running <b>SmolLM2-135M-Instruct Q4_K_M</b> (6 prompts/batch x 16 tokens, 2 in-flight, 6 scored batches = 36 requests / 576 tokens per language) [1], and (b) a synthetic CPU/RAM/GPU-budget queue stress test comparing Rust, default Go, and <b>Go tuned with GOGC=50</b>.',
        y, 9.7, 13.4
    ) - 10

    y = draw_table(c, [
        ['Candidate', 'Batch med. (ms)', 'Range (ms)', 'Req p95 (ms)', 'CPU (ms)', 'Peak RAM (MiB)', 'Tok / s', 'v1.0 Role'],
        ['Modula-2 (x86)', '1,264', '1,167-2,389', '746', '31.2', '6.96', '75.94', 'Exploratory only'],
        ['Rust 1.99.1', '1,331', '1,196-3,367', '1,207', '15.6', '5.02', '72.25', 'Resource Core & Worker'],
        ['Go 1.27.4', '1,465', '1,229-1,655', '673', '31.2', '7.21', '66.03', 'Coordinator / PQC / Vault'],
        ['C++ (Clang 23)', '1,560', '1,127-2,326', '768', '31.2', '5.02', '64.27', 'Isolated Matrix Kernel'],
        ['Java (Temurin 21)', '1,836', '1,422-2,465', '894', '476.6', '43.96', '52.28', 'Not adopted (cold RAM)'],
        ['Python 3.12.10', '1,857', '1,409-2,683', '869', '226.6', '16.23', '52.75', 'Desktop Work & CLI Host'],
    ], [76, 62, 68, 52, 42, 64, 42, 114], y, font_size=7.6, leading=10.0) - 8
    y = draw_p(
        c,
        'Table 1. Six-language orchestration results sorted by median batch time [1]. Note: Windows GetProcessTimes steps in ~15.625 ms ticks (15.6 vs 31.2 ms is one tick); Modula-2 used a 32-bit compiler and GetTickCount(). The inference server peaked near 177 MiB.',
        y, 8.6, 11.4, DIM
    ) - 14

    y = draw_bars(
        c, y,
        'Fig. 2. Client peak working set in the six-language orchestration benchmark (MiB, lower is better)',
        [('Rust (Core)', 5.02, True), ('C++20 (Kernel)', 5.02, True), ('Modula-2', 6.96, False),
         ('Go (PQC)', 7.21, True), ('Python (Host)', 16.23, False), ('Java / JVM', 43.96, False)],
        50, 10, lambda v: f'{v:.2f} MiB'
    ) - 6

    y = draw_bars(
        c, y,
        'Fig. 3. Synthetic resource-queue peak RAM: Rust vs Go GOGC=50 vs default Go (MiB, lower is better)',
        [('Rust (pasadhi-core)', 56.84, True), ('Go (GOGC=50 tuned)', 90.74, True), ('Go (default GC)', 118.81, False)],
        130, 26, lambda v: f'{v:.2f} MiB'
    ) - 4

    y = draw_p(
        c,
        '<b>Direct impact on v1.0.0 code.</b> Tuning Go with <b>debug.SetGCPercent(50)</b> (when GOGC is unset) cuts synthetic queue peak RAM by <b>23.6%</b> (118.81 to 90.74 MiB) while preserving Go\'s lowest request p95 (673 ms) and tightest batch spread. Meanwhile, delegating resource budgeting, bounded-queue scheduling, and worker compute to <b>Rust</b> eliminates GC overhead entirely (56.84 MiB queue peak, 369 KB binary).',
        y, 9.6, 13.2
    )
    assert y > 50, f'Page 2 overflow: {y}'
    draw_footer(c, 2)

    # ---------------- PAGE 3 ----------------
    y = draw_header(c, 'Post-quantum security &amp; Thai LLM VPS', '03  /  CRYPTOGRAPHY, MEMORY VAULT, AND OFFLINE AI')
    y = draw_section(c, '3. Post-quantum transport and .psdi encrypted vaults', y)
    y = draw_p(
        c,
        'PASADHI v1.0.0 enforces fresh <b>TLS 1.3 with X25519MLKEM768</b> and mutual certificate authentication (urn:pasadhi:&lt;role&gt;:&lt;id&gt; allowlists; session resumption disabled) across Coordinator, Worker, and Client nodes [2]. Optional per-hop payload envelopes and <b>.psdi</b> directory snapshots apply <b>ML-KEM-768 + HKDF-SHA-256 + AES-256-GCM</b>; the reader retains backward compatibility with legacy .psdx archives.',
        y, 9.6, 13.2
    ) - 8
    y = draw_p(
        c,
        '<b>Private encrypted chat memory (RAM-only).</b> Opt-in per-workspace memory (off by default, restricted strictly to offline VPS models) stores up to 32 recent exchanges in <b>private-chat-memory/&lt;sha256&gt;.psdi</b>. Retrieval uses local character-trigram BLAKE2s vectors with cosine similarity (&gt;= 0.20, top 3 excerpts) to support unspaced Thai and spaced English equally. Both the Go vault (<b>memory-read</b>/<b>memory-write</b>, 1 MiB cap, zeroed RAM buffers, atomic ciphertext rename) and Docker VPS requests (<b>memory_only=True</b>) stream exclusively through RAM pipes with zero plaintext temp files, disable workspace file tools during private chat, and provide one-click Workspace Clear.',
        y, 9.6, 13.2
    ) - 10

    y = draw_section(c, '4. Offline Docker/Ollama VPS and Thai LLM catalog', y)
    y = draw_p(
        c,
        'All VPS inference runs inside hardened local Docker containers (<b>--network none</b>, <b>--read-only</b>, <b>--cap-drop ALL</b>, <b>--security-opt no-new-privileges</b>, <b>--pids-limit 256</b>, <b>OLLAMA_NO_CLOUD=1</b>) with live share-quota revocation. Alongside 12 global models (Gemma 3, Qwen3, DeepSeek R1, Llama 3.2, Phi-4 Mini, Mistral, gpt-oss:20b), v1.0.0 adds a verified <b>Thai LLM catalog</b> spanning five Thai model families:',
        y, 9.6, 13.2
    ) - 8

    y = draw_table(c, [
        ['Thai LLM Family', 'Catalog Model Tag (Allowlisted)', 'Format / Size', 'Focus'],
        ['OpenThaiGPT / OpenThai', 'openthai/openthai-1.5-7b:latest', '7B (Ollama)', 'General Thai-English assistant'],
        ['OpenThaiGPT (GGUF)', 'hf.co/openthaigpt/openthaigpt1.5-7b-instruct-GGUF:Q4_K_M', '4.7 GB (7B Q4_K_M)', 'Local instruction-following'],
        ['Typhoon 2.1 (SCB 10X)', 'scb10x/typhoon2.1-gemma3-4b:latest', '4B (Ollama)', 'Compact Thai-English laptop model'],
        ['Typhoon 2 (SCB 10X)', 'scb10x/llama3.1-typhoon2-8b-instruct:latest', '8B (Ollama)', 'General bilingual Thai-English'],
        ['Pathumma-ThaiLLM', 'hf.co/nectec/pathumma-thaillm-8b-think-3.0.0-GGUF:Q4_K_M', '8B Q4_K_M (NECTEC)', 'Thai reasoning & thinking model'],
        ['Pathumma 1.0 (NECTEC)', 'hf.co/nectec/Pathumma-llm-text-1.0.0:Q4_K_M', '7B Q4_K_M (NECTEC)', 'Thai text generation & cleanup'],
        ['ThaiLLM', 'hf.co/mradermacher/ThaiLLM-8B-Instruct-GGUF:Q4_K_M', '8B Q4_K_M', 'National ThaiLLM instruction model'],
        ['THaLLE (KBTG Labs)', 'hf.co/KBTG-Labs/THaLLE-0.1-7B-fa-GGUF:Q4_K_M', '7B Q4_K_M (KBTG)', 'Thai financial & analytical tasks'],
    ], [96, 224, 92, 108], y, font_size=7.4, leading=9.8) - 8

    y = draw_p(
        c,
        'Table 2. Verified Thai LLM entries in app/work_vps.py::CATALOG (v1.0.0). Model weights download on explicit Install from publisher registries only, pass verify_local() to reject cloud proxies, and run offline thereafter.',
        y, 8.6, 11.4, DIM
    ) - 10

    y = draw_section(c, '5. Multi-layer design principles carried into v1.0', y)
    y = draw_p(
        c,
        'Three architectural rules from prior PASADHI studies directly govern v1.0.0: (1) <b>Bounded queues and back-pressure</b> [3] — implemented in Rust sync_channel and Go Coordinator job queues (cap 16 / max 64 retained jobs); (2) <b>Keep the inner loop local</b> [3], [4] — cache-blocked f32/int8 GEMM stays inside C++20 pasadhi-kernel with deterministic numeric self-tests; and (3) <b>Honest useful-output telemetry</b> [5] — Rust dispatch reports attempted, completed, error counts, and p50/p95 separately rather than conflating retries or errors with throughput.',
        y, 9.6, 13.2
    )
    assert y > 50, f'Page 3 overflow: {y}'
    draw_footer(c, 3)

    # ---------------- PAGE 4 ----------------
    y = draw_header(c, 'Verification, boundaries &amp; references', '04  /  EVIDENCE MATRIX AND SUPPORTING CORPUS')
    y = draw_section(c, '6. Verified v1.0.0 build, test, and security evidence', y)
    y = draw_table(c, [
        ['Component / Gate', 'Command / Harness', 'Measured v1.0.0 Result'],
        ['Rust Resource Core', 'cargo test & --release (core/rust)', '3/3 tests pass; 369 KB stripped binary; 50,000 bounded-queue jobs (cap 256, 2 workers) in 16.22 ms; prime-range 2..10000 = 5,736,396.'],
        ['C++20 Matrix Kernel', 'clang++ -O3 -std=c++20; self-test; gemm', '800 KB static binary; max_f32_err = 0.000000, max_int8_err = 0.000000; 256x256 f32 = 10.48 GFLOP/s (3.20 ms), int8 = 3.36 GOPS (9.98 ms).'],
        ['Go PQC + Rust Delegation', 'go test -count=1 ./... (PASADHI_CORE_BINARY)', 'All PQC TLS 1.3, envelope, PSDI vault, and multi-worker prime-queue tests pass (3.31 s) with GOGC=50 and live Rust compute delegation.'],
        ['Python Work & Thai VPS', 'pytest (test_work, _vps, _update, _core_runtime)', 'All unit tests pass, including Thai LLM allowlist verification, local-Docker policy enforcement, and Rust/C++ bridge fallback checks.'],
        ['Private Memory Security', 'check-private-work-memory.py', 'Passes PQC .psdi store/recall, workspace isolation, truncated-ciphertext rejection, tool disabling, and bounded RAM-only IPC.'],
        ['CVE & Supply-Chain Audit', 'CISA KEV CSV (09-02-2026, 1,810 records)', 'Zero third-party crates/libs in Rust/C++/Go engines; zero KEV hits on native/Python deps (only host Docker Desktop CE CVE-2019-15752 noted).'],
    ], [108, 152, 260], y, font_size=7.7, leading=10.1) - 12

    y = draw_section(c, '7. Explicit limitations and next validation gates', y)
    y = draw_p(
        c,
        '<b>What v1.0.0 does not yet prove.</b> Language and kernel benchmarks were executed on a single Windows x64 CPU-only laptop without isolated thermal control. Multi-machine WAN scaling, GPU kernel acceleration, resident-daemon steady-state comparisons at 1/2/8 concurrent jobs, and labelled Thai-English task-quality scoring across the newly added Thai LLMs remain explicit next validation gates. Private chat memory keys reside inside the user\'s OS profile directory and therefore depend on OS account isolation and endpoint hygiene.',
        y, 9.6, 13.3
    ) - 10

    y = draw_section(c, '8. Supporting PASADHI white paper corpus', y)
    refs = [
        ('[1]', 'PASADHI Programming Language Benchmark v1.0', 'paper/PASADHI-Programming-Language-Benchmark-v1.0.pdf — six-language orchestration & queue RAM study governing v1.0 polyglot runtime choices.'),
        ('[2]', 'PSDI: An Encrypted Directory Snapshot Format v1.2', 'paper/PSDI-White-Paper-v1.2.pdf — ML-KEM-768 + HKDF-SHA-256 + AES-256-GCM snapshot format and RAM-only memory vault foundation.'),
        ('[3]', 'PASADHI Solution Paper v1.1 & Full Architecture Paper', 'paper/SOLUTION.md — L1-L5 Multi-Layer Process model, bounded-queue back-pressure, local inner loop, and measured CPU/GPU impact weights.'),
        ('[4]', 'PASADHI Docker Fleet Benchmark', 'output/pdf/PASADHI-docker-fleet-benchmark.pdf — multi-coordinator/worker container GEMM verification baseline.'),
        ('[5]', 'PASADHI Fireworks Full White Paper v1.1', 'paper/fireworks-v1.1/FULL_WHITE_PAPER_v1.1.md — rigorous separation of useful completions, errors, and tail latency in AI evaluations.'),
    ]
    for num, title, desc in refs:
        y = draw_p(c, f'<b>{num} {escape(title)}.</b> {escape(desc)}', y, 8.9, 12.2, DIM) - 4

    assert y > 52, f'Page 4 overflow: {y}'
    draw_footer(c, 4)
    c.save()

    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)
    with pymupdf.open(PDF_PATH) as doc:
        assert len(doc) == TOTAL_PAGES, f'Expected {TOTAL_PAGES} pages, got {len(doc)}'
        for idx, page in enumerate(doc, 1):
            assert len(page.get_text()) > 600, f'Page {idx} text too short'
            page.get_pixmap(matrix=pymupdf.Matrix(1.25, 1.25)).save(PREVIEW_DIR / f'v1-paper-{idx}.png')
    print(f'Built {PDF_PATH} ({PDF_PATH.stat().st_size} bytes, {TOTAL_PAGES} pages)')


if __name__ == '__main__':
    build()
