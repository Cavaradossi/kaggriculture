"""Stage D of CARD-PURCHASE-FEASIBILITY-CENSUS-20260919: count what the engine refuses to buy.

A turn's market list is committed by slot, one unit at a time, so a purchase sitting in an earlier
slot than the sale that would fund it can fail purely for lack of cash, and the failure is silent:
the commit returns false, the order is dropped and the step is still consumed. This probe records
every attempt with the money and shed occupancy at that instant, so the two engine refusal
conditions, cash and shed capacity, are separated at the branch rather than inferred from state.

The exhaustive cash identity from tools/cash_conversion_attribution.py is recomputed on the same
episodes and must still close at exactly zero, which is what proves the wrapper sees the engine's
own money movements rather than inventing refusals.

Offline research instrument. It patches the installed engine inside this process only and restores
it on exit; it never runs online and never touches production.
"""
from __future__ import annotations

import argparse
import contextlib
import json
import os
import sys
import time
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import kaggle_environments.envs.kaggriculture.kaggriculture as engine  # noqa: E402
from kaggle_environments import make  # noqa: E402

from tools.cash_conversion_attribution import (CARD as ATTRIBUTION_CARD, account_seat,  # noqa: E402
                                               require_hash, source_hash)

CARD = "CARD-PURCHASE-FEASIBILITY-CENSUS-20260919"
BUY_OPS = ("BUY_PRODUCT", "BUY_SEED", "BUY_ANIMAL")
SHED_BOUND_OPS = ("BUY_PRODUCT", "BUY_ANIMAL")


@contextlib.contextmanager
def recording_refusals():
    """Yield (attempts, snapshots, settings) for every money decision the engine makes."""
    attempts = []
    snapshots = []
    settings = {"step": None, "seat_of_farm": {}, "hire_multiplier": engine.FARM_HAND_COST_MULT}
    original_commit = engine._commit_unit
    original_market = engine._process_market
    original_hire = engine._do_hire
    original_land = engine._do_buy_land

    def wrapped_commit(op, item, price, farm, private, market, shed_capacity=100):
        money_before = int(farm["money"])
        shed_before = {key: int(value or 0) for key, value in (private["shed"] or {}).items()}
        accepted = original_commit(op, item, price, farm, private, market, shed_capacity)
        attempts.append({"step": settings["step"], "seat": settings["seat_of_farm"].get(id(farm)),
                         "op": op, "item": item, "price": int(price), "accepted": bool(accepted),
                         "money_before": money_before, "shed_total_before": sum(shed_before.values()),
                         "shed_capacity": int(shed_capacity)})
        return accepted

    def wrapped_hire(farm, private, board_size, mult):
        money_before = int(farm["money"])
        hands_before = len(farm.get("hands") or [])
        original_hire(farm, private, board_size, mult)
        attempts.append({"step": settings["step"], "seat": settings["seat_of_farm"].get(id(farm)),
                         "op": "HIRE", "item": "HAND", "price": money_before - int(farm["money"]),
                         "accepted": len(farm["hands"]) > hands_before, "money_before": money_before,
                         "shed_total_before": 0, "shed_capacity": 0})

    def wrapped_land(farm, board_size):
        money_before = int(farm["money"])
        quadrants_before = len(farm.get("unlocked_quadrants") or [])
        original_land(farm, board_size)
        accepted = len(farm["unlocked_quadrants"]) > quadrants_before
        attempts.append({"step": settings["step"], "seat": settings["seat_of_farm"].get(id(farm)),
                         "op": "BUY_LAND", "item": "QUADRANT",
                         "price": engine.LAND_PRICES[max(0, quadrants_before - 1)],
                         "accepted": accepted, "money_before": money_before,
                         "shed_total_before": 0, "shed_capacity": 0})

    def wrapped_market(state, env):
        observation = state[0].observation
        settings["step"] = int(observation.get("step", 0) or 0)
        settings["seat_of_farm"] = {id(farm): index
                                    for index, farm in enumerate(observation.get("farms") or [])}
        settings["hire_multiplier"] = int((env.configuration or {})
                                          .get("farmHandCostMult", engine.FARM_HAND_COST_MULT))
        before = [{"money": int(farm["money"]), "hires_today": int(farm.get("hires_today", 0) or 0),
                   "quadrants": len(farm.get("unlocked_quadrants") or [])}
                  for farm in observation.get("farms") or []]
        result = original_market(state, env)
        for seat, farm in enumerate(observation.get("farms") or []):
            snapshots.append({"step": settings["step"], "seat": seat,
                              "money_before": before[seat]["money"], "money_after": int(farm["money"]),
                              "hires_before": before[seat]["hires_today"],
                              "hires_after": int(farm.get("hires_today", 0) or 0),
                              "quadrants_before": before[seat]["quadrants"],
                              "quadrants_after": len(farm.get("unlocked_quadrants") or [])})
        return result

    engine._commit_unit = wrapped_commit
    engine._do_hire = wrapped_hire
    engine._do_buy_land = wrapped_land
    engine._process_market = wrapped_market
    try:
        yield attempts, snapshots, settings
    finally:
        engine._commit_unit = original_commit
        engine._do_hire = original_hire
        engine._do_buy_land = original_land
        engine._process_market = original_market


