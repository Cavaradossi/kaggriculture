"""Stage A of CARD-WHEAT-OUTPUT-SOURCE-20260919: where does the extra wheat physically come from?

The wheat book profitability card closed the market channel: the references turn wheat over about
two and a half times as often as we do for the same cash, so the remaining difference is wheat they
grew and sold themselves, about 278 units a game against our 150. At the pinned engine's ceiling of
six units a planting that is roughly 21 plantings, which costs about 213 cash in seed and is worth
nothing if there is no land or labour to place them.

This instrument reads the recorded step trace rather than patching the engine. Each step's
observation carries the raw tile dictionaries, so the tile a worker stood on, its crop, its
yield_units and its planted_day are visible before the action lands and again after it, and a
decision is attributed to the exact tile the engine's own branch would have mutated. Nothing here
depends on what the agent meant to do.

Units harvested split exactly:

    their_units - our_units
        = (their_plantings - our_plantings) * their_units_per_planting      planting term
        + (their_units_per_planting - our_units_per_planting) * our_plantings   output term

and the output term re-splits into how many harvests a planting gives and how many units a harvest
gives. The card proceeds only if one term carries at least 60 percent of the gap, both together
carry at least 80 percent, and the winner is reachable with our own land and crew.

Offline research instrument. It never runs online and never changes production.
"""
from __future__ import annotations

import argparse
import json
import multiprocessing
import os
import statistics
import sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from tools.cash_conversion_attribution import (account_seat, recording_cash_ledger,  # noqa: E402
                                                require_hash, source_hash)

CARD = "CARD-WHEAT-OUTPUT-SOURCE-20260919"
RULE_CROP = "WHEAT"
OTHER_CROPS = ("CARROT", "TOMATO", "STRAWBERRY", "MELON")
WATCHED_OPS = ("PLANT", "WATER", "HARVEST", "FERTILIZE")
SINGLE_FACTOR_SHARE = 0.60
PAIR_SHARE = 0.80
LAND_AND_CREW_TOLERANCE = 1
TURNS_PER_DAY = 24


def field(container, name, default=None):
    """Read a key from either a plain dictionary or the environment's Struct wrapper."""
    if container is None:
        return default
    if isinstance(container, dict):
        return container.get(name, default)
    return getattr(container, name, default)


def plant_of(tile):
    return tile if isinstance(tile, dict) and field(tile, "kind") == "PLANT" else None


def classify_tile_change(op, before, after, day):
    """One engine decision, read from the tile before and after the action was applied.

    Returns None when the engine's own guard rejected the action, because then nothing happened.
    """
    planted_before = plant_of(before)
    planted_after = plant_of(after)
    if op == "PLANT":
        if before is None and planted_after is not None:
            return {"event": "plant", "crop": field(planted_after, "crop"), "units": 0,
                    "planted_day": int(day), "age_days": 0}
        return None
    if op == "HARVEST":
        if planted_before is None or int(field(planted_before, "yield_units", 0) or 0) <= 0:
            return None
        after_units = int(field(planted_after, "yield_units", 0) or 0) if planted_after else 0
        if planted_after is None or after_units == 0:
            planted_day = int(field(planted_before, "planted_day", day))
            return {"event": "harvest", "crop": field(planted_before, "crop"),
                    "units": int(field(planted_before, "yield_units")),
                    "planted_day": planted_day, "age_days": int(day) - planted_day}
        return None
    if op == "WATER":
        if planted_before is not None and planted_after is not None:
            grew = (int(field(planted_after, "yield_units", 0) or 0)
                    - int(field(planted_before, "yield_units", 0) or 0))
            if field(planted_after, "watered_today") and not field(planted_before, "watered_today"):
                planted_day = int(field(planted_before, "planted_day", day))
                return {"event": "water", "crop": field(planted_before, "crop"), "units": grew,
                        "planted_day": planted_day, "age_days": int(day) - planted_day}
        return None
    if op == "FERTILIZE":
        before_until = (int(field(planted_before, "fertilized_until_day", -1) or -1)
                        if planted_before else -1)
        after_until = (int(field(planted_after, "fertilized_until_day", -1) or -1)
                       if planted_after else -1)
        if planted_after is not None and after_until > before_until:
            planted_day = int(field(planted_after, "planted_day", day))
            return {"event": "fertilize", "crop": field(planted_after, "crop"), "units": 0,
                    "planted_day": planted_day, "age_days": int(day) - planted_day}
        return None
    return None


