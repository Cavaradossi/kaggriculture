#!/usr/bin/env python3
"""Build and evaluate the certified Pipe7 R95-neutral round-trip."""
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

MARKER = "# SELF-DEVELOPED PIPE7 R95 NEUTRAL ROUNDTRIP"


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
                    telemetry = candidate.telemetry()
                    differences = [i for i, (left, right) in enumerate(
                        zip(shadow.actions, shadow.parent_actions)) if left != right]
                    field_failures = sum(
                        shadow.actions[i].get("farmer") != shadow.parent_actions[i].get("farmer")
                        or shadow.actions[i].get("hands") != shadow.parent_actions[i].get("hands")
                        for i in differences
                    )
                    rows.append({
                        "opponent": opponent_name, "seed": seed,
                        "seat": 0 if first else 1,
                        "status": [str(value.status) for value in env.state],
                        "failure": shadow.failure or observed_opponent.failure,
                        "same_protocol_action_differences": len(differences),
                        "field_difference_failures": field_failures,
                        "telemetry": telemetry,
                    })
    return rows, time.perf_counter() - begun


def summarize_instrumentation(rows: list[dict]) -> dict:
    accepted_seeds, difference_seeds = {}, {}
    for row in rows:
        seed = row["seed"]
        telemetry = row.get("telemetry") or {}
        accepted_seeds[seed] = accepted_seeds.get(seed, False) or bool(
            telemetry.get("rt_accepted", 0))
        difference_seeds[seed] = difference_seeds.get(seed, False) or bool(
            row["same_protocol_action_differences"])
    telemetry = [row.get("telemetry") or {} for row in rows]
    return {
        "games": len(rows),
        "done_done": sum(row["status"] == ["DONE", "DONE"] for row in rows),
        "hard_failures": sum(bool(row["failure"]) or row["status"] != ["DONE", "DONE"]
                             for row in rows),
        "eligible": sum(int(row.get("rt_eligible", 0)) for row in telemetry),
        "accepted": sum(int(row.get("rt_accepted", 0)) for row in telemetry),
        "roundtrip_units": sum(int(row.get("rt_units", 0)) for row in telemetry),
        "accepted_seed_clusters": sum(accepted_seeds.values()),
        "same_protocol_action_differences": sum(
            row["same_protocol_action_differences"] for row in rows),
        "behavior_different_seed_clusters": sum(difference_seeds.values()),
        "field_difference_failures": sum(row["field_difference_failures"] for row in rows),
        "certificate_errors": sum(int(row.get("rt_certificate_errors", 0)) for row in telemetry),
        "certificate_rejects": sum(int(row.get("rt_certificate_rejects", 0)) for row in telemetry),
        "parity_checks": sum(int(row.get("rt_parity_checks", 0)) for row in telemetry),
        "parity_errors": sum(int(row.get("rt_parity_errors", 0)) for row in telemetry),
        "errors": sum(int(row.get("rt_errors", 0)) for row in telemetry),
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
    build.add_argument("--prereg", default="src/agent/experiments/prereg/pipe7_r95_neutral_roundtrip.json")
    build.add_argument("--output", required=True)
    instrument = sub.add_parser("instrument")
    instrument.add_argument("--prereg", default="src/agent/experiments/prereg/pipe7_r95_neutral_roundtrip.json")
    instrument.add_argument("--candidate", required=True)
    instrument.add_argument("--output", default="src/agent/experiments/results/pipe7_r95_neutral_roundtrip/instrumentation.json")
    stage = sub.add_parser("stage")
    stage.add_argument("--prereg", default="src/agent/experiments/prereg/pipe7_r95_neutral_roundtrip.json")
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
        document = {"schema_version": 1, "kind": "pipe7_r95_neutral_roundtrip_instrumentation",
                    "captured_at": dt.datetime.now(dt.timezone.utc).isoformat(),
                    "source": f"python tools/pipe7_r95_neutral_roundtrip.py instrument --candidate <sha256:{common.file_sha256(candidate)}>",
                    "candidate_sha256": common.file_sha256(candidate),
                    "parent_sha256": parent["source_sha256"], "seeds": seeds,
                    "opponents": prereg["data"]["heterogeneous_opponents"],
                    "wall_seconds": elapsed, "summary": summary, "rows": rows}
    else:
        seeds = prereg["data"][f"{args.block}_seeds"]
        candidate_rows, candidate_elapsed = common.run_games(candidate, opponents, seeds)
        parent_rows, parent_elapsed = common.run_games(parent_path, opponents, seeds)
        summary = common.summarize_stage(candidate_rows, parent_rows)
        document = {"schema_version": 1, "kind": "pipe7_r95_neutral_roundtrip_stage",
                    "captured_at": dt.datetime.now(dt.timezone.utc).isoformat(),
                    "source": f"python tools/pipe7_r95_neutral_roundtrip.py stage --candidate <sha256:{common.file_sha256(candidate)}> --block {args.block}",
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
# SELF-DEVELOPED PIPE7 R95 NEUTRAL ROUNDTRIP
_RT_PARENT_AGENT = agent
_RT_PARENT_R95 = _r95_replenish
_RT_PENDING = {}
_RT_REPORT = dict(rt_eligible=0, rt_accepted=0, rt_units=0,
                  rt_certificate_rejects=0, rt_certificate_errors=0, rt_parity_checks=0,
                  rt_parity_errors=0, rt_errors=0, rt_events=[])


def _rt_post_field_shed(obs, action):
    farm, private = _PLANNER_NS['_clone_state'](obs['farms'][obs['player']], obs['private'])
    commands = [action.get('farmer') or ['PASS'], *(action.get('hands') or [])]
    for actor, command in enumerate(commands[:len(private['inventories'])]):
        _PLANNER_NS['_apply_unit_action'](
            farm, private, actor, command, 10, int(obs['step']) // 24, 24, 100)
    return dict(private['shed'])


def _rt_simulate(obs, action):
    cash = float(obs['farms'][obs['player']]['money'])
    shed = _rt_post_field_shed(obs, action)
    inventory = int(obs['market']['inventory']['WHEAT'])
    for order in action.get('market') or []:
        if len(order) < 3 or order[:2] not in (['BUY_PRODUCT', 'WHEAT'], ['SELL', 'WHEAT']):
            return None
        quantity = max(0, int(order[2]))
        for _ in range(quantity):
            if order[0] == 'BUY_PRODUCT':
                price = _r37_market_price('WHEAT', inventory - 1)
                if cash < price or sum(shed.values()) >= 100:
                    return None
                cash -= price
                shed['WHEAT'] = shed.get('WHEAT', 0) + 1
                inventory -= 1
            else:
                if shed.get('WHEAT', 0) <= 0:
                    return None
                price = _r37_market_price('WHEAT', inventory)
                cash += price
                shed['WHEAT'] -= 1
                if price > 1:
                    inventory += 1
    return cash, shed, inventory


def _r95_replenish(obs, action):
    trimmed = _RT_PARENT_R95(obs, action)
    try:
        if int(obs['step']) % 24 == 23 or trimmed == action:
            return trimmed
        original_market = action.get('market') or []
        trimmed_market = trimmed.get('market') or []
        if len(original_market) != len(trimmed_market) or len(trimmed_market) >= 10:
            return trimmed
        differences = []
        for index, (before, after) in enumerate(zip(original_market, trimmed_market)):
            if before != after:
                differences.append((index, before, after))
        if len(differences) != 1:
            return trimmed
        index, before, after = differences[0]
        if (len(before) < 3 or len(after) < 3 or
                before[:2] != ['BUY_PRODUCT', 'WHEAT'] or
                after[:2] != ['BUY_PRODUCT', 'WHEAT']):
            return trimmed
        original_quantity, retained = int(before[2]), int(after[2])
        removed = original_quantity - retained
        if original_quantity <= 0 or retained < 0 or removed <= 0:
            return trimmed
        if any(len(order) >= 2 and order[:2] == ['SELL', 'WHEAT']
               for order in original_market):
            return trimmed
        _RT_REPORT['rt_eligible'] += 1
        candidate = copy.deepcopy(trimmed)
        candidate['market'][index][2] = original_quantity
        candidate['market'].append(['SELL', 'WHEAT', removed])
        parent_final = _rt_simulate(obs, trimmed)
        candidate_final = _rt_simulate(obs, candidate)
        if parent_final is None or candidate_final is None or parent_final != candidate_final:
            _RT_REPORT['rt_certificate_rejects'] += 1
            return trimmed
        _RT_REPORT['rt_accepted'] += 1
        _RT_REPORT['rt_units'] += removed
        _RT_REPORT['rt_events'].append({
            'step': int(obs['step']), 'removed': removed,
            'parent_market': copy.deepcopy(trimmed_market),
            'candidate_market': copy.deepcopy(candidate['market'])})
        _RT_PENDING[int(obs['player'])] = (int(obs['step']) + 1, dict(candidate_final[1]))
        return candidate
    except Exception:
        _RT_REPORT['rt_errors'] += 1
        return trimmed


def agent(observation, configuration=None):
    player = int(observation.get('player', 0)); step = int(observation.get('step', 0))
    if step == 0:
        _RT_PENDING.clear()
        _RT_REPORT.update(rt_eligible=0, rt_accepted=0, rt_units=0,
                          rt_certificate_rejects=0, rt_certificate_errors=0, rt_parity_checks=0,
                          rt_parity_errors=0, rt_errors=0, rt_events=[])
    pending = _RT_PENDING.pop(player, None)
    if pending is not None:
        if pending[0] == step and all(
                int(observation['private']['shed'].get(item, 0)) == int(quantity)
                for item, quantity in pending[1].items()) and all(
                int(pending[1].get(item, 0)) == int(quantity)
                for item, quantity in observation['private']['shed'].items()):
            _RT_REPORT['rt_parity_checks'] += 1
        else:
            _RT_REPORT['rt_parity_errors'] += 1
    result = _RT_PARENT_AGENT(observation, configuration)
    _RT_REPORT.update(getattr(_RT_PARENT_AGENT, 'telemetry', {}))
    return result


agent.telemetry = _RT_REPORT
agent = globals().pop('agent')
'''


if __name__ == "__main__":
    main()
