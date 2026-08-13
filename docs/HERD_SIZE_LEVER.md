# Herd-Size Lever Discovery (2026-08-13)

## TL;DR
The single biggest identified gap between our agent and top-1 players is **herd
size**: we run **18–19 animals**, top players hold **~13–14**. That ~5-animal
surplus consumes ~5 crop tiles (each animal = 1 structure + 1 feed/wheat tile of
opportunity cost), which is the proximate cause of the **day-20→29 relative
collapse** (`live-gap-cap2-review`: we LEAD +2884 at day 20 but TRAIL −14516 at
day 29). The control parameter is **`yarn_branch_animals`**, NOT `cow_branch_animals`.

## Mechanism (verified in code)
`planner_day._staged_animal_targets(state, params)` (planner_day.py:278-299)
has two branches selected by `yarn = "YARN_STORE" in state.unlocked_shops()`:

- **yarn branch** (town YARN_STORE shop unlocked — true for most of the game):
  `total = 12 (day<11) / 14 (day 11) / yarn_branch_animals(default 18) (day>=12)`
  → `{"COW":6, "SHEEP": max(4, total-6)}` → **18 animals** at steady state.
- cow branch (only when YARN_STORE NOT unlocked): `total = 12 / cow_branch_animals(default 14)`.

Production config (`strategy.json`): `staged_cap2=true`, so `_staged_animal_targets`
IS the active path. The yarn branch dominates because the YARN_STORE town shop is
unlocked across most days. **Endgame trace confirmed herd = 18–19**, matching the
yarn branch's 18 exactly → the yarn branch is the live one.

## Critical blind spot in the running search
`tools/param_search.py`'s `DEFAULT_GRID` swept `cow_branch_animals ∈ {12,14}` but
**only `yarn_branch_animals ∈ {18}`** — i.e. it tested the branch our agent does
NOT predominantly use, and never swept the yarn herd *down* toward 13–14. So the
survivors from the running search (V4tl0T) are **incomplete**: they may tune land
days / strawberry caps / feed batch correctly, but they leave the dominant herd
lever at its worst value (18).

## Pending confirmation
`tools/herd_sweep.py` (background `TljjLi`) sweeps
`yarn_branch_animals ∈ {12,14,18}` + baseline, seeds 0,1,2, reporting BOTH
throughput (vs PASS) and resulting endgame herd. Expected: reducing to 13–14 lifts
crop-tile count and (net of less fertilizer) raises throughput. Result lands in
`replay_catalog/references/herd_sweep.json`.

## Action
1. Once `TljjLi` confirms the optimal `yarn_branch_animals`, fold it into the
   corrected grid `replay_catalog/references/grid_herd_fix.json`
   (`yarn_branch_animals ∈ {12,14,16,18}`) and run the full "force" search
   (`run_search_herd.sh`) — this time with the lever actually in range.
2. Verify the single herd fix via `tools/stage2_verify.py` (winrate_gate, real
   opponents) before any promotion.
3. Promote only if `STRICTLY_BETTER` (Wilson CI low > 0.5 AND no mean/min
   regression vs production baseline) AND public LB does not regress (D12).
