# Kaggriculture — `OnlyFarms`

Kaggle [**Kaggriculture**](https://www.kaggle.com/competitions/kaggriculture): a 720-turn farming
simulation where two agents compete on the same market. This repository is the complete working
record of one team's run — the agent that was actually submitted, the instruments used to measure it,
and, more usefully, the places where those measurements were wrong and had to be corrected.

**Final standing** (published 2026-11-25, competition closed 2026-09-30):

| | Rank | Score | Field |
|---|---:|---:|---:|
| Bradley-Terry (final) | **1,489** | 4,317.1 | 10,149 teams |
| Public skill rating | **1,548** | 1,698.5 | 10,149 teams |
| Bronze line (top 10%) | 1,024 | 1,841.3 | — |

No medal. Top 15.3%. The two numbers differ because the two scales order the field slightly
differently; both say the same thing.

> **This is not a winning solution.** It is a record of a well-instrumented attempt that spent its
> last 18 days on the wrong abstraction layer, and of what the evidence said about that choice while
> it was happening. If you are here for a strong agent, look at the post-mortem in
> [`docs/PERSPECTIVES_ANALYSIS.md`](docs/PERSPECTIVES_ANALYSIS.md) §16–§23 and then at the winners'
> write-ups it cites; the gap is analysed there rather than papered over.

All design documents under `docs/` are written in Chinese. This README is the English entry point.

## The agent that was submitted

`main.py` at the repository root plus `actions.json` (5.2 MB). It is a single-file, standard-library
agent that plays **13 pre-computed 719-step action tapes**:

- a shop pair is chosen at step 144, once the first two shops unlock;
- the final plan switches at step 648, and the last turn liquidates;
- between those points every decision is baked in — weeds, sales, hires and land are all in the tape.

That is the whole strategy. It is a *frozen* chassis: after step 144 nothing is re-decided, and the
post-mortem argues that this — not any constant inside it — is the ceiling.

## What is actually worth reading

Three artifacts survive the result:

1. **The measurement discipline** — [`docs/TESTING.md`](docs/TESTING.md). Deterministic paired gates,
   zero-edit identity controls, dual-seat games clustered by seed, candidate identity pinned to a
   content hash, and an evidence rule that refuses any external number lacking `captured_at`,
   `source` and `kind`. That last rule is enforced by a gate, not by good intentions:
   `tools/provenance_gate.py` fails the build when a committed observation is undeclared.
2. **The negative-knowledge ledger** — [`docs/CLOSED_AXES.md`](docs/CLOSED_AXES.md). 335 lines of axes
   that were tested and closed, each with its numbers, so nothing gets re-tested on a hunch. Several
   entries were written by retracting an earlier entry in the same file.
3. **The post-mortem** — [`docs/PERSPECTIVES_ANALYSIS.md`](docs/PERSPECTIVES_ANALYSIS.md) §18–§23.
   Why we missed bronze, what the medal zone actually did, and a from-scratch reproduction of the
   4th-place solution. Written after the leaderboard closed, with the mistakes named as P0.

The single most transferable finding: **a change whose effect size sits under the resolution of your
gate is indistinguishable from no change, so a good gate will keep telling you "inconclusive" and you
will keep tuning constants instead of replacing the mechanism.** That loop is drawn out in §18.7.

## Repository map

| Path | What it holds |
|---|---|
| `main.py`, `actions.json` | the submitted agent, root entry point |
| `src/agent/` | the self-developed library (~8.8k lines) and, under `experiments/`, the frozen evidence of every screened candidate |
| `tools/` | 356 measurement scripts: gates, ladders, panels, packaging, replay parsing |
| `tests/` | 1,862 contract tests; the gates are themselves gated |
| `docs/` | 16.8k lines: competition frame, modelling, closed axes, submission ledger, post-mortems |
| `replay_catalog/` | audited replay and evidence catalog, each entry with capture time and source |
| `dist/` | the two final submission archives, committed so a clone can rebuild the exact bytes |
| `ARCHIVE.md` | competition result, what was retained or removed, and how to restore it |

## Running it

```bash
python -m venv .venv
.venv/Scripts/pip install -r requirements-dev.txt -r requirements-engine.txt   # Windows
# .venv/bin/pip install ...                                                    # POSIX

PYTHONHASHSEED=0 .venv/Scripts/python.exe -m pytest -q
# 1,857 passed, 5 skipped
```

`PYTHONHASHSEED=0` is not optional: several frozen packages iterate dicts and produce different
actions without it. The engine is pinned to `kaggle-environments==1.32.7`; the pin is the reason the
tape replays reproduce at all.

The five skips depend on machine-local capture directories that live in the off-repository archive
(see below); they are skipped by design, not broken.

## The final artifacts

Both archives in `dist/` are the bytes that occupied the last two submission slots:

| Submission | Archive | `main.py` SHA-256 |
|---|---|---|
| `56720725` | `candidate-harvest-ledger-deadstock-547e5c2e27c4.tar.gz` | `547e5c2e27c4da24…` |
| `56720825` | `candidate-harvest-ledger-deadstock-coopfix-bf1d54998579.tar.gz` | `bf1d54998579fccf…` |

`replay_catalog/submission_artifacts.json` records the package hash, the canonical hash, the behaviour
fingerprint over fixed seeds, and names the first of the two as the restorable incumbent.
`tools/submission_guard.py` will verify a restore request against those fields instead of refusing it.

## Status

The competition closed on 2026-09-30 and this repository is a read-only archive. `ARCHIVE.md` holds the
result, the retained/removed inventory, the off-repository archive location with checksums, and the
commands to restore a runnable checkout. A cold restore from that archive was executed and passes
1,861 of the suite.

## Licence and third-party material

Original work in this repository is under the Apache License 2.0 (`LICENSE.txt`).

**That licence does not cover everything in the tree.** As the evidence for a competition run, this
repository contains verbatim copies of other teams' publicly published Kaggle notebooks and packages:

- `src/agent/experiments/**` — screened candidates, stored as the exact bytes that were measured;
- `dist/**` — submission archives, including those built from third-party chassis;
- `tests/fixtures/opponents/**` — ten examiner packages; the four that carry a `NOTICE.md` name the
  kernel they came from.

Those files remain the property of their authors and are included for measurement and provenance, not
for redistribution. Where a fixture has a `NOTICE.md`, that file is the authoritative attribution.
If you are an author of one of these packages and want it removed, open an issue.

The `kaggle-environments` source copy under `.audit/` is Apache-2.0 and is not tracked.
