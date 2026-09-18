"""Stage 0 gate for CARD-FRONT-LOADED-SALE-RELEASE-20260919.

The question is narrow: the frozen parent keeps produce in the shed and sells it later, while the
measured seasonal price path for those products falls almost monotonically. If we sell the same
units as soon as they are held while the quote is still near its own seasonal best, does final cash
rise by the measurable floor?

Engine mechanics this rule relies on, read from the pinned source
(`_process_market`, lines 556-628 of kaggriculture.py in kaggle_environments 1.32.7):

- only the first ten market sub-orders are read at all; the eleventh and later are truncated, so
  extra orders are appended and any that do not fit are counted rather than replacing a parent order;
- slot i of our queue drains in lockstep with slot i of the opponent's before slot i+1 starts, so
  appending at the tail cannot reorder a parent order;
- a SELL unit is quoted at the price for the market inventory *before* that unit is added, so a large
  bundle walks its own price down inside one step. That is why the rule releases at most the current
  holding and never borrows from a later step.

Everything outside the rule is the frozen parent, unchanged, and the parent's own schedule is the
fallback: if the rule never fires the action stream must be bit-identical.
"""
from __future__ import annotations

import argparse
import hashlib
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
WINDOW_START_STEP = 144
WINDOW_END_STEP = 576
ELIGIBLE_PRODUCTS = ("CARROT", "TOMATO", "STRAWBERRY", "MELON", "EGG", "MILK", "WOOL")
EXCLUDED_PRODUCTS = {"WHEAT": "animal feed", "FERTILIZER": "production input"}
FRONT_LOAD_RATIO = 0.9
MINIMUM_PRICE_ABOVE_FLOOR = 3      # one dollar floor plus a two unit margin
MAX_MARKET_ORDERS_PER_TURN = 10
MEASURABLE_FLOOR_PERCENT = 2.0
PRODUCT_ITEMS = ("WHEAT", "CARROT", "TOMATO", "STRAWBERRY", "MELON",
                 "EGG", "MILK", "WOOL", "FERTILIZER")


def source_hash(path):
    with open(path, "rb") as handle:
        return hashlib.sha256(handle.read().replace(b"\r\n", b"\n")).hexdigest()


def require_hash(path, expected, label):
    if not os.path.exists(path):
        raise SystemExit("missing %s: %s" % (label, path))
    actual = source_hash(path)
    if expected and actual != expected:
        raise SystemExit("%s identity mismatch: %s sha256=%s registered=%s"
                         % (label, path, actual, expected))
    return actual


class FrontLoadRule:
    """Sell the current holding of an eligible product while its quote is near its seasonal best."""

    def __init__(self, parent, window_start=WINDOW_START_STEP, window_end=WINDOW_END_STEP):
        self.parent = parent
        self.window_start = window_start
        self.window_end = window_end
        self.best_price_seen = {}
        self.triggered_steps = 0
        self.first_trigger_step = None
        self.front_loaded_units = 0
        self.skipped_for_slots = 0
        self.max_orders_in_a_turn = 0

    def __call__(self, observation, configuration=None):
        action = self.parent(observation, configuration)
        step = int(observation.get("step", 0) or 0)
        market = observation.get("market") or {}
        prices = market.get("prices") or {}
        inventory = market.get("inventory") or {}
        shed = (observation.get("private") or {}).get("shed") or {}

        rebuilt = deepcopy(action)
        rebuilt["market"] = [list(order) if isinstance(order, (list, tuple)) else order
                             for order in (action.get("market") or [])]
        for product in ELIGIBLE_PRODUCTS:
            quote = int(prices.get(product, 0) or 0)
            if quote > self.best_price_seen.get(product, 0):
                self.best_price_seen[product] = quote
        if self.window_start <= step <= self.window_end:
            self._release_now(rebuilt["market"], step, prices, inventory, shed)
        self.max_orders_in_a_turn = max(self.max_orders_in_a_turn, len(rebuilt["market"]))
        return rebuilt

    def _release_now(self, orders, step, prices, inventory, shed):
        for product in ELIGIBLE_PRODUCTS:
            holding = int(shed.get(product, 0) or 0)
            if holding <= 0:
                continue
            quote = int(prices.get(product, 0) or 0)
            if quote < MINIMUM_PRICE_ABOVE_FLOOR:
                continue
            if quote < FRONT_LOAD_RATIO * self.best_price_seen.get(product, 0):
                continue
            def sells_this_product(candidate):
                return (isinstance(candidate, list) and len(candidate) >= 3
                        and candidate[0] == "SELL" and candidate[1] == product)

            parent_total = sum(int(order[2]) for order in orders if sells_this_product(order))
            pulled_forward = holding - parent_total
            if pulled_forward <= 0:
                continue
            if parent_total > 0:
                for order in orders:
                    if sells_this_product(order):
                        order[2] = int(order[2]) + pulled_forward
                        break
            elif len(orders) < MAX_MARKET_ORDERS_PER_TURN:
                orders.append(["SELL", product, holding])
            else:
                self.skipped_for_slots += 1
                continue
            self.triggered_steps += 1
            if self.first_trigger_step is None:
                self.first_trigger_step = step
            self.front_loaded_units += pulled_forward

    def summary(self):
        return {"triggered_steps": self.triggered_steps,
                "first_trigger_step": self.first_trigger_step,
                "front_loaded_units": self.front_loaded_units,
                "skipped_for_slots": self.skipped_for_slots,
                "max_orders_in_a_turn": self.max_orders_in_a_turn}


