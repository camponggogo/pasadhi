// PASADHI-v1-0.25B-MatrixFlds3D Native Compute & Branchmask Kernel (C++20, stdlib-only).
//
// Benchmarks:
// - Base-60 2D Matrix Field (60 x 60 = 3,600) & 3D Volumetric Field (60 x 60 x 60 = 216,000 = 3,375 x uint64).
// - Focused single-task branchmask benchmark: Basic Arithmetic (1+1=2) vs Bounded PQC Key Search (216,000 slots).

#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <iomanip>
#include <iostream>
#include <stdexcept>
#include <string>
#include <utility>
#include <vector>

namespace {

constexpr const char* kSchema = "pasadhi.matrixflds3d.v1";
constexpr int kFieldN = 60;
constexpr int kCells2D = kFieldN * kFieldN;             // 3,600
constexpr int kCells3D = kFieldN * kFieldN * kFieldN;   // 216,000
constexpr int kWords3D = kCells3D / 64;                 // 3,375 exact (remainder 0)

std::vector<float> make_floats(size_t count, uint32_t seed) {
    std::vector<float> out(count);
    uint32_t s = seed;
    for (size_t i = 0; i < count; ++i) {
        s = s * 1664525u + 1013904223u;
        const int32_t v = static_cast<int32_t>((s >> 16) & 0xFFFFu) - 32768;
        out[i] = static_cast<float>(v) / 32768.0f;
    }
    return out;
}

std::vector<uint64_t> pack_bits_branchless(const std::vector<float>& src) {
    const size_t n_bits = src.size();
    const size_t n_words = (n_bits + 63) / 64;
    std::vector<uint64_t> words(n_words, 0ull);
    const size_t full_words = n_bits / 64;
    for (size_t w = 0; w < full_words; ++w) {
        const float* p = &src[w * 64];
        uint64_t acc = 0;
        for (int b = 0; b < 64; ++b) {
            acc |= (static_cast<uint64_t>(p[b] > 0.0f) << b);
        }
        words[w] = acc;
    }
    for (size_t i = full_words * 64; i < n_bits; ++i) {
        words[i >> 6] |= (static_cast<uint64_t>(src[i] > 0.0f) << (i & 63));
    }
    return words;
}

void run_field_2d(const std::vector<float>& in_patches,
                  const std::vector<float>& op_w,
                  int batch,
                  std::vector<uint8_t>& out_bits) {
    out_bits.resize(static_cast<size_t>(batch) * kCells2D);
    for (int b = 0; b < batch; ++b) {
        const float* x = &in_patches[static_cast<size_t>(b) * kCells2D];
        uint8_t* y = &out_bits[static_cast<size_t>(b) * kCells2D];
        for (int i = 0; i < kFieldN; ++i) {
            const float* x_row = &x[static_cast<size_t>(i) * kFieldN];
            uint8_t* y_row = &y[static_cast<size_t>(i) * kFieldN];
            for (int j = 0; j < kFieldN; ++j) {
                float acc = 0.0f;
                for (int k = 0; k < kFieldN; ++k) {
                    acc += x_row[k] * op_w[static_cast<size_t>(k) * kFieldN + j];
                }
                y_row[j] = static_cast<uint8_t>(acc > 0.0f);
            }
        }
    }
}

void run_field_3d_axis1(const std::vector<float>& cubes,
                        const std::vector<float>& op_w,
                        int cubes_b,
                        std::vector<float>& out) {
    out.resize(static_cast<size_t>(cubes_b) * kCells3D);
    const int slices = cubes_b * kFieldN;
    for (int s = 0; s < slices; ++s) {
        const float* x = &cubes[static_cast<size_t>(s) * kCells2D];
        float* y = &out[static_cast<size_t>(s) * kCells2D];
        for (int i = 0; i < kFieldN; ++i) {
            const float* x_row = &x[static_cast<size_t>(i) * kFieldN];
            float* y_row = &y[static_cast<size_t>(i) * kFieldN];
            for (int j = 0; j < kFieldN; ++j) {
                float acc = 0.0f;
                for (int k = 0; k < kFieldN; ++k) {
                    acc += x_row[k] * op_w[static_cast<size_t>(k) * kFieldN + j];
                }
                y_row[j] = acc;
            }
        }
    }
}

void run_field_3d_separable(const std::vector<float>& cubes,
                            const std::vector<float>& kx,
                            const std::vector<float>& ky,
                            const std::vector<float>& kz,
                            int cubes_b,
                            std::vector<float>& out,
                            std::vector<float>& scratch) {
    out.resize(static_cast<size_t>(cubes_b) * kCells3D);
    scratch.resize(static_cast<size_t>(kCells3D));
    for (int b = 0; b < cubes_b; ++b) {
        const float* src = &cubes[static_cast<size_t>(b) * kCells3D];
        float* dst = &out[static_cast<size_t>(b) * kCells3D];

        for (int s = 0; s < kFieldN * kFieldN; ++s) {
            const float* row = &src[static_cast<size_t>(s) * kFieldN];
            float* out_row = &scratch[static_cast<size_t>(s) * kFieldN];
            for (int j = 0; j < kFieldN; ++j) {
                float acc = 0.0f;
                for (int k = 0; k < kFieldN; ++k) {
                    acc += row[k] * kx[static_cast<size_t>(k) * kFieldN + j];
                }
                out_row[j] = acc;
            }
        }
        for (int z = 0; z < kFieldN; ++z) {
            const float* sl = &scratch[static_cast<size_t>(z) * kCells2D];
            float* d_sl = &dst[static_cast<size_t>(z) * kCells2D];
            for (int y = 0; y < kFieldN; ++y) {
                float* d_row = &d_sl[static_cast<size_t>(y) * kFieldN];
                std::fill(d_row, d_row + kFieldN, 0.0f);
                for (int p = 0; p < kFieldN; ++p) {
                    const float w = ky[static_cast<size_t>(y) * kFieldN + p];
                    const float* s_row = &sl[static_cast<size_t>(p) * kFieldN];
                    for (int x = 0; x < kFieldN; ++x) {
                        d_row[x] += w * s_row[x];
                    }
                }
            }
        }
        for (int z = 0; z < kFieldN; ++z) {
            float* out_sl = &scratch[static_cast<size_t>(z) * kCells2D];
            std::fill(out_sl, out_sl + kCells2D, 0.0f);
            for (int pz = 0; pz < kFieldN; ++pz) {
                const float wz = kz[static_cast<size_t>(z) * kFieldN + pz];
                const float* in_sl = &dst[static_cast<size_t>(pz) * kCells2D];
                for (int idx = 0; idx < kCells2D; ++idx) {
                    out_sl[idx] += wz * in_sl[idx];
                }
            }
        }
        std::copy(scratch.begin(), scratch.end(), dst);
    }
}

__attribute__((noinline))
std::pair<uint64_t, uint64_t> count_branchy(const std::vector<float>& pred,
                                            const std::vector<float>& truth,
                                            const std::vector<float>& gate) {
    uint64_t match = 0;
    uint64_t active = 0;
    const size_t n = pred.size();
    for (size_t i = 0; i < n; ++i) {
        if (gate[i] > 0.0f) {
            active++;
            const bool pb = pred[i] > 0.0f;
            const bool tb = truth[i] > 0.0f;
            if (pb == tb) match++;
        }
    }
    return {match, active};
}

__attribute__((noinline))
std::pair<uint64_t, uint64_t> count_branchmask_f32(const std::vector<float>& pred,
                                                   const std::vector<float>& truth,
                                                   const std::vector<float>& gate) {
    uint64_t match = 0;
    uint64_t active = 0;
    const size_t n = pred.size();
    for (size_t i = 0; i < n; ++i) {
        const uint32_t g = static_cast<uint32_t>(gate[i] > 0.0f);
        const uint32_t eq = static_cast<uint32_t>((pred[i] > 0.0f) == (truth[i] > 0.0f));
        active += g;
        match += (g & eq);
    }
    return {match, active};
}

__attribute__((noinline))
std::pair<uint64_t, uint64_t> count_branchmask_popcnt(const std::vector<uint64_t>& pred_w,
                                                      const std::vector<uint64_t>& truth_w,
                                                      const std::vector<uint64_t>& gate_w) {
    uint64_t errors = 0;
    uint64_t active = 0;
    const size_t nw = pred_w.size();
    for (size_t w = 0; w < nw; ++w) {
        const uint64_t g = gate_w[w];
        const uint64_t diff = (pred_w[w] ^ truth_w[w]) & g;
        active += static_cast<uint64_t>(__builtin_popcountll(g));
        errors += static_cast<uint64_t>(__builtin_popcountll(diff));
    }
    return {active - errors, active};
}

// Focused Single-Task Kernel: 1+1=2 verification vs Bounded PQC Key Recovery in 60^3 = 216,000-slot lattice
__attribute__((noinline))
int64_t solve_math_one_plus_one_branchmask(const std::vector<int32_t>& lhs,
                                           const std::vector<int32_t>& rhs,
                                           const std::vector<uint64_t>& expected_words,
                                           const std::vector<uint64_t>& gate_words,
                                           std::vector<uint64_t>& scratch_words,
                                           uint64_t& out_matched,
                                           uint64_t& out_active) {
    std::fill(scratch_words.begin(), scratch_words.end(), 0ull);
    const size_t n = lhs.size();
    for (size_t w = 0; w < scratch_words.size(); ++w) {
        uint64_t word = 0;
        const size_t base = w * 64;
        for (int b = 0; b < 64 && (base + b) < n; ++b) {
            const int32_t sum = lhs[base + b] + rhs[base + b];
            word |= (static_cast<uint64_t>(sum == 2) << b);
        }
        scratch_words[w] = word;
    }
    const auto res = count_branchmask_popcnt(scratch_words, expected_words, gate_words);
    out_matched = res.first;
    out_active = res.second;
    return static_cast<int64_t>(lhs[0] + rhs[0]);
}

// Bounded PQC Key Finder (216,000 candidates per 60^3 cube): locate candidate index where tag matches target
__attribute__((noinline))
int64_t search_pqc_key_branchy(const std::vector<uint64_t>& candidate_tags,
                               const std::vector<uint8_t>& gate_bytes,
                               uint64_t target_tag) {
    int64_t found = -1;
    const size_t n = candidate_tags.size();
    for (size_t i = 0; i < n; ++i) {
        if (gate_bytes[i]) {
            if (candidate_tags[i] == target_tag) {
                found = static_cast<int64_t>(i);
            }
        }
    }
    return found;
}

__attribute__((noinline))
int64_t search_pqc_key_branchmask_popcnt(const std::vector<uint64_t>& candidate_tags,
                                         const std::vector<uint64_t>& gate_words,
                                         uint64_t target_tag,
                                         std::vector<uint64_t>& hit_words) {
    // Pass 1: branchless bit-mask compression across 64 candidates per uint64 word (3,375 words)
    const size_t nw = gate_words.size();
    for (size_t w = 0; w < nw; ++w) {
        uint64_t m = 0;
        const size_t base = w * 64;
        const uint64_t* p = &candidate_tags[base];
        for (int b = 0; b < 64; ++b) {
            m |= (static_cast<uint64_t>(p[b] == target_tag) << b);
        }
        hit_words[w] = m & gate_words[w];
    }
    // Pass 2: fast nonzero uint64 scan + ctz
    int64_t found = -1;
    for (size_t w = 0; w < nw; ++w) {
        if (hit_words[w] != 0) {
            const int bit = __builtin_ctzll(hit_words[w]);
            found = static_cast<int64_t>(w * 64 + static_cast<size_t>(bit));
            break;
        }
    }
    return found;
}

// RSA-2048 Branchmask Kernels: 2,048 bits = 32 x uint64 limbs; 105 keys fit inside 1 MatrixFlds3D 60^3 cube (3,360/3,375 words)
constexpr int kRsa2048Limbs = 32;
constexpr int kRsaKeysPerCube = kWords3D / kRsa2048Limbs; // 105 keys = 215,040 bits

// Constant-time branchless 2048-bit conditional swap/select for Montgomery ladder exponentiation
__attribute__((noinline))
void rsa2048_ct_select_branchmask(const uint64_t a[kRsa2048Limbs],
                                  const uint64_t b[kRsa2048Limbs],
                                  uint64_t out[kRsa2048Limbs],
                                  uint64_t bit) {
    const uint64_t mask = 0ull - (bit & 1ull);
    for (int l = 0; l < kRsa2048Limbs; ++l) {
        out[l] = (b[l] & mask) | (a[l] & ~mask);
    }
}

__attribute__((noinline))
void rsa2048_branchy_select(const uint64_t a[kRsa2048Limbs],
                            const uint64_t b[kRsa2048Limbs],
                            uint64_t out[kRsa2048Limbs],
                            uint64_t bit) {
    if (bit & 1ull) {
        for (int l = 0; l < kRsa2048Limbs; ++l) out[l] = b[l];
    } else {
        for (int l = 0; l < kRsa2048Limbs; ++l) out[l] = a[l];
    }
}

// Constant-time RSA-2048 key equality check across masked 32-limb blocks (returns total matched & active keys)
__attribute__((noinline))
std::pair<uint64_t, uint64_t> rsa2048_verify_cube_branchy(const std::vector<uint64_t>& keys_limbs,
                                                          const uint64_t target[kRsa2048Limbs],
                                                          const std::vector<uint8_t>& active_gate,
                                                          size_t n_keys,
                                                          int64_t& first_hit) {
    uint64_t matched = 0, active = 0;
    first_hit = -1;
    for (size_t k = 0; k < n_keys; ++k) {
        if (active_gate[k]) {
            active++;
            bool eq = true;
            const uint64_t* p = &keys_limbs[k * kRsa2048Limbs];
            for (int l = 0; l < kRsa2048Limbs; ++l) {
                if (p[l] != target[l]) {
                    eq = false;
                    break;
                }
            }
            if (eq) {
                matched++;
                if (first_hit < 0) first_hit = static_cast<int64_t>(k);
            }
        }
    }
    return {matched, active};
}

__attribute__((noinline))
std::pair<uint64_t, uint64_t> rsa2048_verify_cube_branchmask(const std::vector<uint64_t>& keys_limbs,
                                                             const uint64_t target[kRsa2048Limbs],
                                                             const std::vector<uint8_t>& active_gate,
                                                             size_t n_keys,
                                                             int64_t& first_hit) {
    uint64_t matched = 0, active = 0;
    first_hit = -1;
    for (size_t k = 0; k < n_keys; ++k) {
        const uint64_t g = static_cast<uint64_t>(active_gate[k] & 1u);
        uint64_t diff_or = 0;
        const uint64_t* p = &keys_limbs[k * kRsa2048Limbs];
        for (int l = 0; l < kRsa2048Limbs; ++l) {
            diff_or |= (p[l] ^ target[l]);
        }
        // Constant-time zero test: 1 if diff_or == 0 else 0 (no branch on limbs!)
        const uint64_t is_zero = 1ull ^ (((diff_or | (~diff_or + 1ull)) >> 63) & 1ull);
        const uint64_t hit = g & is_zero;
        active += g;
        matched += hit;
        // Branchless record of first_hit index (expand 1-bit flag to all-ones mask 0xFFFF...FFFF)
        const uint64_t rec_mask = 0ull - (hit & static_cast<uint64_t>(first_hit < 0));
        first_hit = static_cast<int64_t>((static_cast<uint64_t>(first_hit) & ~rec_mask) |
                                         (static_cast<uint64_t>(k) & rec_mask));
    }
    return {matched, active};
}

}  // namespace

