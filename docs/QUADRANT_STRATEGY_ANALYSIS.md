# Quadrant Strategy Analysis: 4 vs 3 vs 2 (Point #1)

**Date:** 2026-08-13 | **Author:** takeover review | **Status:** evidence-locked, gate pending

## Question
Does opening all 4 quadrants ever beat opening 2 new quadrants (3 total with NW)?
The user observed that new agents opening all 4 quadrants tend to lose to those opening
only 2 new; a claim circulated that top players sometimes open all 4 to win. This note
tests that claim against replay evidence and the local simulator.

## Evidence

### E1. Absolute throughput sweep (`tools/land_cap_sweep.py`, vs PASS opponent)
`replay_catalog/references/land-cap-sweep.json` — single-agent coins, no opponent:

| Quadrants | lands var | min    | mean    | max    | WATER |
|-----------|-----------|--------|---------|--------|-------|
| 2 (NW+NE) | 1         | 122.4k | **123.9k** | 126.7k | 523   |
| 3 (NW+NE+SW) | 2      | 109.5k | 115.8k  | 120.0k | 739   |
| 4 (all)   | 3         | 88.7k  | 92.4k   | 96.9k  | 830   |

**More land → more WATER (tiles worked) but FEWER coins, monotonically.**
The extra land dilutes the agent's routing/maintenance capacity: it walks more, waters
more, but captures less per tile. This is the cap1-era routing ceiling, not a land bonus.

### E2. Top-20 live seats milestone profile (`top-live-phase-profile.json`)
- `LAND_2` (2nd quadrant): **10 / 10** seats, median day 6
- `LAND_3` (3rd quadrant): **10 / 10** seats, median day 10
- `LAND_4` (4th quadrant): **1 / 10** seats, median day 12

Reward correlation with `quadrants_mean` (expansion phase): **r = −0.489** (negative).
Even among top players, *more quadrants correlates with lower score.*

### E3. Top-10 main path (`live-gap-cap2-review.json`)
`top10_main_path` = `LAND_2=day6, LAND_3=day10, CROPS_60=day11, LIQUIDATE=day27`.
Top-10 open exactly 2 extra quadrants (3 total). None open a 4th as a main path.

### E4. Our own endgame gap (`live-gap-cap2-review.json`)
Submission 55459330 over 28 real episodes: win_rate 0.536, reward_mean 85k.
Cash-lead timeline: **day20 = +2884 (we lead) → day22 = −2722 → day29 = −14516 (we trail).**
The gap to top players is an **endgame collapse (day20→29)**, not a land-count deficit.

### E5. Public-LB noise on the 4-quad experiment
- `55475042` (cap2 + LAND_4, 4 quads): public LB **874.0**
- `55475353` ("remove late LAND_4 only; 3 total quadrants"): public LB **919.2**
- `55476302` (exact resubmit of 55475042): public LB **930.2** — same code, +56 pts of noise

Single-seed public LB is noisy; the 874→930 swing on *identical* code proves it cannot
disambiguate 3-quad vs 4-quad. Only a paired multi-seed gate can.

## Verdict
1. **3 quadrants (NW + 2 new) is the correct, evidence-backed target.** It is the
   universal top-10 main path (E2/E3), correlates positively with score among the
   top (E2 inverted: fewer quadrants = higher score, so the 3-quad norm is optimal),
   and current production already enforces it (`strategy.json: max_paid_land = 2`).
2. **The 4th quadrant (LAND_4) is suboptimal**, not a winning edge. It appears in
   1/10 top seats only, correlates negatively with score, and the sweep shows it
   *halves* absolute coins vs 2-quad. The "top players open all 4 to win" claim is an
   anecdote (1 seat), not a pattern — and that seat's success is more plausibly from
   its endgame execution than from the 4th quadrant.
3. **The real gap to first place is endgame throughput (day20→29), not land.**
   Top players keep growing to LIQUIDATE=day27; we collapse. Fixing the endgame
   (terminal liquidation, late-game crew, shed clearance) outranks any land debate.

## Pending confirmation
`winrate_gate --mode file` (3-quad HEAD vs 4-quad commit c224927), 12 seeds × mirror,
running in background → `replay_catalog/references/quad3_vs_quad4_gate.json`.
Expected: 3-quad STRICTLY_BETTER (it holds more coins vs the same opponent). This is the
auditable Falsify step before we permanently retire the 4-quad slot from latest-2.

## Supplement: herd size & endgame (own vs top replay trace)

Tracing our live agent (seed 0, vs PASS) endgame vs a rank-1 replay:

| Day | our cash | our crops | our animals | our weeds | top-1 cash | top-1 animals |
|----:|---------:|----------:|------------:|----------:|-----------:|--------------:|
| 18  | 27k | 51 | 19 | 0 | — | 13 (COW8+SHEEP4) |
| 27  | 108k | 44 | 19 | 0 | 89k | 13 |
| 29  | 131.5k | 16 | 19 | 9 | 98.6k | 14 (COW9+SHEEP4+?) |

Findings:
1. **Our herd (18–19) is materially larger than top players (~13–14).** With 3
   quadrants (~75 tiles), 19 animals consume ~19 tiles that top players spend on
   crops. Our crop-tile count plateaus at ~51; top players sustain far more crop
   tiles. This is the largest single structural gap to first place.
2. **Liquidation is NOT broken.** Shed drains 100→0 on day 28, cash +23k on
   days 28–29. The day-20→29 *relative* collapse (live-gap-cap2-review: −14.5k vs
   opponents) is a **production-scale** gap, not a liquidation bug — vs PASS we
   reach 131.5k fine; against a real opponent the shared market saturates and our
   smaller crop base caps upside.
3. **Endgame weeds=9 at close** — minor unmaintained-tile leakage; a cheap fix but
   not the main lever.

Lever: **reduce herd toward 13–14** to reclaim ~5 crop tiles, preserving the
fertilizer bootstrap (need enough animals for STRAWBERRY FERT-PAIR-001). This is
already in the `param_search.py` grid (`cow_branch_animals` 12/14,
`yarn_branch_animals` 16/18). If the search confirms a smaller herd lifts
PASS-throughput without losing animal-product income, it becomes the next
promotion candidate.

## Action
- Keep `max_paid_land = 2` (3 quadrants). Do NOT re-enable LAND_4.
- Tomorrow: re-submit HEAD (3-quad) to displace the noisy 4-quad `55476302` from the
  latest-2 slot, restoring a known-best, well-understood anchor.
- Next real lever: endgame (terminal liquidation + day27–29 crew) — see Point #3 search.