def refusal_reason(attempt):
    """The engine's own two conditions, in the order it tests them."""
    if attempt["op"] == "SELL":
        return "nothing_left_in_shed"
    if attempt["op"] == "HIRE" or attempt["op"] == "BUY_LAND":
        return "cash"
    if attempt["money_before"] < attempt["price"]:
        return "cash"
    if attempt["op"] in SHED_BOUND_OPS and attempt["shed_total_before"] >= attempt["shed_capacity"]:
        return "shed_capacity"
    return "other"


def census_seat(seat, attempts):
    rows = {}
    for attempt in attempts:
        if attempt["seat"] != seat:
            continue
        reason = "accepted" if attempt["accepted"] else refusal_reason(attempt)
        entry = rows.setdefault(attempt["op"], {})
        bucket = entry.setdefault(reason, {"units": 0, "value": 0, "items": {}})
        bucket["units"] += 1
        if reason != "accepted":
            bucket["value"] += attempt["price"]
        item = bucket["items"].setdefault(attempt["item"], {"units": 0, "value": 0})
        item["units"] += 1
        if reason != "accepted":
            item["value"] += attempt["price"]
    return rows


def blocked_by_reason(seat, attempts, reason):
    """Units and quoted value refused for one named reason, by item."""
    totals = {}
    for attempt in attempts:
        if attempt["seat"] != seat or attempt["accepted"]:
            continue
        if refusal_reason(attempt) != reason:
            continue
        entry = totals.setdefault(attempt["item"], {"units": 0, "value": 0})
        entry["units"] += 1
        entry["value"] += attempt["price"]
    return totals


def aggregate_items(rows, field):
    totals = {}
    for row in rows:
        for item, entry in row[field].items():
            target = totals.setdefault(item, {"units": 0, "value": 0})
            target["units"] += entry["units"]
            target["value"] += entry["value"]
    return {item: {"units": totals[item]["units"],
                   "value_per_game": round(totals[item]["value"] / len(rows), 1)}
            for item in sorted(totals)}


def run_census(chassis_path, examiner_path, seed, seat):
    os.environ["PYTHONHASHSEED"] = "0"
    from tools.isolated_file_agent import IsolatedFileAgent

    with (IsolatedFileAgent(chassis_path, reload_on_reset=True) as ours,
          IsolatedFileAgent(examiner_path, reload_on_reset=True) as examiner,
          recording_refusals() as (attempts, snapshots, settings)):
        pair = [ours, examiner] if seat == 0 else [examiner, ours]
        env = make("kaggriculture", configuration={"seed": int(seed)})
        env.run(pair)
        statuses = [str(state.status) for state in env.steps[-1]]
        rewards = [float(state.reward) for state in env.steps[-1]]
        opening = int(env.steps[0][seat].observation["farms"][seat]["money"])
        hire_multiplier = settings["hire_multiplier"]

    fills = [attempt for attempt in attempts if attempt["accepted"]
             and attempt["op"] in ("SELL",) + BUY_OPS]
    account = account_seat(seat, fills, snapshots, opening, hire_multiplier)
    identity_closes = (account["identity_residual"] == 0
                       and account["closing_cash_from_identity"] == rewards[seat])
    rows = census_seat(seat, attempts)
    cash_blocked_by_item = blocked_by_reason(seat, attempts, "cash")
    capacity_blocked_by_item = blocked_by_reason(seat, attempts, "shed_capacity")
    cash_blocked = sum(entry["value"] for entry in cash_blocked_by_item.values())
    capacity_blocked = sum(entry["value"] for entry in capacity_blocked_by_item.values())
    return {
        "seed": seed, "seat": seat, "statuses": statuses, "final_cash": rewards[seat],
        "identity_closes": identity_closes, "identity_residual": account["identity_residual"],
        "cash_blocked_value": cash_blocked, "capacity_blocked_value": capacity_blocked,
        "cash_blocked_by_item": cash_blocked_by_item,
        "capacity_blocked_by_item": capacity_blocked_by_item,
        "cash_blocked_value_pct_of_cash": round(100.0 * cash_blocked / rewards[seat], 3)
                                          if rewards[seat] else 0.0,
        "refusals": rows,
        "hires": account["hires"], "land_purchases": account["land_purchases"],
        "market_revenue": account["market_revenue"], "purchases": account["purchases"],
        "hire_spend": account["hire_spend"], "land_spend": account["land_spend"],
    }