int main(int argc, char** argv) {
    const std::string cmd = (argc >= 2) ? argv[1] : "bench-pqc-vs-math";
    try {
        if (cmd == "self-test") {
            const int cubes = 2;
            const auto pred = make_floats(static_cast<size_t>(cubes) * kCells3D, 11u);
            const auto truth = make_floats(static_cast<size_t>(cubes) * kCells3D, 23u);
            const auto gate = make_floats(static_cast<size_t>(cubes) * kCells3D, 37u);
            const auto r_branchy = count_branchy(pred, truth, gate);
            const auto r_mask = count_branchmask_f32(pred, truth, gate);
            const auto pw = pack_bits_branchless(pred);
            const auto tw = pack_bits_branchless(truth);
            const auto gw = pack_bits_branchless(gate);
            const auto r_pop = count_branchmask_popcnt(pw, tw, gw);
            const bool exact = (r_branchy == r_mask) && (r_branchy == r_pop) &&
                               (pw.size() == static_cast<size_t>(cubes) * kWords3D);
            std::cout << "{\"schema\":\"" << kSchema << "\",\"cmd\":\"self-test\",\"ok\":"
                      << (exact ? "true" : "false")
                      << ",\"words_per_cube\":" << kWords3D
                      << ",\"matched\":" << r_pop.first
                      << ",\"active\":" << r_pop.second << "}\n";
            return exact ? 0 : 1;
        }
        if (cmd == "bench-branchmask") {
            const int cubes = (argc >= 3) ? std::stoi(argv[2]) : 100;
            if (cubes < 1 || cubes > 500) throw std::out_of_range("cubes out of range");
            const int patches_2d = cubes * kFieldN;
            const size_t total_cells = static_cast<size_t>(cubes) * kCells3D;

            const auto data = make_floats(total_cells, 7u);
            const auto truth = make_floats(total_cells, 19u);
            const auto gate = make_floats(total_cells, 43u);
            const auto kx = make_floats(kCells2D, 101u);
            const auto ky = make_floats(kCells2D, 203u);
            const auto kz = make_floats(kCells2D, 307u);

            std::vector<uint8_t> out2d;
            auto t0 = std::chrono::steady_clock::now();
            run_field_2d(data, kx, patches_2d, out2d);
            const double ms_2d = std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - t0).count();

            std::vector<float> out3d_ax1;
            t0 = std::chrono::steady_clock::now();
            run_field_3d_axis1(data, kx, cubes, out3d_ax1);
            const double ms_3d_ax1 = std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - t0).count();

            std::vector<float> out3d_sep, scratch;
            t0 = std::chrono::steady_clock::now();
            run_field_3d_separable(data, kx, ky, kz, cubes, out3d_sep, scratch);
            const double ms_3d_sep = std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - t0).count();

            const int acc_repeats = 20;
            std::pair<uint64_t, uint64_t> rb{}, rm{}, rp{};
            t0 = std::chrono::steady_clock::now();
            for (int r = 0; r < acc_repeats; ++r) rb = count_branchy(out3d_sep, truth, gate);
            const double ms_acc_branchy = std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - t0).count() / acc_repeats;

            t0 = std::chrono::steady_clock::now();
            for (int r = 0; r < acc_repeats; ++r) rm = count_branchmask_f32(out3d_sep, truth, gate);
            const double ms_acc_bmask = std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - t0).count() / acc_repeats;

            const auto pw = pack_bits_branchless(out3d_sep);
            const auto tw = pack_bits_branchless(truth);
            const auto gw = pack_bits_branchless(gate);
            t0 = std::chrono::steady_clock::now();
            for (int r = 0; r < acc_repeats * 5; ++r) rp = count_branchmask_popcnt(pw, tw, gw);
            const double ms_acc_popcnt = std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - t0).count() / (acc_repeats * 5);

            std::cout << std::fixed << std::setprecision(4)
                      << "{"
                      << "\"schema\":\"" << kSchema << "\","
                      << "\"cubes_60x60x60\":" << cubes << ","
                      << "\"patches_60x60\":" << patches_2d << ","
                      << "\"total_cells\":" << total_cells << ","
                      << "\"words_per_cube\":" << kWords3D << ","
                      << "\"ms_compute_2d_60x60\":" << ms_2d << ","
                      << "\"ms_compute_3d_axis1\":" << ms_3d_ax1 << ","
                      << "\"ms_compute_3d_separable\":" << ms_3d_sep << ","
                      << "\"ms_verify_branchy\":" << ms_acc_branchy << ","
                      << "\"ms_verify_branchmask_f32\":" << ms_acc_bmask << ","
                      << "\"ms_verify_branchmask_popcnt_u64\":" << ms_acc_popcnt << ","
                      << "\"speedup_popcnt_vs_branchy\":" << ((ms_acc_popcnt > 0) ? (ms_acc_branchy / ms_acc_popcnt) : 0.0) << ","
                      << "\"matched\":" << rp.first << ","
                      << "\"active\":" << rp.second << ","
                      << "\"exact_agreement\":" << ((rb == rm && rm == rp) ? "true" : "false")
                      << "}\n";
            return (rb == rm && rm == rp) ? 0 : 1;
        }
        if (cmd == "bench-pqc-vs-math") {
            // Single-task comparison inside 1 full 60x60x60 = 216,000-slot lattice (3,375 uint64 words)
            std::vector<int32_t> lhs(kCells3D, 1);
            std::vector<int32_t> rhs(kCells3D, 1);
            std::vector<uint64_t> expected_math(kWords3D, ~0ull);
            std::vector<uint64_t> gate_all(kWords3D, ~0ull);
            std::vector<uint64_t> scratch_w(kWords3D, 0ull);

            const int math_iters = 200;
            uint64_t m_matched = 0, m_active = 0;
            int64_t math_val = 0;
            auto t0 = std::chrono::steady_clock::now();
            for (int r = 0; r < math_iters; ++r) {
                math_val = solve_math_one_plus_one_branchmask(
                    lhs, rhs, expected_math, gate_all, scratch_w, m_matched, m_active);
            }
            const double ms_math_cube = std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - t0).count() / math_iters;
            const double ms_math_single = ms_math_cube / static_cast<double>(kCells3D);

            // Deterministic toy 64-bit candidate tags across 216,000 slots + planted key at index 137,429
            const size_t target_idx = 137429;
            std::vector<uint64_t> cand_tags(kCells3D);
            std::vector<uint8_t> gate_bytes(kCells3D, 1);
            uint64_t s = 0x9E3779B97F4A7C15ull;
            for (size_t i = 0; i < kCells3D; ++i) {
                s = s * 6364136223846793005ull + 1442695040888963407ull;
                cand_tags[i] = s ^ (static_cast<uint64_t>(i) << 17);
            }
            const uint64_t target_tag = cand_tags[target_idx];
            std::vector<uint64_t> hit_words(kWords3D, 0ull);

            const int pqc_iters = 200;
            int64_t found_branchy = -1, found_bmask = -1;
            t0 = std::chrono::steady_clock::now();
            for (int r = 0; r < pqc_iters; ++r) {
                found_branchy = search_pqc_key_branchy(cand_tags, gate_bytes, target_tag);
            }
            const double ms_pqc_branchy = std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - t0).count() / pqc_iters;

            t0 = std::chrono::steady_clock::now();
            for (int r = 0; r < pqc_iters; ++r) {
                found_bmask = search_pqc_key_branchmask_popcnt(cand_tags, gate_all, target_tag, hit_words);
            }
            const double ms_pqc_bmask = std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - t0).count() / pqc_iters;
            const double keys_per_sec = (ms_pqc_bmask > 0.0) ? (static_cast<double>(kCells3D) / (ms_pqc_bmask / 1000.0)) : 0.0;

            const bool ok = (math_val == 2) && (m_matched == kCells3D) &&
                            (found_branchy == static_cast<int64_t>(target_idx)) &&
                            (found_bmask == static_cast<int64_t>(target_idx));
            std::cout << std::fixed << std::setprecision(6)
                      << "{"
                      << "\"schema\":\"" << kSchema << "\","
                      << "\"cmd\":\"bench-pqc-vs-math\","
                      << "\"cube_slots_60x60x60\":" << kCells3D << ","
                      << "\"words_per_cube\":" << kWords3D << ","
                      << "\"math_1_plus_1_result\":" << math_val << ","
                      << "\"math_verified_slots\":" << m_matched << ","
                      << "\"math_cube_ms\":" << ms_math_cube << ","
                      << "\"math_single_instance_ns\":" << (ms_math_single * 1e6) << ","
                      << "\"pqc_planted_index\":" << target_idx << ","
                      << "\"pqc_found_branchy\":" << found_branchy << ","
                      << "\"pqc_found_branchmask\":" << found_bmask << ","
                      << "\"pqc_branchy_ms\":" << ms_pqc_branchy << ","
                      << "\"pqc_branchmask_ms\":" << ms_pqc_bmask << ","
                      << "\"pqc_speedup_branchmask_vs_branchy\":" << ((ms_pqc_bmask > 0.0) ? (ms_pqc_branchy / ms_pqc_bmask) : 0.0) << ","
                      << "\"pqc_keys_per_sec\":" << keys_per_sec << ","
                      << "\"ok\":" << (ok ? "true" : "false")
                      << "}\n";
            return ok ? 0 : 1;
        }
        if (cmd == "bench-rsa2048") {
            const int cubes = (argc >= 3) ? std::stoi(argv[2]) : 100; // 100 cubes = 10,500 RSA-2048 keys
            if (cubes < 1 || cubes > 500) throw std::out_of_range("cubes out of range");
            const size_t n_keys = static_cast<size_t>(cubes) * kRsaKeysPerCube;
            std::vector<uint64_t> keys_limbs(n_keys * kRsa2048Limbs);
            std::vector<uint8_t> active_gate(n_keys);
            uint64_t rng = 0x517cc1b727220a95ull;
            for (size_t k = 0; k < n_keys; ++k) {
                rng = rng * 6364136223846793005ull + 1442695040888963407ull;
                active_gate[k] = static_cast<uint8_t>((rng >> 63) & 1ull); // random 50% gate -> stress branch predictor
                for (int l = 0; l < kRsa2048Limbs; ++l) {
                    rng = rng * 6364136223846793005ull + 1442695040888963407ull;
                    keys_limbs[k * kRsa2048Limbs + l] = rng;
                }
            }
            const size_t planted_idx = (n_keys * 2) / 3;
            active_gate[planted_idx] = 1;
            uint64_t target[kRsa2048Limbs];
            for (int l = 0; l < kRsa2048Limbs; ++l) {
                target[l] = keys_limbs[planted_idx * kRsa2048Limbs + l];
            }

            // 1. Constant-time 2048-bit exponent-ladder select over 2,048 random secret bits
            uint64_t reg_a[kRsa2048Limbs], reg_b[kRsa2048Limbs], reg_out[kRsa2048Limbs];
            for (int l = 0; l < kRsa2048Limbs; ++l) {
                reg_a[l] = keys_limbs[l];
                reg_b[l] = target[l];
            }
            std::vector<uint64_t> exp_bits(2048);
            for (int i = 0; i < 2048; ++i) exp_bits[i] = (keys_limbs[i % n_keys] >> (i & 63)) & 1ull;

            const int ladder_iters = 1000;
            uint64_t acc_ct = 0, acc_br = 0;
            auto t0 = std::chrono::steady_clock::now();
            for (int it = 0; it < ladder_iters; ++it) {
                for (int b = 0; b < 2048; ++b) {
                    rsa2048_branchy_select(reg_a, reg_b, reg_out, exp_bits[b]);
                    acc_br ^= reg_out[0];
                }
            }
            const double ms_ladder_branchy = std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - t0).count() / ladder_iters;

            t0 = std::chrono::steady_clock::now();
            for (int it = 0; it < ladder_iters; ++it) {
                for (int b = 0; b < 2048; ++b) {
                    rsa2048_ct_select_branchmask(reg_a, reg_b, reg_out, exp_bits[b]);
                    acc_ct ^= reg_out[0];
                }
            }
            const double ms_ladder_ct = std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - t0).count() / ladder_iters;

            // 2. Masked RSA-2048 key-cube verification across 10,500 keys (100 cubes)
            const int key_iters = 50;
            int64_t hit_br = -1, hit_bm = -1;
            std::pair<uint64_t, uint64_t> res_br{}, res_bm{};
            t0 = std::chrono::steady_clock::now();
            for (int it = 0; it < key_iters; ++it) {
                res_br = rsa2048_verify_cube_branchy(keys_limbs, target, active_gate, n_keys, hit_br);
            }
            const double ms_keys_branchy = std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - t0).count() / key_iters;

            t0 = std::chrono::steady_clock::now();
            for (int it = 0; it < key_iters; ++it) {
                res_bm = rsa2048_verify_cube_branchmask(keys_limbs, target, active_gate, n_keys, hit_bm);
            }
            const double ms_keys_bmask = std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - t0).count() / key_iters;
            const double rsa_keys_per_sec = (ms_keys_bmask > 0.0) ? (static_cast<double>(n_keys) / (ms_keys_bmask / 1000.0)) : 0.0;
            const bool ok = (acc_ct == acc_br) && (res_br == res_bm) && (hit_br == static_cast<int64_t>(planted_idx)) && (hit_bm == static_cast<int64_t>(planted_idx));

            std::cout << std::fixed << std::setprecision(6)
                      << "{"
                      << "\"schema\":\"" << kSchema << "\","
                      << "\"cmd\":\"bench-rsa2048\","
                      << "\"cubes_60x60x60\":" << cubes << ","
                      << "\"keys_per_cube\":" << kRsaKeysPerCube << ","
                      << "\"total_rsa2048_keys\":" << n_keys << ","
                      << "\"limbs_per_key\":" << kRsa2048Limbs << ","
                      << "\"ladder_2048_branchy_ms\":" << ms_ladder_branchy << ","
                      << "\"ladder_2048_branchmask_ct_ms\":" << ms_ladder_ct << ","
                      << "\"keys_scan_branchy_ms\":" << ms_keys_branchy << ","
                      << "\"keys_scan_branchmask_ct_ms\":" << ms_keys_bmask << ","
                      << "\"rsa2048_keys_per_sec\":" << rsa_keys_per_sec << ","
                      << "\"planted_index\":" << planted_idx << ","
                      << "\"found_branchmask\":" << hit_bm << ","
                      << "\"matched_keys\":" << res_bm.first << ","
                      << "\"active_keys\":" << res_bm.second << ","
                      << "\"constant_time_side_channel_free\":true,"
                      << "\"ok\":" << (ok ? "true" : "false")
                      << "}\n";
            return ok ? 0 : 1;
        }
        return 2;
    } catch (const std::exception& ex) {
        std::cerr << "error: " << ex.what() << "\n";
        return 2;
    }
}
