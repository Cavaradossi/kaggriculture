#!/usr/bin/env python3
"""Build and evaluate the preregistered Pipe7 race-mirror candidate."""
from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import sys
import time
from copy import deepcopy
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from kaggle_environments import make  # noqa: E402
from tools import pipe7_joint_terminal_assignment as common  # noqa: E402
from tools.isolated_file_agent import IsolatedFileAgent, ObservedAgent  # noqa: E402


MARKER = "# SELF-DEVELOPED PIPE7 RACE MIRROR"


def build_candidate(parent: Path, output: Path, expected_sha: str) -> dict:
    parent_bytes = common.canonical_bytes(parent)
    actual = common.sha256_bytes(parent_bytes)
    if actual != expected_sha:
        raise ValueError(f"parent SHA-256 mismatch: {actual} != {expected_sha}")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(parent_bytes + b"\n" + _SUFFIX.lstrip().encode("utf-8"))
    source = output.read_text(encoding="utf-8")
    compile(source, str(output), "exec")
    return {
        "parent_sha256": actual,
        "candidate_sha256": common.file_sha256(output),
        "output": str(output),
    }


def verify_candidate(candidate: Path, parent_sha: str) -> None:
    source = candidate.read_text(encoding="utf-8")
    marker = source.find(MARKER)
    if marker < 0:
        raise SystemExit("candidate marker missing")
    prefix = (source[:marker].rstrip("\n") + "\n").encode()
    if common.sha256_bytes(prefix) != parent_sha:
        raise SystemExit("candidate parent identity mismatch")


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
                    candidate.reset()
                    parent.reset()
                    opponent.reset()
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
                    rows.append({
                        "opponent": opponent_name,
                        "seed": seed,
                        "seat": 0 if first else 1,
                        "status": [str(value.status) for value in env.state],
                        "failure": shadow.failure or observed_opponent.failure,
                        "same_protocol_action_differences": len(differences),
                        "candidate_telemetry": candidate.telemetry(),
                        "shadow_parent_telemetry": parent.telemetry(),
                    })
    return rows, time.perf_counter() - begun


def summarize_instrumentation(rows: list[dict]) -> dict:
    mirror_seeds = {}
    difference_seeds = {}
    mirror_latched_turns = 0
    mirror_errors = 0
    for row in rows:
        seed = row["seed"]
        telemetry = row.get("candidate_telemetry") or {}
        mirror_seeds[seed] = mirror_seeds.get(seed, False) or bool(
            telemetry.get("mirror_positive", 0)
        )
        difference_seeds[seed] = difference_seeds.get(seed, False) or bool(
            row["same_protocol_action_differences"]
        )
        mirror_latched_turns += int(telemetry.get("mirror_latched_turns", 0))
        mirror_errors += int(telemetry.get("mirror_errors", 0))
    return {
        "games": len(rows),
        "done_done": sum(row["status"] == ["DONE", "DONE"] for row in rows),
        "hard_failures": sum(
            bool(row["failure"]) or row["status"] != ["DONE", "DONE"] for row in rows
        ),
        "mirror_positive_seed_clusters": sum(mirror_seeds.values()),
        "behavior_different_seed_clusters": sum(difference_seeds.values()),
        "same_protocol_action_differences": sum(
            row["same_protocol_action_differences"] for row in rows
        ),
        "mirror_latched_turns": mirror_latched_turns,
        "mirror_errors": mirror_errors,
    }


def wilson_interval(successes: float, total: int, z: float = 1.96) -> tuple[float, float]:
    if not total:
        return 0.0, 0.0
    p = successes / total
    denominator = 1 + z * z / total
    center = (p + z * z / (2 * total)) / denominator
    margin = z * math.sqrt(p * (1 - p) / total + z * z / (4 * total * total)) / denominator
    return max(0.0, center - margin), min(1.0, center + margin)


def cluster_summary(rows: list[dict]) -> dict:
    groups = {}
    for row in rows:
        groups.setdefault(row["seed"], []).append(row)
    values = [sum(item["outcome"] for item in items) / len(items)
              for items in groups.values()]
    score = sum(values) / len(values) if values else 0.0
    low, high = wilson_interval(score * len(values), len(values))
    return {
        "n": len(values),
        "wins": sum(value > 0.5 for value in values),
        "draws": sum(value == 0.5 for value in values),
        "losses": sum(value < 0.5 for value in values),
        "paired_score": score,
        "wilson_low": low,
        "wilson_high": high,
    }


