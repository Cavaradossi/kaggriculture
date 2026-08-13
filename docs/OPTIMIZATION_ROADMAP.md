# Optimization Roadmap to Championship (2026-08-13)

> Consolidated state for the marathon optimization push. Self-contained so a
> compressed/future context can resume without re-reading everything.

## 1. Competitive state (live)
- **latest-2** = `{55476302 (930.2), 55475353 (919.2)}` — both cap2-family, 3-quadrant.
- Oldest anchor `55455634` (FERT-PAIR-001, 808.3) is excluded; it is dominated.
- **Today's submission count is exhausted** (user-confirmed). Prepare candidates;
  submit tomorrow manually (sandbox blocks auto-upload).
- Submission caps seen: `numToday:5, numTotal:17`.

## 2. The four points + status
1. **4 vs 3 quadrants** — VERDICT: 3 quadrants optimal. Evidence:
   `land-cap-sweep` (4q=92k < 3q=116k < 2q=124k absolute coins);
   `top-live-phase-profile` (LAND_4 only 1/10; quadrants r=−0.49 vs reward);
   top-10 path = LAND_2@6 + LAND_3@10 (exactly 3). `strategy.json` already
   enforces `max_paid_land:2`. 4-quad slot (`55475042`→`55476302`) sits in latest-2
   on public-LB noise only. → See `docs/QUADRANT_STRATEGY_ANALYSIS.md`.
2. **Graph-based policy miner** — REVIVED. `tools/policy_graph.py` now extracts
   the top-player `(state→intent)` consensus (10 winner seats, 195 states). The
   "behavioral twin" finding holds: we largely mirror top players; divergences are
   subtle (late-game over-planting WHEAT / mid-game SELL FERTILIZER). A full
   self-vs-top divergence table is being generated (`policy_graph_div.json`, bg
   `cVJVpC`). Tool persists `self_consensus` so the diff is reproducible.
3. **"Force" brute-force search** — IN PROGRESS. `tools/param_search.py` screens
   the cap2 bundle by PASS-throughput, `tools/stage2_verify.py` promotes survivors
   through the REAL winrate_gate (BLUEPRINT double gate). **Critical blind spot
   fixed**: the running search (`V4tl0T`) used `DEFAULT_GRID` which swept
   `cow_branch_animals` but NOT `yarn_branch_animals` down from 18 — yet production
   runs the YARN branch (YARN_STORE shop). So the dominant herd lever was missed.
   Corrected grid is `grid_herd_fix.json` + `run_search_herd.sh` (run AFTER V4tl0T).
   → See `docs/HERD_SIZE_LEVER.md`.
4. **Long autonomous runs** — active: `V4tl0T` (search), `TljjLi` (herd sweep),
   `cVJVpC` (divergence), `RUgPNY` (stage2 e2e smoke). Commit at milestones.

## 3. The #1 lever: herd size
- **Gap**: we run **18–19 animals**, top-1 hold **~13–14**. ~5 surplus animals
  eat ~5 crop tiles → proximate cause of the **day-20→29 relative collapse**
  (`live-gap-cap2-review`: lead +2884 @d20, trail −14516 @d29).
- **Control**: `planner_day._staged_animal_targets` (planner_day.py:278-299).
  Yarn branch (active when YARN_STORE unlocked): `yarn_branch_animals` default 18
  → 18 animals. Cow branch (only when yarn shop absent): `cow_branch_animals`.
- **Test**: `TljjLi` sweeps `yarn_branch_animals ∈ {12,14,18}` + baseline, seeds
  0,1,2, reporting throughput AND endgame herd. Expected: 13–14 lifts crop-tile
  count and (net of less fertilizer) raises throughput.

## 4. Promotion pipeline (every change must pass)
```
herd_sweep / param_search  →  stage2_verify (winrate_gate vs real opponents)
   →  STRICTLY_BETTER (Wilson CI low>0.5 AND no mean/min regression)
   →  public-LB non-regression (D12: gate ≠ LB)
   →  write strategy.json staged_cap2 params  →  manual kaggle submit tomorrow
```
`stage2_verify.py` reuses `winrate_gate` machinery, injects combos IN MEMORY via
`strategy.temporary_overrides` (no disk mutation). Modes: `pool` (frozen, 6 eps),
`file` (opponent agent files), `live` (top-live replay pool).

## 5. Key code references
- `src/agent/planner_day.py:278-299` `_staged_animal_targets` (herd control).
- `src/agent/planner_day.py:267-275` `_animal_target` (non-staged cap 13).
- `src/agent/constants.py` `HANDS_PER_DAY=10` (interior optimum, measured).
- `src/agent/params/strategy.json` `staged_cap2:true, max_paid_land:2`.
- `src/agent/strategy.py:235` `temporary_overrides` (in-memory injection hook).

## 6. Next actions (gated on background notifications)
- `TljjLi` done → read `herd_sweep.json`; if 13–14 beats 18, craft single-survivor
  json and run `stage2_verify --mode live` to confirm STRICTLY_BETTER.
- `V4tl0T` done → note its survivors are INCOMPLETE (missing yarn lever); do not
  promote them alone.
- `cVJVpC` done → extract concrete (state→intent) divergences; pick 1–2 safe,
  high-share ones as candidate overrides.
- After V4tl0T → launch `run_search_herd.sh` (corrected grid, yarn in range).
- Tomorrow → promote best STRICTLY_BETTER survivor, LB-check, give submit command.

## 7. Guardrails (BLUEPRINT red lines)
- `gate ≠ LB`: winrate_gate pass alone is NOT submittable; check public LB.
- latest-2 must always hold ≥1 known-best 3-quadrant agent.
- All strategy layers stay OFF unless STRICTLY_BETTER + no LB regression.
- ONLINE: zero assert / zero network / zero disk write.
