"""Train the PASADHI expert router using only Python's standard library."""
import argparse
import hashlib
import json
from pathlib import Path
import random
import time

from pasadhi_model.router import DEFAULT_ARTIFACT, FEATURES, ExpertRouter, feature_vector


ROOT = Path(__file__).resolve().parent
TRAIN = ROOT / 'data' / 'router_train.jsonl'
EVAL = ROOT / 'data' / 'router_eval.jsonl'
EXPERTS = ('chat', 'code', 'pdf_ocr', 'vision', 'speech', 'image_gen', 'video_gen', 'security_review')


def read_rows(path):
    rows = [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines() if line.strip()]
    if not rows or any(not isinstance(row.get('text'), str) or row.get('label') not in EXPERTS for row in rows):
        raise ValueError(f'Invalid training data in {path}')
    return rows


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def softmax(logits):
    peak = max(logits)
    values = [__import__('math').exp(max(-40.0, value - peak)) for value in logits]
    total = sum(values) or 1.0
    return [value / total for value in values]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--epochs', type=int, default=1200)
    parser.add_argument('--seed', type=int, default=713)
    parser.add_argument('--output', type=Path, default=DEFAULT_ARTIFACT)
    args = parser.parse_args()
    if not 50 <= args.epochs <= 10000:
        raise ValueError('Epochs must be between 50 and 10000')
    started = time.perf_counter()
    rng = random.Random(args.seed)
    train_rows, eval_rows = read_rows(TRAIN), read_rows(EVAL)
    train_x = [[(index, value) for index, value in enumerate(feature_vector(row['text'])) if value]
               for row in train_rows]
    train_y = [EXPERTS.index(row['label']) for row in train_rows]
    weights = [[0.0] * FEATURES for _ in EXPERTS]
    biases = [0.0] * len(EXPERTS)
    learning_rate, l2 = 0.08, 0.0005
    # Online multiclass logistic regression; sparse hashed n-gram updates keep training cheap.
    for _epoch in range(args.epochs):
        order = list(range(len(train_x)))
        rng.shuffle(order)
        for row_index in order:
            features, label = train_x[row_index], train_y[row_index]
            logits = [biases[c] + sum(weights[c][index] * value for index, value in features)
                      for c in range(len(EXPERTS))]
            probabilities = softmax(logits)
            for c, probability in enumerate(probabilities):
                gradient = probability - (1.0 if c == label else 0.0)
                biases[c] -= learning_rate * gradient
                row = weights[c]
                for index, value in features:
                    row[index] -= learning_rate * (gradient * value + l2 * row[index])

    artifact = {
        'schema_version': 1,
        'model_id': 'pasadhi-expert-router',
        'model_version': '0.1.0',
        'architecture': 'sparse-hashed-ngram-multiclass-logistic-regression',
        'feature_count': FEATURES,
        'experts': list(EXPERTS),
        'weights': [[round(value, 6) for value in row] for row in weights],
        'bias': [round(value, 6) for value in biases],
        'training': {'seed': args.seed, 'epochs': args.epochs, 'examples': len(train_rows),
                     'dataset_sha256': sha(TRAIN), 'dependencies': 'Python standard library only'},
        'evaluation': {'examples': len(eval_rows), 'accuracy': None,
                       'per_expert_accuracy': {}, 'dataset_sha256': sha(EVAL),
                       'confidence_calibrated': False},
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    temporary = args.output.with_suffix(args.output.suffix + '.tmp')
    temporary.write_text(json.dumps(artifact, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    temporary.replace(args.output)
    model = ExpertRouter(args.output)
    predictions = [model.classify(row['text'])['alternatives'][0]['expert'] for row in eval_rows]
    correct = [predicted == row['label'] for predicted, row in zip(predictions, eval_rows)]
    per_expert = {}
    for expert in EXPERTS:
        selected = [result for result, row in zip(correct, eval_rows) if row['label'] == expert]
        per_expert[expert] = round(sum(selected) / len(selected), 4) if selected else None
    accuracy = round(sum(correct) / len(correct), 4)
    artifact['evaluation']['accuracy'] = accuracy
    artifact['evaluation']['per_expert_accuracy'] = per_expert
    temporary.write_text(json.dumps(artifact, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    temporary.replace(args.output)
    print(json.dumps({'artifact': str(args.output), 'bytes': args.output.stat().st_size,
                      'train_examples': len(train_rows), 'heldout_examples': len(eval_rows),
                      'heldout_accuracy': accuracy, 'per_expert_accuracy': per_expert,
                      'training_seconds': round(time.perf_counter() - started, 2),
                      'parameter_count': len(EXPERTS) * (FEATURES + 1),
                      'runtime_dependencies': 'Python standard library only',
                      'sample': model.classify('ตรวจโค้ดเพื่อหาช่องโหว่และความเสี่ยง')},
                     ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
