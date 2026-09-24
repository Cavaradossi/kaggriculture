"""Attribute the coins our own entry commits to the production lines that earn them.

One question, priced per product: how many units of each good actually leave the shed, at what
realised mean price, and does any line earn less than the seed, animal and bought-back-wheat
purchases that keep it running. CARD-PRODUCTION-MIX-REALIZED-PRICE-20260924.

The numbers come from watching the pinned engine move them (tools/market_cash_recorder.py), never
from replaying an order queue: a turn's field verbs run before its market phase, so a sell can be
filled by produce harvested in the same turn, and any queue replay priced against the pre-harvest
shed refuses sales the engine honoured.

Offline only. This reads the engine's private bookkeeping, so nothing here is a legal online input.
"""
from __future__ import annotations

import argparse
import collections
import concurrent.futures
import datetime as datetime_utc
import json
import sys
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from kaggle_environments import make  # noqa: E402
from tools.isolated_file_agent import IsolatedFileAgent  # noqa: E402
from tools.market_cash_recorder import TURNS_PER_DAY, cash_summary, recording  # noqa: E402

FLOOR_PRICE = 1.0
DAYS_PER_SEASON = 30
CROP_LINES = {"WHEAT": "WHEAT", "CARROT": "CARROT", "MELON": "MELON", "STRAWBERRY": "STRAWBERRY",
              "TOMATO": "TOMATO"}
ANIMAL_LINES = {"MILK": "COW", "WOOL": "SHEEP", "EGG": "GOOSE"}


def _blank_product():
    return {"units": 0, "coins": 0.0, "floor_units": 0, "floor_coins": 0.0,
            "refused_orders": 0, "units_by_day": collections.Counter(),
            "floor_units_by_day": collections.Counter()}


def run_one(seed, examiner_dir, parent_first):
    """Play one declared game and return the parent seat's coin attribution."""
    outcome = {"seed": seed, "examiner": Path(examiner_dir).name, "parent_first": parent_first,
               "errors": [], "statuses": [], "identity_ok": False, "failed_days": []}
    products = collections.defaultdict(_blank_product)
    spend = {"seed_by_crop": collections.Counter(), "animal_by_kind": collections.Counter(),
             "bought_product_by_item": collections.Counter(), "hire": 0.0, "land": 0.0}
    try:
        with (IsolatedFileAgent(str(ROOT / "main.py")) as parent,
              IsolatedFileAgent(str(Path(examiner_dir) / "main.py")) as opponent):
            agents = [parent, opponent] if parent_first else [opponent, parent]
            env = make("kaggriculture", configuration={"seed": seed})
            with recording() as rows:
                env.run(agents)
        steps = [[{"observation": state.observation, "action": state.action,
                   "status": state.status, "reward": state.reward} for state in step]
                 for step in env.steps]
        parent_seat = 0 if parent_first else 1
        split = cash_summary(rows, steps)
        checks = split["checks"]
        outcome["identity_ok"] = bool(checks["daily_identity_ok"])
        outcome["failed_days"] = checks["failed_days"]
        outcome["recorded_rows"] = checks["rows"]
        outcome["refused_orders"] = checks["refused_orders"]
        outcome["statuses"] = [steps[-1][parent_seat]["status"], steps[-1][1 - parent_seat]["status"]]
        outcome["parent_reward"] = steps[-1][parent_seat]["reward"]
        outcome["opponent_reward"] = steps[-1][1 - parent_seat]["reward"]
        for step, seat, operation, item, coins, committed in rows:
            if seat != parent_seat:
                continue
            day = step // TURNS_PER_DAY
            if operation == "SELL":
                bucket = products[item]
                if not committed:
                    bucket["refused_orders"] += 1
                    continue
                price = coins
                bucket["units"] += 1
                bucket["coins"] += price
                bucket["units_by_day"][day] += 1
                if price <= FLOOR_PRICE:
                    bucket["floor_units"] += 1
                    bucket["floor_coins"] += price
                    bucket["floor_units_by_day"][day] += 1
                continue
            if not committed:
                continue
            spent = -coins
            if operation == "BUY_SEED":
                spend["seed_by_crop"][item] += spent
            elif operation == "BUY_ANIMAL":
                spend["animal_by_kind"][item] += spent
            elif operation == "BUY_PRODUCT":
                spend["bought_product_by_item"][item] += spent
            elif operation == "HIRE":
                spend["hire"] += spent
            elif operation == "BUY_LAND":
                spend["land"] += spent
        outcome["products"] = {item: _plain(bucket) for item, bucket in sorted(products.items())}
        outcome["spend"] = {key: (dict(value) if isinstance(value, collections.Counter) else value)
                            for key, value in spend.items()}
    except Exception:
        outcome["errors"].append(traceback.format_exc(limit=6))
    return outcome


