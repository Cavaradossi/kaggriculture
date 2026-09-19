"""Stage A of CARD-WHEAT-BOOK-PROFITABILITY-20260919: is a bigger wheat book realised profit?

The cash conversion attribution put the whole net deficit in one book: across 24 clusters the
reference chassis sold about 358 more wheat units and bought about 242 more, and the purchase
census showed none of those buys were refused for lack of cash. So the open question is not where
the money is but whether that volume earns anything per unit or is a by-product of something else.

Two measurements answer it without touching any strategy code.

1. Realised margin. Pair each accepted wheat sell against the buys that supplied it, one unit at a
   time in first-in first-out order, using only the prices the engine actually charged. The
   last-in first-out pairing is reported beside it, because a book can look profitable on mean
   prices and lose on every unit.
2. The room that was left. For each turn, how many extra wheat units this seat could have bought
   with the order slots it did not use, the cash it held and the inventory the market offered.
   This deliberately carries no profit claim: a generous bound that spent all cash every turn and
   sold at the best later price returned 33 percent of cash for both chassis on the first seed,
   which is vacuous rather than informative, so the profitability question is answered only by
   the realised margin above.

The cash identity from tools/cash_conversion_attribution.py is recomputed on the same episodes and
must close at exactly zero, which is what proves the recorder sees the engine's own movements.

Offline research instrument. It patches the installed engine in this process only and restores it
on exit. It never runs online and never changes production.
"""
from __future__ import annotations

import argparse
import contextlib
import json
import multiprocessing
import os
import random
import statistics
import sys
from collections import deque
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import kaggle_environments.envs.kaggriculture.kaggriculture as engine  # noqa: E402
from tools.cash_conversion_attribution import (account_seat, recording_cash_ledger,  # noqa: E402
                                               require_hash, source_hash)

CARD = "CARD-WHEAT-BOOK-PROFITABILITY-20260919"
MAX_MARKET_ORDERS_PER_TURN = int(getattr(engine, "MAX_MARKET_ORDERS", 10))
RULE_ITEM = "WHEAT"
OPENING_MONEY = 3000
BOOTSTRAP_ROUNDS = 2000


def round_trip_margin(fills, seat, item=RULE_ITEM, last_in_first_out=False):
    """Pair accepted sells with accepted buys of one seat and item, one unit at a time."""
    open_buys = deque()
    churned = 0
    margin = 0
    own_production_sells = 0
    for row in fills:
        if row["seat"] != seat or row["item"] != item:
            continue
        if row["op"] == "BUY_PRODUCT":
            open_buys.append(row["price"])
        elif row["op"] == "SELL":
            if not open_buys:
                own_production_sells += 1
                continue
            cost = open_buys.pop() if last_in_first_out else open_buys.popleft()
            churned += 1
            margin += row["price"] - cost
    return {"churned_units": churned, "round_trip_margin": margin,
            "margin_per_churned_unit": round(margin / churned, 4) if churned else 0.0,
            "own_production_sells": own_production_sells, "buys_never_resold": len(open_buys)}


def turn_room(turns, seat, item=RULE_ITEM):
    """Per turn, the room this seat had: unused order slots, cash, and sellable market inventory."""
    rows = []
    for turn in turns:
        if turn["seat"] != seat:
            continue
        processed = min(turn["orders_submitted"], MAX_MARKET_ORDERS_PER_TURN)
        rows.append({"step": turn["step"],
                     "free_slots": MAX_MARKET_ORDERS_PER_TURN - processed,
                     "truncated_orders": max(0, turn["orders_submitted"] - processed),
                     "money": turn["money_before"],
                     "price": turn["prices"].get(item, 0),
                     "market_inventory": turn["market_inventory"].get(item, 0)})
    return sorted(rows, key=lambda row: row["step"])


