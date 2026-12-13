"""Repeat a fixed held-out router benchmark and report reproducible measurements."""
import argparse
import hashlib
import json
from pathlib import Path
import statistics
import time

from pasadhi_model.router import DEFAULT_ARTIFACT, ExpertRouter


EVALUATION = Path(__file__).with_name('data') / 'router_eval.jsonl'


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--rounds', type=int, default=10)
    parser.add_argument('--artifact', type=Path, default=DEFAULT_ARTIFACT)
    parser.add_argument('--evaluation', type=Path, default=EVALUATION)
    args = parser.parse_args()
    if not 1 <= args.rounds <= 100:
        raise ValueError('Rounds must be between 1 and 100')
    rows = [json.loads(line) for line in args.evaluation.read_text(encoding='utf-8').splitlines()
            if line.strip()]
    if not rows or len(rows) > 1000:
        raise ValueError('Evaluation data must contain 1 to 1000 examples')
    model = ExpertRouter(args.artifact)
    rounds, all_predictions = [], []
    started = time.perf_counter()
    for number in range(args.rounds):
        predictions = []
        latencies = []
        for row in rows:
            before = time.perf_counter()
            result = model.classify(row['text'])
            latencies.append((time.perf_counter() - before) * 1000)
            predictions.append(result['alternatives'][0]['expert'])
        accuracy = sum(prediction == row['label']
                       for prediction, row in zip(predictions, rows)) / len(rows)
        rounds.append({'round': number + 1, 'accuracy': round(accuracy, 4),
                       'inferences': len(rows),
                       'latency_ms_median': round(statistics.median(latencies), 3),
                       'latency_ms_p95': round(sorted(latencies)[int(.95 * (len(latencies) - 1))], 3)})
        all_predictions.append(predictions)
    deterministic = all(prediction == all_predictions[0] for prediction in all_predictions[1:])
    print(json.dumps({'model_id': 'pasadhi-expert-router', 'rounds': rounds,
                      'round_count': args.rounds, 'examples_per_round': len(rows),
                      'total_inferences': args.rounds * len(rows),
                      'mean_accuracy': round(statistics.mean(row['accuracy'] for row in rounds), 4),
                      'deterministic_predictions': deterministic,
                      'artifact_sha256': digest(args.artifact),
                      'evaluation_sha256': digest(args.evaluation),
                      'total_seconds': round(time.perf_counter() - started, 3)},
                     ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
