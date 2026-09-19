#!/usr/bin/env python3
"""CARD-FERTILISER-YIELD-BUDGET-20260919, Stage A: is the labour our production already pays for and
throws away big enough to fund a fertiliser pass?

The engine rule is pinned, not assumed (kaggle_environments 1.32.7,
envs/kaggriculture/kaggriculture.py): a watering that lands on an already watered tile does nothing;
a watering inside the yield window adds 1 unit, or 2 when the tile's fertiliser cover has reached
today; one FERTILIZE consumes a fertiliser item and covers the tile through day + 2; fertiliser
appears on tiles that hold an animal.

So a wheat plant can only be watered usefully a couple of times, which means some of our 500 water
actions a game add nothing. This instrument counts every water action by its outcome, counts the
fertiliser that was actually available, and turns both into the number of units a fertiliser pass
could buy without hiring or expanding. It runs the engine but never patches it and reads only what
the agents themselves can see.

Offline research instrument. It never runs online and never touches production defaults.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from collections import Counter, defaultdict
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from tools.wheat_output_source import (field, positions_of, actions_of, recording_cash_ledger,
                                       summarise, RULE_CROP)  # audited helpers, transplanted

CARD = "CARD-FERTILISER-YIELD-BUDGET-20260919"
TURNS_PER_DAY = 24
PRODUCTION_PATH = os.path.join(ROOT, "main.py")
WATERING_GAP_UNITS = 66.8          # from CARD-WHEAT-OUTPUT-SOURCE-20260919, watering term
PREDICTION_MULTIPLIER = 1.5        # preregistered: void waterings must reach 1.5 x the gap
STOP_MULTIPLIER = 1.0              # preregistered: below 1 x the gap the card stops

from kaggle_environments.envs.kaggriculture.kaggriculture import CROPS  # pinned rule table


def window_of(crop):
    data = CROPS[crop]
    if data.get("ongoing"):
        return None
    return ((data["max_yield_day"] + 1) // 2, data["max_yield_day"], data["max_yield"])


def classify_watering(before_tile, after_tile, day):
    """One issued WATER action, read from the tile before and after the engine applied it.

    Returns (outcome, crop). An outcome of void_* means the action cost a worker turn and produced
    no yield, which is the labour pool this card is looking for.
    """
    if before_tile == "LOCKED" or (after_tile is not None and not isinstance(after_tile, dict)):
        if not isinstance(before_tile, dict) or before_tile.get("kind") != "PLANT":
            return "void_no_plant", None
    if not isinstance(before_tile, dict) or before_tile.get("kind") != "PLANT":
        return "void_no_plant", None
    crop = before_tile.get("crop")
    if before_tile.get("watered_today"):
        return "void_already_watered_today", crop
    units_before = int(before_tile.get("yield_units") or 0)
    units_after = int(after_tile.get("yield_units") or 0) if isinstance(after_tile, dict) else units_before
    grew = units_after - units_before
    bounds = window_of(crop)
    if bounds is None:
        return "void_ongoing_crop", crop
    start, end, maximum = bounds
    age = int(day) - int(before_tile.get("planted_day") or day)
    if grew >= 2:
        return "plus_two_already_fertilised", crop
    if grew == 1:
        return "plus_one_unfertilised", crop
    if age < start:
        return "void_before_window", crop
    if age > end:
        return "void_after_window", crop
    if units_before >= maximum:
        return "void_at_max_yield", crop
    # The tile left the plant state inside the same step, usually a harvest by another worker after
    # this watering landed, so the tile pair cannot show the unit. Kept out of the waste pool on
    # purpose: counting it would invent waste we cannot see.
    return "watered_tile_gone_same_step_unreadable", crop


def classify_fertiliser(before_tile, after_tile, day):
    """Did a FERTILIZE actually extend cover on this tile?"""
    if not isinstance(before_tile, dict) or before_tile.get("kind") != "PLANT":
        return False
    before_until = int(before_tile.get("fertilized_until_day") or -1)
    after_until = int(after_tile.get("fertilized_until_day") or -1) if isinstance(after_tile, dict) else -1
    return after_until > before_until


def seat_opportunities(observation, seat):
    """Fertiliser sitting on this seat's own animal tiles, waiting to be collected."""
    farms = field(observation, "farms") or []
    if len(farms) <= seat:
        return 0
    tiles = field(farms[seat], "tiles") or []
    count = 0
    for row in tiles:
        for tile in (row if isinstance(row, list) else [row]):
            if isinstance(tile, dict) and "animal" in tile and tile.get("fertilizer_available"):
                count += 1
    return count


