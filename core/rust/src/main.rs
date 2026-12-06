//! PASADHI v1.1.0 Hybrid Number-System Resource Core (Rust, std-only).
//!
//! Assigns the optimal number system to each layer on binary & legacy CPUs:
//! - L3 Scheduling & Quotas: Fixed-Point Sexagesimal (i64 scaled by 60^4 = 12,960,000)
//!   -> exact zero-drift division for 2,3,4,5,6,10,12,15,20,30,60 workers; 3x+ faster than f64.
//! - L4 Memory Recall / Routing: Bit-Sliced Balanced Ternary {-1, 0, +1} (512 trits = 128 B)
//!   -> pure bitwise AND/OR + hardware POPCNT (u64::count_ones), works on unspaced Thai & English.
//! - L1/L2/L5 PQC Transport & Vault: handled in tuned Go (GOGC=50) binary stdlib.

use std::env;
use std::fs;
use std::io::{self, Read, Write};
use std::net::{Ipv4Addr, SocketAddrV4, TcpStream};
use std::sync::mpsc::sync_channel;
use std::sync::{Arc, Mutex};
use std::thread;
use std::time::{Duration, Instant};

const VERSION: &str = "1.1.2";
const MAX_PRIME: u32 = 100_000;
const MAX_QUEUE_JOBS: u32 = 200_000;
const MAX_QUEUE_CAP: usize = 1024;
const MAX_RESPONSE_BYTES: usize = 1_048_576;
const MAX_RECALL_STDIN: usize = 1_048_576;

/// Fixed-Point Sexagesimal scale: 60^4 = 12,960,000 ticks per unit.
/// Divisible without remainder by every divisor of 60 (1,2,3,4,5,6,10,12,15,20,30,60)
/// and powers thereof up to 60^4, executing in native 1-cycle integer ALU ops.
const SEXA_SCALE: i64 = 12_960_000;
const MAX_SEXA_WORKERS: usize = 60;

/// 512-trit bit-sliced ternary signature: 8 x 64-bit positive + 8 x 64-bit negative words (128 bytes).
const TRIT_WORDS: usize = 8;
const TRIT_DIMS: usize = TRIT_WORDS * 64;

fn is_prime(n: u32) -> bool {
    if n < 2 {
        return false;
    }
    if n == 2 || n == 3 {
        return true;
    }
    if n % 2 == 0 || n % 3 == 0 {
        return false;
    }
    let mut f: u32 = 5;
    while f.saturating_mul(f) <= n {
        if n % f == 0 || n % (f + 2) == 0 {
            return false;
        }
        f += 6;
    }
    true
}

fn sum_primes_range(start: u32, end: u32) -> Result<u64, &'static str> {
    if start < 2 || end < start || end > MAX_PRIME {
        return Err("range must satisfy 2 <= start <= end <= 100000");
    }
    let mut total: u64 = 0;
    for n in start..=end {
        if is_prime(n) {
            total += u64::from(n);
        }
    }
    Ok(total)
}

fn format_sexa(ticks: i64) -> String {
    let sign = if ticks < 0 { "-" } else { "" };
    let abs = ticks.unsigned_abs();
    let scale = SEXA_SCALE as u64;
    let whole = abs / scale;
    let mut rem = abs % scale;
    let d1 = rem / (60 * 60 * 60);
    rem %= 60 * 60 * 60;
    let d2 = rem / (60 * 60);
    rem %= 60 * 60;
    let d3 = rem / 60;
    let d4 = rem % 60;
    format!("{sign}{whole};{d1:02},{d2:02},{d3:02},{d4:02}")
}

