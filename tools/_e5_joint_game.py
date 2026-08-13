#!/usr/bin/env python3
"""Run one isolated E5-OPTION-002 factor cell and print one JSON row."""
import argparse
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from kaggle_environments import make  # noqa: E402
from src.agent import strategy  # noqa: E402
from src.agent.constants import CROPS  # noqa: E402
from src.agent.contracts import RunMode, set_run_mode  # noqa: E402
from src.agent.policy import agent, reset_sessions  # noqa: E402
from tools.labour_audit import audit_steps  # noqa: E402


VARIANTS = {
    "cap1": None,
    "cap1_spatial": "cap1_spatial",
    "terminal2": "terminal2",
    "terminal4": "terminal4",
    "terminal6": "terminal6",
    "cadence": {
        "expansion_hands": 10, "strawberry_pre_cap": 18,
        "strawberry_open_cap": 18, "strawberry_full_cap": 18,
        "spatial_cluster": False,
    },
    "crew": {
        "expansion_hands": 12, "strawberry_pre_cap": 18,
        "strawberry_open_cap": 18, "strawberry_full_cap": 18,
        "spatial_cluster": False,
    },
    "cohort": {
        "expansion_hands": 10, "strawberry_pre_cap": 6,
        "strawberry_open_cap": 12, "strawberry_full_cap": 18,
        "spatial_cluster": False,
    },
    "spatial": {
        "expansion_hands": 10, "strawberry_pre_cap": 18,
        "strawberry_open_cap": 18, "strawberry_full_cap": 18,
        "spatial_cluster": True,
    },
    "crew_spatial": {
        "expansion_hands": 12, "strawberry_pre_cap": 18,
        "strawberry_open_cap": 18, "strawberry_full_cap": 18,
        "spatial_cluster": True,
    },
    "cohort_spatial": {
        "expansion_hands": 10, "strawberry_pre_cap": 6,
        "strawberry_open_cap": 12, "strawberry_full_cap": 18,
        "spatial_cluster": True,
    },
    "crew_cohort": {
        "expansion_hands": 12, "strawberry_pre_cap": 6,
        "strawberry_open_cap": 12, "strawberry_full_cap": 18,
        "spatial_cluster": False,
    },
    "joint": {
        "expansion_hands": 12, "strawberry_pre_cap": 6,
        "strawberry_open_cap": 12, "strawberry_full_cap": 18,
        "spatial_cluster": True,
    },
}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--variant", choices=VARIANTS, required=True)
    args = parser.parse_args()

    set_run_mode(RunMode.SIM_EVAL)
    reset_sessions()
    params = VARIANTS[args.variant]
    cap1_spatial = params == "cap1_spatial"
    terminal = params in ("terminal2", "terminal4", "terminal6")
    staged_params = None if (cap1_spatial or terminal) else params
    layers = {"staged_cap2": staged_params is not None,
              "spatial_cluster": cap1_spatial,
              "terminal_crew": terminal}
    overrides = ({"staged_cap2": staged_params} if staged_params is not None else {})
    if terminal:
        overrides["terminal_crew"] = {"hands": int(params[-1])}
    with strategy.temporary_overrides(layers=layers, params_by_layer=overrides):
        env = make("kaggriculture", configuration={"seed": args.seed})
        env.run([agent, "pass"])

    steps = [[dict(seat) for seat in step] for step in env.steps]
    totals = audit_steps(steps, 0)
    slots = totals.get("slots", 0) or 1
    max_quadrants = 0
    peak_plants = 0
    for step in steps:
        obs = (step[0].get("observation") or {})
        farms = obs.get("farms") or []
        farm = farms[0] if farms else {}
        max_quadrants = max(max_quadrants,
                            len(farm.get("unlocked_quadrants") or []))
        plants = sum(
            1 for row in (farm.get("tiles") or []) for tile in row
            if isinstance(tile, dict) and tile.get("kind") == "PLANT"
        )
        peak_plants = max(peak_plants, plants)
    final_obs = (steps[-1][0].get("observation") or {}) if steps else {}
    final_farms = final_obs.get("farms") or []
    final_farm = final_farms[0] if final_farms else {}
    final_day = int(final_obs.get("day", 29))
    terminal_crop_yield = 0
    for row in (final_farm.get("tiles") or []):
        for tile in row:
            if not isinstance(tile, dict) or tile.get("kind") != "PLANT":
                continue
            spec = CROPS.get(tile.get("crop"))
            age = final_day - int(tile.get("planted_day", final_day))
            if spec and age >= int(spec.get("first_yield_day", 0)):
                terminal_crop_yield += max(0, int(tile.get("yield_units", 0)))
    final_shed_units = sum(
        max(0, int(value)) for value in (final_farm.get("shed") or {}).values()
    )
    final_backpack_units = sum(
        max(0, int(value))
        for unit in (final_farm.get("units") or [])
        for value in (unit.get("backpack") or {}).values()
    )
    print(json.dumps({
        "seed": args.seed, "variant": args.variant,
        "reward": env.state[0].reward, "quadrants": max_quadrants,
        "peak_plants": peak_plants,
        "work_share": totals.get("work", 0) / slots,
        "move_share": totals.get("move", 0) / slots,
        "idle_share": totals.get("idle", 0) / slots,
        "terminal_crop_yield": terminal_crop_yield,
        "final_shed_units": final_shed_units,
        "final_backpack_units": final_backpack_units,
    }))


if __name__ == "__main__":
    main()
