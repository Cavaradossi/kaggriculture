"""Exact realised market fills, recorded inside the engine rather than inferred from state.

Inferring sales from shed differences is wrong: the end-of-day inventory drop refills the shed in
the same step transition as a sale empties it, so the net change hides most of the volume. This
probe wraps the pinned engine's own commit function and records every unit actually accepted, with
its player, product and price. Prices and quantities are therefore the engine's, not our guess.

Offline research instrument. It patches the installed engine only inside this process and restores
it on exit; it never runs online and never touches production.
"""
from __future__ import annotations

import argparse
import contextlib
import hashlib
import json
import os
import sys
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import kaggle_environments.envs.kaggriculture.kaggriculture as engine  # noqa: E402
from kaggle_environments import make  # noqa: E402

PRODUCTS = ("WHEAT", "CARROT", "TOMATO", "STRAWBERRY", "MELON",
            "EGG", "MILK", "WOOL", "FERTILIZER")


def source_hash(path):
    raw = open(path, "rb").read().replace(b"\r\n", b"\n")
    return hashlib.sha256(raw).hexdigest()


@contextlib.contextmanager
def recording_fills():
    """Yield a list that collects (step, seat, op, item, price) for every committed unit."""
    fills = []
    state_box = {"step": None, "farms": {}}
    original_commit = engine._commit_unit
    original_market = engine._process_market

    def wrapped_commit(op, item, price, farm, private, market, shed_capacity=100):
        accepted = original_commit(op, item, price, farm, private, market, shed_capacity)
        if accepted:
            seat = state_box["farms"].get(id(farm))
            fills.append({"step": state_box["step"], "seat": seat, "op": op,
                          "item": item, "price": int(price)})
        return accepted

    def wrapped_market(state, env):
        obs0 = state[0].observation
        state_box["step"] = int(obs0.get("step", 0) or 0)
        state_box["farms"] = {id(farm): index
                              for index, farm in enumerate(obs0.get("farms") or [])}
        return original_market(state, env)

    engine._commit_unit = wrapped_commit
    engine._process_market = wrapped_market
    try:
        yield fills
    finally:
        engine._commit_unit = original_commit
        engine._process_market = original_market


def price_trajectory(env_steps, seat):
    trajectory = []
    for index in range(len(env_steps) - 1):
        prices = env_steps[index][seat].observation.get("market", {}).get("prices", {})
        trajectory.append({product: int(prices.get(product, 0) or 0) for product in PRODUCTS})
    return trajectory


def window_timing_bound(fills, trajectory, window_start, window_end):
    """Exact generous bound: our engine-confirmed units, re-priced at the window's best price."""
    window_prices = trajectory[window_start:window_end + 1]
    best = {}
    for prices in window_prices:
        for product, price in prices.items():
            best[product] = max(best.get(product, 0), price)
    actual = 0
    oracle = 0
    units = 0
    for row in fills:
        if row["op"] != "SELL" or not (window_start <= row["step"] <= window_end):
            continue
        units += 1
        actual += row["price"]
        oracle += best.get(row["item"], row["price"])
    return {"window_units": units, "window_actual_cash": actual,
            "window_oracle_cash": oracle, "window_timing_headroom": oracle - actual}


