#!/usr/bin/env python3
"""Build and evaluate the preregistered Pipe7 R95 ablation."""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
import time
from copy import deepcopy
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from kaggle_environments import make
from tools import pipe7_joint_terminal_assignment as common
from tools.isolated_file_agent import IsolatedFileAgent, ObservedAgent


PARENT_LINE = "        result=_r95_replenish(observation,result)"
CANDIDATE_LINE = "        result=result  # SELF-DEVELOPED PIPE7 R95 ABLATION"


def build_candidate(parent: Path, output: Path, expected_sha: str) -> dict:
    parent_bytes = common.canonical_bytes(parent)
    actual = common.sha256_bytes(parent_bytes)
    if actual != expected_sha:
        raise ValueError(f"parent SHA-256 mismatch: {actual} != {expected_sha}")
    source = parent_bytes.decode("utf-8")
    if source.count(PARENT_LINE) != 1 or CANDIDATE_LINE in source:
        raise ValueError("R95 transform identity is not unique")
    candidate = source.replace(PARENT_LINE, CANDIDATE_LINE)
    if candidate.replace(CANDIDATE_LINE, PARENT_LINE) != source:
        raise ValueError("R95 transform is not exactly reversible")
    compile(candidate, str(output), "exec")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(candidate, encoding="utf-8", newline="\n")
    return {
        "parent_sha256": actual,
        "candidate_sha256": common.file_sha256(output),
        "transform_count": 1,
        "output": str(output),
    }


def wheat_buy_units(action: dict) -> int:
    return sum(
        max(0, int(order[2]))
        for order in (action.get("market") or [])
        if len(order) >= 3 and order[:2] == ["BUY_PRODUCT", "WHEAT"]
    )


def without_wheat_buys(action: dict) -> list:
    return [
        order for order in (action.get("market") or [])
        if not (len(order) >= 2 and order[:2] == ["BUY_PRODUCT", "WHEAT"])
    ]


def first_difference_attribution(candidate_action: dict, parent_action: dict) -> dict:
    fields_equal = (
        candidate_action.get("farmer") == parent_action.get("farmer")
        and candidate_action.get("hands") == parent_action.get("hands")
    )
    non_wheat_market_equal = (
        without_wheat_buys(candidate_action) == without_wheat_buys(parent_action)
    )
    candidate_units = wheat_buy_units(candidate_action)
    parent_units = wheat_buy_units(parent_action)
    preserves_more_parent_buy = candidate_units > parent_units
    return {
        "fields_equal": fields_equal,
        "non_wheat_market_equal": non_wheat_market_equal,
        "candidate_wheat_buy_units": candidate_units,
        "parent_wheat_buy_units": parent_units,
        "preserved_wheat_buy_units": candidate_units - parent_units,
        "valid": fields_equal and non_wheat_market_equal and preserves_more_parent_buy,
    }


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


def run_instrumentation(candidate_path: Path, parent_path: Path,
                        opponents: dict[str, str], seeds: list[int]) -> tuple[list[dict], float]:
    rows = []
    begun = time.perf_counter()
    for opponent_name, opponent_path in opponents.items():
        with IsolatedFileAgent(candidate_path, startup_timeout=120, action_timeout=120,
                               reload_on_reset=True) as candidate, \
                IsolatedFileAgent(parent_path, startup_timeout=120, action_timeout=120,
                                  reload_on_reset=True) as parent, \
                IsolatedFileAgent(opponent_path, startup_timeout=120, action_timeout=120,
                                  reload_on_reset=True) as opponent:
            for seed in seeds:
                for first in (True, False):
                    candidate.reset(); parent.reset(); opponent.reset()
                    shadow = ShadowAgent(candidate, parent)
                    observed_opponent = ObservedAgent(opponent)
                    agents = [shadow, observed_opponent] if first else [observed_opponent, shadow]
                    env = make("kaggriculture", configuration={"seed": seed})
                    env.run(agents)
                    differences = [
                        index for index, (left, right) in enumerate(
                            zip(shadow.actions, shadow.parent_actions)
                        ) if left != right
                    ]
                    first_check = None
                    if differences:
                        step = differences[0]
                        first_check = {
                            "step": step,
                            **first_difference_attribution(
                                shadow.actions[step], shadow.parent_actions[step]
                            ),
                        }
                    telemetry = candidate.telemetry()
                    parent_telemetry = parent.telemetry()
                    rows.append({
                        "opponent": opponent_name,
                        "seed": seed,
                        "seat": 0 if first else 1,
                        "status": [str(value.status) for value in env.state],
                        "failure": shadow.failure or observed_opponent.failure,
                        "same_protocol_action_differences": len(differences),
                        "first_difference": first_check,
                        "candidate_telemetry": telemetry,
                        "shadow_parent_telemetry": parent_telemetry,
                    })
    return rows, time.perf_counter() - begun


