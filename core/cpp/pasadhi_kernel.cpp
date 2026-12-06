// PASADHI v1.0.0 Isolated Native Matrix Kernel (C++20, stdlib-only).
//
// Architectural basis:
// - PASADHI Programming Language Benchmark v1.0 §3 (C++ for isolated native
//   kernels when profiling identifies a compute bottleneck; 5.02 MiB peak RAM).
// - PASADHI Solution Paper v1.1 §2-4 (matrix-first tiled GEMM, int8 before
//   fp32, blocking before threads, keep the inner loop local).
// - PASADHI Docker Fleet Benchmark (deterministic GEMM numeric verification).

#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <iomanip>
#include <iostream>
#include <sstream>
#include <string>
#include <vector>

namespace {

constexpr const char* kVersion = "1.0.0";
constexpr int kMaxDim = 1024;

std::vector<float> make_matrix(int n, uint32_t seed) {
    std::vector<float> m(static_cast<size_t>(n) * n);
    uint32_t state = seed;
    for (float& v : m) {
        state = state * 1664525u + 1013904223u;
        const int32_t centered = static_cast<int32_t>((state >> 16) & 0xFFFFu) - 32768;
        v = static_cast<float>(centered) / 32768.0f;
    }
    return m;
}

std::vector<float> gemm_f32_blocked(const std::vector<float>& a,
                                    const std::vector<float>& b,
                                    int n,
                                    int block) {
    std::vector<float> c(static_cast<size_t>(n) * n, 0.0f);
    for (int ii = 0; ii < n; ii += block) {
        const int i_end = std::min(ii + block, n);
        for (int pp = 0; pp < n; pp += block) {
            const int p_end = std::min(pp + block, n);
            for (int jj = 0; jj < n; jj += block) {
                const int j_end = std::min(jj + block, n);
                for (int i = ii; i < i_end; ++i) {
                    float* c_row = &c[static_cast<size_t>(i) * n];
                    for (int p = pp; p < p_end; ++p) {
                        const float a_ip = a[static_cast<size_t>(i) * n + p];
                        const float* b_row = &b[static_cast<size_t>(p) * n];
                        for (int j = jj; j < j_end; ++j) {
                            c_row[j] += a_ip * b_row[j];
                        }
                    }
                }
            }
        }
    }
    return c;
}

struct QuantisedMatrix {
    std::vector<int8_t> values;
    std::vector<float> scale;
};

QuantisedMatrix quantise_rows(const std::vector<float>& m, int n) {
    QuantisedMatrix q;
    q.values.resize(static_cast<size_t>(n) * n);
    q.scale.resize(static_cast<size_t>(n), 1.0f);
    for (int i = 0; i < n; ++i) {
        float max_abs = 0.0f;
        for (int j = 0; j < n; ++j) {
            max_abs = std::max(max_abs, std::fabs(m[static_cast<size_t>(i) * n + j]));
        }
        const float sc = (max_abs == 0.0f) ? 1.0f : (max_abs / 127.0f);
        q.scale[static_cast<size_t>(i)] = sc;
        const float inv = 1.0f / sc;
        for (int j = 0; j < n; ++j) {
            const int rounded = static_cast<int>(std::lround(m[static_cast<size_t>(i) * n + j] * inv));
            q.values[static_cast<size_t>(i) * n + j] =
                static_cast<int8_t>(std::clamp(rounded, -127, 127));
        }
    }
    return q;
}

QuantisedMatrix quantise_cols(const std::vector<float>& m, int n) {
    QuantisedMatrix q;
    q.values.resize(static_cast<size_t>(n) * n);
    q.scale.resize(static_cast<size_t>(n), 1.0f);
    for (int j = 0; j < n; ++j) {
        float max_abs = 0.0f;
        for (int i = 0; i < n; ++i) {
            max_abs = std::max(max_abs, std::fabs(m[static_cast<size_t>(i) * n + j]));
        }
        const float sc = (max_abs == 0.0f) ? 1.0f : (max_abs / 127.0f);
        q.scale[static_cast<size_t>(j)] = sc;
        const float inv = 1.0f / sc;
        for (int i = 0; i < n; ++i) {
            const int rounded = static_cast<int>(std::lround(m[static_cast<size_t>(i) * n + j] * inv));
            q.values[static_cast<size_t>(i) * n + j] =
                static_cast<int8_t>(std::clamp(rounded, -127, 127));
        }
    }
    return q;
}

std::vector<float> gemm_int8_blocked(const QuantisedMatrix& a,
                                     const QuantisedMatrix& b,
                                     int n,
                                     int block) {
    std::vector<int32_t> acc(static_cast<size_t>(n) * n, 0);
    for (int ii = 0; ii < n; ii += block) {
        const int i_end = std::min(ii + block, n);
        for (int pp = 0; pp < n; pp += block) {
            const int p_end = std::min(pp + block, n);
            for (int jj = 0; jj < n; jj += block) {
                const int j_end = std::min(jj + block, n);
                for (int i = ii; i < i_end; ++i) {
                    int32_t* acc_row = &acc[static_cast<size_t>(i) * n];
                    for (int p = pp; p < p_end; ++p) {
                        const int32_t a_ip = static_cast<int32_t>(a.values[static_cast<size_t>(i) * n + p]);
                        const int8_t* b_row = &b.values[static_cast<size_t>(p) * n];
                        for (int j = jj; j < j_end; ++j) {
                            acc_row[j] += a_ip * static_cast<int32_t>(b_row[j]);
                        }
                    }
                }
            }
        }
    }
    std::vector<float> out(static_cast<size_t>(n) * n, 0.0f);
    for (int i = 0; i < n; ++i) {
        const float s_i = a.scale[static_cast<size_t>(i)];
        for (int j = 0; j < n; ++j) {
            const size_t idx = static_cast<size_t>(i) * n + j;
            out[idx] = static_cast<float>(acc[idx]) * s_i * b.scale[static_cast<size_t>(j)];
        }
    }
    return out;
}

double checksum(const std::vector<float>& c) {
    double sum = 0.0;
    for (float v : c) {
        sum += static_cast<double>(v);
    }
    return sum;
}

int parse_dim(const char* raw, int min_v, int max_v) {
    const int value = std::stoi(raw);
    if (value < min_v || value > max_v) {
        throw std::out_of_range("dimension out of bounds");
    }
    return value;
}

}  // namespace

