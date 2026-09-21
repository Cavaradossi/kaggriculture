"""S0 of CARD-HERD-FEEDING-TOUR-20260921: how much of the plan's own animal care is thrown away.

The census found the shipped plan loses no animals (17 placed, none escape) while feeding each one on
only about 40% of its animal-steps - enough to never miss two day rolls in a row, not enough to feed
every day. The engine's rule makes that a production question rather than a survival one
(`kaggriculture.py:805-836): a day on which an animal is both fed and cared banks
`pending_care_bonus + 1`, and that bonus is added to the yield only on a scheduled production day when
the animal is fed at that moment - `bonus = tile.pop(...) if tile["fed_today"] else 0`. A bonus earned
the day before an unfed production day is therefore carried, and one earned after the last production
day is simply lost.

This reads those fields straight off the tiles in the recorded season and counts, per species:
production events, how many of them consumed a banked bonus, how many bonuses were banked, and how
many were still sitting on the tile at the end. Bonuses not consumed are units of milk, wool or egg
the plan paid labour for and never collected.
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
from kaggle_environments.envs.kaggriculture.kaggriculture import ANIMALS  # noqa: E402

from tools.market_cash_recorder import recording  # noqa: E402

TURNS_PER_DAY = 24


def animal_tiles(step_state):
    """Living animals with their board position.

    Keyed by position and not by object identity: every recorded step holds its own snapshot of the
    tiles, so two steps never share an object.
    """
    tiles = step_state["observation"]["farms"][0]["tiles"]
    return [(x, y, tile) for y, row in enumerate(tiles) for x, tile in enumerate(row)
            if isinstance(tile, dict) and "animal" in tile]


def census(entry, opponent, seed):
    with recording() as rows:
        env = make("kaggriculture", configuration={"seed": seed, "episodeSteps": 720})
        env.run([str(entry), str(opponent)])
    steps = env.steps
    if len(steps) < 720:
        raise RuntimeError("seed %d stopped after %d steps" % (seed, len(steps)))
    sold = {}
    for _step, seat, op, item, _coins, committed in rows:
        if seat == 0 and op == "SELL" and committed:
            sold[item] = sold.get(item, 0) + 1
    totals = {}
    flags = {}
    yield_at_roll = {}
    species_of = {}
    for step in range(1, len(steps)):
        day = (step - 1) // TURNS_PER_DAY
        for x, y, tile in animal_tiles(steps[step][0]):
            position = "%d,%d" % (x, y)
            species = tile["animal"]
            species_of[position] = species
            state = totals.setdefault(species, {"production_events": 0, "events_with_bonus": 0,
                                                "bonus_units_collected": 0, "bonus_banked": 0,
                                                "units_yielded": 0, "fed_days": 0, "cared_days": 0,
                                                "animal_days": 0})
            # fed_today and cared_today are cleared at the day roll, so a single sample per day would
            # read nothing but False. The flag is taken if it is set at any point inside the day.
            mark = flags.setdefault((position, day), [False, False, 0])
            mark[0] = mark[0] or bool(tile.get("fed_today"))
            mark[1] = mark[1] or bool(tile.get("cared_today"))
            mark[2] = max(mark[2], int(tile.get("yield_units") or 0))
            if position in yield_at_roll and yield_at_roll[position][0] == day:
                continue
            previous = yield_at_roll.get(position)
            yield_at_roll[position] = (day, int(tile.get("yield_units") or 0),
                                        int(tile.get("pending_care_bonus") or 0))
            if previous is None or previous[0] == day:
                continue
            gained = int(tile.get("yield_units") or 0) - previous[1]
            if gained > 0:
                state["production_events"] += 1
                state["units_yielded"] += gained
                if gained > 1:
                    state["events_with_bonus"] += 1
                    state["bonus_units_collected"] += gained - 1
    for (position, day), (fed, cared, _yield) in flags.items():
        species = species_of[position]
        state = totals[species]
        state["animal_days"] += 1
        state["fed_days"] += int(fed)
        state["cared_days"] += int(cared)
        state["bonus_banked"] += int(fed and cared)
    for species, state in totals.items():
        state["left_on_the_tiles"] = sum(bonus for position, (day, units, bonus)
                                         in yield_at_roll.items() if species_of[position] == species)
        state["bonus_collected_share"] = round(state["bonus_units_collected"]
                                               / max(1, state["bonus_banked"]), 3)
    # A known-answer pair: what the tiles accrued here has to show up as what the engine sold there.
    # They differ by shed overflow and by when the tape chooses to sell, but a census that reports no
    # accrual while the recorder reports hundreds of units is broken, and that is the failure this
    # lane has already been caught by twice.
    accrued = {ANIMALS[species]["product"]: totals[species]["units_yielded"] for species in totals}
    return {"seed": seed, "by_species": totals, "units_accrued_on_the_tiles": accrued,
            "units_sold_by_the_engine": {product: sold.get(product, 0) for product in accrued}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--entry", type=pathlib.Path, default=ROOT / "main.py")
    parser.add_argument("--opponent", type=pathlib.Path, required=True)
    parser.add_argument("--seeds", type=int, nargs="+", required=True)
    parser.add_argument("--out", type=pathlib.Path)
    args = parser.parse_args()
    episodes = [census(args.entry, args.opponent, seed) for seed in args.seeds]
    for episode in episodes:
        print("seed %s known-answer pair: accrued %s | engine sold %s"
              % (episode["seed"], episode["units_accrued_on_the_tiles"],
                 episode["units_sold_by_the_engine"]))
        for species, state in sorted(episode["by_species"].items()):
            print("seed %s %-5s animal-days %4d | fed %4d cared %4d bonus banked %4d | "
                  "production events %3d, units %3d, of which from bonus %3d (%.0f%% of banked)"
                  % (episode["seed"], species, state["animal_days"], state["fed_days"],
                     state["cared_days"], state["bonus_banked"], state["production_events"],
                     state["units_yielded"], state["bonus_units_collected"],
                     100 * state["bonus_collected_share"]))
    report = {"kind": "herd_care_bonus_census", "card_id": "CARD-HERD-FEEDING-TOUR-20260921",
              "captured_at": dt.datetime.now(dt.timezone.utc).isoformat(),
              "source": "python tools/herd_care_bonus_census.py --opponent %s --seeds %s"
                        % (args.opponent, " ".join(str(s) for s in args.seeds)),
              "engine_rule": "a fed and cared day banks pending_care_bonus +1; it is added to the yield "
                             "only on a scheduled production day on which the animal is fed at that "
                             "moment (kaggriculture.py:805-836)",
              "episodes": episodes,
              "note": "fields read straight off the tiles in the shipped plan's own recorded seasons; "
                      "no candidate involved. Consumed seeds, so exploratory."}
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
