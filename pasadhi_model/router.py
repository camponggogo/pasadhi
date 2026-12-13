"""Pure-Python inference for the internally trained PASADHI expert router."""
import hashlib
import json
import math
from pathlib import Path
import re
import unicodedata


FEATURES = 2048
MAX_TEXT_CHARS = 4096
ALLOWED_EXPERTS = {'chat', 'code', 'pdf_ocr', 'vision', 'speech', 'image_gen', 'video_gen', 'security_review'}
DEFAULT_ARTIFACT = Path(__file__).with_name('artifacts') / 'router-v0.1.json'


def feature_vector(text):
    if not isinstance(text, str) or len(text) > MAX_TEXT_CHARS:
        raise ValueError(f'Router input must be text up to {MAX_TEXT_CHARS} characters')
    normalized = unicodedata.normalize('NFKC', text).casefold()
    values = {}
    spans = [part for part in re.split(r'\s+', normalized) if part]
    for span in spans:
        terms = re.findall(r'[^\W_]+', span, flags=re.UNICODE)
        features = [('w:' + term) for term in terms]
        features.extend('c:' + span[i:i + size]
                        for size in (2, 3, 4)
                        for i in range(max(0, len(span) - size + 1)))
        for feature in features:
            digest = hashlib.blake2s(feature.encode('utf-8'), digest_size=4).digest()
            key = int.from_bytes(digest, 'little') % FEATURES
            values[key] = values.get(key, 0.0) + (1.0 if digest[0] & 1 else -1.0)
    norm = sum(value * value for value in values.values()) ** 0.5 or 1.0
    vector = [0.0] * FEATURES
    for key, value in values.items():
        vector[key] = value / norm
    return vector


def _softmax(logits):
    peak = max(logits)
    values = [math.exp(max(-40.0, value - peak)) for value in logits]
    total = sum(values) or 1.0
    return [value / total for value in values]


class ExpertRouter:
    def __init__(self, artifact=DEFAULT_ARTIFACT):
        self.path = Path(artifact)
        if self.path.stat().st_size > 16 * 1024 * 1024:
            raise ValueError('PASADHI router artifact exceeds its size limit')
        data = json.loads(self.path.read_text(encoding='utf-8'))
        if data.get('schema_version') != 1 or data.get('feature_count') != FEATURES:
            raise ValueError('Unsupported PASADHI router artifact')
        self.experts = data['experts']
        self.weights = data['weights']
        self.bias = data['bias']
        if (not 2 <= len(self.experts) <= 32 or not set(self.experts) <= ALLOWED_EXPERTS
                or len(self.weights) != len(self.experts)
                or len(self.bias) != len(self.experts)
                or any(not isinstance(row, list) or len(row) != FEATURES for row in self.weights)):
            raise ValueError('Invalid PASADHI router artifact dimensions')
        if any(not math.isfinite(value) for row in self.weights for value in row):
            raise ValueError('PASADHI router artifact has non-finite weights')
        if any(not math.isfinite(value) for value in self.bias):
            raise ValueError('PASADHI router artifact has non-finite biases')

    def classify(self, text, *, threshold=0.55, margin=0.10):
        x = feature_vector(text)
        scores = [sum(weight * value for weight, value in zip(row, x)) + bias
                  for row, bias in zip(self.weights, self.bias)]
        probabilities = _softmax(scores)
        order = sorted(range(len(probabilities)), key=probabilities.__getitem__, reverse=True)
        best, second = order[:2]
        confidence = probabilities[best]
        needs_review = confidence < threshold or confidence - probabilities[second] < margin
        return {'schema_version': 1,
                'model_id': 'pasadhi-expert-router',
                'predicted_expert': None if needs_review else self.experts[best],
                'score': round(confidence, 4),
                'alternatives': [{'expert': self.experts[i], 'score': round(probabilities[i], 4)}
                                 for i in order[:3]],
                'needs_review': needs_review,
                'score_is_calibrated': False}


def main():
    import argparse
    parser = argparse.ArgumentParser(description='Classify a request into a PASADHI expert pack')
    parser.add_argument('text')
    parser.add_argument('--artifact', type=Path, default=DEFAULT_ARTIFACT)
    args = parser.parse_args()
    print(json.dumps(ExpertRouter(args.artifact).classify(args.text), ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
