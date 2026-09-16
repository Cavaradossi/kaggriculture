#!/usr/bin/env python3
"""Build and evaluate the preregistered Pipe7 R95-to-R97 bounded carry."""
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

MARKER = "# SELF-DEVELOPED PIPE7 R95-R97 BOUNDED CARRY"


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
                                 and wheat_buy_units(left) > wheat_buy_units(right))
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
    certificate_seeds, difference_seeds = {}, {}
    candidate_telemetry = []
    parent_telemetry = []
    for row in rows:
        seed = row["seed"]
        telemetry = row.get("candidate_telemetry") or {}
        candidate_telemetry.append(telemetry)
        parent_telemetry.append(row.get("shadow_parent_telemetry") or {})
        certificate_seeds[seed] = certificate_seeds.get(seed, False) or bool(
            telemetry.get("carry_certificates", 0))
        difference_seeds[seed] = difference_seeds.get(seed, False) or bool(
            row["same_protocol_action_differences"])
    candidate_supply = sum(int(row.get("supply_buy_units", 0)) for row in candidate_telemetry)
    parent_supply = sum(int(row.get("supply_buy_units", 0)) for row in parent_telemetry)
    commitment = sum(int(row.get("carry_commitment_units", 0)) for row in candidate_telemetry)
    restored = sum(int(row.get("carry_restored_units", 0)) for row in candidate_telemetry)
    return {
        "games": len(rows),
        "done_done": sum(row["status"] == ["DONE", "DONE"] for row in rows),
        "hard_failures": sum(bool(row["failure"]) or row["status"] != ["DONE", "DONE"]
                             for row in rows),
        "certified_pickup_seed_clusters": sum(certificate_seeds.values()),
        "behavior_different_seed_clusters": sum(difference_seeds.values()),
        "same_protocol_action_differences": sum(
            row["same_protocol_action_differences"] for row in rows),
        "attribution_failures": sum(row["attribution_failures"] for row in rows),
        "certificates": sum(int(row.get("carry_certificates", 0)) for row in candidate_telemetry),
        "commitment_units": commitment,
        "restored_units": restored,
        "commitment_invariant_failures": sum(
            int(row.get("carry_invariant_errors", 0)) for row in candidate_telemetry)
            + int(restored > commitment),
        "candidate_supply_buy_units": candidate_supply,
        "shadow_parent_supply_buy_units": parent_supply,
        "supply_buy_units_delta": candidate_supply - parent_supply,
        "candidate_errors": sum(int(row.get("carry_errors", 0))
                                + int(row.get("errors", 0)) for row in candidate_telemetry),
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
    build.add_argument("--prereg", default="src/agent/experiments/prereg/pipe7_r95_r97_carry.json")
    build.add_argument("--output", required=True)
    instrument = sub.add_parser("instrument")
    instrument.add_argument("--prereg", default="src/agent/experiments/prereg/pipe7_r95_r97_carry.json")
    instrument.add_argument("--candidate", required=True)
    instrument.add_argument("--output", default="src/agent/experiments/results/pipe7_r95_r97_carry/instrumentation.json")
    stage = sub.add_parser("stage")
    stage.add_argument("--prereg", default="src/agent/experiments/prereg/pipe7_r95_r97_carry.json")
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
        document = {"schema_version": 1, "kind": "pipe7_r95_r97_carry_instrumentation",
                    "captured_at": dt.datetime.now(dt.timezone.utc).isoformat(),
                    "source": f"python tools/pipe7_r95_r97_carry.py instrument --candidate <sha256:{common.file_sha256(candidate)}>",
                    "candidate_sha256": common.file_sha256(candidate),
                    "parent_sha256": parent["source_sha256"], "seeds": seeds,
                    "opponents": prereg["data"]["heterogeneous_opponents"],
                    "wall_seconds": elapsed, "summary": summary, "rows": rows}
    else:
        seeds = prereg["data"][f"{args.block}_seeds"]
        candidate_rows, candidate_elapsed = common.run_games(candidate, opponents, seeds)
        parent_rows, parent_elapsed = common.run_games(parent_path, opponents, seeds)
        summary = common.summarize_stage(candidate_rows, parent_rows)
        document = {"schema_version": 1, "kind": "pipe7_r95_r97_carry_stage",
                    "captured_at": dt.datetime.now(dt.timezone.utc).isoformat(),
                    "source": f"python tools/pipe7_r95_r97_carry.py stage --candidate <sha256:{common.file_sha256(candidate)}> --block {args.block}",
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
# SELF-DEVELOPED PIPE7 R95-R97 BOUNDED CARRY
_CARRY_PARENT_AGENT = agent
_CARRY_PARENT_R95 = _r95_replenish
_CARRY_STATE = {}
_CARRY_REPORT = dict(carry_calls=0, carry_parent_trim_events=0,
                     carry_parent_trim_units=0, carry_certificates=0,
                     carry_commitment_units=0, carry_restored_events=0,
                     carry_restored_units=0, carry_invariant_errors=0,
                     carry_errors=0, carry_events=[])
_CARRY_ACCESS = {(4, 4), (5, 4), (4, 5), (5, 5)}
_CARRY_MOVES = {'NORTH': (0, -1), 'SOUTH': (0, 1),
                'EAST': (1, 0), 'WEST': (-1, 0)}


def _carry_move(position, command):
    if not isinstance(command, list) or not command:
        raise ValueError('invalid farmer command')
    delta = _CARRY_MOVES.get(command[0])
    if delta is None:
        return position
    target = (position[0] + delta[0], position[1] + delta[1])
    return target if 0 <= target[0] < 10 and 0 <= target[1] < 10 else position


def _carry_certified_demand(obs, action):
    step = int(obs['step']); player = int(obs['player'])
    native = _IMPL.chassis.players[player]
    route = int(native['route'])
    position = tuple(obs['farms'][player]['farmer'])
    position = _carry_move(position, action.get('farmer') or ['PASS'])
    if (step + 1) % 24 == 0:
        position = (4, 4)
    t = step + 1
    while True:
        selected_route = 2 if t >= 648 else route
        tape = _IMPL.chassis.routes[selected_route]
        if t >= len(tape):
            return None
        future = tape[t]
        if not isinstance(future, dict):
            raise ValueError('route action is not a mapping')
        command = future.get('farmer') or ['PASS']
        if not isinstance(command, list) or not command:
            raise ValueError('future farmer command is invalid')
        if t >= step + 49 and position in _CARRY_ACCESS and command[:2] == ['PICKUP', 'WHEAT']:
            demand = max(0, int(command[2]) if len(command) > 2 else 1)
            if demand:
                return {'target_step': t, 'commitment': demand, 'restored': 0}
        position = _carry_move(position, command)
        if (t + 1) % 24 == 0:
            position = (4, 4)
        t += 1


def _r95_replenish(obs, action):
    trimmed = _CARRY_PARENT_R95(obs, action)
    _CARRY_REPORT['carry_calls'] += 1
    try:
        original_market = action.get('market') or []
        trimmed_market = trimmed.get('market') or []
        if trimmed == action:
            return trimmed
        if (action.get('farmer') != trimmed.get('farmer') or
                action.get('hands') != trimmed.get('hands') or
                len(original_market) != len(trimmed_market)):
            raise ValueError('parent R95 changed unsupported action shape')
        differences = []
        for index, (before, after) in enumerate(zip(original_market, trimmed_market)):
            if before == after:
                continue
            if (len(before) < 3 or len(after) < 3 or
                    before[:2] != ['BUY_PRODUCT', 'WHEAT'] or
                    after[:2] != ['BUY_PRODUCT', 'WHEAT']):
                raise ValueError('parent R95 changed a non-WHEAT-buy order')
            removed = int(before[2]) - int(after[2])
            if removed <= 0:
                raise ValueError('parent R95 difference is not a positive trim')
            differences.append((index, removed))
        if not differences:
            return trimmed
        removed_total = sum(removed for _, removed in differences)
        _CARRY_REPORT['carry_parent_trim_events'] += 1
        _CARRY_REPORT['carry_parent_trim_units'] += removed_total
        player = int(obs['player'])
        state = _CARRY_STATE.get(player)
        if state is None:
            state = _carry_certified_demand(obs, action)
            if state is None:
                return trimmed
            _CARRY_STATE[player] = state
            _CARRY_REPORT['carry_certificates'] += 1
            _CARRY_REPORT['carry_commitment_units'] += state['commitment']
        remaining = max(0, int(state['commitment']) - int(state['restored']))
        if not remaining:
            return trimmed
        result = copy.deepcopy(trimmed)
        restored = 0
        for index, removed in differences:
            give = min(removed, remaining - restored)
            if give <= 0:
                break
            result['market'][index][2] = int(result['market'][index][2]) + give
            restored += give
        state['restored'] += restored
        if state['restored'] > state['commitment']:
            _CARRY_REPORT['carry_invariant_errors'] += 1
            return trimmed
        if restored:
            _CARRY_REPORT['carry_restored_events'] += 1
            _CARRY_REPORT['carry_restored_units'] += restored
            _CARRY_REPORT['carry_events'].append({
                'step': int(obs['step']), 'target_step': state['target_step'],
                'commitment': state['commitment'], 'restored': restored,
                'cumulative_restored': state['restored'], 'parent_removed': removed_total})
        return result
    except Exception:
        _CARRY_REPORT['carry_errors'] += 1
        return trimmed


def agent(observation, configuration=None):
    if int(observation.get('step', 0)) == 0:
        _CARRY_STATE.clear()
        _CARRY_REPORT.update(carry_calls=0, carry_parent_trim_events=0,
                             carry_parent_trim_units=0, carry_certificates=0,
                             carry_commitment_units=0, carry_restored_events=0,
                             carry_restored_units=0, carry_invariant_errors=0,
                             carry_errors=0, carry_events=[])
    result = _CARRY_PARENT_AGENT(observation, configuration)
    _CARRY_REPORT.update(getattr(_CARRY_PARENT_AGENT, 'telemetry', {}))
    return result


agent.telemetry = _CARRY_REPORT
agent = globals().pop('agent')
'''


if __name__ == "__main__":
    main()
