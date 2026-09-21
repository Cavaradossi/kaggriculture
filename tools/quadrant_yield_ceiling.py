"""G1b funding gate for CARD-LOCKED-QUADRANT-ASK-20260921: what is one worked tile of the last
quadrant actually worth, with the yield coming from the engine's own code and not from arithmetic.

The G1a control showed buying the ground and doing nothing on it costs a mean of 7,992 coins (the
4,000 price plus what the tape's own later commitments lose), so a chain has to beat that before it is
worth building. This asks the engine the two questions that decide it:

  units - plant the crop at the day the purchase lands, water every turn the crop accepts water,
          cut whenever a harvest is available, and count what reaches the knapsack over the rest of
          the season, driven by _apply_unit_action and _daily_refresh_plants themselves;
  coins - multiply by the price the parent's own season realised for that product, read off the coin
          recorder rather than assumed.

Both numbers are per tile, so the ceiling for the quadrant is 25 times the best of them, less the seed
cost. If that does not clear the collateral with room for the walking and hiring the chain needs, the
card stops before anybody writes a scheduler.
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

from kaggle_environments.envs.kaggriculture import kaggriculture as kg  # noqa: E402

BOARD = 10
TPD = 24
TILES_IN_A_QUADRANT = 25
LAST_DAY = 29


def season_of_one_tile(crop, start_day, seed_price, realised_price):
    """Run a single unit standing on a single tile through the rest of the season, engine-first."""
    farm = kg._new_farm(BOARD, 100_000)
    farm["unlocked_quadrants"] = ["NW", "NE", "SW", "SE"]
    for y in range(BOARD):
        for x in range(BOARD):
            farm["tiles"][y][x] = None
    private = kg._new_private()
    private["seeds"][crop] = 40
    kg._set_farmer_position(farm, 0, (7, 7))

    def act(action, day):
        kg._apply_unit_action(farm, private, 0, action, BOARD, day, TPD)

    knapsack = 0
    cuts = 0
    planted = False
    table_max_yield = kg.CROPS[crop]["max_yield"]
    for day in range(start_day, LAST_DAY + 1):
        if not planted:
            act(["PLANT", crop], day)
            planted = isinstance(farm["tiles"][7][7], dict)
            if not planted:
                break
        tile = farm["tiles"][7][7]
        if not isinstance(tile, dict):
            break
        tile["watered_today"] = False
        act(["WATER"], day)
        kg._decay_plants(farm, day * TPD)
        kg._daily_refresh_plants(farm, day + 1, TPD)
        tile = farm["tiles"][7][7]
        if not isinstance(tile, dict):
            continue
        full = tile.get("yield_units", 0) >= table_max_yield
        ongoing = kg.CROPS[crop]["ongoing"]
        # A one-time crop stops gaining when its window closes and is then uprooted, so the cut is due
        # at that point rather than at the cap. An ongoing crop regrows, so its cap is what matters.
        window_closed = (not ongoing) and day >= start_day + kg.CROPS[crop]["max_yield_day"]
        last_day = day == LAST_DAY
        if not (window_closed or (ongoing and full) or last_day):
            continue
        before = sum(private["inventories"][0].values())
        act(["HARVEST"], day)
        gained = sum(private["inventories"][0].values()) - before
        if gained > 0:
            cuts += 1
            knapsack += gained
            # A cut one-time crop leaves an empty tile; the honest ceiling replants it the next turn.
            planted = False
        # carry one load to the shed each time the knapsack has something, then empty it
        if private["inventories"][0].get(crop, 0) > 0:
            kg._set_farmer_position(farm, 0, (4, 4))
            act(["DROP"], day)
            kg._set_farmer_position(farm, 0, (7, 7))
    return {"crop": crop,
            "units_per_tile": knapsack,
            "cuts": cuts,
            "seeds_spent": 40 - private["seeds"][crop],
            "coins_per_tile_before_labour": round(knapsack * realised_price, 0),
            "seed_cost_per_tile": seed_price}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--start-day", type=int, default=12,
                        help="the day G1a put the purchase on")
    parser.add_argument("--prices", type=json.loads, default=None,
                        help='realised coins per unit, e.g. {"WHEAT": 39.8}; from a recorded season')
    parser.add_argument("--out", type=pathlib.Path)
    args = parser.parse_args()

    # Coins per unit the shipped parent itself realised, divided out of its own filled-unit counts on
    # seed 6296 in src/agent/experiments/results/endgame_clip_release_20260921/attribution.json
    # (wheat 12,143 / 305, carrot 6,586 / 84, melon 14,855 / 72, strawberry 52,999 / 249). Tomato is
    # absent there because the tape sells none, so it is priced nowhere and is reported unpriced.
    realised = args.prices or {"WHEAT": 39.8, "CARROT": 78.4, "MELON": 206.3, "STRAWBERRY": 212.9}
    rows = []
    for crop, table in kg.CROPS.items():
        if crop not in realised:
            print("%-11s no price measured on the parent's own season, ceiling not claimed" % crop)
            continue
        row = season_of_one_tile(crop, args.start_day, table["seed"], realised[crop])
        row["coins_per_tile_net_of_seed"] = round(
            row["coins_per_tile_before_labour"] - table["seed"], 0)
        row["quadrant_ceiling_before_labour"] = round(
            row["coins_per_tile_net_of_seed"] * TILES_IN_A_QUADRANT, 0)
        rows.append(row)
        print("%-11s %3d units/tile in %2d cuts | %8.0f coins/tile | quadrant %9.0f"
              % (crop, row["units_per_tile"], row["cuts"], row["coins_per_tile_net_of_seed"],
                 row["quadrant_ceiling_before_labour"]))
    best = max(rows, key=lambda row: row["quadrant_ceiling_before_labour"])
    report = {"kind": "locked_quadrant_yield_ceiling",
              "card_id": "CARD-LOCKED-QUADRANT-ASK-20260921",
              "captured_at": dt.datetime.now(dt.timezone.utc).isoformat(),
              "source": "python tools/quadrant_yield_ceiling.py --start-day %d" % args.start_day,
              "purchase_day": args.start_day, "realised_prices_used": realised,
              "per_crop": rows, "best_crop": best["crop"],
              "best_quadrant_ceiling": best["quadrant_ceiling_before_labour"],
              "collateral_to_beat_from_g1a": 7992,
              "note": "yields come from the engine's own PLANT/WATER/HARVEST and daily refresh code on "
                      "a synthetic single-tile farm, so no arithmetic here can drift from the version; "
                      "prices are the parent's realised per-unit coins, not catalogue values. Watering "
                      "assumes one turn per tile per day and no walk, so this is a ceiling, not a plan."}
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"best": best["crop"], "quadrant_ceiling": best["quadrant_ceiling_before_labour"],
                      "must_beat": 7992}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
