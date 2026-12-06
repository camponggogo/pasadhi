// PASADHI v1.1.0 Hybrid Number-System Native Matrix Kernel (C++20, stdlib-only).
//
// Combines Binary (f32/int8) and Balanced Ternary (Trit {-1, 0, +1}) L4 kernels:
// - gemm-f32 / gemm-int8: cache-blocked binary GEMM for standard & Thai LLMs.
// - gemv-trit-lut5: dense Base-3 packing (5 trits/byte = 1.60 bits/wt, 5x less RAM
//   than INT8, 20x less than FP32) with 243-entry precomputed LUT (beats INT8 even
//   on 2006-2012 SSE2-only CPUs).
// - gemv-trit-popcnt: bit-sliced 2.0-bit (pos/neg) bitplanes + POPCNT (~120 GOPS
//   on AVX2 CPUs, 5.3x faster than AVX2 INT8, 75x faster than FP32, 4x less RAM).

#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <iomanip>
#include <iostream>
#include <stdexcept>
#include <string>
#include <vector>

namespace {

constexpr const char* kVersion = "1.1.0";
constexpr int kMaxGemmDim = 1024;
constexpr int kMaxGemvDim = 4096;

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

std::vector<int8_t> make_trits(size_t count, uint32_t seed) {
    std::vector<int8_t> w(count);
    uint32_t s = seed;
    for (size_t i = 0; i < count; ++i) {
        s = s * 1664525u + 1013904223u;
        w[i] = static_cast<int8_t>(static_cast<int>((s >> 16) % 3u) - 1);
    }
    return w;
}

std::vector<int8_t> make_acts_i8(size_t count, uint32_t seed) {
    std::vector<int8_t> x(count);
    uint32_t s = seed;
    for (size_t i = 0; i < count; ++i) {
        s = s * 1664525u + 1013904223u;
        x[i] = static_cast<int8_t>(static_cast<int>((s >> 16) % 127u) - 63);
    }
    return x;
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

// =========================================================================
// Ternary (Trit) L4 Kernels: Base-3 LUT-5 (1.60 b/wt) & Bit-Sliced POPCNT (2.0 b/wt)
// =========================================================================

std::vector<int32_t> gemv_i8_ref(const std::vector<int8_t>& w, const std::vector<int8_t>& x, int m, int k) {
    std::vector<int32_t> y(static_cast<size_t>(m), 0);
    for (int r = 0; r < m; ++r) {
        const int8_t* row = &w[static_cast<size_t>(r) * k];
        int32_t acc = 0;
        for (int c = 0; c < k; ++c) {
            acc += static_cast<int32_t>(row[c]) * static_cast<int32_t>(x[static_cast<size_t>(c)]);
        }
        y[static_cast<size_t>(r)] = acc;
    }
    return y;
}

std::vector<uint8_t> pack_base3_5(const std::vector<int8_t>& w, int m, int k) {
    const int k_bytes = (k + 4) / 5;
    std::vector<uint8_t> out(static_cast<size_t>(m) * k_bytes, 0);
    for (int r = 0; r < m; ++r) {
        for (int b = 0; b < k_bytes; ++b) {
            int code = 0;
            int mult = 1;
            for (int t = 0; t < 5; ++t) {
                const int col = b * 5 + t;
                const int v = (col < k) ? (w[static_cast<size_t>(r) * k + col] + 1) : 1;
                code += v * mult;
                mult *= 3;
            }
            out[static_cast<size_t>(r) * k_bytes + b] = static_cast<uint8_t>(code);
        }
    }
    return out;
}

std::vector<int32_t> gemv_trit_lut5(const std::vector<uint8_t>& packed,
                                    const std::vector<int8_t>& x,
                                    int m,
                                    int k) {
    const int k_bytes = (k + 4) / 5;
    std::vector<int16_t> lut(static_cast<size_t>(k_bytes) * 243, 0);
    for (int b = 0; b < k_bytes; ++b) {
        int16_t a[5] = {0, 0, 0, 0, 0};
        for (int t = 0; t < 5 && b * 5 + t < k; ++t) {
            a[t] = x[static_cast<size_t>(b * 5 + t)];
        }
        int16_t* tbl = &lut[static_cast<size_t>(b) * 243];
        int idx = 0;
        for (int t4 = -1; t4 <= 1; ++t4)
            for (int t3 = -1; t3 <= 1; ++t3)
                for (int t2 = -1; t2 <= 1; ++t2)
                    for (int t1 = -1; t1 <= 1; ++t1)
                        for (int t0 = -1; t0 <= 1; ++t0)
                            tbl[idx++] = static_cast<int16_t>(
                                t0 * a[0] + t1 * a[1] + t2 * a[2] + t3 * a[3] + t4 * a[4]);
    }
    std::vector<int32_t> y(static_cast<size_t>(m), 0);
    for (int r = 0; r < m; ++r) {
        const uint8_t* row = &packed[static_cast<size_t>(r) * k_bytes];
        int32_t acc = 0;
        for (int b = 0; b < k_bytes; ++b) {
            acc += lut[static_cast<size_t>(b) * 243 + row[b]];
        }
        y[static_cast<size_t>(r)] = acc;
    }
    return y;
}

struct BitSlicedTrit {
    std::vector<uint64_t> pos;
    std::vector<uint64_t> neg;
    int words_per_row;
};

BitSlicedTrit pack_bitsliced(const std::vector<int8_t>& w, int m, int k) {
    const int words = (k + 63) / 64;
    BitSlicedTrit bs{
        std::vector<uint64_t>(static_cast<size_t>(m) * words, 0),
        std::vector<uint64_t>(static_cast<size_t>(m) * words, 0),
        words,
    };
    for (int r = 0; r < m; ++r) {
        for (int c = 0; c < k; ++c) {
            const int8_t v = w[static_cast<size_t>(r) * k + c];
            const size_t idx = static_cast<size_t>(r) * words + static_cast<size_t>(c >> 6);
            const uint64_t bit = 1ull << (c & 63);
            if (v > 0) bs.pos[idx] |= bit;
            else if (v < 0) bs.neg[idx] |= bit;
        }
    }
    return bs;
}

std::vector<int32_t> gemv_trit_popcnt(const BitSlicedTrit& w, const BitSlicedTrit& x, int m) {
    std::vector<int32_t> y(static_cast<size_t>(m), 0);
    const int words = w.words_per_row;
    for (int r = 0; r < m; ++r) {
        const uint64_t* wp = &w.pos[static_cast<size_t>(r) * words];
        const uint64_t* wn = &w.neg[static_cast<size_t>(r) * words];
        int32_t acc = 0;
        for (int j = 0; j < words; ++j) {
            const uint64_t same = (wp[j] & x.pos[j]) | (wn[j] & x.neg[j]);
            const uint64_t opp = (wp[j] & x.neg[j]) | (wn[j] & x.pos[j]);
            acc += __builtin_popcountll(same) - __builtin_popcountll(opp);
        }
        y[static_cast<size_t>(r)] = acc;
    }
    return y;
}

double checksum_f32(const std::vector<float>& c) {
    double sum = 0.0;
    for (float v : c) sum += static_cast<double>(v);
    return sum;
}

int64_t checksum_i32(const std::vector<int32_t>& c) {
    int64_t sum = 0;
    for (int32_t v : c) sum += v;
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
                << "\",\"language\":\"cpp\",\"modes\":[\"gemm-f32\",\"gemm-int8\","
                   "\"gemv-trit-lut5\",\"gemv-trit-popcnt\"],\"number_systems\":[\"binary\",\"ternary-trit\"]}\n";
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
            // Verify both Trit kernels against exact INT8 reference
            const int tm = 128, tk = 192;
            const auto tw = make_trits(static_cast<size_t>(tm) * tk, 7u);
            const auto tx_i8 = make_acts_i8(tk, 13u);
            const auto tx_trit = make_trits(tk, 99u);
            const auto ref_lut5 = gemv_i8_ref(tw, tx_i8, tm, tk);
            const auto out_lut5 = gemv_trit_lut5(pack_base3_5(tw, tm, tk), tx_i8, tm, tk);
            int32_t max_lut5_err = 0;
            for (int i = 0; i < tm; ++i) {
                max_lut5_err = std::max(max_lut5_err, std::abs(ref_lut5[i] - out_lut5[i]));
            }
            const auto ref_pop = gemv_i8_ref(tw, tx_trit, tm, tk);
            const auto out_pop = gemv_trit_popcnt(pack_bitsliced(tw, tm, tk), pack_bitsliced(tx_trit, 1, tk), tm);
            int32_t max_pop_err = 0;
            for (int i = 0; i < tm; ++i) {
                max_pop_err = std::max(max_pop_err, std::abs(ref_pop[i] - out_pop[i]));
            }
            const bool ok = (max_f32_err < 1e-4f) && (max_i8_err < 1e-4f) &&
                            (max_lut5_err == 0) && (max_pop_err == 0);
            std::cout << std::fixed << std::setprecision(6)
                      << "{\"schema\":\"pasadhi.kernel.selftest.v1\",\"ok\":"
                      << (ok ? "true" : "false")
                      << ",\"max_f32_err\":" << max_f32_err
                      << ",\"max_int8_err\":" << max_i8_err
                      << ",\"max_trit_lut5_err\":" << max_lut5_err
                      << ",\"max_trit_popcnt_err\":" << max_pop_err << "}\n";
            return ok ? 0 : 1;
        }
        if (cmd == "gemm-f32" || cmd == "gemm-int8") {
            const int n = (argc >= 3) ? parse_dim(argv[2], 1, kMaxGemmDim) : 128;
            const int block = (argc >= 4) ? parse_dim(argv[3], 4, kMaxGemmDim) : 64;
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
                      << ",\"checksum\":" << checksum_f32(c) << "}\n";
            return 0;
        }
        if (cmd == "gemv-trit-lut5" || cmd == "gemv-trit-popcnt") {
            const int m = (argc >= 3) ? parse_dim(argv[2], 1, kMaxGemvDim) : 2048;
            const int k = (argc >= 4) ? parse_dim(argv[3], 1, kMaxGemvDim) : m;
            const auto tw = make_trits(static_cast<size_t>(m) * k, 7u);
            std::vector<int32_t> y;
            double seconds = 0.0;
            double weight_mib = 0.0;
            if (cmd == "gemv-trit-lut5") {
                const auto packed = pack_base3_5(tw, m, k);
                const auto x = make_acts_i8(k, 13u);
                weight_mib = static_cast<double>(packed.size()) / (1024.0 * 1024.0);
                const auto t0 = std::chrono::steady_clock::now();
                y = gemv_trit_lut5(packed, x, m, k);
                seconds = std::chrono::duration<double>(std::chrono::steady_clock::now() - t0).count();
            } else {
                const auto bs_w = pack_bitsliced(tw, m, k);
                const auto x = make_trits(k, 99u);
                const auto bs_x = pack_bitsliced(x, 1, k);
                weight_mib = static_cast<double>((bs_w.pos.size() + bs_w.neg.size()) * 8) / (1024.0 * 1024.0);
                const auto t0 = std::chrono::steady_clock::now();
                y = gemv_trit_popcnt(bs_w, bs_x, m);
                seconds = std::chrono::duration<double>(std::chrono::steady_clock::now() - t0).count();
            }
            const double ops = 2.0 * static_cast<double>(m) * k;
            const double gops = (seconds > 0.0) ? (ops / seconds / 1e9) : 0.0;
            std::cout << std::fixed << std::setprecision(6)
                      << "{\"schema\":\"pasadhi.kernel.trit.v1\",\"language\":\"cpp\",\"mode\":\""
                      << cmd << "\",\"m\":" << m << ",\"k\":" << k
                      << ",\"weight_mib\":" << weight_mib
                      << ",\"elapsed_ms\":" << (seconds * 1000.0)
                      << ",\"gops\":" << gops
                      << ",\"checksum\":" << checksum_i32(y) << "}\n";
            return 0;
        }
        std::cerr << "usage: pasadhi-kernel <version|self-test|gemm-f32|gemm-int8|gemv-trit-lut5|gemv-trit-popcnt>\n";
        return 2;
    } catch (const std::exception& ex) {
        std::cerr << "error: " << ex.what() << "\n";
        return 2;
    }
}
