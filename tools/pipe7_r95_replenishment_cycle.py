#!/usr/bin/env python3
"""Build and evaluate the preregistered Pipe7 R95 replenishment-cycle candidate."""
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

MARKER = "# SELF-DEVELOPED PIPE7 R95 REPLENISHMENT CYCLE"


def build_candidate(parent: Path, output: Path, expected_sha: str) -> dict:
    parent_bytes = common.canonical_bytes(parent)
    actual = common.sha256_bytes(parent_bytes)
    if actual != expected_sha:
        raise ValueError(f"parent SHA-256 mismatch: {actual} != {expected_sha}")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(parent_bytes + b"\n" + _SUFFIX.lstrip().encode("utf-8"))
    source = output.read_text(encoding="utf-8")
    compile(source, str(output), "exec")
    return {"parent_sha256": actual, "candidate_sha256": common.file_sha256(output),
            "output": str(output)}


def wheat_buy_units(action: dict) -> int:
    return sum(max(0, int(order[2])) for order in (action.get("market") or [])
               if len(order) >= 3 and order[:2] == ["BUY_PRODUCT", "WHEAT"])


def without_wheat_buys(action: dict) -> list:
    return [order for order in (action.get("market") or [])
            if not (len(order) >= 2 and order[:2] == ["BUY_PRODUCT", "WHEAT"])]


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
                    differences = [index for index, (left, right) in enumerate(
                        zip(shadow.actions, shadow.parent_actions)) if left != right]
                    attribution_failures = 0
                    for index in differences:
                        left, right = shadow.actions[index], shadow.parent_actions[index]
                        valid = (left.get("farmer") == right.get("farmer")
                                 and left.get("hands") == right.get("hands")
                                 and without_wheat_buys(left) == without_wheat_buys(right)
                                 and wheat_buy_units(left) >= wheat_buy_units(right))
                        attribution_failures += not valid
                    rows.append({
                        "opponent": opponent_name, "seed": seed, "seat": 0 if first else 1,
                        "status": [str(value.status) for value in env.state],
                        "failure": shadow.failure or observed_opponent.failure,
                        "same_protocol_action_differences": len(differences),
                        "attribution_failures": attribution_failures,
                        "candidate_telemetry": candidate.telemetry(),
                        "shadow_parent_telemetry": parent.telemetry(),
                    })
    return rows, time.perf_counter() - begun


def summarize_instrumentation(rows: list[dict]) -> dict:
    extension_seeds, difference_seeds = {}, {}
    for row in rows:
        seed = row["seed"]
        telemetry = row.get("candidate_telemetry") or {}
        extension_seeds[seed] = extension_seeds.get(seed, False) or bool(
            telemetry.get("rc_extensions", 0))
        difference_seeds[seed] = difference_seeds.get(seed, False) or bool(
            row["same_protocol_action_differences"])
    candidate_telemetry = [row.get("candidate_telemetry") or {} for row in rows]
    parent_telemetry = [row.get("shadow_parent_telemetry") or {} for row in rows]
    candidate_supply = sum(int(row.get("supply_buy_units", 0)) for row in candidate_telemetry)
    parent_supply = sum(int(row.get("supply_buy_units", 0)) for row in parent_telemetry)
    return {
        "games": len(rows),
        "done_done": sum(row["status"] == ["DONE", "DONE"] for row in rows),
        "hard_failures": sum(bool(row["failure"]) or row["status"] != ["DONE", "DONE"]
                             for row in rows),
        "reserve_extension_seed_clusters": sum(extension_seeds.values()),
        "behavior_different_seed_clusters": sum(difference_seeds.values()),
        "same_protocol_action_differences": sum(
            row["same_protocol_action_differences"] for row in rows),
        "attribution_failures": sum(row["attribution_failures"] for row in rows),
        "reserve_calls": sum(int(row.get("rc_calls", 0)) for row in candidate_telemetry),
        "reserve_extensions": sum(int(row.get("rc_extensions", 0)) for row in candidate_telemetry),
        "reserve_extended_units": sum(
            int(row.get("rc_extended_units", 0)) for row in candidate_telemetry),
        "candidate_supply_buy_units": candidate_supply,
        "shadow_parent_supply_buy_units": parent_supply,
        "supply_buy_units_delta": candidate_supply - parent_supply,
        "candidate_errors": sum(int(row.get("errors", 0)) + int(row.get("rc_errors", 0))
                                for row in candidate_telemetry),
    }


def verify_candidate(candidate: Path, parent_sha: str) -> None:
    source = candidate.read_text(encoding="utf-8")
    marker = source.find(MARKER)
    if marker < 0:
        raise SystemExit("candidate marker missing")
    prefix = (source[:marker].rstrip("\n") + "\n").encode()
    if common.sha256_bytes(prefix) != parent_sha:
        raise SystemExit("candidate parent identity mismatch")


