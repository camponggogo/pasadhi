"""Orchestrate 100 simultaneous MatrixFlds3D + 14-Language test instances across 10 Docker workers.

Measures Mean, Sample SD, MAD from Mean (mean(|x - mean|)), Max Deviation from Mean,
95% CI, p50/p95/p99, throughput, and checksum determinism across concurrent waves.
Also runs a head-to-head 14-language unbiased LLM comparison via local Ollama runtime.
"""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import re
import socket
import statistics
import subprocess
import sys
import threading
import time
from typing import Any
import urllib.request

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent))

from pasadhi_model.lang_context_predictor import (  # noqa: E402
    CONTEXT_LABELS,
    HELDOUT_14LANG_EVAL,
    LANG_CODES_14,
    evaluate_unbiased_14lang,
)
from pasadhi_model.matrix_flds_3d import _wait_ollama_tags, _ollama_post, _free_port  # noqa: E402

DOCKER_IMAGE = "pasadhi-bench:latest"
NUM_WORKERS = 10
CONCURRENT_INSTANCES = 100
WAVES = 3
BASE_PORT = 18101
OLLAMA_EXE = Path(os.path.expandvars(r"%LOCALAPPDATA%\PASADHI\ollama-runtime\ollama.exe"))
OLLAMA_MODELS_DIR = Path(os.path.expandvars(r"%LOCALAPPDATA%\PASADHI\vps-models"))


def summarize_deviation(values: list[float]) -> dict[str, float]:
    """Compute Mean, SD, CV%, Mean Absolute Deviation from Mean (MAD), Max Dev from Mean, 95% CI & quantiles."""
    n = len(values)
    if n == 0:
        return {}
    mean_v = statistics.mean(values)
    sd_v = statistics.stdev(values) if n > 1 else 0.0
    abs_devs = [abs(v - mean_v) for v in values]
    mad_v = statistics.mean(abs_devs)
    max_dev = max(abs_devs)
    ci95 = (1.984 * sd_v / (n ** 0.5)) if n >= 30 else (2.0 * sd_v / (n ** 0.5))
    sorted_v = sorted(values)
    p50 = statistics.median(sorted_v)
    p95 = sorted_v[min(n - 1, int(0.95 * (n - 1)))]
    p99 = sorted_v[min(n - 1, int(0.99 * (n - 1)))]
    return {
        "n": n,
        "mean": round(mean_v, 4),
        "sd": round(sd_v, 4),
        "cv_pct": round((100.0 * sd_v / mean_v) if mean_v else 0.0, 2),
        "mad_from_mean": round(mad_v, 4),
        "mad_pct_of_mean": round((100.0 * mad_v / mean_v) if mean_v else 0.0, 2),
        "max_dev_from_mean": round(max_dev, 4),
        "ci95_halfwidth": round(ci95, 4),
        "min": round(sorted_v[0], 4),
        "p50": round(p50, 4),
        "p95": round(p95, 4),
        "p99": round(p99, 4),
        "max": round(sorted_v[-1], 4),
    }


