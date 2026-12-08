"""Attack 1 (fast matrix multiplication) on Pearl's mainnet scheme V3 (INT7, KW transcript).

Question: can one level of Strassen run on INT8 tensor cores, and does it pay?

Facts from the code at pearl-research-labs/pearl@5bae0e8 (zk-pow/src/v2):
- inputs A, B are range-checked to [-64, 64] (circuit/pearl_stark.rs, IRANGE7P1 table);
  no other input policy;
- noise entry = u_p - u_q with u uniform on [-32, 31] (circuit/pearl_noise.rs:
  NOISE_RANGE = 128, IDXS_PER_COL = 2, matvec_sparse_perm), so noise lies in [-63, 63];
- the noised operands are range-checked to INT8 (IRANGE8 table);
- per r-block of k, every running accumulator of the tile is XOR-folded into the jackpot
  (v2/mine.rs), so the block partial sums must be materialised;
- rank r is a power of two in [32, 1024] (api/sanity_checks.rs); the credit per attempt is
  tile_size * (k / r) * 128 (penalized_adjustment_factor, PENALTY_BASE_RANK = 128), i.e.
  128 units per output entry per r-block, whatever r is.

Part 1 counts overflow of Strassen operand sums exactly (convolution of the entry laws).
Part 2 is a cost model [estimate]: per r-block and per output entry, tensor cores do the
MACs and CUDA cores do the XOR fold plus Strassen's extra output additions; the two unit
types are assumed to overlap perfectly. Throughputs are nominal H100 SXM figures
(NVIDIA H100 whitepaper: INT8 dense 1979 TOPS; 64 INT32 lanes per SM, 132 SMs, 1.98 GHz).

Standard library only. Run: python -I analysis/pearl_v3_strassen_int8.py
"""

from fractions import Fraction

INT8_LO, INT8_HI = -128, 127


def uniform(lo: int, hi: int) -> dict[int, Fraction]:
    p = Fraction(1, hi - lo + 1)
    return {v: p for v in range(lo, hi + 1)}


def convolve(d1: dict[int, Fraction], d2: dict[int, Fraction], sign: int = 1) -> dict[int, Fraction]:
    out: dict[int, Fraction] = {}
    for a, pa in d1.items():
        for b, pb in d2.items():
            v = a + sign * b
            out[v] = out.get(v, Fraction(0)) + pa * pb
    return out


def p_overflow(d: dict[int, Fraction]) -> float:
    return float(sum(p for v, p in d.items() if v < INT8_LO or v > INT8_HI))


def support(d: dict[int, Fraction]) -> tuple[int, int]:
    return min(d), max(d)


# ---------------------------------------------------------------- Part 1: overflow
u = uniform(-32, 31)
noise = convolve(u, u, sign=-1)  # u_p - u_q; p != q, entries of E_AL independent

regimes = {
    "zero inputs (A = B = 0, admitted by V3)": {0: Fraction(1)},
    "inputs uniform on [-8, 8]": uniform(-8, 8),
    "inputs uniform on [-64, 64]": uniform(-64, 64),
}

print("Part 1. Overflow of Strassen operand sums in INT8 (exact)")
print(f"noise entry support {support(noise)}")
for name, inp in regimes.items():
    x = convolve(inp, noise)  # one noised operand entry
    lvl1 = convolve(x, x)  # sum (or difference: symmetric law) of two entries
    lvl2 = convolve(lvl1, lvl1)  # sum of four entries, second Strassen level
    print(f"  {name}")
    print(f"    noised entry support {support(x)}, P(outside INT8) = {p_overflow(x):.3g}")
    print(f"    level 1 (sum of 2): support {support(lvl1)}, P(overflow) = {p_overflow(lvl1):.3g}")
    print(f"    level 2 (sum of 4): support {support(lvl2)}, P(overflow) = {p_overflow(lvl2):.3g}")
print()

# ---------------------------------------------------------------- Part 2: cost model
TENSOR_MAC = 1979e12 / 2  # INT8 dense MAC/s
CUDA_INT32 = 132 * 64 * 1.98e9  # INT32 op/s

# CUDA-core ops per output entry per r-block.
HONEST_CUDA = 1.0  # XOR fold of the running accumulator into the jackpot
# Strassen: each of M1..M5 feeds two output quadrants. One use accumulates on the tensor
# core for free (D = A B + C); the second needs an INT32 add of a quarter-size matrix:
# 5 adds of mn/4 = 1.25 per output entry. Plain bookkeeping without that trick: 8 adds = 2.0.
STRASSEN_EXTRA = {"shared-product trick": 1.25, "plain Strassen": 2.0}
M = N = 4096  # operand sums: 4 sums of (m/2)(r/2) and of (n/2)(r/2), packed 4 per INT32 op
CREDIT = 128  # credit units per output entry per r-block (rank penalty)


def times(r: int, extra: float, ratio_scale: float = 1.0) -> tuple[float, float]:
    cuda = CUDA_INT32 / ratio_scale
    honest = max(r / TENSOR_MAC, HONEST_CUDA / cuda)
    operand_sums = r * (1 / N + 1 / M) / 4
    strassen = max(7 * r / 8 / TENSOR_MAC, (HONEST_CUDA + extra + operand_sums) / cuda)
    return honest, strassen


print("Part 2. One Strassen level, zero inputs, H100 [estimate]")
print(f"tensor INT8 MAC/s {TENSOR_MAC:.3g}, CUDA INT32 op/s {CUDA_INT32:.3g}, "
      f"ratio {TENSOR_MAC / CUDA_INT32:.1f}")
best_honest_rate = CREDIT / times(128, 0)[0]
for label, extra in STRASSEN_EXTRA.items():
    print(f"  {label} (+{extra} CUDA ops per entry per block)")
    print("    r     speedup at same r   credit rate vs honest r=128")
    for r in (128, 256, 512, 1024):
        h, s = times(r, extra)
        print(f"    {r:<5} {h / s:<19.3f} {CREDIT / s / best_honest_rate:.3f}")
    # break-even rank: 7r/8/T = (1 + extra)/I
    r_star = 8 / 7 * (HONEST_CUDA + extra) * TENSOR_MAC / CUDA_INT32
    print(f"    break-even r (Strassen faster than honest at same r): {r_star:.0f}")
print()

print("Sensitivity: break-even r against the tensor/CUDA throughput ratio (shared-product trick)")
for ratio in (15, 30, 59, 120):
    r_star = 8 / 7 * (HONEST_CUDA + 1.25) * ratio
    print(f"  ratio {ratio:>3}: break-even r = {r_star:.0f}")
