#!/usr/bin/env python3
"""Evaluate CARD-V46-ADVANCE-DEBT-NETTING."""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
import time
from copy import deepcopy
from pathlib import Path

from kaggle_environments import make

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools import pipe7_joint_terminal_assignment as common
from tools.isolated_file_agent import IsolatedFileAgent, ObservedAgent


PREREG = ROOT / "src/agent/experiments/prereg/v46_advance_debt_netting.json"


class ShadowAgent:
    def __init__(self, candidate, parent):
        self.candidate = candidate
        self.parent = parent
        self.actions = []
        self.parent_actions = []
        self.failure = None

    def __call__(self, observation, configuration):
        try:
            candidate_action = self.candidate(observation, configuration)
            parent_action = self.parent(observation, configuration)
        except BaseException as exc:
            self.failure = repr(exc)
            candidate_action = {"farmer": ["PASS"], "hands": [], "market": []}
            parent_action = deepcopy(candidate_action)
        self.actions.append(deepcopy(candidate_action))
        self.parent_actions.append(deepcopy(parent_action))
        return candidate_action


def load_prereg() -> dict:
    return json.loads(PREREG.read_text(encoding="utf-8"))


def resolve_opponents(prereg: dict) -> dict[str, str]:
    return {
        name: str(ROOT / spec["path"])
        for name, spec in prereg["data"]["heterogeneous_opponents"].items()
    }


def run_instrumentation(prereg: dict) -> dict:
    candidate_path = ROOT / prereg["controls"]["candidate"]["path"]
    parent_path = ROOT / prereg["controls"]["mechanism_control"]["source"]
    opponents = resolve_opponents(prereg)
    rows = []
    begun = time.perf_counter()
    for opponent_name, opponent_path in opponents.items():
        with IsolatedFileAgent(candidate_path, startup_timeout=120, action_timeout=120, reload_on_reset=True) as candidate, \
                IsolatedFileAgent(parent_path, startup_timeout=120, action_timeout=120, reload_on_reset=True) as parent, \
                IsolatedFileAgent(opponent_path, startup_timeout=120, action_timeout=120, reload_on_reset=True) as opponent:
            for seed in prereg["data"]["instrumentation_seeds"]:
                for first in (True, False):
                    candidate.reset()
                    parent.reset()
                    opponent.reset()
                    shadow = ShadowAgent(candidate, parent)
                    observed_opponent = ObservedAgent(opponent)
                    agents = [shadow, observed_opponent] if first else [observed_opponent, shadow]
                    env = make("kaggriculture", configuration={"seed": seed})
                    env.run(agents)
                    differences = [
                        index for index, (left, right) in enumerate(zip(shadow.actions, shadow.parent_actions))
                        if left != right
                    ]
                    rows.append({
                        "opponent": opponent_name,
                        "seed": seed,
                        "seat": 0 if first else 1,
                        "status": [str(value.status) for value in env.state],
                        "failure": shadow.failure or observed_opponent.failure,
                        "same_observation_action_differences": len(differences),
                        "first_difference_step": differences[0] if differences else None,
                        "candidate_telemetry": candidate.telemetry(),
                        "parent_telemetry": parent.telemetry()
                    })
    seed_diff = {}
    for row in rows:
        seed_diff[row["seed"]] = seed_diff.get(row["seed"], False) or bool(row["same_observation_action_differences"])
    summary = {
        "games": len(rows),
        "done_done": sum(row["status"] == ["DONE", "DONE"] for row in rows),
        "hard_failures": sum(bool(row["failure"]) or row["status"] != ["DONE", "DONE"] for row in rows),
        "behavior_different_seed_clusters": sum(seed_diff.values()),
        "same_observation_action_differences": sum(row["same_observation_action_differences"] for row in rows),
        "candidate_adv_errors": sum(int((row["candidate_telemetry"] or {}).get("adv_errors", 0)) for row in rows),
        "parent_adv_errors": sum(int((row["parent_telemetry"] or {}).get("adv_errors", 0)) for row in rows),
        "candidate_errors": sum(int((row["candidate_telemetry"] or {}).get("errors", 0)) for row in rows),
        "parent_errors": sum(int((row["parent_telemetry"] or {}).get("errors", 0)) for row in rows)
    }
    return {
        "schema_version": 1,
        "kind": "v46_advance_debt_netting_instrumentation",
        "captured_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "source": "python tools/v46_advance_debt_netting.py instrument",
        "seeds": prereg["data"]["instrumentation_seeds"],
        "wall_seconds": time.perf_counter() - begun,
        "summary": summary,
        "rows": rows
    }


def run_stage(prereg: dict, block: str, control: str | None = None) -> dict:
    candidate = ROOT / prereg["controls"]["candidate"]["path"]
    if control == "pipe7":
        parent = ROOT / prereg["controls"]["mandatory_pipe7_control"]["source"]
    else:
        parent = ROOT / prereg["controls"]["mechanism_control"]["source"]
    opponents = resolve_opponents(prereg)
    if block == "promotion":
        seeds = prereg["data"]["promotion_control_seeds"]
        opponents = {control or "v46": str(parent)}
    else:
        seeds = prereg["data"][f"{block}_seeds"]
    candidate_rows, candidate_elapsed = common.run_games(candidate, opponents, seeds)
    parent_rows, parent_elapsed = common.run_games(parent, opponents, seeds)
    return {
        "schema_version": 1,
        "kind": "v46_advance_debt_netting_stage",
        "captured_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "source": f"python tools/v46_advance_debt_netting.py stage --block {block}" + (f" --control {control}" if control else ""),
        "block": block,
        "control": control or "v46",
        "seeds": seeds,
        "wall_seconds": candidate_elapsed + parent_elapsed,
        "candidate_rows": candidate_rows,
        "parent_rows": parent_rows,
        "summary": common.summarize_stage(candidate_rows, parent_rows)
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("instrument")
    stage = sub.add_parser("stage")
    stage.add_argument("--block", choices=("stage_p_train", "stage_p_validation", "stage_s_holdout", "promotion"), required=True)
    stage.add_argument("--control", choices=("v46", "pipe7"), default="v46")
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    prereg = load_prereg()
    if args.command == "instrument":
        document = run_instrumentation(prereg)
    else:
        document = run_stage(prereg, args.block, args.control)
    output = ROOT / args.output
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(document["summary"], indent=2))


if __name__ == "__main__":
    main()