def terminal_snapshot(env_steps, seat):
    final = env_steps[-1][seat].observation
    farm = final["farms"][seat]
    private = final.get("private") or {}
    shed = private.get("shed") or {}
    shed_products = sum(int(shed.get(item, 0) or 0) for item in PRODUCT_ITEMS)
    carried = sum(int(value or 0) for inventory in (private.get("inventories") or [])
                  for value in inventory.values())
    unharvested = 0
    for row in farm["tiles"]:
        for tile in row:
            if isinstance(tile, dict) and tile.get("kind") == "PLANT":
                unharvested += int(tile.get("yield_units", 0) or 0)
    animals = sum(int(value or 0) for item, value in shed.items() if item not in PRODUCT_ITEMS)
    return {"shed_products": shed_products, "carried": carried, "unharvested": unharvested,
            "leak_total": shed_products + carried + unharvested, "animals": animals}


def run_variant(parent_path, examiner_path, seed, seat, use_rule):
    from tools.isolated_file_agent import IsolatedFileAgent

    os.environ["PYTHONHASHSEED"] = "0"
    with (IsolatedFileAgent(parent_path, reload_on_reset=True) as parent_agent,
          IsolatedFileAgent(examiner_path, reload_on_reset=True) as examiner_agent):
        rule = FrontLoadRule(parent_agent) if use_rule else None
        ours = rule if rule is not None else parent_agent
        pair = [ours, examiner_agent] if seat == 0 else [examiner_agent, ours]
        env = make("kaggriculture", configuration={"seed": int(seed)})
        env.run(pair)
        steps = env.steps
    final = steps[-1]
    record = {"cash": float(final[seat].reward),
              "opponent_cash": float(final[1 - seat].reward),
              "statuses": [str(state.status) for state in final],
              "snapshot": terminal_snapshot(steps, seat),
              "shops": list((final[seat].observation.get("town") or {}).get("unlocked_shops") or [])}
    if rule is not None:
        record.update(rule.summary())
    return record


def run_cell(job):
    parent_path, examiners, seed, seat = job
    cells = []
    for label, examiner_path in examiners:
        outcome = {"seed": seed, "seat": seat, "examiner": label, "status": "done"}
        try:
            parent_result = run_variant(parent_path, examiner_path, seed, seat, use_rule=False)
            candidate_result = run_variant(parent_path, examiner_path, seed, seat, use_rule=True)
        except BaseException as exc:
            outcome["status"] = "failed"
            outcome["failure"] = repr(exc)
            cells.append(outcome)
            continue
        gain = candidate_result["cash"] - parent_result["cash"]
        outcome.update({
            "parent_cash": parent_result["cash"],
            "candidate_cash": candidate_result["cash"],
            "opponent_cash_parent": parent_result["opponent_cash"],
            "opponent_cash_candidate": candidate_result["opponent_cash"],
            "gain": gain,
            "gain_pct_of_parent": (100.0 * gain / parent_result["cash"]) if parent_result["cash"] else 0.0,
            "all_done": (parent_result["statuses"] == ["DONE", "DONE"]
                         and candidate_result["statuses"] == ["DONE", "DONE"]),
            "candidate_leak_total": candidate_result["snapshot"]["leak_total"],
            "animals_parent": parent_result["snapshot"]["animals"],
            "animals_candidate": candidate_result["snapshot"]["animals"],
            "triggered_steps": candidate_result["triggered_steps"],
            "first_trigger_step": candidate_result["first_trigger_step"],
            "front_loaded_units": candidate_result["front_loaded_units"],
            "skipped_for_slots": candidate_result["skipped_for_slots"],
            "max_orders_in_a_turn": candidate_result["max_orders_in_a_turn"],
            "shop_world_changed": candidate_result["shops"] != parent_result["shops"],
        })
        cells.append(outcome)
    return cells


