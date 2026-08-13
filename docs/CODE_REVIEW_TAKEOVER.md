# CODE REVIEW — Repo Takeover (2026-08-13)

> Purpose: this is the handover/code-review artifact for taking ownership of the
> `Kaggriculture` agent repository. It records what was actually read, the real
> module graph, the three guardrails you must respect before any edit, the
> doc-vs-code deviations, and — most importantly — **two findings from this
> session that supersede the stale D15 record in `BLUEPRINT.md §16.9`**.
>
> Companion docs: `COMPETITION_OVERVIEW.md` (facts), `MODELING.md` (POSG design),
> `BLUEPRINT.md` (engineering plan + drift registry D1–D15). All three are
> **documentation, not truth** — this file records what the code *actually* does.

---

## 0. Status at handover (live-verified 2026-08-13 10:03 GMT+8)

- **Branch:** `codex/strategy-cluster-research`, HEAD `9e7ce51`
  ("govern: record 55471421 live regression + latest-2 displacement (D15)").
- **Latest-2 (the two submissions that enter the final BT tournament):**
  - `55471421` — **853.3** (cap1 baseline, git `970a8b4`, `staged_cap2` OFF).
    Our **highest-ever score**; cluster gate = STRICTLY_BETTER vs `55455634`
    (8/8 clusters, Wilson[0.676,1.0]).
  - `55459330` — **800.5** (STRA-ACRE-001 strawberry cap 12→18).
- **Excluded:** `55455634` (FERT-PAIR-001) = **808.3** — the prior champion, now
  3rd-most-recent. It is *dominated* by `55471421`, so its exclusion is **not**
  a regression (see §5 D15-CORRECTION).
- **Submission budget:** `numToday=1, numTotal=13, numAllowedNow=4` → 4 uploads
  available right now.
- **Artifact integrity flag (D16):** on-disk `dist/sub-FERT-PAIR-001-af14b0f.tar.gz`
  hashes to `d8d44444…`, **not** the `9d69ec80…` recorded in
  `champion-lineage.json`. See §5.

---

## 1. Module map (actual, verified against `BLUEPRINT.md §4`)

The repo is a **scripted, layered heuristic agent** (NOT RL). `main.py` is a thin
shim; `src/agent/policy.py` is the L1 orchestrator.

### 1.1 Hot-path data flow (per turn)
```
observation (Kaggle env)
   │
   ▼
state_parser.GameState          [L1] defensive normalization
   │
   ▼
policy._compose(session)       [L6] per-seat _Session + DegradeController
   │  ├─ planner_day.decide(state, ...)        [L3] builds the DAY plan
   │  ├─ opening_book.opening_action(...)      [L6] frozen day0–2 prefix (if enabled)
   │  ├─ market_planner.build_market_orders()  [L4] ≤10 orders (INV-004 shed invariant)
   │  └─ scheduler_turn.build_turn_actions()   [L4] per-unit actions (Hungarian routing)
   │
   ▼
safety_layer.sanitize()         [L5] schema/feasibility cleaner — NEVER raises
   │
   ▼
opponent_tracker.update()       [L2] runs AFTER sanitize (subtracts executed orders)
   │
   ▼
agent() returns action  (wrapped: ONLINE → empty_action() on any exception)
```

### 1.2 Layer table (from `BLUEPRINT §4`, confirmed present on disk)
| Layer | Modules | Notes |
|---|---|---|
| 6 (top) | `main.py`, `policy.py` | `main.py` dispatches: `KAGG_AGENT=l0`→`l0_starter`, else→`policy.agent`. **`agent` MUST be the last bound callable** (Kaggle `get_last_callable` truncates args to `co_argcount`). |
| 5 | `safety_layer` | only deps L0–L1 + capability profile; never raises (INV-001/015). |
| 4 | `scheduler_turn`, `routing`, `market_planner` | `routing` = Hungarian/greedy/zone kernels. |
| 3 | `planner_day`, `archetypes` | day plan + animal archetype selection. |
| 2 | `ledger/*`, `opponent_tracker` | ledger = single source of truth (INV-004). |
| 1 | `state_parser` | |
| 0 (bottom) | `contracts`, `constants`, `capability`, `consumption`, `budget`, `degrade`, `build_id`, `lib/*` | `degrade` pinned to L0 so it can strip upper layers without running them. |

### 1.3 Modules read & confirmed during takeover
`main.py`, `policy.py`, `constants.py`, `strategy.py`, `build_id.py`,
`state_parser.py`, `planner_day.py`, `scheduler_turn.py`, `market_planner.py`,
`safety_layer.py`, `degrade.py`, `capability.py`, `consumption.py`,
`contracts.py`, `ledger/core.py`, `opponent_tracker.py`, `opening_book.py`,
`routing.py`, `archetypes.py`, `params/{strategy,budget,caps}.json`,
`replay_catalog/champion-lineage.json`, `docs/SUBMISSIONS.md`. All exist and
match the §4 registry (no missing/dead entries beyond what §16 already records).

