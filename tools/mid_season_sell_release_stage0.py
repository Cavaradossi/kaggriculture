"""Stage 0 gate for CARD-MID-SEASON-SELL-RELEASE-20260919.

The rule is deliberately small and every constant is written down before any gate seed is read:
inside a pinned window, for the products that carry the parent's revenue, a fraction of one step's
sellable quantity may be withheld and released later on the first step whose quoted price sits near
the best price seen so far inside the window. Everything else is the frozen parent, unchanged, and
the parent's own schedule is always the fallback.

The gate asks one question only: can this rule family realise at least the measurable floor of the
headroom that exact engine fill records say exists in that window. Parent and candidate are each run
live against the same examiner, so a pass is a paired cash difference, not a price statistic.
"""
from __future__ import annotations

import argparse
import json
import multiprocessing as mp
import os
import sys
import time
from copy import deepcopy
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from kaggle_environments import make  # noqa: E402

# ---- frozen rule constants, declared before any gate seed is read --------------------
WINDOW_START_STEP = 432
WINDOW_END_STEP = 576
ELIGIBLE_PRODUCTS = ("WOOL", "STRAWBERRY", "MILK")   # top three by measured sell-cash share
WITHHELD_FRACTION = 0.5            # at most half of one step's sellable quantity per product
RELEASE_AT_RATIO_OF_WINDOW_BEST = 0.95
MAX_HELD_STEPS = 24                # one day; after this the withheld stock goes out regardless
SHED_RELEASE_PRESSURE = 90         # measured shed peak really reaches the 100 cap
FORCE_RELEASE_NEAR_WINDOW_END = 24
MAX_SELL_ORDERS_PER_TURN = 10
MEASURABLE_FLOOR_PERCENT = 2.0


def source_hash(path):
    import hashlib
    raw = open(path, "rb").read().replace(b"\r\n", b"\n")
    return hashlib.sha256(raw).hexdigest()


def require_hash(path, expected, label):
    if not os.path.exists(path):
        raise SystemExit("missing %s: %s" % (label, path))
    actual = source_hash(path)
    if expected and actual != expected:
        raise SystemExit("%s identity mismatch: %s sha256=%s registered=%s"
                         % (label, path, actual, expected))
    return actual


class ReleaseRule:
    """Wraps the parent action and applies the withheld-release rule to market SELL orders.

    Withheld units stay in the shed, so no movement or extra work is introduced. Anything still
    held after the window is pushed out by the parent's own terminal liquidation, which is why the
    zero-leak property is preserved by construction rather than by this class.
    """

    def __init__(self, parent, window_start=WINDOW_START_STEP, window_end=WINDOW_END_STEP):
        self.parent = parent
        self.window_start = window_start
        self.window_end = window_end
        self.withheld = {}
        self.withheld_since = {}
        self.best_price_in_window = {}
        self.triggered_steps = 0
        self.withheld_units = 0
        self.released_units = 0

    def __call__(self, observation, configuration=None):
        action = self.parent(observation, configuration)
        step = int(observation.get("step", 0) or 0)
        prices = (observation.get("market") or {}).get("prices") or {}
        shed = ((observation.get("private") or {}).get("shed")) or {}
        in_window = self.window_start <= step <= self.window_end

        rebuilt = deepcopy(action)
        rebuilt["market"] = [list(order) for order in (action.get("market") or [])]
        for product in ELIGIBLE_PRODUCTS:
            if in_window:
                self.best_price_in_window[product] = max(
                    self.best_price_in_window.get(product, 0),
                    int(prices.get(product, 0) or 0))
        self._apply(rebuilt, step, prices, shed, in_window)
        return rebuilt

    def _must_release(self, product, price, step, shed_total):
        """Whether held stock must go out now, independent of any withholding decision."""
        if self.withheld.get(product, 0) <= 0:
            return False
        if step > self.window_end:
            return True
        if self._in_flush_zone(step):
            return True
        if shed_total >= SHED_RELEASE_PRESSURE:
            return True
        if step - self.withheld_since.get(product, step) >= MAX_HELD_STEPS:
            return True
        best = self.best_price_in_window.get(product, 0)
        return best > 0 and price >= RELEASE_AT_RATIO_OF_WINDOW_BEST * best

    @staticmethod
    def _in_flush_zone(step):
        return step > WINDOW_END_STEP - FORCE_RELEASE_NEAR_WINDOW_END

    def _apply(self, rebuilt, step, prices, shed, in_window):
        orders = rebuilt["market"]
        eligible_indices = [index for index, order in enumerate(orders)
                            if len(order) >= 3 and order[0] == "SELL"
                            and order[1] in ELIGIBLE_PRODUCTS]
        shed_total = sum(int(value or 0) for value in shed.values())

        for product in ELIGIBLE_PRODUCTS:
            price = int(prices.get(product, 0) or 0)
            held = self.withheld.get(product, 0)
            product_indices = [index for index in eligible_indices
                               if orders[index][1] == product]

            if held > 0 and self._must_release(product, price, step, shed_total):
                self._release(orders, product_indices, product, held)
                held = 0

            withholdable = (in_window and not self._in_flush_zone(step)
                            and held == 0 and product_indices)
            if not withholdable:
                continue
            available = int(shed.get(product, 0) or 0)
            parent_total = sum(int(orders[index][2]) for index in product_indices)
            withhold = min(parent_total, int(available * WITHHELD_FRACTION))
            if withhold <= 0:
                continue
            # take the withheld amount off the tail orders so the parent's leading orders stay intact
            for index in reversed(product_indices):
                if withhold <= 0:
                    break
                remove = min(int(orders[index][2]), withhold)
                orders[index][2] = int(orders[index][2]) - remove
                withhold -= remove
            withheld_now = parent_total - sum(int(orders[index][2]) for index in product_indices)
            if withheld_now <= 0:
                continue
            self.withheld[product] = self.withheld.get(product, 0) + withheld_now
            self.withheld_since.setdefault(product, step)
            self.withheld_units += withheld_now
            self.triggered_steps += 1
            for index in reversed(product_indices):
                if int(orders[index][2]) <= 0:
                    orders.pop(index)
                    eligible_indices.remove(index)
                    product_indices.remove(index)

    def _release(self, orders, product_indices, product, amount):
        """Put held stock back into the order list, or leave it held if no slot is free."""
        if product_indices:
            index = product_indices[0]
            orders[index][2] = int(orders[index][2]) + amount
        elif len(orders) < MAX_SELL_ORDERS_PER_TURN:
            orders.append(["SELL", product, amount])
        else:
            return False
        self.withheld.pop(product, None)
        self.withheld_since.pop(product, None)
        self.released_units += amount
        return True

    def held_at_end(self):
        return dict(self.withheld)


