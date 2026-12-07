# AGENTS.md

Instructions for coding agents and humans working in this repository. `CLAUDE.md` imports this file, so every agent reads the same rules.

## Project

Theory first red teaming of proof of useful work, exhaustion schemes and proof of work primitives. `README.md` holds the targets, the adversary levels, the open questions and the rules. Most of the work is mathematics in Markdown: claims, threat models, bounds and attack catalogues. Where an open question is still blank, ask a maintainer before building on an assumption.

## Rules

1. **State the level.** Every claim, bound and attack names its adversary level from `threat-models/adversary-levels.md` and its assumptions.
2. **No bound without a proof.** A bound links its proof or proof sketch. Anything else is labelled `conjecture`.
3. **No attack without a cost.** Each attack says what the adversary spends (hardware, time, memory, money) and what it gains (slowdown avoided, advantage, work faked).
4. **Never run an attack** on a live service, third-party infrastructure or anyone's data. Running code belongs in a scoped engagement in the [redteam](https://github.com/ai-verification-observatory/redteam) repository.
5. **Breaks in schemes owned outside the organisation stay private** until the human running the work says otherwise. Do not commit them on any branch.
6. **Quote sources.** A number from a target's README or paper carries the link and the conditions it was measured under.
7. **Never merge, publish or contact anyone** outside the organisation.
8. **No secrets, hosts or personal data** in files or commit messages.

## Knowledge base

Shared findings live in https://github.com/ai-verification-observatory/knowledge-base. Read `index.md` and the relevant track before starting a target. Results go there as findings, following its `AGENTS.md`.

## Commands

Analysis scripts use the Python standard library only. Run each from the repository root with `python -I analysis/<name>.py` and commit its output next to it as `<name>.out`.

## Layout

| Path | What |
|---|---|
| `README.md` | targets, adversary levels, open questions, rules, decisions |
| `threat-models/` | adversary levels, requirements and shared assumptions |
| `targets/<name>/REVIEW.md` | the security review of a target, in the format of the TPoW-v1 review |
| `analysis/` | scripts that reproduce every number in a review, with their `.out` files |
| `targets/<name>/` | one folder per scheme: its claim, threat model and status |
| `bounds/` | one file per security bound, with its proof |
| `attacks/` | one file per attack, with its cost and status |
| `templates/` | target, bound and attack notes to copy |
| `sources.md` | papers, posts and code this work relies on |

## Writing style

Plain, dense, active voice, short sentences. Mathematics in LaTeX between `$` signs, which GitHub renders. Numbers carry units and conditions.
