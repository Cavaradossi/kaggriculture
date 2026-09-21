"""Sell reschedule ceiling: what is a realisable sell-timing change actually worth?

CARD-ORACLE-CEILING-PROBE-20260919 follow-up instrument.

The generous bound prices every unit at the best price seen in the window, which is unreachable:
the engine's price curve exists precisely to punish added supply, so our own selling destroys the
price we were aiming at. This instrument instead builds concrete reschedules and lets the engine
price them. Both sides' recorded action streams are replayed unchanged except that our market
SELL orders inside the window are collapsed onto one target step. Price impact, the ten-order
per-turn cap, shed capacity, decay and the terminal deadline are all enforced by the engine, so
each variant is an executable schedule rather than an upper bound fantasy.

The remaining generosity is stated explicitly: the opponent's actions are frozen, so it cannot
react to the prices we move. Offline research instrument; re-executes nothing online and
authorises nothing.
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

PRODUCTS = ("WHEAT", "CARROT", "TOMATO", "STRAWBERRY", "MELON",
            "EGG", "MILK", "WOOL", "FERTILIZER")
MEASURABLE_GAIN_PERCENT = 2.0
MAX_MARKET_ORDERS = 10


def source_hash(path):
    raw = open(path, "rb").read().replace(b"\r\n", b"\n")
    return hashlib.sha256(raw).hexdigest()


def require_source_hash(path, expected, label):
    if not os.path.exists(path):
        raise SystemExit("missing %s source: %s" % (label, path))
    actual = source_hash(path)
    if expected and actual != expected:
        raise SystemExit("%s identity mismatch: sha256=%s registered=%s" % (path, actual, expected))
    return actual


class SideRecorder:
    """Wraps an agent and keeps every submitted action in step order."""

    def __init__(self, inner):
        self.inner = inner
        self.actions = []
        self.failure = None

    def __call__(self, observation, configuration=None):
        try:
            action = self.inner(observation, configuration)
        except BaseException as exc:
            self.failure = repr(exc)
            action = {"farmer": ["PASS"], "hands": [], "market": []}
        stored = json.loads(json.dumps(action))
        self.actions.append(stored)
        return stored


class StreamPlayer:
    def __init__(self, actions):
        self.actions = actions

    def __call__(self, observation, configuration=None):
        step = int(observation.get("step", 0) or 0)
        if 0 <= step < len(self.actions):
            return deepcopy(self.actions[step])
        player = int(observation.get("player", 0) or 0)
        farms = observation.get("farms") or []
        hands = (farms[player] or {}).get("hands") or [] if 0 <= player < len(farms) else []
        return {"farmer": ["PASS"], "hands": [["PASS"] for _ in hands], "market": []}


def collapse_sells_to_step(actions, window_start, window_end, target_step):
    """Move every SELL inside the window onto one step, merged per product, slot-capped."""
    moved = {}
    rebuilt = deepcopy(actions)
    for step in range(window_start, min(window_end, len(rebuilt) - 1) + 1):
        kept = []
        for order in rebuilt[step].get("market") or []:
            if isinstance(order, (list, tuple)) and len(order) >= 3 and order[0] == "SELL":
                product = order[1]
                if product in PRODUCTS:
                    moved[product] = moved.get(product, 0) + int(order[2])
                    continue
            kept.append(order)
        rebuilt[step]["market"] = kept

    if not moved or not (window_start <= target_step <= window_end):
        return None, moved
    # highest stated quantity first: when the ten-slot cap bites, that keeps the larger orders
    merged = sorted(moved.items(), key=lambda item: -item[1])[:MAX_MARKET_ORDERS]
    target_orders = [list(order) for order in (rebuilt[target_step].get("market") or [])
                     if not (isinstance(order, (list, tuple)) and order and order[0] == "SELL")]
    free_slots = MAX_MARKET_ORDERS - len(target_orders)
    for product, quantity in merged[:max(0, free_slots)]:
        target_orders.append(["SELL", product, quantity])
    rebuilt[target_step]["market"] = target_orders
    return rebuilt, moved


def shift_sells(actions, window_start, window_end, delta):
    """Move every window SELL by the same number of steps, merging per target step and product."""
    if delta == 0:
        return None, {}
    rebuilt = deepcopy(actions)
    moved = {}
    for step in range(window_start, min(window_end, len(rebuilt) - 1) + 1):
        kept = []
        for order in rebuilt[step].get("market") or []:
            if isinstance(order, (list, tuple)) and len(order) >= 3 and order[0] == "SELL"                     and order[1] in PRODUCTS:
                moved.setdefault(order[1], 0)
                moved[order[1]] += int(order[2])
                continue
            kept.append(order)
        rebuilt[step]["market"] = kept

    landing = sorted(set(min(window_end, max(window_start, step + delta))
                         for step in range(window_start, min(window_end, len(rebuilt) - 1) + 1)))
    if not landing or not moved:
        return None, moved
    target = landing[len(landing) // 2]
    existing = [list(order) for order in (rebuilt[target].get("market") or [])
                if not (isinstance(order, (list, tuple)) and order and order[0] == "SELL")]
    free_slots = MAX_MARKET_ORDERS - len(existing)
    for product, quantity in sorted(moved.items(), key=lambda item: -item[1])[:max(0, free_slots)]:
        existing.append(["SELL", product, quantity])
    rebuilt[target]["market"] = existing
    return rebuilt, moved


def play(seed, our_stream, opponent_stream, our_seat):
    pair = [our_stream, opponent_stream] if our_seat == 0 else [opponent_stream, our_stream]
    env = make("kaggriculture", configuration={"seed": int(seed)})
    env.run(pair)
    final = env.steps[-1]
    return (float(final[our_seat].reward), float(final[1 - our_seat].reward),
            [str(state.status) for state in final])


def run_cell(job):
    parent_path, examiner_path, seed, seat, window_start, window_end, target_count = job
    os.environ["PYTHONHASHSEED"] = "0"
    from tools.isolated_file_agent import IsolatedFileAgent

    record = {"seed": seed, "seat": seat, "window": [window_start, window_end], "status": "unknown"}
    try:
        with (IsolatedFileAgent(parent_path, reload_on_reset=True) as parent,
              IsolatedFileAgent(examiner_path, reload_on_reset=True) as examiner):
            our_recorder = SideRecorder(parent)
            their_recorder = SideRecorder(examiner)
            pair = [our_recorder, their_recorder] if seat == 0 else [their_recorder, our_recorder]
            env = make("kaggriculture", configuration={"seed": int(seed)})
            env.run(pair)
    except BaseException as exc:
        record["status"] = "run_failed"
        record["failure"] = repr(exc)
        return record

    final = env.steps[-1]
    if [str(state.status) for state in final] != ["DONE", "DONE"]:
        record["status"] = "not_done"
        return record
    if our_recorder.failure or their_recorder.failure:
        record["status"] = "agent_failure"
        record["failure"] = our_recorder.failure or their_recorder.failure
        return record

    ours = our_recorder.actions
    theirs = their_recorder.actions
    parent_cash, opponent_cash, _ = play(seed, StreamPlayer(ours), StreamPlayer(theirs), seat)
    record["both_streams_frozen_match"] = abs(parent_cash - float(final[seat].reward)) < 0.5
    record["parent_cash_live"] = float(final[seat].reward)
    record["parent_cash_frozen"] = parent_cash
    record["opponent_cash_frozen"] = opponent_cash
    if not record["both_streams_frozen_match"]:
        record["status"] = "frozen_replay_not_exact"
        return record

    span = window_end - window_start
    targets = [window_start + int(round(k * span / max(1, target_count - 1)))
               for k in range(target_count)]
    targets = sorted(set(targets))
    shifts = [value for value in (-48, -24, -12, -6, 6, 12, 24, 48)]

    best_gain, best_schedule, schedules_tested = 0.0, None, 0
    per_target = []
    candidates = [("collapse", target, collapse_sells_to_step(ours, window_start, window_end, target))
                  for target in targets]
    candidates += [("shift", delta, shift_sells(ours, window_start, window_end, delta))
                   for delta in shifts]
    for family, label, (variant, moved) in candidates:
        if variant is None:
            continue
        schedules_tested += 1
        cash, _opp, statuses = play(seed, StreamPlayer(variant), StreamPlayer(theirs), seat)
        if statuses != ["DONE", "DONE"]:
            continue
        gain = cash - parent_cash
        per_target.append({"family": family, "target": label, "cash": cash, "gain": gain,
                           "gain_pct_of_parent": 100.0 * gain / parent_cash if parent_cash else 0.0,
                           "units_moved": sum(moved.values())})
        if gain > best_gain:
            best_gain, best_schedule = gain, [family, label]
    record["schedules_tested"] = schedules_tested
    record["per_target"] = per_target
    record["best_schedule"] = best_schedule
    record["best_gain"] = best_gain
    record["best_gain_pct_of_parent"] = (100.0 * best_gain / parent_cash) if parent_cash else 0.0
    record["worst_gain_pct_of_parent"] = (
        100.0 * min((row["gain"] for row in per_target), default=0.0) / parent_cash
    ) if parent_cash else 0.0
    record["status"] = "done"
    return record


def median(values):
    if not values:
        return 0.0
    ordered = sorted(values)
    return ordered[len(ordered) // 2]


def summarise(records):
    done = [r for r in records if r["status"] == "done"]
    reaching = [r for r in done if r["best_gain_pct_of_parent"] >= MEASURABLE_GAIN_PERCENT]
    return {
        "cells": len(records),
        "cells_done": len(done),
        "failed": len(records) - len(done),
        "frozen_replay_exact": sum(1 for r in records if r.get("both_streams_frozen_match")),
        "median_best_gain_pct": median([r["best_gain_pct_of_parent"] for r in done]),
        "max_best_gain_pct": max((r["best_gain_pct_of_parent"] for r in done), default=0.0),
        "median_worst_gain_pct": median([r["worst_gain_pct_of_parent"] for r in done]),
        "cells_best_gain_at_or_above_measurable_floor": len(reaching),
        "share_at_or_above_measurable_floor": len(reaching) / len(done) if done else 0.0,
        "median_schedules_tested": median([r["schedules_tested"] for r in done]),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--parent", required=True)
    parser.add_argument("--parent-sha", required=True)
    parser.add_argument("--examiner", required=True)
    parser.add_argument("--examiner-sha", default="")
    parser.add_argument("--seeds", required=True, help="inclusive lo-hi")
    parser.add_argument("--windows", required=True,
                        help="semicolon list of lo-hi step windows, e.g. 288-432;432-576")
    parser.add_argument("--targets-per-window", type=int, default=12)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--out", required=True)
    arguments = parser.parse_args()

    parent_sha = require_source_hash(arguments.parent, arguments.parent_sha, "parent")
    examiner_path = os.path.abspath(arguments.examiner)
    examiner_sha = require_source_hash(examiner_path, arguments.examiner_sha, "examiner")

    low, high = (int(value) for value in arguments.seeds.split("-"))
    windows = [tuple(int(value) for value in spec.split("-")) for spec in arguments.windows.split(";")]
    jobs = [(arguments.parent, examiner_path, seed, seat, window_start, window_end,
             arguments.targets_per_window)
            for window_start, window_end in windows
            for seed in range(low, high + 1) for seat in (0, 1)]

    started = time.perf_counter()
    if arguments.workers <= 1:
        records = [run_cell(job) for job in jobs]
    else:
        from concurrent.futures import ProcessPoolExecutor

        with ProcessPoolExecutor(max_workers=arguments.workers,
                                 mp_context=mp.get_context("spawn")) as executor:
            records = list(executor.map(run_cell, jobs))
    elapsed = time.perf_counter() - started

    by_window = {}
    for (window_start, window_end) in windows:
        subset = [r for r in records
                  if r["window"] == [window_start, window_end]]
        by_window["%d-%d" % (window_start, window_end)] = summarise(subset)

    payload = {
        "schema_version": 1,
        "kind": "sell_reschedule_ceiling",
        "card": "CARD-ORACLE-CEILING-PROBE-20260919",
        "captured_at": datetime.now(timezone.utc).isoformat(),
        "source": " ".join(sys.argv),
        "engine_pin": "kaggle-environments==1.32.7",
        "parent": {"path": os.path.abspath(arguments.parent), "source_sha256": parent_sha},
        "examiner": {"path": examiner_path, "source_sha256": examiner_sha},
        "windows": ["%d-%d" % pair for pair in windows],
        "targets_per_window": arguments.targets_per_window,
        "wall_seconds": elapsed,
        "episodes_replayed": sum(r.get("schedules_tested", 0) + 1 for r in records),
        "remaining_generosity": "the opponent's submitted actions are frozen, so it cannot adjust "
                                "to the prices our reschedule moves; every other mechanic is enforced by the engine",
        "by_window": by_window,
        "records": records,
    }
    os.makedirs(arguments.out, exist_ok=True)
    destination = os.path.join(arguments.out, "reschedule_ceiling.json")
    with open(destination, "w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=1)
    print(json.dumps({"wall_seconds": round(elapsed, 1),
                      "episodes_replayed": payload["episodes_replayed"],
                      "by_window": by_window}, indent=1))
    print("wrote", destination)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
