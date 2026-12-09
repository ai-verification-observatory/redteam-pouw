# The hardness assumption: what it would take to believe it

- Target: Pearl's proof of useful work ([code at `5bae0e8`](https://github.com/pearl-research-labs/pearl/tree/5bae0e849b0c7babe9ee69f3542a296406e02406), [whitepaper](https://pearlresearch.ai/Pearl_Whitepaper.pdf))
- Date: 2026-12-03
- Status: draft research plan, open for comments. Comment on the pull request or open an issue.
- Evidence labels: `[paper]` whitepaper or published paper; `[code review]` read from Pearl's source, nothing run; `[estimate]` our arithmetic; `[draft]` unreviewed analysis, to be checked.

Nothing here touches Pearl's network, nodes or miners.

A proof of useful work (PoUW) certifies compute through matrix products the prover computes anyway. To stop the prover from choosing inputs that make the product cheap, random noise is added to both operands after they are committed. The scheme is sound only if the noised product cannot be computed with meaningfully less work than an ordinary product. Everything else in a PoUW protocol (binding the work to the declared model, checking every tile rather than running a lottery, fixing the device) has a known engineering fix. This hardness has none: if it fails, no protocol built on it certifies work. So it comes first.

## 1. Which assumption

**The setting.** To multiply $A \in \mathbb{R}^{m \times k}$ by $B^\top$ with $B \in \mathbb{R}^{n \times k}$, the prover adds noise of low rank $r$ to each operand: $N_A = E_A F_A^\top$ with $E_A \in \mathbb{R}^{m \times r}$, $F_A \in \mathbb{R}^{k \times r}$ derived from public seeds, and similarly $N_B$. The noise can later be subtracted from the product at a cost of order $r/k + r/m + r/n$ of the full product. Low rank keeps that cost small, but it is also what an attacker would try to exploit. Pearl currently runs two schemes that defend against this in different ways:

| | **Pearl's Assumption 1** (FP8 scheme, live on Pearl's testnet since 17 Nov 2026) | **Komargodski–Weinstein conjecture** (integer scheme, live on Pearl's mainnet) |
|---|---|---|
| Arithmetic | 8-bit floating point (E4M3); the operands are rounded after the noise is added, and the GPU's accumulation rule is replayed bit for bit | 7-bit integers, exact accumulation |
| What must be hard | the product of the rounded noisy operands; rounding destroys the low rank | the transcript: every $r \times r$ block partial sum along the way, hashed into the ticket, which forces the standard blockwise algorithm |
| What is proved | nothing | only that the transcript has $n^3/r$ entries, so an attacker does at least a fraction $1/r$ of the honest work ([Komargodski, Weinstein 2025](https://arxiv.org/abs/2504.09971), App. A) |
| What is claimed | computing it is "not substantially easier", "on average" | "no noticeable speedup" |

**What compute verification needs is probably stronger than either claim.** A rough estimate ([Kubů 2026](https://ondrejkubu.github.io/writing/pouw-verification.html), [Clymer 2026](https://www.alignmentforum.org/posts/Xzf3eMnhTko7AxnEy/can-governments-quickly-and-cheaply-slow-ai-training)) puts the share of capacity that certified work must cover at 90% or more, so an advantage of a few percent may already matter. The tolerated advantage $\varepsilon$ is a parameter to be fixed later. With $W_{\mathrm{noise}}$ the least cost of computing the noised product, $W_{\mathrm{gen}}$ the least cost for generic matrices of the same shape and $T_{\mathrm{naive}} = mnk$, the target is

$$W_{\mathrm{noise}} \ge W_{\mathrm{gen}} - \varepsilon\, T_{\mathrm{naive}}$$

against an attacker who (adversary levels as in [`adversary-levels.md`](../../threat-models/adversary-levels.md)):

- (A0) knows the noise distribution in advance, but not the noise itself: the verifier draws the seed after both operands are committed, and the noise on the second operand depends on that on the first. Once a seed is revealed, the attacker may preprocess it together with the fixed operand (the model weights) and amortise that work over every product that uses the seed. How long a seed stays in use is a protocol parameter, traded against the cost of re-noising the weights, of order $nk$ per refresh. Pearl does not do this: the noise on $B$ and the whole noised $B$ are fixed by the commitment of $B$ alone, public before $A$ is committed, and reused for up to 4 blocks. That is a protocol weakness with a known fix, not part of the hardness question;
- (A1) chooses its own inputs, within whatever statistical checks the protocol imposes on them;
- (A0) may pick out tiles of the output that are cheap to compute, if it can recognise them cheaply;
- (A1, A2) runs on a device fixed by the verifier, not chosen by the prover (in Pearl's FP8 scheme the prover currently declares H100 or B200 itself).

An open problem statement on Assumption 1 (Kubů, Nov 2026, not yet public) states this for zero inputs, in three settings: exact product of a Gaussian model of the noise, the same with the GPU's accumulation, and Pearl's actual noise. Inputs chosen by the prover and preprocessing are not yet written down.

## 2. What "reasonably certain" can mean

A proof is not on offer. The hardness of ordinary matrix multiplication is itself unproved in any model that matters here. The strongest result is a claimed algebraic bound: OpenAI's preprint ["The matrix multiplication exponent is nine fourths"](https://github.com/openai/math/tree/main/preprints/The-matrix-multiplication-exponent-is-nine-fourths-November-24-2026) (24 Nov 2026, posted on GitHub with a Lean formalization, not on arXiv, not peer reviewed) reports at least $\lceil n^{9/4}/2 \rceil$ multiplication or division gates for every arithmetic circuit, additions free; the Lean proof covers division-free circuits only. The matching upper bound $\omega \le 9/4$ has independent expositions on arXiv ([Pass](https://arxiv.org/abs/2610.28627), [Zuiddam](https://arxiv.org/abs/2610.30054), [Doğan et al.](https://arxiv.org/abs/2611.09716)); the lower bound has none yet. Even if it holds, it does not cover algorithms that use table lookups or bit packing, nor bit-exact floating point. It says nothing about structured inputs such as low-rank noise, and at $n = 2^{14}$ it is a factor of about 2,900 below the honest $n^3$. No reduction from generic matrices to noise instances is known, and one is unlikely, since rounded rank-$r$ noise is far from generic.

TPoW, Lucid's proof-of-work filler for GPUs, faces the same situation for a simpler function. Its evidence is a list of known attack classes, each priced on the actual GPU, plus a public competition for the fastest kernel ([TPoW research notes](https://github.com/Lucid-Computing/autoresearch-challenge-tpow/blob/main/docs/RESEARCH.md), [security review](https://github.com/Lucid-Computing/autoresearch-challenge-tpow/blob/main/docs/SECURITY-REVIEW.md)). SHA-256 rests on the same kind of evidence. The realistic standard has four layers:

1. **A precise statement:** section 1, with the attacker's powers and $\varepsilon$ fixed.
2. **Every known attack class priced at deployed parameters,** each number reproduced by a script.
3. **Lower bounds for a restricted class of algorithms,** for instance algorithms built from the GPU's own matrix instructions (section 4, step 4).
4. **Sustained public cryptanalysis:** a competition for the fastest correct kernel for the noised product against the fastest for a generic product, on the same GPU.

**Decision criterion, to be agreed.** For example: layers 1 and 2 complete with no class saving more than $\varepsilon$, and the competition running for a stated period with the best noise kernel within $\varepsilon$ of the best generic kernel.

## 3. Attack classes

Status today. "FP8" is Pearl's Assumption 1 and "KW" the Komargodski–Weinstein scheme, the two columns of the table in section 1. Details follow the table.

| # | Attack | Level | FP8 | KW | Evidence |
|---|---|---|---|---|---|
| 1 | Fast matrix multiplication | new chip; A1 for KW | blocked on H100; works on B200 only for a new chip | one level fits INT8 at zero inputs; loses at deployed rank | `[draft]`, `[estimate]` |
| 2 | Low-rank shortcut | A0 | fails on every entry | n/a | `[measured]` |
| 3 | Approximation plus correction | A0 | fails | n/a | `[measured]` |
| 4 | Factors through the transcript | A0 | n/a | no gain | `[paper]` |
| 5 | Geometric range searching | A0 | worse than naive | not studied | `[draft]` |
| 6 | Lookup tables | A0 | closed on Hopper | closed on Hopper | `[paper]`, `[estimate]` |
| 7 | Easy tiles, seed grinding | A0, A1 | no method known | same | `[draft]` |
| 8 | Preprocessing revealed noise | A0 | open | open | `[code review]` |
| 9 | Inputs chosen by the prover | A1 | slack up to 8.1% for a new chip; adaptive $A$ open | zero inputs: at most 3.1% for a new chip, Strassen as in 1 | `[code review]`, `[estimate]` |
| 10 | Rotation variant | A0 | n/a | broken | private communication |

1. **Fast matrix multiplication** (Strassen and other bilinear schemes).
   - FP8: on H100 the accumulator truncates to 13 bits in groups of 32, and the truncation table has rank 108 of 127, so rewriting a group sum bilinearly costs about 100 products instead of 1: blocked. On B200 the accumulator keeps 25 bits, the group sums become exact, and Strassen works again, for hardware that can do the exact arithmetic. On existing hardware this loses (FP64 units are about 30 times slower than FP8 on H100), so only a new chip gains (labelled *new chip*, `README.md` decision of 2026-12-07).
   - KW: the argument TPoW makes for its own INT8 function (sums of 8-bit operands overflow, correcting costs more than it saves) does not hold for Pearl's V3. Inputs are range-checked to $[-64, 64]$ only and the noise lies in $[-63, 63]$, so with zero inputs a sum of two noised entries lies in $[-126, 126]$: one Strassen level never overflows INT8; a second overflows in 1.2% of entries, and with inputs uniform on $[-64, 64]$ one level overflows in 4.3%. Whether the level pays is a budget question: it saves $r/8$ tensor-core MACs per output entry per $r$-block, and the hashed transcript costs about 1.25 extra INT32 additions per entry per block on the CUDA cores. On H100 (tensor INT8 about 59 times CUDA INT32, units assumed to overlap) Strassen is 4% slower than honest at $r = 128$ and up to $8/7$ faster above $r \approx 150$. Pearl's rank penalty credits $128/r$ per MAC, so at $r = 256$ Strassen earns 0.57 of the honest rate at $r = 128$: no gain on mainnet. A verification scheme with large $r$ and no penalty would concede up to 12.5% unless it constrains inputs ([`pearl_v3_strassen_int8.py`](../../analysis/pearl_v3_strassen_int8.py)).
2. **Low-rank shortcut:** compute the three terms that involve the noise factors cheaply, drop the product of the two rounding errors.
   - FP8: measured on Pearl's own operand construction and H100 emulation (offline, commit `5bae0e8`; zero inputs at $k = 2^{10}$ and $2^{12}$, uniform int8 inputs at $k = 2^{10}$; $r = 32$). The rounding residual is 3% of the operand (RMS), and the dropped term is a median 6.5 to 7.7 units of the H100 window's resolution $2^{-13}|D|$ (90th percentile 41 to 53). The shortcut reproduces the device output on at most 1 of 4,096 to 16,384 entries. A stronger fact: even the exact real product $A'B'^\top$ reproduces the device output on at most 6 of 16,384 entries, because the H100 truncates each product to its group's window before summing. Any algorithm that computes the real-valued product, by whatever route, must still replay the per-product truncation ([`pearl_v4_lowrank.py`](../../analysis/pearl_v4_lowrank.py)).
   - KW: not applicable, integer arithmetic has no rounding term.
3. **Cheap approximation plus exact correction** of the few entries that land near a truncation boundary.
   - FP8: gains only if few entries need correcting. The shortcut misses on essentially every entry (attack 2), so the correction is the full product.
4. **Push the low-rank factors through the transcript** (multiply the small $r \times r$ partial sums by the factors).
   - KW: costs as much as the naive algorithm (Komargodski, Weinstein 2025, App. A).
5. **Geometric range searching** over the fixed noise vectors (each rounded entry is fixed by which slab a point lies in).
   - FP8: worse than naive at $r = 32$, $k \le 2^{16}$; wins only if $r$ stays fixed while $k \to \infty$.
   - KW: not studied.
6. **Lookup tables** on the small alphabet (Four-Russians method).
   - FP8 and KW: a lookup costs far more than the multiply-adds it replaces. Hopper reads 128 bytes per clock per SM from shared memory, i.e. 32 four-byte entries, against about 3,600 dense FP8 tensor-core MACs per clock per SM on random inputs (both measured on an H800 PCIe, [Luo et al. 2024](https://arxiv.org/abs/2402.13499), Tables "Throughput at different memory levels" and dense `wgmma`). One lookup therefore costs the time of about 110 MACs, and the measurement uses conflict-free access: random table indices add bank conflicts and only make the lookup slower. A table indexed by $t$ operand values replaces $t$ MACs and has $V^t$ entries per fixed operand, with $V \approx 250$ (FP8) or 128 (KW). Shared memory holds 228 KB per SM on H100 (hardware table in [TPoW's research notes](https://github.com/Lucid-Computing/autoresearch-challenge-tpow/blob/main/docs/RESEARCH.md)), so $t \le 2$, and a lookup replaces at most 2 MACs where it would need to replace about 110. Tables in L2 or HBM are slower still; the same argument killed the method for TPoW. Closed on Hopper GPUs; a new chip with a lookup datapath is not covered.
7. **Easy tiles and seed grinding:** compute only tiles that are cheap, or re-roll seeds until they are.
   - Both: no cheap way to recognise easy tiles is known. Matters only when the verifier rewards lottery tickets; checking random tiles of a full commitment removes it.
8. **Preprocessing of revealed noise** and the fixed operand, amortised over every product that uses the same seed.
   - Both: open, how much can be saved per product as a function of how many products share a seed. In Pearl today the noised $B$ is also public before $A$ is committed, which verifier-chosen seeds remove.
9. **Inputs chosen by the prover.**
   - FP8: the prover can place $A$ inside the known noise subspace; the input checks see per-entry statistics only and cannot detect this. No speedup from it is known. The checks also deliberately concede slack: at most 1/64 dead entries per side ($|X| \ge 8\delta$ times the row RMS, with $\delta = 1$ on H100 and $1/2$ on B200) and at most 1/20 skippable summands. Summands touching a dead entry or skippable make up at most 8.1%, an upper bound for a chip that can skip unstructured summands. A GPU gains nothing from it: a dead entry still carries noise up to 1/8 of its size, so its FP8 code stays random, and which summands the accumulator drops depends on the noise.
   - KW: no input checks at all: zero and structured inputs are accepted. The noise of $A$ is fixed by the commitment of $A$, so inputs cannot cancel it, and a noised entry is zero with probability at most 1/64, reached at zero input. A chip that skips zero operands therefore saves at most 3.1% of the MACs. Existing tensor cores skip only 2:4 structured zeros; a group of four noised operands has two zeros with probability $1.4 \cdot 10^{-3}$. Zero inputs also let one Strassen level run in INT8 (attack 1), which loses at the deployed rank ([`pearl_input_choice.py`](../../analysis/pearl_input_choice.py)).
10. **Rotation variant** of the KW scheme (their App. A).
    - KW: the original version is broken (unpublished note by Ondřej Kubů, confirmed by Omri Weinstein in private communication). An alternative version is not worked out. A related idea, a verifier-seeded rotation of the residual stream folded into the weights to scramble structure the prover hid in them, is Cankaya's defence for memory accounting ([Cankaya 2026](https://lucidcomputing.substack.com/p/forcing-memory-use-in-ai-inference)); whether it carries over to the noised product is open.

## 4. Work plan

Ordered by information gained per unit of effort.

1. **Emulate Pearl's FP8 product on CPU and test attacks 2 and 3 in Pearl's own setting.** Pearl's verifier replays the winning tile on CPU, so the repo already contains a bit-exact CPU emulator of the device product (`H100::matmul_fp8` and `B200::matmul_fp8` in `zk-pow/src/v4/api/utils.rs` at `5bae0e8`; 13 fractional bits below the anchor for H100, 25 for B200). No GPU is needed: build Pearl's noised operands and the device output with Pearl's own Rust code, run offline on our own copy, and compare the attack variants against it in exact integer arithmetic. Then, at $k = 2^{10}$ to $2^{12}$, measure the share of output entries that the low-rank shortcut gets wrong. CPU only. **Done 2026-12-09** for attacks 2 and 3 (results above; dump tool in [`analysis/pearl_v4_dump/`](../../analysis/pearl_v4_dump/), analysis in [`pearl_v4_lowrank.py`](../../analysis/pearl_v4_lowrank.py)). Clinton Visaya's experimental plan (draft, 30 Nov 2026) proposes the same test for BF16, the format of the SASH arena. The FP8 version tests Pearl's assumption; the BF16 version tests the arena.
2. **Price attacks 1, 6 and 9 at deployed parameters,** one script per number.
3. **Write the second open problem:** inputs chosen by the prover, and preprocessing of a revealed seed amortised over the products that share it, in the format of the first problem statement (section 1).
4. **A lower bound in a tensor-core model.** Suggested by Daniel Reuter (conversation, 17 Nov 2026). Almost all of a GPU's throughput comes from one instruction: a fixed-size matrix multiply-accumulate on 8-bit operands with a fixed accumulation rule. Every other path is at least about 16 times slower. So count those instructions: any algorithm that produces the required output must issue at least some number of them, plus slow work at a known rate. TPoW sketches such a bound for exact INT8: a bilinear scheme for $2 \times 2$ blocks with $\rho$ products saves at most a fraction $1 - \rho/8$, any saving needs sums of operands, those overflow 8 bits a quarter of the time, and correcting the overflow costs more than it saves. The task is to make this rigorous and extend it to the noised FP8 product, where the rank of the truncation table (attack 1) is the first ingredient. The bound holds only for the modelled chip; a custom chip or a new GPU generation needs its own argument. A second route: lower bounds for halfspace range searching, which hold where subtraction is forbidden. Whether a version survives the GPU's truncation is open.
5. **Propose the kernel competition to Lucid:** noised product against generic product on H100, scored as in TPoW. Their harness already exists, and it is the only route to layer 4.

**What the competition needs, and what it does not.** The competition does not wait for steps 2 to 4. A kernel competition with inputs and seeds set by the harness tests only faster ways to compute the product (attacks 1 to 6); attacks 7 to 9 act on the protocol, and no kernel reveals them, so they stay with step 3 whatever the competition finds. Evidence from sustained attack accumulates only while the competition runs, and the lower bound of step 4 may never arrive. What it does need:

- **The scheme.** FP8 (the format production inference uses, nothing proved) or KW (a trivial bound of $1/r$, the algorithm forced by hashing the transcript). The FP8 checker must replay the H100 accumulation bit for bit; KW needs exact integer products and the transcript hash.
- **A reference checker.** The emulator of step 1, cross-checked against Pearl's verifier.
- **A scoring rule.** Score = time of the bit-exact noised product divided by time of a generic FP8 product of the same shape (cuBLAS or CUTLASS baseline), on the same GPU. The honest overhead, of order $r/k$, is fixed in advance; an attack counts only if it beats the honest ratio by more than $\varepsilon$. Several values of $r$ and $k$ are posted, so that attacks that win only in some regime (attack 5) are tested where they can win. Posted shapes must be compute-bound: a single verification tile ($|I_A| = 4$, $|I_B| = 16$, $k = 2^{16}$) does about 3 MACs per byte read, far below the H100 roofline knee, and timing it would score memory layout, not arithmetic.
- **Seed reuse as a track parameter.** One track with a fresh seed per product, one with a seed reused over $N$ products. This turns the preprocessing question (attack 8) into a measurement.

Step 2 runs alongside: each priced attack class gives competitors a starting direction and the posted parameters a reason. The main cost is engineering. TPoW's harness scores a hash-like function, and adapting it to a bit-exact matrix product with a replayed accumulation rule is the bulk of the work.
