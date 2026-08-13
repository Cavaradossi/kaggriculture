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
from src.agent.contracts import RunMode, set_run_mode  # noqa: E402
from src.agent.policy import agent, reset_sessions  # noqa: E402
from tools.labour_audit import audit_steps  # noqa: E402


VARIANTS = {
    "cap1": None,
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
    layers = {"staged_cap2": params is not None}
    overrides = ({"staged_cap2": params} if params is not None else {})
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
    print(json.dumps({
        "seed": args.seed, "variant": args.variant,
        "reward": env.state[0].reward, "quadrants": max_quadrants,
        "peak_plants": peak_plants,
        "work_share": totals.get("work", 0) / slots,
        "move_share": totals.get("move", 0) / slots,
        "idle_share": totals.get("idle", 0) / slots,
    }))


if __name__ == "__main__":
    main()
