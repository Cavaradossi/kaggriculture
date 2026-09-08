#!/usr/bin/env python3
"""Isolated factor screen for the staged E5 joint option."""
import argparse
import json
import os
import statistics
import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PYTHON = os.path.join(ROOT, ".venv", "bin", "python")
GAME = os.path.join(ROOT, "tools", "_land_joint_game.py")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", default="0,1,2")
    parser.add_argument(
        "--variants", default=(
            "cap1,cap1_spatial,terminal2,terminal4,terminal6,top_animals,top_land,top_joint,top_joint_spatial,cadence,crew,cohort,spatial,crew_spatial,"
            "cohort_spatial,crew_cohort,joint"
        )
    )
    parser.add_argument("--out-json")
    args = parser.parse_args()
    seeds = [int(value) for value in args.seeds.split(",") if value]
    variants = [value for value in args.variants.split(",") if value]
    rows = []
    child_env = dict(os.environ)
    # Several routing candidates are built from sets. A fresh interpreter gets
    # a random hash seed by default, which used to make identical game seeds
    # differ across variants and falsely look like strategy lift/regression.
    child_env["PYTHONHASHSEED"] = "0"
    for variant in variants:
        for seed in seeds:
            proc = subprocess.run(
                [PYTHON, GAME, "--seed", str(seed), "--variant", variant],
                cwd=ROOT, capture_output=True, text=True, check=True,
                env=child_env,
            )
            rows.append(json.loads(proc.stdout.strip().splitlines()[-1]))

    summary = {}
    for variant in variants:
        selected = [row for row in rows if row["variant"] == variant]
        summary[variant] = {
            key: statistics.fmean(row[key] for row in selected)
            for key in ("reward", "quadrants", "peak_plants", "peak_animals", "work_share",
                        "move_share", "idle_share", "terminal_crop_yield",
                        "final_shed_units", "final_backpack_units")
        }
        summary[variant]["min_reward"] = min(row["reward"] for row in selected)
    baseline = summary.get("cap1", {}).get("reward", 0)
    for variant in variants:
        summary[variant]["delta_reward_vs_cap1"] = (
            summary[variant]["reward"] - baseline
        )
    result = {"seeds": seeds, "variants": variants,
              "rows": rows, "summary": summary}
    print(json.dumps(result, indent=2))
    if args.out_json:
        os.makedirs(os.path.dirname(os.path.abspath(args.out_json)), exist_ok=True)
        with open(args.out_json, "w", encoding="utf-8") as handle:
            json.dump(result, handle, indent=2)


if __name__ == "__main__":
    main()