def median(values):
    if not values:
        return 0.0
    ordered = sorted(values)
    return ordered[len(ordered) // 2]


def mean(values):
    return sum(values) / len(values) if values else 0.0


# ---- synthetic invariants: no engine game needed ------------------------------------
def _observation(step, prices, shed, inventory=None):
    return {"step": step,
            "market": {"prices": dict(prices), "inventory": dict(inventory or {})},
            "private": {"shed": dict(shed)},
            "farms": [{}, {}], "observations": []}


def self_test():
    """Check the rule on fabricated states before spending a single engine game."""
    failures = []

    def check(name, condition):
        if not condition:
            failures.append(name)

    def parent_passthrough(*args, **kwargs):
        return {"market": [["SELL", "TOMATO", 4]], "move": "UP"}

    # a) outside the window the action must be the parent's object, value-for-value
    rule = FrontLoadRule(parent_passthrough)
    far = rule(_observation(96, {"TOMATO": 90}, {"TOMATO": 12}), None)
    check("no_change_outside_window", far["market"] == [["SELL", "TOMATO", 4]])

    # b) a product that is excluded is never touched even when its quote is at its best
    def parent_feed(*args, **kwargs):
        return {"market": [["SELL", "WHEAT", 2], ["SELL", "FERTILIZER", 1]]}

    rule = FrontLoadRule(parent_feed)
    out = rule(_observation(200, {"WHEAT": 50, "FERTILIZER": 40}, {"WHEAT": 30, "FERTILIZER": 20}), None)
    check("feed_and_input_untouched",
          out["market"] == [["SELL", "WHEAT", 2], ["SELL", "FERTILIZER", 1]])

    # c) zero-quantity orders are never emitted and a parent order is never dropped
    rule = FrontLoadRule(lambda *a, **k: {"market": []})
    out = rule(_observation(200, {}, {}), None)
    check("no_orders_on_empty_state", out["market"] == [])
    check("no_triggers_on_empty_state", rule.triggered_steps == 0)

    # d) the release tops up the parent's own order to exactly the holding, once
    def parent_partial(*args, **kwargs):
        return {"market": [["SELL", "WOOL", 3], "HIRE", ["BUY_SEED", "CARROT", 5]]}

    rule = FrontLoadRule(parent_partial)
    out = rule(_observation(200, {"WOOL": 40}, {"WOOL": 9}), None)
    check("tops_up_existing_order", ["SELL", "WOOL", 9] in out["market"])
    check("single_order_per_product",
          sum(1 for o in out["market"] if isinstance(o, list) and o[:2] == ["SELL", "WOOL"]) == 1)
    check("no_zero_quantity_order",
          all(not (isinstance(o, list) and o[0] == "SELL" and int(o[2]) <= 0) for o in out["market"]))
    check("parent_orders_preserved",
          "HIRE" in out["market"] and ["BUY_SEED", "CARROT", 5] in out["market"])

    # e) a quote that fell below the ratio of its own running best does not fire
    rule = FrontLoadRule(lambda *a, **k: {"market": []})
    rule(_observation(150, {"MILK": 100}, {}), None)          # running best becomes 100
    out = rule(_observation(160, {"MILK": 80}, {"MILK": 5}), None)
    check("falls_below_ratio", out["market"] == [] and rule.triggered_steps == 0)
    out = rule(_observation(170, {"MILK": 90}, {"MILK": 5}), None)
    check("recovers_to_ratio", out["market"] == [["SELL", "MILK", 5]] and rule.triggered_steps == 1)

    # f) the one dollar floor guard and the slot cap
    rule = FrontLoadRule(lambda *a, **k: {"market": []})
    out = rule(_observation(200, {"EGG": 2}, {"EGG": 6}), None)
    check("near_floor_no_release", out["market"] == [])
    crowded = {"market": [["SELL", "CARROT", 1]] * (MAX_MARKET_ORDERS_PER_TURN - 1)}
    rule = FrontLoadRule(lambda *a, **k: deepcopy(crowded))
    out = rule(_observation(200, {"MELON": 70}, {"MELON": 4}), None)
    check("never_exceeds_slot_cap", len(out["market"]) <= MAX_MARKET_ORDERS_PER_TURN)

    # g) running best only ever uses quotes at or before the current step
    rule = FrontLoadRule(lambda *a, **k: {"market": []})
    rule(_observation(300, {"TOMATO": 20}, {}), None)
    check("running_best_tracks_history", rule.best_price_seen["TOMATO"] == 20)

    print(json.dumps({"self_test_failures": failures}, indent=1))
    return 1 if failures else 0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--parent")
    parser.add_argument("--parent-sha")
    parser.add_argument("--examiner", action="append", default=[],
                        help="label=absolute-path=expected-sha256, repeatable")
    parser.add_argument("--seeds")
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--out")
    arguments = parser.parse_args()
    if arguments.self_test:
        return self_test()
    if not (arguments.parent and arguments.parent_sha and arguments.examiner and arguments.seeds
            and arguments.out):
        raise SystemExit("pass --self-test, or --parent/--parent-sha/--examiner/--seeds/--out")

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
        cells = [cell for job in jobs for cell in run_cell(job)]
    else:
        from concurrent.futures import ProcessPoolExecutor

        with ProcessPoolExecutor(max_workers=arguments.workers,
                                 mp_context=mp.get_context("spawn")) as pool:
            cells = [cell for group in pool.map(run_cell, jobs) for cell in group]
    elapsed = time.perf_counter() - started

    done = [c for c in cells if c["status"] == "done"]
    by_examiner = {}
    for label, _path in examiners:
        rows = [c for c in done if c["examiner"] == label]
        if rows:
            by_examiner[label] = {
                "cells": len(rows),
                "mean_gain_pct": round(mean([r["gain_pct_of_parent"] for r in rows]), 3),
                "median_gain_pct": round(median([r["gain_pct_of_parent"] for r in rows]), 3),
                "worst_gain_pct": round(min(r["gain_pct_of_parent"] for r in rows), 3),
                "best_gain_pct": round(max(r["gain_pct_of_parent"] for r in rows), 3),
                "cells_at_or_above_floor": sum(
                    1 for r in rows if r["gain_pct_of_parent"] >= MEASURABLE_FLOOR_PERCENT),
                "opponent_cash_delta_mean": round(
                    mean([r["opponent_cash_candidate"] - r["opponent_cash_parent"] for r in rows]), 1),
                "mean_front_loaded_units": round(mean([r["front_loaded_units"] for r in rows]), 1),
                "max_leak_total": max(r["candidate_leak_total"] for r in rows),
                "min_triggered_steps": min(r["triggered_steps"] for r in rows),
                "animals_lost": sum(r["animals_parent"] - r["animals_candidate"] for r in rows),
                "shop_world_changed": sum(1 for r in rows if r["shop_world_changed"]),
            }
    gate = {
        "cells_expected": len(jobs) * len(examiners),
        "cells_done": len(done),
        "all_done_no_crash": (bool(done) and all(c["all_done"] for c in done)
                              and len(done) == len(jobs) * len(examiners)),
        "zero_terminal_leak": all(c["candidate_leak_total"] == 0 for c in done),
        "no_animal_loss_increase": all(c["animals_candidate"] <= c["animals_parent"] for c in done),
        "every_cell_triggered": all(c["triggered_steps"] > 0 for c in done),
        "mean_gain_pct": round(mean([c["gain_pct_of_parent"] for c in done]), 3),
        "measurable_floor_pct": MEASURABLE_FLOOR_PERCENT,
    }
    gate["pass"] = bool(gate["all_done_no_crash"] and gate["zero_terminal_leak"]
                        and gate["no_animal_loss_increase"] and gate["every_cell_triggered"]
                        and gate["mean_gain_pct"] >= MEASURABLE_FLOOR_PERCENT)

    payload = {
        "schema_version": 1, "kind": "front_loaded_sale_release_stage0",
        "card": "CARD-FRONT-LOADED-SALE-RELEASE-20260919",
        "captured_at": datetime.now(timezone.utc).isoformat(),
        "source": " ".join(sys.argv),
        "engine_pin": "kaggle-environments==1.32.7",
        "parent": {"path": os.path.abspath(arguments.parent), "source_sha256": parent_sha},
        "examiners": [{"label": label, "path": path, "source_sha256": source_hash(path)}
                      for label, path in examiners],
        "frozen_rule_constants": {
            "window_steps": [WINDOW_START_STEP, WINDOW_END_STEP],
            "eligible_products": list(ELIGIBLE_PRODUCTS),
            "excluded_products": EXCLUDED_PRODUCTS,
            "front_load_ratio": FRONT_LOAD_RATIO,
            "minimum_price_above_floor": MINIMUM_PRICE_ABOVE_FLOOR,
            "max_market_orders_per_turn": MAX_MARKET_ORDERS_PER_TURN,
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
