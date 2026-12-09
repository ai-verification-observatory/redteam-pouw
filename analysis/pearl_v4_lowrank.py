"""Pearl V4 (FP8, H100): does the low-rank shortcut reproduce the device product?

Attacks 2 and 3 of targets/pearl-cupow/assumption.md, adversary level A0.

Input: dump directories written by analysis/pearl_v4_dump (Pearl's own Rust code
at commit 5bae0e8, run offline on our copy). Each holds the two noised FP8
operands A', B' exactly as Pearl's verifier builds them, the noise factors E, F,
the per-row scales alpha, beta, the clean codes, and the device output D from
Pearl's bit-exact H100 emulation (H100::matmul_fp8).

Write the noised operand as A' = L_A + R_A with
    L_A = alpha (.) X + beta (.) (E_A F_A^T)    (exact real arithmetic)
and R_A the rest (FP8 rounding, the device rounding of E F^T, and Pearl's
downscaling of small entries). With X = 0, L_A has rank r = 32. Then
    A' B'^T = L_A L_B^T + L_A R_B^T + R_A L_B^T + R_A R_B^T.
The shortcut (attack 2) computes the first three terms and drops R_A R_B^T.
Attack 3 corrects the entries the shortcut gets wrong; the share of wrong
entries is a lower bound on what it must recompute.

All arithmetic is exact (Python integers and fractions). For each output entry
the script compares, in units of the FP32 ulp of D:
  P  = A' B'^T, the exact real product (any algorithm that gets the real
       product right, however it does it);
  T  = P - R_A R_B^T, the three-term shortcut;
  RR = R_A R_B^T, the dropped term.
An entry is reproduced when |X - D| < ulp(D)/2, i.e. X rounds to D in FP32
(exact ties are counted as misses; none occur below).

Usage, from the repository root:
    python -I analysis/pearl_v4_lowrank.py <dump_dir> [<dump_dir> ...]
"""

import json
import os
import statistics
import sys
from fractions import Fraction

SCRATCH_NOTE = "Dumps are deterministic: rerun analysis/pearl_v4_dump with the meta.json parameters."


def fp8_units(byte):
    """E4M3 value in units of 2^-9, as an exact integer."""
    sign = -1 if byte & 0x80 else 1
    e = (byte >> 3) & 0x0F
    m = byte & 0x07
    assert (byte & 0x7F) != 0x7F, "NaN in FP8 operand"
    mag = m if e == 0 else (8 + m) << (e - 1)
    return sign * mag


def bf16_parts(bits):
    """BF16 value as (integer mantissa M, exponent s): value = M * 2^s."""
    sign = -1 if bits & 0x8000 else 1
    e = (bits >> 7) & 0xFF
    m = bits & 0x7F
    assert e != 0xFF, "non-finite BF16 scale"
    if e == 0:
        return sign * m, -133
    return sign * (128 + m), e - 134


def read_u16(path):
    raw = open(path, "rb").read()
    return [int.from_bytes(raw[i:i + 2], "little") for i in range(0, len(raw), 2)]


