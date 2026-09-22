"""Census whether the entry leaves its own feed chain short of wheat while cash sits idle.

The repository entry was measured (card CARD-PARENT-CHASSIS-DAY-VERB-ATTRIBUTION-20260921) holding
a day-minimum cash balance between 13,869 and 83,012 coins from day 11 on, while spending 300 to
470 a day, and finishing 9,258 coins behind the adopted package. Idle capital is only a strategy
option if something can be bought with it that pays. Wheat is the candidate: the engine's FEED verb
consumes one carried wheat per animal per day, an unfed animal escapes after two missed day
refreshes, and produce pays per interval (egg every day, milk every two, wool every three).

Two failure points are separated because only one of them is a market-order problem:

* a WHEAT pickup that stands shed-adjacent but finds the shed short. Buying that wheat is a market
  order, so it needs no worker to move and is in this lane;
* a FEED that lands on an animal whose unit carries no wheat, and a pickup attempted away from the
  shed. Both are routing facts about the tape, reported here and priced elsewhere.

Everything is read offline from recorded games, including private sheds and carried inventories,
which is legal for measurement and illegal for deployment.
"""
from __future__ import annotations

import argparse
import collections
import datetime as dt
import hashlib
import json
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from kaggle_environments import make  # noqa: E402

from tools.isolated_file_agent import IsolatedFileAgent  # noqa: E402
from tools.market_cash_recorder import cash_summary, recording  # noqa: E402
from tools.sell_price_calibration import load_engine_module  # noqa: E402

ENGINE, ENGINE_SOURCE = load_engine_module()
ENGINE_SOURCE = Path(ENGINE_SOURCE)
TURNS_PER_DAY = 24
LAST_STEP = 718
NET_VALUE_PER_DELIVERED_WHEAT = 40
NET_VALUE_PER_DELIVERED_FERTILIZER = 20
WHEAT_FUNDING_LINE_UNITS = 75
FERTILIZER_REPORT_LINE_UNITS = 150
BOARD_SIZE = int(ENGINE.__dict__.get("BOARD_SIZE", 10))

COUNTERS = ("wheat_pickup_attempt_units", "wheat_pickup_short_units",
            "wheat_pickup_short_units_purchasable", "wheat_pickup_off_shed_units",
            "fert_pickup_attempt_units", "fert_pickup_short_units",
            "fert_pickup_short_units_purchasable", "fert_pickup_off_shed_units",
            "feed_ok", "feed_blocked_no_carried_wheat", "feed_no_animal", "feed_already_fed",
            "fertilize_ok", "fertilize_blocked_no_carried", "fertilize_blocked_while_shed_held",
            "fertilize_not_plant", "fertilize_already_active",
            "verb_on_absent_unit", "animals_lost")
# The engine sells back exactly two inputs, and both are consumed from a unit's carried inventory.
PICKUP_PREFIX = {"WHEAT": "wheat", "FERTILIZER": "fert"}


def purchase_cost(item, inventory, quantity):
    """The engine's own buy path: each unit is quoted at the inventory that unit itself lowers."""
    total = 0
    for offset in range(quantity):
        total += max(ENGINE.PRICE_FLOOR, ENGINE.market_price(item, inventory - 1 - offset, None))
    return total


def _tile_at(farm, position):
    if not position:
        return None
    x, y = position[0], position[1]
    rows = farm.get("tiles") or []
    if y >= len(rows) or x >= len(rows[y]):
        return None
    return rows[y][x]


def _is_animal_structure(tile):
    return isinstance(tile, dict) and "animal" in tile


