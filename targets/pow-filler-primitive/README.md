# Proof of work filler primitive

- Source: design linked here by its maintainer
- Status: not started

## Claim

A hash-like function built on matrix multiplication runs much faster on a GPU than on a CPU, and a GPU computes it at a throughput close to a known ceiling for each chip. Exhaustion schemes use it to fill unused capacity, and calibrate their difficulty from that ceiling. Bitcoin's SHA-256 plays the same role for ASICs: the best known hardware sets the difficulty.

## What we review

The cryptography, not the GPU implementation:

- **Preimage and second-preimage resistance**, and which assumption they rest on.
- **No shortcut**: no algebraic structure, precomputation or batching that computes outputs with less work than the honest path.
- **The asymmetry**: a bound on how much faster a GPU is than a CPU, and on how close any implementation can get above the honest one.

## Related

A community challenge, one per GPU architecture, is planned to find the fastest kernels. The ceiling it measures is only as good as the primitive reviewed here.

## Bounds

None yet.

## Attacks

| Attack | Level | Cost | Gain | Status |
|---|---|---|---|---|
| | | | | |