---

## 2. Three guardrails you MUST respect before changing anything

1. **Capability three-state + consumption fails-closed.**
   `Capability.is_consumable`: `verified`→True; `version_specific`→only if
   `env_version`+`source_hash` match runtime; else **False**. `CapabilityProfile`
   fails **closed**: an unreadable/unknown cap ⇒ not consumable, gated purchases
   skipped but the unit layer keeps running (CAP-006). Dual gate
   `can_score` / `can_enter_param_grid` (CAP-002/003/004). **Do not weaken this
   to "optimistic" — it is what keeps a mis-probed env from silently buying
   illegal items.**

2. **Safety layer (schema guarantee).** `sanitize()` is idempotent and NEVER
   raises; it validates ops/items/counts and truncates market to
   `MAX_MARKET_ORDERS`. It is the last line of defense and must stay
   capability-agnostic (no opponent-interval / L3 logic).

3. **Degrade ladder (structural, not a feature flag).** `DegradeController`
   walks a fixed `LADDER` (l3_deny→opponent_interval→candidate_rescore→
   cached_l1_plan); `safety` is **not** a rung (always on). Two triggers:
   predictive (`level_for_overage` on `remainingOverageTime`) + reactive
   wall-clock (`perf_budget_s` buckets step0=0.90/normal=0.30/day_boundary=0.50),
   with a cross-turn latched floor + `recover_turns=8` hysteresis.
   **ONLINE mode never raises** — `agent()` wraps everything in try/except →
   `empty_action()`.

---

## 3. Strategic feature-flag layer (`strategy.py`) — ALL OFF in production

Four orthogonal layers, all `DEFAULTS=False`; production runs `hungarian`
routing:
- `market_impact` (L2 shared-market shock)
- `e6_consumer` (L3 opponent-flow consumption)
- `meta_control` (L4 tournament meta-control)
- `staged_cap2` (cap-2 quadrant expansion bundle)

`strategy.json` records that a double-gate (absolute reward) test showed ALL
layers **REGRESS** (market_impact −11.5k/−10.4k, e6_consumer −4.0k/−15.2k,
meta_control −13.7k/−20.6k) ⇒ remain OFF. `staged_cap2` OFF = the proven cap1
path, **byte-identical at 1-land**, so toggling it on only changes behavior once
`buy_land_target > 1`. **Promotion criterion is paired WIN-RATE vs the frozen
opponent library, not public score** (the frozen pool is only 6 games — thin).

---

## 4. Doc-vs-code deviations (faithful record)

`BLUEPRINT §16` already registers D1–D15. Confirmed-during-takeover items that
bite if you trust the docs:
- **HIRE-FIB-001** memo (`_FIB_MEMO`, unbounded) — HIRE cost is Fibonacci
  1,1,2,3,5,8,13…; resets daily; hands wiped at day-end.
- **CROPS `interval` field (D9)** — mirror crops carry an `interval`; fertilization
  timing depends on it.
- **FERT-ONESHOT-001** correction — `FERTILIZE_CROPS = {"STRAWBERRY"}` only
  (WHEAT ablation rejected). FERTILIZE pairs with WATER on settle day for +2
  yield (STRAWBERRY +280/tile).
- **`HANDS_PER_DAY=10`** is an *interior optimum* measured via
  `hand_land_sweep.py` — **NOT** the 8 the docs sometimes imply.
- **D5 dead `plant_priority` field** — `_crop_to_plant` only honors the plan's
  priority when `staged_cap2 AND buy_land_target>1`; otherwise it falls back to
  hardcoded `_CROP_PLANT_PRIORITY`. At 1-land (current production) the plan field
  is **ignored**.
- All four strategy layers are OFF in production (§3).

---

## 5. NEW findings this session (supersede stale `BLUEPRINT §16.9`)

### 5.1 D15-CORRECTION — the "champion excluded" panic was from stale data
`BLUEPRINT §16.9` recorded `55471421` = **711.8** and prescribed **re-submitting
the 808.3 FERT-PAIR-001 champion** to restore latest-2. **Live API now shows
`55471421` = 853.3** — our highest-ever score, already occupying a latest-2 slot.
Therefore:
- The "highest-score champion excluded" concern is **moot**: 853.3 > 808.3.
- **Re-submitting `55455634` (808.3) is NOT recommended.** It is dominated by
  `55471421`, and doing so would only shift the floor 800.5→808.3 while burning a
  slot and tripping the D16 integrity hazard below.
- Current latest-2 = **{853.3, 800.5}** is already a strong, opt-ish pair. The D15
  lesson still stands in principle ("latest-2 must always hold ≥1 known-best"),
  but it is **already satisfied** by `55471421`.