def terminal_leak(env_steps, seat):
    final = env_steps[-1][seat].observation
    farm = final["farms"][seat]
    shed_total = sum(int(value or 0) for key, value in
                     ((final.get("private") or {}).get("shed") or {}).items()
                     if key in ("WHEAT", "CARROT", "TOMATO", "STRAWBERRY", "MELON",
                                "EGG", "MILK", "WOOL", "FERTILIZER"))
    carried = sum(int(value or 0) for inventory in
                  ((final.get("private") or {}).get("inventories") or [])
                  for value in inventory.values())
    unharvested = 0
    for row in farm["tiles"]:
        for tile in row:
            if isinstance(tile, dict) and tile.get("kind") == "PLANT":
                unharvested += int(tile.get("yield_units", 0) or 0)
    return {"shed": shed_total, "carried": carried, "unharvested": unharvested,
            "total": shed_total + carried + unharvested}


def run_pair(job):
    parent_path, examiners, seed, seat = job
    os.environ["PYTHONHASHSEED"] = "0"
    from tools.isolated_file_agent import IsolatedFileAgent

    cells = []
    for label, examiner_path in examiners:
        outcome = {"seed": seed, "seat": seat, "examiner": label}
        streams = {}
        for variant in ("parent", "candidate"):
            try:
                with (IsolatedFileAgent(parent_path, reload_on_reset=True) as parent_agent,
                      IsolatedFileAgent(examiner_path, reload_on_reset=True) as examiner_agent):
                    if variant == "parent":
                        ours = parent_agent
                        rule = None
                    else:
                        rule = ReleaseRule(parent_agent)
                        ours = rule
                    pair = [ours, examiner_agent] if seat == 0 else [examiner_agent, ours]
                    env = make("kaggriculture", configuration={"seed": int(seed)})
                    env.run(pair)
                steps = env.steps
                final = steps[-1]
                streams[variant] = {
                    "cash": float(final[seat].reward),
                    "opponent_cash": float(final[1 - seat].reward),
                    "statuses": [str(state.status) for state in final],
                    "leak": terminal_leak(steps, seat),
                    "shops": list((final[seat].observation.get("town") or {})
                                  .get("unlocked_shops") or []),
                }
                if rule is not None:
                    streams[variant]["triggered_steps"] = rule.triggered_steps
                    streams[variant]["withheld_units"] = rule.withheld_units
                    streams[variant]["released_units"] = rule.released_units
                    streams[variant]["still_held_at_end"] = rule.held_at_end()
            except BaseException as exc:
                outcome["status"] = "failed"
                outcome["failure"] = repr(exc)
                streams[variant] = None
        parent_result = streams.get("parent")
        candidate_result = streams.get("candidate")
        if not parent_result or not candidate_result:
            outcome["examiner"] = label
            cells.append(outcome)
            continue

        gain = candidate_result["cash"] - parent_result["cash"]
        outcome.update({
            "status": "done",
            "parent_cash": parent_result["cash"],
            "candidate_cash": candidate_result["cash"],
            "gain": gain,
            "gain_pct_of_parent": (100.0 * gain / parent_result["cash"]) if parent_result["cash"] else 0.0,
            "all_done": (parent_result["statuses"] == ["DONE", "DONE"]
                         and candidate_result["statuses"] == ["DONE", "DONE"]),
            "candidate_leak_total": candidate_result["leak"]["total"],
            "candidate_leak": candidate_result["leak"],
            "triggered_steps": candidate_result.get("triggered_steps", 0),
            "withheld_units": candidate_result.get("withheld_units", 0),
            "released_units": candidate_result.get("released_units", 0),
            "still_held_at_end": candidate_result.get("still_held_at_end", {}),
            "shop_world_changed": candidate_result["shops"] != parent_result["shops"],
        })
        cells.append(outcome)
    return cells