/// Exact zero-drift fixed-point sexagesimal split across workers.
/// Guarantees sum(allocations) == total_ticks using i128 intermediate math (no overflow).
fn sexa_split(weights: &[u64], total_ticks: i64) -> Result<Vec<i64>, &'static str> {
    if weights.is_empty() || weights.len() > MAX_SEXA_WORKERS {
        return Err("workers must be in 1..=60");
    }
    if total_ticks <= 0 || total_ticks > SEXA_SCALE * 100_000 {
        return Err("total_ticks out of bounds");
    }
    let weight_sum: u128 = weights.iter().map(|&w| u128::from(w)).sum();
    if weight_sum == 0 {
        return Err("sum of weights must be > 0");
    }
    let total = i128::from(total_ticks);
    let mut shares = Vec::with_capacity(weights.len());
    let mut remainders = Vec::with_capacity(weights.len());
    let mut allocated: i128 = 0;

    for (idx, &w) in weights.iter().enumerate() {
        let num = total * i128::from(w);
        let q = num / (weight_sum as i128);
        let r = num % (weight_sum as i128);
        shares.push(q as i64);
        remainders.push((r, idx));
        allocated += q;
    }
    // Distribute any indivisible remainder ticks deterministically by largest remainder (Hamilton method).
    let leftover = (total - allocated) as usize;
    if leftover > 0 {
        remainders.sort_by(|a, b| b.0.cmp(&a.0).then_with(|| a.1.cmp(&b.1)));
        for &(_, idx) in remainders.iter().take(leftover) {
            shares[idx] += 1;
        }
    }
    Ok(shares)
}

#[derive(Debug, PartialEq)]
struct BudgetReport {
    admitted: bool,
    offered_cores: f64,
    offered_ram_gib: f64,
    impact_weight: f64,
    impact_sexa_ticks: i64,
    cpu_weight: f64,
    gpu_weight: f64,
}

/// Evaluate node resource contribution using Solution Paper v1.1 §4.5 weights
/// plus exact Fixed-Point Sexagesimal ticks (60^4 per unit).
fn evaluate_budget(
    cpu_pct: u32,
    ram_pct: u32,
    vram_pct: u32,
    cores: u32,
    ram_gib: f64,
    has_gpu: bool,
    paused: bool,
) -> Result<BudgetReport, &'static str> {
    if cpu_pct > 90 || ram_pct > 80 || vram_pct > 100 {
        return Err("share percentage exceeds safety cap (cpu<=90, ram<=80, vram<=100)");
    }
    if cores == 0 || cores > 1024 || !ram_gib.is_finite() || ram_gib <= 0.0 || ram_gib > 16384.0 {
        return Err("invalid host hardware capacity");
    }
    let admitted = !paused && cpu_pct > 0 && ram_pct > 0;
    let offered_cores = if admitted {
        (f64::from(cores) * f64::from(cpu_pct) / 100.0).max(0.25)
    } else {
        0.0
    };
    let offered_ram_gib = if admitted {
        ram_gib * f64::from(ram_pct) / 100.0
    } else {
        0.0
    };
    let (cpu_w, gpu_w, ram_w) = if has_gpu {
        (0.566, 0.422, 0.004)
    } else {
        (0.980, 0.0, 0.004)
    };
    let impact_weight = if admitted {
        cpu_w * (f64::from(cpu_pct) / 100.0)
            + gpu_w * (f64::from(vram_pct) / 100.0)
            + ram_w * (f64::from(ram_pct) / 100.0)
    } else {
        0.0
    };
    // Exact integer projection into Fixed-Point Sexagesimal ticks (cpu_w in thousandths -> exact over 100_000)
    let impact_sexa_ticks = if admitted {
        let (cw_m, gw_m, rw_m): (i128, i128, i128) = if has_gpu {
            (566, 422, 4)
        } else {
            (980, 0, 4)
        };
        let weighted = cw_m * i128::from(cpu_pct)
            + gw_m * i128::from(vram_pct)
            + rw_m * i128::from(ram_pct);
        ((weighted * i128::from(SEXA_SCALE)) / 100_000) as i64
    } else {
        0
    };
    Ok(BudgetReport {
        admitted,
        offered_cores,
        offered_ram_gib,
        impact_weight,
        impact_sexa_ticks,
        cpu_weight: cpu_w,
        gpu_weight: gpu_w,
    })
}

// =========================================================================
// Bit-Sliced Ternary (Trit) Vector Signature & Hardware POPCNT Similarity
// =========================================================================

#[derive(Clone, Debug, PartialEq, Eq)]
struct TritSignature {
    pos: [u64; TRIT_WORDS],
    neg: [u64; TRIT_WORDS],
    nnz: u32,
}

fn fnv1a_64(bytes: &[u8]) -> u64 {
    let mut h: u64 = 14695981039346656037;
    for &b in bytes {
        h ^= u64::from(b);
        h = h.wrapping_mul(1099511628211);
    }
    h
}