**Residual risk:** public LB (853.3) ≠ guaranteed BT result (D12: gate≠LB). The
cluster gate (8/8 STRICTLY_BETTER vs the prior champion) is the strongest
available signal that `55471421` is genuinely strong, but the final BT is private
and unseen. Keep `55471421` as the anchor unless a clean promotion beats it.

### 5.2 D16 (NEW) — `dist/` artifact does NOT match the recorded champion
- `shasum dist/sub-FERT-PAIR-001-af14b0f.tar.gz` = **`d8d44444…`**.
- `replay_catalog/champion-lineage.json` `artifact_sha256` = **`9d69ec80…`**.
- `git cat-file -t af14b0f0` ⇒ `commit` exists, but it is **not on the current
  branch** — it lives on the `.wt_fert_base` worktree (per `BLUEPRINT §16.4`,
  there are 4 dev-only worktrees: `.wt_champion`, `.wt_champion_lock`,
  `.wt_crop_mid`, `.wt_fert_base`).
- Implication: `dist/` was built from the **current branch**, not from the
  champion commit `af14b0f0` + `.wt_fert_base/main.py`. The tarball on disk is
  therefore **NOT a verified copy of the recorded 808.3 champion**.

**Action before trusting `dist/` for any re-submission:** either
(a) rebuild the artifact from the exact `af14b0f0` + `.wt_fert_base/main.py` and
re-verify SHA == `9d69ec80…`, or
(b) re-gate the current-branch build (whatever it actually is) and update
`champion-lineage.json` with its true SHA.
Until then, **do not** treat `dist/sub-FERT-PAIR-001-af14b0f.tar.gz` as the
808.3 champion.

---

## 6. Takeover checklist — verify before the next submission

- [ ] **Do NOT re-submit the 808.3 champion** as §16.9 prescribes — latest-2 already
      holds the stronger `55471421` (853.3). Hold slots; spend uploads only on a
      genuine promotion.
- [ ] **Reconcile D16** before any `dist/`-based upload (see §5.2).
- [ ] Any promotion must be **STRICTLY_BETTER on the cluster win-rate gate AND not
      regress public LB** (D12 discipline). Promotion on public score alone is
      forbidden by `BLUEPRINT §3`.
- [ ] Next lever = **raise the 2nd-slot floor (800.5)** and/or validate
      `55471421`'s BT strength. A cap1+ agent that clears >800.5 on a clean A/B is
      the target.
- [ ] Keep `staged_cap2` OFF unless a byte-controlled cap-2 path is re-validated
      (BLUEPRINT §16.6/§16.7 were overturned in §16.13: 3rd quadrant SW is a
      structural capacity lever, not a mistake — but the bundle still REGRESSED in
      testing, so it is not promotion-ready).
- [ ] `ROUTE-ZONE-001` is REJECTED (D14, gate WORSE) — do not re-enable.

---

## 7. Recommended next iteration (plan — NOT executed this session)

1. **Stabilize governance:** commit this takeover doc + correct `BLUEPRINT §16.9`
   via a new §16.10; commit the long-untracked `PERSPECTIVES_ANALYSIS.md`.
2. **Reconcile D16:** rebuild/verify the champion artifact so `dist/` SHA matches
   lineage (or update lineage to the true current-branch build).
3. **Design the next promotion** targeting the 2nd-slot floor:
   - Re-test the cap-2 / SW-quadrant capacity lever (§16.13) with a clean,
     strict-gated A/B — this is the most promising un-exploited capacity.
   - Keep all strategy layers OFF unless a layer flips to STRICTLY_BETTER on the
     frozen opponent pool (expand the pool beyond 6 games first — it is thin).
4. **Submit only on a verified promotion;** ensure latest-2 always retains
   `55471421` (853.3) as the anchor.

---

## 8. Current takeover addendum (2026-08-13)

- Live CLI moved again to `55471421=930.4` at 10:35 CST; `853.3` above is retained only as a
  timestamped historical snapshot. The active pair remains `{55471421, 55459330}`.
- §5.2 D16 is **refuted**. A fresh `shasum -a 256` returns
  `9d69ec80efd5d8eff5c0a0a666859c4b196562aae9b4fd4d77278249645e2898`, exactly
  matching `replay_catalog/champion-lineage.json`. The archived FERT-PAIR-001
  artifact is intact; the earlier `d8d44444…` observation must not gate reuse.
- Independent review found and fixed a real safety-contract gap: non-finite
  action counts and malformed shed/unit state could make `sanitize()` raise,
  causing the outer ONLINE fallback to discard the entire turn. Regression tests
  now enforce INV-001/015 for these inputs without changing valid actions.

*Takeover read completed 2026-08-13. All module-level claims in §1–§4 were
verified by direct file read during this session; §5 findings are live-verified
against the Kaggle API and local `shasum`/`git` at the timestamp in §0.*
