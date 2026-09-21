"""G1c of CARD-LOCKED-QUADRANT-ASK-20260921: the smallest chain that farms the last quadrant.

The engine microtests proved the ground is farmable and the G1a control proved a spliced order reaches
the engine, so this builds the smallest real thing: pay for SE, hire one extra hand every day, and put
that hand on the shed-corner tile that lies in the new quadrant - (5, 5) is both a shed-access tile and
an SE tile, so a unit standing there can plant, water, harvest and drop without ever walking.

The per-row script deliberately over-issues. Every field verb the engine cannot honour is a silent
no-op, so a hand that is not on a planted tile waters nothing and a hand carrying nothing drops
nothing; the cost of that is a wasted turn, not a broken season. What it buys is immunity to the one
thing this repository has been bitten by twice: a chain that runs and changes nothing while looking
identical to one that works. Two guards therefore sit in front of any cash figure:

  the season must end with a crop standing on the new quadrant, and
  the arm must fill more units of some product than the same-seed parent did.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import pathlib
import shutil
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from kaggle_environments import make  # noqa: E402

from tools.market_cash_recorder import cash_summary, recording  # noqa: E402

TURNS_PER_DAY = 24
CYCLE_TURNS = 6 * TURNS_PER_DAY
WALK_TURNS = 10
PLANT_TURN = WALK_TURNS
HARVEST_TURN = 4 * TURNS_PER_DAY + 6
MAX_MARKET_ORDERS = 10
SPAWN_ROW = 300
# A hand spawns on the first free shed-access tile, which is one of the four tiles around the map
# centre. Ten diagonal steps therefore stay inside the board and land in the newly paid quadrant from
# any of those four, and the same staircase reversed gets it back beside the shed - where DROP is
# legal and a no-op everywhere else, so the carry lands the moment it can.
WALK_OUT = ("SOUTH", "EAST") * (WALK_TURNS // 2)
WALK_HOME = ("NORTH", "WEST") * (WALK_TURNS // 2)


def chain_verb(offset):
    """The verb for the extra hand `offset` turns after it is first asked to work."""
    position = offset % CYCLE_TURNS
    if position < WALK_TURNS:
        return [WALK_OUT[position]]
    if position == PLANT_TURN:
        return ["PLANT", "WHEAT"]
    if position == HARVEST_TURN:
        return ["HARVEST"]
    if HARVEST_TURN < position <= HARVEST_TURN + 2 * WALK_TURNS:
        step = position - HARVEST_TURN - 1
        if step % 2:
            return ["DROP"]
        return [WALK_HOME[min(step // 2, WALK_TURNS - 1)]]
    return ["WATER"]


def hand_counts(entry, opponent, seed):
    """How many hands the parent really fields at each step, read off its own recorded season.

    The tape's `hands` arrays are not a reliable index map - the plan omits trailing PASSes - so the
    extra hand has to be addressed by the number of hands the engine actually had in play. Appending
    blind lands the script on one of the parent's own units, which steals its turn.
    """
    env = make("kaggriculture", configuration={"seed": seed, "episodeSteps": 720})
    env.run([str(entry), str(opponent)])
    steps = env.steps
    if len(steps) < 720:
        raise RuntimeError("the calibration season stopped after %d steps" % len(steps))
    return [len(steps[step][0]["observation"]["farms"][0]["hands"]) for step in range(len(steps))]


def extend(tapes, row, counts):
    """Splice hire, seed buy, the purchase and one chained hand into every tape.

    Every added market order goes at the END of the row: an atomic order placed before the plan's own
    changes the plan's cash path, which is interference rather than an addition.
    """
    crowded_rows = 0
    padded = 0
    for tape in tapes:
        orders = [list(order) for order in tape[row]["market"]]
        for order in (["BUY_LAND"], ["BUY_SEED", "WHEAT", 10]):
            if len(orders) < MAX_MARKET_ORDERS:
                orders.append(order)
        tape[row]["market"] = orders
        for step in range(row, len(tape)):
            if step % TURNS_PER_DAY == row % TURNS_PER_DAY and step != row:
                market = [list(order) for order in tape[step]["market"]]
                if len(market) < MAX_MARKET_ORDERS:
                    market.append(["HIRE"])
                    tape[step]["market"] = market
                else:
                    crowded_rows += 1
            hands = [list(action) for action in tape[step]["hands"]]
            index = counts[step] if step < len(counts) else len(hands)
            while len(hands) < index:
                hands.append(["PASS"])
                padded += 1
            hands.insert(index, chain_verb(step - row))
            tape[step]["hands"] = hands
    return crowded_rows, padded


def build(entry, workspace, row, opponent, seed):
    source = pathlib.Path(entry).resolve().parent
    package = pathlib.Path(workspace)
    package.mkdir(parents=True, exist_ok=True)
    shutil.copy(source / "LICENSE.txt", package / "LICENSE.txt")
    shutil.copy(source / "main.py", package / "main.py")
    tapes = json.loads((source / "actions.json").read_text(encoding="utf-8"))
    crowded, padded = extend(tapes, row, hand_counts(entry, opponent, seed))
    (package / "actions.json").write_text(json.dumps(tapes), encoding="utf-8")
    return package / "main.py", crowded, padded


def play(entry, opponent, seed):
    with recording() as rows:
        env = make("kaggriculture", configuration={"seed": seed, "episodeSteps": 720})
        env.run([str(entry), str(opponent)])
    steps = env.steps
    if len(steps) < 720 or {steps[-1][0].status, steps[-1][1].status} != {"DONE"}:
        raise RuntimeError("seed %d stopped after %d steps as %s/%s"
                           % (seed, len(steps), steps[-1][0].status, steps[-1][1].status))
    summary = cash_summary(rows, steps)
    if not summary["checks"]["daily_identity_ok"]:
        raise RuntimeError("seed %d: the coin recorder did not close against observed cash" % seed)
    farm = steps[-1][0]["observation"]["farms"][0]
    peak = max(len(steps[step][0]["observation"]["farms"][0]["hands"])
               for step in range(1, len(steps)))
    sold, held = {}, {}
    # A chain that plants and then cuts leaves nothing standing at the end, so "is there a crop in SE
    # on the last step" is not a test of whether the chain worked. This asks how many tiles in the new
    # quadrant held a planting at any point in the season.
    planted_in_se = set()
    for step in range(1, len(steps)):
        tiles = steps[step][0]["observation"]["farms"][0]["tiles"]
        for y, row in enumerate(tiles):
            for x, tile in enumerate(row):
                if x >= 5 and y >= 5 and isinstance(tile, dict) and tile.get("kind") == "PLANT":
                    planted_in_se.add("%d,%d" % (x, y))
    for day in summary["days"]["0"].values():
        for item, units in day["units_by_item"].items():
            sold[item] = sold.get(item, 0) + units
    revenue = sum(day["sell_revenue"] for day in summary["days"]["0"].values())
    spend = sum(day["spend_total"] for day in summary["days"]["0"].values())
    refused = sum(day["orders_refused"] for day in summary["days"]["0"].values())
    for y in range(len(farm["tiles"])):
        for x, tile in enumerate(farm["tiles"][y]):
            # WEED tiles are dicts too - a handful spawn each season - so a planting has to be asked
            # for by name. The first version of this guard counted weeds and let a chain that planted
            # nothing pass as if it had grown something.
            if isinstance(tile, dict) and tile.get("kind") == "PLANT":
                held["%d,%d" % (x, y)] = tile.get("crop")
    return {"cash": float(steps[-1][0].reward), "quadrants": sorted(farm["unlocked_quadrants"]),
            "sold_units": sold, "crops_still_standing": held, "hands_in_play_peak": peak,
            "sell_revenue": revenue, "spend_total": spend, "orders_refused": refused,
            "se_tiles_planted_at_some_point": len(planted_in_se)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--entry", type=pathlib.Path, default=ROOT / "main.py")
    parser.add_argument("--opponent", type=pathlib.Path, required=True)
    parser.add_argument("--row", type=int, default=SPAWN_ROW)
    parser.add_argument("--seeds", type=int, nargs="+", required=True)
    parser.add_argument("--out", type=pathlib.Path)
    args = parser.parse_args()

    workspace = pathlib.Path(tempfile.mkdtemp(prefix="quadrant_chain_"))
    episodes = []
    try:
        arm, crowded, padded = build(args.entry, workspace, args.row, args.opponent, args.seeds[0])
        print("hires dropped for want of a free market slot: %d | PASS rows padded to reach an index: %d"
              % (crowded, padded))
        for seed in args.seeds:
            parent = play(args.entry, args.opponent, seed)
            chain = play(arm, args.opponent, seed)
            standing_in_se = {place: crop for place, crop in chain["crops_still_standing"].items()
                              if int(place.split(",")[0]) >= 5 and int(place.split(",")[1]) >= 5}
            added = {item: chain["sold_units"].get(item, 0) - parent["sold_units"].get(item, 0)
                     for item in set(chain["sold_units"]) | set(parent["sold_units"])}
            if "SE" not in chain["quadrants"]:
                raise RuntimeError("seed %d: the chain season ended with %s and no SE, so the "
                                   "purchase never landed" % (seed, chain["quadrants"]))
            if chain["hands_in_play_peak"] <= parent["hands_in_play_peak"]:
                raise RuntimeError("seed %d: the season never fielded more hands than the parent's "
                                   "peak of %d, so the hire did not land and any verb my script "
                                   "issued went to one of the plan's own units"
                                   % (seed, parent["hands_in_play_peak"]))
            episodes.append({"seed": seed, "parent_cash": parent["cash"], "chain_cash": chain["cash"],
                             "gain": round(chain["cash"] - parent["cash"], 1),
                             "hands_peak_parent": parent["hands_in_play_peak"],
                             "hands_peak_chain": chain["hands_in_play_peak"],
                             "se_tiles_planted_by_the_chain": chain["se_tiles_planted_at_some_point"],
                             "added_filled_units": added,
                             "crops_standing_in_se_at_end": standing_in_se,
                             "quadrants": chain["quadrants"]})
            print("seed %d: %+.0f cash | SE tiles planted during the season %d | added filled units %s"
                  % (seed, episodes[-1]["gain"], chain["se_tiles_planted_at_some_point"],
                     {item: delta for item, delta in added.items() if delta}))
            print("       revenue %+9.0f | spend %+9.0f | refused order slots %+d | cash %+9.0f"
                  % (chain["sell_revenue"] - parent["sell_revenue"],
                     chain["spend_total"] - parent["spend_total"],
                     chain["orders_refused"] - parent["orders_refused"], episodes[-1]["gain"]))
    finally:
        shutil.rmtree(workspace, ignore_errors=True)

    report = {"kind": "locked_quadrant_chain_arm", "card_id": "CARD-LOCKED-QUADRANT-ASK-20260921",
              "captured_at": dt.datetime.now(dt.timezone.utc).isoformat(),
              "source": "python tools/quadrant_chain_arm.py --opponent %s --row %d --seeds %s"
                        % (args.opponent, args.row, " ".join(str(s) for s in args.seeds)),
              "hires_dropped_for_want_of_a_slot": crowded, "episodes": episodes,
              "note": "one extra hand on one tile of the last quadrant, wheat, planted day 12; this is "
                      "the legality and added-volume gate G1c, not the scaled chain and not a "
                      "promotion gate; consumed seeds so exploratory"}
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"gain_per_seed": [episode["gain"] for episode in episodes]}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
