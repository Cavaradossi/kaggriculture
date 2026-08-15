#!/usr/bin/env python3
"""Offline day-boundary option compiler.

This module deliberately consumes a small normalized snapshot instead of live
agent state. It is a P2 measurement/labeling tool: emitted options are
feasibility-checked and serializable, but no option is wired into production.
"""
from __future__ import annotations

import argparse
import json
import os
from copy import deepcopy


SCHEMA_VERSION = 1
SEASON_DAYS = 30
LAND_PRICES = (1000, 2000, 4000)
SHED_CAPACITY = 100
WORKING_RESERVE = 80


def _int(snapshot, key, default=0):
    try:
        return max(0, int(snapshot.get(key, default)))
    except (TypeError, ValueError):
        return default


def normalize_snapshot(raw):
    if not isinstance(raw, dict):
        raise ValueError("snapshot must be an object")
    crops = raw.get("crop_units") if isinstance(raw.get("crop_units"), dict) else {}
    mature = (
        raw.get("mature_reachable_24")
        if isinstance(raw.get("mature_reachable_24"), dict)
        else {}
    )
    forecast = (
        raw.get("forecast_sell_24")
        if isinstance(raw.get("forecast_sell_24"), dict)
        else {}
    )
    result = {
        "day": min(SEASON_DAYS - 1, _int(raw, "day")),
        "cash": float(raw.get("cash", 0) or 0),
        "paid_land": min(3, _int(raw, "paid_land")),
        "crew": _int(raw, "crew"),
        "herd": _int(raw, "herd"),
        "crop_units": {
            str(k): _int({"value": v}, "value") for k, v in crops.items()
        },
        "mature_reachable_24": {
            str(k): _int({"value": v}, "value") for k, v in mature.items()
        },
        "shed_used": min(SHED_CAPACITY, _int(raw, "shed_used")),
        "forecast_sell_24": {
            str(k): _int({"value": v}, "value") for k, v in forecast.items()
        },
    }
    if result["cash"] < 0:
        raise ValueError("cash must be non-negative")
    return result


def _land_price(paid_land):
    if paid_land >= len(LAND_PRICES):
        return None
    return LAND_PRICES[paid_land]


def _total(mapping):
    return sum(max(0, int(value)) for value in mapping.values())


def _option(name, snapshot, *, feasible, reason, target, reserve, tasks,
            termination, fallback):
    return {
        "name": name,
        "feasible": bool(feasible),
        "reason": reason,
        "precondition": {
            "day": snapshot["day"],
            "cash": snapshot["cash"],
            "paid_land": snapshot["paid_land"],
            "crew": snapshot["crew"],
            "herd": snapshot["herd"],
        },
        "target": target,
        "reserve": reserve,
        "task_bundle": tasks,
        "termination": termination,
        "fallback": fallback,
        "provenance": {
            "source": "synthetic-normalized-day-boundary",
            "schema_version": SCHEMA_VERSION,
        },
    }


