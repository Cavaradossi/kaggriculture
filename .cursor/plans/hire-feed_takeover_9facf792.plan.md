---
name: hire-feed takeover
overview: Start CARD-0909-HIRE-FEED-TAKEOVER on a fresh branch from origin/main. First prove cows survive step 48 on episode 107615409 with a farmer-only PICKUP/FEED splice; only then wrap production 0909, screen unused seeds against a hire-hole examiner, and run the preregistered paired gates.
todos:
  - id: git-branch
    content: Archive-commit own-schedule; new exp/win/0909-hire-feed-takeover from origin/main; prereg commit before code
    status: completed
  - id: mechanism
    content: Public-L audit + step-33 splice on 107615409; cows alive at 48 or DECIDED_REJECT
    status: completed
  - id: fixtures
    content: own-hire-feed-0909 wrapper + wheat-squeeze-0909 examiner + T0 snapshot tests
    status: completed
  - id: screen-stage1
    content: Screen 4824-4831; Stage 1 flip hire-hole L only; no flip rejects
    status: completed
  - id: stage2
    content: "If candidate exists: Wilson 4612-4675 H2H not_WORSE, Tschinkel not_WORSE, wheat-squeeze STRICTLY_BETTER"
    status: completed
isProject: false
---

# CARD-0909-HIRE-FEED-TAKEOVER

Pre-registered in `[src/agent/experiments/prereg/own_0909_hire_feed_takeover.json](src/agent/experiments/prereg/own_0909_hire_feed_takeover.json)`. Do not continue `[exp/win/0909-own-schedule](exp/win/0909-own-schedule)`. Unique change is farmer emergency FEED only. Frozen replay is not vasujain7. Hiro Nomo is out of scope. Root `[main.py](main.py)` stays frozen until Stage 2 holdout.

## Git first

Uncommitted PLAN_READY / archive files currently sit on `exp/win/0909-own-schedule`. Split them:

1. On `exp/win/0909-own-schedule`: commit the OWN-SCHEDULE archive correction only (`[decision.json](src/agent/experiments/results/own_0909_schedule/decision.json)` 32 games, reject shed-pressure SELL not all midgame).
2. `git fetch origin` and create `exp/win/0909-hire-feed-takeover` from latest `origin/main`.
3. Transplant onto that branch: prereg, seed reservation `4824–4831` + Wilson `4612–4803`, RESEARCH card, `[episode_107615409_opening.json](src/agent/experiments/results/own_0909_schedule/episode_107615409_opening.json)`. First new-branch commit is `prereg(own-0909-hire-feed-takeover): ...` **before** candidate code or outcome runs.

## Trigger (current obs only)

Latch on `[FarmView](main.py)` + public farm fields. No plan id, opponent name, or seed.

Fire when all hold:

- `len(farm["hands"]) == 0` (actual missing labor, not tape hand-slots)
- at least one placed `COW` with `consecutive_unfed >= 1` and `fed_today` is false
- wheat in `private.shed` or farmer backpack
- farmer is `PASS` **or** standing on an unfed cow tile
- path is legal: `FarmView.beside_shed` for `PICKUP`; Manhattan step toward the cow (`step_toward` already in `[own-terminal-0909/main.py](tests/fixtures/opponents/own-terminal-0909/main.py)`)

Override **farmer only**. Keep 0909 `market` and `hands`. After those cows are `fed_today`, resume 0909 farmer. Online `try/except` → existing `_online_pass_fallback`.

```mermaid
flowchart TD
  obs[current observation]
  tape[0909 tape plus repairs]
  trig{hands empty and unfed cow and wheat and farmer idle or on cow}
  feed[farmer PICKUP or step or FEED]
  resume[return 0909 farmer]
  obs --> tape
  tape --> trig
  trig -->|yes| feed
  trig -->|no| resume
  feed --> out[schema-valid action]
  resume --> out
```



## Stage 0a — public audit then mechanism splice

**Audit:** scan the 31 public L under `[replay/submissions/56146840/episodes](replay/submissions/56146840/episodes)` for day-1 `HIRE` at cash 0, unfed cows, later farmer idle with shed wheat. Record counts; Benjamin H Pepper is a note, not this unique change.