def self_test():
    """A refusal census that cannot mislabel a cash block is worse than no census."""
    checks = []
    cheap_buy = {"step": 5, "seat": 0, "op": "BUY_PRODUCT", "item": "FERTILIZER", "price": 30,
                 "accepted": False, "money_before": 25, "shed_total_before": 10, "shed_capacity": 100}
    checks.append(("a buy with too little money is a cash block", refusal_reason(cheap_buy) == "cash"))
    full_shed = dict(cheap_buy, money_before=500, shed_total_before=100)
    checks.append(("a buy into a full shed is a capacity block", refusal_reason(full_shed) == "shed_capacity"))
    seed_buy = {"step": 5, "seat": 0, "op": "BUY_SEED", "item": "WHEAT", "price": 10,
                "accepted": False, "money_before": 5, "shed_total_before": 100, "shed_capacity": 100}
    checks.append(("a seed buy ignores shed occupancy", refusal_reason(seed_buy) == "cash"))
    blocked_hire = {"step": 5, "seat": 0, "op": "HIRE", "item": "HAND", "price": 3,
                    "accepted": False, "money_before": 1, "shed_total_before": 0, "shed_capacity": 0}
    checks.append(("a refused hire is a cash block", refusal_reason(blocked_hire) == "cash"))
    sold = {"step": 9, "seat": 0, "op": "SELL", "item": "WHEAT", "price": 40, "accepted": False,
            "money_before": 100, "shed_total_before": 0, "shed_capacity": 100}
    checks.append(("a sell with an empty shed is not called a cash block",
                   refusal_reason(sold) == "nothing_left_in_shed"))

    attempts = [{"step": 1, "seat": 0, "op": "BUY_PRODUCT", "item": "FERTILIZER", "price": 30,
                 "accepted": True, "money_before": 100, "shed_total_before": 0, "shed_capacity": 100},
                cheap_buy, full_shed, blocked_hire, sold,
                {"step": 1, "seat": 1, "op": "BUY_PRODUCT", "item": "WHEAT", "price": 20,
                 "accepted": False, "money_before": 5, "shed_total_before": 0, "shed_capacity": 100}]
    rows = census_seat(0, attempts)
    checks.append(("only the own seat is counted",
                   set(blocked_by_reason(0, attempts, "cash")) == {"FERTILIZER", "HAND"}
                   and set(blocked_by_reason(1, attempts, "cash")) == {"WHEAT"}))
    checks.append(("accepted and refused units are separated",
                   rows["BUY_PRODUCT"]["accepted"]["units"] == 1
                   and rows["BUY_PRODUCT"]["cash"]["units"] == 1
                   and rows["BUY_PRODUCT"]["shed_capacity"]["units"] == 1))
    checks.append(("blocked value is the quoted price of the refused unit",
                   rows["BUY_PRODUCT"]["cash"]["value"] == 30
                   and rows["BUY_PRODUCT"]["shed_capacity"]["value"] == 30))
    checks.append(("an accepted attempt contributes no blocked value",
                   rows["BUY_PRODUCT"]["accepted"]["value"] == 0))
    failed = [name for name, passed in checks if not passed]
    for name, passed in checks:
        print("%-4s %s" % ("ok" if passed else "FAIL", name))
    if failed:
        raise SystemExit("self-test failed: %s" % ", ".join(failed))
    print("%d refusal classification checks passed" % len(checks))
    return 0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--chassis", action="append", default=[],
                        help="name=absolute-path=expected-sha256, repeatable")
    parser.add_argument("--examiner", required=False, default="")
    parser.add_argument("--clusters", default="0-0")
    parser.add_argument("--seat", type=int, default=0)
    parser.add_argument("--out", default="")
    parser.add_argument("--self-test", action="store_true")
    arguments = parser.parse_args()

    if arguments.self_test:
        return self_test()

    chassis = {}
    for spec in arguments.chassis:
        name, path, expected = spec.split("=", 2)
        absolute = os.path.abspath(path)
        chassis[name] = (absolute, require_hash(absolute, expected, name))
    label, examiner_path, examiner_sha = arguments.examiner.split("=", 2)
    examiner_path = os.path.abspath(examiner_path)
    require_hash(examiner_path, examiner_sha, label)

    low, high = (int(value) for value in arguments.clusters.split("-"))
    started = time.perf_counter()
    results = {}
    for name, (path, _) in chassis.items():
        results[name] = [run_census(path, examiner_path, seed, arguments.seat)
                         for seed in range(low, high + 1)]
    elapsed = time.perf_counter() - started

    episodes = [row for rows in results.values() for row in rows]
    broken = [row for row in episodes if not row["identity_closes"]]
    non_done = [row for row in episodes if row["statuses"] != ["DONE", "DONE"]]
    summary = {
        name: {
            "clusters": len(rows),
            "mean_cash": round(sum(row["final_cash"] for row in rows) / len(rows), 1),
            "mean_cash_blocked_purchase_value": round(sum(row["cash_blocked_value"] for row in rows) / len(rows), 1),
            "mean_cash_blocked_pct_of_own_cash": round(
                sum(row["cash_blocked_value_pct_of_cash"] for row in rows) / len(rows), 3),
            "mean_capacity_blocked_value": round(sum(row["capacity_blocked_value"] for row in rows) / len(rows), 1),
            "clusters_with_any_cash_block": sum(1 for row in rows if row["cash_blocked_value"] > 0),
            "refusal_units_by_op_and_reason": {
                op: {reason: bucket["units"] for reason, bucket in reasons.items()}
                for op, reasons in _merged_refusals(rows).items()},
            "cash_blocked_items_per_game": aggregate_items(rows, "cash_blocked_by_item"),
            "capacity_blocked_items_per_game": aggregate_items(rows, "capacity_blocked_by_item"),
        } for name, rows in results.items()}
    payload = {
        "schema_version": 1, "kind": "purchase_feasibility_census", "card": CARD,
        "reuses_identity_instrument_from": ATTRIBUTION_CARD,
        "captured_at": datetime.now(timezone.utc).isoformat(),
        "source": " ".join(sys.argv), "engine_pin": "kaggle-environments==1.32.7",
        "engine_source_sha256": source_hash(os.path.join(os.path.dirname(engine.__file__),
                                                         "kaggriculture.py")),
        "examiner": {"label": label, "path": examiner_path, "source_sha256": examiner_sha},
        "chassis": {name: {"path": path, "source_sha256": sha} for name, (path, sha) in chassis.items()},
        "clusters": list(range(low, high + 1)), "protocol_seat": arguments.seat,
        "wall_seconds": elapsed, "episodes": len(episodes),
        "identity": {"episodes_that_do_not_close": len(broken), "closes": not broken,
                     "non_done": len(non_done), "examples": broken[:3]},
        "summary": summary,
        "episodes_detail": results,
    }
    print(json.dumps({"identity": {key: value for key, value in payload["identity"].items()
                                   if key != "examples"},
                      "summary": {name: {key: value for key, value in row.items()
                                         if key != "cash_blocked_items_per_game"}
                                  for name, row in summary.items()},
                      "cash_blocked_items_per_game": {name: row["cash_blocked_items_per_game"]
                                                     for name, row in summary.items()}},
                     indent=1, ensure_ascii=False))
    if arguments.out:
        os.makedirs(arguments.out, exist_ok=True)
        destination = os.path.join(arguments.out, "census.json")
        with open(destination, "w", encoding="utf-8") as handle:
            json.dump(payload, handle, ensure_ascii=False, indent=1)
        print("wrote", destination)
    if broken:
        raise SystemExit("cash identity did not close, so refusal counts here are untrustworthy")
    return 0


def _merged_refusals(rows):
    merged = {}
    for row in rows:
        for op, reasons in row["refusals"].items():
            target = merged.setdefault(op, {})
            for reason, bucket in reasons.items():
                entry = target.setdefault(reason, {"units": 0, "value": 0})
                entry["units"] += bucket["units"]
                entry["value"] += bucket["value"]
    return merged


if __name__ == "__main__":
    raise SystemExit(main())
