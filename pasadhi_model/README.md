# PASADHI model development

## PASADHI-v1-0.25B

The initial architecture target for PASADHI Work 1.2.1 is registered at
[`models/PASADHI-v1-0.25B/model.json`](models/PASADHI-v1-0.25B/model.json).
It is a **design specification, not a trained or installable language model**:
there are no model weights, trained tokenizer, or production benchmarks yet.
The 250M parameter count is an architecture estimate, not a completed model.

The existing trained artifact below is still the small expert router. Its
82.5% score applies only to its 40-example routing evaluation and does not
measure generated language quality or PASADHI-v1-0.25B.

## PASADHI Expert Router 0.1.0

This is PASADHI's first internally trained model artifact. It is a small,
CPU-friendly **request router**, not a chat, coding, OCR, image or video
generator. It predicts which expert pack could handle a request and abstains
when its score is weak or ambiguous. It never executes the requested task.

The model is trained from scratch on first-party seed examples in `data/`
using sparse hashed character/word features and multiclass logistic regression.
Both training and inference use only the Python standard library; no Ollama,
external model weights, API, or network call is involved.

```powershell
python -m pasadhi_model.train_router
python -m pasadhi_model.router "ตรวจหา CVE และช่องโหว่ในโค้ดนี้"
python -m pasadhi_model.benchmark_router --rounds 10
```

The initial seed set is deliberately small and manually authored. The 40-row
`router_dev.jsonl` set was used during iteration; `router_eval.jsonl` is a
separate 40-row final measurement set with no exact text overlap. That final
score is still only a smoke measurement, not evidence of production accuracy
or calibrated confidence. Add reviewed, licensed, representative Thai and
English examples before routing real user work. The JSON response marks
`score_is_calibrated: false`; low-margin decisions return no selected expert.

Initial local run: 122 training examples, 40 final held-out examples, 8 expert
labels, 16,392 parameters, 149,113-byte JSON artifact, and 30.94 seconds of
pure-Python training on Windows 11. Final-set accuracy was 82.5%; warm
inference median was 1.319 ms and p95 2.230 ms over 100 repeated requests on
the same host. These figures describe only this small routing task and machine;
they do not compare generated-answer quality with a large language model. No
external corpus or pretrained weights were used.

The next PASADHI model releases should keep the router small and add separately
installable specialist packs. A pack's decision can request a capability but
must never grant filesystem, network, shell, or device permissions.

Language and coding expert design, including the research lessons from
Pathumma, Typhoon, ThaiLLM/THaLLE and coding models, is documented in
[`FAMILY_DESIGN.th.md`](FAMILY_DESIGN.th.md). Those generative expert weights
are not trained or installable yet.

The repeat-run measurement is recorded in
[`benchmark-v0.1-10rounds.json`](benchmark-v0.1-10rounds.json). All ten rounds
use the same 40 held-out examples and the same artifact; this measures repeat
consistency, not ten independent quality evaluations.