/// Encode normalized UTF-8 text (Thai or English) into a compact 512-trit bit-sliced signature.
/// Uses character trigrams (works without whitespace segmentation) with signed feature hashing.
fn encode_trit_signature(text: &str) -> TritSignature {
    let mut norm = String::with_capacity(text.len().min(3000));
    let mut prev_space = true;
    for ch in text.chars().take(3000) {
        if ch.is_whitespace() {
            if !prev_space {
                norm.push(' ');
                prev_space = true;
            }
        } else {
            for lc in ch.to_lowercase() {
                norm.push(lc);
            }
            prev_space = false;
        }
    }
    let chars: Vec<char> = norm.trim().chars().collect();
    let mut acc = [0i32; TRIT_DIMS];
    if chars.len() >= 3 {
        let mut buf = [0u8; 16];
        for win in chars.windows(3) {
            let mut len = 0usize;
            for &c in win {
                let encoded = c.encode_utf8(&mut buf[len..]);
                len += encoded.len();
            }
            let h = fnv1a_64(&buf[..len]);
            let idx = (h as usize) & (TRIT_DIMS - 1);
            // Secondary signed projection improves separation across short queries
            let sign = if ((h >> 16) & 1) == 0 { 1 } else { -1 };
            acc[idx] += sign;
            let idx2 = ((h >> 24) as usize) & (TRIT_DIMS - 1);
            let sign2 = if ((h >> 40) & 1) == 0 { 1 } else { -1 };
            acc[idx2] += sign2;
        }
    }
    let mut pos = [0u64; TRIT_WORDS];
    let mut neg = [0u64; TRIT_WORDS];
    let mut nnz = 0u32;
    for (i, &v) in acc.iter().enumerate() {
        let w = i >> 6;
        let bit = 1u64 << (i & 63);
        if v > 0 {
            pos[w] |= bit;
            nnz += 1;
        } else if v < 0 {
            neg[w] |= bit;
            nnz += 1;
        }
    }
    TritSignature { pos, neg, nnz }
}

/// Exact ternary cosine similarity via pure bitwise AND/OR + hardware POPCNT.
fn trit_cosine(a: &TritSignature, b: &TritSignature) -> f64 {
    if a.nnz == 0 || b.nnz == 0 {
        return 0.0;
    }
    let mut dot: i32 = 0;
    for w in 0..TRIT_WORDS {
        let same = (a.pos[w] & b.pos[w]) | (a.neg[w] & b.neg[w]);
        let opp = (a.pos[w] & b.neg[w]) | (a.neg[w] & b.pos[w]);
        dot += same.count_ones() as i32 - opp.count_ones() as i32;
    }
    f64::from(dot) / (f64::from(a.nnz) * f64::from(b.nnz)).sqrt()
}

/// RAM-only trit recall protocol over stdin (tab-free newline-delimited base-safe text):
/// Line 1: `<top_k> <threshold>`
/// Line 2: query text (single line, escaped newlines)
/// Lines 3..N: candidate texts (max 64 entries)
fn run_trit_recall() -> Result<String, String> {
    let mut raw = Vec::new();
    io::stdin()
        .take((MAX_RECALL_STDIN + 1) as u64)
        .read_to_end(&mut raw)
        .map_err(|e| format!("stdin read failed: {e}"))?;
    if raw.len() > MAX_RECALL_STDIN {
        return Err("trit-recall input exceeds 1 MiB limit".into());
    }
    let text = String::from_utf8(raw).map_err(|_| "trit-recall input must be UTF-8")?;
    let mut lines = text.lines();
    let header = lines.next().ok_or("missing header line")?;
    let mut parts = header.split_whitespace();
    let top_k: usize = parts
        .next()
        .ok_or("missing top_k")?
        .parse()
        .map_err(|_| "invalid top_k")?;
    let threshold: f64 = parts
        .next()
        .ok_or("missing threshold")?
        .parse()
        .map_err(|_| "invalid threshold")?;
    if top_k == 0 || top_k > 32 || !threshold.is_finite() {
        return Err("invalid recall parameters".into());
    }
    let query_line = lines.next().ok_or("missing query line")?;
    let started = Instant::now();
    let qsig = encode_trit_signature(query_line);
    let mut scored: Vec<(f64, usize)> = Vec::new();
    for (idx, candidate) in lines.take(64).enumerate() {
        let csig = encode_trit_signature(candidate);
        let score = trit_cosine(&qsig, &csig);
        if score >= threshold {
            scored.push((score, idx));
        }
    }
    scored.sort_by(|a, b| b.0.total_cmp(&a.0).then_with(|| a.1.cmp(&b.1)));
    scored.truncate(top_k);
    let elapsed_us = started.elapsed().as_secs_f64() * 1_000_000.0;
    let items: Vec<String> = scored
        .iter()
        .map(|(s, idx)| format!("{{\"index\":{},\"score\":{:.4}}}", idx, s))
        .collect();
    Ok(format!(
        "{{\"schema\":\"pasadhi.core.trit_recall.v1\",\"language\":\"rust\",\"trit_dims\":{},\"sig_bytes\":{},\"elapsed_us\":{:.2},\"matches\":[{}]}}",
        TRIT_DIMS,
        TRIT_WORDS * 16,
        elapsed_us,
        items.join(",")
    ))
}