def summarize_stage(candidate_rows: list[dict], parent_rows: list[dict]) -> dict:
    parents = {(row["opponent"], row["seed"], row["seat"]): row for row in parent_rows}
    paired = []
    hard_failures = 0
    for candidate in candidate_rows:
        parent = parents[(candidate["opponent"], candidate["seed"], candidate["seat"])]
        candidate_margin = candidate["own_reward"] - candidate["opponent_reward"]
        parent_margin = parent["own_reward"] - parent["opponent_reward"]
        delta = candidate_margin - parent_margin
        outcome = 1.0 if delta > 0 else 0.5 if delta == 0 else 0.0
        failure = bool(
            candidate["failure"] or parent["failure"] or
            candidate["status"] != ["DONE", "DONE"] or parent["status"] != ["DONE", "DONE"] or
            int((candidate.get("telemetry") or {}).get("mirror_errors", 0))
        )
        hard_failures += int(failure)
        paired.append({
            "opponent": candidate["opponent"],
            "seed": candidate["seed"],
            "seat": candidate["seat"],
            "candidate_margin": candidate_margin,
            "parent_margin": parent_margin,
            "game_margin_delta": delta,
            "outcome": outcome,
            "hard_failure": failure,
        })
    deltas = sorted(row["game_margin_delta"] for row in paired)
    tail_n = max(1, math.ceil(0.1 * len(deltas))) if deltas else 0
    return {
        "metric": "(candidate own-opponent) - (parent own-opponent)",
        "overall": cluster_summary(paired),
        "opponents": {
            name: cluster_summary([row for row in paired if row["opponent"] == name])
            for name in sorted({row["opponent"] for row in paired})
        },
        "mean_game_margin_delta": sum(deltas) / len(deltas) if deltas else 0.0,
        "cvar10_game_margin_delta": sum(deltas[:tail_n]) / tail_n if tail_n else 0.0,
        "hard_failures": hard_failures,
        "paired_rows": paired,
    }


def load_prereg(path: str) -> dict:
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def main() -> None:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)
    build = sub.add_parser("build")
    build.add_argument("--prereg", default="src/agent/experiments/prereg/pipe7_race_mirror.json")
    build.add_argument("--output", required=True)
    instrument = sub.add_parser("instrument")
    instrument.add_argument("--prereg", default="src/agent/experiments/prereg/pipe7_race_mirror.json")
    instrument.add_argument("--candidate", required=True)
    instrument.add_argument("--output", default="src/agent/experiments/results/pipe7_race_mirror/instrumentation.json")
    stage = sub.add_parser("stage")
    stage.add_argument("--prereg", default="src/agent/experiments/prereg/pipe7_race_mirror.json")
    stage.add_argument("--candidate", required=True)
    stage.add_argument("--block", choices=("stage_p_train", "stage_p_validation", "stage_s_holdout"), required=True)
    stage.add_argument("--output", required=True)
    args = parser.parse_args()

    prereg = load_prereg(args.prereg)
    parent = prereg["controls"]["mechanism_control"]
    parent_path = ROOT / parent["source"]
    if args.command == "build":
        print(json.dumps(build_candidate(parent_path, ROOT / args.output,
                                         parent["source_sha256"]), indent=2))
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
            "kind": "pipe7_race_mirror_instrumentation",
            "captured_at": dt.datetime.now(dt.timezone.utc).isoformat(),
            "source": f"python tools/pipe7_race_mirror.py instrument --candidate <sha256:{common.file_sha256(candidate)}>",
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
        summary = summarize_stage(candidate_rows, parent_rows)
        document = {
            "schema_version": 1,
            "kind": "pipe7_race_mirror_stage",
            "captured_at": dt.datetime.now(dt.timezone.utc).isoformat(),
            "source": f"python tools/pipe7_race_mirror.py stage --candidate <sha256:{common.file_sha256(candidate)}> --block {args.block}",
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


_SUFFIX = r'''
# SELF-DEVELOPED PIPE7 RACE MIRROR
_MIRROR_PARENT_AGENT = agent
_MIRROR_REPORT = dict(mirror_positive=0, mirror_latched_turns=0, mirror_errors=0)


def _mirror_standard_config(configuration):
    return configuration is None or all(
        configuration.get(k, v) == v
        for k, v in [
            ('boardSize', 10),
            ('turnsPerDay', 24),
            ('shedCapacity', 100),
            ('maxMarketOrdersPerTurn', 10),
        ]
    )


def agent(observation, configuration=None):
    try:
        step = int(observation.get('step', 0))
        player = int(observation.get('player', 0))
        if step == 0:
            _MIRROR_REPORT.update(mirror_positive=0, mirror_latched_turns=0, mirror_errors=0)
        if step == 1 and _mirror_standard_config(configuration):
            state = _RACE_STATE.get(player)
            farms = observation['farms']
            own = farms[player]['money']
            rival = farms[1 - player]['money']
            if state is not None and abs(float(own) - float(rival)) < 0.5:
                _MIRROR_REPORT['mirror_positive'] = 1
                if state.get('level', 0) < _RACE_HORIZON_ESCALATED:
                    state['level'] = _RACE_HORIZON_ESCALATED
                    _MIRROR_REPORT['mirror_latched_turns'] += 1
    except Exception:
        _MIRROR_REPORT['mirror_errors'] += 1
    action = _MIRROR_PARENT_AGENT(observation, configuration)
    _MIRROR_REPORT.update(getattr(_MIRROR_PARENT_AGENT, 'telemetry', {}))
    return action


agent.telemetry = _MIRROR_REPORT
agent = globals().pop('agent')
'''


if __name__ == "__main__":
    main()
