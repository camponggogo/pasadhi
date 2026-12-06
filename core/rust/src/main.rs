//! PASADHI v1.0.0 Resource-Managed Core Engine (Rust, std-only).
//!
//! Architectural basis:
//! - PASADHI Programming Language Benchmark v1.0 (lowest peak RAM 5.02 MiB,
//!   lowest client CPU 15.6 ms, 56.84 MiB vs 118.81 MiB Go on queue workload).
//! - PASADHI Solution Paper v1.1 (L3 bounded-queue back-pressure, L4 local inner
//!   loop, measured impact weights: CPU 98.0% / GPU 42.2%).
//! - PASADHI Fireworks Full White Paper v1.1 (separate useful completions from
//!   errors and report p50/p95 latency explicitly).

use std::env;
use std::fs;
use std::io::{self, Read, Write};
use std::net::{Ipv4Addr, SocketAddrV4, TcpStream};
use std::sync::mpsc::sync_channel;
use std::sync::{Arc, Mutex};
use std::thread;
use std::time::{Duration, Instant};

const VERSION: &str = "1.0.0";
const MAX_PRIME: u32 = 100_000;
const MAX_QUEUE_JOBS: u32 = 200_000;
const MAX_QUEUE_CAP: usize = 1024;
const MAX_RESPONSE_BYTES: usize = 1_048_576;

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

#[derive(Debug, PartialEq)]
struct BudgetReport {
    admitted: bool,
    offered_cores: f64,
    offered_ram_gib: f64,
    impact_weight: f64,
    cpu_weight: f64,
    gpu_weight: f64,
}

/// Evaluate node resource contribution using Solution Paper v1.1 §4.5 impact weights.
fn evaluate_budget(
    cpu_pct: u32,
    ram_pct: u32,
    vram_pct: u32,
    cores: u32,
    ram_gib: f64,
    has_gpu: bool,
    paused: bool,
) -> Result<BudgetReport, &'static str> {
    if cpu_pct > 90 || ram_pct > 80 || vram_pct > 90 {
        return Err("share percentage exceeds safety cap (cpu<=90, ram<=80, vram<=90)");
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
    // Measured impact weights from Solution Paper v1.1 §4.5:
    // CPU-only node: CPU 98.0%, RAM 0.4%, disk 1.0%, net 0.6%.
    // GPU-present node: CPU 56.6%, GPU 42.2%, RAM 0.4%, disk 0.5%, net 0.3%.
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
    Ok(BudgetReport {
        admitted,
        offered_cores,
        offered_ram_gib,
        impact_weight,
        cpu_weight: cpu_w,
        gpu_weight: gpu_w,
    })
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

/// Bounded-queue L3 scheduler with explicit back-pressure (Solution Paper v1.1 §3).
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
            "{{\"schema\":\"pasadhi.core.v1\",\"name\":\"pasadhi-core\",\"version\":\"{}\",\"language\":\"rust\",\"role\":\"resource-core-worker\",\"papers\":[\"PASADHI-Programming-Language-Benchmark-v1.0\",\"PASADHI-Solution-v1.1\",\"PSDI-White-Paper-v1.2\",\"Fireworks-Full-White-Paper-v1.1\"]}}",
            VERSION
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
                "{{\"schema\":\"pasadhi.core.budget.v1\",\"language\":\"rust\",\"admitted\":{},\"offered_cores\":{:.3},\"offered_ram_gib\":{:.3},\"impact_weight\":{:.4},\"cpu_weight\":{:.3},\"gpu_weight\":{:.3}}}",
                r.admitted, r.offered_cores, r.offered_ram_gib, r.impact_weight, r.cpu_weight, r.gpu_weight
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
        _ => Err("usage: pasadhi-core <version|prime-range|budget|queue|dispatch>".into()),
    };

    match result {
        Ok(line) => {
            println!("{line}");
        }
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
    fn budget_enforces_safety_caps_and_impact_weights() {
        let cpu_only = evaluate_budget(30, 25, 0, 8, 16.0, false, false).unwrap();
        assert!(cpu_only.admitted);
        assert!((cpu_only.offered_cores - 2.4).abs() < 1e-6);
        assert!((cpu_only.cpu_weight - 0.980).abs() < 1e-6);

        let with_gpu = evaluate_budget(50, 40, 50, 8, 16.0, true, false).unwrap();
        assert!((with_gpu.gpu_weight - 0.422).abs() < 1e-6);
        assert!(with_gpu.impact_weight > 0.45);

        let paused = evaluate_budget(50, 40, 0, 8, 16.0, false, true).unwrap();
        assert!(!paused.admitted);
        assert_eq!(paused.offered_cores, 0.0);

        assert!(evaluate_budget(95, 20, 0, 8, 16.0, false, false).is_err());
        assert!(evaluate_budget(30, 85, 0, 8, 16.0, false, false).is_err());
    }

    #[test]
    fn bounded_queue_completes_deterministically() {
        let a = run_bounded_queue(10_000, 2, 128).unwrap();
        let b = run_bounded_queue(10_000, 4, 64).unwrap();
        assert_eq!(a.completed, 10_000);
        assert_eq!(b.completed, 10_000);
        assert_eq!(a.checksum, b.checksum);
        assert!(run_bounded_queue(0, 2, 64).is_err());
        assert!(run_bounded_queue(100, 2, 2048).is_err());
    }
}