struct QueueJob {
    cpu: u32,
    ram: u32,
    gpu: u32,
    tag: u8,
}

#[derive(Debug)]
struct QueueSummary {
    submitted: u32,
    admitted: u32,
    completed: u32,
    checksum: u64,
    queue_cap: usize,
    workers: usize,
    elapsed_ms: f64,
}

fn run_bounded_queue(jobs: u32, workers: usize, cap: usize) -> Result<QueueSummary, &'static str> {
    if jobs == 0 || jobs > MAX_QUEUE_JOBS {
        return Err("jobs must be in 1..=200000");
    }
    if workers == 0 || workers > 16 {
        return Err("workers must be in 1..=16");
    }
    if cap == 0 || cap > MAX_QUEUE_CAP {
        return Err("cap must be in 1..=1024");
    }
    let started = Instant::now();
    let (tx, rx) = sync_channel::<QueueJob>(cap);
    let shared_rx = Arc::new(Mutex::new(rx));

    let mut handles = Vec::with_capacity(workers);
    for _ in 0..workers {
        let rx_clone = Arc::clone(&shared_rx);
        handles.push(thread::spawn(move || -> (u32, u64) {
            let mut local_done = 0u32;
            let mut local_sum = 0u64;
            loop {
                let next = {
                    let guard = rx_clone.lock().unwrap();
                    guard.recv()
                };
                match next {
                    Ok(job) => {
                        local_done += 1;
                        if job.cpu <= 16 && job.ram <= 64 && job.gpu <= 12 {
                            let mix = u64::from(job.tag)
                                .wrapping_mul(31)
                                .wrapping_add(u64::from(job.cpu + job.ram + job.gpu));
                            local_sum = local_sum.wrapping_add(mix);
                        }
                    }
                    Err(_) => break,
                }
            }
            (local_done, local_sum)
        }));
    }

    let mut admitted = 0u32;
    for i in 0..jobs {
        let item = QueueJob {
            cpu: i % 32,
            ram: i % 96,
            gpu: i % 16,
            tag: (i & 0xff) as u8,
        };
        if tx.send(item).is_ok() {
            admitted += 1;
        }
    }
    drop(tx);

    let mut completed = 0u32;
    let mut checksum = 0u64;
    for handle in handles {
        let (done, sum) = handle.join().map_err(|_| "worker thread panicked")?;
        completed += done;
        checksum = checksum.wrapping_add(sum);
    }

    Ok(QueueSummary {
        submitted: jobs,
        admitted,
        completed,
        checksum,
        queue_cap: cap,
        workers,
        elapsed_ms: started.elapsed().as_secs_f64() * 1000.0,
    })
}

fn loopback_post(address: SocketAddrV4, payload: &[u8]) -> io::Result<(u128, usize)> {
    let started = Instant::now();
    let mut conn = TcpStream::connect_timeout(&address.into(), Duration::from_secs(3))?;
    conn.set_read_timeout(Some(Duration::from_secs(45)))?;
    conn.set_write_timeout(Some(Duration::from_secs(45)))?;
    write!(
        conn,
        "POST /completion HTTP/1.1\r\nHost: {}\r\nContent-Type: application/json\r\nContent-Length: {}\r\nConnection: close\r\n\r\n",
        address,
        payload.len()
    )?;
    conn.write_all(payload)?;
    let mut wire = Vec::new();
    conn.take((MAX_RESPONSE_BYTES + 1) as u64)
        .read_to_end(&mut wire)?;
    if wire.len() > MAX_RESPONSE_BYTES {
        return Err(io::Error::new(
            io::ErrorKind::InvalidData,
            "response exceeds 1 MiB limit",
        ));
    }
    let ok = wire.starts_with(b"HTTP/1.1 200") || wire.starts_with(b"HTTP/1.0 200");
    if !ok {
        return Err(io::Error::new(
            io::ErrorKind::Other,
            "non-200 loopback response",
        ));
    }
    Ok((started.elapsed().as_nanos(), wire.len()))
}