def trace(steps):
    """Per-seat watering outcomes, fertiliser actions and available fertiliser, read from the trace."""
    outcomes = defaultdict(Counter)
    actions = defaultdict(Counter)
    peak_opportunity = defaultdict(int)
    unexplained = 0
    for index in range(1, len(steps)):
        before_observation = field(steps[index - 1][0], "observation")
        after_observation = field(steps[index][0], "observation")
        earlier_farms = field(before_observation, "farms") or []
        farms = field(after_observation, "farms") or []
        if len(earlier_farms) < 2 or len(farms) < 2:
            continue
        day = int(field(before_observation, "day", (index - 1) // TURNS_PER_DAY) or 0)
        for seat in (0, 1):
            peak_opportunity[seat] = max(peak_opportunity[seat], seat_opportunities(before_observation, seat))
            earlier_tiles = field(earlier_farms[seat], "tiles") or []
            later_tiles = field(farms[seat], "tiles") or []
            for action, position in zip(actions_of(steps[index][seat]), positions_of(earlier_farms[seat])):
                operation = action[0] if isinstance(action, list) and action else "PASS"
                actions[seat][operation] += 1
                if operation not in ("WATER", "FERTILIZE", "COLLECT_FERTILIZER"):
                    continue
                x, y = int(position[0]), int(position[1])
                if y >= len(earlier_tiles) or x >= len(earlier_tiles[y]):
                    actions[seat]["unreadable_position"] += 1
                    continue
                before_tile = earlier_tiles[y][x]
                after_tile = later_tiles[y][x] if y < len(later_tiles) and x < len(later_tiles[y]) else None
                if operation == "WATER":
                    outcome, _crop = classify_watering(before_tile, after_tile, day)
                    outcomes[seat][outcome] += 1
                    if outcome.endswith("unreadable"):
                        unexplained += 1
                elif operation == "FERTILIZE" and classify_fertiliser(before_tile, after_tile, day):
                    actions[seat]["FERTILIZE_applied"] += 1
    return outcomes, actions, peak_opportunity, unexplained


def run_episode(opponent_path, our_seat, seed):
    from kaggle_environments import make
    from tools.isolated_file_agent import IsolatedFileAgent

    os.environ["PYTHONHASHSEED"] = "0"
    opponent = IsolatedFileAgent(opponent_path, reload_on_reset=True)
    ours = IsolatedFileAgent(PRODUCTION_PATH, reload_on_reset=True)
    with opponent, ours, recording_cash_ledger() as (fills, _snapshots, _settings):
        environment = make("kaggriculture", configuration={"seed": int(seed)})
        seats = [ours, opponent] if our_seat == 0 else [opponent, ours]
        environment.run(seats)
        rewards = [float(field(state, "reward")) for state in environment.steps[-1]]
        statuses = [str(field(state, "status")) for state in environment.steps[-1]]
    outcomes, actions, opportunity, unexplained = trace(environment.steps)
    fertiliser_buys = sum(1 for row in fills if row["seat"] == our_seat
                          and row["op"] == "BUY_PRODUCT" and row["item"] == "FERTILIZER")
    return {"seed": int(seed), "our_seat": our_seat, "statuses": statuses,
            "our_reward": rewards[our_seat], "their_reward": rewards[1 - our_seat],
            "water_outcomes": dict(outcomes[our_seat]), "their_water_outcomes": dict(outcomes[1 - our_seat]),
            "our_actions": dict(actions[our_seat]), "their_actions": dict(actions[1 - our_seat]),
            "our_fertiliser_available_peak": opportunity[our_seat],
            "their_fertiliser_available_peak": opportunity[1 - our_seat],
            "our_fertiliser_buys_filled": fertiliser_buys}


VOID_OUTCOMES = ("void_no_plant", "void_already_watered_today", "void_ongoing_crop",
                 "void_before_window", "void_after_window", "void_at_max_yield")


def measure(runs):
    per_game = []
    for row in runs:
        outcomes = Counter(row["water_outcomes"])
        void = sum(count for outcome, count in outcomes.items() if outcome in VOID_OUTCOMES)
        productive_one = outcomes.get("plus_one_unfertilised", 0)
        productive_two = outcomes.get("plus_two_already_fertilised", 0)
        per_game.append({"seed": row["seed"], "water_issued": sum(outcomes.values()),
                         "void_water": void, "plus_one": productive_one, "plus_two": productive_two,
                         "units_added": productive_one + 2 * productive_two,
                         "units_recoverable_by_cover": productive_one,
                         "fertiliser_applications": row["our_actions"].get("FERTILIZE_applied", 0),
                         "fertiliser_available_peak": row["our_fertiliser_available_peak"],
                         "fertiliser_buys_filled": row["our_fertiliser_buys_filled"],
                         "reward_margin": row["our_reward"] - row["their_reward"],
                         "our_causes": dict(row["water_outcomes"]),
                         "their_causes": dict(row.get("their_water_outcomes", {}))})
    return per_game


def decide(per_game, clusters):
    means = {key: sum(row[key] for row in per_game) / len(per_game)
             for key in ("water_issued", "void_water", "plus_one", "plus_two", "units_added",
                         "units_recoverable_by_cover", "fertiliser_applications",
                         "fertiliser_available_peak", "fertiliser_buys_filled", "reward_margin")}
    void_gate = PREDICTION_MULTIPLIER * WATERING_GAP_UNITS
    stop_gate = STOP_MULTIPLIER * WATERING_GAP_UNITS
    supply = means["fertiliser_available_peak"] + means["fertiliser_buys_filled"]
    if means["void_water"] < stop_gate:
        # The labour gate is first and it sticks: no fertiliser supply can fund a mechanism there is
        # no labour for, and reporting that order keeps the preregistered stop rule meaningful.
        verdict = "DECIDED_NO_LABOUR_BUDGET_FOR_FERTILISER"
    elif supply <= 0:
        verdict = "DECIDED_NO_FERTILISER_SUPPLY_FOR_OUR_SHAPE"
    elif means["void_water"] < void_gate:
        verdict = "MARGINAL_LABOUR_BUDGET"
    else:
        verdict = "STAGE_A_FUNDED"
    return {"verdict": verdict, "clusters": clusters, "games": len(per_game),
            "preregistered_prediction": f"void waterings >= {void_gate:.1f} (1.5 x {WATERING_GAP_UNITS})",
            "preregistered_stop": f"void waterings < {stop_gate:.1f}",
            "means": {key: round(value, 3) for key, value in means.items()},
            "spread": {key: summarise([row[key] for row in per_game])
                       for key in ("void_water", "plus_one", "units_recoverable_by_cover", "reward_margin")}}


def self_test():
    checks = []
    record = lambda label, ok: checks.append((label, ok))
    day = 10

    def plant(**overrides):
        tile = {"kind": "PLANT", "crop": "WHEAT", "planted_day": day - 3, "watered_today": False,
                "yield_units": 1, "fertilized_until_day": -1}
        tile.update(overrides)
        return tile

    bounds = window_of("WHEAT")
    record("the window comes from the pinned crop table, not from prose",
           bounds == ((CROPS["WHEAT"]["max_yield_day"] + 1) // 2, CROPS["WHEAT"]["max_yield_day"],
                      CROPS["WHEAT"]["max_yield"]))
    record("watering a tile that was already watered today is void",
           classify_watering(plant(watered_today=True), plant(watered_today=True), day)[0]
           == "void_already_watered_today")
    record("watering bare ground is void",
           classify_watering(None, None, day)[0] == "void_no_plant")
    record("watering a locked quadrant is void",
           classify_watering("LOCKED", "LOCKED", day)[0] == "void_no_plant")
    record("a watering that adds one unit is the coverable kind",
           classify_watering(plant(), plant(yield_units=2), day)[0] == "plus_one_unfertilised")
    record("a watering that adds two units is already covered",
           classify_watering(plant(), plant(yield_units=3, fertilized_until_day=day), day)[0]
           == "plus_two_already_fertilised")
    young = plant(planted_day=day - 1)
    record("a watering before the window adds nothing and is named as such",
           classify_watering(young, dict(young), day)[0] in ("void_before_window", "void_after_window"))
    old = plant(planted_day=day - 1 - CROPS["WHEAT"]["max_yield_day"] - 3)
    record("a watering after the window is named separately from a productive one",
           classify_watering(old, dict(old), day)[0] == "void_after_window")
    capped = plant(yield_units=CROPS["WHEAT"]["max_yield"])
    record("a watering on a plant already at max yield is void",
           classify_watering(capped, dict(capped), day)[0] == "void_at_max_yield")
    record("fertiliser registration is read from the cover field only",
           classify_fertiliser(plant(), plant(fertilized_until_day=day + 2), day)
           and not classify_fertiliser(plant(fertilized_until_day=day + 2), plant(fertilized_until_day=day + 2), day))
    rows = [{"seed": 1, "our_seat": 1, "water_outcomes": {outcome: 1 for outcome in VOID_OUTCOMES}, "their_water_outcomes": {},
             "our_actions": {"FERTILIZE_applied": 0}, "our_fertiliser_available_peak": 0,
             "our_fertiliser_buys_filled": 0, "our_reward": 100.0, "their_reward": 90.0}]
    counted = measure(rows)
    record("every void class is counted once into the labour pool",
           counted[0]["void_water"] == len(VOID_OUTCOMES) and counted[0]["plus_one"] == 0)
    funded = measure([{"seed": 2, "our_seat": 1,
                       "water_outcomes": {"void_already_watered_today": 200, "plus_one_unfertilised": 120},
                       "their_water_outcomes": {}, "our_actions": {}, "our_fertiliser_available_peak": 3,
                       "our_fertiliser_buys_filled": 0, "our_reward": 100.0, "their_reward": 90.0}])
    record("a funded stage A needs the void pool and a named fertiliser source together",
           decide(funded, 1)["verdict"] == "STAGE_A_FUNDED"
           and decide(funded, 1)["means"]["units_recoverable_by_cover"] == 120)
    broke = decide(measure([{"seed": 3, "our_seat": 1, "water_outcomes": {"plus_one_unfertilised": 500},
                             "their_water_outcomes": {}, "our_actions": {}, "our_fertiliser_available_peak": 0,
                             "our_fertiliser_buys_filled": 0, "our_reward": 0.0, "their_reward": 0.0}]), 1)
    record("a thin void pool stops the card instead of naming a lever", broke["verdict"]
           == "DECIDED_NO_LABOUR_BUDGET_FOR_FERTILISER")
    nosupply = decide(measure([{"seed": 4, "our_seat": 1,
                                "water_outcomes": {"void_already_watered_today": 200,
                                                   "plus_one_unfertilised": 120},
                                "our_actions": {}, "our_fertiliser_available_peak": 0,
                                "our_fertiliser_buys_filled": 0, "our_reward": 100.0,
                                "their_reward": 90.0}]), 1)
    record("a funded labour pool with no fertiliser source is its own stop verdict",
           nosupply["verdict"] == "DECIDED_NO_FERTILISER_SUPPLY_FOR_OUR_SHAPE")
    failed = [label for label, ok in checks if not ok]
    print({"checks": len(checks), "failed": failed})
    return 1 if failed else 0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--opponent", default=os.path.join(ROOT, ".research", "frozen_parents",
                                                           "pipe7_repaired_main.py"))
    parser.add_argument("--seeds", default="")
    parser.add_argument("--out")
    parser.add_argument("--card", default=CARD)
    arguments = parser.parse_args()
    if arguments.self_test:
        return self_test()
    if not arguments.seeds or not arguments.out:
        raise SystemExit("--seeds and --out are both required")

    seeds = [int(value) for value in arguments.seeds.split(",") if value.strip()]
    started = time.time()
    runs = []
    for index, seed in enumerate(seeds):
        runs.append(run_episode(arguments.opponent, our_seat=index % 2, seed=seed))
    per_game = measure(runs)
    clusters = len(seeds)   # one engine seed per cluster, as every paired card in this family counts them
    document = {"schema_version": 1, "kind": "fertiliser_yield_budget_stage_a", "card": arguments.card,
                "captured_at": datetime.now(timezone.utc).isoformat(),
                "source": " ".join(sys.argv), "engine_pin": "kaggle-environments 1.32.7",
                "seeds": seeds, "clusters": clusters, "opponent": arguments.opponent,
                "production_source": PRODUCTION_PATH, "void_outcomes": list(VOID_OUTCOMES),
                "per_game": per_game, "decision": decide(per_game, clusters),
                "unexplained_water_outcomes": sum(row["water_outcomes"].get(
                    "void_unexplained_needs_review", 0) for row in runs),
                "wall_seconds": round(time.time() - started, 2)}
    os.makedirs(os.path.dirname(arguments.out), exist_ok=True)
    with open(arguments.out, "w", encoding="utf-8") as handle:
        json.dump(document, handle, indent=1, ensure_ascii=False)
    print(json.dumps({"games": len(runs), "wall_seconds": document["wall_seconds"],
                      "verdict": document["decision"]["verdict"],
                      "means": document["decision"]["means"]}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
