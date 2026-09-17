#!/usr/bin/env python3
"""Build and evaluate the preregistered Pipe7 race-lost planned-window candidate."""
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


MARKER = "# SELF-DEVELOPED PIPE7 RACE LOST PLAN"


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
    broad_seeds = {}
    strict_seeds = {}
    suppressed_seeds = {}
    difference_seeds = {}
    totals = {
        "rlp_broad_events": 0,
        "rlp_strict_events": 0,
        "rlp_suppressed_events": 0,
        "rlp_errors": 0,
        "parent_race_lost_races": 0,
    }
    for row in rows:
        seed = row["seed"]
        telemetry = row.get("candidate_telemetry") or {}
        parent_telemetry = row.get("shadow_parent_telemetry") or {}
        broad = int(telemetry.get("rlp_broad_events", 0))
        strict = int(telemetry.get("rlp_strict_events", 0))
        suppressed = int(telemetry.get("rlp_suppressed_events", 0))
        broad_seeds[seed] = broad_seeds.get(seed, False) or bool(broad)
        strict_seeds[seed] = strict_seeds.get(seed, False) or bool(strict)
        suppressed_seeds[seed] = suppressed_seeds.get(seed, False) or bool(suppressed)
        difference_seeds[seed] = difference_seeds.get(seed, False) or bool(
            row["same_protocol_action_differences"]
        )
        totals["rlp_broad_events"] += broad
        totals["rlp_strict_events"] += strict
        totals["rlp_suppressed_events"] += suppressed
        totals["rlp_errors"] += int(telemetry.get("rlp_errors", 0))
        totals["parent_race_lost_races"] += int(parent_telemetry.get("race_lost_races", 0))
    return {
        "games": len(rows),
        "done_done": sum(row["status"] == ["DONE", "DONE"] for row in rows),
        "hard_failures": sum(
            bool(row["failure"]) or row["status"] != ["DONE", "DONE"] for row in rows
        ),
        "broad_evidence_seed_clusters": sum(broad_seeds.values()),
        "strict_planned_seed_clusters": sum(strict_seeds.values()),
        "suppressed_seed_clusters": sum(suppressed_seeds.values()),
        "behavior_different_seed_clusters": sum(difference_seeds.values()),
        "same_protocol_action_differences": sum(
            row["same_protocol_action_differences"] for row in rows
        ),
        **totals,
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
            int((candidate.get("telemetry") or {}).get("rlp_errors", 0))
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


def main() -> None:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)
    build = sub.add_parser("build")
    build.add_argument("--prereg", default="src/agent/experiments/prereg/pipe7_race_lost_plan.json")
    build.add_argument("--output", required=True)
    instrument = sub.add_parser("instrument")
    instrument.add_argument("--prereg", default="src/agent/experiments/prereg/pipe7_race_lost_plan.json")
    instrument.add_argument("--candidate", required=True)
    instrument.add_argument("--output", default="src/agent/experiments/results/pipe7_race_lost_plan/instrumentation.json")
    stage = sub.add_parser("stage")
    stage.add_argument("--prereg", default="src/agent/experiments/prereg/pipe7_race_lost_plan.json")
    stage.add_argument("--candidate", required=True)
    stage.add_argument("--block", choices=("stage_p_train", "stage_p_validation", "stage_s_holdout"), required=True)
    stage.add_argument("--output", required=True)
    args = parser.parse_args()

    prereg = json.loads((ROOT / args.prereg).read_text(encoding="utf-8"))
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
            "kind": "pipe7_race_lost_plan_instrumentation",
            "captured_at": dt.datetime.now(dt.timezone.utc).isoformat(),
            "source": f"python tools/pipe7_race_lost_plan.py instrument --candidate <sha256:{common.file_sha256(candidate)}>",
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
            "kind": "pipe7_race_lost_plan_stage",
            "captured_at": dt.datetime.now(dt.timezone.utc).isoformat(),
            "source": f"python tools/pipe7_race_lost_plan.py stage --candidate <sha256:{common.file_sha256(candidate)}> --block {args.block}",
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
# SELF-DEVELOPED PIPE7 RACE LOST PLAN
_RLP_REPORT_KEYS = {
    'rlp_calls': 0,
    'rlp_broad_events': 0,
    'rlp_strict_events': 0,
    'rlp_suppressed_events': 0,
    'rlp_errors': 0,
}
_RACE_REPORT.update(_RLP_REPORT_KEYS)


def _rlp_town(step, shops):
    return _race_town(step, shops)


def _rlp_sold_previous(prev_action):
    sold = {}
    for order in (prev_action or {}).get('market', []):
        if len(order) >= 3 and order[0] == 'SELL' and order[1] in _RACE_ITEMS:
            sold[order[1]] = 1
    return sold


def _rlp_rival_net(observation, prev, item):
    inv = observation['market']['inventory']
    pinv = prev['inventory']
    town = _rlp_town(int(observation['step']) - 1, prev['shops'])
    return int(inv[item]) - int(pinv[item]) + town.get(item, 0)


def _rlp_planned_sale(player, item, turn):
    native = _IMPL.chassis.players[player]
    route = 2 if turn >= 648 else native['route']
    future = _IMPL.chassis.routes[route][turn]
    return any(
        len(order) >= 3 and order[0] == 'SELL' and order[1] == item
        for order in future.get('market', [])
    )


def _rlp_parent_broad_evidence(observation, state):
    prev = state.get('prev')
    prev_action = state.get('prev_action')
    if prev is None or prev_action is None:
        return []
    step = int(observation['step'])
    if step != prev['step'] + 1 or step % 24 == 0:
        return []
    shed = observation['private']['shed']
    prices = prev['prices']
    sold = _rlp_sold_previous(prev_action)
    out = []
    for item in _RACE_ITEMS:
        held = int(shed.get(item, 0))
        before = int(prev['view'].shed.get(item, 0))
        if held <= before or item in sold or prices.get(item, 0) <= 1:
            continue
        if _rlp_rival_net(observation, prev, item) > 0:
            out.append(item)
    return out


def _race_lost(observation, state):
    try:
        _RACE_REPORT['rlp_calls'] += 1
        prev = state.get('prev')
        prev_action = state.get('prev_action')
        if prev is None or prev_action is None:
            return False
        step = int(observation['step'])
        player = int(observation['player'])
        if step != prev['step'] + 1 or step % 24 == 0:
            return False
        prices = prev['prices']
        sold = _rlp_sold_previous(prev_action)
        strict = []
        broad = _rlp_parent_broad_evidence(observation, state)
        for item in broad:
            before = int(prev['view'].shed.get(item, 0))
            if before <= 0 or item in sold or prices.get(item, 0) <= 1:
                continue
            if any(_rlp_planned_sale(player, item, turn)
                   for turn in range(step - 1, min(719, step + 5))):
                continue
            if any(_rlp_planned_sale(player, item, turn)
                   for turn in range(step + 5, min(719, step + 24))):
                strict.append(item)
        if broad:
            _RACE_REPORT['rlp_broad_events'] += len(broad)
        if strict:
            _RACE_REPORT['rlp_strict_events'] += len(strict)
            return True
        if broad:
            _RACE_REPORT['rlp_suppressed_events'] += len(broad)
        return False
    except Exception:
        _RACE_REPORT['rlp_errors'] += 1
        return False
'''


if __name__ == "__main__":
    main()
