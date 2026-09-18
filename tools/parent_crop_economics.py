"""What does a frozen parent actually grow, sell, and earn per product?

Design-time probe for CARD-MIX-REALLOCATION-20260919. It replays nothing and changes nothing:
it runs one parent episode against a live examiner and reads, per product, how many seeds the
parent bought, how many plants it placed, how many units it sold, what cash those sales returned,
and where the market price sat when it sold. Those are the quantities a crop or herd mix decision
needs, and they come from the parent's own realised behaviour rather than from a replay average.

Offline research instrument. Its output selects an intervention; it is never promotion evidence.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from kaggle_environments import make  # noqa: E402

PRODUCTS = ("WHEAT", "CARROT", "TOMATO", "STRAWBERRY", "MELON",
            "EGG", "MILK", "WOOL", "FERTILIZER")
CROPS = ("WHEAT", "CARROT", "TOMATO", "STRAWBERRY", "MELON")
ANIMALS = ("GOOSE", "COW", "SHEEP")


def source_hash(path):
    raw = open(path, "rb").read().replace(b"\r\n", b"\n")
    import hashlib
    return hashlib.sha256(raw).hexdigest()


def unit_ops(action):
    if not isinstance(action, dict):
        return []
    return [action.get("farmer") or []] + list(action.get("hands") or [])


def run_probe(parent_path, examiner_path, seed, seat):
    os.environ["PYTHONHASHSEED"] = "0"
    from tools.isolated_file_agent import IsolatedFileAgent

    with (IsolatedFileAgent(parent_path, reload_on_reset=True) as parent,
          IsolatedFileAgent(examiner_path, reload_on_reset=True) as examiner):
        pair = [parent, examiner] if seat == 0 else [examiner, parent]
        env = make("kaggriculture", configuration={"seed": int(seed)})
        env.run(pair)

    steps = env.steps
    ours = steps[0][seat].observation.get("player", seat)
    bought_seeds = Counter()
    bought_animals = Counter()
    planted = Counter()
    built = Counter()
    sold_units = Counter()
    sold_cash = Counter()
    price_at_sale = defaultdict(list)
    harvests = Counter()

    for index in range(len(steps) - 1):
        action = steps[index][seat].action or {}
        shed_now = steps[index][seat].observation.get("private", {}).get("shed", {})
        shed_next = steps[index + 1][seat].observation.get("private", {}).get("shed", {})
        prices = steps[index][seat].observation.get("market", {}).get("prices", {})
        picked = Counter()
        for entry in unit_ops(action):
            if not isinstance(entry, list) or not entry:
                continue
            op = entry[0]
            if op == "PICKUP" and len(entry) >= 2:
                picked[entry[1]] += int(entry[2]) if len(entry) >= 3 else 1
            elif op == "PLANT" and len(entry) >= 2:
                planted[entry[1]] += 1
            elif op in ("BUILD_COOP", "BUILD_PASTURE"):
                built[op] += 1
            elif op == "HARVEST":
                harvests["HARVEST"] += 1
        for order in action.get("market") or []:
            if not isinstance(order, list) or len(order) < 3:
                continue
            op, item, quantity = order[0], order[1], int(order[2])
            if op == "BUY_SEED" and item in CROPS:
                bought_seeds[item] += quantity
            elif op == "BUY_ANIMAL" and item in ANIMALS:
                bought_animals[item] += quantity
            elif op == "SELL" and item in PRODUCTS:
                filled = max(0, int(shed_now.get(item, 0) or 0) - int(shed_next.get(item, 0) or 0)
                             - picked.get(item, 0))
                if filled > quantity:
                    filled = quantity
                if filled > 0:
                    sold_units[item] += filled
                    price = int(prices.get(item, 0) or 0)
                    sold_cash[item] += filled * price
                    price_at_sale[item].append(price)

    final = steps[-1][seat]
    per_product = {}
    for product in PRODUCTS:
        units = sold_units.get(product, 0)
        per_product[product] = {
            "seeds_bought": bought_seeds.get(product, 0),
            "units_sold": units,
            "cash_from_sales_estimate": sold_cash.get(product, 0),
            "mean_price_at_sale": (sum(price_at_sale[product]) / len(price_at_sale[product])
                                   if price_at_sale[product] else 0),
            "min_price_at_sale": min(price_at_sale[product], default=0),
            "max_price_at_sale": max(price_at_sale[product], default=0),
        }
    return {
        "cash": float(final.reward),
        "statuses": [str(state.status) for state in steps[-1]],
        "final_money_both": [float(state.reward) for state in steps[-1]],
        "plants_placed_total": sum(planted.values()),
        "coop_built": built.get("BUILD_COOP", 0),
        "pasture_built": built.get("BUILD_PASTURE", 0),
        "animals_bought": dict(bought_animals),
        "harvest_actions": sum(harvests.values()),
        "per_product": per_product,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--parent", required=True)
    parser.add_argument("--parent-sha", required=True)
    parser.add_argument("--examiner", required=True)
    parser.add_argument("--examiner-sha", required=True)
    parser.add_argument("--seeds", required=True)
    parser.add_argument("--out", required=True)
    arguments = parser.parse_args()

    actual_parent = source_hash(arguments.parent)
    actual_examiner = source_hash(arguments.examiner)
    if arguments.parent_sha and actual_parent != arguments.parent_sha:
        raise SystemExit("parent identity mismatch %s" % actual_parent)
    if arguments.examiner_sha and actual_examiner != arguments.examiner_sha:
        raise SystemExit("examiner identity mismatch %s" % actual_examiner)

    low, high = (int(value) for value in arguments.seeds.split("-"))
    runs = {}
    for seed in range(low, high + 1):
        for seat in (0, 1):
            runs["%d-%d" % (seed, seat)] = run_probe(arguments.parent, arguments.examiner, seed, seat)

    aggregate = {}
    for product in PRODUCTS:
        rows = [r["per_product"][product] for r in runs.values()]
        aggregate[product] = {
            "seeds_bought_mean": sum(r["seeds_bought"] for r in rows) / len(rows),
            "units_sold_mean": sum(r["units_sold"] for r in rows) / len(rows),
            "cash_mean": sum(r["cash_from_sales_estimate"] for r in rows) / len(rows),
            "mean_price": (sum(r["mean_price_at_sale"] for r in rows) / len(rows)),
        }
    payload = {
        "schema_version": 1, "kind": "parent_crop_economics",
        "captured_at": datetime.now(timezone.utc).isoformat(),
        "source": " ".join(sys.argv),
        "parent": {"path": os.path.abspath(arguments.parent), "source_sha256": actual_parent},
        "examiner": {"path": os.path.abspath(arguments.examiner), "source_sha256": actual_examiner},
        "seeds": [int(v) for v in range(low, high + 1)],
        "cash_mean": sum(r["cash"] for r in runs.values()) / len(runs),
        "runs": runs,
        "aggregate": aggregate,
    }
    os.makedirs(arguments.out, exist_ok=True)
    destination = os.path.join(arguments.out, "parent_crop_economics.json")
    with open(destination, "w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=1)
    print("cash mean %.0f" % payload["cash_mean"])
    for product, row in sorted(aggregate.items(), key=lambda item: -item[1]["cash_mean"]):
        print("  %-11s seeds %6.1f  units %7.1f  cash %8.0f  mean price %5.1f"
              % (product, row["seeds_bought_mean"], row["units_sold_mean"],
                 row["cash_mean"], row["mean_price"]))
    print("wrote", destination)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