def summarize_instrumentation(rows: list[dict]) -> dict:
    difference_seeds = {}
    for row in rows:
        seed = row["seed"]
        difference_seeds[seed] = difference_seeds.get(seed, False) or bool(
            row["same_protocol_action_differences"]
        )
    checks = [row["first_difference"] for row in rows if row["first_difference"]]
    parent_telemetry = [row.get("shadow_parent_telemetry") or {} for row in rows]
    return {
        "games": len(rows),
        "done_done": sum(row["status"] == ["DONE", "DONE"] for row in rows),
        "hard_failures": sum(
            bool(row["failure"]) or row["status"] != ["DONE", "DONE"] for row in rows
        ),
        "same_protocol_action_differences": sum(
            row["same_protocol_action_differences"] for row in rows
        ),
        "behavior_different_seed_clusters": sum(difference_seeds.values()),
        "first_difference_checks": len(checks),
        "attribution_failures": sum(not check["valid"] for check in checks),
        "preserved_wheat_buy_units_at_first_difference": sum(
            check["preserved_wheat_buy_units"] for check in checks
        ),
        "shadow_parent_replenishment_trim_turns": sum(
            int(row.get("replenishment_trim_turns", 0)) for row in parent_telemetry
        ),
        "shadow_parent_replenishment_trim_units": sum(
            int(row.get("replenishment_trim_units", 0)) for row in parent_telemetry
        ),
        "candidate_errors": sum(
            int((row.get("candidate_telemetry") or {}).get("errors", 0)) for row in rows
        ),
    }


def verify_candidate(candidate: Path, parent_sha: str) -> None:
    source = common.canonical_bytes(candidate).decode("utf-8")
    if source.count(CANDIDATE_LINE) != 1 or PARENT_LINE in source:
        raise SystemExit("candidate R95 transform identity mismatch")
    reconstructed = source.replace(CANDIDATE_LINE, PARENT_LINE).encode("utf-8")
    if common.sha256_bytes(reconstructed) != parent_sha:
        raise SystemExit("candidate parent reconstruction mismatch")


def main() -> None:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)
    build = sub.add_parser("build")
    build.add_argument("--prereg", default="src/agent/experiments/prereg/pipe7_r95_ablation.json")
    build.add_argument("--output", required=True)
    instrument = sub.add_parser("instrument")
    instrument.add_argument("--prereg", default="src/agent/experiments/prereg/pipe7_r95_ablation.json")
    instrument.add_argument("--candidate", required=True)
    instrument.add_argument("--output", default="src/agent/experiments/results/pipe7_r95_ablation/instrumentation.json")
    stage = sub.add_parser("stage")
    stage.add_argument("--prereg", default="src/agent/experiments/prereg/pipe7_r95_ablation.json")
    stage.add_argument("--candidate", required=True)
    stage.add_argument("--block", choices=("stage_p_train", "stage_p_validation", "stage_s_holdout"), required=True)
    stage.add_argument("--output", required=True)
    args = parser.parse_args()

    prereg = json.loads((ROOT / args.prereg).read_text(encoding="utf-8"))
    parent = prereg["controls"]["mechanism_control"]
    parent_path = ROOT / parent["source"]
    if args.command == "build":
        print(json.dumps(build_candidate(
            parent_path, ROOT / args.output, parent["source_sha256"]
        ), indent=2))
        return

    candidate = ROOT / args.candidate
    verify_candidate(candidate, parent["source_sha256"])
    opponents = common.resolve_opponents(prereg)
    if args.command == "instrument":
        seeds = prereg["data"]["instrumentation_seeds"]
        rows, elapsed = run_instrumentation(candidate, parent_path, opponents, seeds)
        summary = summarize_instrumentation(rows)
        document = {
            "schema_version": 1,
            "kind": "pipe7_r95_ablation_instrumentation",
            "captured_at": dt.datetime.now(dt.timezone.utc).isoformat(),
            "source": f"python tools/pipe7_r95_ablation.py instrument --candidate <sha256:{common.file_sha256(candidate)}>",
            "candidate_sha256": common.file_sha256(candidate),
            "parent_sha256": parent["source_sha256"],
            "seeds": seeds,
            "opponents": prereg["data"]["heterogeneous_opponents"],
            "wall_seconds": elapsed,
            "summary": summary,
            "rows": rows,
        }
    else:
        seeds = prereg["data"][f"{args.block}_seeds"]
        candidate_rows, candidate_elapsed = common.run_games(candidate, opponents, seeds)
        parent_rows, parent_elapsed = common.run_games(parent_path, opponents, seeds)
        summary = common.summarize_stage(candidate_rows, parent_rows)
        document = {
            "schema_version": 1,
            "kind": "pipe7_r95_ablation_stage",
            "captured_at": dt.datetime.now(dt.timezone.utc).isoformat(),
            "source": f"python tools/pipe7_r95_ablation.py stage --candidate <sha256:{common.file_sha256(candidate)}> --block {args.block}",
            "block": args.block,
            "candidate_sha256": common.file_sha256(candidate),
            "parent_sha256": parent["source_sha256"],
            "seeds": seeds,
            "opponents": prereg["data"]["heterogeneous_opponents"],
            "wall_seconds": candidate_elapsed + parent_elapsed,
            "candidate_rows": candidate_rows,
            "parent_rows": parent_rows,
            "summary": summary,
        }
    output = ROOT / args.output
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
