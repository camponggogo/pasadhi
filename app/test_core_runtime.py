"""Tests for PASADHI v1.1.0 Hybrid Number-System Core (Sexagesimal L3 + Trit L4 + Binary PQC)."""
from pasadhi.app import DESKTOP_VERSION, core_runtime
from pasadhi.core import matrix


def test_patch_version_is_1_1_2():
    assert DESKTOP_VERSION == '1.1.2'


def test_budget_evaluation_matches_solution_paper_and_sexa_ticks():
    cpu_only = core_runtime.evaluate_budget(30, 25, 0, 8, 16.0, has_gpu=False, paused=False)
    assert cpu_only['admitted'] is True
    assert abs(cpu_only['offered_cores'] - 2.4) < 1e-6
    assert abs(cpu_only['cpu_weight'] - 0.980) < 1e-6
    assert cpu_only['impact_sexa_ticks'] > 0
    assert ';' in cpu_only['impact_sexa']

    with_gpu = core_runtime.evaluate_budget(50, 40, 50, 8, 16.0, has_gpu=True, paused=False)
    assert abs(with_gpu['gpu_weight'] - 0.422) < 1e-6
    assert with_gpu['impact_weight'] > 0.45

    paused = core_runtime.evaluate_budget(50, 40, 0, 8, 16.0, has_gpu=False, paused=True)
    assert paused['admitted'] is False
    assert paused['offered_cores'] == 0.0
    assert paused['impact_sexa_ticks'] == 0


def test_sexagesimal_split_zero_drift_for_divisors_of_60():
    for workers in (2, 3, 4, 5, 6, 10, 12, 15, 20, 30, 60):
        res = core_runtime.sexa_split(workers=workers)
        assert res['drift'] == 0
        assert res['allocated_ticks'] == core_runtime.SEXA_SCALE
        assert len(res['shares']) == workers
        assert len(set(res['shares'])) == 1
    weighted = core_runtime.sexa_split(weights=[1, 2, 4, 7])
    assert weighted['drift'] == 0
    assert sum(weighted['shares']) == core_runtime.SEXA_SCALE


def test_rust_trit_recall_supports_thai_and_english():
    if core_runtime.core_binary() is None:
        return
    candidates = [
        'User: นัดส่งรายงานงบประมาณวันศุกร์\nAssistant: รับทราบครับ',
        'User: remember private alpha phrase\nAssistant: stored local answer',
        'User: สูตรทำแกงเขียวหวานไก่\nAssistant: ใส่พริกแกงและกะทิ',
    ]
    th = core_runtime.trit_recall('นัดส่งรายงานงบประมาณวันศุกร์', candidates, top_k=2, threshold=0.20)
    assert th is not None
    assert th['language'] == 'rust'
    assert th['trit_dims'] == 512
    assert th['sig_bytes'] == 128
    assert th['matches'][0]['index'] == 0

    en = core_runtime.trit_recall('remember private alpha phrase', candidates, top_k=2, threshold=0.20)
    assert en is not None
    assert en['matches'][0]['index'] == 1


def test_rust_core_queue_when_built():
    if core_runtime.core_binary() is None:
        return
    summary = core_runtime.run_queue(jobs=5000, workers=2, cap=128)
    assert summary['language'] == 'rust'
    assert summary['completed'] == 5000
    assert summary['queue_cap'] == 128


def test_cpp_binary_and_trit_kernels():
    res_f32 = matrix.native_kernel_gemm(size=64, mode='gemm-f32', block=32)
    assert res_f32['size'] == 64
    assert res_f32['gflops'] > 0
    res_i8 = matrix.native_kernel_gemm(size=64, mode='gemm-int8', block=32)
    assert res_i8['size'] == 64
    assert res_i8['gflops'] > 0
    if core_runtime.kernel_binary() is not None:
        assert res_f32['language'] == 'cpp'
        assert res_i8['language'] == 'cpp'
        lut5 = matrix.native_trit_gemv(m=256, k=256, mode='gemv-trit-lut5')
        pop = matrix.native_trit_gemv(m=256, k=256, mode='gemv-trit-popcnt')
        assert lut5['mode'] == 'gemv-trit-lut5' and lut5['gops'] > 0
        assert pop['mode'] == 'gemv-trit-popcnt' and pop['gops'] > 0


def test_runtime_summary_reports_hybrid_number_systems():
    summary = core_runtime.runtime_summary()
    assert 'Hybrid Number-System' in summary['architecture']
    assert 'Sexagesimal' in summary['core']['l3_scheduler']
    assert 'Trit' in summary['core']['l4_recall']
    assert summary['transport']['number_system'] == 'Binary'
    assert 'gemv-trit-popcnt' in summary['kernel']['modes']
    assert 'pasadhi-v1.1-white-paper' in summary['papers']
