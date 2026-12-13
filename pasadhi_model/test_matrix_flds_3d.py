"""Unit tests for PASADHI-v1-0.25B-MatrixFlds3D manifest, branchmask, 1+1=2, and bounded PQC."""
import json
from pathlib import Path
import subprocess
import sys

import numpy as np

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent))

from pasadhi_model.ai_model_domain_branchmask import evaluate_ecosystem_branchmask  # noqa: E402
from pasadhi_model.lang_context_predictor import LANG_CODES_14, evaluate_unbiased_14lang  # noqa: E402
from pasadhi_model.matrix_flds_3d import (  # noqa: E402
    CELLS_3D,
    FIELD_N,
    HIDDEN_SIZE,
    WORDS_3D,
    MatrixFlds3DPrototype,
    axis_reduction_accuracy,
    branchmask_popcnt_accuracy_np,
    make_pqc_challenge,
    pack_bits_u64,
    quantum_fidelity_proxy,
    solve_batched_linear,
)


def test_manifest_and_base60_alignment() -> None:
    manifest = json.loads((ROOT / "models" / "PASADHI-v1-0.25B-MatrixFlds3D" / "model.json").read_text(encoding="utf-8"))
    arch = manifest["architecture_candidate"]
    assert manifest["model_id"] == "PASADHI-v1-0.25B-MatrixFlds3D"
    assert manifest["installable"] is False
    assert manifest["weights"] is None
    assert arch["hidden_size"] == 1080
    assert arch["head_dim"] == 60
    assert CELLS_3D == 60 ** 3 == 216_000
    assert WORDS_3D == 3375
    assert CELLS_3D % 64 == 0


def test_one_plus_one_and_bounded_pqc_prototype() -> None:
    proto = MatrixFlds3DPrototype()
    res_math = proto.solve_one_plus_one()
    assert res_math["answer"] == 2
    assert res_math["correct"] is True
    assert res_math["verified_slots"] == CELLS_3D

    challenge = make_pqc_challenge()
    res_pqc = proto.solve_bounded_pqc_lwe(challenge["A"], challenge["t"], challenge["digest_prefix"])
    assert res_pqc["correct"] is True
    assert res_pqc["recovered_key"] == challenge["s_true"]


def test_batched_linear_quantum_proxy_and_field_step() -> None:
    rng = np.random.default_rng(7)
    a = rng.standard_normal((16, 8, 5))
    x = rng.standard_normal((16, 5, 1))
    pred = solve_batched_linear(a, a @ x, ridge=1e-9)
    assert axis_reduction_accuracy(pred, x, atol=1e-4)["global_accuracy_pct"] == 100.0
    assert quantum_fidelity_proxy(pred, x, shots=1024)["exact_mean_fidelity"] > 0.9999

    proto = MatrixFlds3DPrototype()
    toks = rng.standard_normal((1, FIELD_N, HIDDEN_SIZE), dtype=np.float32)
    gate = rng.integers(0, 2, size=(1, FIELD_N, FIELD_N, FIELD_N), dtype=np.uint8) > 0
    step = proto.forward_field_step(toks, gate)
    assert step["out_tokens_shape"] == [1, FIELD_N, HIDDEN_SIZE]
    assert step["cube_u64_words"] == WORDS_3D

    truth_w = pack_bits_u64(gate)
    matched, active, pct = branchmask_popcnt_accuracy_np(truth_w, truth_w, truth_w)
    assert matched == active
    assert pct == 100.0


def test_native_c20_branchmask_pqc_vs_math() -> None:
    native = ROOT / "native_matrixflds3d.exe"
    if native.exists():
        st = json.loads(subprocess.run([str(native), "self-test"], capture_output=True, text=True, check=True).stdout)
        assert st["ok"] is True
        bm = json.loads(subprocess.run([str(native), "bench-pqc-vs-math"], capture_output=True, text=True, check=True).stdout)
        assert bm["ok"] is True
        assert bm["math_1_plus_1_result"] == 2
        assert bm["pqc_found_branchmask"] == bm["pqc_planted_index"]
        rsa = json.loads(subprocess.run([str(native), "bench-rsa2048", "10"], capture_output=True, text=True, check=True).stdout)
        assert rsa["ok"] is True
        assert rsa["keys_per_cube"] == 105
        assert rsa["found_branchmask"] == rsa["planted_index"]


def test_unbiased_14lang_and_next_context_evaluator() -> None:
    ev = evaluate_unbiased_14lang()
    assert tuple(ev["languages"]) == LANG_CODES_14
    assert ev["total_heldout"] == 56
    assert 0.0 < ev["pasadhi_512trit_unweighted"]["lang_accuracy_pct"] <= 100.0
    assert ev["pasadhi_field60x60_ternary_qat"]["lang_accuracy_pct"] > ev["pasadhi_512trit_unweighted"]["lang_accuracy_pct"]
    assert ev["float32_logistic_baseline"]["lang_accuracy_pct"] >= 75.0


def test_ai_model_ecosystem_branchmask_positioning() -> None:
    eco = evaluate_ecosystem_branchmask()
    names = {m["name"] for m in eco["models"]}
    expected_user_models = {
        "Fable", "Opus", "Sonnet", "GPT-6", "GPT-5.6", "Gemini 4", "Gemini 3.7",
        "DeepSeek V4.1 Flash", "Muse Spark 1.3", "Muse Ember 1.1", "Grok 4.7",
        "Qwen3.8 Max", "Kimi K3", "Nano Banana", "Nano Banana Pro", "Seedream 4.0", "Inkling",
        "PASADHI-v1-0.25B-MatrixFlds3D",
    }
    assert expected_user_models <= names
    unique_pasadhi = eco["policies"]["offline_legacy_cpu_const_time_crypto_router"]
    assert unique_pasadhi["exact_agreement"] is True
    assert unique_pasadhi["matched_models"] == ["PASADHI-v1-0.25B-MatrixFlds3D"]