def filled_market_units(fills, seat, item):
    """Units this seat actually sold and bought, counted one committed unit at a time.

    Submitted order quantities cannot be used here. The tapes place SELL orders for more than they
    hold and the engine refuses the difference silently, so counting the order list on one seed
    reported 24,277 wheat sold against 517 harvested, which is an instrument error, not a finding.
    """
    sold = sum(1 for row in fills if row["seat"] == seat and row["item"] == item
               and row["op"] == "SELL")
    bought = sum(1 for row in fills if row["seat"] == seat and row["item"] == item
                 and row["op"] == "BUY_PRODUCT")
    return sold, bought


def positions_of(farm):
    """The farmer first, then each hired hand, in the order the engine applies their actions."""
    rows = [field(farm, "farmer")] + list(field(farm, "hands") or [])
    return [tuple(position) for position in rows if position]


def actions_of(step_state):
    action = field(step_state, "action") or {}
    farmer = field(action, "farmer") or ["PASS"]
    return [farmer, *(field(action, "hands") or [])]


def events_from_two_steps(before_state, after_state, before_farm, after_farm, day):
    """Every crop decision one seat made between two consecutive observations.

    Two counters come back: decisions the engine's own guards turned into no-ops, which is normal and
    expected, and decisions whose tile could not be read at all, which would be an instrument fault.
    """
    events = []
    refused = 0
    unreadable = 0
    before_tiles = field(before_farm, "tiles") or []
    after_tiles = field(after_farm, "tiles") or []
    for action, position in zip(actions_of(before_state), positions_of(before_farm)):
        operation = action[0] if isinstance(action, list) and action else None
        if operation not in WATCHED_OPS:
            continue
        x, y = int(position[0]), int(position[1])
        outside = (y >= len(before_tiles) or x >= len(before_tiles[y])
                   or y >= len(after_tiles) or x >= len(after_tiles[y]))
        if outside:
            unreadable += 1
            continue
        event = classify_tile_change(operation, before_tiles[y][x], after_tiles[y][x], day)
        if event is None:
            refused += 1
            continue
        event["step"] = int(field(before_state, "step", 0) or 0)
        events.append(event)
    return events, refused, unreadable


def count_events(events, seat, crop=RULE_CROP):
    rows = [event for event in events if event.get("seat") == seat and event.get("crop") == crop]
    harvests = [event for event in rows if event["event"] == "harvest"]
    return {"crop": crop,
            "plantings": sum(1 for event in rows if event["event"] == "plant"),
            "harvests": len(harvests),
            "units_harvested": sum(event["units"] for event in harvests),
            "water_events": sum(1 for event in rows if event["event"] == "water"),
            "units_added_by_water": sum(event["units"] for event in rows if event["event"] == "water"),
            "fertilize_events": sum(1 for event in rows if event["event"] == "fertilize"),
            "mean_age_at_harvest": round(statistics.fmean(
                [event["age_days"] for event in harvests]), 3) if harvests else 0.0}