def census_arm(steps, seat, configuration):
    """Count every pickup and feed outcome for one seat of one recorded game."""
    counts = collections.Counter()
    animals_per_day = {}
    board_size = int(configuration.get("boardSize", BOARD_SIZE))
    capacity = int(configuration.get("shedCapacity", 100))
    max_orders = max(1, int(configuration.get("maxMarketOrdersPerTurn", 10)))
    for step in range(1, min(LAST_STEP + 1, len(steps))):
        basis = steps[step - 1][seat]["observation"]
        action = steps[step][seat].get("action") or {}
        farm = basis["farms"][seat]
        private = basis.get("private") or {}
        shed = private.get("shed") or {}
        inventories = private.get("inventories") or []
        market = basis["market"]
        positions = [farm.get("farmer")] + list(farm.get("hands") or [])
        orders = action.get("market") or []
        cash = float(farm["money"])
        shed_total = sum(int(value or 0) for value in shed.values())
        verbs = [action.get("farmer")] + list(action.get("hands") or [])
        if step % TURNS_PER_DAY == 0 or step == 1:
            animals_per_day[step // TURNS_PER_DAY] = sum(
                1 for row in (farm.get("tiles") or []) for tile in row if _is_animal_structure(tile))
        for index, verb in enumerate(verbs):
            if not verb:
                continue
            if index >= len(positions) or not positions[index]:
                counts["verb_on_absent_unit"] += 1
                continue
            operation = str(verb[0])
            carried = inventories[index] if index < len(inventories) else {}
            tile = _tile_at(farm, positions[index])
            day = step // TURNS_PER_DAY
            if (operation == "PICKUP" and len(verb) > 1
                    and str(verb[1]) in PICKUP_PREFIX):
                item = str(verb[1])
                prefix = PICKUP_PREFIX[item]
                requested = max(0, int(verb[2]) if len(verb) > 2 else 1)
                counts["%s_pickup_attempt_units" % prefix] += requested
                if not ENGINE._is_shed_adjacent(positions[index], board_size):
                    counts["%s_pickup_off_shed_units" % prefix] += requested
                    continue
                delivered = min(requested, int(shed.get(item, 0) or 0))
                short = requested - delivered
                if short <= 0:
                    continue
                counts["%s_pickup_short_units" % prefix] += short
                room = max(0, capacity - shed_total)
                slot_free = len([order for order in orders if order]) < max_orders
                cost = purchase_cost(item, int(market["inventory"].get(item, 0)), short)
                if cash >= cost and room >= short and slot_free:
                    counts["%s_pickup_short_units_purchasable" % prefix] += short
            elif operation == "FEED":
                if not _is_animal_structure(tile):
                    counts["feed_no_animal"] += 1
                elif tile.get("fed_today"):
                    counts["feed_already_fed"] += 1
                elif int(carried.get("WHEAT", 0) or 0) <= 0:
                    counts["feed_blocked_no_carried_wheat"] += 1
                else:
                    counts["feed_ok"] += 1
            elif operation == "FERTILIZE":
                if not (isinstance(tile, dict) and tile.get("kind") == "PLANT"):
                    counts["fertilize_not_plant"] += 1
                elif int(carried.get("FERTILIZER", 0) or 0) <= 0:
                    counts["fertilize_blocked_no_carried"] += 1
                    if int(shed.get("FERTILIZER", 0) or 0) > 0:
                        counts["fertilize_blocked_while_shed_held"] += 1
                elif int(tile.get("fertilized_until_day", -1) or -1) >= day + 2:
                    counts["fertilize_already_active"] += 1
                else:
                    counts["fertilize_ok"] += 1
    counts["animals_lost"] = sum(max(0, animals_per_day[day - 1] - animals_per_day[day])
                                 for day in sorted(animals_per_day) if day - 1 in animals_per_day)
    # A Counter omits keys it never touched, which would make the ledger schema depend on what a
    # particular game happened to do. Report every named counter, zero included.
    return {key: counts[key] for key in COUNTERS}


def play_arm(seed, first_is_parent, parent_path, chassis_path):
    """Run one paired game and census both seats."""
    with IsolatedFileAgent(parent_path) as parent, IsolatedFileAgent(chassis_path) as chassis:
        agents = [parent, chassis] if first_is_parent else [chassis, parent]
        env = make("kaggriculture", configuration={"seed": seed})
        with recording() as rows:
            env.run(agents)
    steps = [[{"observation": state.observation, "action": state.action, "status": state.status,
               "reward": state.reward} for state in step] for step in env.steps]
    parent_seat = 0 if first_is_parent else 1
    split = cash_summary(rows, steps)
    record = {"seed": seed, "parent_seat": parent_seat,
              "parent_reward": steps[-1][parent_seat]["reward"],
              "chassis_reward": steps[-1][1 - parent_seat]["reward"],
              "statuses": [steps[-1][parent_seat]["status"], steps[-1][1 - parent_seat]["status"]],
              "cash_checks": split["checks"],
              "parent_census": dict(census_arm(steps, parent_seat, env.configuration)),
              "chassis_census": dict(census_arm(steps, 1 - parent_seat, env.configuration)),
              "idle_cash_days": idle_cash_days(steps, parent_seat, split),
              "chassis_idle_cash_days": idle_cash_days(steps, 1 - parent_seat, split)}
    return record


def idle_cash_days(steps, seat, split, floor=5000.0, spend_ceiling=500.0):
    """Days whose minimum cash exceeded a floor while that day's own net movement stayed small."""
    days = []
    for day, bucket in sorted(split["days"][str(seat)].items(), key=lambda item: int(item[0])):
        first = int(day) * TURNS_PER_DAY
        last = min(first + TURNS_PER_DAY - 1, len(steps) - 1)
        lowest = min(float(steps[step][seat]["observation"]["farms"][seat]["money"])
                     for step in range(max(first - 1, 0), last + 1))
        spent = -float(bucket["spend_total"])
        if lowest > floor and spent < spend_ceiling:
            days.append(int(day))
    return {"days": days, "definition": "day minimum cash above %s coins and that day's own market "
                                        "spending below %s coins" % (floor, spend_ceiling)}


