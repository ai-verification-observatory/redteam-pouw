# Pearl cuPOW

- Source: [pearl-research-labs/pearl](https://github.com/pearl-research-labs/pearl) (ISC), README read 2026-11-30; protocol paper: Komargodski and Weinstein, [Proofs of Useful Work from Arbitrary Matrix Multiplication](https://arxiv.org/abs/2504.09971)
- Owner: Pearl Research Labs
- Status: modelled; [security review, pass 0](REVIEW.md); [hardness assumption: research plan](assumption.md)
- Related work: Clinton Visaya's experimental plan for a BF16 variant in the SASH arena (draft, 30 Nov 2026), summarised in [REVIEW.md §7](REVIEW.md#7-experiments-in-the-sash-arena-clinton-visayas-plan)

**Pearl is a live blockchain.** Nothing here touches its network, its nodes or its miners. Every experiment runs on our own copy of the code, offline.

## Claim

Mining is a by-product of arbitrary matrix multiplication: the work a GPU does for an AI workload also counts as proof of work. For verification, the question is whether a proof of this kind can show that a declared workload, and not other work, filled the GPU.

## Mechanism

Per the README: a vLLM miner (Python and CUDA) produces the work, and a zero-knowledge proof of work circuit and verifier (Plonky2 and STARKy, in `zk-pow/`) checks it.

## Threat model

To write. The protocol's own adversary is a miner trying to win blocks cheaply. Ours is a prover trying to fill the GPU with undeclared work while looking busy with declared work. The two differ, and the gap is the first thing to state.

## Gaps already known

- A study of the live network found mining dominated by pure matrix multiplication with no AI workload: [Basu, The Usefulness Gap in Proof-of-Useful-Work](https://arxiv.org/abs/2606.04819). The proof shows work was done, not that it was useful or where the matrices came from.
- Pearl uses quantised layers; the SASH arena requires bit-exact bf16 inference. The arena maintainers said adapting the arena is welcome and quantised layers may be the more realistic setting anyway.

## Bounds

None yet. Findings F1 to F11 are in [REVIEW.md](REVIEW.md).

## Attacks

| Attack | Level | Cost | Gain | Status |
|---|---|---|---|---|
| | | | | |

## Questions

- Does the proof bind to the inference that was served, or only to some matrices of the right shape?
- Overhead against stock serving, slack against the GPU's peak throughput, and the verifier's cost, measured in the arena.
- What is left of the claim once the inputs are chosen by the prover?
