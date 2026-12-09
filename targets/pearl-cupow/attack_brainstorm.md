# Attack brainstorm for the noised product (Pearl FP8 and KW)

Unreviewed LLM brainstorm, 2026-12-03

Scope: algorithmic shortcuts for computing the noised product (FP8, Pearl Assumption 1) or the KW transcript faster than honest, that are **not** among the 10 classes in `assumption.md` section 3, plus sharper variants of those classes. Every claim is a hypothesis to be checked, not a result. Levels A0/A1/A2 as in `threat-models/adversary-levels.md`. Ideas are ordered by plausibility times impact. Parameters: $r = 32$, $1024 \le k \le 2^{16}$, E4M3 has about 253 finite codes, group size 32, accumulator mantissa $W = 13$ (Hopper) or $W = 25$ (Blackwell), tile shape $|I_A| \ge 4$, $|I_B| \ge 16$, $256 \le |I_A||I_B| \le 2048$, $k(|I_A| + |I_B|) \le 2^{22}$, FP8 relative rounding $u \approx 2^{-4} = 0.0625$ at the noise scale.

A recurring structural fact used below. In Pearl the F factor $F_X \in \mathrm{FP8}^{k \times r}$ depends only on the $k$ axis and the seed, shared across all rows of a strip, and $E_X$ carries the per-row weight. For $A = B = 0$ the operand entry is $\tilde A_{iu} = Q(\beta_i \langle E_{i,:}, F_{u,:}\rangle)$: row $i$ quantizes the inner products of one fixed $r$-vector $g_i := \beta_i E_{i,:}$ against the $k$ dictionary rows $F_{u,:}$. So before quantization $\tilde A$ is exactly $Q(G_A F_A^\top)$ with $G_A \in \mathbb{R}^{|I_A| \times r}$, a quantized rank-$r$ factorization. The whole hardness is that entrywise $Q$ raises the rank.

---

## 1. Exact-accumulation regime enables bilinear (Strassen-class) attacks

**Scheme(s):** FP8 (sharper variant of class 1 and of the Blackwell note in `pearl_assumption1_notes.md`). **Level:** A2 (custom silicon); A0 on the subset of tiles where the GPU's own accumulation is exact.

**Mechanism.** Class 1 blocks Strassen on Hopper because the group accumulation truncates (table rank 108 of 127) and because truncating addition is non-associative, so any reordering of summands changes the bits. The sharper point: non-associativity bites **only when truncation actually loses bits**. A product of two E4M3 significands is an 8-bit integer ($\le 15 \times 15 = 225$); 32 of them aligned to a common group exponent sum to under $2^{18}$; across $G = k/32$ groups the running magnitude spans about $\log_2 k \le 16$ bits. When the within-group exponent spread stays below $W - 8$ and the cross-group span below $W$, the entire dot product is an **exact integer** and addition is associative, so Strassen and any bilinear scheme reproduce the bits exactly. Blackwell ($W = 25$) makes this exact regime cover almost all noise tiles, where Hopper ($W = 13$) does not; the saving on exact tiles is the bilinear ratio, about $r^{3-\omega}$ per $r\times r$ block or the Strassen constant on the full $m\times n\times k$ product.

**Strongest objection.** The verifier pins Device, so A0 on a real Hopper gets few or no exact tiles; the attack is A2 (an ASIC reproducing Blackwell semantics), which the target partly excludes by fixing the device. Even in the exact regime the attacker must still match the exact integer value, so it buys only the bilinear constant, not a new exponent at $n \sim 10^4$.

**Cheapest test.** Extend the step-1 CPU emulator: for Hopper and Blackwell semantics, at $k \in \{2^{10}, \dots, 2^{16}\}$ and $A = B = 0$, count the fraction of output cells whose accumulation incurs zero truncation loss (compare the truncating replay against an exact integer accumulation). One script, a day.

**Plausibility 4, impact 5.** The exactness criterion is decidable and settles whether Blackwell or any exact-arithmetic chip breaks the scheme.

## 2. Bit-exactness is the only barrier: the operands are near-low-rank

**Scheme(s):** FP8 (new framing; also a weakness of the target statement). **Level:** A0.

