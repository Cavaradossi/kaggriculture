"""Attribute the parent-to-chassis cash gap to days, verbs and products on paired play.

The repository entry and the adopted public package are run against each other on the same
seeds and both seats, and each game is decomposed into a per-day profile: cash, shed, land,
hires, every unit verb by product, every market order as submitted, and the coins the engine
itself moved, split into sale revenue against spending on seed, goods, animals, hires and land.
Differences are then split by whether reaching them needs only the market channel or a verb on
the tile a worker already stands on, versus moving a worker somewhere else. That split matters
because displacement was measured at -11 to -13 percent on this chassis, so a difference that can
only be captured by walking a worker is recorded, not built.

Writes one JSON line per (seed, seat, arm) so an interrupted run can resume, and never reads a
partial file as a result.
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
from tools.market_cash_recorder import recording, cash_summary  # noqa: E402

MOVEMENT_VERBS = {"NORTH", "SOUTH", "EAST", "WEST"}
REQUIRES_DIFFERENT_TILE = {"PLANT", "BUILD_COOP", "BUILD_PASTURE", "PLACE", "DIG"}
IN_PLACE_VERBS = {"WATER", "HARVEST", "FERTILIZE", "FEED", "CARE", "COLLECT_FERTILIZER",
                  "PICKUP", "DROP"}
TURNS_PER_DAY = 24
LAST_STEP = 718


def classify_verb(verb):
    if verb in MOVEMENT_VERBS:
        return "movement"
    if verb in REQUIRES_DIFFERENT_TILE:
        return "needs_different_tile"
    if verb in IN_PLACE_VERBS:
        return "in_place"
    return "other"


def decompose(steps, seat):
    """Build this seat's per-day profile out of the finished game states."""
    profile = {}
    for step in range(1, min(LAST_STEP + 1, len(steps))):
        state = steps[step][seat]
        observation = steps[step - 1][seat]["observation"]
        farm = observation["farms"][seat]
        shed = {item: int(qty or 0) for item, qty in
                ((observation.get("private") or {}).get("shed") or {}).items()}
        day = step // TURNS_PER_DAY
        bucket = profile.setdefault(day, {
            "money_start": float(farm["money"]), "money_end": 0.0,
            "shed_total": sum(shed.values()), "quadrants": len(farm["unlocked_quadrants"]),
            "hires_today": int(farm["hires_today"] or 0), "hands": len(farm["hands"] or []),
            "verbs": collections.Counter(), "verbs_by_class": collections.Counter(),
            "harvest_by_crop": collections.Counter(), "plant_by_crop": collections.Counter(),
            "market": {"sell_units": collections.Counter(), "sell_value_quoted": 0.0,
                       "sell_fills": collections.Counter(), "buy_wheat": 0, "buy_seed": {},
                       "orders_used": 0},
        })
        action = state.get("action") if isinstance(state, dict) else None
        action = (action or {})
        for worker in [action.get("farmer") or ["PASS"], *(action.get("hands") or [])]:
            if not worker:
                continue
            verb = str(worker[0])
            bucket["verbs"][verb] += 1
            bucket["verbs_by_class"][classify_verb(verb)] += 1
            if verb == "HARVEST" and len(worker) > 1:
                bucket["harvest_by_crop"][str(worker[1])] += 1
            elif verb == "PLANT" and len(worker) > 1:
                bucket["plant_by_crop"][str(worker[1])] += 1
        market = bucket["market"]
        for order in action.get("market") or []:
            if not order:
                continue
            market["orders_used"] += 1
            operation = order[0]
            if operation == "SELL" and len(order) > 2:
                item, quantity = str(order[1]), max(0, int(order[2] or 0))
                held = shed.get(item, 0)
                filled = min(quantity, held)
                market["sell_units"][item] += quantity
                market["sell_fills"][item] += filled
                price = int(observation["market"]["prices"].get(item, 0))
                market["sell_value_quoted"] += filled * price
                shed[item] = held - filled
            elif operation == "BUY_PRODUCT" and len(order) > 2:
                item = str(order[1])
                quantity = max(0, int(order[2] or 0))
                market["buy_wheat"] += quantity
                # No cost is derived here. The engine quotes a buy at the post-buy inventory and
                # can refuse on cash or capacity, and a turn's field verbs can fill a sell the
                # previous snapshot could not see, so the coin-exact split comes from watching the
                # engine itself in tools/market_cash_recorder.py. This column is only the request
                # side; duplicating that arithmetic here is how a silent drift starts.
        final = steps[min(step, len(steps) - 1)][seat]["observation"]["farms"][seat]
        bucket["money_end"] = float(final["money"])
    return {day: _plain(bucket) for day, bucket in sorted(profile.items())}


def _plain(bucket):
    out = dict(bucket)
    out["verbs"] = dict(bucket["verbs"])
    out["verbs_by_class"] = dict(bucket["verbs_by_class"])
    out["harvest_by_crop"] = dict(bucket["harvest_by_crop"])
    out["plant_by_crop"] = dict(bucket["plant_by_crop"])
    market = dict(bucket["market"])
    market["sell_units"] = dict(bucket["market"]["sell_units"])
    market["sell_fills"] = dict(bucket["market"]["sell_fills"])
    out["market"] = market
    return out