def median(values):
    if not values:
        return 0.0
    ordered = sorted(values)
    return ordered[len(ordered) // 2]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--parent", required=True)
    parser.add_argument("--parent-sha", required=True)
    parser.add_argument("--examiner", action="append", required=True,
                        help="label=absolute-path=expected-sha256, repeatable")
    parser.add_argument("--seeds", required=True, help="inclusive lo-hi")
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--out", required=True)
    arguments = parser.parse_args()

    parent_sha = require_hash(arguments.parent, arguments.parent_sha, "parent")
    examiners = []
    for spec in arguments.examiner:
        label, path, expected = spec.split("=", 2)
        absolute = os.path.abspath(path)
        require_hash(absolute, expected, label)
        examiners.append((label, absolute))

    low, high = (int(value) for value in arguments.seeds.split("-"))
    jobs = [(arguments.parent, examiners, seed, seat)
            for seed in range(low, high + 1) for seat in (0, 1)]

    started = time.perf_counter()
    if arguments.workers <= 1:
        cells = [cell for job in jobs for cell in run_pair(job)]
    else:
        from concurrent.futures import ProcessPoolExecutor

        with ProcessPoolExecutor(max_workers=arguments.workers,
                                 mp_context=mp.get_context("spawn")) as pool:
            cells = [cell for group in pool.map(run_pair, jobs) for cell in group]
    elapsed = time.perf_counter() - started

    done = [c for c in cells if c["status"] == "done"]
    by_examiner = {}
    for label, _path in examiners:
        rows = [c for c in done if c["examiner"] == label]
        if rows:
            by_examiner[label] = {
                "cells": len(rows),
                "mean_gain_pct": round(sum(r["gain_pct_of_parent"] for r in rows) / len(rows), 3),
                "median_gain_pct": round(median([r["gain_pct_of_parent"] for r in rows]), 3),
                "cells_with_gain_at_or_above_floor": sum(
                    1 for r in rows if r["gain_pct_of_parent"] >= MEASURABLE_FLOOR_PERCENT),
                "max_leak_total": max(r["candidate_leak_total"] for r in rows),
                "min_triggered_steps": min(r["triggered_steps"] for r in rows),
                "shop_world_changed": sum(1 for r in rows if r["shop_world_changed"]),
            }
    gate = {
        "cells_expected": len(jobs) * len(examiners),
        "cells_done": len(done),
        "all_done_no_crash": all(c["all_done"] for c in done) and len(done) == len(jobs) * len(examiners),
        "zero_terminal_leak": all(c["candidate_leak_total"] == 0 for c in done),
        "every_cell_triggered": all(c["triggered_steps"] > 0 for c in done),
        "mean_gain_pct": round(sum(c["gain_pct_of_parent"] for c in done) / len(done), 3) if done else 0.0,
        "measurable_floor_pct": MEASURABLE_FLOOR_PERCENT,
    }
    gate["pass"] = bool(gate["all_done_no_crash"] and gate["zero_terminal_leak"]
                        and gate["every_cell_triggered"]
                        and gate["mean_gain_pct"] >= MEASURABLE_FLOOR_PERCENT)

    payload = {
        "schema_version": 1, "kind": "mid_season_sell_release_stage0",
        "card": "CARD-MID-SEASON-SELL-RELEASE-20260919",
        "captured_at": datetime.now(timezone.utc).isoformat(),
        "source": " ".join(sys.argv),
        "engine_pin": "kaggle-environments==1.32.7",
        "parent": {"path": os.path.abspath(arguments.parent), "source_sha256": parent_sha},
        "examiners": [{"label": label, "path": path, "source_sha256": source_hash(path)}
                      for label, path in examiners],
        "frozen_rule_constants": {
            "window_steps": [WINDOW_START_STEP, WINDOW_END_STEP],
            "eligible_products": list(ELIGIBLE_PRODUCTS),
            "withheld_fraction": WITHHELD_FRACTION,
            "release_ratio_of_window_best": RELEASE_AT_RATIO_OF_WINDOW_BEST,
            "max_held_steps": MAX_HELD_STEPS,
            "shed_release_pressure": SHED_RELEASE_PRESSURE,
            "force_release_near_window_end": FORCE_RELEASE_NEAR_WINDOW_END,
        },
        "wall_seconds": elapsed,
        "episodes": len(done) * 2,
        "gate": gate,
        "by_examiner": by_examiner,
        "cells": cells,
    }
    os.makedirs(arguments.out, exist_ok=True)
    destination = os.path.join(arguments.out, "stage0.json")
    with open(destination, "w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=1)
    print(json.dumps({"gate": gate, "by_examiner": by_examiner,
                      "wall_seconds": round(elapsed, 1)}, indent=1))
    print("wrote", destination)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
