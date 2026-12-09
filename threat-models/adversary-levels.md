# Adversary levels

**Status: draft.** Every claim in this repository is stated against one of these levels. Change them only by a decision in `README.md`.

The prover wants to do work the verifier does not know about (for example, training while claiming inference) and still pass every check. The verifier wants the prover's spare capacity to be too small for that work to be worth it.

## A0: automated

Software on the prover machine, with no human at run time.

- Runs any code on the host CPU and the GPU, including its own kernels.
- Uses host memory, disk and every link the verifier does not exhaust.
- Precomputes anything that does not depend on a challenge.
- Cannot touch the verifier, change hardware or firmware, or add devices.

A0 attacks can be built and run by agents end to end.

## A1: operator

A0, plus a human in the loop.

- Reconfigures the machine between challenges and chooses model weights where the scheme allows it.
- Rents or borrows more hardware and relays state to it over the network.
- Runs experiments prepared in advance, on matching hardware.

## A2: physical

A1, plus physical access to the hardware.

- Adds memory or devices the verifier does not know about.
- Interposes on PCIe, NVLink or network links.
- Modifies firmware, drivers or clocks.

**New chips.** No level includes designing or fabricating a chip. An attack that needs one is labelled *new chip* (`README.md`, decision of 2026-12-07). Existing hardware with other arithmetic, such as FPGAs or FP64 units, counts as A1 when rented and as A2 when added to the prover machine.

## Verifier placement

A separate axis. Each claim also says where the verifier runs:

| Placement | Meaning |
|---|---|
| **V-local** | on the prover machine, trusted not to be modified (the usual assumption in today's prototypes) |
| **V-remote** | on a separate machine, seeing only what crosses the link |

## Assumptions to name

Every threat model lists which of these it relies on: timing (round trip and response deadlines), hardware inventory (the verifier knows every device), hardness (of the primitive or the encoding), honest setup (keys, randomness), and trusted parties.