**Mechanism.** $\tilde A = Q(G_A F_A^\top) = G_A F_A^\top + R_A$ where $R_A$ is the entrywise rounding error, $\|R_A\|_F \approx u\,\|G_A F_A^\top\|_F$ with $u \approx 0.06$. So $\tilde A$ has $r = 32$ singular values of order $\sqrt{|I_A|k}$ and a rounding floor of relative size $u$; its stable rank is about $r + O(u^2 \cdot \text{rest})$, far from a generic FP8 matrix of the same shape, which has full stable rank. A randomized or sketched matmul (keep the rank-$r$ part, approximate the floor) computes $\tilde A \tilde B^\top$ to relative accuracy $u$ in $O(|I_A|(k + |I_B|)r)$, which beats the generic $|I_A||I_B|k$ whenever $r < |I_B|$. Therefore $W_{\mathrm{noise}} < W_{\mathrm{gen}}$ in any approximate norm: the inequality in `assumption.md` section 1 is **false against generic** once $\varepsilon$ is read in an approximate sense, and is rescued only by the bit-exact (hash) requirement. The consequence for the research plan: do not try to prove approximate-arithmetic hardness; the entire security budget sits in bit-exactness and non-associativity, and lower bounds (step 4) must be stated for the exact-bit function, not for the real-valued product.

**Strongest objection.** The scheme never asks for an approximate product; the ticket hashes exact bits, so a $u$-accurate answer wins with probability $2^{-256}$. The observation reframes the target but is not itself a faster exact algorithm.

**Cheapest test.** On the emulator, compute the singular-value profile of $\tilde A$ for $A = B = 0$ and confirm the $r$ large values plus a $u$-floor; then measure the per-entry error of the rank-$r$ truncated product against the exact tile (expect about $u$, i.e. nowhere near bit-exact). Half a day.

**Plausibility 4, impact 4.** Clarifies what the competition and any lower bound must actually target.

## 3. Approximate-rank / sign-rank lower bound of the quantized Gram matrix

**Scheme(s):** FP8 (lower-bound route; its attack dual is low-degree lifting). **Level:** A0.

