# Requirements

**Status: draft.** The yardstick every target review checks a scheme against. Adapted from the requirements TPoW sets for its own primitive ([TPoW `docs/RESEARCH.md` §2](https://github.com/Lucid-Computing/autoresearch-challenge-tpow/blob/main/docs/RESEARCH.md)), with requirements R10 to R13 added for useful work and for exhaustion schemes. A review cites a requirement by its number and says whether the target meets it, misses it, or leaves it open.

## The quantity at stake

A verifier accepts a window when the certified work reaches a threshold. If an honest prover sustains throughput $T_{\mathrm{honest}}$ on the certified work and an adversary reaches the same certificate at throughput $T_{\mathrm{best}}$, the adversary keeps the fraction

$$\mathrm{slack} = 1 - \frac{T_{\mathrm{honest}}}{T_{\mathrm{best}}}$$

of the chip for undeclared work, on top of whatever the threshold leaves uncertified. Every requirement below exists because breaking it raises `slack` or the uncertified share. A review states both, with units and conditions.

## Requirements

| # | Requirement | Why | Breaks look like |
|---|---|---|---|
| R1 | Occupy the resource that training needs. | A check on a resource training does not need leaves training free to run beside it. | a hash on CUDA cores that leaves the tensor cores idle |
| R2 | A bit-exact check, or a stated tolerance with a bound on what it lets through. | A tolerance is room to compute something cheaper and still pass. | floating-point checks that accept approximate products |
| R3 | No shortcut on the certified work. | Every shortcut becomes covert capacity. | structure in the noise, layer collapse, preprocessing of fixed operands, exploiting the accumulator's rounding |
| R4 | Cheap, sound verification. | The verifier must check outputs at a small fraction of prover cost, with a known escape probability. | too few audited units; lottery variance larger than the slack being measured |
| R5 | Unpredictable challenges. | Anything known before the prover commits can be precomputed or ground. | seeds derived from data the prover controls; re-rolled commitments |
| R6 | A known hardware ceiling per chip, for sustained operation. | The threshold is a fraction of the ceiling; an unknown ceiling hides slack. | burst scores used as sustained thresholds; no public best kernel |
| R7 | No free parameters chosen by the prover. | A free knob can trade work for advantage. | Pearl's noise rank before its soft fork; prover-chosen tile division or shapes |
| R8 | A specification precise enough for independent implementations. | The verifier recomputes bit for bit, so the device's arithmetic is part of the spec. | device product defined only by "what the GPU returns" |
| R9 | A design rule that carries across GPU generations. | Formats and accumulator widths change; a shortcut closed on one chip can open on the next. | Hopper's 13-bit accumulator vs Blackwell's 25 |
| R10 | Binding to the declared workload. | Useful work is only useful if the certified matrices are the declared model on the declared requests. | miners multiplying synthetic matrices instead of serving (Pearl's usefulness gap) |
| R11 | The claim holds for every input the policy admits. | In verified inference the prover chooses one operand. | hardness stated only for zero inputs; heuristic input checks |
| R12 | Binding to the chip. | Work outsourced to other hardware frees the inspected chip. | the same certificate produced on cheaper or extra GPUs |
| R13 | Coverage of every resource training needs, or a stated companion mechanism. | A compute filler leaves memory free; a memory filler leaves compute free. | parked weights resuming between filler windows |

R12 and R13 are shared by every mechanism. A review lists them as assumptions of the target, not as its weaknesses, unless the target claims to meet them.