def summarise(records):
    """Per-cluster averages, the registered value bound, and the S0 gate reading."""
    clusters = collections.defaultdict(list)
    for record in records:
        clusters[record["seed"]].append(record)
    per_cluster = {}
    for side in ("parent", "chassis"):
        rows = []
        for seed, group in sorted(clusters.items()):
            merged = collections.Counter()
            for record in group:
                merged.update(record[side + "_census"])
            rows.append(merged)
        per_cluster[side] = {
            key: round(statistics.fmean(row[key] for row in rows), 2) for key in COUNTERS}
        per_cluster[side]["wheat_value_bound_coins"] = round(
            per_cluster[side]["wheat_pickup_short_units_purchasable"]
            * NET_VALUE_PER_DELIVERED_WHEAT, 1)
        per_cluster[side]["fert_value_bound_coins"] = round(
            per_cluster[side]["fert_pickup_short_units_purchasable"]
            * NET_VALUE_PER_DELIVERED_FERTILIZER, 1)
    margins = [statistics.fmean([item["parent_reward"] - item["chassis_reward"]
                                for item in group]) for group in clusters.values()]
    return {
        "records": len(records), "clusters": len(clusters),
        "mean_margin_parent_minus_chassis": round(statistics.fmean(margins), 1) if margins else None,
        "cash_identity_arms_ok": sum(1 for record in records
                                     if record["cash_checks"]["daily_identity_ok"]),
        "per_cluster": per_cluster,
        "idle_cash_days_parent": sorted({day for record in records
                                         for day in record["idle_cash_days"]["days"]}),
        "idle_cash_days_chassis": sorted({day for record in records
                                          for day in record["chassis_idle_cash_days"]["days"]}),
        "clusters_with_chassis_idle_day": sorted(
            seed for seed, group in clusters.items()
            if any(record["chassis_idle_cash_days"]["days"] for record in group)),
        "idle_cash_definition_parent": records[0]["idle_cash_days"]["definition"] if records else None,
        "wheat_funding_line_units_per_game": WHEAT_FUNDING_LINE_UNITS,
        "fert_report_line_units_per_game": FERTILIZER_REPORT_LINE_UNITS,
        "s0_gate_wheat": ("PASS" if per_cluster["parent"]["wheat_pickup_short_units_purchasable"]
                          >= WHEAT_FUNDING_LINE_UNITS else "FAIL"),
        "s0_gate_fertilizer": ("REPORT" if per_cluster["parent"]["fert_pickup_short_units_purchasable"]
                                >= FERTILIZER_REPORT_LINE_UNITS else "EMPTY"),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--parent", type=Path, default=ROOT / "main.py")
    parser.add_argument("--chassis", type=Path, required=True)
    parser.add_argument("--band-base", type=int, required=True)
    parser.add_argument("--clusters", type=int, default=8)
    parser.add_argument("--ledger", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()

    args.ledger.parent.mkdir(parents=True, exist_ok=True)
    done = set()
    if args.ledger.exists():
        for line in args.ledger.read_text(encoding="utf-8").splitlines():
            if line.strip():
                done.add(json.loads(line)["key"])
    for seed in range(args.band_base, args.band_base + args.clusters):
        for first_is_parent in (True, False):
            key = "%d:%s" % (seed, "parent_first" if first_is_parent else "chassis_first")
            if key in done:
                continue
            record = play_arm(seed, first_is_parent, args.parent, args.chassis)
            record = {"key": key, "captured_at": dt.datetime.now(dt.timezone.utc).isoformat(),
                      "parent_sha256": hashlib.sha256(args.parent.read_bytes()).hexdigest(),
                      "chassis_sha256": hashlib.sha256(args.chassis.read_bytes()).hexdigest(),
                      **record}
            with args.ledger.open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(record, ensure_ascii=False) + "\n")
            print(key, record["statuses"],
                  record["parent_census"]["wheat_pickup_short_units"],
                  record["parent_census"]["feed_blocked_no_carried_wheat"],
                  record["parent_census"]["fertilize_blocked_while_shed_held"], flush=True)
    records = [json.loads(line) for line in args.ledger.read_text(encoding="utf-8").splitlines()
               if line.strip()]
    report = {"kind": "idle_feed_capacity_census",
              "captured_at": dt.datetime.now(dt.timezone.utc).isoformat(),
              "source": "python tools/idle_feed_census.py --chassis %s --band-base %d "
                        "--clusters %d" % (args.chassis, args.band_base, args.clusters),
              "engine_source_sha256": hashlib.sha256(ENGINE_SOURCE.read_bytes()).hexdigest(),
              "value_bound": "one purchasable short wheat unit is credited at most %d coins, which "
                             "is below the engine's own per-fed-day produce value for every animal"
                             % NET_VALUE_PER_DELIVERED_WHEAT,
              **summarise(records)}
    args.out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: value for key, value in report.items() if key != "per_cluster"},
                     ensure_ascii=False, indent=2)[:1200])
    print(json.dumps(report["per_cluster"], ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
