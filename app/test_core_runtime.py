"""Tests for PASADHI v1.0.0 polyglot runtime bridge (Rust core + C++20 kernel)."""
from pasadhi.app import DESKTOP_VERSION, core_runtime
from pasadhi.core import matrix


def test_major_version_is_1_0_0():
    assert DESKTOP_VERSION == '1.0.0'


def test_budget_evaluation_matches_solution_paper_weights():
    cpu_only = core_runtime.evaluate_budget(30, 25, 0, 8, 16.0, has_gpu=False, paused=False)
    assert cpu_only['admitted'] is True
    assert abs(cpu_only['offered_cores'] - 2.4) < 1e-6
    assert abs(cpu_only['cpu_weight'] - 0.980) < 1e-6

    with_gpu = core_runtime.evaluate_budget(50, 40, 50, 8, 16.0, has_gpu=True, paused=False)
    assert abs(with_gpu['gpu_weight'] - 0.422) < 1e-6
    assert with_gpu['impact_weight'] > 0.45

    paused = core_runtime.evaluate_budget(50, 40, 0, 8, 16.0, has_gpu=False, paused=True)
    assert paused['admitted'] is False
    assert paused['offered_cores'] == 0.0


def test_rust_core_queue_when_built():
    if core_runtime.core_binary() is None:
        return
    summary = core_runtime.run_queue(jobs=5000, workers=2, cap=128)
    assert summary['language'] == 'rust'
    assert summary['completed'] == 5000
    assert summary['queue_cap'] == 128


def test_cpp_kernel_gemm_and_fallback():
    res_f32 = matrix.native_kernel_gemm(size=64, mode='gemm-f32', block=32)
    assert res_f32['size'] == 64
    assert res_f32['gflops'] > 0
    res_i8 = matrix.native_kernel_gemm(size=64, mode='gemm-int8', block=32)
    assert res_i8['size'] == 64
    assert res_i8['gflops'] > 0
    if core_runtime.kernel_binary() is not None:
        assert res_f32['language'] == 'cpp'
        assert res_i8['language'] == 'cpp'


def test_runtime_summary_lists_all_governing_papers():
    summary = core_runtime.runtime_summary()
    assert summary['core']['language'] == 'Rust'
    assert 'Go' in summary['transport']['language']
    assert summary['kernel']['language'] == 'C++20'
    for paper_id in ('language-benchmark-v1.0', 'psdi-v1.2', 'solution-v1.1', 'docker-fleet', 'fireworks-v1.1'):
        assert paper_id in summary['papers']