def start_docker_workers(num_workers: int = NUM_WORKERS) -> list[dict[str, Any]]:
    workers: list[dict[str, Any]] = []
    mount_src = str(ROOT).replace("\\", "/")
    # Clean any stale worker containers first
    for i in range(num_workers):
        name = f"pasadhi-mf3d-w{i + 1:02d}"
        subprocess.run(["docker", "rm", "-f", name], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    for i in range(num_workers):
        name = f"pasadhi-mf3d-w{i + 1:02d}"
        port = BASE_PORT + i
        cmd = [
            "docker", "run", "-d", "--rm",
            "--name", name,
            "--memory", "160m",
            "-e", f"PASADHI_WORKER_ID={name}",
            "-e", "OPENBLAS_NUM_THREADS=1",
            "-e", "OMP_NUM_THREADS=1",
            "-e", "MKL_NUM_THREADS=1",
            "-p", f"127.0.0.1:{port}:8080",
            "-v", f"{mount_src}:/app/pasadhi_model:ro",
            DOCKER_IMAGE,
            "python3", "/app/pasadhi_model/docker_worker_server.py",
        ]
        res = subprocess.run(cmd, capture_output=True, text=True, check=True)
        workers.append({"worker_id": name, "port": port, "container_id": res.stdout.strip()[:12]})

    # Wait for all worker health endpoints
    deadline = time.time() + 45.0
    for w in workers:
        url = f"http://127.0.0.1:{w['port']}/health"
        while time.time() < deadline:
            try:
                with urllib.request.urlopen(url, timeout=1.5) as r:
                    if r.status == 200:
                        break
            except Exception:
                time.sleep(0.2)
        else:
            raise RuntimeError(f"Docker worker {w['worker_id']} did not become healthy in time")
    return workers


def stop_docker_workers(workers: list[dict[str, Any]]) -> None:
    names = [w["worker_id"] for w in workers]
    if names:
        subprocess.run(["docker", "rm", "-f", *names], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def run_docker_100_concurrent_waves(workers: list[dict[str, Any]], waves: int = WAVES) -> dict[str, Any]:
    # Warmup 1 call per worker
    for idx, w in enumerate(workers):
        req = urllib.request.Request(
            f"http://127.0.0.1:{w['port']}/run",
            data=json.dumps({"instance_id": idx, "wave_id": 0}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=30) as r:
            _ = json.loads(r.read().decode("utf-8"))

    all_records: list[dict[str, Any]] = []
    wave_summaries: list[dict[str, Any]] = []

    for wave_id in range(1, waves + 1):
        barrier = threading.Barrier(CONCURRENT_INSTANCES)

        def _invoke(inst_id: int) -> dict[str, Any]:
            w = workers[inst_id % len(workers)]
            url = f"http://127.0.0.1:{w['port']}/run"
            payload = json.dumps({"instance_id": inst_id, "wave_id": wave_id}).encode("utf-8")
            barrier.wait(timeout=30.0)
            t0 = time.perf_counter()
            req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"}, method="POST")
            try:
                with urllib.request.urlopen(req, timeout=60) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
                data["client_rtt_ms"] = round((time.perf_counter() - t0) * 1000.0, 3)
                data["ok"] = True
                return data
            except Exception as exc:
                return {
                    "worker_id": w["worker_id"],
                    "wave_id": wave_id,
                    "instance_id": inst_id,
                    "client_rtt_ms": round((time.perf_counter() - t0) * 1000.0, 3),
                    "ok": False,
                    "error": str(exc),
                }

        wall_t0 = time.perf_counter()
        with ThreadPoolExecutor(max_workers=CONCURRENT_INSTANCES) as pool:
            recs = list(pool.map(_invoke, range(CONCURRENT_INSTANCES)))
        wall_sec = time.perf_counter() - wall_t0

        ok_recs = [r for r in recs if r.get("ok")]
        errors = len(recs) - len(ok_recs)
        wave_summaries.append({
            "wave_id": wave_id,
            "concurrent_instances": CONCURRENT_INSTANCES,
            "success_count": len(ok_recs),
            "error_count": errors,
            "wall_clock_sec": round(wall_sec, 4),
            "aggregate_throughput_inst_per_sec": round(len(ok_recs) / wall_sec, 2),
            "client_rtt_ms": summarize_deviation([r["client_rtt_ms"] for r in ok_recs]),
            "worker_exec_ms": summarize_deviation([r["worker_exec_ms"] for r in ok_recs]),
        })
        all_records.extend(recs)

    ok_all = [r for r in all_records if r.get("ok")]
    per_worker: dict[str, dict[str, Any]] = {}
    for w in workers:
        wid = w["worker_id"]
        sub = [r for r in ok_all if r.get("worker_id") == wid]
        per_worker[wid] = {
            "count": len(sub),
            "client_rtt_ms": summarize_deviation([r["client_rtt_ms"] for r in sub]),
            "worker_exec_ms": summarize_deviation([r["worker_exec_ms"] for r in sub]),
        }

    return {
        "docker_workers": len(workers),
        "concurrent_per_wave": CONCURRENT_INSTANCES,
        "waves": waves,
        "total_runs": len(all_records),
        "total_success": len(ok_all),
        "total_errors": len(all_records) - len(ok_all),
        "aggregate_client_rtt_ms": summarize_deviation([r["client_rtt_ms"] for r in ok_all]),
        "aggregate_worker_exec_ms": summarize_deviation([r["worker_exec_ms"] for r in ok_all]),
        "deterministic_metrics_across_all_runs": {
            "trit512_lang_acc_pct": summarize_deviation([r["trit512_lang_acc_pct"] for r in ok_all]),
            "field60_lang_acc_pct": summarize_deviation([r["field60_lang_acc_pct"] for r in ok_all]),
            "f32_lang_acc_pct": summarize_deviation([r["f32_lang_acc_pct"] for r in ok_all]),
            "field60_ctx_acc_pct": summarize_deviation([r["field60_ctx_acc_pct"] for r in ok_all]),
            "f32_ctx_acc_pct": summarize_deviation([r["f32_ctx_acc_pct"] for r in ok_all]),
            "axb_mae": summarize_deviation([r["axb_mae"] for r in ok_all]),
            "rsa2048_matched": summarize_deviation([float(r["rsa2048_matched"]) for r in ok_all]),
            "hard_noisy_lwe_recovered_count": sum(int(r["hard_noisy_lwe_4x4_recovered"]) for r in ok_all),
            "distinct_checksums_modulo_worker_seed": len({r["checksum"] for r in ok_all}),
        },
        "waves_breakdown": wave_summaries,
        "per_worker_stats": per_worker,
        "raw_records_sample_wave1": [r for r in ok_all if r["wave_id"] == 1],
    }


def benchmark_llms_14lang_subset(models: list[str]) -> list[dict[str, Any]]:
    """Run local Ollama models on 14 balanced adversarial prompts (1 per EN,CN,HI,ES,FR,AR,BN,RU,PT,UR,TH,JP,KR,RS)."""
    if not OLLAMA_EXE.exists() or not OLLAMA_MODELS_DIR.exists():
        return []
    # Pick 1 hard item per language (prefer paraphrased adversarial sentence where available!)
    by_lang: dict[str, dict[str, Any]] = {}
    for row in HELDOUT_14LANG_EVAL:
        lg = row["lang"]
        if lg not in by_lang or row["paraphrased"]:
            by_lang[lg] = row
    sample_14 = [by_lang[c] for c in LANG_CODES_14]
    allowed_ctx = ", ".join(CONTEXT_LABELS)
    codes_str = ",".join(LANG_CODES_14)

    out: list[dict[str, Any]] = []
    for name in models:
        port = _free_port()
        base_url = f"http://127.0.0.1:{port}"
        env = os.environ.copy()
        env["OLLAMA_MODELS"] = str(OLLAMA_MODELS_DIR)
        env["OLLAMA_HOST"] = f"127.0.0.1:{port}"
        proc = subprocess.Popen([str(OLLAMA_EXE), "serve"], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        entry: dict[str, Any] = {"model": name}
        try:
            avail = _wait_ollama_tags(base_url)
            if name not in avail:
                entry["error"] = "not installed"
                out.append(entry)
                continue
            lang_ok = ctx_ok = para_ok = para_n = 0
            latencies: list[float] = []
            details = []
            for row in sample_14:
                prompt = (
                    f"Identify language code strictly from {{{codes_str}}} and predict next context from {{{allowed_ctx}}}.\n"
                    f"Text: {row['text']}\n"
                    "Reply strictly as: LANG=<code> NEXT=<context>"
                )
                t0 = time.perf_counter()
                r = _ollama_post(
                    base_url,
                    "/api/generate",
                    {"model": name, "prompt": prompt, "stream": False, "keep_alive": "2m",
                     "options": {"temperature": 0.0, "num_predict": 32}},
                    timeout=120,
                )
                ms = (time.perf_counter() - t0) * 1000.0
                latencies.append(ms)
                txt = (r.get("response") or "").strip()
                l_hit = bool(re.search(rf"\b{row['lang']}\b", txt.upper()))
                c_hit = row["next_context"] in txt.lower()
                lang_ok += int(l_hit)
                ctx_ok += int(c_hit)
                if row["paraphrased"]:
                    para_n += 1
                    para_ok += int(c_hit)
                details.append({"expected_lang": row["lang"], "expected_ctx": row["next_context"], "paraphrased": row["paraphrased"], "l_hit": l_hit, "c_hit": c_hit, "ms": round(ms, 1), "resp": txt[:80]})
            entry.update({
                "tested": len(sample_14),
                "lang_accuracy_pct": round(100.0 * lang_ok / len(sample_14), 2),
                "context_accuracy_pct": round(100.0 * ctx_ok / len(sample_14), 2),
                "paraphrased_context_accuracy_pct": round(100.0 * para_ok / para_n, 2) if para_n else 0.0,
                "latency_ms": summarize_deviation(latencies),
                "details": details,
            })
        except Exception as exc:
            entry["error"] = str(exc)
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
        out.append(entry)
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description="PASADHI Docker 100-concurrent unbiased 14-lang benchmark")
    parser.add_argument("--waves", type=int, default=WAVES)
    parser.add_argument("--workers", type=int, default=NUM_WORKERS)
    parser.add_argument("--skip-llm", action="store_true")
    parser.add_argument("--out", type=Path, default=ROOT / "benchmark-docker-100concurrent-unbiased.json")
    args = parser.parse_args()

    single_unbiased = evaluate_unbiased_14lang()
    workers = start_docker_workers(args.workers)
    try:
        docker_stats = run_docker_100_concurrent_waves(workers, waves=args.waves)
    finally:
        stop_docker_workers(workers)

    llm_14lang = [] if args.skip_llm else benchmark_llms_14lang_subset(
        ["gemma3:270m", "gemma3:4b", "hf.co/nectec/Pathumma-llm-text-1.0.0:Q4_K_M"]
    )

    report = {
        "schema": "pasadhi.unbiased.docker100.v1",
        "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "host_docker_info": {"image": DOCKER_IMAGE, "workers": args.workers, "concurrent_instances_per_wave": CONCURRENT_INSTANCES, "waves": args.waves},
        "single_host_unbiased_14lang": single_unbiased,
        "docker_100_concurrent": docker_stats,
        "llm_14lang_adversarial_comparison": llm_14lang,
    }
    args.out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    # Print compact summary to stdout
    compact = {
        "single_host_unbiased_14lang": {
            "pasadhi_512trit_unweighted": single_unbiased["pasadhi_512trit_unweighted"],
            "pasadhi_field60x60_ternary_qat": single_unbiased["pasadhi_field60x60_ternary_qat"],
            "float32_logistic_baseline": single_unbiased["float32_logistic_baseline"],
        },
        "docker_100_concurrent_summary": {
            "total_runs": docker_stats["total_runs"],
            "total_success": docker_stats["total_success"],
            "total_errors": docker_stats["total_errors"],
            "aggregate_client_rtt_ms": docker_stats["aggregate_client_rtt_ms"],
            "aggregate_worker_exec_ms": docker_stats["aggregate_worker_exec_ms"],
            "waves_breakdown": docker_stats["waves_breakdown"],
            "deterministic_metrics": docker_stats["deterministic_metrics_across_all_runs"],
        },
        "llm_14lang_summary": [
            {k: v for k, v in m.items() if k != "details"} for m in llm_14lang
        ],
    }
    print(json.dumps(compact, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
