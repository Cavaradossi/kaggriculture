"""Sell-timing ceiling: the most that reordering inside a pinned window could ever be worth.

CARD-ORACLE-CEILING-PROBE-20260919, amendment 1 instrument.

The parent's physical delivery quantities are already saturated (terminal shed, carried
inventory and unharvested yield all measure zero), so a reorder confined to the window can only
change the price each already-sold unit realises. This instrument reads one parent episode and
computes that bound directly: for every unit the parent sold inside the window, compare the price
it obtained against the best price observed anywhere in the window. The result is deliberately
generous -- it ignores order-slot limits, the per-unit price walk caused by our own selling, and
the opponent's reaction -- so it is an upper bound on the whole class rather than an estimate.

Offline research instrument. It re-executes nothing, changes nothing, and authorises nothing:
the bound is computed with knowledge of future prices in the window.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import multiprocessing as mp
import os
import sys
import time
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from kaggle_environments import make  # noqa: E402

WINDOW_START_STEP = 648
WINDOW_END_STEP = 718
MEASURABLE_GAIN_PERCENT = 2.0
PRODUCTS = ("WHEAT", "CARROT", "TOMATO", "STRAWBERRY", "MELON",
            "EGG", "MILK", "WOOL", "FERTILIZER")


def source_hash(path):
    raw = open(path, "rb").read().replace(b"\r\n", b"\n")
    return hashlib.sha256(raw).hexdigest()


def require_source_hash(path, expected, label):
    if not os.path.exists(path):
        raise SystemExit("missing %s source: %s" % (label, path))
    actual = source_hash(path)
    if expected and actual != expected:
        raise SystemExit("%s identity mismatch: %s sha256=%s registered=%s"
                         % (label, path, actual, expected))
    return actual


def picked_up_quantities(action):
    """Units removed from the shed by our own PICKUP ops, which are not sales."""
    taken = {}
    if not isinstance(action, dict):
        return taken
    unit_actions = [action.get("farmer") or []] + list(action.get("hands") or [])
    for entry in unit_actions:
        if isinstance(entry, (list, tuple)) and len(entry) >= 2 and entry[0] == "PICKUP":
            item = entry[1]
            quantity = int(entry[2]) if len(entry) >= 3 else 1
            taken[item] = taken.get(item, 0) + max(0, quantity)
    return taken


def sold_units_by_step(steps, seat):
    """Per step, the units whose shed quantity fell without a PICKUP explaining the fall."""
    records = []
    for index in range(len(steps) - 1):
        before = steps[index][seat].observation
        after = steps[index + 1][seat].observation
        shed_before = before.get("private", {}).get("shed", {})
        shed_after = after.get("private", {}).get("shed", {})
        pickups = picked_up_quantities(steps[index][seat].action)
        sold = {}
        for product in PRODUCTS:
            fall = int(shed_before.get(product, 0) or 0) - int(shed_after.get(product, 0) or 0)
            netted = fall - int(pickups.get(product, 0) or 0)
            if netted > 0:
                sold[product] = netted
        records.append((index, dict(before.get("market", {}).get("prices", {})), sold))
    return records


def timing_bound_for_episode(prices_and_sales, window_start, window_end):
    window = [(step, prices, sold) for step, prices, sold in prices_and_sales
              if window_start <= step <= window_end]
    best_price = {}
    for _step, prices, _sold in window:
        for product, price in prices.items():
            best_price[product] = max(best_price.get(product, 0), int(price))
    units = 0
    actual_revenue = 0.0
    oracle_revenue = 0.0
    per_product = {}
    for step, prices, sold in window:
        del step
        for product, quantity in sold.items():
            obtained = int(prices.get(product, 0) or 0)
            ceiling = int(best_price.get(product, 0) or 0)
            units += quantity
            actual_revenue += quantity * obtained
            oracle_revenue += quantity * ceiling
            row = per_product.setdefault(product, {"units": 0, "actual": 0.0, "oracle": 0.0,
                                                   "lowest_obtained": None, "best_in_window": ceiling})
            row["units"] += quantity
            row["actual"] += quantity * obtained
            row["oracle"] += quantity * ceiling
            row["lowest_obtained"] = (obtained if row["lowest_obtained"] is None
                                      else min(row["lowest_obtained"], obtained))
    gain = oracle_revenue - actual_revenue
    return {"window_units": units, "window_actual_revenue": actual_revenue,
            "window_oracle_revenue": oracle_revenue, "timing_gain_bound": gain,
            "per_product": per_product}


def run_cell(job):
    parent_path, examiner_path, seed, seat, window_start, window_end = job
    os.environ["PYTHONHASHSEED"] = "0"
    from tools.isolated_file_agent import IsolatedFileAgent

    record = {"seed": seed, "seat": seat, "examiner": os.path.basename(examiner_path),
              "status": "unknown"}
    try:
        with (IsolatedFileAgent(parent_path, reload_on_reset=True) as parent,
              IsolatedFileAgent(examiner_path, reload_on_reset=True) as examiner):
            pair = [parent, examiner] if seat == 0 else [examiner, parent]
            env = make("kaggriculture", configuration={"seed": int(seed)})
            env.run(pair)
    except BaseException as exc:
        record["status"] = "run_failed"
        record["failure"] = repr(exc)
        return record

    final = env.steps[-1]
    record["statuses"] = [str(state.status) for state in final]
    if record["statuses"] != ["DONE", "DONE"]:
        record["status"] = "not_done"
        return record

    our = final[seat].observation
    parent_cash = float(final[seat].reward)
    record["parent_cash"] = parent_cash
    record["opponent_cash"] = float(final[1 - seat].reward)
    record["realised_shops"] = list((our.get("town") or {}).get("unlocked_shops") or [])

    bound = timing_bound_for_episode(sold_units_by_step(env.steps, seat),
                                     window_start, window_end)
    bound["timing_gain_bound_pct_of_parent"] = (
        100.0 * bound["timing_gain_bound"] / parent_cash) if parent_cash else 0.0
    bound["window_revenue_pct_of_parent"] = (
        100.0 * bound["window_actual_revenue"] / parent_cash) if parent_cash else 0.0
    bound["window_price_ratios"] = {
        product: (row["best_in_window"] / row["lowest_obtained"])
        if row.get("lowest_obtained") else None
        for product, row in bound["per_product"].items()}
    record.update(bound)
    record["status"] = "done"
    return record


def median(values):
    if not values:
        return 0.0
    ordered = sorted(values)
    return ordered[len(ordered) // 2]


def summarise(records):
    finished = [r for r in records if r["status"] == "done"]
    selling = [r for r in finished if r["window_units"] > 0]
    reaching = [r for r in selling
                if r["timing_gain_bound_pct_of_parent"] >= MEASURABLE_GAIN_PERCENT]
    return {
        "cells": len(records),
        "cells_done": len(finished),
        "failed": len(records) - len(finished),
        "cells_selling_in_window": len(selling),
        "median_window_revenue_pct_of_parent": median(
            [r["window_revenue_pct_of_parent"] for r in selling]),
        "median_timing_gain_bound_pct": median(
            [r["timing_gain_bound_pct_of_parent"] for r in selling]),
        "max_timing_gain_bound_pct": max(
            (r["timing_gain_bound_pct_of_parent"] for r in selling), default=0.0),
        "cells_with_bound_at_or_above_measurable_floor": len(reaching),
        "share_of_cells_at_or_above_measurable_floor": (
            len(reaching) / len(selling)) if selling else 0.0,
        "median_gain_bound_cash": median([r["timing_gain_bound"] for r in selling]),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--parent", required=True)
    parser.add_argument("--parent-sha", required=True)
    parser.add_argument("--examiner", action="append", required=True,
                        help="absolute path to a live examiner main.py, repeatable")
    parser.add_argument("--seeds", required=True, help="inclusive lo-hi")
    parser.add_argument("--window", default="%d-%d" % (WINDOW_START_STEP, WINDOW_END_STEP),
                        help="inclusive lo-hi of the pinned decision window")
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--limit-cells", type=int, default=0)
    parser.add_argument("--out", required=True)
    arguments = parser.parse_args()

    parent_sha = require_source_hash(arguments.parent, arguments.parent_sha, "parent")
    examiners = []
    for spec in arguments.examiner:
        identifier, path, expected = spec.split("=", 2)
        absolute = os.path.abspath(path)
        digest = require_source_hash(absolute, expected, identifier)
        examiners.append((identifier, absolute, digest))

    window_low, window_high = (int(value) for value in arguments.window.split("-"))
    low, high = (int(value) for value in arguments.seeds.split("-"))
    jobs = [(arguments.parent, path, seed, seat, window_low, window_high)
            for seed in range(low, high + 1) for seat in (0, 1) for _id, path, _d in examiners]
    if arguments.limit_cells:
        jobs = jobs[: arguments.limit_cells]

    started = time.perf_counter()
    if arguments.workers <= 1:
        records = [run_cell(job) for job in jobs]
    else:
        from concurrent.futures import ProcessPoolExecutor

        with ProcessPoolExecutor(max_workers=arguments.workers,
                                 mp_context=mp.get_context("spawn")) as executor:
            records = list(executor.map(run_cell, jobs))
    elapsed = time.perf_counter() - started

    summary = summarise(records)
    summary.update({"wall_seconds": elapsed, "episodes": len(jobs)})
    payload = {
        "schema_version": 1,
        "kind": "sell_timing_ceiling_bound",
        "card": "CARD-ORACLE-CEILING-PROBE-20260919",
        "captured_at": datetime.now(timezone.utc).isoformat(),
        "source": " ".join(sys.argv),
        "engine_pin": "kaggle-environments==1.32.7",
        "parent": {"path": os.path.abspath(arguments.parent), "source_sha256": parent_sha},
        "examiners": [{"id": i, "path": p, "source_sha256": d} for i, p, d in examiners],
        "window": {"start_step": window_low, "end_step": window_high},
        "measurable_gain_percent": MEASURABLE_GAIN_PERCENT,
        "bound_is_generous_because": [
            "every unit in the window is priced at the window maximum, ignoring the price walk "
            "our own selling causes",
            "order slots are unlimited, although the engine caps market orders per turn",
            "the opponent is treated as unable to react, although it is live in the recorded "
            "episode that produced these volumes",
            "volumes are held at the parent's realised values, so no extra production is credited",
        ],
        "summary": summary,
        "records": records,
    }
    os.makedirs(arguments.out, exist_ok=True)
    destination = os.path.join(arguments.out, "timing_ceiling.json")
    with open(destination, "w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=1)
    print(json.dumps(summary, indent=1))
    print("wrote %s elapsed %.1fs" % (destination, elapsed))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
