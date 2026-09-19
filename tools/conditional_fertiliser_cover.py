#!/usr/bin/env python3
"""CARD-CONDITIONAL-FERTILISER-TRIGGER-20260919, Stage A: count the wheat tiles we could cover for
free, where free means the three costs that killed the unconditional flip are all zero at once.

Pinned engine behaviour this reads against (kaggle_environments 1.32.7,
envs/kaggriculture/kaggriculture.py): a one-shot crop is paid by the watering itself, 1 unit or 2
when the tile's cover reaches today, once a day inside the age window and clamped by max_yield;
FERTILIZE consumes one unit and covers through day + 2; the shed holds 100 items and end-of-day
overflow is discarded.

A covered wheat tile is worth +2 units, which src/agent/constants.py prices at the realised 46.2,
so about 92 cash. This tool counts, per game, the tiles where covering would also (a) displace no
useful watering, because a worker in that same step was issuing a watering that added nothing,
(b) create no shed contention, because the shed that day had room for the extra units, and (c) cost
no fertiliser sale, because we held more fertiliser that day than we applied. It is a ceiling over
the decisions actually taken, not a win claim: whether the walks can be ordered is Stage C's job.

Offline research instrument. It runs the engine but never patches it, and reads only information
the agent is shown.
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

from tools.fertiliser_yield_budget import VOID_OUTCOMES, classify_watering, window_of  # audited
from tools.wheat_output_source import actions_of, field, positions_of, summarise

CARD = "CARD-CONDITIONAL-FERTILISER-TRIGGER-20260919"
TURNS_PER_DAY = 24
SHED_CAPACITY = 100
GAIN_PER_COVERED_TILE = 92.4          # +2 wheat units at the realised 46.2, per constants.py
BREAK_EVEN_CASH = 3766.0              # paired deficit of production against pipe7
BREAK_EVEN_TILES = 41                 # BREAK_EVEN_CASH / GAIN_PER_COVERED_TILE, rounded up
RULE_CROP = "WHEAT"
PRODUCTION_PATH = os.path.join(ROOT, "main.py")
# Only a watering that repeats on an already-watered tile is free labour: the engine turns a plant
# that ends two day ticks unwatered into WEED (kaggriculture.py:777-785), so a watering outside the
# yield window is still survival work and cannot be spent on a cover.
# The environment appends, at step i, the action the seat issued against step i-1's view AND the
# observation after that action landed. So the decision to classify is steps[i].action, read against
# the tile pair (steps[i-1], steps[i]). tools/fertiliser_yield_budget.trace() and
# tools/wheat_output_source.events_from_two_steps() both follow that convention; this file
# originally used steps[i-1].action instead, which marks every watering that WORKED as a repeat on an
# already-watered tile, because its own effect is visible in the before-tile. That off-by-one, not the
# labour definition, is what made the first two Stage A runs report 162 free covers per game.
FREE_LABOUR_OUTCOMES = {"void_already_watered_today"}


def planted_on(tile, day=0):
    """The planting day, read without the `or` shortcut: a plant can be set on day zero."""
    value = tile.get("planted_day")
    return int(day if value is None else value)


def tile_key(position, tile):
    x, y = position
    return (x, y, planted_on(tile))


def future_waterings_in_window(tile, day):
    """How many in-window watering days are still ahead for this plant, counting today."""
    bounds = window_of(RULE_CROP)
    if bounds is None:
        return 0
    start, end, maximum = bounds
    age = int(day) - planted_on(tile, day)
    if age > end:
        return 0
    usable_days = range(max(age, start), end + 1)
    room = maximum - int(tile.get("yield_units") or 0)
    return max(0, min(len(list(usable_days)), room))


def count_free_covers(steps, our_seat, labour_tally=None):
    """One pass over a recorded episode: qualifying wheat tiles plus what stopped the rest.

    `labour_tally`, if given, accumulates every watering this seat issued by outcome, so the free
    pool can be checked against an independent instrument instead of trusting this one.
    """
    qualifying = {}
    stopped = Counter()
    seen_tile_days = set()
    for index in range(1, len(steps)):
        before_observation = field(steps[index - 1][our_seat], "observation")
        after_observation = field(steps[index][our_seat], "observation")
        earlier_farms = field(before_observation, "farms") or []
        later_farms = field(after_observation, "farms") or []
        if len(earlier_farms) < 2 or len(later_farms) < 2:
            continue
        day = int(field(before_observation, "day", (index - 1) // TURNS_PER_DAY) or 0)
        our_farm = earlier_farms[our_seat]
        our_tiles = field(our_farm, "tiles") or []
        our_private = field(before_observation, "private") or {} if our_seat == 0 else \
            field(steps[index - 1][our_seat].get("observation") or {}, "private") or {}
        shed = our_private.get("shed") or {}
        inventories = our_private.get("inventories") or []
        fertiliser_held = int(shed.get("FERTILIZER") or 0) + sum(
            int((inv or {}).get("FERTILIZER") or 0) for inv in inventories)
        shed_used = sum(int(value or 0) for key, value in shed.items() if key != "FERTILIZER")

        # (a) the labour budget for this step. Each worker issues one action per step, so one
        # duplicate watering means exactly one worker whose turn can be re-spent, and it can only be
        # re-spent by that same worker. Waterings that keep a plant alive are NOT in this pool.
        free_labour = 0
        survival_watering_seen = 0
        earlier_tiles = our_tiles
        later_tiles = field(later_farms[our_seat], "tiles") or []
        for action, position in zip(actions_of(steps[index][our_seat]), positions_of(our_farm)):
            operation = action[0] if isinstance(action, list) and action else "PASS"
            if operation != "WATER":
                continue
            x, y = int(position[0]), int(position[1])
            before_tile = earlier_tiles[y][x] if y < len(earlier_tiles) and x < len(earlier_tiles[y]) else None
            after_tile = later_tiles[y][x] if y < len(later_tiles) and x < len(later_tiles[y]) else None
            outcome, _crop = classify_watering(before_tile, after_tile, day)
            if labour_tally is not None:
                labour_tally[outcome] += 1
            if outcome in FREE_LABOUR_OUTCOMES:
                free_labour += 1
            elif outcome in VOID_OUTCOMES:
                survival_watering_seen += 1

        for y, row in enumerate(our_tiles):
            for x, tile in enumerate(row):
                if not isinstance(tile, dict) or tile.get("crop") != RULE_CROP:
                    continue
                key = tile_key((x, y), tile)
                if key in qualifying or key in seen_tile_days:
                    continue
                ahead = future_waterings_in_window(tile, day)
                if ahead <= 0:
                    stopped["no_in_window_watering_ahead"] += 1
                    seen_tile_days.add(key)
                    continue
                if free_labour <= 0:
                    stopped["no_free_labour_in_step" if survival_watering_seen
                             else "no_idle_worker_in_step"] += 1
                    continue
                free_labour -= 1
                if shed_used + ahead > SHED_CAPACITY:
                    stopped["shed_would_bind"] += 1
                    seen_tile_days.add(key)
                    continue
                if fertiliser_held <= 0:
                    stopped["no_fertiliser_held"] += 1
                    continue
                if int(tile.get("fertilized_until_day") or -1) >= day:
                    stopped["already_covered"] += 1
                    seen_tile_days.add(key)
                    continue
                qualifying[key] = {"day": day, "step": index, "waterings_ahead": ahead,
                                   "fertiliser_held": fertiliser_held, "shed_used": shed_used}
                seen_tile_days.add(key)
    return qualifying, stopped


def run_episode(opponent_path, our_seat, seed):
    from kaggle_environments import make
    from tools.isolated_file_agent import IsolatedFileAgent
    from tools.wheat_output_source import recording_cash_ledger

    os.environ["PYTHONHASHSEED"] = "0"
    opponent = IsolatedFileAgent(opponent_path, reload_on_reset=True)
    ours = IsolatedFileAgent(PRODUCTION_PATH, reload_on_reset=True)
    with opponent, ours, recording_cash_ledger() as (_fills, _snapshots, _settings):
        environment = make("kaggriculture", configuration={"seed": int(seed)})
        seats = [ours, opponent] if our_seat == 0 else [opponent, ours]
        environment.run(seats)
        rewards = [float(field(state, "reward")) for state in environment.steps[-1]]
    labour = Counter()
    qualifying, stopped = count_free_covers(environment.steps, our_seat, labour)
    return {"seed": int(seed), "our_seat": our_seat,
            "free_cover_tiles": len(qualifying),
            "cover_units_gain": sum(row["waterings_ahead"] for row in qualifying.values()),
            "our_waterings_by_outcome": dict(labour),
            "free_labour_pool": sum(count for outcome, count in labour.items()
                                    if outcome in FREE_LABOUR_OUTCOMES),
            "stopped_by_condition": dict(stopped),
            "reward_margin": rewards[our_seat] - rewards[1 - our_seat],
            "earliest_free_day": min([row["day"] for row in qualifying.values()], default=None)}


def decide(bands):
    per_band = {}
    for name, rows in bands.items():
        tiles = [row["free_cover_tiles"] for row in rows]
        stopped = Counter()
        for row in rows:
            stopped.update(row["stopped_by_condition"])
        pools = [row.get("free_labour_pool", 0) for row in rows]
        per_band[name] = {"clusters": len(rows), "free_cover_tiles_mean": round(sum(tiles) / len(tiles), 2),
                          "free_cover_tiles_minimum": min(tiles), "free_cover_tiles_maximum": max(tiles),
                          "free_labour_pool_mean": round(sum(pools) / len(pools), 2),
                          "spread": summarise(tiles),
                          "candidate_tiles_rejected_by_condition": dict(stopped),
                          "reward_margin_mean": round(sum(row["reward_margin"] for row in rows) / len(rows), 1)}
    clears = all(value["free_cover_tiles_mean"] >= BREAK_EVEN_TILES for value in per_band.values())
    binding = min(((count, name) for value in per_band.values()
                   for name, count in value["candidate_tiles_rejected_by_condition"].items()), default=(0, "none"))
    return {"verdict": "STAGE_A_CLEARED_FOR_CANDIDATE" if clears else "DECIDED_BELOW_BREAK_EVEN_FREE_COVER",
            "break_even_tiles_per_game": BREAK_EVEN_TILES,
            "break_even_arithmetic": f"{BREAK_EVEN_CASH} paired deficit / {GAIN_PER_COVERED_TILE} per covered tile",
            "bands": per_band, "most_binding_condition": {"rejected": binding[0], "condition": binding[1]}}


def self_test():
    checks = []
    record = lambda label, ok: checks.append((label, ok))

    def observation(day, tiles, shed, inventories):
        farm = {"tiles": tiles, "farmer": [0, 0], "hands": [[1, 0]], "unlocked_quadrants": ["NW"]}
        return {"day": day, "farms": [farm, farm], "private": {"shed": shed, "inventories": inventories},
                "market": {"prices": {}}}

    def plant(day_planted, units=0, covered_until=-1):
        return {"kind": "PLANT", "crop": RULE_CROP, "planted_day": day_planted, "watered_today": False,
                "yield_units": units, "fertilized_until_day": covered_until}

    window = window_of(RULE_CROP)
    record("the wheat window comes from the pinned crop table", window is not None and window[0] <= window[1])
    record("a plant with its window ahead of it reports how many waterings can still be doubled",
           future_waterings_in_window(plant(day_planted=2), day=2) == window[1] - window[0] + 1
           and future_waterings_in_window(plant(day_planted=0), day=20) == 0)
    record("clamping is respected: a full plant has nothing left to gain",
           future_waterings_in_window(plant(day_planted=2, units=window[2]), day=2) == 0)

    def state(day, tiles, shed, inventories, actions):
        """One recorded step for one seat: the observation it was shown and the action it returned."""
        farm = {"tiles": tiles, "farmer": [0, 0], "hands": [[1, 0]], "unlocked_quadrants": ["NW"],
                "money": 5000.0, "hires_today": 0}
        return {"step": 0, "status": "ACTIVE", "reward": 0.0,
                "action": {"farmer": actions[0], "hands": [actions[1]]},
                "observation": {"day": day, "farms": [farm, farm],
                                "private": {"shed": shed, "inventories": inventories, "seeds": {}},
                                "market": {"prices": {"WHEAT": 46, "FERTILIZER": 30}}}}

    def pair(before, after):
        """A step pair as the environment records it: one entry per seat, both seats in both steps."""
        return [[before, before], [after, after]]

    def shed_full():
        return {"WHEAT": 99}

    def scenario(tile, shed, held_fertiliser, watering_was_wasted, day=None, hand=("PASS",)):
        """Two steps around a wheat plant, with the waterings our seat actually issued."""
        planted = [[dict(tile), None], [None, None]]
        after_tile = [[dict(tile), None], [None, None]]
        if not watering_was_wasted:
            after_tile[0][0]["yield_units"] = int(tile.get("yield_units") or 0) + 1
            after_tile[0][0]["watered_today"] = True
        else:
            after_tile[0][0]["watered_today"] = True
        moment = int(tile["planted_day"]) + 2 if day is None else day
        before = state(moment, planted, shed, [{"FERTILIZER": held_fertiliser}], [["WATER"], list(hand)])
        after = state(moment, after_tile, shed, [{"FERTILIZER": held_fertiliser}], [["WATER"], list(hand)])
        before["observation"]["farms"][0]["tiles"][0][0]["watered_today"] = watering_was_wasted
        after["observation"]["farms"][0]["tiles"][0][0]["watered_today"] = watering_was_wasted
        return pair(before, after)

    open_tile = plant(day_planted=2)
    qualifying, stopped = count_free_covers(scenario(open_tile, {}, 1, True, hand=("WATER",)), 0)
    record("a wasted watering in the same step is what makes a cover free",
           len(qualifying) == 1 and qualifying[list(qualifying)[0]]["waterings_ahead"] >= 1)
    blocked_by_useful_watering, stopped_useful = count_free_covers(
        scenario(open_tile, {}, 1, False, hand=("PASS",)), 0)
    record("a cover is not free when the only available turn was doing useful work",
           len(blocked_by_useful_watering) == 0
           and stopped_useful.get("no_idle_worker_in_step", 0) >= 1)
    survival = scenario(plant(day_planted=4), {}, 1, False, day=5, hand=("PASS",))
    for step in survival:
        tile_view = step[0]["observation"]["farms"][0]["tiles"][0][0]
        tile_view["yield_units"] = 0
        tile_view["watered_today"] = False
        tile_view["consecutive_unwatered"] = 1
    survival_tile, stopped_survival = count_free_covers(survival, 0)
    record("a watering that keeps the plant from dying is not free labour",
           len(survival_tile) == 0 and stopped_survival.get("no_free_labour_in_step", 0) >= 1)

    already_watered = plant(day_planted=2, units=1)
    already_watered["watered_today"] = True
    watered_at_zero = state(4, [[dict(already_watered), None], [None, None]], {}, [{"FERTILIZER": 1}],
                            [["WATER"], ["PASS"]])
    idle_at_one = state(4, [[dict(already_watered), None], [None, None]], {}, [{"FERTILIZER": 1}],
                        [["PASS"], ["PASS"]])
    credited_to_the_step_that_actually_watered, stopped_pairing = count_free_covers(
        pair(watered_at_zero, idle_at_one), 0)
    record("a turn that only repeats the previous step's watering is not credited to this step",
           len(credited_to_the_step_that_actually_watered) == 0
           and stopped_pairing.get("no_idle_worker_in_step", 0) >= 1)
    tight_shed, stopped_shed = count_free_covers(scenario(open_tile, shed_full(), 1, True, hand=("WATER",)), 0)
    record("a full shed blocks the tile and says so",
           len(tight_shed) == 0 and stopped_shed.get("shed_would_bind", 0) >= 1)
    no_fertiliser, stopped_none = count_free_covers(scenario(open_tile, {}, 0, True, hand=("WATER",)), 0)
    record("holding no fertiliser blocks the tile, which is the no-sale-cost condition",
           len(no_fertiliser) == 0 and stopped_none.get("no_fertiliser_held", 0) >= 1)
    covered, stopped_covered = count_free_covers(scenario(plant(day_planted=2, covered_until=99), {}, 1, True,
                                                              hand=("WATER",)), 0)
    record("a tile already under cover is not counted again",
           len(covered) == 0 and stopped_covered.get("already_covered", 0) >= 1)
    past_window, stopped_past = count_free_covers(scenario(plant(day_planted=0), {}, 1, True, day=20, hand=("WATER",)), 0)
    record("a plant whose window has closed contributes nothing",
           len(past_window) == 0 and stopped_past.get("no_in_window_watering_ahead", 0) >= 1)

    thin = decide({"band_a": [{"seed": 1, "our_seat": 0, "free_cover_tiles": 10, "cover_units_gain": 20,
                              "stopped_by_condition": {}, "reward_margin": -100.0, "earliest_free_day": 3}]})
    record("a band below break-even stops the card instead of naming a candidate",
           thin["verdict"] == "DECIDED_BELOW_BREAK_EVEN_FREE_COVER")
    funded = decide({"band_a": [{"seed": i, "our_seat": i % 2, "free_cover_tiles": 60, "cover_units_gain": 120,
                                 "stopped_by_condition": {}, "reward_margin": 100.0, "earliest_free_day": 2}
                                for i in range(2)],
                     "band_b": [{"seed": i, "our_seat": i % 2, "free_cover_tiles": 55, "cover_units_gain": 110,
                                 "stopped_by_condition": {}, "reward_margin": 90.0, "earliest_free_day": 2}
                                for i in range(2)]})
    record("both disjoint bands must clear before a candidate is authorised",
           funded["verdict"] == "STAGE_A_CLEARED_FOR_CANDIDATE")
    one_band_short = decide({"band_a": funded["bands"] and [{"seed": 1, "our_seat": 0, "free_cover_tiles": 60,
                                                             "cover_units_gain": 1, "stopped_by_condition": {},
                                                             "reward_margin": 0.0, "earliest_free_day": 2}],
                             "band_b": [{"seed": 1, "our_seat": 0, "free_cover_tiles": 5, "cover_units_gain": 1,
                                         "stopped_by_condition": {}, "reward_margin": 0.0, "earliest_free_day": 2}]})
    record("one band clearing is not enough", one_band_short["verdict"] == "DECIDED_BELOW_BREAK_EVEN_FREE_COVER")
    failed = [label for label, ok in checks if not ok]
    print({"checks": len(checks), "failed": failed})
    return 1 if failed else 0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--opponent", default="")
    parser.add_argument("--seeds", default="")
    parser.add_argument("--out")
    parser.add_argument("--card", default=CARD)
    arguments = parser.parse_args()
    if arguments.self_test:
        return self_test()
    if not arguments.seeds or not arguments.out or not os.path.isfile(arguments.opponent):
        raise SystemExit("--seeds, --out and an existing --opponent are all required")

    bands = {}
    for name, value in (pair.split("=", 1) for pair in arguments.seeds.split(";")):
        bands[name] = [int(item) for item in value.split(",") if item.strip()]
    started = time.time()
    runs = {}
    for name, seeds in bands.items():
        runs[name] = [run_episode(arguments.opponent, our_seat=index % 2, seed=seed)
                      for index, seed in enumerate(seeds)]
        print(f"{name}: {len(runs[name])} episodes, {round(time.time() - started, 1)}s", flush=True)
    document = {"schema_version": 1, "kind": "conditional_fertiliser_cover_stage_a", "card": arguments.card,
                "captured_at": datetime.now(timezone.utc).isoformat(),
                "source": " ".join(sys.argv), "engine_pin": "kaggle-environments 1.32.7",
                "opponent": arguments.opponent, "production_source": PRODUCTION_PATH,
                "free_cover_definition": {"no_watering_displaced": "a watering by our seat in the same step added zero units",
                                          "no_shed_contention": "shed items plus the units still available to this plant stay under 100",
                                          "no_sale_forgone": "we held at least one fertiliser unit at that step"},
                "per_game": {name: rows for name, rows in runs.items()},
                "decision": decide(runs), "wall_seconds": round(time.time() - started, 2)}
    os.makedirs(os.path.dirname(arguments.out), exist_ok=True)
    with open(arguments.out, "w", encoding="utf-8") as handle:
        json.dump(document, handle, indent=1, ensure_ascii=False)
    print(json.dumps({"verdict": document["decision"]["verdict"],
                      "bands": {name: value["free_cover_tiles_mean"] for name, value in
                                document["decision"]["bands"].items()},
                      "binding": document["decision"]["most_binding_condition"],
                      "wall_seconds": document["wall_seconds"]}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