def trace_episode(steps):
    """Turn a recorded episode into crop events and resource traces per seat, no engine patching.

    The environment records in step i the observation after step i's actions landed, so a decision
    recorded at step i is read as the tile change between step i-1 and step i. Watering makes this
    visible: a WATER action at step i shows as watered_today flipping from step i-1 to step i.
    """
    events = []
    rejected = defaultdict(int)
    unreadable = defaultdict(int)
    resources = defaultdict(lambda: {"quadrants": 0, "workers": 0})
    for index in range(1, len(steps)):
        before = field(steps[index - 1][0], "observation")
        after = field(steps[index][0], "observation")
        earlier_farms = field(before, "farms") or []
        farms = field(after, "farms") or []
        if len(earlier_farms) < 2 or len(farms) < 2:
            continue
        day = int(field(before, "day", (index - 1) // TURNS_PER_DAY) or 0)
        for seat in (0, 1):
            seat_events, refused, unreadable_count = events_from_two_steps(
                steps[index][seat], steps[index - 1][seat], earlier_farms[seat], farms[seat], day)
            for event in seat_events:
                event["seat"] = seat
                events.append(event)
            rejected[seat] += refused
            unreadable[seat] += unreadable_count
            row = resources[seat]
            row["quadrants"] = max(row["quadrants"], len(field(farms[seat], "unlocked_quadrants") or []))
            row["workers"] = max(row["workers"], len(positions_of(farms[seat])))
    return events, rejected, unreadable, resources


def run_pair(reference_path, production_path, seed):
    """One episode, the reference at seat 0 and our production at seat 1, then read the trace."""
    os.environ["PYTHONHASHSEED"] = "0"
    from kaggle_environments import make
    from tools.isolated_file_agent import IsolatedFileAgent

    with (IsolatedFileAgent(reference_path, reload_on_reset=True) as reference,
          IsolatedFileAgent(production_path, reload_on_reset=True) as production,
          recording_cash_ledger() as (fills, snapshots, settings)):
        env = make("kaggriculture", configuration={"seed": int(seed)})
        env.run([reference, production])
        statuses = [str(field(state, "status")) for state in env.steps[-1]]
        rewards = [float(field(state, "reward")) for state in env.steps[-1]]
        multiplier = int(settings["hire_multiplier"])

    events, refused, unreadable, resources = trace_episode(env.steps)
    crops = {}
    for crop in (RULE_CROP,) + OTHER_CROPS:
        counts = {}
        for seat, side in ((0, "reference"), (1, "production")):
            row = count_events(events, seat, crop)
            row["decisions_refused_by_the_engine"] = refused[seat]
            row["positions_the_instrument_could_not_read"] = unreadable[seat]
            sold_units, bought_units = filled_market_units(fills, seat, crop)
            row["units_sold"] = sold_units
            row["units_bought"] = bought_units
            row["units_held_or_lost"] = (row["units_harvested"] + bought_units - sold_units)
            counts[side] = row
        if any(counts[side]["plantings"] or counts[side]["units_harvested"] for side in counts):
            crops[crop] = counts
    identity = {}
    for seat, side in ((0, "reference"), (1, "production")):
        account = account_seat(seat, [row for row in fills if row["seat"] == seat],
                               [row for row in snapshots if row["seat"] == seat], 3000, multiplier)
        identity[side] = account["identity_residual"]
    return {"seed": int(seed), "statuses": statuses, "rewards": rewards, "crops": crops,
            "identity_residuals": identity,
            "resources": {"reference": dict(resources[0]), "production": dict(resources[1])}}


def _worker(arguments):
    reference_path, production_path, seed = arguments
    try:
        return run_pair(reference_path, production_path, seed)
    except Exception as error:
        return {"seed": int(seed), "failed": "%s: %s" % (type(error).__name__, error)}


def summarise(values):
    values = [float(value) for value in values]
    if not values:
        return {"clusters": 0, "mean": 0.0, "standard_deviation": 0.0, "standard_error": 0.0}
    mean = statistics.fmean(values)
    if len(values) < 2:
        return {"clusters": 1, "mean": round(mean, 4), "standard_deviation": 0.0,
                "standard_error": 0.0}
    spread = statistics.stdev(values)
    return {"clusters": len(values), "mean": round(mean, 4),
            "standard_deviation": round(spread, 4),
            "standard_error": round(spread / len(values) ** 0.5, 4),
            "minimum": round(min(values), 4), "maximum": round(max(values), 4),
            "minimum_detectable_difference_80pct_power": round(2.8 * spread / len(values) ** 0.5, 4)}


MEASURED_FIELDS = ("plantings", "harvests", "units_harvested", "units_sold", "units_bought",
                   "units_held_or_lost", "water_events", "units_added_by_water",
                   "fertilize_events", "mean_age_at_harvest",
                   "decisions_refused_by_the_engine",
                   "positions_the_instrument_could_not_read")


def aggregate(runs, crop=RULE_CROP):
    """Per-cluster means, their spread, and how many watched actions could not be attributed."""
    blank = dict.fromkeys(MEASURED_FIELDS, 0.0)
    sides = {side: [field(run.get("crops", {}), crop, {}).get(side) or blank for run in runs]
             for side in ("reference", "production")}
    means = {side: {name: statistics.fmean(row[name] for row in rows) for name in MEASURED_FIELDS}
             for side, rows in sides.items()}
    spread = {name: {side: summarise([row[name] for row in rows])
                     for side, rows in sides.items()}
              for name in ("plantings", "harvests", "units_harvested", "units_sold",
                           "units_held_or_lost")}
    refusals = {side: {"refused": sum(row["decisions_refused_by_the_engine"] for row in rows),
                       "unreadable": sum(row["positions_the_instrument_could_not_read"] for row in rows)}
                for side, rows in sides.items()}
    return means, spread, refusals


def split_output_difference(reference, ours):
    """Split the harvested-units gap exactly, then split the residual term again.

    Wheat is not an ongoing crop in this engine, so a second harvest of one planting should not
    appear. If it does, the re-split shows it as the harvests-per-planting term instead of hiding it.
    """
    def ratio(row, numerator, denominator):
        return (row[numerator] / row[denominator]) if row[denominator] else 0.0

    gap = reference["units_harvested"] - ours["units_harvested"]
    reference_output = ratio(reference, "units_harvested", "plantings")
    our_output = ratio(ours, "units_harvested", "plantings")
    planting_term = (reference["plantings"] - ours["plantings"]) * reference_output
    output_term = (reference_output - our_output) * ours["plantings"]
    reference_per_harvest = ratio(reference, "units_harvested", "harvests")
    our_per_harvest = ratio(ours, "units_harvested", "harvests")
    reference_cuts = ratio(reference, "harvests", "plantings")
    our_cuts = ratio(ours, "harvests", "plantings")
    cut_term = (reference_cuts - our_cuts) * reference_per_harvest * ours["plantings"]
    maturity_term = (reference_per_harvest - our_per_harvest) * our_cuts * ours["plantings"]
    return {"units_gap": round(gap, 4),
            "reference_plantings": round(reference["plantings"], 4),
            "our_plantings": round(ours["plantings"], 4),
            "reference_units_per_planting": round(reference_output, 4),
            "our_units_per_planting": round(our_output, 4),
            "reference_units_per_harvest": round(reference_per_harvest, 4),
            "our_units_per_harvest": round(our_per_harvest, 4),
            "planting_term": round(planting_term, 4), "output_term": round(output_term, 4),
            "planting_share_of_gap": round(planting_term / gap, 4) if gap else 0.0,
            "output_share_of_gap": round(output_term / gap, 4) if gap else 0.0,
            "unexplained_share": round(1.0 - (planting_term + output_term) / gap, 6) if gap else 0.0,
            "output_term_split": {"harvests_per_planting": round(cut_term, 4),
                                  "units_per_harvest": round(maturity_term, 4),
                                  "sum": round(cut_term + maturity_term, 4)}}


def decide(decompositions, counts_by_side):
    """Apply the pre-declared Stage A rule per reference: attribution plus feasibility."""
    verdict = {}
    for name, split in decompositions.items():
        shares = {"plantings": split["planting_share_of_gap"], "output": split["output_share_of_gap"]}
        winner = max(shares, key=lambda key: shares[key])
        pair = split["planting_share_of_gap"] + split["output_share_of_gap"]
        theirs, ours = counts_by_side[name], counts_by_side["production"]
        verdict[name] = {
            "split": split,
            "attributed_factor": winner if split["units_gap"] else "none",
            "attributed_share": round(shares[winner], 4),
            "pair_share": round(pair, 4),
            "single_factor_rule_met": bool(shares[winner] >= SINGLE_FACTOR_SHARE),
            "pair_rule_met": bool(pair >= PAIR_SHARE),
            "feasible_on_our_land": bool(theirs["quadrants"] - ours["quadrants"]
                                         <= LAND_AND_CREW_TOLERANCE),
            "feasible_on_our_crew": bool(theirs["workers"] - ours["workers"]
                                         <= LAND_AND_CREW_TOLERANCE),
        }
        verdict[name]["stage_A_prediction_met"] = bool(
            verdict[name]["single_factor_rule_met"] and verdict[name]["pair_rule_met"]
            and verdict[name]["feasible_on_our_land"] and verdict[name]["feasible_on_our_crew"])
    return verdict


def self_test():
    checks = []

    def add(label, condition):
        checks.append((label, bool(condition)))

    def plant(crop, day, units=1, watered=False, fertilized=-1):
        return {"kind": "PLANT", "crop": crop, "planted_day": day, "watered_today": watered,
                "consecutive_unwatered": 1, "yield_units": units, "max_lifespan_step": 999,
                "fertilized_until_day": fertilized}

    event = classify_tile_change("PLANT", None, plant("WHEAT", 4), 4)
    add("a planting on an empty owned tile is a plant event", event and event["crop"] == "WHEAT")
    add("a planting onto an occupied tile is not recorded as a planting",
        classify_tile_change("PLANT", plant("WHEAT", 1), plant("WHEAT", 1), 4) is None)
    add("a planting onto a locked tile is not recorded as a planting",
        classify_tile_change("PLANT", "LOCKED", "LOCKED", 4) is None)

    harvested = classify_tile_change("HARVEST", plant("WHEAT", 2, units=6), None, 6)
    add("a harvest records the units the tile was holding",
        harvested and harvested["units"] == 6 and harvested["age_days"] == 4)
    add("a harvest of an empty yield is not counted",
        classify_tile_change("HARVEST", plant("WHEAT", 2, units=0),
                             plant("WHEAT", 2, units=0), 6) is None)
    add("an ongoing crop cut is recognised by the tile staying with zero yield",
        classify_tile_change("HARVEST", plant("COW", 2, units=3),
                             plant("COW", 2, units=0), 6) is not None)

    watered = classify_tile_change("WATER", plant("WHEAT", 2, units=3),
                                   plant("WHEAT", 2, units=4, watered=True), 4)
    add("a watering that raised the yield is recorded with its gain", watered and watered["units"] == 1)
    add("a watering on bare ground is not recorded",
        classify_tile_change("WATER", None, None, 4) is None)
    add("a second watering on a watered plant is not recorded",
        classify_tile_change("WATER", plant("WHEAT", 2, units=3, watered=True),
                             plant("WHEAT", 2, units=3, watered=True), 4) is None)

    fertilised = classify_tile_change("FERTILIZE", plant("WHEAT", 2, units=3),
                                       plant("WHEAT", 2, units=3, fertilized=5), 4)
    add("fertiliser that pushed the covered day forward is recorded",
        fertilised and fertilised["event"] == "fertilize")
    add("fertiliser that changed nothing is not recorded",
        classify_tile_change("FERTILIZE", plant("WHEAT", 2, units=3),
                             plant("WHEAT", 2, units=3), 4) is None)

    def farm_with(tile):
        rows = [[None] * 10 for _ in range(10)]
        rows[4][3] = tile
        return {"farmer": [3, 4], "hands": [[3, 5]], "tiles": rows,
                "unlocked_quadrants": ["NW"], "money": 500}

    grown = plant("WHEAT", 2, units=5)
    cut, missed, unreadable = events_from_two_steps(
        {"action": {"farmer": ["HARVEST"], "hands": [["PASS"]]}, "step": 101},
        {"action": {}, "step": 102}, farm_with(grown), farm_with(None), 6)
    add("a harvest read from two consecutive observations carries the units the tile held",
        len(cut) == 1 and cut[0]["units"] == 5 and cut[0]["crop"] == "WHEAT" and cut[0]["step"] == 101)
    add("a unit that did nothing is not counted as a decision at all", missed == 0)
    add("no tile position was unreadable in that episode", unreadable == 0)

    def farm_at(row, column, tile):
        farm = farm_with(tile)
        farm["tiles"][4][3] = None
        farm["tiles"][row][column] = tile
        return farm

    planted, missed, unreadable = events_from_two_steps(
        {"action": {"farmer": ["PASS"], "hands": [["PLANT", "WHEAT"]]}, "step": 100},
        {"action": {}, "step": 101}, farm_at(5, 3, None),
        farm_at(5, 3, plant("WHEAT", 2, units=1)), 2)
    add("a hand planting is attributed to the tile it filled",
        len(planted) == 1 and planted[0]["event"] == "plant" and planted[0]["crop"] == "WHEAT")
    add("a turn whose only crop action succeeded reports no rejected decision", missed == 0)

    rejected, missed, unreadable = events_from_two_steps(
        {"action": {"farmer": ["PLANT", "WHEAT"], "hands": [["PASS"]]}, "step": 100},
        {"action": {}, "step": 101}, farm_with(None), farm_with(None), 2)
    add("a planting the engine refused leaves no event and raises the unattributed count",
        rejected == [] and missed == 1)

    def fill(op, item, seat=0):
        return {"seat": seat, "item": item, "op": op, "price": 30, "step": 1}

    sold_units, bought_units = filled_market_units(
        [fill("SELL", "WHEAT"), fill("SELL", "WHEAT"), fill("BUY_PRODUCT", "WHEAT"),
         fill("SELL", "CARROT"), fill("SELL", "WHEAT", seat=1)], "0" and 0, "WHEAT")
    add("sold and bought units are counted per committed fill, not per order line",
        sold_units == 2 and bought_units == 1)
    add("another seat's fills stay out of this count",
        filled_market_units([fill("SELL", "WHEAT", seat=1)], 0, "WHEAT") == (0, 0))
    add("a different crop is never counted into the wheat book",
        filled_market_units([fill("SELL", "CARROT")], 0, "WHEAT") == (0, 0))

    split = split_output_difference({"plantings": 60, "harvests": 58, "units_harvested": 278},
                                    {"plantings": 40, "harvests": 39, "units_harvested": 150})
    add("the two terms add back to the whole difference by algebra",
        abs(split["planting_term"] + split["output_term"] - split["units_gap"]) < 1e-6
        and abs(split["unexplained_share"]) < 1e-6)
    add("a bigger book at similar output per planting lands mostly in the planting term",
        0.6 < split["planting_share_of_gap"] < 0.95)
    add("the output term re-splits into cuts per planting and units per cut",
        abs(split["output_term_split"]["sum"] - split["output_term"]) < 0.05)
    add("a difference made only of extra cuts shows no planting term",
        split_output_difference({"plantings": 40, "harvests": 78, "units_harvested": 300},
                                {"plantings": 40, "harvests": 40, "units_harvested": 154})
        ["planting_share_of_gap"] == 0.0)
    add("an identical book splits into no gap",
        split_output_difference({"plantings": 40, "harvests": 39, "units_harvested": 150},
                                {"plantings": 40, "harvests": 39, "units_harvested": 150})
        ["units_gap"] == 0)

    counts = {"pipe7": {"quadrants": 3, "workers": 6}, "production": {"quadrants": 3, "workers": 6}}
    verdict = decide({"pipe7": split}, counts)
    add("a dominant planting term passes the single factor rule",
        verdict["pipe7"]["single_factor_rule_met"]
        and verdict["pipe7"]["attributed_factor"] == "plantings")
    add("land and crew within one unit counts as feasible",
        verdict["pipe7"]["feasible_on_our_land"] and verdict["pipe7"]["feasible_on_our_crew"])
    stretched = decide({"pipe7": split}, {"pipe7": {"quadrants": 5, "workers": 9},
                                          "production": {"quadrants": 3, "workers": 6}})
    add("more land or crew than we hold fails the feasibility bound",
        not stretched["pipe7"]["stage_A_prediction_met"])

    failures = [label for label, passed in checks if not passed]
    for label, passed in checks:
        print("%s %s" % ("PASS" if passed else "FAIL", label))
    print("%d/%d checks passed" % (len(checks) - len(failures), len(checks)))
    return 1 if failures else 0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--production", default=os.path.join(ROOT, "main.py"))
    parser.add_argument("--reference", action="append", default=[], help="NAME=path")
    parser.add_argument("--seeds", required=True)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--out", default="")
    parser.add_argument("--sha", action="append", default=[], help="NAME=hex identity pins")
    parser.add_argument("--self-test", action="store_true")
    arguments = parser.parse_args()
    if arguments.self_test:
        return self_test()

    pins = dict(pair.split("=", 1) for pair in arguments.sha)
    if pins.get("production"):
        require_hash(arguments.production, pins["production"], "production")
    references = {}
    for pair in arguments.reference:
        name, path = pair.split("=", 1)
        require_hash(path, pins.get(name) or source_hash(path), name)
        references[name] = path
    if not references:
        raise SystemExit("at least one --reference NAME=path is required")

    low, high = (int(value) for value in arguments.seeds.split("-"))
    seeds = list(range(low, high + 1))
    started = datetime.now(timezone.utc)
    runs_by_reference = {}
    with ProcessPoolExecutor(max_workers=arguments.workers,
                             mp_context=multiprocessing.get_context("spawn")) as pool:
        for name, path in references.items():
            runs_by_reference[name] = list(
                pool.map(_worker, [(path, arguments.production, seed) for seed in seeds]))
    elapsed = (datetime.now(timezone.utc) - started).total_seconds()

    failed = [run for runs in runs_by_reference.values() for run in runs if "failed" in run]
    means_by_reference = {}
    counts_by_side = {}
    decompositions = {}
    refusals_total = {}
    for name, runs in runs_by_reference.items():
        if len([run for run in runs if "crops" in run]) != len(runs):
            raise SystemExit("reference %s lost episodes" % name)
        means, spread, refusals = aggregate(runs)
        means_by_reference[name] = {
            "means": {side: {key: round(value, 3) for key, value in row.items()}
                      for side, row in means.items()},
            "spread": spread,
            "cash": summarise([run["rewards"][0] for run in runs]),
            "our_cash": summarise([run["rewards"][1] for run in runs])}
        refusals_total[name] = refusals
        counts_by_side[name] = {"quadrants": max(run["resources"]["reference"]["quadrants"]
                                                 for run in runs),
                                "workers": max(run["resources"]["reference"]["workers"] for run in runs)}
        decompositions[name] = split_output_difference(means["reference"], means["production"])
    counts_by_side["production"] = {
        "quadrants": max(run["resources"]["production"]["quadrants"]
                         for runs in runs_by_reference.values() for run in runs),
        "workers": max(run["resources"]["production"]["workers"]
                       for runs in runs_by_reference.values() for run in runs)}
    verdict = decide(decompositions, counts_by_side)

    print("%d clusters per reference, %d failed episodes, %.1f seconds"
          % (len(seeds), len(failed), elapsed))
    for name, row in means_by_reference.items():
        ours, theirs = row["means"]["production"], row["means"]["reference"]
        print("  %-8s ours -> theirs | plant %6.1f -> %6.1f | harvest %6.1f -> %6.1f"
              " | units cut %6.1f -> %6.1f | per planting %5.2f -> %5.2f | per harvest %5.2f -> %5.2f"
              " | age %4.1f -> %4.1f | units sold %6.1f -> %6.1f | kept or lost %6.1f -> %6.1f"
              " | water %5.1f -> %5.1f | fertilise %4.1f -> %4.1f | cash %.0f vs %.0f"
              % (name, ours["plantings"], theirs["plantings"],
                 ours["harvests"], theirs["harvests"],
                 ours["units_harvested"], theirs["units_harvested"],
                 ours["units_harvested"] / max(1.0, ours["plantings"]),
                 theirs["units_harvested"] / max(1.0, theirs["plantings"]),
                 ours["units_harvested"] / max(1.0, ours["harvests"]),
                 theirs["units_harvested"] / max(1.0, theirs["harvests"]),
                 ours["mean_age_at_harvest"], theirs["mean_age_at_harvest"],
                 ours["units_sold"], theirs["units_sold"],
                 ours["units_held_or_lost"], theirs["units_held_or_lost"],
                 ours["water_events"], theirs["water_events"],
                 ours["fertilize_events"], theirs["fertilize_events"],
                 row["our_cash"]["mean"], row["cash"]["mean"]))
        print("           planting term %.1f, output term %.1f of a %.1f unit gap; their land %s"
              " crew %s against ours %s %s; unattributed %d reference and %d ours"
              % (verdict[name]["split"]["planting_term"], verdict[name]["split"]["output_term"],
                 verdict[name]["split"]["units_gap"], counts_by_side[name]["quadrants"],
                 counts_by_side[name]["workers"], counts_by_side["production"]["quadrants"],
                 counts_by_side["production"]["workers"],
                 refusals_total[name]["reference"]["refused"],
                 refusals_total[name]["production"]["refused"]))
        if refusals_total[name]["reference"]["unreadable"] or refusals_total[name]["production"]["unreadable"]:
            raise SystemExit("the instrument could not read %d tile positions, so the attribution is "
                             "not trustworthy" % (refusals_total[name]["reference"]["unreadable"]
                                                   + refusals_total[name]["production"]["unreadable"]))
        residuals = [abs(run["identity_residuals"][side]) for run in runs_by_reference[name]
                     for side in ("reference", "production")]
        if max(residuals) > 1e-6:
            raise SystemExit("the cash identity does not close on this panel")
    for name, row in verdict.items():
        print("  %-8s factor %s share %.3f, pair %.3f, unexplained %.3f, met=%s"
              % (name, row["attributed_factor"], row["attributed_share"], row["pair_share"],
                 row["split"]["unexplained_share"], row["stage_A_prediction_met"]))

    payload = {"schema_version": 1, "kind": "wheat_output_source_stage_a", "card": CARD,
               "captured_at": started.isoformat(), "source": " ".join(sys.argv),
               "seeds": seeds, "wall_seconds": round(elapsed, 2),
               "engine_pin": "kaggle-environments 1.32.7",
               "instrument": "post-hoc reading of the recorded step trace, no engine patch",
               "rule_crop": RULE_CROP, "single_factor_share": SINGLE_FACTOR_SHARE,
               "pair_share": PAIR_SHARE, "land_and_crew_tolerance": LAND_AND_CREW_TOLERANCE,
               "production_source_sha256": source_hash(arguments.production),
               "reference_source_sha256": {name: source_hash(path)
                                           for name, path in references.items()},
               "failed_episodes": failed, "per_cluster_means": means_by_reference,
               "resources": counts_by_side,
               "engine_refused_decisions_and_unreadable_positions": refusals_total,
               "verdict": verdict,
               "runs": runs_by_reference}
    if failed:
        raise SystemExit("refusing to publish Stage A with failed episodes")
    if arguments.out:
        os.makedirs(arguments.out, exist_ok=True)
        destination = os.path.join(arguments.out, "stage_a.json")
        with open(destination, "w", encoding="utf-8") as handle:
            json.dump(payload, handle, ensure_ascii=False, indent=1)
        print("wrote", destination)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
