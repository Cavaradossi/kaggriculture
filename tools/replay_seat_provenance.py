#!/usr/bin/env python3
"""Stage B of CARD-TOP-TIER-CASH-PROVENANCE-20260919: profile one replay seat.

Reads a recorded episode and reports, for one seat, where its money came from and
where its worker actions went. Nothing is simulated: money deltas, hand counts and
quadrant counts are taken from the recorded observations, and only the two atomic
money sites that the pinned engine prices deterministically (hire and land) are
recomputed, because both of their acceptance conditions are directly visible.

The engine changes a farm's money at six places, all inside market processing:
SELL credit, BUY_PRODUCT, BUY_SEED, BUY_ANIMAL cost, hire cost and land cost.
Hire and land are atomic and observable, so their cost is exact. Sell and buy are
quoted per committed unit, and the quote moves as the shared inventory moves, so
their money cannot be recomputed from the recorded price. This instrument therefore
measures the trade total from the money delta and classifies the step by which
order kinds it contained: a step with only sells is sell credit, a step with only
buys is purchase cost, and a step that mixes them is reported separately instead
of being guessed.

Offline research instrument. It never runs online and never touches production.
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import os
import statistics
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import kaggle_environments.envs.kaggriculture.kaggriculture as engine  # noqa: E402

CARD = "CARD-TOP-TIER-CASH-PROVENANCE-20260919"
BUY_OPS = ("BUY_PRODUCT", "BUY_SEED", "BUY_ANIMAL")
SELL_OP = "SELL"
ATOMIC_OPS = ("HIRE", "BUY_LAND")
DIRECTIONS = ("NORTH", "SOUTH", "EAST", "WEST")
CHECKPOINT_DAYS = (3, 7, 14, 21, 28)
ANIMALS = ("COW", "SHEEP", "GOOSE")


def load_episode(path):
    opener = gzip.open if path.endswith(".gz") else open
    with opener(path, "rt", encoding="utf-8") as handle:
        return json.load(handle)


def hire_cost(hires_already_today, multiplier):
    value, following = 1, 1
    for _ in range(hires_already_today):
        value, following = following, value + following
    return multiplier * value


def land_cost(unlocked_quadrants_before_purchase):
    return engine.LAND_PRICES[unlocked_quadrants_before_purchase - 1]


def flatten_tiles(farm):
    tiles = farm.get("tiles") or []
    flat = []
    for row in tiles:
        if isinstance(row, list):
            flat.extend(item for item in row if isinstance(item, dict))
        elif isinstance(row, dict):
            flat.append(row)
    return flat


def work_verbs(action):
    """Every worker command issued this step, farmer first, then each hand."""
    verbs = []
    farmer = action.get("farmer") or []
    commands = [farmer, *(action.get("hands") or [])]
    for command in commands:
        verb = command[0] if isinstance(command, list) and command else "PASS"
        verbs.append(verb if verb in DIRECTIONS else verb.split(" ")[0])
    return verbs


def market_orders(action):
    orders = []
    for order in action.get("market") or []:
        if not isinstance(order, list) or not order:
            continue
        op = order[0]
        item = order[1] if len(order) >= 2 else None
        try:
            quantity = int(order[2]) if len(order) >= 3 else 1
        except (TypeError, ValueError):
            quantity = 1
        orders.append((op, item, max(1, quantity) if op not in ATOMIC_OPS else 1))
    return orders


def state_snapshot(farm, private, town, day):
    tiles = flatten_tiles(farm)
    plants = [tile for tile in tiles if tile.get("kind") == "PLANT"]
    shed = private.get("shed") or {}
    return {
        "day": day,
        "money": float(farm.get("money") or 0),
        "quadrants": len(farm.get("unlocked_quadrants") or []),
        "workers": 1 + len(farm.get("hands") or []),
        "planted_tiles": len(plants),
        "crops": dict(sorted(Counter(str(tile.get("crop")) for tile in plants).items())),
        "fertilised_tiles": sum(1 for tile in plants
                                if int(tile.get("fertilized_until_day") or -1) > day),
        "watered_tiles": sum(1 for tile in plants if tile.get("watered_today")),
        "animals": {name: int(shed.get(name) or 0) for name in ANIMALS},
        "shed_units": sum(int(value or 0) for key, value in shed.items()
                          if key not in ANIMALS),
        "seeds_held": sum(int(value or 0) for value in (private.get("seeds") or {}).values()),
        "shops_unlocked": len(town.get("unlocked_shops") or []),
    }


def profile_seat(episode, seat, hire_multiplier):
    steps = episode["steps"]
    names = (episode.get("info") or {}).get("TeamNames") or [None, None]
    first = steps[0][seat]["observation"]
    opening = float(first["farms"][seat]["money"])
    running = {
        "hire_spend": 0.0, "land_spend": 0.0,
        "sell_credit": 0.0, "purchase_cost": 0.0, "mixed_trade_net": 0.0,
    }
    ambiguous_steps = 0
    orders_issued = Counter()
    units_issued = Counter()
    verbs = Counter()
    checkpoints = {}
    previous = first
    for index in range(len(steps) - 1):
        own = steps[index][seat]
        later = steps[index + 1][seat]["observation"]
        action = own.get("action") or {}
        observation = own["observation"]
        farm_now, farm_next = observation["farms"][seat], later["farms"][seat]
        day = int(later.get("day", observation.get("day", 0)) or 0)
        delta = float(farm_next["money"]) - float(farm_now["money"])
        orders = market_orders(action)

        accepted_hires = (len(farm_next.get("hands") or []) - len(farm_now.get("hands") or []))
        accepted_lands = (len(farm_next.get("unlocked_quadrants") or [])
                          - len(farm_now.get("unlocked_quadrants") or []))
        requested_hires = sum(1 for order in orders if order[0] == "HIRE")
        requested_lands = sum(1 for order in orders if order[0] == "BUY_LAND")
        hire_cost_total = sum(
            hire_cost(int(farm_now.get("hires_today") or 0) + order_index, hire_multiplier)
            for order_index in range(min(accepted_hires, requested_hires)))
        land_cost_total = sum(
            land_cost(len(farm_now.get("unlocked_quadrants") or []) + order_index)
            for order_index in range(min(accepted_lands, requested_lands)))
        running["hire_spend"] += hire_cost_total
        running["land_spend"] += land_cost_total
        kinds = {op for op, _item, _quantity in orders}
        trade = delta + hire_cost_total + land_cost_total
        if kinds & set(BUY_OPS) and kinds & {SELL_OP}:
            running["mixed_trade_net"] += trade
            ambiguous_steps += 1
        elif kinds & {SELL_OP}:
            running["sell_credit"] += trade
        elif kinds & set(BUY_OPS):
            running["purchase_cost"] -= trade
        elif trade:
            ambiguous_steps += 1
            running["mixed_trade_net"] += trade

        if day in CHECKPOINT_DAYS and day not in checkpoints:
            checkpoints[day] = state_snapshot(farm_next, later.get("private") or {},
                                             later.get("town") or {}, day)
        previous = later

    # Money attribution stops one step short because it needs a following observation;
    # orders and worker commands are tallied over every step, including the last one.
    for pair in steps:
        for op, item, quantity in market_orders(pair[seat].get("action") or {}):
            orders_issued[op] += 1
            if item:
                units_issued[f"{op} {item}"] += quantity
        for verb in work_verbs(pair[seat].get("action") or {}):
            verbs[verb] += 1

    final_observation = previous
    final_farm = final_observation["farms"][seat]
    reward = float((episode.get("rewards") or [0, 0])[seat])
    last_step_unapplied = reward - float(final_farm["money"])
    return {
        "episode_id": (episode.get("info") or {}).get("EpisodeId"),
        "seat": seat,
        "team_name": names[seat] if seat < len(names) else None,
        "opponent_name": names[1 - seat] if 1 - seat < len(names) else None,
        "seed": (episode.get("info") or {}).get("seed"),
        "status": steps[-1][seat].get("status"),
        "opening_money": opening,
        "final_money_from_observations": float(final_farm["money"]),
        "reward": reward,
        "money_unapplied_in_last_step": last_step_unapplied,
        "provenance": running,
        "identity_residual": round(opening + running["sell_credit"] - running["purchase_cost"]
                                   + running["mixed_trade_net"] - running["hire_spend"]
                                   - running["land_spend"] - float(final_farm["money"]), 4),
        "ambiguous_money_steps": ambiguous_steps,
        "orders_issued": dict(orders_issued),
        "units_issued": dict(units_issued),
        "worker_actions": dict(verbs),
        "checkpoints": {str(day): checkpoints[day] for day in sorted(checkpoints)},
        "final_state": state_snapshot(final_farm, final_observation.get("private") or {},
                                      final_observation.get("town") or {},
                                      int(final_observation.get("day") or 0)),
    }


def profile_episode(path, hire_multiplier):
    episode = load_episode(path)
    names = (episode.get("info") or {}).get("TeamNames") or []
    return [profile_seat(episode, seat, hire_multiplier) for seat in range(min(2, len(names)))]


def aggregate(profiles):
    """Mean of each scalar quantity per team, with the team as the reporting unit."""
    by_team = defaultdict(list)
    for row in profiles:
        if row["team_name"]:
            by_team[row["team_name"]].append(row)
    summary = {}
    for team, rows in by_team.items():
        scalar_keys = ("opening_money", "reward", "ambiguous_money_steps")
        entry = {"episodes": len(rows),
                 "seats": sorted({row["seat"] for row in rows})}
        for key in scalar_keys:
            entry[key] = round(statistics.fmean(row[key] for row in rows), 2)
        for group in ("provenance", "final_state"):
            values = defaultdict(list)
            for row in rows:
                for key, value in row[group].items():
                    if isinstance(value, (int, float)):
                        values[key].append(float(value))
            entry[group] = {key: round(statistics.fmean(items), 3) for key, items in sorted(values.items())}
        for group in ("orders_issued", "units_issued", "worker_actions"):
            totals = defaultdict(list)
            for row in rows:
                for key, value in row[group].items():
                    totals[key].append(float(value))
            keys = set().union(*(set(row[group]) for row in rows)) if rows else set()
            entry[group] = {key: round(sum(totals.get(key, [])) / len(rows), 3) for key in sorted(keys)}
        entry["identity_residual_max_abs"] = max(abs(row["identity_residual"]) for row in rows)
        entry["last_step_unapplied_abs"] = max(abs(row["money_unapplied_in_last_step"]) for row in rows)
        summary[team] = entry
    return summary


def self_test():
    """Synthetic episodes with hand-built money paths, asserting every derivation."""
    checks = []

    def record(label, ok):
        checks.append((label, ok))

    first_land_price = engine.LAND_PRICES[0]

    def farm(money, quadrants=("NW",), hands=(), tiles=None):
        return {"money": money, "unlocked_quadrants": list(quadrants), "hands": list(hands),
                "hires_today": 0, "farmer": [0, 0], "tiles": tiles or []}

    def observation(day, our_farm, private=None):
        return {"day": day, "step": day, "hour": 0, "player": 0, "remainingOverageTime": 0,
                "farms": [our_farm, farm(1000.0)],
                "private": private or {"shed": {}, "seeds": {}, "inventories": []},
                "town": {"unlocked_shops": []},
                "market": {"inventory": {}, "prices": {}, "params": {}}}

    def step(action, our_farm, day=0, private=None):
        return [{"action": action, "observation": observation(day, our_farm, private),
                 "reward": 0, "status": "ACTIVE"},
                {"action": {}, "observation": observation(day, farm(1000.0)),
                 "reward": 0, "status": "ACTIVE"}]

    plant_tile = [{"kind": "PLANT", "crop": "WHEAT", "planted_day": 1, "yield_units": 3,
                   "watered_today": True, "fertilized_until_day": 9, "consecutive_unwatered": 0,
                   "max_lifespan_step": 900}]
    after_sell = farm(130.0, tiles=plant_tile)
    after_hire_and_land = farm(130.0 - 1.0 - first_land_price - 26.0,
                               quadrants=("NW", "NE"), hands=[[1, 1]], tiles=plant_tile)
    steps = [
        step({"farmer": ["HARVEST"], "hands": [["WATER"], ["PASS"], ["PASS"]],
              "market": [["SELL", "WHEAT", 2]]}, farm(100.0, tiles=plant_tile)),
        step({"farmer": ["PASS"], "hands": [["PASS"], ["PASS"]],
              "market": [["HIRE"], ["BUY_LAND"], ["BUY_SEED", "WHEAT", 2]]}, after_sell),
        step({"farmer": ["PASS"], "hands": [["PASS"]], "market": []}, after_hire_and_land,
             day=7, private={"shed": {}, "seeds": {"WHEAT": 2}, "inventories": []}),
    ]
    reward = after_hire_and_land["money"] + 5.0
    profile = profile_seat({"info": {"EpisodeId": 1, "TeamNames": ["Alpha", "Beta"], "seed": 7},
                            "rewards": [reward, 1000.0], "steps": steps}, 0, 1)

    record("hire cost is the engine Fibonacci curve from the visible hires_today",
           profile["provenance"]["hire_spend"] == 1.0)
    record("land cost follows the frozen price list from the visible quadrant count",
           profile["provenance"]["land_spend"] == first_land_price)
    record("a sell-only step is credited as sell revenue",
           profile["provenance"]["sell_credit"] == 30.0)
    record("a buy-only step is charged as purchase cost after hire and land are removed",
           profile["provenance"]["purchase_cost"] == 26.0)
    record("the money identity closes on the last recorded observation",
           abs(profile["identity_residual"]) < 1e-6)
    record("money that only the reward shows is reported, not folded in",
           profile["money_unapplied_in_last_step"] == 5.0)
    record("work verbs count the farmer and every hand, over all steps",
           profile["worker_actions"]["HARVEST"] == 1 and profile["worker_actions"]["WATER"] == 1
           and profile["worker_actions"]["PASS"] == 7)
    record("market orders are tallied by verb and by item",
           profile["orders_issued"]["SELL"] == 1 and profile["units_issued"]["BUY_SEED WHEAT"] == 2
           and profile["orders_issued"]["HIRE"] == 1)
    record("checkpoint state reads tiles from the observation",
           profile["checkpoints"]["7"]["fertilised_tiles"] == 1
           and profile["checkpoints"]["7"]["planted_tiles"] == 1)
    record("workers count the farmer as one", profile["final_state"]["workers"] == 2)

    mixed = json.loads(json.dumps(steps))
    mixed[0][0]["action"]["market"] = [["SELL", "WHEAT", 2], ["BUY_SEED", "WHEAT", 1]]
    mixed_profile = profile_seat({"info": {"EpisodeId": 1, "TeamNames": ["A", "B"], "seed": 7},
                                  "rewards": [reward, 1000.0], "steps": mixed}, 0, 1)
    record("a step that mixes sells and buys is quarantined, not guessed",
           abs(mixed_profile["provenance"]["mixed_trade_net"] - 30.0) < 1e-6
           and mixed_profile["provenance"]["sell_credit"] == 0.0)

    quiet = json.loads(json.dumps(steps))
    for pair in quiet:
        pair[0]["action"]["market"] = []
    quiet_profile = profile_seat({"info": {"EpisodeId": 1, "TeamNames": ["A", "B"], "seed": 7},
                                  "rewards": [reward, 1000.0], "steps": quiet}, 0, 1)
    record("money that moves with no requested order is counted as ambiguous",
           quiet_profile["ambiguous_money_steps"] == 2
           and quiet_profile["provenance"]["hire_spend"] == 0.0)

    opponent = profile_seat({"info": {"EpisodeId": 1, "TeamNames": ["Alpha", "Beta"], "seed": 7},
                             "rewards": [reward, 1000.0], "steps": steps}, 1, 1)
    record("the other seat is profiled independently", opponent["team_name"] == "Beta"
           and opponent["provenance"]["sell_credit"] == 0.0)

    summary = aggregate([profile, dict(profile, team_name="Alpha"), opponent])
    record("aggregation uses the team as the reporting unit",
           summary["Alpha"]["episodes"] == 2 and summary["Beta"]["episodes"] == 1
           and len(summary) == 2)

    failed = [label for label, ok in checks if not ok]
    print(json.dumps({"checks": len(checks), "failed": failed}, indent=2))
    return 1 if failed else 0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--episodes", nargs="*", default=[],
                        help="episode JSON or JSON.gz paths, or directories to scan")
    parser.add_argument("--teams", nargs="*", default=[],
                        help="optional restriction to these team names")
    parser.add_argument("--out", help="where to write the census JSON")
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--card", default=CARD)
    args = parser.parse_args()
    if args.self_test:
        return self_test()

    paths = []
    for item in args.episodes:
        if os.path.isdir(item):
            for name in sorted(os.listdir(item)):
                if name.endswith(".json") or name.endswith(".json.gz"):
                    paths.append(os.path.join(item, name))
        else:
            paths.append(item)
    if not paths:
        raise SystemExit("no episodes given")

    configuration = load_episode(paths[0]).get("configuration") or {}
    hire_multiplier = int(configuration.get("farmHandCostMult") or engine.FARM_HAND_COST_MULT)
    profiles = []
    failures = []
    for path in paths:
        try:
            profiles.extend(profile_episode(path, hire_multiplier))
        except Exception as error:  # a broken file is evidence about coverage, not a crash
            failures.append({"path": os.path.basename(path), "error": repr(error)})

    census = {
        "schema_version": 1,
        "kind": "top_tier_cash_provenance_census",
        "card": args.card,
        "captured_at": datetime.now(timezone.utc).isoformat(),
        "source": " ".join(["tools/replay_seat_provenance.py", *args.episodes]),
        "engine_pin": "kaggle-environments " + getattr(engine, "__version__", "pinned"),
        "hire_multiplier": hire_multiplier,
        "episodes": len(paths) - len({f["path"] for f in failures}),
        "unreadable": failures,
        "identity": {
            "worst_residual": max((abs(row["identity_residual"]) for row in profiles), default=0),
            "worst_last_step_unapplied": max(
                (abs(row["money_unapplied_in_last_step"]) for row in profiles), default=0),
        },
        "profiles": profiles,
        "by_team": aggregate(profiles),
    }
    text = json.dumps(census, indent=2, sort_keys=True, ensure_ascii=False)
    if args.out:
        os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
        with open(args.out, "w", encoding="utf-8") as handle:
            handle.write(text + "\n")
    print(json.dumps({"episodes": census["episodes"], "seats": len(profiles),
                      "teams": len(census["by_team"]),
                      "worst_residual": census["identity"]["worst_residual"],
                      "out": args.out}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
