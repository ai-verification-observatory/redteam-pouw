"""Attack 9 (inputs chosen by the prover) on Pearl, priced at deployed parameters.

Facts from the code at pearl-research-labs/pearl@5bae0e8 (zk-pow/src):
- V3 (mainnet, INT7): inputs range-checked to [-64, 64], nothing else; noise entry
  u_p - u_q with u uniform on [-32, 31] (v2/circuit/pearl_noise.rs). The noise of A
  comes from a_seed, fixed by the commitment of A, so A cannot be chosen to cancel it.
- V4 (testnet, FP8): jackpot policy (v4/api/jackpot_policy.rs): at most eps_idle = 1/64
  dead entries per tile side (|X| >= tau_idle * sigma, tau_idle = 8), at most
  floor(k h w / 20) skippable summands, noise floors 4 (A) and 8 (B), row noise
  coverage >= 1/25. Noise-to-signal ratio delta = 1 on H100, 1/2 on B200
  (v4/api/public_params.rs, lg2_delta).

What chosen inputs buy, by route:
1. Fast matrix multiplication on V3: one Strassen level fits INT8 at zero inputs; priced in
   pearl_v3_strassen_int8.py (no gain at the deployed rank).
2. Zero skipping on V3: a chip that skips zero operands. Inputs cannot cancel the noise,
   so the zero rate is P(a + n = 0) per operand, largest at a = 0.
3. Structured 2:4 sparsity on existing tensor cores (two zeros in every four operands):
   probability that a random group of four noised operands qualifies.
4. Policy slack on V4: the share of summands the policy lets the prover make dead or
   skippable on purpose. Upper bounds only; no shortcut that uses them is known.

Standard library only. Run: python -I analysis/pearl_input_choice.py
"""

from fractions import Fraction
from math import comb, log10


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


u = uniform(-32, 31)
noise = convolve(u, u, sign=-1)

print("Route 2. Zero operands on V3 (exact)")
regimes = {
    "zero inputs": {0: Fraction(1)},
    "inputs uniform on [-64, 64]": uniform(-64, 64),
}
p_zero_max = None
for name, inp in regimes.items():
    x = convolve(inp, noise)
    pz = x.get(0, Fraction(0))
    p_prod = 1 - (1 - pz) ** 2
    print(f"  {name}: P(noised entry = 0) = {float(pz):.5f}, "
          f"P(product has a zero factor) = {float(p_prod):.4f}")
    if p_zero_max is None:
        p_zero_max = pz
best_a = max(range(-64, 65), key=lambda a: noise.get(-a, Fraction(0)))
print(f"  P(a + n = 0) is largest at a = {best_a}: {float(noise[-best_a]):.5f} = 1/64; "
      "no input does better, so zero skipping gains at most "
      f"{float(1 - (1 - p_zero_max) ** 2):.2%} of the MACs, on a new chip")
print()

print("Route 3. 2:4 structured sparsity on existing tensor cores, zero inputs (exact)")
pz = float(p_zero_max)
p_group = sum(comb(4, j) * pz**j * (1 - pz) ** (4 - j) for j in range(2, 5))
print(f"  P(a group of 4 noised operands has >= 2 zeros) = {p_group:.2e}")
print(f"  a whole 2:4 tile row of k = 4096 (1024 groups) qualifies with P = 10^{1024 * log10(p_group):.0f}")
print()

print("Route 4. V4 policy slack, upper bounds on summands an input choice can shape")
EPS_IDLE = Fraction(1, 64)
SKIP = Fraction(1, 20)
dead_any = 1 - (1 - EPS_IDLE) ** 2  # summand with a dead factor on either side
print(f"  dead entries per side <= {float(EPS_IDLE):.4f}; summands touching a dead entry <= {float(dead_any):.4f}")
print(f"  skippable summands <= {float(SKIP):.4f}")
print(f"  union bound, dead factor or skippable: <= {float(dead_any + SKIP):.4f}")
print(f"  as in REVIEW F7 (1/64 + 1/20): {float(EPS_IDLE + SKIP):.4f}")
for device, delta, w in (("H100", 1.0, 13), ("B200", 0.5, 25)):
    print(f"  {device}: delta = {delta}, dead means |X| >= {8 * delta:g} x row RMS, "
          f"noise at a dead entry <= 1/8 of its size, so its FP8 code is still random "
          f"(E4M3 relative ulp 1/16 to 1/8); window W = {w}")