def _plain(bucket):
    out = dict(bucket)
    out["units_by_day"] = dict(bucket["units_by_day"])
    out["floor_units_by_day"] = dict(bucket["floor_units_by_day"])
    return out


def pool(runs):
    """Sum per-product units, coins and floor units across runs, split by examiner."""
    grouped = collections.defaultdict(lambda: (collections.defaultdict(_blank_product),
                                               collections.defaultdict(float)))
    for run in runs:
        key = run["examiner"]
        for item, bucket in (run.get("products") or {}).items():
            target = grouped[key][0][item]
            for field in ("units", "coins", "floor_units", "floor_coins", "refused_orders"):
                target[field] += bucket[field]
            for day, units in bucket["units_by_day"].items():
                target["units_by_day"][int(day)] += units
            for day, units in bucket["floor_units_by_day"].items():
                target["floor_units_by_day"][int(day)] += units
        spent = run.get("spend") or {}
        for crop, coins in spent.get("seed_by_crop", {}).items():
            grouped[key][1]["seed:" + crop] += coins
        for kind, coins in spent.get("animal_by_kind", {}).items():
            grouped[key][1]["animal:" + kind] += coins
        for item, coins in spent.get("bought_product_by_item", {}).items():
            grouped[key][1]["bought:" + item] += coins
        grouped[key][1]["hire"] += spent.get("hire", 0.0)
        grouped[key][1]["land"] += spent.get("land", 0.0)
    return grouped