def main() -> None:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)
    build = sub.add_parser("build")
    build.add_argument("--prereg", default="src/agent/experiments/prereg/pipe7_r95_replenishment_cycle.json")
    build.add_argument("--output", required=True)
    instrument = sub.add_parser("instrument")
    instrument.add_argument("--prereg", default="src/agent/experiments/prereg/pipe7_r95_replenishment_cycle.json")
    instrument.add_argument("--candidate", required=True)
    instrument.add_argument("--output", default="src/agent/experiments/results/pipe7_r95_replenishment_cycle/instrumentation.json")
    stage = sub.add_parser("stage")
    stage.add_argument("--prereg", default="src/agent/experiments/prereg/pipe7_r95_replenishment_cycle.json")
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
        document = {"schema_version": 1, "kind": "pipe7_r95_replenishment_cycle_instrumentation",
                    "captured_at": dt.datetime.now(dt.timezone.utc).isoformat(),
                    "source": f"python tools/pipe7_r95_replenishment_cycle.py instrument --candidate <sha256:{common.file_sha256(candidate)}>",
                    "candidate_sha256": common.file_sha256(candidate),
                    "parent_sha256": parent["source_sha256"], "seeds": seeds,
                    "opponents": prereg["data"]["heterogeneous_opponents"],
                    "wall_seconds": elapsed, "summary": summary, "rows": rows}
    else:
        seeds = prereg["data"][f"{args.block}_seeds"]
        candidate_rows, candidate_elapsed = common.run_games(candidate, opponents, seeds)
        parent_rows, parent_elapsed = common.run_games(parent_path, opponents, seeds)
        summary = common.summarize_stage(candidate_rows, parent_rows)
        document = {"schema_version": 1, "kind": "pipe7_r95_replenishment_cycle_stage",
                    "captured_at": dt.datetime.now(dt.timezone.utc).isoformat(),
                    "source": f"python tools/pipe7_r95_replenishment_cycle.py stage --candidate <sha256:{common.file_sha256(candidate)}> --block {args.block}",
                    "block": args.block, "candidate_sha256": common.file_sha256(candidate),
                    "parent_sha256": parent["source_sha256"], "seeds": seeds,
                    "opponents": prereg["data"]["heterogeneous_opponents"],
                    "wall_seconds": candidate_elapsed + parent_elapsed,
                    "candidate_rows": candidate_rows, "parent_rows": parent_rows,
                    "summary": summary}
    output = ROOT / args.output
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))


_SUFFIX = r'''
# SELF-DEVELOPED PIPE7 R95 REPLENISHMENT CYCLE
_RC_PARENT_AGENT = agent
_RC_PARENT_RESERVE = _r95_reserve
_RC_REPORT = dict(rc_calls=0, rc_extensions=0, rc_extended_units=0,
                  rc_boundary_steps=[], rc_errors=0, rc_events=[])


def _rc_cycle_reserve(obs):
    step = int(obs['step']); player = int(obs['player'])
    native = _IMPL.chassis.players[player]
    route = int(native['route'])
    demand = 6
    covered_days = set()
    boundary = step + 1
    t = step + 1
    while True:
        selected_route = 2 if t >= 648 else route
        tape = _IMPL.chassis.routes[selected_route]
        if t >= len(tape):
            boundary = t
            break
        action = tape[t]
        if not isinstance(action, dict):
            raise ValueError('route action is not a mapping')
        orders = action.get('market') or []
        if not isinstance(orders, list):
            raise ValueError('market orders are not a list')
        if any(len(order) >= 3 and order[:2] == ['BUY_PRODUCT', 'WHEAT']
               and int(order[2]) > 0 for order in orders):
            boundary = t
            break
        commands = [action.get('farmer') or ['PASS'], *(action.get('hands') or [])]
        for command in commands:
            if command[:2] == ['PICKUP', 'WHEAT']:
                demand += max(0, int(command[2]) if len(command) > 2 else 1)
        for order in orders:
            if len(order) > 2 and order[:2] == ['SELL', 'WHEAT']:
                demand += max(0, int(order[2]))
        if t // 24 >= 12:
            covered_days.add(t // 24)
        t += 1
    if obs['town']['unlocked_shops'].count('YARN_STORE') >= 2:
        demand += 6 * len(covered_days)
    return demand, boundary


def _r95_reserve(obs):
    parent = _RC_PARENT_RESERVE(obs)
    _RC_REPORT['rc_calls'] += 1
    try:
        cycle, boundary = _rc_cycle_reserve(obs)
        result = max(parent, cycle)
        if result > parent:
            _RC_REPORT['rc_extensions'] += 1
            _RC_REPORT['rc_extended_units'] += result - parent
            _RC_REPORT['rc_boundary_steps'].append(boundary)
            _RC_REPORT['rc_events'].append({
                'step': int(obs['step']), 'parent_reserve': parent,
                'cycle_reserve': cycle, 'boundary_step': boundary})
        return result
    except Exception:
        _RC_REPORT['rc_errors'] += 1
        return parent


def agent(observation, configuration=None):
    if int(observation.get('step', 0)) == 0:
        _RC_REPORT.update(rc_calls=0, rc_extensions=0, rc_extended_units=0,
                          rc_boundary_steps=[], rc_errors=0, rc_events=[])
    result = _RC_PARENT_AGENT(observation, configuration)
    _RC_REPORT.update(getattr(_RC_PARENT_AGENT, 'telemetry', {}))
    return result


agent.telemetry = _RC_REPORT
agent = globals().pop('agent')
'''


if __name__ == "__main__":
    main()