def run_probe(parent_path, examiner_path, seed, seat):
    os.environ["PYTHONHASHSEED"] = "0"
    from tools.isolated_file_agent import IsolatedFileAgent

    with (IsolatedFileAgent(parent_path, reload_on_reset=True) as parent,
          IsolatedFileAgent(examiner_path, reload_on_reset=True) as examiner,
          recording_fills() as fills):
        pair = [parent, examiner] if seat == 0 else [examiner, parent]
        env = make("kaggriculture", configuration={"seed": int(seed)})
        env.run(pair)
        statuses = [str(state.status) for state in env.steps[-1]]
        rewards = [float(state.reward) for state in env.steps[-1]]
        trajectory = price_trajectory(env.steps, seat)

    ours = [f for f in fills if f["seat"] == seat]
    per_product = {}
    for row in ours:
        if row["op"] != "SELL":
            continue
        entry = per_product.setdefault(row["item"], {"units": 0, "cash": 0, "prices": []})
        entry["units"] += 1
        entry["cash"] += row["price"]
        entry["prices"].append(row["price"])
    summary = {}
    for product, entry in per_product.items():
        summary[product] = {
            "units": entry["units"], "cash": entry["cash"],
            "mean_price": round(entry["cash"] / entry["units"], 2),
            "min_price": min(entry["prices"]), "max_price": max(entry["prices"]),
            "window_648_units": sum(1 for row in ours
                                    if row["op"] == "SELL" and row["item"] == product
                                    and row["step"] >= 648),
            "window_648_cash": sum(row["price"] for row in ours
                                   if row["op"] == "SELL" and row["item"] == product
                                   and row["step"] >= 648),
        }
    buys = {}
    for row in ours:
        if row["op"].startswith("BUY"):
            buys[row["item"]] = buys.get(row["item"], 0) + row["price"]
    total_sell_cash = sum(entry["cash"] for entry in summary.values())
    timing_bound = {
        "%d-%d" % (start, end): window_timing_bound(ours, trajectory, start, end)
        for start, end in [(144, 288), (288, 432), (432, 576), (576, 648), (648, 718)]}
    return {
        "seed": seed, "seat": seat, "statuses": statuses, "rewards": rewards,
        "our_cash": rewards[seat], "sell_cash_accounted": total_sell_cash,
        "buy_spend_accounted": sum(buys.values()),
        "unexplained_cash_movement": rewards[seat] - 3000 - total_sell_cash + sum(buys.values()),
        "fills_recorded": len(ours),
        "per_product": summary,
        "buys_by_item": buys,
        "timing_bound_by_window": timing_bound,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--parent", required=True)
    parser.add_argument("--parent-sha", default="")
    parser.add_argument("--examiner", required=True)
    parser.add_argument("--examiner-sha", default="")
    parser.add_argument("--seeds", required=True)
    parser.add_argument("--out", required=True)
    arguments = parser.parse_args()

    parent_sha = source_hash(arguments.parent)
    examiner_sha = source_hash(arguments.examiner)
    if arguments.parent_sha and parent_sha != arguments.parent_sha:
        raise SystemExit("parent identity mismatch")
    if arguments.examiner_sha and examiner_sha != arguments.examiner_sha:
        raise SystemExit("examiner identity mismatch")

    low, high = (int(value) for value in arguments.seeds.split("-"))
    runs = []
    for seed in range(low, high + 1):
        for seat in (0, 1):
            runs.append(run_probe(arguments.parent, arguments.examiner, seed, seat))

    products = sorted({p for r in runs for p in r["per_product"]})
    aggregate = {}
    for product in products:
        rows = [r["per_product"].get(product, {"units": 0, "cash": 0, "mean_price": 0}) for r in runs]
        aggregate[product] = {
            "mean_units": round(sum(r["units"] for r in rows) / len(rows), 1),
            "mean_cash": round(sum(r["cash"] for r in rows) / len(rows), 1),
            "mean_price": round(sum(r["mean_price"] for r in rows if r["units"])
                                / max(1, sum(1 for r in rows if r["units"])), 1),
            "share_of_all_sell_cash": round(
                sum(r["cash"] for r in rows) / max(1, sum(
                    r["sell_cash_accounted"] for r in runs)), 3),
        }
    bounds = {}
    for product_window in ["144-288", "288-432", "432-576", "576-648", "648-718"]:
        rows = [r["timing_bound_by_window"][product_window] for r in runs]
        cash = [r["our_cash"] for r in runs]
        bounds[product_window] = {
            "mean_units": round(sum(r["window_units"] for r in rows) / len(rows), 1),
            "mean_headroom": round(sum(r["window_timing_headroom"] for r in rows) / len(rows), 1),
            "median_headroom_pct_of_cash": sorted(
                100.0 * r["window_timing_headroom"] / c for r, c in zip(rows, cash)
            )[len(rows) // 2],
            "max_headroom_pct_of_cash": max(
                100.0 * r["window_timing_headroom"] / c for r, c in zip(rows, cash)),
        }
    payload = {
        "schema_version": 1, "kind": "realised_market_fills",
        "timing_bound_by_window": bounds,
        "captured_at": datetime.now(timezone.utc).isoformat(),
        "source": " ".join(sys.argv),
        "engine_source_sha256": source_hash(os.path.join(os.path.dirname(engine.__file__),
                                                         "kaggriculture.py")),
        "parent": {"path": os.path.abspath(arguments.parent), "source_sha256": parent_sha},
        "examiner": {"path": os.path.abspath(arguments.examiner), "source_sha256": examiner_sha},
        "runs": runs,
        "mean_cash": round(sum(r["our_cash"] for r in runs) / len(runs), 1),
        "mean_unexplained_cash_movement": round(
            sum(r["unexplained_cash_movement"] for r in runs) / len(runs), 1),
        "aggregate": aggregate,
    }
    os.makedirs(arguments.out, exist_ok=True)
    destination = os.path.join(arguments.out, "realised_fills.json")
    with open(destination, "w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=1)
    print("mean cash %.0f  mean unexplained %.0f  (unexplained must be near zero for this to be trusted)"
          % (payload["mean_cash"], payload["mean_unexplained_cash_movement"]))
    for product, row in sorted(aggregate.items(), key=lambda item: -item[1]["mean_cash"]):
        print("  %-11s units %8.1f  cash %9.1f  price %6.1f  share %.3f"
              % (product, row["mean_units"], row["mean_cash"], row["mean_price"],
                 row["share_of_all_sell_cash"]))
    print("timing headroom by window (exact units, re-priced at window best):")
    for window, row in bounds.items():
        print("  %-9s units %8.1f  headroom %9.1f  median %5.2f%% of cash  max %5.2f%%"
              % (window, row["mean_units"], row["mean_headroom"],
                 row["median_headroom_pct_of_cash"], row["max_headroom_pct_of_cash"]))
    print("wrote", destination)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
