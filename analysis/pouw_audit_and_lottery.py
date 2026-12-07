"""How much work can a PoUW prover skip and still pass? Two verification modes.

Mode A, full commitment with random audits (the mode this repository assumes
for compute verification): the prover commits to all n output tiles, the
verifier recomputes k tiles drawn uniformly without replacement, bit for bit.
A prover that fakes a fraction f of the tiles escapes with the hypergeometric
probability C(n - fn, k) / C(n, k), which is at most (1 - f)^k.

Mode B, lottery (Pearl's mining mode): the verifier sees only winning tickets.
The ticket count over a window is Poisson with mean mu for an honest prover
and mu (1 - f) for a prover that diverts a fraction f of its tile work. The
verifier rejects below a threshold set for an honest false-reject rate alpha.

Standard library only. Run: python -I analysis/pouw_audit_and_lottery.py
"""

from math import comb, exp, lgamma, log
from statistics import NormalDist


def escape_audit(n: int, k: int, f: float) -> float:
    """Probability that k uniform audits without replacement miss every faked tile."""
    faked = round(f * n)
    if k > n - faked:
        return 0.0
    return comb(n - faked, k) / comb(n, k)


def poisson_cdf(x: int, mu: float) -> float:
    """P[N <= x] for N ~ Poisson(mu), summed in log space."""
    if x < 0:
        return 0.0
    total, term_log = 0.0, -mu
    for i in range(x + 1):
        if i > 0:
            term_log += log(mu) - log(i)
        total += exp(term_log)
    return min(total, 1.0)


def lottery_threshold(mu: float, alpha: float) -> int:
    """Largest t with P[Poisson(mu) < t] <= alpha: reject if the count is below t."""
    lo = 0
    hi = int(mu + 10 * mu**0.5 + 10)
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if poisson_cdf(mid - 1, mu) <= alpha:
            lo = mid
        else:
            hi = mid - 1
    return lo


def lottery_escape(mu: float, f: float, t: int) -> float:
    """Probability that a prover diverting fraction f still reaches threshold t."""
    return 1.0 - poisson_cdf(t - 1, mu * (1 - f))


def max_hidden_fraction(mu: float, alpha: float, escape: float) -> float:
    """Largest f that still passes with probability >= escape, by bisection."""
    t = lottery_threshold(mu, alpha)
    lo, hi = 0.0, 1.0
    for _ in range(60):
        mid = (lo + hi) / 2
        if lottery_escape(mu, mid, t) >= escape:
            lo = mid
        else:
            hi = mid
    return lo


def main() -> None:
    print("== Mode A: full commitment, k audited tiles out of n ==")
    n = 2**20
    print(f"n = {n} tiles per window")
    print(f"{'f faked':>10} | " + " | ".join(f"k={k:>5}" for k in (64, 256, 1024, 4096)))
    for f in (0.10, 0.03, 0.01, 0.003, 0.001):
        row = " | ".join(f"{escape_audit(n, k, f):7.1e}" for k in (64, 256, 1024, 4096))
        print(f"{f:>10.3%} | {row}")
    print()
    print("Audits needed so that faking a fraction f escapes with probability <= 1e-6:")
    for f in (0.03, 0.01, 0.003, 0.001):
        k = 1
        while escape_audit(n, k, f) > 1e-6:
            k *= 2
        lo, hi = k // 2, k
        while lo + 1 < hi:
            mid = (lo + hi) // 2
            if escape_audit(n, mid, f) > 1e-6:
                lo = mid
            else:
                hi = mid
        print(f"  f = {f:.1%}: k = {hi}")
    print()

    print("== Mode B: lottery, Poisson ticket counts ==")
    alpha = 1e-3
    print(f"honest false-reject rate alpha = {alpha:g}")
    print(f"{'mu tickets':>11} | {'threshold':>9} | {'f, 50% escape':>13} | {'f, 1% escape':>12} | {'z_alpha/sqrt(mu)':>16}")
    z = NormalDist().inv_cdf(1 - alpha)
    for mu in (1e2, 1e3, 1e4, 1e5, 1e6):
        t = lottery_threshold(mu, alpha)
        f50 = max_hidden_fraction(mu, alpha, 0.5)
        f01 = max_hidden_fraction(mu, alpha, 0.01)
        print(f"{mu:>11.0e} | {t:>9} | {f50:>13.2%} | {f01:>12.2%} | {z / mu**0.5:>16.2%}")
    print()
    print("Reading: in Mode B the hidden fraction shrinks only as 1/sqrt(mu).")
    print("To push it below 1% at alpha = 1e-3 a window needs about 1e5 tickets.")


if __name__ == "__main__":
    main()
