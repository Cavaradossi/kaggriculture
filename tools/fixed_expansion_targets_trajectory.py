#!/usr/bin/env python3
"""Train-only trajectory replay for option-consumer attribution.

Runs the already-used train seeds against scripted opponents and records daily
resource trajectories for candidate and production control. It is deliberately
not a promotion gate and must not be pointed at validation/holdout splits.
"""
from __future__ import annotations

import argparse
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from kaggle_environments import make  # noqa: E402
from src.agent.policy import agent as base_agent  # noqa: E402
from src.agent import strategy as _strategy  # noqa: E402
from src.agent.contracts import RunMode, set_run_mode  # noqa: E402
from src.agent.planner_day import decide  # noqa: E402
from src.agent.policy import reset_sessions  # noqa: E402
from src.agent.state_parser import GameState  # noqa: E402
from tools.scripted_opponents import make_scripted_opponent  # noqa: E402


PRODUCTS = ("WHEAT", "STRAWBERRY", "MELON", "MILK", "WOOL", "FERTILIZER")
CROPS = ("WHEAT", "CARROT", "TOMATO", "STRAWBERRY", "MELON")


def _load_spec(path):
    with open(path, encoding="utf-8") as handle:
        spec = json.load(handle)
    if not isinstance(spec, dict):
        raise ValueError("spec must be a JSON object")
    return spec


def _candidate(spec):
    def agent(observation, configuration):
        with _strategy.temporary_overrides(
            routing=spec.get("routing"),
            layers=spec.get("layers"),
            params_by_layer=spec.get("params_by_layer"),
        ):
            return base_agent(observation, configuration)

    return agent


def _tile_counts(farm):
    crops = {crop: 0 for crop in CROPS}
    animals = {}
    for row in farm.get("tiles", []) or []:
        if not isinstance(row, list):
            continue
        for tile in row:
            if not isinstance(tile, dict):
                continue
            if tile.get("kind") == "PLANT" and tile.get("crop") in crops:
                crops[tile.get("crop")] += 1
            animal = tile.get("animal")
            if animal:
                animals[animal] = animals.get(animal, 0) + 1
    return crops, animals


def _market_action_counts(action):
    counts = {}
    market = action.get("market") if isinstance(action, dict) else []
    if not isinstance(market, list):
        return counts
    for item in market:
        if not isinstance(item, list) or not item:
            continue
        key = str(item[0])
        if len(item) > 1:
            key += ":" + str(item[1])
        qty = 1
        if len(item) > 2:
            try:
                qty = max(1, int(item[2]))
            except (TypeError, ValueError):
                qty = 1
        counts[key] = counts.get(key, 0) + qty
    return counts


def _plan_telemetry(obs, spec, enabled):
    state = GameState(dict(obs))
    if not state.parse_valid:
        return {"parse_valid": False}
    layers = spec.get("layers") if enabled else {"fixed_expansion_targets": False}
    params = spec.get("params_by_layer") if enabled else None
    with _strategy.temporary_overrides(layers=layers, params_by_layer=params):
        plan = decide(state)
    option_state = plan.get("fixed_expansion_targets_state")
    return {
        "parse_valid": True,
        "fixed_expansion_targets": bool(plan.get("fixed_expansion_targets")),
        "option_triggered": bool(
            option_state and option_state.get("triggered")
        ),
        "option_state": option_state,
        "buy_land_target": plan.get("buy_land_target"),
        "hire_count": plan.get("hire_count"),
        "plant_caps": plan.get("plant_caps"),
    }


