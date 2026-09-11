---
name: Parallel family ablation
overview: "Guru challenger `56161972` already occupies the second slot, so the deferred diagnostics can start now. Run two independent DIAGNOSTIC cards in parallel: family-champion round-robin, and Guru-minus-0909 wrapper leave-one-out. Livestock restock stays PARKED unless the ablation’s L→W knife is actually post-opening BUY_ANIMAL restock (Guru’s live stack does not look like that)."
todos:
  - id: commit-transplant
    content: Commit or transplant Guru challenger shelf/extract/seed-registry so new branches can start from origin/main
    status: completed
  - id: card-matrix
    content: "Prereg + run CARD-FAMILY-CHAMPION-MATRIX on seeds 4844-4851: Guru x Tschinkel x aurax7 x 0909 control, 96 games"
    status: completed
  - id: card-ablation
    content: Prereg + run CARD-GURU-MINUS-0909 leave-one-out of V231/V226/V219 vs 0909 on 4832-4839; keep livestock PARKED unless knife is restock
    status: completed
  - id: record-next
    content: Write decisions; leave exactly one PRODUCTION_CANDIDATE PLAN_READY or STOP_AND_REPORT
    status: completed
isProject: false
---

# Parallel family matrix and Guru−0909 ablation

Yes, this can start now. The original gate was “challenger already in latest-two,” not the 2h BT window. `56161972` is PENDING beside incumbent `56146840`; do not rotate, do not touch root `main.py`, do not upload from these cards.

These are research optionals, not submit gates. Keep the thin upload rules: no license review, no EVAL 64+64+64, no treating this matrix as an upload blocker.

## Why two cards, not one branch

AGENTS: one `exp/*` branch executes one card; a decided card must stop. User asked for **并行**. So two `DIAGNOSTIC` cards, two branches from latest `origin/main`, transplant Guru shelf/extract/seed blocks from [exp/win/guru-isolated-challenger](exp/win/guru-isolated-challenger). Do not continue implementation on that branch after `DECIDED_ACCEPT`.

```mermaid
flowchart LR
  guruLive["Guru 56161972 in latest-two"]
  matrix["CARD-FAMILY-CHAMPION-MATRIX"]
  ablation["CARD-GURU-MINUS-0909"]
  parked["LIVESTOCK-RESTOCK stays PARKED"]
  unpark["Unpark only if L to W knife is restock"]
  guruLive --> matrix
  guruLive --> ablation
  ablation --> parked
  ablation --> unpark
```

First implementation step: commit the Guru challenger work if it is still dirty, so seed registry and shelf un-alias exist to transplant. Do not start these cards by merging `main` into the Guru branch.

## Card A — `CARD-FAMILY-CHAMPION-MATRIX`

- **class**: `DIAGNOSTIC`; **submission_capable**: no; **upload**: forbidden.
- **Problem**: `EVAL-01` (family-champion seats, not 0909-anchored ranking).
- **Hypothesis**: On unused seeds, IsolatedFileAgent round-robin among family reps answers whether Guru is only a 0909-killer or also holds vs other family champs. Same-fingerprint rows are collisions, not extra families.
- **Family reps already known from examiner `4832–4839`** (do not re-run first-tier):
  - 13-tape shop-router: **Guru** (`oss-guru-economic-policy`), not 0909 / seven-turn / Market-Smart
  - Tschinkel: `tschinkel-router`
  - shopforge: `oss-aurax7-reactive-router`
  - 0909 as **control seat only**, not as the ontology
  - King: skip
- **Unique change**: offline round-robin harness (extend [tools/guru_isolated_challenger.py](tools/guru_isolated_challenger.py) / examiner pattern). No overlay splice, no root package change.
- **Splits**: survey **`4844–4851`** (8 seeds × 2 seats). 4 agents → 6 unordered pairs → **96 games**. Do not reuse `3982–4843`. Do not read Wilson `4612–4803`. Idle `4816–4823` cannot promote.
- **Metrics**: per-game cash W/D/L, seed mean, n = seed count. Point estimate plus Wilson for description; **no STRICTLY_BETTER promotion**. Extra cash on a still-L is not a win.
- **Gates**: 0 crash; missing extract = skip that pair, fail closed, CI must not require gitignored Guru/aurax7.
- **Stop**: write the 6-pair table and whether Guru vs Tschinkel / aurax7 is a collapse, a split, or still ahead. `DECIDED_ACCEPT_DIAGNOSTIC`. Does not authorize another upload or adopting aurax7.

## Card B — `CARD-GURU-MINUS-0909`

- **class**: `DIAGNOSTIC`; **submission_capable**: no; **upload**: forbidden.
- **Problem**: `EVAL-01` / `POLICY-01` (which wrapper is the L→W knife).
- **Hypothesis**: Guru’s gap vs 0909 (examiner 8–0, median gap **−3750** on `4832–4839`; smoke `4840–4843` 4–0) comes from a **named outer wrapper**, not from “post-opening cow/sheep restock.”
- **Actual Guru stack** in [`.research/open_source/extracted_agents/oss-guru-economic-policy/main.py`](.research/open_source/extracted_agents/oss-guru-economic-policy/main.py) (0909 `Policy` + layered `_*_PARENT=agent`):
  - V218: steps 712–718 terminal planner
  - V219: late tomato investment (`_V219_FERTILIZE` already an ablation flag)
  - V226: bounded next-turn wheat top-up
  - V231: livestock **substitution** (SHEEP→COW on pickup/place/buy) plus extra milk harvest/sale — **not** “cash+count then BUY_ANIMAL restock”
- **Unique change**: research-only leave-one-out file agents (full Guru; minus V231; minus V226; minus V219; parent = root `main.py`). Built by truncating the extract after a named wrapper, not by editing production.
- **Splits**: **reuse `4832–4839`** as the mechanism panel for the already-measured −3750 gap (not a new Wilson allocation). 4 configs × vs 0909 × 8 seeds × 2 seats = **64 games**. Optional cheap vs-Tschinkel only for the wrapper that still beats 0909. Do not open `4612–4803`.
- **L→W rule**: on a seed where full Guru beat 0909, a peeled config **L→W-explains** if peeling it makes Guru **lose or draw** that seed. The parked restock card unparks **only if** the explaining knife is post-opening `BUY_ANIMAL` restock. V231 substitution / V226 wheat / V219 tomato → restock stays `PARKED`.
- **Gates**: 0 crash; parent-only digest/behavior must stay 0909; peeled configs must get a new identity note; no copy into `src/agent` or root `main.py`.
- **Stop**: name zero or one explaining knife, keep livestock PARKED unless that knife is restock, `DECIDED_ACCEPT_DIAGNOSTIC`.

## Shared constraints

- IsolatedFileAgent both seats. Engine pin `kaggle-environments==1.32.7`.
- JSONL checkpoint. Default pytest must skip missing gitignored extracts.
- No C++, no King rematch, no opening-wheat search, no minute-scale submission rotation.
- After both cards decide: next `PLAN_READY` is a `PRODUCTION_CANDIDATE` (splice the named knife onto 0909, or restock if truly that knife) or explicit `STOP_AND_REPORT`. Do not auto-queue a third diagnostic.

## Docs

Write both cards `PLAN_READY` in [docs/RESEARCH.md](docs/RESEARCH.md) with the fields above, allocate seeds in [src/agent/experiments/prereg/seed_registry.json](src/agent/experiments/prereg/seed_registry.json), prereg JSON under `src/agent/experiments/prereg/`. Archive in `EXPERIMENT_HISTORY` only after each decision. `SUBMISSIONS.md` unchanged unless a later production card uploads.
