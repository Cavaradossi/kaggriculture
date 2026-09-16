#!/usr/bin/env python3
"""Build and evaluate the preregistered Pipe7 joint terminal assignment."""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import math
import sys
import time
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.isolated_file_agent import IsolatedFileAgent, ObservedAgent  # noqa: E402


MARKER = "# SELF-DEVELOPED PIPE7 JOINT TERMINAL ASSIGNMENT"


def canonical_bytes(path: str | Path) -> bytes:
    return Path(path).read_bytes().replace(b"\r\n", b"\n")


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def file_sha256(path: str | Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def build_candidate(parent: str | Path, output: str | Path, expected_sha: str) -> dict:
    parent_bytes = canonical_bytes(parent)
    actual = sha256_bytes(parent_bytes)
    if actual != expected_sha:
        raise ValueError(f"parent SHA-256 mismatch: {actual} != {expected_sha}")
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(parent_bytes + b"\n" + _SUFFIX.lstrip().encode("utf-8"))
    return {
        "parent_sha256": actual,
        "candidate_sha256": file_sha256(output),
        "output": str(output),
    }


def resolve_opponents(prereg: dict) -> dict[str, str]:
    result = {}
    for name, item in prereg["data"]["heterogeneous_opponents"].items():
        path = ROOT / item["path"]
        actual = sha256_bytes(canonical_bytes(path))
        if actual != item["source_sha256"]:
            raise ValueError(f"opponent SHA-256 mismatch: {name}: {actual}")
        result[name] = str(path)
    return result


def run_games(agent_path: Path, opponents: dict[str, str], seeds: list[int]) -> tuple[list, float]:
    from kaggle_environments import make

    rows = []
    begun = time.perf_counter()
    for opponent_name, opponent_path in opponents.items():
        with IsolatedFileAgent(agent_path, startup_timeout=120, action_timeout=120,
                               reload_on_reset=True) as candidate, \
                IsolatedFileAgent(opponent_path, startup_timeout=120, action_timeout=120,
                                  reload_on_reset=True) as opponent:
            for seed in seeds:
                for first in (True, False):
                    candidate.reset()
                    opponent.reset()
                    observed_candidate = ObservedAgent(candidate)
                    observed_opponent = ObservedAgent(opponent)
                    agents = ([observed_candidate, observed_opponent] if first
                              else [observed_opponent, observed_candidate])
                    game_begun = time.perf_counter()
                    env = make("kaggriculture", configuration={"seed": seed})
                    env.run(agents)
                    seat = 0 if first else 1
                    rows.append({
                        "opponent": opponent_name,
                        "seed": seed,
                        "seat": seat,
                        "own_reward": float(env.state[seat].reward or 0.0),
                        "opponent_reward": float(env.state[1 - seat].reward or 0.0),
                        "status": [str(value.status) for value in env.state],
                        "failure": observed_candidate.failure or observed_opponent.failure,
                        "telemetry": candidate.telemetry(),
                        "wall_seconds": time.perf_counter() - game_begun,
                    })
    return rows, time.perf_counter() - begun


def summarize_instrumentation(rows: list[dict]) -> dict:
    counters = (
        "jt_calls", "jt_parent_plan_accepted", "jt_legal_schedules",
        "jt_simulations", "jt_certified", "jt_accepted", "jt_errors",
        "jt_abandoned", "jt_recovery_steps", "jt_timeout_declines",
    )
    summary = {name: sum(int((row.get("telemetry") or {}).get(name, 0))
                         for row in rows) for name in counters}
    summary["games"] = len(rows)
    summary["hard_failures"] = sum(bool(
        row["failure"] or row["status"] != ["DONE", "DONE"] or
        int((row.get("telemetry") or {}).get("jt_errors", 0))
    ) for row in rows)
    eligible = {}
    accepted = {}
    for row in rows:
        telemetry = row.get("telemetry") or {}
        seed = row["seed"]
        eligible[seed] = eligible.get(seed, False) or bool(telemetry.get("jt_legal_schedules"))
        accepted[seed] = accepted.get(seed, False) or bool(telemetry.get("jt_accepted"))
    summary["eligible_seed_clusters"] = sum(eligible.values())
    summary["accepted_seed_clusters"] = sum(accepted.values())
    maxima = [float((row.get("telemetry") or {}).get("jt_max_ms", 0.0)) for row in rows]
    summary["max_planning_ms"] = max(maxima, default=0.0)
    return summary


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
    values = []
    for items in groups.values():
        values.append(sum(item["outcome"] for item in items) / len(items))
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
            int((candidate.get("telemetry") or {}).get("jt_errors", 0))
        )
        hard_failures += int(failure)
        paired.append({
            "opponent": candidate["opponent"], "seed": candidate["seed"],
            "seat": candidate["seat"], "candidate_margin": candidate_margin,
            "parent_margin": parent_margin, "game_margin_delta": delta,
            "outcome": outcome, "hard_failure": failure,
        })
    deltas = sorted(row["game_margin_delta"] for row in paired)
    tail_n = max(1, math.ceil(0.1 * len(deltas))) if deltas else 0
    return {
        "metric": "(candidate own-opponent) - (parent own-opponent)",
        "overall": cluster_summary(paired),
        "opponents": {name: cluster_summary([row for row in paired if row["opponent"] == name])
                      for name in sorted({row["opponent"] for row in paired})},
        "mean_game_margin_delta": sum(deltas) / len(deltas) if deltas else 0.0,
        "cvar10_game_margin_delta": sum(deltas[:tail_n]) / tail_n if tail_n else 0.0,
        "hard_failures": hard_failures,
        "paired_rows": paired,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)
    build = sub.add_parser("build")
    build.add_argument("--prereg", default="src/agent/experiments/prereg/pipe7_joint_terminal_assignment.json")
    build.add_argument("--output", required=True)
    instrument = sub.add_parser("instrument")
    instrument.add_argument("--prereg", default="src/agent/experiments/prereg/pipe7_joint_terminal_assignment.json")
    instrument.add_argument("--candidate", required=True)
    instrument.add_argument("--output", default="src/agent/experiments/results/pipe7_joint_terminal_assignment/instrumentation.json")
    stage = sub.add_parser("stage")
    stage.add_argument("--prereg", default="src/agent/experiments/prereg/pipe7_joint_terminal_assignment.json")
    stage.add_argument("--candidate", required=True)
    stage.add_argument("--block", choices=("stage_p_train", "stage_p_validation", "stage_s_holdout"), required=True)
    stage.add_argument("--output", required=True)
    args = parser.parse_args()

    prereg = json.loads((ROOT / args.prereg).read_text(encoding="utf-8"))
    parent = prereg["controls"]["mechanism_control"]
    if args.command == "build":
        print(json.dumps(build_candidate(ROOT / parent["source"], ROOT / args.output,
                                         parent["source_sha256"]), indent=2))
        return
    candidate = ROOT / args.candidate
    source = candidate.read_text(encoding="utf-8")
    marker = source.find(MARKER)
    if marker < 0:
        raise SystemExit("candidate marker missing")
    parent_text = source[:marker].rstrip("\n") + "\n"
    if sha256_bytes(parent_text.encode()) != parent["source_sha256"]:
        raise SystemExit("compiled parent identity mismatch")
    opponents = resolve_opponents(prereg)
    if args.command == "instrument":
        seeds = prereg["data"]["instrumentation_seeds"]
        rows, elapsed = run_games(candidate, opponents, seeds)
        summary = summarize_instrumentation(rows)
        kind = "pipe7_joint_terminal_assignment_instrumentation"
        document = {"schema_version": 1, "kind": kind,
                    "captured_at": dt.datetime.now(dt.timezone.utc).isoformat(),
                    "source": f"python tools/pipe7_joint_terminal_assignment.py instrument --candidate <sha256:{file_sha256(candidate)}>",
                    "candidate_sha256": file_sha256(candidate),
                    "parent_sha256": parent["source_sha256"], "seeds": seeds,
                    "opponents": prereg["data"]["heterogeneous_opponents"],
                    "wall_seconds": elapsed, "summary": summary, "rows": rows}
    else:
        seeds = prereg["data"][f"{args.block}_seeds"]
        candidate_rows, candidate_elapsed = run_games(candidate, opponents, seeds)
        parent_rows, parent_elapsed = run_games(ROOT / parent["source"], opponents, seeds)
        summary = summarize_stage(candidate_rows, parent_rows)
        kind = "pipe7_joint_terminal_assignment_stage"
        document = {"schema_version": 1, "kind": kind,
                    "captured_at": dt.datetime.now(dt.timezone.utc).isoformat(),
                    "source": f"python tools/pipe7_joint_terminal_assignment.py stage --candidate <sha256:{file_sha256(candidate)}> --block {args.block}",
                    "block": args.block, "candidate_sha256": file_sha256(candidate),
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
# SELF-DEVELOPED PIPE7 JOINT TERMINAL ASSIGNMENT
_JT_ORIGINAL_PLAN_TERMINAL = _PLANNER_NS['plan_terminal']
_JT_PRODUCTS = tuple(_PLANNER_NS['PRODUCTS'])
_JT_REPORT = dict(
    jt_calls=0, jt_parent_plan_accepted=0, jt_legal_schedules=0,
    jt_simulations=0, jt_certified=0, jt_accepted=0, jt_errors=0,
    jt_abandoned=0, jt_recovery_steps=0, jt_timeout_declines=0,
    jt_max_ms=0.0, jt_witnesses=[])


def _jt_commands(schedule, actor, route, n):
    trial = _PLANNER_NS['_clone_schedule'](schedule)
    for index, command in enumerate(route):
        if actor == 0:
            trial[index]['farmer'] = list(command)
        else:
            trial[index].setdefault('hands', [])
            while len(trial[index]['hands']) < n - 1:
                trial[index]['hands'].append(['PASS'])
            trial[index]['hands'][actor - 1] = list(command)
    return trial


def _jt_bundles(obs):
    farm, private = _PLANNER_NS['physical_state'](obs)
    prices = obs['market']['prices']
    result = []
    for y, row in enumerate(farm['tiles']):
        for x, tile in enumerate(row):
            if not isinstance(tile, dict):
                continue
            operations = []
            resources = {}
            if int(tile.get('yield_units', 0)) > 0:
                item = None
                if 'animal' in tile:
                    item = _PLANNER_NS['ANIMALS'][tile['animal']]['product']
                elif tile.get('kind') == 'PLANT':
                    crop = tile.get('crop')
                    age = 712 // 24 - int(tile.get('planted_day', 712 // 24))
                    if crop in _PLANNER_NS['CROPS'] and age >= _PLANNER_NS['CROPS'][crop]['first_yield_day']:
                        item = crop
                if item:
                    operations.append(['HARVEST'])
                    resources[item] = resources.get(item, 0) + int(tile['yield_units'])
            if tile.get('fertilizer_available') and 'animal' in tile:
                operations.append(['COLLECT_FERTILIZER'])
                resources['FERTILIZER'] = resources.get('FERTILIZER', 0) + 1
            if operations:
                value = sum(int(prices.get(item, 0)) * quantity
                            for item, quantity in resources.items())
                result.append({'xy': (x, y), 'operations': operations,
                               'resources': resources, 'value': value})
    result.sort(key=lambda item: (-item['value'], item['xy'],
                                  tuple(tuple(op) for op in item['operations'])))
    return result


def _jt_routes(obs):
    farm, _ = _PLANNER_NS['physical_state'](obs)
    positions = [tuple(farm['farmer']), *map(tuple, farm['hands'])]
    options = {}
    for actor, position in enumerate(positions):
        actor_options = []
        for bundle in _jt_bundles(obs):
            route = (_PLANNER_NS['_walk'](position, bundle['xy']) +
                     [list(op) for op in bundle['operations']] +
                     _PLANNER_NS['_return'](bundle['xy']))
            if len(route) <= 7:
                route += [['PASS']] * (7 - len(route))
                actor_options.append((bundle, route))
        options[actor] = actor_options
    return options


def _jt_acquired(run):
    result = {}
    for event in run.get('events', []):
        if 'acquired' not in event:
            continue
        actor = int(event['actor'])
        dst = result.setdefault(actor, {})
        for item, quantity in event['acquired'].items():
            dst[item] = dst.get(item, 0) + int(quantity)
    return result


def _jt_certify(base, candidate, participants):
    if candidate['overflow_units'] > base['overflow_units']:
        return None
    base_sold = base.get('sold', {})
    candidate_sold = candidate.get('sold', {})
    delta = {item: int(candidate_sold.get(item, 0)) - int(base_sold.get(item, 0))
             for item in _JT_PRODUCTS}
    if any(value < 0 for value in delta.values()) or not any(value > 0 for value in delta.values()):
        return None
    before = _jt_acquired(base)
    after = _jt_acquired(candidate)
    actors = set(before) | set(after)
    if any(before.get(actor, {}) != after.get(actor, {})
           for actor in actors if actor not in participants):
        return None
    return delta


def _jt_plan_terminal(obs, config, baseline_remaining, **kwargs):
    begun = _PLANNER_NS['perf_counter']()
    parent_plan = _JT_ORIGINAL_PLAN_TERMINAL(obs, config, baseline_remaining, **kwargs)
    try:
        _JT_REPORT['jt_calls'] += 1
        if int(obs['step']) == 0:
            for key in tuple(_JT_REPORT):
                _JT_REPORT[key] = [] if key == 'jt_witnesses' else 0.0 if key == 'jt_max_ms' else 0
        parent_actions = (parent_plan.get('actions') if parent_plan.get('accepted')
                          else _PLANNER_NS['_clone_schedule'](baseline_remaining))
        if parent_plan.get('accepted'):
            _JT_REPORT['jt_parent_plan_accepted'] += 1
        base = _PLANNER_NS['simulate'](
            obs, config, parent_actions, final_liquidate=True, detailed=True)
        n = len(base['private']['inventories'])
        options = _jt_routes(obs)
        pending = []
        for first in range(n):
            for second in range(first + 1, n):
                for left, left_route in options.get(first, []):
                    for right, right_route in options.get(second, []):
                        if left['xy'] == right['xy']:
                            continue
                        trial = _jt_commands(parent_actions, first, left_route, n)
                        trial = _jt_commands(trial, second, right_route, n)
                        if trial == parent_actions:
                            continue
                        key = (-(left['value'] + right['value']), first, second,
                               left['xy'], right['xy'], repr(trial))
                        pending.append((key, first, second, left, right, trial))
        pending.sort(key=lambda value: value[0])
        _JT_REPORT['jt_legal_schedules'] += len(pending)
        winners = []
        for _, first, second, left, right, trial in pending[:96]:
            if (_PLANNER_NS['perf_counter']() - begun) * 1000.0 >= 80.0:
                _JT_REPORT['jt_timeout_declines'] += 1
                break
            evaluated = _PLANNER_NS['simulate'](
                obs, config, trial, final_liquidate=True, detailed=True)
            _JT_REPORT['jt_simulations'] += 1
            delta = _jt_certify(base, evaluated, {first, second})
            if delta is None:
                continue
            _JT_REPORT['jt_certified'] += 1
            gain_units = sum(delta.values())
            gain_value = sum(delta[item] * int(obs['market']['prices'].get(item, 0))
                             for item in _JT_PRODUCTS)
            changed = sum(
                _PLANNER_NS['_commands'](new, n) != _PLANNER_NS['_commands'](old, n)
                for new, old in zip(evaluated['actions'], parent_actions))
            key = (-gain_units, -gain_value, changed, first, second,
                   left['xy'], right['xy'], repr(evaluated['actions']))
            winners.append((key, evaluated, delta, first, second, left, right, changed))
        if not winners:
            return parent_plan
        winners.sort(key=lambda value: value[0])
        _, best, delta, first, second, left, right, changed = winners[0]
        guard_baseline = (parent_plan.get('baseline') if parent_plan.get('accepted')
                          else _PLANNER_NS['_clone_schedule'](baseline_remaining))
        witness = {'workers': [first, second], 'targets': [left['xy'], right['xy']],
                   'sold_unit_delta': delta, 'changed_worker_steps': changed,
                   'baseline_overflow': base['overflow_units'],
                   'candidate_overflow': best['overflow_units']}
        result = dict(parent_plan)
        result.update(accepted=True, reason='joint terminal assignment dominance',
                      actions=best['actions'], baseline=guard_baseline,
                      expected_states=best['states'][:-1], abandoned=False,
                      deviated=False, joint_parent_actions=parent_actions,
                      joint_witness=witness,
                      certificate={'sold_unit_delta': delta,
                                   'baseline_overflow': base['overflow_units'],
                                   'candidate_overflow': best['overflow_units'],
                                   'complete_wrapper_parent': True})
        _JT_REPORT['jt_accepted'] += 1
        _JT_REPORT['jt_witnesses'].append(witness)
        return result
    except Exception:
        _JT_REPORT['jt_errors'] += 1
        return parent_plan
    finally:
        elapsed = (_PLANNER_NS['perf_counter']() - begun) * 1000.0
        _JT_REPORT['jt_max_ms'] = max(float(_JT_REPORT.get('jt_max_ms', 0.0)), elapsed)


_PLANNER_NS['plan_terminal'] = _jt_plan_terminal
_JT_PARENT_TERMINAL_ACTION = _PLANNER_NS['terminal_action']


def _jt_terminal_action(obs, config, parent_action, plan):
    was_abandoned = bool(plan.get('abandoned')) if plan else False
    result = _JT_PARENT_TERMINAL_ACTION(obs, config, parent_action, plan)
    if plan and plan.get('joint_witness'):
        if plan.get('abandoned') and not was_abandoned:
            _JT_REPORT['jt_abandoned'] += 1
        _JT_REPORT['jt_recovery_steps'] += int(bool(plan.get('recovery_steps')))
    return result


_PLANNER_NS['terminal_action'] = _jt_terminal_action
_JT_PARENT_AGENT = agent


def agent(observation, configuration=None):
    action = _JT_PARENT_AGENT(observation, configuration)
    _JT_REPORT.update(getattr(_JT_PARENT_AGENT, 'telemetry', {}))
    return action


agent.telemetry = _JT_REPORT
agent = globals().pop('agent')
'''


if __name__ == "__main__":
    main()
