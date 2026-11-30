# SASH VerificationArena: memory and link exhaustion

- Source: [sg-ai-safety-hub/verification-arena](https://github.com/sg-ai-safety-hub/verification-arena) (Apache-2.0), README read 2026-11-30; [blog post on memory exhaustion](https://www.aisafety.sg/blog/exploring-memory-exhaustion-as-a-verification-approach)
- Owner: Singapore AI Safety Hub (SASH); the maintainers welcome adaptations of the arena
- Status: not started

## Claim

On one GPU, a workload that passes the verifier while matching baseline inference bit-exactly leaves too little free memory and inbound bandwidth to train usefully: training under the verifier runs far slower than without it. The arena's red team is A0 with a V-local verifier it may not touch.

## Mechanism

As the README describes it (its own note: the README is human written, the code AI-generated and unverified):

- Environment: Qwen2.5-32B on one H200. Inference is vLLM in deterministic mode. Training workloads: pretraining, and RL with LoRA.
- **Memory exhaustion** covers weights, KV cache and filler for unused space. Verification is by recomputation; zero-knowledge proofs are not implemented.
- **Link exhaustion** streams random data from the verifier through the inbound PCIe link into a small GPU buffer, checked with the same memory challenge.
- No compute exhaustion, so no assumption about compute throughput.

## Reported results

From the README, measured on rented cloud GPUs (they note run-to-run variation):

| Quantity | Value |
|---|---|
| Verified HBM | 99% (1.9 GB unverified, including activations and CUDA runtime) |
| Verified usable inbound PCIe bandwidth | 98% (1 GB/s unverified) |
| Pretraining slowdown under the verifier | 36x (weight shard in unverified HBM, activations over the unverified link) |
| RL with LoRA slowdown | 100x (adapters and KV cache in unverified memory, small batch) |

## Threat model

- Prover controls: all code on host and GPU, host CPU and memory, the choice of inference weights (for example all zeros), sharding of the training job.
- Verifier controls: the challenges, the random stream, the response deadline. Assumed unmodified.
- Assumptions to state precisely: the encoding cannot be recomputed from a smaller state fast enough; the deadline leaves no room to fetch from host memory; the link cannot carry more than its measured capacity; the inventory is one GPU and one link.

## Gaps the owners already list

From the README's future work: no rigorous security analysis beyond experiments; single GPU on cloud hardware; verifier on the same machine; no ZK proofs; adversaries with unknown memory or bandwidth not simulated; mini-arenas for the encoding function, the link saturation and the challenge function proposed.

## Bounds

None yet. First candidate: a security bound for the memory encoding, the space an A0 prover can save as a function of the response deadline and its recomputation throughput.

## Attacks

| Attack | Level | Cost | Gain | Status |
|---|---|---|---|---|
| | | | | |

## Questions

- What is the encoding exactly, and is its security reducible to a known assumption?
- How much of the 36x and 100x survives an A1 prover with a second machine on the network, or an A2 prover with extra memory?
- What do the numbers become on bare metal, with the verifier on a separate machine?
