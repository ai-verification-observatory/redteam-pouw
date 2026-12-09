# Pearl cuPOW security review (pass 0: theory)

**Date:** 2026-12-03
**Scope:** the code at [`pearl-research-labs/pearl@5bae0e8`](https://github.com/pearl-research-labs/pearl/tree/5bae0e849b0c7babe9ee69f3542a296406e02406) (master, 2026-12-03) and the [Pearl whitepaper](https://pearlresearch.ai/Pearl_Whitepaper.pdf), read as a candidate mechanism for compute verification, not as a blockchain. The repository holds two schemes (§4): **V3**, the INT7 scheme running on mainnet, and **V4**, the FP8 scheme of the whitepaper, live on testnet since 2026-11-17 and not scheduled on mainnet. The main target is V4, since it is the one that runs on production FP8 kernels; V3 is covered where it differs. Nothing here touches Pearl's network, nodes or miners.
**Status:** draft. No finding is confirmed on hardware. Findings labelled `[draft]` come from unreviewed analysis and do not count until a maintainer has checked them.
**Format:** follows the [TPoW-v1 security review](https://github.com/Lucid-Computing/autoresearch-challenge-tpow/blob/main/docs/SECURITY-REVIEW.md); requirements R1 to R13 are defined in [`threat-models/requirements.md`](../../threat-models/requirements.md).

This review asks two questions:

1. **Is the work sound?** Can a prover produce the certified product, or winning tickets, with meaningfully less work than the honest noised product on the same chip?
2. **Is the accounting sound?** Does the certified work bound what the chip did, and does it bind to the declared inference?

Evidence labels: `[paper]` whitepaper or published paper; `[code review]` read from the source at the commit above, nothing run; `[confirmed]` reproduced by a script in [`analysis/`](../../analysis); `[estimate]` our arithmetic or cost model; `[draft]` unreviewed analysis, to be checked.

## 0. Executive summary

No shortcut on the noised product is known, and this pass finds none. For V4 the work question reduces to Pearl's Assumption 1, which is informal, covers only zero inputs, and has had no published cryptanalysis. The weak points sit next to it: tile selection under the lottery, preprocessing of the public noise, inputs chosen by the prover under a heuristic policy, and the verifying device, which the prover picks itself (H100 or B200) and with it the accumulator width and the noise-to-signal ratio. V3 hashes block partial sums, as Komargodski and Weinstein do, and has no input policy at all.

For compute verification the accounting question matters more than the work question. Pearl's proof shows that matrices of the right shape were multiplied, not that they were the declared model on served requests (R10). In lottery mode, ticket counts leave about $z_\alpha/\sqrt{\mu}$ of the work unaccounted, 3.1% at $10^4$ tickets per window (R4). Both gaps close only with protocol changes: a full commitment with random tile audits, and a binding to a proof of inference.

| ID | Severity | Req. | Title | Evidence | Status |
|---|---|---|---|---|---|
| F1 | High | R10 | The proof does not bind the multiplied matrices to the declared model or requests | `[paper]` | Open; needs PoUW + ZK composition |
| F2 | High | R11 | Assumption 1 covers $A = B = 0$ only; V4 admits prover-chosen inputs through a heuristic policy, V3 through a range check alone | `[paper]`, `[code review]`, `[draft]` | Open |
| F3 | Medium | R4 | Lottery accounting leaves $\approx z_\alpha/\sqrt{\mu}$ of the work unaccounted | `[confirmed]` | Open; full commitment with audits closes it |
| F4 | Medium | R3 | "On average over tiles" does not control a miner who computes only easy tiles | `[draft]` | Open in lottery mode; closed by full commitment |
| F5 | Medium | R3, R5 | The B-side noise and $\tilde B$ are public before $A$ is committed and reused for up to 4 blocks; Assumption 1 allows no preprocessing and no adaptive $A$ | `[code review]`, `[draft]` | Open |
| F6 | Low (new chip), none (existing hardware) | R9 | On a 25-bit accumulator (B200) bit-exactness no longer blocks fast matrix multiplication | `[draft]` | Open |
| F11 | Medium | R7, R9 | The prover picks the device semantics (H100 or B200) per proof, and with it $W$ and the noise-to-signal ratio | `[code review]` | Open; gives any prover $\delta = 1/2$ instead of 1 |
| F7 | Low (new chip) | R3 | The input policy concedes up to about 8% to a sparsity-exploiting ASIC | `[code review]`, `[draft]` | Open |
| F8 | Info | R3 | The three-term low-rank decomposition is not bit-exact in FP8 or BF16 | FP8: `[measured]`; BF16: `[estimate]` | FP8 confirmed by E2 on Pearl's H100 emulation (§5.3); BF16 open |
| F9 | Info | R7 | V3: prover-chosen noise rank was exploited and penalised by soft fork; V4 fixes $r = 32$ | `[code review]` | Fixed upstream; rationale undocumented |
| F10 | Info | R8 | No device-product specification for BF16, the arena's format | `[paper]` | Open; experiment E1 (§7) |

Severities are provisional and rate impact on compute verification, not on Pearl as a blockchain. A severity marked *new chip* applies only to an adversary who builds one (§1). R12 (chip binding) and R13 (memory left free) are shared assumptions, listed in §3.

## 1. Scope, assets and threat model

**Asset.** The certified work of one chip over one window, and the claim that it was the declared inference. Any gap between certified and actual work is capacity for undeclared work, such as covert training.

**Two verification modes.** They have different threat models and the review keeps them apart.

| Mode | What the verifier sees | Where it comes from |
|---|---|---|
| **L (lottery)** | winning tickets only; tiles whose hash falls below a target | Pearl as deployed |
| **C (full commitment)** | a commitment to every output tile, then $k$ tiles recomputed at random | the use proposed for compute verification (Kubů 2026) |

**Our adversary differs from Pearl's.** Pearl's adversary is a miner who wants tickets cheaply. Ours is a prover who wants the chip to look busy with declared inference while it does other work. A miner gains nothing from serving real requests; our prover is required to. The difference matters most for F1 and F2.

**Adversary levels** ([`adversary-levels.md`](../../threat-models/adversary-levels.md)):

- **A0:** chooses its own kernels, tile order and memory layout; precomputes anything that depends only on public data (the noise factors fixed by the commitment of $B$, F5).
- **A1:** chooses model weights and inputs within the policy (F2), grinds commitments to re-roll seeds (F5), rents other hardware (R12).
- **A2:** adds or hides devices and modifies firmware. A device with other arithmetic must already exist (an FPGA, FP64 units).
- **New chip:** not part of any level ([README decision 2026-12-07](../../README.md#decisions)). F6 and F7 need one and are labelled so.

Verifier placement: **V-remote** in both modes. The verifier needs only tickets or opened tiles and the public seeds.

**Out of scope:** Pearl's consensus, wallet and network code; the vLLM integration as software; physical attacks on the chip.

## 2. Methodology

Pass 0 is theory only. Sources read: the whitepaper (Sec. 1-2, 5, App. C), Komargodski and Weinstein ([arXiv:2504.09971](https://arxiv.org/abs/2504.09971)), Basu ([arXiv:2606.04819](https://arxiv.org/abs/2606.04819)), Hawkeye ([arXiv:2603.20421](https://arxiv.org/abs/2603.20421)), the code at the commit above (read by a delegated agent, key claims spot-checked), the open problem statement on Assumption 1 (Kubů, submitted to the Iliad batch 2 for Anthropic, 18 Nov 2026) and Clinton Visaya's experimental plan for the SASH arena (draft, 30 Nov 2026; §7). Scripts in [`analysis/`](../../analysis) use the Python standard library and are rerun with `python -I analysis/<name>.py`.

## 3. Requirements check

| # | Requirement | Pearl | Note |
|---|---|---|---|
| R1 | Occupy the resource training needs | meets | the work is tensor-core GEMMs |
| R2 | Bit-exact check | meets on whitelisted devices | depends on the device's accumulation rule (R8, F6) |
| R3 | No shortcut | open | Assumption 1, F4 to F8 |
| R4 | Cheap, sound verification | partial | cheap: one tile per ticket; sound only up to lottery variance in mode L (F3) |
| R5 | Unpredictable challenges | partial | the B-side noise is public before $A$ is committed (F5) |
| R6 | Known hardware ceiling | missing | no public best-kernel benchmark; Pearl reports overhead, not the gap to peak |
| R7 | No prover-chosen parameters | missing | V4 fixes $r = 32$, but the prover chooses $k$, tile shape $h \times w$, tile offsets, Merkle chunk size and the device (F11); V3 also the rank (F9) |
| R8 | Spec for independent implementations | partial | FP8 device product specified (whitepaper App. C.2); BF16 not (F10) |
| R9 | Portable across generations | missing | security depends on accumulator width (F6) |
| R10 | Binding to declared workload | missing | F1 |
| R11 | Holds for all admitted inputs | missing | F2 |
| R12 | Chip binding | assumed | shared with every mechanism |
| R13 | Coverage of other resources | assumed | leaves HBM capacity free; needs a memory exhaustion companion |

## 4. The mechanism

`[code review]` at `5bae0e8`; paths are relative to the repository root. The required certificate version is chosen by block height (`node/chaincfg/params.go:344-357`).

| | V3 (mainnet) | V4 (testnet, whitepaper) |
|---|---|---|
| Active | since height 99000 (salted-seed fork) | testnet from height 67415 (2026-11-17); mainnet `Fp8ForkHeight` unset (`params.go:388-392, 608-611`) |
| Operands | INT7 entries in $[-64, 64]$, noise in $[-63, 63]$, exact int32 accumulation (`zk-pow/src/v2/api/verify.rs:117-121`) | int8 values with a BF16 scale per 8-element block, noised and quantized to FP8 E4M3 (`v4/api/prequant.rs`, `v4/api/verify.rs:13-55`) |
| Bit-exactness | trivial: integer arithmetic, hardware-agnostic | the verifier replays the FP8 MMA of the committed device: groups of 32, window $W = 13$ (H100) or $25$ (B200) (`v4/api/utils.rs`, `public_params.rs:180-187`) |
| Noise | $E_A = E_{AL} E_{AR}$, $E_{AL}$ uniform in $[-32, 31]$ of rank $r$, $E_{AR}$ sparse with columns $e_p - e_q$; all A-side noise from `a_seed`, no $\alpha, \beta$ (`v2/circuit/pearl_noise.rs`) | $\tilde X_t = Q(\alpha_t X_t + \beta_t e^X_t (F^X)^\top)$, lines from keyed BLAKE3, normalised to norm 256, rounded to E4M3 (`v4/api/noise.rs`) |
| Rank | prover-chosen power of two in $[32, 1024]$, $r \ge 128$ and penalised by $r/128$ since height 96251 (`v2/api/sanity_checks.rs:166-200`) | exactly 32 (`public_params.rs:239`) |
| Seeds | `b_seed` from the commitment of $B$; `a_seed` from `b_seed` and the commitment of $A$; dimensions bound in since the salted-seed fork | $F^A$, $E^B$, $F^B$ from `seedB`; $E^A$ from `seedA`; `keyB` from an ancestor header up to $D = 4$ blocks back (`v4/api/transcript.rs`, `public_params.rs:54`) |
| Ticket | per $r$-block of $k$, the running accumulators of the $h \times w$ tile are XOR-folded into the hash state: **block partial sums are hashed** (`v2/mine.rs:89-107`) | the **final** FP32 tile is XOR-folded and hashed (`v4/api/jackpot_policy.rs:117-140`) |
| Difficulty | target scaled by $h w k$ (with the rank penalty) | target scaled by $h w k$ |
| Input policy | none beyond the range check | liveness ($\tau_{\mathrm{idle}} = 8$, $\varepsilon_{\mathrm{idle}} = 1/64$), noise floor, at most $\lfloor k h w / 20 \rfloor$ unpredictable summands, row noise coverage $\ge 1/25$; tamed-products check removed (`v4/api/jackpot_policy.rs`, `v4/circuit/unpredictability.rs:618`) |
| Prover chooses | $k$, $m$, $n$, $r$, tile shape ($32 \le hw \le 256$) and offsets, $A$, $B$ | $k$, tile shape ($256 \le hw \le 2048$) and offsets, Merkle chunk size, **device** (`v4/api/layout.rs:13-49`, `public_params.rs:153-243`), $A$, $B$ |
| ZK proof | STARK + recursive Plonky2: openings of the tile's rows and columns under the commitments, range checks, public noise, jackpot hash | multi-STARK (BLAKE3, quantization, scale, device matmul, lookups) with a two-stage wrap |

**Differences from the whitepaper** in V4: the state window is $D = 4$, not 3; the noise-to-signal ratio $\delta$ is 1 on H100 and 1/2 on B200, not 1/2 for both; the unpredictable-summand budget is 1/20, not 1/16; the tamed-products check is gone; a noise-coverage check is new.

**What binds the matrices.** In both versions, only the block header and the miner's own commitments. Nothing binds them to a model, weights or an inference request (F1). The reward per ticket scales with $h w k$, so a miner can compute only the hashed tiles and skip the rest of the product.

**Forks without a stated rationale.** The rank penalty (height 96251), the dense-only rule that rejects MoE proofs on V3 (height 91630) and the salted-seed fork (height 99000) carry no documented reason in the repository. The salted-seed fork binds the matrix dimensions into the seed; a plausible reading is that one commitment could previously be reused under several readings of $m$ and $n$.

## 5. Function cryptanalysis

### 5.1 What a shortcut would have to do

Per tile the prover must output the device product of the noised operands, bit for bit. A shortcut must do at least one of four things: compute the device product of generic FP8 operands faster than the tensor cores (§5.2); use the low-rank structure of the noise (§5.3); compute fewer tiles than it is credited for (§5.4); or reuse work across tiles, commitments or windows (§5.5). Inputs chosen by the prover open a fifth route (§5.6).

### 5.2 Cheaper device product: the accumulator width (F6)

`[draft]`, from the analysis in [`pearl_holes`](#sources-for-this-review). On Hopper ($W = 13$) the accumulator dominates after a few groups, and 19% to 44% of products are truncated at noise scale. The truncation table on positive E4M3 codes has numerical rank 108 of 127, so a bilinear rewriting of a group sum costs about 100 products instead of one. Bit-exactness protects the naive algorithm.

On Blackwell ($W = 25$) only 0.01% to 0.06% of products are truncated. On every other group the update is $c \leftarrow \mathrm{Trunc}(c + P_g)$ with the exact block sum $P_g$ over 32 indices. The device output is then a function of the block transcript, and any exact $m \times 32 \times n$ algorithm applies, for instance five levels of Strassen on $32 \times 32 \times 32$ blocks ($7^5$ against $8^5$ multiplications). The operands need about 23-bit exact arithmetic after five levels, which FP8 tensor cores do not provide.

**Who can use it** `[estimate]`. Existing hardware loses. FP64 tensor cores do the exact arithmetic (46-bit products plus 5 bits of block sum fit the 53-bit significand) but run about 30 times slower than FP8 on H100 (datasheet, dense: 67 against 1979 TFLOPS), against a Strassen gain of $(8/7)^5 \approx 1.95$. What remains is a new chip that reproduces Blackwell semantics. Even there the gain holds only in multiplications: Strassen replaces 4-bit by 4-bit significand multipliers with about 23-bit ones, and multiplier area grows roughly with the square of the width, so in area and energy the chip loses. F6 therefore needs both a new chip and a cost model that counts multiplications rather than area or energy.

**Consequence.** Whether bit-exactness forces the naive algorithm depends on $W$, a property of the verifier's whitelist, not of the noise. R9 fails as an argument: a scheme sound on Hopper is not sound by the same argument on Blackwell, even though no existing hardware exploits the gap.

**The prover picks the device (F11)** `[code review]`. In V4 the device is a byte of the prover's public parameters, checked only against the whitelist {H100, B200} (`public_params.rs:149-231`). Nothing ties it to the hardware that ran the work. A prover on any hardware may declare B200, and gets the smaller noise-to-signal ratio $\delta = 1/2$ (against 1 on H100) as well as the 25-bit window above. For compute verification the device must be fixed by the verifier from the inventory, not chosen per proof, and the review must hold on the weakest whitelisted device.

V3 is not affected on existing hardware: integer accumulation is exact on every device, and hashing the block partial sums every $r$ steps forces all $k/r$ accumulation steps, as in Komargodski and Weinstein. The hash does not force the naive product inside each $m \times 32 \times n$ block; Strassen there needs wider exact integers than INT8 (sums of 8-bit operands overflow), so it too needs a new chip.

### 5.3 Using the low-rank noise (F8)

With $Q(N) = N + R$,

$$Q(N_A)\,Q(N_B)^\top = N_A N_B^\top + N_A R_B^\top + R_A N_B^\top + R_A R_B^\top.$$

The first three terms cost a fraction of order $2r/k + r/m + r/n$ of the naive product through the rank-$r$ factors, about 6% at $k = 1024$. Everything turns on $R_A R_B^\top$, the product of two full-rank rounding-error matrices.

**The three-term shortcut is not bit-exact** (FP8 `[measured]`, BF16 `[estimate]`). Measured on Pearl's H100 emulation, the shortcut reproduces at most 1 of 4,096 to 16,384 output entries, and even the exact real product at most 6 of 16,384: the H100 truncates each product to its group's window before summing ([`pearl_v4_lowrank.py`](../../analysis/pearl_v4_lowrank.py); details in `assumption.md`, attack 2). The estimate follows. Let $u$ be the RMS relative rounding error of the input format at noise scale. The entries of $R_A R_B^\top$ are then about $u^2$ times the entries of the product. A shortcut that drops the fourth term reproduces the device output only on entries where an error of that size does not cross a truncation boundary of resolution $2^{-W}$ relative.

| Format | $u$ at RMS 58 | $u^2$ | Output resolution | Gap in output ulps |
|---|---|---|---|---|
| FP8 E4M3, Hopper accumulator | $(4/\sqrt{12})/58 \approx 2.0 \cdot 10^{-2}$ | $3.9 \cdot 10^{-4}$ | $2^{-13} \approx 1.2 \cdot 10^{-4}$ | about 3 |
| BF16, FP32 output | $1.66 \cdot 10^{-3}$ (measured, Visaya) | $2.7 \cdot 10^{-6}$ (measured) | $2^{-23} \approx 1.2 \cdot 10^{-7}$ | about 20 |

In both formats the dropped term moves nearly every entry by several output ulps, so the shortcut fails on nearly every tile. A refinement, approximating cheaply and recomputing only entries close to a boundary, needs to recompute almost all entries and gains nothing. The estimate assumes the BF16 accumulator keeps at least FP32 resolution; if the device truncates harder, the gap shrinks with it. Experiment E2 (§7) checks this.

**Range searching** `[draft]`. Each entry $Q(\lambda\langle e, f_u\rangle)$ takes a value $v$ exactly when $f_u$ lies in a slab orthogonal to $e$, so a row of $Q(N_A)Y$ is a sum of about 250 slab range sums over the fixed points $\{f_u\}$. Partition trees answer one query with $O(k^{1-1/r})$ stored sums. For fixed $r$ and $k \to \infty$ this beats the naive cost, so any asymptotic version of Assumption 1 must let $r$ grow with $k$. At $r = 32$, $k \le 2^{16}$ it is worse than naive. Whether another use of the low-rank structure saves a constant fraction at these sizes is open; this is the open problem statement's question.

### 5.4 Skipping work: which tiles get computed (F4)

`[draft]`. Assumption 1 says the noised product is "on average" not easier. In mode L the miner decides which tiles to compute. If a recogniser of cost $d$ per tile flags a set of density $p$ computable at cost $\gamma T$, computing only flagged tiles gives a speedup of $1/(\gamma + d/(pT))$, which tends to $1/\gamma$. Average hardness $1 - \varepsilon$ only forces $p(1 - \gamma) \le \varepsilon$, which allows $p = \varepsilon$, $\gamma = 0$. A tile is determined by at least 16 rows of $E^A$ plus public data, so recognisers are cheap. The protocol needs hardness on every efficiently recognisable set of non-negligible density. No easy set is known.

In mode C the prover must commit to every tile before the audit, so selection buys nothing: an easy set of density $p$ saves at most a fraction $p(1-\gamma) \le \varepsilon$.

### 5.5 Reuse and preprocessing (F5)

`[code review]` for the facts, `[draft]` for the gap. In V4, $F^A$, $E^B$, $F^B$ and so all of $\tilde B$ are fixed by `seedB`, public, and reused across every commitment of $A$ while the ancestor header stays in the window of $D = 4$ blocks. $A$ is chosen after they are known. In V3 all A-side noise comes from `a_seed`, but the noised $B$ is likewise known before $A$ is committed. Assumption 1 draws fresh subspaces per instance and says nothing about preprocessing; Komargodski and Weinstein's Conjecture A.1 allows $O(n^3)$ preprocessing explicitly. The relevant problem is: after arbitrary preprocessing of $(F^A, \tilde B)$, evaluate rows of the device product on fresh $e \in \mathrm{FP8}^r$ for adversarial $a$.

### 5.6 Inputs chosen by the prover (F2, F7)

Assumption 1 is stated for $A = B = 0$. In verified inference the prover chooses $A$ (activations) and, in Pearl, $B$ as well. In V4, security against planted structure rests on the jackpot policy (§4) with heuristic constants; the code has already dropped one of the whitepaper's checks (tamed products) and changed two constants. V3 has no policy: zero or structured inputs pass, and security rests on hashing the block partial sums. Two consequences for V4:

- **Adaptive $A$** `[draft]`. Since $U_A = \mathrm{col}(F^A)$ is known before $A$ is committed, the prover may take $A_t = \lambda_t e'_t (F^A)^\top$. The pre-quantization operand is then again exactly rank $r$, with a known component of twice the scale of the random one. The policy checks per-entry statistics and nothing relative to $U_A$, so it cannot see this. No speedup is known from it, but Assumption 1 does not cover it.
- **Conceded slack** `[draft]`. The policy allows up to 1/64 near-predictable entries and 1/20 skippable summands on purpose (whitepaper: 1/16). A device that exploits unstructured sparsity may gain up to about $1 - (63/64)^2 + 1/20 \approx 8.1\%$, counting dead entries on both sides ([`pearl_input_choice.py`](../../analysis/pearl_input_choice.py)). That gain needs a new chip, not a GPU; for mining it is of the order of the margins Basu reports.

## 6. Accounting soundness

### 6.1 Usefulness and binding (F1)

`[paper]`. Basu measured mining on the live network dominated by matrix products with no AI workload: miners could choose inputs and dropped real serving for higher hash rate. The proof shows that some matrices were multiplied, not where they came from. For compute verification the certified work must be the declared model on the declared requests, so a PoUW ticket must bind to a proof of inference: the committed weights and the activations of a served request. How tickets compose with a ZK proof of inference is open ([knowledge base: PoUW + ZK composition](https://github.com/ai-verification-observatory/knowledge-base/blob/main/problems/pouw-zk-composition.md)); in sumcheck-based provers the block partial sums are never materialised, in circuit-based provers they may already be in the witness `[draft]`.

### 6.2 Lottery variance against full commitment (F3)

Reproduced by `python -I analysis/pouw_audit_and_lottery.py` ([`pouw_audit_and_lottery.out`](../../analysis/pouw_audit_and_lottery.out)) `[confirmed]`.

**Mode L.** With $\mu$ expected tickets per window and an honest false-reject rate $\alpha = 10^{-3}$, a prover that diverts a fraction $f$ of its tile work passes half the time when:

| $\mu$ tickets | Threshold | $f$ at 50% escape | $f$ at 1% escape |
|---:|---:|---:|---:|
| $10^2$ | 71 | 29.3% | 47.1% |
| $10^3$ | 904 | 9.6% | 16.5% |
| $10^4$ | 9,692 | 3.1% | 5.4% |
| $10^5$ | 99,024 | 0.98% | 1.7% |
| $10^6$ | 996,911 | 0.31% | 0.54% |

The hidden fraction falls as $z_\alpha/\sqrt{\mu}$. Holding it below 1% needs about $10^5$ tickets per window, and the verifier recomputes one tile per ticket.

**Mode C.** With $n = 2^{20}$ committed tiles and $k$ uniform audits, faking a fraction $f$ escapes with probability at most $(1-f)^k$. Escape probability $10^{-6}$ needs $k = 1{,}374$ audits at $f = 1\%$ and $k = 13{,}713$ at $f = 0.1\%$. For the same verifier cost, mode C bounds the hidden fraction about an order of magnitude more tightly, and it removes tile selection (F4).

## 7. Experiments in the SASH arena (Clinton Visaya's plan)

Clinton's plan (draft, 30 Nov 2026) studies a BF16 variant of Assumption 1, since the [SASH arena](../sash-verification-arena/README.md) requires bit-exact bf16 inference. Its experiments map onto this review:

| Exp. | What it measures | Finding | Comment |
|---|---|---|---|
| E1 | the BF16 device product on the arena's GPU | F10 | prerequisite for any bit-exact tile check; start from Hawkeye, measure if it does not cover BF16 |
| E2 | whether the three cheap terms reproduce the device product | F8 | the estimate in §5.3 predicts failure on nearly every entry, by about 20 output ulps; the plan's comparison against a 13-bit truncation uses the FP8 rule, and E1 fixes the right one. A CPU run at $k = 2^{10}$ settles the FP8 case: Pearl's verifier already emulates the H100 and B200 products bit for bit (`zk-pow/src/v4/api/utils.rs`), see `assumption.md` §4 step 1 |
| E3 | the decomposition under memory exhaustion | new | worth running only if E2 finds a bit-exact route; otherwise there is nothing to save memory on |
| E4 | committing to factors instead of tiles under link exhaustion | F1 | a commitment to factors is not a commitment to the computed product, so audits on it check the prover's arithmetic, not the device's work |
| E5 | the FP8 path | F6, F8 | the setting of Pearl's own assumption |

The plan's numpy prototype gives the BF16 figures used in §5.3: RMS of $R_A$ is $9.64 \cdot 10^{-2}$ at RMS 58, and the three-term residual is $2.7 \cdot 10^{-6}$ relative ($k = 2^{10}$, $m = n = 64$, $r = 32$).

## 8. Limitations and open problems

1. **Assumption 1 has no quantified statement.** The research plan for it is in [assumption.md](assumption.md). A version that closes F4, F5 and F2 must fix the device (its $W$), allow preprocessing of all public noise, quantify over every input the policy admits and every recognisable set of tiles of non-negligible density, and bound $\varepsilon$ below by the slack the policy concedes. ([knowledge base: floating-point PoUW soundness](https://github.com/ai-verification-observatory/knowledge-base/blob/main/problems/pouw-floating-point-soundness.md), [concrete hardness](https://github.com/ai-verification-observatory/knowledge-base/blob/main/problems/pouw-concrete-hardness.md).)
2. **Binding to inference** (F1) is a protocol question, not a hardness question, and is the gap that decides whether PoUW gives evidence of declared inference at all.
3. **No hardware ceiling** (R6). Without a public best kernel per chip, the threshold has nothing to be a fraction of. TPoW's leaderboard is the model.
4. **Attention and memory-bound work** are not covered: only GEMMs with a committed operand carry noise.
5. **Shared gaps:** chip binding (R12) and HBM left free (R13).

## 9. Reproduction

```
python -I analysis/pouw_audit_and_lottery.py   # §6.2, about 30 s
```

## Sources for this review

| Source | Used for |
|---|---|
| [Pearl whitepaper](https://pearlresearch.ai/Pearl_Whitepaper.pdf) | mechanism, Assumption 1, jackpot policy, device product |
| [`pearl-research-labs/pearl@5bae0e8`](https://github.com/pearl-research-labs/pearl/tree/5bae0e849b0c7babe9ee69f3542a296406e02406) | the mechanism as implemented |
| Komargodski, Weinstein, [arXiv:2504.09971](https://arxiv.org/abs/2504.09971) | finite-field PoUW, Conjecture A.1 |
| Basu, [arXiv:2606.04819](https://arxiv.org/abs/2606.04819) | usefulness gap on the live network |
| Badash et al., Hawkeye, [arXiv:2603.20421](https://arxiv.org/abs/2603.20421) | bit-exact tensor-core semantics |
| Kubů, [Proof of useful work for verifying AI treaties](https://ondrejkubu.github.io/writing/pouw-verification.html) | mode C, required coverage of capacity |
| Kubů, open problem on Assumption 1 (Iliad batch 2, Nov 2026); copy in [`poc-proof-useful-work`](https://github.com/ai-verification-observatory/poc-proof-useful-work/blob/main/docs/pearl-quantized-noise.tex) | settings (a) to (c), range searching |
| `pearl_holes` (unreviewed notes, Sep 2026, not in this repository) | F4, F5, F6, F7 |
| Visaya, experimental plan for the SASH arena (draft, 30 Nov 2026) | §7 |
| [TPoW-v1 security review](https://github.com/Lucid-Computing/autoresearch-challenge-tpow/blob/main/docs/SECURITY-REVIEW.md), [research notes](https://github.com/Lucid-Computing/autoresearch-challenge-tpow/blob/main/docs/RESEARCH.md) | format, requirements |
