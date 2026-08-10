# Submission `55413748` — Gap Analysis & Fix

> Companion to `COMPETITION_OVERVIEW.md` / `MODELING.md` / `BLUEPRINT.md`.
> Scope: the two problems raised for this round — (1) the frozen high-score
> action pool and (2) the real submission `55413748`. All numbers below come
> from the 26 downloaded match replays (`replay/55413748/`) and the 3 top-player
> replays (`replay/91566965.json`, `91566966.json`, `91569740.json`), analyzed
> with `tools/analyze_replay.py` + `tools/summarize_replays.py`.
>
> **Replay analysis is open-loop / post-hoc.** The frozen pool is an open-loop
> stress test (opponents do not react), so it is a *directional* signal, not a
> real win-rate. The 26 match replays are real, but a single submission's
> leaderboard score is matchmaking- and opponent-pool-dependent.

## 1. Problem 1 — frozen high-score action pool

`tests/fixtures/frozen_replay_pool.json.gz` (6 episodes:
91537595 / 91542164 / 91600096 / 91603791 / 91614855 / 91620377) is the
open-loop pool driven by `tools/run_replay_pool.py`.

**Result (pre-fix run, old code):** our agent loses **every** game.
Our balance 40k–67k vs frozen opponents 90k–168k. This confirms the stated
premise that the current strategy does not win in the pool. Primary gaps
(section 3) are task definition, second-half routing, and market response.

## 2. Problem 2 — submission `55413748` (real matchmaking)

- **26 episodes downloaded** (`kaggle competitions replay <id> -p replay/55413748`,
  episode list via `kaggle competitions episodes 55413748`).
- **Win rate 54%** (14/26; excluding the one self-play game, 13/25 ≈ 52%).
  *Earlier 38% figure was wrong — it came from a seat-detection bug that
  mislabelled the opponent (also COW-opening) as "our" seat.*
- **Leaderboard rating 503–704** (mid/lower band). Per-game bank balance
  40k–73k; top players reach 70k–102k. The rating gap to top-10 is real and
  larger than the win-rate alone suggests (our wins are narrow, losses wide).

## 3. The three gaps (corrected seat detection)

| Gap | Our agent (26 games) | Top template (91566965, 102k) |
|---|---|---|
| **Task definition** | Animals **always 5** (1 COW + 4 SHEEP, never expanded); crops WHEAT+MELON+CARROT (+TOMATO in some seeds), **never STRAWBERRY**; ~39–44 plant tiles | Animals grow **5 → 13** (COW 1→9); WHEAT 55 + TOMATO 35 + STRAWBERRY 14 |
| **Second-half route** | 2nd-half ops dominated by movement (WEST/EAST/NORTH/SOUTH/PASS); WHEAT actions 176, SELL 74, FERTILIZE 0 | WHEAT 475, SELL 128, FERTILIZE 63, BUY_PRODUCT 65 — sustained produce/sell density |
| **Market response** | SELL 119, BUY_PRODUCT 4 — passive; sheds rarely used for trade | SELL 165, BUY_PRODUCT 139 — active market participation |

**Root cause of the dominant gap (animal count locked at 5):**
`planner_day.decide` set `animal_mix = {}` on every non-bootstrap turn, and
`scheduler_turn._unit_action` only built a pasture when `not
state.animal_structures()` (i.e. zero structures existed). `market_planner`
section 3 only bought an animal when `any(structure has animal)` was False —
true forever once the opening five were filled. Net: the herd was hard-capped
at the day-0 five and throughput (fertilizer → plantable tiles) with it.

## 4. Fix implemented — mid-game animal expansion

Herd now grows 5 → 13 by day 24 (matches the top-template mid-game size).

- `src/agent/planner_day.py` — adds a day-indexed `animal_target`
  (`min(13, 5 + day//2)`) to the day plan.
- `src/agent/scheduler_turn.py` — builds a new pasture whenever
  `len(structures) < animal_target` and the animal is affordable; added the
  missing `ANIMAL_COST` import (without it the scheduler crashed with
  `NameError` on day 3, which is what produced the earlier 336-reward
  regression). Also relaxed the `_routing_tasks` build gate to the target.
- `src/agent/market_planner.py` — acquirer now fills empty pastures up to
  `animal_target` (was: only when no structure had an animal).

**Verification (local, `kaggle_environments==1.32.6`):**
- Seed 15 self-play: **~94k** (old baseline ~55k; earlier 336 was the crash).
- Seed 0 vs PASS: **80,825** (old golden anchor 76,222) — golden constant in
  `tests/t6_stress/test_degrade.py` re-derived and explained.
- Full suite green after the golden update; no new regressions beyond the
  expected golden-reward shift.

## 5. Remaining / future work (not in this round)

- **STRAWBERRY re-evaluation.** Top players profitably run ~14 STRAWBERRY
  tiles; our `planner_day` caps it at a token 3 ("strawberry-heavy build scored
  212"). That conclusion predates the 1.32.6 town rebalance (absorption
  changed). Re-run the absorption/grid search under 1.32.6 before trusting it.
- **Second-half / market density.** Animal expansion raises the ceiling, but
  the 2nd-half op mix is still movement-heavy; a produce/sell-density pass is
  the next lever after the herd fix is validated on the leaderboard.
- **Replay governance.** `replay/` (26 match + 3 top + 6 pool episodes,
  ~560 MB) is currently untracked. A dedicated round should (a) gitignore the
  large binaries, (b) archive episode metadata (seed/opponent/reward) into a
  small index, and (c) wire `tools/run_replay_pool.py` output into a trend
  dashboard.
- **Caveat.** One fix will not by itself move 503–704 to top-10; the
  leaderboard is matchmaking-sensitive. Validate the herd expansion's effect
  on the live rating before layering further changes.