def _daily_rows(env, seat, spec, enabled):
    rows = []
    seen = set()
    for step in env.steps:
        if not isinstance(step, list) or seat >= len(step):
            continue
        record = step[seat]
        obs = record.get("observation") if isinstance(record, dict) else None
        if not isinstance(obs, dict):
            continue
        day = int(obs.get("day", 0) or 0)
        hour = int(obs.get("hour", 0) or 0)
        if hour != 0 or day in seen:
            continue
        seen.add(day)
        farm = obs["farms"][seat]
        private = obs.get("private", {})
        shed = private.get("shed") if isinstance(private.get("shed"), dict) else {}
        market = obs.get("market", {})
        prices = market.get("prices") if isinstance(market.get("prices"), dict) else {}
        crop_counts, animals = _tile_counts(farm)
        rows.append({
            "day": day,
            "cash": farm.get("money"),
            "paid_land": max(0, len(farm.get("unlocked_quadrants", []) or []) - 1),
            "actors": 1 + len(farm.get("hands", []) or []),
            "crops": crop_counts,
            "animals": animals,
            "shed": {product: int(shed.get(product, 0) or 0) for product in PRODUCTS},
            "prices": {product: prices.get(product) for product in PRODUCTS},
            "plan": _plan_telemetry(obs, spec, enabled),
        })
    return rows


def run_one(opponent_name, seed, candidate_first, spec, enabled):
    set_run_mode(RunMode.LOCAL_DEV)
    reset_sessions()
    _strategy.reset_cache()
    opponent = make_scripted_opponent(opponent_name)
    candidate = _candidate(spec) if enabled else base_agent
    agents = [candidate, opponent] if candidate_first else [opponent, candidate]
    env = make("kaggriculture", configuration={"seed": seed})
    env.run(agents)
    own = 0 if candidate_first else 1
    other = 1 - own
    final_reward = float(env.state[own].reward or 0.0)
    opponent_reward = float(env.state[other].reward or 0.0)
    return {
        "opponent": opponent_name,
        "seed": int(seed),
        "candidate_first": bool(candidate_first),
        "variant": "candidate" if enabled else "control",
        "reward": final_reward,
        "opponent_reward": opponent_reward,
        "margin": final_reward - opponent_reward,
        "status": env.state[own].status,
        "daily": _daily_rows(env, own, spec, enabled),
    }


def build_report(spec, cases):
    rows = []
    for opponent, seed in cases:
        for candidate_first in (True, False):
            rows.append(run_one(opponent, seed, candidate_first, spec, False))
            rows.append(run_one(opponent, seed, candidate_first, spec, True))
    pairs = {}
    for row in rows:
        key = (row["opponent"], row["seed"], row["candidate_first"])
        pairs.setdefault(key, {})[row["variant"]] = row
    comparisons = []
    for key in sorted(pairs):
        pair = pairs[key]
        control = pair["control"]
        candidate = pair["candidate"]
        comparisons.append({
            "opponent": key[0],
            "seed": key[1],
            "candidate_first": key[2],
            "reward_delta": candidate["reward"] - control["reward"],
            "margin_delta": candidate["margin"] - control["margin"],
            "candidate_trigger_days": [
                day["day"] for day in candidate["daily"]
                if day["plan"].get("option_triggered")
            ],
            "control_reward": control["reward"],
            "candidate_reward": candidate["reward"],
        })
    return {
        "id": "option-consumer-001-trajectory",
        "scope": "train-only rerun of tail attribution cases; validation and holdout unread",
        "cases": [
            {"opponent": opponent, "seed": seed} for opponent, seed in cases
        ],
        "rows": rows,
        "comparisons": comparisons,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--spec", required=True)
    parser.add_argument("--case", action="append", required=True,
                        help="opponent:seed; may be repeated")
    parser.add_argument("--out-json", required=True)
    args = parser.parse_args()
    spec = _load_spec(args.spec)
    cases = []
    for raw in args.case:
        opponent, seed = raw.split(":", 1)
        cases.append((opponent, int(seed)))
    report = build_report(spec, cases)
    os.makedirs(os.path.dirname(os.path.abspath(args.out_json)), exist_ok=True)
    with open(args.out_json, "w", encoding="utf-8") as handle:
        json.dump(report, handle, indent=2, sort_keys=True)
        handle.write("\n")
    print("option_trajectory cases=%d games=%d output=%s" % (
        len(cases), len(report["rows"]), args.out_json,
    ))


if __name__ == "__main__":
    main()