def play_pair(seed, first_is_parent, parent_path, chassis_path):
    """Run one game and return both seats' profiles plus the terminal cash of each."""
    with IsolatedFileAgent(parent_path) as parent, IsolatedFileAgent(chassis_path) as chassis:
        agents = [parent, chassis] if first_is_parent else [chassis, parent]
        env = make("kaggriculture", configuration={"seed": seed})
        with recording() as rows:
            env.run(agents)
    steps = [ [{ "observation": state.observation, "action": state.action,
                "status": state.status, "reward": state.reward} for state in step ]
              for step in env.steps ]
    parent_seat = 0 if first_is_parent else 1
    split = cash_summary(rows, steps)
    return {
        "seed": seed, "parent_seat": parent_seat,
        "parent_reward": steps[-1][parent_seat]["reward"],
        "chassis_reward": steps[-1][1 - parent_seat]["reward"],
        "statuses": [steps[-1][parent_seat]["status"], steps[-1][1 - parent_seat]["status"]],
        "cash_checks": split["checks"],
        "parent_profile": decompose(steps, parent_seat),
        "chassis_profile": decompose(steps, 1 - parent_seat),
        "parent_cash": split["days"][str(parent_seat)],
        "chassis_cash": split["days"][str(1 - parent_seat)],
    }


def summarise(records):
    """Per-cluster gaps by day, verb class and product, with a bootstrap interval."""
    if not records:
        return {"records": 0}
    clusters = {}
    for record in records:
        clusters.setdefault(record["seed"], []).append(record)
    per_cluster = []
    for seed, group in sorted(clusters.items()):
        margin = sum(item["parent_reward"] - item["chassis_reward"] for item in group) / len(group)
        by_day = collections.defaultdict(float)
        by_class = collections.defaultdict(float)
        sell_gap = collections.defaultdict(float)
        for item in group:
            for day in set(item["parent_profile"]) | set(item["chassis_profile"]):
                parent = item["parent_profile"].get(day, {})
                chassis = item["chassis_profile"].get(day, {})
                by_day[day] += (chassis.get("money_end", 0.0) or 0.0) - \
                    (parent.get("money_start", 0.0) or 0.0) - \
                    ((parent.get("money_end", 0.0) or 0.0) - (parent.get("money_start", 0.0) or 0.0))
                for verb_class, count in (chassis.get("verbs_by_class") or {}).items():
                    by_class[verb_class] += count - (parent.get("verbs_by_class") or {}).get(verb_class, 0)
                for item_name, quantity in (chassis.get("market", {}).get("sell_units") or {}).items():
                    sell_gap[item_name] += quantity - parent.get("market", {}).get(
                        "sell_units", {}).get(item_name, 0)
        per_cluster.append({"seed": seed, "margin_parent_minus_chassis": margin,
                            "daily_chassis_minus_parent": {str(k): round(v, 2)
                                                           for k, v in sorted(by_day.items())},
                            "verb_class_counts_chassis_minus_parent":
                                {k: round(v / len(group), 1) for k, v in sorted(by_class.items())},
                            "sell_units_chassis_minus_parent":
                                {k: round(v / len(group), 1) for k, v in sorted(sell_gap.items())}})
    margins = [row["margin_parent_minus_chassis"] for row in per_cluster]
    draws = []
    for _ in range(2000):
        sample = [margins[index] for index in
                  (int(random_value() * len(margins)) for _ in margins)]
        draws.append(statistics.fmean(sample))
    draws.sort()
    return {
        "records": len(records), "clusters": len(per_cluster),
        "mean_margin_parent_minus_chassis": round(statistics.fmean(margins), 2),
        "margin_standard_deviation": round(statistics.pstdev(margins), 2) if len(margins) > 1 else 0.0,
        "margin_bootstrap_5_percent": round(draws[int(0.05 * len(draws))], 2),
        "clusters_where_chassis_ahead": sum(1 for value in margins if value < 0),
        "per_cluster": per_cluster,
    }


def random_value():
    """Deterministic per-process stream so a rerun reproduces the bootstrap."""
    random_value.state = getattr(random_value, "state", 20260921)
    random_value.state = (1103515245 * random_value.state + 12345) % (2 ** 31)
    return random_value.state / float(2 ** 31)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--parent", type=Path, default=ROOT / "main.py")
    parser.add_argument("--chassis", type=Path, required=True,
                        help="the adopted public package main.py to compare against")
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
            key = f"{seed}:{'parent_first' if first_is_parent else 'chassis_first'}"
            if key in done:
                continue
            record = play_pair(seed, first_is_parent, args.parent, args.chassis)
            record = {"key": key, "captured_at": dt.datetime.now(dt.timezone.utc).isoformat(),
                      "parent_sha256": hashlib.sha256(args.parent.read_bytes()).hexdigest(),
                      "chassis_sha256": hashlib.sha256(args.chassis.read_bytes()).hexdigest(),
                      **record}
            with args.ledger.open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(record, ensure_ascii=False) + "\n")
            print(key, "parent", record["parent_reward"], "chassis", record["chassis_reward"],
                  record["statuses"], flush=True)
    records = [json.loads(line) for line in args.ledger.read_text(encoding="utf-8").splitlines()
               if line.strip()]
    report = {"kind": "parent_chassis_attribution",
              "captured_at": dt.datetime.now(dt.timezone.utc).isoformat(),
              "source": " ".join(["python tools/parent_chassis_attribution.py --chassis",
                                  str(args.chassis), "--band-base", str(args.band_base),
                                  "--clusters", str(args.clusters)]),
              "identity_note": "each seed plays both seat orders, so a seat asymmetry cannot "
                               "masquerade as a strategy difference",
              **summarise(records)}
    args.out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: value for key, value in report.items() if key != "per_cluster"},
                     ensure_ascii=False)[:900])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