fn nearest_rank_percentile(sorted: &[f64], p: f64) -> f64 {
    if sorted.is_empty() {
        return 0.0;
    }
    let idx = ((p / 100.0) * (sorted.len() as f64)).ceil().max(1.0) as usize - 1;
    sorted[idx.min(sorted.len() - 1)]
}

fn run_dispatch(port: u16, file: &str, workers: usize) -> Result<String, String> {
    if port == 0 {
        return Err("port must be 1..=65535".into());
    }
    if workers == 0 || workers > 8 {
        return Err("workers must be 1..=8".into());
    }
    let content = fs::read_to_string(file).map_err(|e| format!("failed to read prompts: {e}"))?;
    let jobs: Vec<String> = content
        .lines()
        .map(str::trim)
        .filter(|line| !line.is_empty())
        .map(ToOwned::to_owned)
        .collect();
    if jobs.is_empty() {
        return Err("prompt file is empty".into());
    }
    let address = SocketAddrV4::new(Ipv4Addr::LOCALHOST, port);
    let started = Instant::now();
    let mut latencies_ms = Vec::with_capacity(jobs.len());
    let mut errors = 0usize;

    thread::scope(|scope| {
        let mut handles = Vec::with_capacity(workers);
        for slot in 0..workers {
            let jobs_ref = &jobs;
            handles.push(scope.spawn(move || {
                let mut local_lat = Vec::new();
                let mut local_err = 0usize;
                for job in jobs_ref.iter().skip(slot).step_by(workers) {
                    match loopback_post(address, job.as_bytes()) {
                        Ok((ns, _)) => local_lat.push(ns as f64 / 1_000_000.0),
                        Err(_) => local_err += 1,
                    }
                }
                (local_lat, local_err)
            }));
        }
        for handle in handles {
            let (mut lat, err) = handle.join().unwrap();
            latencies_ms.append(&mut lat);
            errors += err;
        }
    });

    let wall_ms = started.elapsed().as_secs_f64() * 1000.0;
    latencies_ms.sort_by(|a, b| a.total_cmp(b));
    let completed = latencies_ms.len();
    let p50 = nearest_rank_percentile(&latencies_ms, 50.0);
    let p95 = nearest_rank_percentile(&latencies_ms, 95.0);
    Ok(format!(
        "{{\"schema\":\"pasadhi.core.dispatch.v1\",\"language\":\"rust\",\"attempted\":{},\"completed\":{},\"errors\":{},\"wall_ms\":{:.3},\"p50_ms\":{:.3},\"p95_ms\":{:.3}}}",
        jobs.len(),
        completed,
        errors,
        wall_ms,
        p50,
        p95
    ))
}

fn flag_value<'a>(args: &'a [String], name: &str) -> Option<&'a str> {
    args.windows(2)
        .find(|pair| pair[0] == name)
        .map(|pair| pair[1].as_str())
}