def read_f32(path):
    import struct
    raw = open(path, "rb").read()
    return list(struct.unpack("<%df" % (len(raw) // 4), raw))


def ulp32(x):
    """FP32 ulp at x, as a Fraction."""
    if x == 0:
        return Fraction(1, 2 ** 149)
    f = Fraction(abs(x))
    e = f.numerator.bit_length() - f.denominator.bit_length()
    if Fraction(2) ** e > f:
        e -= 1
    return Fraction(2) ** max(e - 23, -149)


def side(d, name, rows, k, r):
    """Per row: (scale exponent c, integer vector R * 2^-c, integer vector L * 2^-c, A' ints)."""
    op = open(os.path.join(d, name + ".bin"), "rb").read()
    e = open(os.path.join(d, "E" + name + ".bin"), "rb").read()
    f = open(os.path.join(d, "F" + name + ".bin"), "rb").read()
    codes = open(os.path.join(d, "codes" + name + ".bin"), "rb").read()
    alpha = read_u16(os.path.join(d, "alpha" + name + ".bin"))
    beta = read_u16(os.path.join(d, "beta" + name + ".bin"))
    fcols = [[fp8_units(f[u * r + t]) for t in range(r)] for u in range(k)]
    out = []
    for i in range(rows):
        a_int = [fp8_units(op[i * k + u]) for u in range(k)]          # units 2^-9
        e_row = [fp8_units(e[i * r + t]) for t in range(r)]
        ef = [sum(x * y for x, y in zip(e_row, fcols[u])) for u in range(k)]  # units 2^-18
        ma, ea = bf16_parts(alpha[i])
        mb, eb = bf16_parts(beta[i])
        code = [c - 256 if c > 127 else c for c in codes[i * k:(i + 1) * k]]  # X = code * 1.0
        c = min(ea, eb - 18, -9)
        lv = [ma * x * 2 ** (ea - c) + mb * y * 2 ** (eb - 18 - c) for x, y in zip(code, ef)]
        rv = [a * 2 ** (-9 - c) - l for a, l in zip(a_int, lv)]
        out.append((c, rv, lv, a_int))
    return out


def quantiles(xs):
    xs = sorted(xs)
    q = lambda p: xs[min(len(xs) - 1, int(p * len(xs)))]
    return "median %.3g, 90%% %.3g, max %.3g" % (q(0.5), q(0.9), xs[-1])


def analyse(d):
    meta = json.load(open(os.path.join(d, "meta.json")))
    m, n, k, r = meta["m"], meta["n"], meta["k"], meta["r"]
    A = side(d, "A", m, k, r)
    B = side(d, "B", n, k, r)
    D = read_f32(os.path.join(d, "D.bin"))
    hit_p = hit_t = same_pt = 0
    err_p, err_t, drop, drop_dev = [], [], [], []
    rel_r = []
    for i in range(m):
        ca, ra, la, aa = A[i]
        for j in range(n):
            cb, rb, lb, bb = B[j]
            p = Fraction(sum(x * y for x, y in zip(aa, bb)), 2 ** 18)
            rr = Fraction(sum(x * y for x, y in zip(ra, rb))) * Fraction(2) ** (ca + cb)
            t = p - rr
            dv = Fraction(D[i * n + j])
            u = ulp32(D[i * n + j])
            ep, et = abs(p - dv) / u, abs(t - dv) / u
            err_p.append(float(ep))
            err_t.append(float(et))
            drop.append(float(abs(rr) / u))
            if dv != 0:
                drop_dev.append(float(abs(rr) / (abs(dv) / 2 ** 13)))
            hit_p += ep < Fraction(1, 2)
            hit_t += et < Fraction(1, 2)
            same_pt += abs(rr) / u < Fraction(1, 2)
    # Relative size of the residual R_A against the operand, per row (RMS ratio).
    for c, rv, lv, aa in A:
        num = sum(x * x for x in rv)
        den = sum(a * a for a in aa) * 4 ** (-9 - c)
        rel_r.append((num / den) ** 0.5 if den else float("nan"))
    cells = m * n
    lines = [
        "== %s: setting %s, H100, m = %d, n = %d, k = %d, r = %d, seed %d (Pearl %s)"
        % (os.path.basename(d.rstrip("/\\")), meta["setting"], m, n, k, r, meta["seed"], meta["pearl_commit"]),
        "RMS of R_A relative to A', per row: %s" % quantiles(rel_r),
        "Output entries: %d" % cells,
        "Exact real product P reproduces D: %d of %d (%.1f%%)" % (hit_p, cells, 100 * hit_p / cells),
        "  |P - D| in FP32 ulps of D: %s" % quantiles(err_p),
        "Three-term shortcut T reproduces D: %d of %d (%.1f%%)" % (hit_t, cells, 100 * hit_t / cells),
        "  |T - D| in FP32 ulps of D: %s" % quantiles(err_t),
        "Dropped term R_A R_B^T in FP32 ulps of D: %s" % quantiles(drop),
        "Dropped term in units of 2^-13 |D| (the H100 window's 13 fractional bits): %s" % quantiles(drop_dev),
        "  below half an FP32 ulp (dropping it changes nothing even against P): %d of %d (%.1f%%)"
        % (same_pt, cells, 100 * same_pt / cells),
    ]
    return "\n".join(lines)


def main():
    dirs = sys.argv[1:]
    if not dirs:
        sys.exit(__doc__)
    print(__doc__.strip().splitlines()[0])
    print(SCRATCH_NOTE)
    print()
    for d in dirs:
        print(analyse(d))
        print()


if __name__ == "__main__":
    main()