def compile_options(raw_snapshot):
    snapshot = normalize_snapshot(raw_snapshot)
    cash = snapshot["cash"]
    land_price = _land_price(snapshot["paid_land"])
    mature = _total(snapshot["mature_reachable_24"])
    forecast = _total(snapshot["forecast_sell_24"])
    free_shed = SHED_CAPACITY - snapshot["shed_used"]
    options = []

    options.append(_option(
        "maintain", snapshot, feasible=True,
        reason="baseline option is always available",
        target={"paid_land": snapshot["paid_land"],
                "crop_units": dict(snapshot["crop_units"])},
        reserve={"cash": WORKING_RESERVE, "shed": free_shed},
        tasks=["maintenance", "water", "feed"],
        termination="day_boundary_complete",
        fallback="maintain",
    ))

    can_expand = (
        land_price is not None
        and cash >= land_price + WORKING_RESERVE
        and snapshot["day"] >= 5
        and snapshot["day"] <= 18
        and snapshot["crew"] >= 2
    )
    options.append(_option(
        "expand_land", snapshot, feasible=can_expand,
        reason="cash, day, crew, and land ceiling preconditions",
        target={"paid_land": snapshot["paid_land"] + (1 if can_expand else 0),
                "land_price": land_price or 0},
        reserve={"cash": WORKING_RESERVE, "shed": free_shed},
        tasks=["reserve_cash", "buy_land", "seed_rebalance", "maintenance"],
        termination="target_land_bought_or_fallback",
        fallback="maintain",
    ))

    production_capacity = max(0, 60 - _total(snapshot["crop_units"]))
    can_produce = (
        snapshot["day"] <= 24
        and snapshot["crew"] >= 1
        and free_shed > 0
        and production_capacity > 0
    )
    options.append(_option(
        "production_push", snapshot, feasible=can_produce,
        reason="remaining board capacity and shed headroom",
        target={"additional_crop_units": min(12, production_capacity),
                "forecast_sell_24": forecast},
        reserve={"cash": max(WORKING_RESERVE, 40 * snapshot["crew"]),
                 "shed": free_shed},
        tasks=["plant", "water", "harvest", "shed"],
        termination="target_crop_units_or_day24",
        fallback="maintain",
    ))

    can_liquidate = (
        snapshot["day"] >= 27
        and mature > 0
        and mature <= free_shed
    )
    options.append(_option(
        "liquidate", snapshot, feasible=can_liquidate,
        reason="mature reachable inventory fits remaining shed capacity",
        target={"sellable_units": mature,
                "forecast_sell_24": forecast},
        reserve={"cash": 0, "shed": free_shed - mature},
        tasks=["harvest", "drop", "sell"],
        termination="mature_reachable_cleared",
        fallback="maintain",
    ))
    return {
        "schema_version": SCHEMA_VERSION,
        "snapshot": snapshot,
        "options": options,
    }


def apply_option(raw_snapshot, option):
    snapshot = normalize_snapshot(raw_snapshot)
    if not isinstance(option, dict) or not option.get("feasible"):
        return snapshot
    name = option.get("name")
    next_state = deepcopy(snapshot)
    if name == "expand_land":
        price = _land_price(snapshot["paid_land"])
        if price is None or snapshot["cash"] < price + WORKING_RESERVE:
            raise ValueError("infeasible land transition")
        next_state["cash"] -= price
        next_state["paid_land"] += 1
    elif name == "production_push":
        amount = min(12, max(0, 60 - _total(snapshot["crop_units"])))
        if amount > SHED_CAPACITY - snapshot["shed_used"]:
            raise ValueError("infeasible production transition")
        next_state["crop_units"]["MELON"] = (
            next_state["crop_units"].get("MELON", 0) + amount
        )
    elif name == "liquidate":
        amount = _total(snapshot["mature_reachable_24"])
        if amount > SHED_CAPACITY - snapshot["shed_used"]:
            raise ValueError("infeasible liquidation transition")
        next_state["shed_used"] += amount
    elif name != "maintain":
        raise ValueError("unknown option")
    if next_state["cash"] < 0 or next_state["paid_land"] > 3:
        raise ValueError("invalid transition state")
    if next_state["shed_used"] > SHED_CAPACITY:
        raise ValueError("shed capacity exceeded")
    return next_state


def compile_file(input_path, output_path):
    with open(input_path, encoding="utf-8") as handle:
        raw = json.load(handle)
    scenarios = raw.get("scenarios") if isinstance(raw, dict) else None
    if not isinstance(scenarios, list):
        raise ValueError("input must contain scenarios")
    reports = []
    for index, scenario in enumerate(scenarios):
        compiled = compile_options(scenario)
        feasible = [item for item in compiled["options"] if item["feasible"]]
        transitions = [
            {"option": item["name"], "state": apply_option(scenario, item)}
            for item in feasible
        ]
        reports.append({
            "scenario": index,
            "compiled": compiled,
            "transitions": transitions,
        })
    result = {
        "id": "day-option-compiler-001",
        "schema_version": SCHEMA_VERSION,
        "status": "FOUNDATION_PASS",
        "scenarios": reports,
    }
    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as handle:
        json.dump(result, handle, indent=2, sort_keys=True)
        handle.write("\n")
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--out-json", required=True)
    args = parser.parse_args()
    result = compile_file(args.input, args.out_json)
    print("day_option_compiler scenarios=%d status=%s output=%s" % (
        len(result["scenarios"]), result["status"], args.out_json,
    ))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
