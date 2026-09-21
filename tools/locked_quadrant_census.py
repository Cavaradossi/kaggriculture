"""S0 of CARD-LOCKED-QUADRANT-ASK-20260921: is the last quadrant a handle the plan can reach?

The shipped tape buys two of the three paid quadrants and never asks for the third, while sitting on
23 to 36 times its price (see tools/land_channel_precheck.py). Before building a chain on that ground
this census asks the four questions that could make the build pointless, and answers them on the
parent's own recorded seasons with no candidate involved:

  utilisation - of the land already unlocked, how many tiles ever hold a crop or a structure;
  reach       - how close the recorded units ever come to the locked quadrant;
  labour      - in the back half of the season, how many unit-turns submit nothing;
  season      - if the quadrant opened at the first funded step, how many days are left and which
                crops still yield inside them.

If the unlocked ground is already half idle, more land is not the constraint and the card closes here.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from kaggle_environments import make  # noqa: E402
from kaggle_environments.envs.kaggriculture.kaggriculture import CROPS, LAND_PRICES  # noqa: E402

TURNS_PER_DAY = 24
SEED_LAND_ROW = 265
QUADRANTS = ("NW", "NE", "SW", "SE")


def quadrant_of(x, y, size):
    half = size // 2
    return ("N" if y < half else "S") + ("W" if x < half else "E")


def manhattan(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def census(entry, opponent, seed):
    env = make("kaggriculture", configuration={"seed": seed, "episodeSteps": 720})
    env.run([str(entry), str(opponent)])
    steps = env.steps
    if len(steps) < 720:
        raise RuntimeError("seed %d stopped after %d steps" % (seed, len(steps)))
    size = len(steps[-1][0]["observation"]["farms"][0]["tiles"])
    locked_tiles = {(x, y) for y in range(size) for x in range(size)
                    if quadrant_of(x, y, size) == "SE"}
    worked = {q: set() for q in QUADRANTS}
    closest_to_se = None
    idle_back_half = 0
    unit_turns_back_half = 0
    funded_step = None
    for step in range(1, len(steps)):
        farm = steps[step][0]["observation"]["farms"][0]
        for y, row in enumerate(farm["tiles"]):
            for x, tile in enumerate(row):
                if tile is not None and tile != "LOCKED":
                    worked[quadrant_of(x, y, size)].add((x, y))
        units = [farm["farmer"], *farm["hands"]]
        if step >= 15 * TURNS_PER_DAY:
            action = steps[step][0].get("action") or {}
            verbs = [action.get("farmer"), *action.get("hands", [])]
            unit_turns_back_half += len(units)
            idle_back_half += sum(1 for verb in verbs
                                  if not verb or verb == ["PASS"])
        positions = [(int(u[0]), int(u[1])) for u in units if u]
        if positions:
            near = min(manhattan(p, tile) for p in positions for tile in locked_tiles)
            closest_to_se = near if closest_to_se is None else min(closest_to_se, near)
        if funded_step is None and step > SEED_LAND_ROW and float(farm["money"]) >= LAND_PRICES[2]:
            funded_step = step
    final = steps[-1][0]["observation"]["farms"][0]
    days_left = (len(steps) - 1 - (funded_step or 0)) // TURNS_PER_DAY
    return {
        "seed": seed,
        "quadrants_unlocked_at_end": sorted(final["unlocked_quadrants"]),
        "tiles_worked_per_quadrant": {q: len(worked[q]) for q in QUADRANTS},
        "tiles_available_per_quadrant": {q: sum(1 for y in range(size) for x in range(size)
                                                if quadrant_of(x, y, size) == q
                                                and quadrant_of(x, y, size) in final["unlocked_quadrants"])
                                        for q in QUADRANTS},
        "closest_any_recorded_unit_ever_came_to_the_locked_quadrant": closest_to_se,
        "first_funded_step_after_the_second_purchase": funded_step,
        "day_that_step_falls_on": None if funded_step is None else funded_step // TURNS_PER_DAY,
        "days_left_in_the_season": days_left,
        "crops_that_still_reach_first_yield": sorted(
            crop for crop, table in CROPS.items() if table["first_yield_day"] <= days_left),
        "unit_turns_in_the_back_half": unit_turns_back_half,
        "unit_turns_submitting_nothing_in_the_back_half": idle_back_half,
        "idle_share_back_half": round(idle_back_half / unit_turns_back_half, 4) if unit_turns_back_half else None,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--entry", type=pathlib.Path, default=ROOT / "main.py")
    parser.add_argument("--opponent", type=pathlib.Path, required=True)
    parser.add_argument("--seeds", type=int, nargs="+", required=True)
    parser.add_argument("--out", type=pathlib.Path)
    args = parser.parse_args()
    rows = [census(args.entry, args.opponent, seed) for seed in args.seeds]
    for row in rows:
        print("seed %(seed)s: worked/unlocked tiles %(tiles_worked_per_quadrant)s of "
              "%(tiles_available_per_quadrant)s | closest a unit ever came to SE: "
              "%(closest_any_recorded_unit_ever_came_to_the_locked_quadrant)s | funded day "
              "%(day_that_step_falls_on)s with %(days_left_in_the_season)s left, crops %(crops_that_still_reach_first_yield)s "
              "| idle share back half %(idle_share_back_half)s" % row)
    report = {"kind": "locked_quadrant_census", "card_id": "CARD-LOCKED-QUADRANT-ASK-20260921",
              "captured_at": dt.datetime.now(dt.timezone.utc).isoformat(),
              "source": "python tools/locked_quadrant_census.py --opponent %s --seeds %s"
                        % (args.opponent, " ".join(str(s) for s in args.seeds)),
              "episodes": rows,
              "note": "no candidate involved; this reads the shipped parent's own seasons. "
                      "Consumed seeds, so exploratory."}
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
