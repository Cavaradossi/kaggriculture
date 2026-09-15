"""Compare two isolated candidates on late action paths in closed-loop games."""
from __future__ import annotations

import argparse
import copy
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from kaggle_environments import make  # noqa: E402

from tools.isolated_file_agent import IsolatedFileAgent  # noqa: E402


def compare_paths(
    candidate_path: Path,
    control_path: Path,
    opponent_path: Path,
    seed: int,
    candidate_first: bool,
) -> dict:
    """Run each arm against the same opponent and compare late own actions."""
    def run_arm(arm_path: Path):
        with IsolatedFileAgent(str(arm_path)) as arm, IsolatedFileAgent(
            str(opponent_path)
        ) as opponent:
            arm.reset()
            opponent.reset()
            arm_actions = []
            opponent_actions = []

            def call_arm(observation, configuration):
                action = arm(observation, configuration)
                arm_actions.append(copy.deepcopy(action))
                return action

            def call_opponent(observation, configuration):
                action = opponent(observation, configuration)
                opponent_actions.append(copy.deepcopy(action))
                return action

            agents = (
                [call_arm, call_opponent]
                if candidate_first
                else [call_opponent, call_arm]
            )
            env = make("kaggriculture", configuration={"seed": seed})
            env.run(agents)
            own_index = 0 if candidate_first else 1
            other_index = 1 - own_index
            return {
                "actions": arm_actions,
                "opponent_actions": opponent_actions,
                "reward": float(env.state[own_index].reward or 0.0),
                "opponent_reward": float(env.state[other_index].reward or 0.0),
                "status": env.state[own_index].status,
            }

    candidate = run_arm(candidate_path)
    control = run_arm(control_path)
    count = min(len(candidate["actions"]), len(control["actions"]))
    changed_steps, late_steps = summarize_action_changes(
        candidate["actions"],
        control["actions"],
    )
    return {
        "seed": seed,
        "candidate_first": candidate_first,
        "candidate_path": str(candidate_path),
        "control_path": str(control_path),
        "candidate_reward": candidate["reward"],
        "control_reward": control["reward"],
        "candidate_status": candidate["status"],
        "control_status": control["status"],
        "candidate_steps": len(candidate["actions"]),
        "control_steps": len(control["actions"]),
        "changed_steps": changed_steps,
        "late_changed_steps": late_steps,
        "late_changed": bool(late_steps),
        "late_change_count": len(late_steps),
    }


def summarize_action_changes(
    candidate_actions: list,
    control_actions: list,
    late_start_step: int = 18 * 24,
) -> tuple[list[int], list[int]]:
    count = min(len(candidate_actions), len(control_actions))
    changed_steps = [
        step
        for step in range(count)
        if candidate_actions[step] != control_actions[step]
    ]
    late_steps = [step for step in changed_steps if step >= late_start_step]
    return changed_steps, late_steps


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate", type=Path, required=True)
    parser.add_argument("--control", type=Path, required=True)
    parser.add_argument("--opponent", type=Path, required=True)
    parser.add_argument("--seeds", required=True)
    parser.add_argument("--out-json", type=Path, required=True)
    args = parser.parse_args()

    rows = []
    for seed_text in args.seeds.split(","):
        seed = int(seed_text)
        for candidate_first in (True, False):
            rows.append(
                compare_paths(
                    args.candidate,
                    args.control,
                    args.opponent,
                    seed,
                    candidate_first,
                )
            )
    result = {
        "schema": "late_action_path_comparison_v1",
        "candidate": str(args.candidate),
        "control": str(args.control),
        "opponent": str(args.opponent),
        "seeds": [int(item) for item in args.seeds.split(",")],
        "rows": rows,
        "changed_games": sum(row["late_changed"] for row in rows),
        "late_change_count": sum(row["late_change_count"] for row in rows),
        "crashes": sum(
            row["candidate_status"] != "DONE" or row["control_status"] != "DONE"
            for row in rows
        ),
    }
    args.out_json.parent.mkdir(parents=True, exist_ok=True)
    args.out_json.write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(json.dumps({
        "changed_games": result["changed_games"],
        "late_change_count": result["late_change_count"],
        "crashes": result["crashes"],
    }, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