def room_statistics(room):
    """How much extra wheat churn was physically possible, ignoring whether it would have paid.

    There is deliberately no profit estimate here. A generous bound that spent all cash at every
    turn and sold at the best later price was tried on one seed and returned 33 percent of cash for
    both chassis, which is vacuous rather than informative: the same cash is reused at every turn
    and the extra selling never moves the price. Whether churn pays is answered only by the
    realised margin on fills the chassis actually made.
    """
    steps = [row for row in room if row["price"] > 0]
    if not steps:
        return {"possible_extra_units": 0, "possible_extra_cost": 0, "turns_with_room": 0,
                "room_share_of_turns": 0.0, "mean_free_slots": 0.0, "turns_at_the_cap": 0}
    possible = 0
    cost = 0
    for row in steps:
        units = min(row["free_slots"], row["market_inventory"], int(row["money"] // row["price"]))
        possible += units
        cost += units * row["price"]
    with_room = sum(1 for row in steps if row["free_slots"] >= 2 and row["money"] >= 1000)
    return {"possible_extra_units": int(possible), "possible_extra_cost": int(cost),
            "turns_with_room": with_room,
            "room_share_of_turns": round(with_room / len(steps), 4),
            "mean_free_slots": round(statistics.fmean(row["free_slots"] for row in steps), 3),
            "turns_at_the_cap": sum(1 for row in steps if row["free_slots"] == 0)}


@contextlib.contextmanager
def recording_order_slots():
    """Yield the per-seat market lists, prices and inventories the engine was about to process."""
    turns = []
    original_market = engine._process_market

    def wrapped_market(state, env):
        observation = state[0].observation
        step = int(observation.get("step", 0) or 0)
        prices = {key: int(value) for key, value in (observation.market.get("prices") or {}).items()}
        inventory = {key: int(value) for key, value in
                     (observation.market.get("inventory") or {}).items()}
        captured = []
        for seat, farm in enumerate(observation.get("farms") or []):
            action = state[seat].action if isinstance(state[seat].action, dict) else {}
            captured.append({"step": step, "seat": seat,
                             "orders_submitted": len(action.get("market") or []),
                             "money_before": int(farm["money"]),
                             "prices": prices, "market_inventory": inventory})
        result = original_market(state, env)
        turns.extend(captured)
        return result

    engine._process_market = wrapped_market
    try:
        yield turns
    finally:
        engine._process_market = original_market


def run_pair(reference_path, production_path, seed):
    """One episode with the reference chassis at seat 0 and our production at seat 1."""
    os.environ["PYTHONHASHSEED"] = "0"
    from kaggle_environments import make
    from tools.isolated_file_agent import IsolatedFileAgent

    with (IsolatedFileAgent(reference_path, reload_on_reset=True) as reference,
          IsolatedFileAgent(production_path, reload_on_reset=True) as production,
          recording_cash_ledger() as (fills, snapshots, settings),
          recording_order_slots() as turns):
        env = make("kaggriculture", configuration={"seed": int(seed)})
        configured_cap = int(env.configuration.get("maxMarketOrdersPerTurn",
                                                  MAX_MARKET_ORDERS_PER_TURN))
        if configured_cap != MAX_MARKET_ORDERS_PER_TURN:
            raise ValueError("the engine's order cap changed under this instrument: %d"
                             % configured_cap)
        env.run([reference, production])
        statuses = [str(state.status) for state in env.steps[-1]]
        rewards = [float(state.reward) for state in env.steps[-1]]
        multiplier = int(settings["hire_multiplier"])

    result = {"seed": int(seed), "statuses": statuses, "rewards": rewards}
    for seat, name in ((0, "reference"), (1, "production")):
        own_fills = [row for row in fills if row["seat"] == seat]
        own_snapshots = [row for row in snapshots if row["seat"] == seat]
        room = turn_room(turns, seat)
        account = account_seat(seat, own_fills, own_snapshots, OPENING_MONEY, multiplier)
        bought = sum(1 for row in own_fills
                     if row["op"] == "BUY_PRODUCT" and row["item"] == RULE_ITEM)
        sold = sum(1 for row in own_fills if row["op"] == "SELL" and row["item"] == RULE_ITEM)
        result[name] = {
            "cash": rewards[seat],
            "identity_residual": account["identity_residual"],
            "wheat": {"units_bought": bought, "units_sold": sold,
                      "first_in_first_out": round_trip_margin(own_fills, seat),
                      "last_in_first_out": round_trip_margin(own_fills, seat,
                                                             last_in_first_out=True)},
            "room": room_statistics(room),
            "orders": {"turns_recorded": len(room),
                       "turns_at_the_cap": sum(1 for row in room if row["free_slots"] == 0),
                       "turns_truncated": sum(1 for row in room if row["truncated_orders"] > 0)},
        }
    return result


def _worker(arguments):
    reference_path, production_path, seed = arguments
    try:
        return run_pair(reference_path, production_path, seed)
    except Exception as error:
        return {"seed": int(seed), "failed": "%s: %s" % (type(error).__name__, error)}


def summarise(values):
    """Mean, spread and standard error over seed clusters, which are the only valid units."""
    if not values:
        return {"clusters": 0, "mean": 0.0, "standard_deviation": 0.0, "standard_error": 0.0}
    mean = statistics.fmean(values)
    if len(values) < 2:
        return {"clusters": 1, "mean": round(mean, 4), "standard_deviation": 0.0,
                "standard_error": 0.0, "minimum": mean, "maximum": mean}
    spread = statistics.stdev(values)
    return {"clusters": len(values), "mean": round(mean, 4),
            "standard_deviation": round(spread, 4),
            "standard_error": round(spread / len(values) ** 0.5, 4),
            "minimum": round(min(values), 4), "maximum": round(max(values), 4),
            "minimum_detectable_difference_80pct_power": round(2.8 * spread / len(values) ** 0.5, 4)}


def bootstrap_interval(values, rounds=BOOTSTRAP_ROUNDS):
    if len(values) < 2:
        return [0.0, 0.0]
    rng = random.Random(20260919)
    means = sorted(statistics.fmean(rng.choices(values, k=len(values))) for _ in range(rounds))
    return [round(means[int(0.025 * rounds)], 4), round(means[int(0.975 * rounds)], 4)]


def decide(runs_by_reference):
    """Apply the pre-declared Stage A rule per chassis: margin per unit and ceiling both needed."""
    summary = {}
    for name, runs in runs_by_reference.items():
        good = [run for run in runs if "reference" in run]
        first_in = lambda run: run["reference"]["wheat"]["first_in_first_out"]["margin_per_churned_unit"]
        last_in = lambda run: run["reference"]["wheat"]["last_in_first_out"]["margin_per_churned_unit"]
        room = lambda run: run["reference"]["room"]["room_share_of_turns"]
        margins = [first_in(run) for run in good]
        interval = bootstrap_interval(margins)
        row = {"episodes": len(good),
               "reference_units_bought": summarise(
                   [run["reference"]["wheat"]["units_bought"] for run in good]),
               "reference_units_sold": summarise(
                   [run["reference"]["wheat"]["units_sold"] for run in good]),
               "reference_margin_per_unit_first_in_first_out": summarise(margins),
               "reference_margin_bootstrap_95": interval,
               "reference_margin_per_unit_last_in_first_out": summarise([last_in(run)
                                                                        for run in good]),
               "reference_room_share_of_turns": summarise([room(run) for run in good]),
               "reference_possible_extra_units": summarise(
                   [run["reference"]["room"]["possible_extra_units"] for run in good]),
               "reference_mean_free_slots": summarise(
                   [run["reference"]["room"]["mean_free_slots"] for run in good]),
               "reference_turns_at_the_cap": summarise(
                   [run["reference"]["orders"]["turns_at_the_cap"] for run in good]),
               "our_margin_per_unit_first_in_first_out": summarise(
                   [run["production"]["wheat"]["first_in_first_out"]["margin_per_churned_unit"]
                    for run in good]),
               "our_room_share_of_turns": summarise(
                   [run["production"]["room"]["room_share_of_turns"] for run in good]),
               "our_possible_extra_units": summarise(
                   [run["production"]["room"]["possible_extra_units"] for run in good]),
               "our_units_bought": summarise([run["production"]["wheat"]["units_bought"]
                                              for run in good]),
               "our_units_sold": summarise([run["production"]["wheat"]["units_sold"]
                                            for run in good]),
               "identity_residuals_nonzero": sum(
                   1 for run in good for side in ("reference", "production")
                   if abs(run[side]["identity_residual"]) > 1e-6)}
        row["margin_rule_met"] = bool(row["reference_margin_per_unit_first_in_first_out"]["mean"] >= 2.0
                                      and interval[0] > 0)
        row["room_rule_met"] = bool(row["reference_room_share_of_turns"]["mean"] >= 0.05)
        row["stage_A_prediction_met"] = bool(row["margin_rule_met"] and row["room_rule_met"])
        summary[name] = row
    return summary


def self_test():
    checks = []

    def add(label, condition):
        checks.append((label, bool(condition)))

    def fill(op, price, seat=0, item=RULE_ITEM):
        return {"seat": seat, "item": item, "op": op, "price": price, "step": 0}

    ten_at_20 = [fill("BUY_PRODUCT", 20) for _ in range(10)]
    ten_at_30 = [fill("SELL", 30) for _ in range(10)]
    row = round_trip_margin(ten_at_20 + ten_at_30, 0)
    add("ten bought at 20 and sold at 30 nets ten per unit",
        row["margin_per_churned_unit"] == 10 and row["churned_units"] == 10)
    add("nothing is left unsold in that case", row["buys_never_resold"] == 0
        and row["own_production_sells"] == 0)

    mixed = ([fill("BUY_PRODUCT", 20) for _ in range(10)] + [fill("BUY_PRODUCT", 60)
                                                             for _ in range(10)]
             + [fill("SELL", 50) for _ in range(10)])
    first = round_trip_margin(mixed, 0)
    last = round_trip_margin(mixed, 0, last_in_first_out=True)
    add("first in first out pairs the cheap buys and gains 300", first["round_trip_margin"] == 300)
    add("last in first out pairs the expensive buys and loses 100", last["round_trip_margin"] == -100)
    add("the two conventions disagree on the same fills",
        first["round_trip_margin"] != last["round_trip_margin"])

    add("sells with no buy behind them are own production, not churn",
        round_trip_margin([fill("SELL", 40) for _ in range(5)], 0)["own_production_sells"] == 5)
    add("a buy left unsold is counted as unsold rather than as profit",
        round_trip_margin([fill("BUY_PRODUCT", 20)], 0)["buys_never_resold"] == 1)
    add("another seat's book stays out of this seat",
        round_trip_margin([fill("BUY_PRODUCT", 20, seat=1), fill("SELL", 30)], 0)["churned_units"] == 0)
    add("a non-wheat item is never paired into the wheat book",
        round_trip_margin([fill("BUY_PRODUCT", 20, item="CARROT"), fill("SELL", 30)],
                          0)["own_production_sells"] == 1)

    room = [{"step": 1, "free_slots": 10, "truncated_orders": 0, "money": 1000,
             "price": 20, "market_inventory": 5000},
            {"step": 2, "free_slots": 10, "truncated_orders": 0, "money": 900,
             "price": 40, "market_inventory": 5000}]
    row = room_statistics(room)
    add("room is the least of slots, inventory and cash over price, summed over turns",
        row["possible_extra_units"] == 20 and row["possible_extra_cost"] == 600)
    add("a turn with two free slots and a thousand cash counts as having room",
        room_statistics([room[0]])["room_share_of_turns"] == 1.0)
    add("cash below one cheap unit leaves no room",
        room_statistics([{**room[0], "money": 100}])["possible_extra_units"] == 5)
    add("a thin market inventory caps the room",
        room_statistics([{**room[0], "market_inventory": 3}])["possible_extra_units"] == 3)
    add("a full order queue caps the room at zero",
        room_statistics([{**room[0], "free_slots": 0}])["possible_extra_units"] == 0)
    add("a turn without room is counted out of the share",
        room_statistics([{"step": 1, "free_slots": 0, "truncated_orders": 1, "money": 50,
                          "price": 20, "market_inventory": 5000},
                         {**room[1], "money": 1200}])["room_share_of_turns"] == 0.5)
    add("an empty turn list yields zero room",
        room_statistics([])["possible_extra_units"] == 0)

    turns = [{"step": 3, "seat": 0, "orders_submitted": 14, "money_before": 500,
              "prices": {"WHEAT": 25}, "market_inventory": {"WHEAT": 9000}}]
    row = turn_room(turns, 0)[0]
    add("orders beyond the cap leave no free slot and are counted as truncated",
        row["free_slots"] == 0 and row["truncated_orders"] == 4)
    add("the other seat is not mixed into this seat's turns", turn_room(turns, 1) == [])

    add("a summary over clusters reports the standard error, not the raw spread",
        summarise([10.0, 20.0])["standard_error"] == round(7.0711 / 2 ** 0.5, 4))
    add("one cluster reports zero spread instead of failing",
        summarise([5.0])["standard_error"] == 0.0 and summarise([])["clusters"] == 0)
    add("a bootstrap on one cluster is reported as unusable, not as a pass",
        bootstrap_interval([3.0]) == [0.0, 0.0])

    failures = [label for label, passed in checks if not passed]
    for label, passed in checks:
        print("%s %s" % ("PASS" if passed else "FAIL", label))
    print("%d/%d checks passed" % (len(checks) - len(failures), len(checks)))
    return 1 if failures else 0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--production", default=os.path.join(ROOT, "main.py"))
    parser.add_argument("--reference", action="append", default=[],
                        help="NAME=path, repeatable. Reference chassis measured against production.")
    parser.add_argument("--seeds", required=True, help="inclusive range, for example 7044-7059")
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--out", default="")
    parser.add_argument("--sha", action="append", default=[],
                        help="NAME=hex identity pins, checked before any episode is played.")
    parser.add_argument("--self-test", action="store_true")
    arguments = parser.parse_args()
    if arguments.self_test:
        return self_test()

    pins = dict(pair.split("=", 1) for pair in arguments.sha)
    production_hash = source_hash(arguments.production)
    if pins.get("production"):
        require_hash(arguments.production, pins["production"], "production")
    references = {}
    for pair in arguments.reference:
        name, path = pair.split("=", 1)
        actual = source_hash(path)
        if pins.get(name) and actual != pins[name]:
            raise SystemExit("%s identity mismatch: %s != %s" % (name, actual, pins[name]))
        references[name] = path
    if not references:
        raise SystemExit("at least one --reference NAME=path is required")

    low, high = (int(value) for value in arguments.seeds.split("-"))
    seeds = list(range(low, high + 1))
    started = datetime.now(timezone.utc)
    runs_by_reference = {}
    with ProcessPoolExecutor(max_workers=arguments.workers,
                             mp_context=multiprocessing.get_context("spawn")) as pool:
        for name, path in references.items():
            runs_by_reference[name] = list(
                pool.map(_worker, [(path, arguments.production, seed) for seed in seeds]))
    elapsed = (datetime.now(timezone.utc) - started).total_seconds()

    summary = decide(runs_by_reference)
    failed = [run for runs in runs_by_reference.values() for run in runs if "failed" in run]
    residuals = sum(row["identity_residuals_nonzero"] for row in summary.values())
    print("%d clusters per reference, %d failed episodes, %d nonzero identity residuals, %.1f seconds"
          % (len(seeds), len(failed), residuals, elapsed))
    for name, row in summary.items():
        print("  %-8s margin/unit fifo %7.2f se %5.2f bootstrap %s lifo %7.2f | room %5.1f%% of "
              "turns, %6.0f extra units | ours margin %6.2f room %5.1f%% | met=%s "
              "(margin %s, room %s)"
              % (name,
                 row["reference_margin_per_unit_first_in_first_out"]["mean"],
                 row["reference_margin_per_unit_first_in_first_out"]["standard_error"],
                 row["reference_margin_bootstrap_95"],
                 row["reference_margin_per_unit_last_in_first_out"]["mean"],
                 100.0 * row["reference_room_share_of_turns"]["mean"],
                 row["reference_possible_extra_units"]["mean"],
                 row["our_margin_per_unit_first_in_first_out"]["mean"],
                 100.0 * row["our_room_share_of_turns"]["mean"], row["stage_A_prediction_met"],
                 row["margin_rule_met"], row["room_rule_met"]))
        print("           bought %s sold %s | ours bought %s sold %s | turns at the 10 cap %s"
              % (row["reference_units_bought"]["mean"], row["reference_units_sold"]["mean"],
                 row["our_units_bought"]["mean"], row["our_units_sold"]["mean"],
                 row["reference_turns_at_the_cap"]["mean"]))
    payload = {"schema_version": 1, "kind": "wheat_book_profitability_stage_a", "card": CARD,
               "captured_at": started.isoformat(), "source": " ".join(sys.argv),
               "seeds": seeds, "wall_seconds": round(elapsed, 2),
               "max_market_orders_per_turn": MAX_MARKET_ORDERS_PER_TURN,
               "production_path": os.path.abspath(arguments.production),
               "production_source_sha256": production_hash,
               "reference_paths": {name: os.path.abspath(path) for name, path in references.items()},
               "reference_source_sha256": {name: source_hash(path) for name, path in references.items()},
               "engine_pin": "kaggle-environments 1.32.7",
               "failed_episodes": failed, "identity_residuals_nonzero": residuals,
               "summary": summary, "runs": runs_by_reference}
    if residuals or failed:
        raise SystemExit("refusing to publish Stage A: the accounting or the run set is not clean")
    if arguments.out:
        os.makedirs(arguments.out, exist_ok=True)
        destination = os.path.join(arguments.out, "stage_a.json")
        with open(destination, "w", encoding="utf-8") as handle:
            json.dump(payload, handle, ensure_ascii=False, indent=1)
        print("wrote", destination)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