def line_verdicts(grouped):
    """Per product: realised mean price, floor share, and margin under both feed allocations.

    Direct spend is per line - the seed bought for that crop, or the animals bought for that product.
    Bought-back wheat is one shared pool while several animal lines run at once, so an animal line is
    also priced with the whole pool charged to it. A line only counts as losing if it loses under the
    lenient allocation, which is the narrower claim, and the per-examiner margins are kept because a
    line that is solvent against one pool and insolvent against the other has not been measured.
    """
    examiners = sorted(grouped)
    feed_pool = {key: values.get("bought:WHEAT", 0.0) for key, (_p, values) in grouped.items()}
    verdicts = {}
    for item in sorted({name for products, _ in grouped.values() for name in products}):
        rows = {key: grouped[key][0][item] for key in examiners if item in grouped[key][0]}
        units = sum(row["units"] for row in rows.values())
        if units == 0:
            continue
        coins = sum(row["coins"] for row in rows.values())
        floor_units = sum(row["floor_units"] for row in rows.values())
        line = CROP_LINES.get(item) or ANIMAL_LINES.get(item)
        pool_key = ("seed:" + line) if item in CROP_LINES else ("animal:" + line if line else None)
        direct = {key: grouped[key][1].get(pool_key, 0.0) for key in rows} if pool_key else {}
        verdicts[item] = {
            "committed_units": units,
            "coins": round(coins, 2),
            "realised_mean_price": round(coins / units, 3),
            "floor_unit_share": round(floor_units / units, 4),
            "refused_sell_orders": sum(row["refused_orders"] for row in rows.values()),
            "direct_line_spend": round(sum(direct.values()), 2),
            "margin_lenient": round(coins - sum(direct.values()), 2),
            "margin_with_whole_feed_pool": (
                round(coins - sum(direct.values()) - sum(feed_pool[key] for key in rows), 2)
                if item in ANIMAL_LINES else None),
            "per_examiner": {
                key: {"units": row["units"], "coins": round(row["coins"], 2),
                      "floor_units": row["floor_units"],
                      "direct_spend": round(direct.get(key, 0.0), 2),
                      "margin_lenient": round(row["coins"] - direct.get(key, 0.0), 2)}
                for key, row in sorted(rows.items())},
        }
    return verdicts


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--band-base", type=int, default=1900140)
    parser.add_argument("--seeds", type=int, default=8)
    parser.add_argument("--examiner", action="append", default=None)
    parser.add_argument("--workers", type=int, default=3)
    parser.add_argument("--out", default=str(ROOT / "src/agent/experiments/results"
                                             / "production_mix_realized_price_20260924"))
    args = parser.parse_args()
    examiners = args.examiner or [str(ROOT / "tests/fixtures/opponents/oss-countering-big3"),
                                 str(ROOT / "tests/fixtures/opponents/oss-v53-opening-signature")]
    jobs = [(args.band_base + offset, examiner, parent_first)
            for offset in range(args.seeds) for examiner in examiners for parent_first in (True, False)]
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    runs = []
    with open(out_dir / "per_run.jsonl", "w", encoding="utf-8") as handle:
        with concurrent.futures.ProcessPoolExecutor(max_workers=max(1, args.workers)) as pool_exec:
            futures = {pool_exec.submit(run_one, *job): job for job in jobs}
            for future in concurrent.futures.as_completed(futures):
                outcome = future.result()
                runs.append(outcome)
                handle.write(json.dumps(outcome, ensure_ascii=False, sort_keys=True) + "\n")
                handle.flush()
                print("done seed=%s examiner=%s parent_first=%s identity=%s units=%s errors=%s"
                      % (outcome["seed"], outcome["examiner"], outcome["parent_first"],
                         outcome["identity_ok"],
                         sum(bucket["units"] for bucket in (outcome.get("products") or {}).values()),
                         len(outcome["errors"])), flush=True)
    broken = [run for run in runs if run["errors"] or not run["identity_ok"]
              or run["statuses"] != ["DONE", "DONE"]]
    grouped = pool(runs)
    attribution = {
        "kind": "production_mix_realized_price",
        "card": "CARD-PRODUCTION-MIX-REALIZED-PRICE-20260924",
        "captured_at": datetime_utc.datetime.now(datetime_utc.timezone.utc).isoformat(),
        "source": "python tools/production_mix_attribution.py --band-base %d --seeds %d"
                  % (args.band_base, args.seeds),
        "runs": len(runs), "broken_runs": len(broken),
        "band": [args.band_base, args.band_base + args.seeds - 1],
        "examiners": sorted({run["examiner"] for run in runs}),
        "g1_exactness": {"all_runs_clean": not broken,
                         "failed_days": {str(run["seed"]) + ":" + run["examiner"]: run["failed_days"]
                                         for run in runs if run["failed_days"]},
                         "error_texts": [run["errors"] for run in broken]},
        "spend_pools": {key: {name: round(value, 2) for name, value in sorted(values.items())}
                        for key, (_products, values) in sorted(grouped.items())},
        "lines": line_verdicts(grouped),
    }
    with open(out_dir / "attribution.json", "w", encoding="utf-8") as handle:
        json.dump(attribution, handle, ensure_ascii=False, indent=1, sort_keys=True)
    print(json.dumps({"runs": attribution["runs"], "broken_runs": attribution["broken_runs"],
                      "g1_all_clean": attribution["g1_exactness"]["all_runs_clean"]}))
    if broken:
        raise SystemExit("TOOLING: identity or completion check failed; no verdict may be recorded")


if __name__ == "__main__":
    main()