int main(int argc, char** argv) {
    const std::string cmd = (argc >= 2) ? argv[1] : "version";
    try {
        if (cmd == "version") {
            std::cout
                << "{\"schema\":\"pasadhi.kernel.v1\",\"name\":\"pasadhi-kernel\",\"version\":\""
                << kVersion
                << "\",\"language\":\"cpp\",\"role\":\"isolated-matrix-kernel\","
                   "\"papers\":[\"PASADHI-Programming-Language-Benchmark-v1.0\","
                   "\"PASADHI-Solution-v1.1\",\"PASADHI-Docker-Fleet-Benchmark\"]}\n";
            return 0;
        }
        if (cmd == "self-test") {
            const int n = 48;
            const auto a = make_matrix(n, 7u);
            const auto b = make_matrix(n, 13u);
            const auto ref = gemm_f32_blocked(a, b, n, n);
            const auto tiled = gemm_f32_blocked(a, b, n, 16);
            float max_f32_err = 0.0f;
            for (size_t i = 0; i < ref.size(); ++i) {
                max_f32_err = std::max(max_f32_err, std::fabs(ref[i] - tiled[i]));
            }
            const auto qa = quantise_rows(a, n);
            const auto qb = quantise_cols(b, n);
            const auto q_tiled = gemm_int8_blocked(qa, qb, n, 16);
            const auto q_ref = gemm_int8_blocked(qa, qb, n, n);
            float max_i8_err = 0.0f;
            for (size_t i = 0; i < q_ref.size(); ++i) {
                max_i8_err = std::max(max_i8_err, std::fabs(q_ref[i] - q_tiled[i]));
            }
            const bool ok = (max_f32_err < 1e-4f) && (max_i8_err < 1e-4f);
            std::cout << std::fixed << std::setprecision(6)
                      << "{\"schema\":\"pasadhi.kernel.selftest.v1\",\"ok\":"
                      << (ok ? "true" : "false")
                      << ",\"max_f32_err\":" << max_f32_err
                      << ",\"max_int8_err\":" << max_i8_err << "}\n";
            return ok ? 0 : 1;
        }
        if (cmd == "gemm-f32" || cmd == "gemm-int8") {
            const int n = (argc >= 3) ? parse_dim(argv[2], 1, kMaxDim) : 128;
            const int block = (argc >= 4) ? parse_dim(argv[3], 4, kMaxDim) : 64;
            const auto a = make_matrix(n, 7u);
            const auto b = make_matrix(n, 13u);
            std::vector<float> c;
            double seconds = 0.0;
            if (cmd == "gemm-f32") {
                const auto t0 = std::chrono::steady_clock::now();
                c = gemm_f32_blocked(a, b, n, block);
                seconds = std::chrono::duration<double>(std::chrono::steady_clock::now() - t0).count();
            } else {
                const auto qa = quantise_rows(a, n);
                const auto qb = quantise_cols(b, n);
                const auto t0 = std::chrono::steady_clock::now();
                c = gemm_int8_blocked(qa, qb, n, block);
                seconds = std::chrono::duration<double>(std::chrono::steady_clock::now() - t0).count();
            }
            const double ops = 2.0 * static_cast<double>(n) * n * n;
            const double gflops = (seconds > 0.0) ? (ops / seconds / 1e9) : 0.0;
            std::cout << std::fixed << std::setprecision(6)
                      << "{\"schema\":\"pasadhi.kernel.gemm.v1\",\"language\":\"cpp\",\"mode\":\""
                      << cmd << "\",\"size\":" << n << ",\"block\":" << block
                      << ",\"elapsed_ms\":" << (seconds * 1000.0)
                      << ",\"gflops\":" << gflops
                      << ",\"checksum\":" << checksum(c) << "}\n";
            return 0;
        }
        std::cerr << "usage: pasadhi-kernel <version|self-test|gemm-f32|gemm-int8>\n";
        return 2;
    } catch (const std::exception& ex) {
        std::cerr << "error: " << ex.what() << "\n";
        return 2;
    }
}
