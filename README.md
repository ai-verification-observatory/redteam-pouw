<div align="center">

# Red team: proof of useful work

**What does a proof of useful work or exhaustion scheme actually guarantee, and what is the cheapest way to break it?**

[![Status: scaffold](https://img.shields.io/badge/status-scaffold-lightgrey)](#status)
[![Stage: theory first](https://img.shields.io/badge/stage-theory%20first-lightgrey)](#how-the-work-flows)
[![Licence: Apache-2.0 + CC BY 4.0](https://img.shields.io/badge/licence-Apache--2.0%20%2B%20CC%20BY%204.0-D22128)](#repository)
[![AI Verification Observatory](https://img.shields.io/badge/org-AI%20Verification%20Observatory-0a3d62)](https://github.com/ai-verification-observatory)

</div>

Theory first red teaming of schemes that try to bound what a GPU did by filling it: proof of useful work (PoUW), memory and link exhaustion, and the proof of work primitives that pad the gaps. Each target gets a precise claim, a threat model at a stated adversary level, security bounds where we can prove them, and a catalogue of attacks with their cost.

Empirical red teaming finds the attacks someone thought of. A bound says no attack of a given class can do better, under stated assumptions. This repository writes those bounds and the attack trees around them, so that human red teams know where to push and the [agentic red team](https://github.com/ai-verification-observatory/redteam) has a map to work from.

## Status

First review in progress: [Pearl cuPOW, pass 0](targets/pearl-cupow/REVIEW.md), in the format of the [TPoW-v1 security review](https://github.com/Lucid-Computing/autoresearch-challenge-tpow/blob/main/docs/SECURITY-REVIEW.md). Every review checks its target against the requirements in [`threat-models/requirements.md`](threat-models/requirements.md). The foundation is Ondřej Kubů's survey, [Proof of useful work for verifying AI treaties](https://ondrejkubu.github.io/writing/pouw-verification.html).

## Contents

- [Targets](#targets)
- [Adversary levels](#adversary-levels)
- [How the work flows](#how-the-work-flows)
- [Open questions](#open-questions)
- [Rules](#rules)
- [Where this fits](#where-this-fits)
- [Decisions](#decisions)
- [Repository](#repository)

## Targets

One folder per target under [`targets/`](targets). Each starts from [`templates/target.md`](templates/target.md).

| Target | Claim it makes | First questions | Note |
|---|---|---|---|
| [SASH VerificationArena](targets/sash-verification-arena/README.md): memory and link exhaustion | a GPU running verified inference has too little free memory and inbound bandwidth left to train usefully | security bound for the memory encoding; how much of the 36x and 100x slowdowns survives a stronger adversary | [repo](https://github.com/sg-ai-safety-hub/verification-arena) |
| [Pearl cuPOW](targets/pearl-cupow/README.md) | matrix multiplications from real inference double as proof of work | does the proof bind to the inference that was served; overhead, slack against peak, verifier cost; quantised layers against bit-exact bf16 | [review, pass 0](targets/pearl-cupow/REVIEW.md) · [repo](https://github.com/pearl-research-labs/pearl) |
| [Proof of work filler primitive](targets/pow-filler-primitive/README.md) | a hash-like function, fast on GPU and slow on CPU, fills unused capacity at a known throughput ceiling | preimage resistance; no algebraic or structural shortcut; how tight the per-chip ceiling is | design linked by its maintainer |

## Adversary levels

Every claim is stated against a level. [`threat-models/adversary-levels.md`](threat-models/adversary-levels.md) defines them.

| Level | Who | Can |
|---|---|---|
| **A0** Automated | software running on the prover, no human at run time | run any code on the host and the GPU, choose its own kernels, precompute |
| **A1** Operator | a human in the loop | reconfigure between challenges, choose model weights, rent more hardware, run prepared experiments |
| **A2** Physical | a human with physical access to the hardware | add or hide memory and devices, interpose on links, modify firmware |

A0 attacks can be run by agents end to end. A1 and A2 attacks need people and, often, prepared hardware, so they are designed here before anyone books time on a machine.

## How the work flows

1. **Claim.** Restate the target's claim as a sentence a verifier accepts or rejects, at one adversary level.
2. **Model.** Write the threat model: what the prover controls, what the verifier controls, and every assumption (timing, hardware, hardness, honest setup).
3. **Bound.** Prove what we can: the best advantage of any adversary in a class, as a formula with its parameters. Each bound lives in [`bounds/`](bounds) with its proof or proof sketch.
4. **Attack.** List attacks the bound does not rule out, rank them by cost and impact, and record each in [`attacks/`](attacks). The cheap A0 ones go to the agentic red team as scoped engagements.
5. **Finding.** Results, positive or negative, go to the [knowledge base](https://github.com/ai-verification-observatory/knowledge-base).

## Open questions

Each answer becomes its own section of this README.

| # | Question | What the answer must say | Answer |
|---|---|---|---|
| 1 | First target | Which target and which claim, at which adversary level. | Pearl cuPOW: does certified work bound what the chip did and bind to declared inference, at A0 to A2, verifier V-remote ([review](targets/pearl-cupow/REVIEW.md)) |
| 2 | Proof standard | When a bound counts: a written proof reviewed by a second person, a proof sketch, or a machine-checked proof. | open |
| 3 | Hand-off to agents | What an engagement for the agentic red team must contain: scope, attack tree, success test. | open |
| 4 | Human experiments | Which A1 and A2 attacks are worth running on real hardware, on which machines, and how far in advance they are booked. | open |
| 5 | Disclosure | How a break in a scheme owned outside the organisation reaches its authors before it is public. | open |

## Rules

The organisation's rules apply, plus the [red team rules](https://github.com/ai-verification-observatory/redteam#rules). In short:

1. **Claims carry their level.** "Secure" means nothing here. Say against which adversary level, under which assumptions, with which bound.
2. **Bounds show their work.** A bound links its proof. A conjecture is labelled as one.
3. **Attacks carry a cost.** Hardware, time, memory and money for the adversary, and the slowdown or advantage it buys.
4. **Breaks go to the owner first.** A working attack on another team's scheme is reported to that team before it is published here.
5. **Humans merge.** Agents draft. People review and merge.

## Where this fits

| Repository | Role |
|---|---|
| [redteam](https://github.com/ai-verification-observatory/redteam) | The agentic harness; runs the A0 attacks scoped here |
| [knowledge-base](https://github.com/ai-verification-observatory/knowledge-base) | Where findings land; its memory exhaustion track and sources list the prior work |
| [poc-memory-exhaustion](https://github.com/ai-verification-observatory/poc-memory-exhaustion), [poc-proof-useful-work](https://github.com/ai-verification-observatory/poc-proof-useful-work) | The organisation's own schemes, and targets once they make a claim |
| This repository | Claims, threat models, bounds and attack catalogues |

## Decisions

Every choice of target, adversary level and proof standard lands here, with its reason.

| Date | Decision | Why |
|---|---|---|
| 2026-11-30 | Theory first; agentic attacks follow from the attack trees | Domain experts steer the red team designs; the same material is the foundation for agentic red teaming |
| 2026-12-03 | First target: Pearl cuPOW. Reviews follow the TPoW-v1 security review: requirements, shortcut classes priced against the hardware, verification soundness, findings with evidence labels, scripts that reproduce every number | Pearl is the only deployed matmul PoUW; TPoW's review is the closest existing model for a primitive meant for compute verification |
| 2026-12-07 | Designing or fabricating a chip is not part of any adversary level. Attacks that need a new chip stay in the reviews, labelled *new chip* next to their level and severity | A new chip takes years to design and fabricate, so whether these attacks matter depends on how long the protocol is to run (for example, only the first phase of a pause). The label lets each use decide |
| 2026-12-09 | Offline measurements on a pinned local copy of a target's open-source code count as analysis, not as an attack under rule 4. They go in `analysis/` with a reproduce recipe; the Python part stays standard library | The Pearl V4 measurement (attacks 2 and 3) needs Pearl's own operand construction and H100 replay, which exist only in its Rust code. It touches no live service and no one's data |

## Repository

Part of the [AI Verification Observatory](https://github.com/ai-verification-observatory). Maintained by Ondřej Kubů ([@OndrejKubu](https://github.com/OndrejKubu)) and Abdel ([@AbdelStark](https://github.com/AbdelStark)). Code is licensed under [Apache-2.0](LICENSE); text under [CC BY 4.0](LICENSES/CC-BY-4.0.txt). Coding agents read [AGENTS.md](AGENTS.md) first.

Have a scheme you want attacked, or an attack class we are missing? [Open an issue](https://github.com/ai-verification-observatory/redteam-pouw/issues).