**Mechanism (stop if this fails):** do not IsolatedFileAgent vs live vasujain7. Reconstruct episode `107615409` with both seats replaying recorded actions through step 32 (use `[tools/replay_agent.py](tools/replay_agent.py)` convention: action for obs step `s` is on row `s+1`). From step 33, our seat uses the takeover (or the equivalent legal farmer sequence); opponent stays on recorded actions. Oracle: both cows still present at step 48. Cash W/L is not the oracle.

Pin coordinates from `farm["farmer"]` vs `tiles[y][x]` once in a tiny frozen obs snapshot under `tests/fixtures/` so CI does not need the 28 MB raw file. Expected sequence on this snapshot: `PICKUP WHEAT` → `FEED` on the cow at `(4,4)` → `PICKUP WHEAT` → step to `(3,4)` → `FEED`.

Tool: `tools/hire_feed_mechanism.py`. Result: `src/agent/experiments/results/own_0909_hire_feed/mechanism.json`.

## Stage 0b — fixtures (offline only)

Same exec-wrapper pattern as own-terminal: `exec` root `[main.py](main.py)` with `__file__` set to production so `[Policy](main.py)` still loads root `actions.json` (IsolatedFileAgent chdirs into the fixture dir).

- `[tests/fixtures/opponents/own-hire-feed-0909/main.py](tests/fixtures/opponents/own-hire-feed-0909/main.py)` — candidate.
- `[tests/fixtures/opponents/wheat-squeeze-0909/main.py](tests/fixtures/opponents/wheat-squeeze-0909/main.py)` — examiner only: at `step == 1` replace `market` with the observed vasujain7 orders `BUY_PRODUCT WHEAT 13`, `BUY_PRODUCT WHEAT 30`, `SELL WHEAT 30`. Not production. Not a vasujain7 claim. `UNVERIFIED`.

T0: trigger true/false on the frozen snapshot; squeeze changes only step 1; wrapper does not copy overlay source. TESTING row `OWN-HIRE-FEED-001` after the tests exist.

## Stage 0c — screen then Stage 1

Reuse IsolatedFileAgent + `[tools/winrate_gate.py](tools/winrate_gate.py)` `run_game` like `[tools/own_schedule_panel.py](tools/own_schedule_panel.py)`. New `tools/hire_feed_panel.py` reads this card’s prereg.

Screen `4824–4831`, both seats, vs `tschinkel-router`, `oss-seven-turn-rescue`, `wheat-squeeze-0909` (48 games).

Continue iff mechanism passed **and** (`wheat-squeeze-0909` has a cash L **or** public audit found a second hire-fail+unfed-cow L). Else `DECIDED_REJECT`, keep production 0909.

Stage 1: same screen seeds, candidate = hire-feed wrapper vs the **hire-hole examiner only**. Flip at least one cash L. Extra cash on still-L is not a flip (same rule as OWN-SCHEDULE). No flip → `DECIDED_REJECT`. Do not expand into Hiro Nomo or a midgame factory.

## Stage 2 — only if a candidate exists

Wilson `4612–4803` unread until now. Train `4612–4675` first (640 games: 64 seeds × 2 seats × (1 H2H + 2 roles × 2 field)). Copy `[tools/oss_0909_isolated_adopt.py](tools/oss_0909_isolated_adopt.py)` `gate_ok`: `not_WORSE` means verdict does not start with `WORSE` (`INCONCLUSIVE` is allowed).


| Gate  | Opponent              | Required                          |
| ----- | --------------------- | --------------------------------- |
| H2H   | frozen 0909 `main.py` | `not_WORSE` (many draws expected) |
| Field | `tschinkel-router`    | `not_WORSE`                       |
| Field | `wheat-squeeze-0909`  | `STRICTLY_BETTER`                 |


Validation / holdout only if train passes. Holdout `4740–4803` sealed until then. Extra cash only on already-wins → reject. 0 crash. Then package audit / `submission_guard`; **do not upload** without operator confirm. Idle `4816–4823` unused.

## Explicit non-goals

No last-day suffix. No `SHOP_PLANS` edit. No Market-Smart 256. No opening-wheat retune. No license review. No copying wheat-squeeze into root. No treating public 84–10–31 as a paired gate.