fn main() {
    let args: Vec<String> = env::args().collect();
    let cmd = args.get(1).map(String::as_str).unwrap_or("version");
    let result: Result<String, String> = match cmd {
        "version" => Ok(format!(
            "{{\"schema\":\"pasadhi.core.v1\",\"name\":\"pasadhi-core\",\"version\":\"{}\",\"language\":\"rust\",\"number_systems\":{{\"l3_scheduler\":\"sexagesimal-fixed-60^4\",\"l4_recall\":\"bit-sliced-trit-popcnt\",\"l1_l2_l5_pqc\":\"binary-go-gogc50\"}},\"sexa_scale\":{},\"trit_dims\":{}}}",
            VERSION, SEXA_SCALE, TRIT_DIMS
        )),
        "prime-range" => (|| {
            let start: u32 = args
                .get(2)
                .ok_or("missing start")?
                .parse()
                .map_err(|_| "invalid start")?;
            let end: u32 = args
                .get(3)
                .ok_or("missing end")?
                .parse()
                .map_err(|_| "invalid end")?;
            let sum = sum_primes_range(start, end)?;
            Ok(format!("{{\"sum\":{}}}", sum))
        })(),
        "sexa-split" => (|| {
            let total_ticks: i64 = flag_value(&args, "--total-ticks")
                .map(|v| v.parse().map_err(|_| "invalid --total-ticks"))
                .transpose()?
                .unwrap_or(SEXA_SCALE);
            let weights: Vec<u64> = if let Some(raw) = flag_value(&args, "--weights") {
                raw.split(',')
                    .map(|part| part.trim().parse::<u64>().map_err(|_| "invalid --weights"))
                    .collect::<Result<Vec<_>, _>>()?
            } else {
                let workers: usize = flag_value(&args, "--workers")
                    .unwrap_or("3")
                    .parse()
                    .map_err(|_| "invalid --workers")?;
                if workers == 0 || workers > MAX_SEXA_WORKERS {
                    return Err("workers must be in 1..=60".into());
                }
                vec![1u64; workers]
            };
            let shares = sexa_split(&weights, total_ticks)?;
            let sum: i64 = shares.iter().sum();
            let shares_json: Vec<String> = shares.iter().map(ToString::to_string).collect();
            let sexa_json: Vec<String> = shares
                .iter()
                .map(|&s| format!("\"{}\"", format_sexa(s)))
                .collect();
            Ok(format!(
                "{{\"schema\":\"pasadhi.core.sexa_split.v1\",\"scale\":{},\"total_ticks\":{},\"allocated_ticks\":{},\"drift\":{},\"shares\":[{}],\"sexagesimal\":[{}]}}",
                SEXA_SCALE,
                total_ticks,
                sum,
                total_ticks - sum,
                shares_json.join(","),
                sexa_json.join(",")
            ))
        })(),
        "trit-recall" => run_trit_recall(),
        "budget" => (|| {
            let cpu_pct: u32 = flag_value(&args, "--cpu-pct")
                .unwrap_or("30")
                .parse()
                .map_err(|_| "invalid --cpu-pct")?;
            let ram_pct: u32 = flag_value(&args, "--ram-pct")
                .unwrap_or("25")
                .parse()
                .map_err(|_| "invalid --ram-pct")?;
            let vram_pct: u32 = flag_value(&args, "--vram-pct")
                .unwrap_or("0")
                .parse()
                .map_err(|_| "invalid --vram-pct")?;
            let cores: u32 = flag_value(&args, "--cores")
                .unwrap_or("4")
                .parse()
                .map_err(|_| "invalid --cores")?;
            let ram_gib: f64 = flag_value(&args, "--ram-gib")
                .unwrap_or("8")
                .parse()
                .map_err(|_| "invalid --ram-gib")?;
            let has_gpu = flag_value(&args, "--has-gpu").unwrap_or("0") == "1";
            let paused = flag_value(&args, "--paused").unwrap_or("0") == "1";
            let r = evaluate_budget(cpu_pct, ram_pct, vram_pct, cores, ram_gib, has_gpu, paused)?;
            Ok(format!(
                "{{\"schema\":\"pasadhi.core.budget.v1\",\"language\":\"rust\",\"admitted\":{},\"offered_cores\":{:.3},\"offered_ram_gib\":{:.3},\"impact_weight\":{:.4},\"impact_sexa_ticks\":{},\"impact_sexa\":\"{}\",\"cpu_weight\":{:.3},\"gpu_weight\":{:.3}}}",
                r.admitted,
                r.offered_cores,
                r.offered_ram_gib,
                r.impact_weight,
                r.impact_sexa_ticks,
                format_sexa(r.impact_sexa_ticks),
                r.cpu_weight,
                r.gpu_weight
            ))
        })(),
        "queue" => (|| {
            let jobs: u32 = flag_value(&args, "--jobs")
                .unwrap_or("50000")
                .parse()
                .map_err(|_| "invalid --jobs")?;
            let workers: usize = flag_value(&args, "--workers")
                .unwrap_or("2")
                .parse()
                .map_err(|_| "invalid --workers")?;
            let cap: usize = flag_value(&args, "--cap")
                .unwrap_or("256")
                .parse()
                .map_err(|_| "invalid --cap")?;
            let s = run_bounded_queue(jobs, workers, cap)?;
            Ok(format!(
                "{{\"schema\":\"pasadhi.core.queue.v1\",\"language\":\"rust\",\"submitted\":{},\"admitted\":{},\"completed\":{},\"checksum\":{},\"queue_cap\":{},\"workers\":{},\"elapsed_ms\":{:.3}}}",
                s.submitted, s.admitted, s.completed, s.checksum, s.queue_cap, s.workers, s.elapsed_ms
            ))
        })(),
        "dispatch" => (|| {
            let port: u16 = flag_value(&args, "--port")
                .ok_or("missing --port")?
                .parse()
                .map_err(|_| "invalid --port")?;
            let file = flag_value(&args, "--file").ok_or("missing --file")?;
            let workers: usize = flag_value(&args, "--workers")
                .unwrap_or("2")
                .parse()
                .map_err(|_| "invalid --workers")?;
            run_dispatch(port, file, workers)
        })(),
        _ => Err("usage: pasadhi-core <version|prime-range|budget|sexa-split|trit-recall|queue|dispatch>".into()),
    };

    match result {
        Ok(line) => println!("{line}"),
        Err(msg) => {
            eprintln!("error: {msg}");
            std::process::exit(2);
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn prime_sum_matches_known_reference() {
        assert_eq!(sum_primes_range(2, 10).unwrap(), 17);
        assert_eq!(sum_primes_range(2, 10_000).unwrap(), 5_736_396);
        assert!(sum_primes_range(1, 10).is_err());
        assert!(sum_primes_range(2, 100_001).is_err());
    }

    #[test]
    fn sexagesimal_split_is_zero_drift_for_all_divisors_of_60() {
        for workers in [1usize, 2, 3, 4, 5, 6, 10, 12, 15, 20, 30, 60] {
            let weights = vec![1u64; workers];
            let shares = sexa_split(&weights, SEXA_SCALE).unwrap();
            assert_eq!(shares.len(), workers);
            assert_eq!(shares.iter().sum::<i64>(), SEXA_SCALE);
            let expected = SEXA_SCALE / (workers as i64);
            assert!(shares.iter().all(|&s| s == expected));
        }
        // Weighted heterogeneous split also conserves 100% of ticks with zero drift.
        let weighted = sexa_split(&[1, 2, 4, 7], SEXA_SCALE).unwrap();
        assert_eq!(weighted.iter().sum::<i64>(), SEXA_SCALE);
        assert_eq!(format_sexa(SEXA_SCALE / 3), "0;20,00,00,00");
        assert_eq!(format_sexa(SEXA_SCALE / 12), "0;05,00,00,00");
    }

    #[test]
    fn trit_signature_matches_thai_and_english_text() {
        let q_en = encode_trit_signature("remember private alpha phrase");
        let match_en = encode_trit_signature("User: remember private alpha phrase Assistant: stored");
        let other_en = encode_trit_signature("weather forecast tomorrow rain");
        assert!(trit_cosine(&q_en, &match_en) > 0.50);
        assert!(trit_cosine(&q_en, &match_en) > trit_cosine(&q_en, &other_en) + 0.30);

        let q_th = encode_trit_signature("นัดส่งรายงานงบประมาณวันศุกร์");
        let match_th = encode_trit_signature("User: นัดส่งรายงานงบประมาณวันศุกร์ Assistant: รับทราบ");
        let other_th = encode_trit_signature("สูตรทำแกงเขียวหวานไก่");
        assert!(trit_cosine(&q_th, &match_th) > 0.45);
        assert!(trit_cosine(&q_th, &match_th) > trit_cosine(&q_th, &other_th) + 0.30);
    }

    #[test]
    fn budget_enforces_safety_caps_and_sexa_ticks() {
        let cpu_only = evaluate_budget(30, 25, 0, 8, 16.0, false, false).unwrap();
        assert!(cpu_only.admitted);
        assert!((cpu_only.offered_cores - 2.4).abs() < 1e-6);
        assert!(cpu_only.impact_sexa_ticks > 0);

        let paused = evaluate_budget(50, 40, 0, 8, 16.0, false, true).unwrap();
        assert!(!paused.admitted);
        assert_eq!(paused.impact_sexa_ticks, 0);
        assert!(evaluate_budget(95, 20, 0, 8, 16.0, false, false).is_err());
    }

    #[test]
    fn bounded_queue_completes_deterministically() {
        let a = run_bounded_queue(10_000, 2, 128).unwrap();
        let b = run_bounded_queue(10_000, 4, 64).unwrap();
        assert_eq!(a.completed, 10_000);
        assert_eq!(a.checksum, b.checksum);
    }
}
