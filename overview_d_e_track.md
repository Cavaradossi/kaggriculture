# D/E-Track Implementation — Summary

Implemented the takeover D/E acceptance items for the Kaggriculture agent. All
new strategic layers ship **default-OFF** and remain OFF after a BLUEPRINT
double-gate run; no submission was made (C-2 honored).

## What was built

**Orthogonal strategy-flag layer (replaces using the degrade ladder as a home)**
- `src/agent/strategy.py` + `params/strategy.json` — three flags
  (`market_impact`, `e6_consumer`, `meta_control`), all default `false`.
  The degrade ladder's exact 4-rung order is pinned by a test, so new layers
  use this separate gate instead of becoming rungs.

**D-track strategic layers**
- `src/agent/e6_consumer.py` (L3): shift WHEAT/MELON tiles when opponent is a
  net WHEAT *buyer*; hold our WHEAT sales when opponent is net *selling*
  (dumping). Pure + testable; `force=True` keeps the legacy `E6_ENABLED` A/B
  harness working.
- `src/agent/market_impact.py` (L2): throttle per-product sell cadence when the
  shared market book is glutted (price-coordination).
- `src/agent/meta_controller.py` (L4): lead/lag risk calibration by money
  lead/lag.

**Integration**
- `planner_day.decide` — **fixed a dead-code bug**: the L3/L4 consumer block
  sat *after* the `return`, so it never executed. Now binds `plan`, applies
  L3 then L4, then returns. `E6_ENABLED` constant kept `False` (pinned by
  `test_experiment_decisions.py`).
- `market_planner.build_market_orders`, `policy._compose`, `lib/prices.market_i0`
  wired to L2/L3.
- `tools/boundary_scan.py` §4 LAYER table extended so the gate passes
  (`strategy`→0, the three decision modules→2).

**E-track operational tools**
- `tools/retain_replays.py` (E1): Hot/Warm/Cold retention; dry-run by default,
  `--apply` only gzips Cold raw, refuses paths outside `replay/`.
- `tools/submit_rotation.py` (E2): advisory-only 5-slot rotation planner; never
  calls the Kaggle API (C-2). Warns on two experimental slots in a row (G2).
- `tools/sync_submission_replays.py` (E3): exponential backoff + jitter on
  transient 5xx/timeout/connection errors; raises immediately on 4xx/auth.

**Tests**
- `tests/t2_ledger/{test_e6_consumer,test_market_impact,test_meta_controller}.py`
- `tests/t0_contract/test_tools_e1_e2.py`

## Validation
- Full suite: 380 passed; boundary scan OK; `HEALTHY_SEED0_REWARD=69723.0`
  anchor unchanged (new layers inert when OFF).
- BLUEPRINT double gate (`tools/run_replay_pool.py`, 24 runs/layer), evidence in
  `src/agent/experiments/results/d_track_gate.json`:
  - baseline mean 56278.83 / min 42945.0
  - **market_impact**: mean −737.8, min −1007.0 → FAIL → stays OFF
  - **e6_consumer**: mean −655.9, min −910.0 → FAIL → stays OFF
  - **meta_control**: identical to baseline (harness supplies no `opp_money`, so
    it is a vacuous pass) → stays OFF

## Follow-ups
- L2/L3 regress the broad frozen pool (consistent with E6's prior
  `no_reward_uplift` closure). To promote, run an *opponent-specific* paired
  gate that shows uplift against the exact opponent the layer defends against.
- L4 needs a gate where `opp_money` is actually observed (e.g. vs a known
  opponent) before its risk/safe branches can be exercised and promoted.
- No submission performed; flip any flag ON only after its targeted gate passes.