**Mechanism.** Any algorithm that factors the tile as $\tilde A \tilde B^\top = P M Q^\top$ with inner dimension $R$ and then forms $M = P_F^\top Q_F$ costs $O((|I_A| + |I_B|)kR / \dots)$ and beats naive only if $R < |I_B|$. The smallest such $R$ is the rank of the quantized matrix $Q(G_A F_A^\top)$ as a function of the dictionary. Write $Q(x) = \sum_d c_d x^d$ (or any additive model); then $\tilde A_{iu} = \sum_d c_d \langle g_i, F_{u,:}\rangle^d$ lifts to a factorization of rank $\sum_d \binom{r+d-1}{d}$ using symmetric tensor powers $g_i^{\otimes d}$, $F_{u,:}^{\otimes d}$. Because $Q$ is a step function over about 253 levels, any additive model needs degree of order $r$, so the lifted rank is superpolynomial: this is the obstruction, and bounding it from below (approximate rank, or $\gamma_2$ / margin / sign-rank of the quantized Gram matrix) is a concrete lower bound for the whole class of "factor through a feature map of the operands" algorithms, which contains low-rank, polynomial, and sketching attacks. Target quantity: $\mathrm{rank}_\epsilon\big(Q(G F_A^\top) \cdot Q(G' F_B^\top)^\top\big)$.

**Strongest objection.** Approximate-rank lower bounds are hard to prove and, even when large, do not exclude lookup-table (non-arithmetic) algorithms (class 6) or RAM tricks; the bound would cover only arithmetic-factoring attacks. It also may be hard to make unconditional rather than conditional on a communication-complexity conjecture.

**Cheapest test.** Numerically: build $\tilde A, \tilde B$ for $A = B = 0$ at $r = 32$, $k = 1024$, and compute the numerical $\epsilon$-rank of $\tilde A$ and the best low-degree-lifting rank for degrees $d = 1,2,3$; see whether any modest $R$ gets within $u$ (it should not). One script, a day. This both tests the attack dual and calibrates the lower-bound target.

**Plausibility 3, impact 5 (as a lower-bound route).** This is the most direct attack on layer 3 of the evidence standard; speculative that the bound is provable.

## 4. Thin-tile memory-bound baseline: the MAC model mismeasures generic GPU cost

**Scheme(s):** FP8 (weakness of the target statement and the competition scoring). **Level:** A0.

**Mechanism.** The work model counts $T_{\mathrm{tile}} = |I_A||I_B|k$ MACs, but a verified tile is extremely thin: with $|I_A| = 4$, $|I_B| = 16$, $k = 2^{16}$ it does about $4.2$M MACs while reading about $1.3$M FP8 operands, arithmetic intensity near 3 MAC/byte, far below the roughly 300 a Hopper needs to be compute-bound. So the per-tile noised product the competition scores is **memory-bound**, and the MAC-based $W_{\mathrm{gen}}$ overstates the compute a GPU actually spends; two kernels with equal MAC counts can differ severalfold in time through layout and fusion alone. The ratio test "noise time over generic FP8 time" then measures bandwidth scheduling, not any algebraic shortcut, and an honest-but-better-laid-out kernel can beat the posted honest ratio without being an attack.

**Strongest objection.** The miner computes the full $m\times n$ product at once, which is compute-bound; only verification touches a single thin tile. If the competition posts full-product shapes rather than single tiles, the baseline is compute-bound and the objection weakens. The point then narrows to: pick competition shapes with arithmetic intensity above the roofline knee, or the score is dominated by memory effects.

**Cheapest test.** Pen and paper plus the roofline: tabulate arithmetic intensity for the admissible tile shapes against the Hopper roofline knee; flag which posted shapes are memory-bound. An afternoon, no GPU needed.

**Plausibility 4, impact 3.** Does not break hardness but can invalidate the competition's scoring if shapes are chosen naively.

## 5. Truncation-aware variable-precision multiplier

**Scheme(s):** FP8 (new, custom silicon; distinct from class 9, which skips predictable or zero summands). **Level:** A2.

**Mechanism.** Within a group the shift is $\eta = \max$ exponent, and every product is truncated to a multiple of $2^{\eta - W}$ before summing, so only the top $W + (\text{exponent gap})$ bits of each product's significand survive. A fixed-function FP8 MAC always forms the full 8-bit significand product; an ASIC that first reads the group's $\eta$ (cheap, from operand exponents) can build each product with a **variable-width multiplier** that computes only the surviving bits, saving multiplier area and energy roughly in proportion to the discarded low bits (a factor of order 2 to 4 when the exponent spread in a group is several bits, as it is for per-row-scaled noise). This is a hardware-cost attack on the premise that one MAC costs what the work model charges, not a reduction in the count of MACs.

**Strongest objection.** It saves energy and area, not operation count, so under a MAC work model it is not an advantage at all; it only matters if the economic unit is joules or transistors, and the gain is a small constant that Pearl's noise-floor and tamed-products checks already shrink by keeping exponent spreads bounded. The verifier also fixes the device in A1/A2 target variants.

**Cheapest test.** On the emulator, histogram the per-group exponent spread for $A = B = 0$ noise and compute the mean number of significand bits that survive truncation; the energy saving is the ratio to 8. A day.

**Plausibility 3, impact 3.** Real on silicon, invisible to a MAC model.

## 6. Significand-level Four-Russians table

**Scheme(s):** FP8 (sharper variant of class 6). **Level:** A0.

**Mechanism.** Class 6 tabulates over the roughly 250 full FP8 values, a table of about $250^2$ that lost to memory bandwidth for TPoW. Sharper: the only nonlinear-in-value step is the exact significand product, an 8-bit by 8-bit map on the at most $120$ distinct significands, a $120 \times 120$ table (about 14 KB) that fits in registers or L1; exponents add, and the group truncation is a shift. So the inner loop becomes table lookup plus shift plus integer add, which on an ASIC or even a CPU with gather can approach the throughput of a native MAC without a multiplier array. The saving is multiplier area, and on general hardware a latency win only if the lookup hides under memory traffic.

**Strongest objection.** On a GPU the native tensor-core MAC already costs essentially nothing per op, and a gather-based path is slower, not faster, so this reproduces the TPoW bandwidth failure one level down; it helps only bespoke hardware, where it collapses into idea 5.

**Cheapest test.** Microbenchmark a CPU inner loop: table-lookup significand product plus shift-add accumulation versus a straight FP8 emulation, at $k = 2^{14}$. Half a day.

**Plausibility 2, impact 3.**

## 7. Dual-modulus (CRT) Strassen for the KW integer scheme

**Scheme(s):** KW (sharper variant of class 1 for the integer scheme). **Level:** A2, also A0 in principle.

**Mechanism.** Class 1 blocks Strassen on KW because sums of 8-bit operands overflow a quarter of the time and correcting costs more than it saves. Run Strassen instead modulo two small primes $p_1, p_2$ with $p_1 p_2$ exceeding the maximal exact block entry (bounded since inputs are 7-bit and $r = 32$, so block sums are at most about $32 \cdot 64^2 \approx 2^{17}$): modular sums of operands never overflow the narrow type, and CRT reconstructs the exact integer partial sum that the transcript hashes. This sidesteps the overflow objection at a cost of two Strassen passes.

**Strongest objection.** The transcript forces every standard-basis $r\times r$ block partial sum ($r = 32$) to be materialized and hashed, so Strassen can only be applied inside each $32\times 32$ block product, where its saving is about $32^{3-\omega} \approx 2$, exactly cancelled by the 2x CRT overhead; net gain near zero. Any cross-block Strassen would combine blocks that the hash requires separately.

**Cheapest test.** Arithmetic: compare $2 \cdot C_{\mathrm{Strassen}}(32)$ against $C_{\mathrm{naive}}(32)$ with measured Strassen constants at $r = 32$; confirm the ratio sits near 1. An hour.

**Plausibility 2, impact 3.**

## 8. Seed-grinding into the exact-accumulation regime, then bilinear

**Scheme(s):** FP8 (sharper variant of class 7, combined with idea 1). **Level:** A1.

**Mechanism.** In the real protocol the miner grinds commitments (class 7, 8). If idea 1 holds that bilinear attacks are valid exactly on tiles where accumulation is lossless, a miner can grind the seed so that a target tile's noise lands in the exact regime (small within-group exponent spread), then Strassen that tile on general hardware with bit-exact agreement. The grind cost is set by how rare the exact regime is on the fixed device; on Hopper it may be very rare, on Blackwell common.

**Strongest objection.** On Hopper the exact regime for a full $k = 2^{16}$ dot product is essentially empty, so the grind never succeeds; where it is common (Blackwell) the attack reduces to idea 1 and needs no grinding. SampleLine has about 150 bits of min-entropy, so steering the whole tile into a rare regime is infeasible.

**Cheapest test.** Reuse idea 1's exact-tile fraction $p$; the expected grind cost is $1/p$ seed derivations per exact tile. No new code.

**Plausibility 2, impact 3.**

## 9. One-sided exact operand with rank-r approximation of the other

**Scheme(s):** FP8 (sharper variant of class 2). **Level:** A0.

**Mechanism.** Instead of the symmetric drop of $E_A E_B^\top$ (class 2), keep $\tilde A$ exact and replace $\tilde B$ by its rank-$r$ part $\beta N_B$ (the pre-rounding factorization, known to the attacker from the public seed): $\tilde A \tilde B^\top = \tilde A(\beta N_B)^\top + \tilde A R_B^\top$. The first term is $O(|I_A|(k + |I_B|)r)$ through the factor. Only $\tilde A R_B^\top$, exact operand times the B-side rounding error, is expensive. If $R_B$ had exploitable structure this would win by $r/|I_B|$.

**Strongest objection.** $R_B$ is the entrywise FP8 rounding error of a pseudorandom rank-$r$ matrix and is empirically full-rank and incompressible, so $\tilde A R_B^\top$ is a generic product of relative size $u \approx 0.06$, and dropping or approximating it misses nearly every tile at bit-exactness (the class 2 objection: about 3 ulp, almost all entries wrong).

**Cheapest test.** On the emulator compute $\tilde A R_B^\top$ and its singular spectrum, and the fraction of cells that would be bit-exact if it were dropped. Half a day, shares code with ideas 2 and 3.

**Plausibility 2, impact 2.**

## 10. Bit-sliced INT7 boolean Four-Russians for the transcript

**Scheme(s):** KW (new for the integer scheme). **Level:** A0.

**Mechanism.** Decompose each 7-bit operand into bit planes and compute the block products as a sum of shifted boolean-weighted products; the method of four Russians does each boolean plane product in $O(r^3 / \log r)$, giving a $\log r$-factor saving on each $r\times r$ transcript block before carries are assembled.

**Strongest objection.** $r = 32$ makes $\log r = 5$ a tiny saving, bit-slicing multiplies memory traffic (the TPoW bandwidth failure), and the carries recombining the 7 planes into the exact partial sum the transcript hashes erase most of the boolean-matmul win. Net gain negligible at deployed $r$.

**Cheapest test.** Operation count: compare $7^2$ boolean $32\times32$ Four-Russians products plus carry assembly against one integer $32\times32$ product. An hour.

**Plausibility 2, impact 2.**

---

## Discarded ideas

- Approximate scan then exact only on candidate winners: the ticket hashes exact bits, so an approximate tile predicts nothing about the win, as in class 3.
- Fourier or Walsh-Hadamard structural attacks (as in `kw_rotation.tex`): Pearl's SampleLine is BLAKE3-XOF pseudorandom, so the noise has no transform structure to pre-invert; the rotation attacks are specific to the Hadamard rotation variant (class 10) and do not port.
- Random permutation of the contraction axis: all pairwise products still appear and are precomputable, as KW note in their Appendix A.
- Distributional or histogram shortcut over the FP8 code pairs: the exact tile value needs the per-index alignment of the two operands over $k$, which no marginal distribution supplies.
- High-degree polynomial surrogate for $Q$: capturing about 253 FP8 levels needs degree of order $r$, so the lifted rank is superpolynomial; this is the obstruction, folded into idea 3 rather than an attack.
- Monte-Carlo column sampling of the contraction: same hash-sensitivity failure as approximate scan.
- SVD or sketch of the public $\tilde B$ reused across 4 blocks: reduces to the rank-$r$ part (idea 9) plus the incompressible rounding residual; the reuse itself is the known preprocessing gap (class 8).

---

## Triage (2026-12-07)

Read against `REVIEW.md` and `assumption.md`. No idea gives a new attack on existing hardware. Ideas 1, 5 and 8 need a new chip (labelled *new chip*, `README.md` decision of 2026-12-07); the brainstorm's label "A2 (custom silicon)" does not match `threat-models/adversary-levels.md`, where A2 is physical access to existing hardware. Known bilinear schemes on the $32 \times 32 \times 32$ blocks gain about 2 in multiplications (1.95 Strassen, 2.05 with AlphaEvolve's 48-multiplication $4 \times 4$ scheme), less once additions count.

| # | Verdict | Where it went |
|---|---|---|
| 1 | Already F6, with measured truncation rates. Existing hardware loses (FP64 about 30 times slower than FP8 on H100); a new chip gains only in multiplication count, since Strassen needs about 23-bit multipliers in place of 4-bit ones | REVIEW §5.2, "Who can use it" |
| 2 | Already F8. Uses $u \approx 0.06$; the RMS value at noise scale is about 0.02 (REVIEW §5.3) | none |
| 3 | Contradicts idea 2: the $\epsilon$-rank at $\epsilon \approx u$ is about $r$, so an approximate-rank bound cannot give hardness. A useful version needs $\epsilon$ below the accumulator resolution, where it becomes a question about the rounding residual $R$. "Degree of order $r$" for $Q$ is unsupported; the degree depends on the number of levels, not on $r$ | dropped |
| 4 | Correct (about 3 MACs per byte for one tile) but affects only benchmark design | `assumption.md`, scoring rule |
| 5 | New chip only; FP8 significand multipliers are 4 by 4 bits, so little to save | dropped |
| 6 | Miscounted: E4M3 significands are 4 bits, a table of 8 by 8 (16 by 16 with subnormals), not 120 by 120. A hardware multiplier of that size is already cheaper than a lookup | dropped |
| 7 | Its own objection holds: Strassen within $m \times 32 \times n$ blocks gains about 2, cancelled by the CRT pass. The point that the KW hash does not force the naive product inside a block is now in REVIEW | REVIEW §5.2, V3 paragraph |
| 8 | Reduces to idea 1 | dropped |
| 9 | Already the class 2 objection (F8) | none |
| 10 | Negligible at $r = 32$ | dropped |
