#!/usr/bin/env python3
"""Build and run the preregistered Pipe7 critical-path rescue candidate."""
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


MARKER = "# SELF-DEVELOPED PIPE7 CRITICAL-PATH RESCUE"


def canonical_bytes(path: str | Path) -> bytes:
    return Path(path).read_bytes().replace(b"\r\n", b"\n")


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def file_sha256(path: str | Path) -> str:
    return sha256_bytes(Path(path).read_bytes())


def build_candidate(parent: str | Path, output: str | Path, expected_parent_sha: str) -> dict:
    parent_bytes = canonical_bytes(parent)
    actual = sha256_bytes(parent_bytes)
    if actual != expected_parent_sha:
        raise ValueError(f"parent SHA-256 mismatch: {actual} != {expected_parent_sha}")
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(parent_bytes + b"\n" + _SUFFIX.lstrip().encode("utf-8"))
    return {
        "parent": str(parent),
        "parent_sha256": actual,
        "output": str(output),
        "output_sha256": file_sha256(output),
    }


def run_games(candidate_path, opponents, seeds):
    from kaggle_environments import make

    rows = []
    started = time.perf_counter()
    for opponent_id, opponent_path in opponents.items():
        for seed in seeds:
            for candidate_first in (True, False):
                with IsolatedFileAgent(candidate_path, startup_timeout=120,
                                       action_timeout=120) as candidate, \
                        IsolatedFileAgent(opponent_path, startup_timeout=120,
                                          action_timeout=120) as opponent:
                    observed_candidate = ObservedAgent(candidate)
                    observed_opponent = ObservedAgent(opponent)
                    agents = ([observed_candidate, observed_opponent] if candidate_first
                              else [observed_opponent, observed_candidate])
                    game_started = time.perf_counter()
                    env = make("kaggriculture", configuration={"seed": seed})
                    env.run(agents)
                    seat = 0 if candidate_first else 1
                    try:
                        telemetry = candidate.telemetry()
                        telemetry_error = None
                    except Exception as exc:
                        telemetry = {}
                        telemetry_error = repr(exc)
                    rows.append({
                        "opponent": opponent_id,
                        "seed": seed,
                        "seat": seat,
                        "candidate_reward": float(env.state[seat].reward or 0.0),
                        "opponent_reward": float(env.state[1 - seat].reward or 0.0),
                        "status": [str(state.status) for state in env.state],
                        "failure": observed_candidate.failure or observed_opponent.failure,
                        "telemetry": telemetry,
                        "telemetry_error": telemetry_error,
                        "action_digest": hashlib.sha256(json.dumps(
                            observed_candidate.actions, sort_keys=True,
                            separators=(",", ":"), allow_nan=False).encode()).hexdigest(),
                        "wall_seconds": time.perf_counter() - game_started,
                    })
    return rows, time.perf_counter() - started


def run_games_reused(agent_path, opponents, seeds):
    """Faster stage runner; any isolated-process failure is a hard card failure."""
    from kaggle_environments import make

    rows = []
    started = time.perf_counter()
    for opponent_id, opponent_path in opponents.items():
        with IsolatedFileAgent(agent_path, startup_timeout=120, action_timeout=120,
                               reload_on_reset=True) as candidate, \
                IsolatedFileAgent(opponent_path, startup_timeout=120, action_timeout=120,
                                  reload_on_reset=True) as opponent:
            for seed in seeds:
                for candidate_first in (True, False):
                    candidate.reset()
                    opponent.reset()
                    observed_candidate = ObservedAgent(candidate)
                    observed_opponent = ObservedAgent(opponent)
                    agents = ([observed_candidate, observed_opponent] if candidate_first
                              else [observed_opponent, observed_candidate])
                    game_started = time.perf_counter()
                    env = make("kaggriculture", configuration={"seed": seed})
                    env.run(agents)
                    seat = 0 if candidate_first else 1
                    rows.append({
                        "opponent": opponent_id,
                        "seed": seed,
                        "seat": seat,
                        "own_reward": float(env.state[seat].reward or 0.0),
                        "opponent_reward": float(env.state[1 - seat].reward or 0.0),
                        "status": [str(state.status) for state in env.state],
                        "failure": observed_candidate.failure or observed_opponent.failure,
                        "telemetry": candidate.telemetry(),
                        "wall_seconds": time.perf_counter() - game_started,
                    })
    return rows, time.perf_counter() - started


def wilson_interval(successes, total, z=1.96):
    if not total:
        return 0.0, 0.0
    p = successes / total
    denominator = 1 + z * z / total
    center = (p + z * z / (2 * total)) / denominator
    margin = z * math.sqrt(p * (1 - p) / total + z * z / (4 * total * total)) / denominator
    return max(0.0, center - margin), min(1.0, center + margin)


def _cluster_summary(rows):
    grouped = {}
    for row in rows:
        grouped.setdefault(row["seed"], []).append(row)
    details = []
    for seed in sorted(grouped):
        items = grouped[seed]
        value = sum(item["outcome"] for item in items) / len(items)
        delta = sum(item["game_margin_delta"] for item in items) / len(items)
        details.append({"seed": seed, "outcome": value,
                        "mean_game_margin_delta": delta, "cells": len(items)})
    values = [item["outcome"] for item in details]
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
        "rows": details,
    }


def summarize_stage(candidate_rows, parent_rows):
    parent = {(row["opponent"], row["seed"], row["seat"]): row
              for row in parent_rows}
    paired = []
    hard_failures = 0
    for candidate in candidate_rows:
        key = (candidate["opponent"], candidate["seed"], candidate["seat"])
        control = parent[key]
        candidate_margin = candidate["own_reward"] - candidate["opponent_reward"]
        parent_margin = control["own_reward"] - control["opponent_reward"]
        delta = candidate_margin - parent_margin
        outcome = 1.0 if delta > 0 else 0.5 if delta == 0 else 0.0
        telemetry = candidate.get("telemetry") or {}
        errors = sum(int(telemetry.get(name, 0)) for name in (
            "cp_shadow_mismatch", "cp_abandoned", "cp_errors",
            "cp_certificate_errors"))
        failure = bool(
            candidate["failure"] or control["failure"] or
            candidate["status"] != ["DONE", "DONE"] or
            control["status"] != ["DONE", "DONE"] or errors)
        hard_failures += int(failure)
        paired.append({
            "opponent": candidate["opponent"], "seed": candidate["seed"],
            "seat": candidate["seat"], "candidate_margin": candidate_margin,
            "parent_margin": parent_margin, "game_margin_delta": delta,
            "outcome": outcome, "hard_failure": failure,
        })
    deltas = sorted(row["game_margin_delta"] for row in paired)
    tail_n = max(1, math.ceil(0.1 * len(deltas))) if deltas else 0
    overall = _cluster_summary(paired)
    strata = {name: _cluster_summary([
        row for row in paired if row["opponent"] == name])
        for name in sorted({row["opponent"] for row in paired})}
    return {
        "metric": "paired game-margin delta = (candidate own-opponent) - (parent own-opponent)",
        "overall": overall,
        "opponents": strata,
        "mean_game_margin_delta": sum(deltas) / len(deltas) if deltas else 0.0,
        "cvar10_game_margin_delta": (
            sum(deltas[:tail_n]) / tail_n if tail_n else 0.0),
        "hard_failures": hard_failures,
        "paired_rows": paired,
    }


def summarize_instrumentation(rows):
    counters = (
        "cp_shadow_calls", "cp_shadow_valid", "cp_shadow_mismatch",
        "cp_zero_slack_options", "cp_certified_options", "cp_commits",
        "cp_changed_steps", "cp_abandoned", "cp_recovery_steps",
        "cp_errors", "cp_certificate_errors",
    )
    summary = {name: sum(int((row.get("telemetry") or {}).get(name, 0))
                         for row in rows) for name in counters}
    summary["rows"] = len(rows)
    summary["failures"] = sum(bool(
        row["failure"] or row["status"] != ["DONE", "DONE"]
    ) for row in rows)
    triggered = {}
    accepted = {}
    for row in rows:
        seed = row["seed"]
        telemetry = row.get("telemetry") or {}
        triggered[seed] = triggered.get(seed, 0) + int(
            telemetry.get("cp_zero_slack_options", 0) > 0)
        accepted[seed] = accepted.get(seed, 0) + int(telemetry.get("cp_commits", 0) > 0)
    summary["eligible_seed_clusters"] = sum(value > 0 for value in triggered.values())
    summary["accepted_seed_clusters"] = sum(value > 0 for value in accepted.values())
    return summary


def resolve_opponents(prereg):
    resolved = {}
    for key, item in prereg["data"]["heterogeneous_opponents"].items():
        path = ROOT / item["path"]
        if not path.is_file():
            raise FileNotFoundError(f"opponent fixture missing: {key}: {path}")
        actual = sha256_bytes(canonical_bytes(path))
        if actual != item["source_sha256"]:
            raise ValueError(f"opponent SHA-256 mismatch: {key}: {actual}")
        resolved[key] = str(path)
    return resolved


def main():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)
    build = sub.add_parser("build")
    build.add_argument("--prereg", default=(
        "src/agent/experiments/prereg/pipe7_critical_path_rescue.json"))
    build.add_argument("--output", required=True)
    instrument = sub.add_parser("instrument")
    instrument.add_argument("--prereg", default=(
        "src/agent/experiments/prereg/pipe7_critical_path_rescue.json"))
    instrument.add_argument("--candidate", required=True)
    instrument.add_argument("--output", default=(
        "src/agent/experiments/results/pipe7_critical_path_rescue/instrumentation.json"))
    stage = sub.add_parser("stage")
    stage.add_argument("--prereg", default=(
        "src/agent/experiments/prereg/pipe7_critical_path_rescue.json"))
    stage.add_argument("--candidate", required=True)
    stage.add_argument("--block", choices=(
        "stage_p_train", "stage_p_validation", "stage_s_holdout"), required=True)
    stage.add_argument("--output", required=True)
    args = parser.parse_args()

    prereg_path = ROOT / args.prereg
    prereg = json.loads(prereg_path.read_text(encoding="utf-8"))
    parent = prereg["controls"]["mechanism_control"]
    if args.command == "build":
        result = build_candidate(ROOT / parent["source"], ROOT / args.output,
                                 parent["source_sha256"])
        print(json.dumps(result, indent=2))
        return

    candidate = ROOT / args.candidate
    source = candidate.read_text(encoding="utf-8")
    marker = source.find(MARKER)
    if marker < 0:
        raise SystemExit("candidate marker missing")
    parent_text = source[:marker].rstrip("\n") + "\n"
    if sha256_bytes(parent_text.encode()) != parent["source_sha256"]:
        raise SystemExit("compiled candidate parent identity mismatch")
    opponents = resolve_opponents(prereg)
    if args.command == "stage":
        seeds = prereg["data"][f"{args.block}_seeds"]
        candidate_rows, candidate_seconds = run_games_reused(
            str(candidate), opponents, seeds)
        parent_path = ROOT / parent["source"]
        parent_rows, parent_seconds = run_games_reused(
            str(parent_path), opponents, seeds)
        document = {
            "schema_version": 1,
            "kind": "pipe7_critical_path_rescue_stage",
            "captured_at": dt.datetime.now(dt.timezone.utc).isoformat(),
            "source": (
                f"python tools/pipe7_critical_path_rescue.py stage "
                f"--prereg {args.prereg} --candidate <sha256:{file_sha256(candidate)}> "
                f"--block {args.block} --output {args.output}"
            ),
            "block": args.block,
            "seeds": seeds,
            "candidate_sha256": file_sha256(candidate),
            "parent_sha256": parent["source_sha256"],
            "opponents": prereg["data"]["heterogeneous_opponents"],
            "wall_seconds": candidate_seconds + parent_seconds,
            "candidate_rows": candidate_rows,
            "parent_rows": parent_rows,
            "summary": summarize_stage(candidate_rows, parent_rows),
        }
        output = ROOT / args.output
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(document["summary"], indent=2))
        return
    seeds = prereg["data"]["instrumentation_seeds"]
    rows, wall_seconds = run_games(str(candidate), opponents, seeds)
    document = {
        "schema_version": 1,
        "kind": "pipe7_critical_path_rescue_instrumentation",
        "captured_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "source": (
            f"python tools/pipe7_critical_path_rescue.py instrument "
            f"--prereg {args.prereg} --candidate <sha256:{file_sha256(candidate)}> "
            f"--output {args.output}"
        ),
        "candidate_sha256": file_sha256(candidate),
        "parent_sha256": parent["source_sha256"],
        "seeds": seeds,
        "opponents": prereg["data"]["heterogeneous_opponents"],
        "summary": summarize_instrumentation(rows),
        "wall_seconds": wall_seconds,
        "rows": rows,
    }
    output = ROOT / args.output
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(document["summary"], indent=2))


_SUFFIX = r'''
# SELF-DEVELOPED PIPE7 CRITICAL-PATH RESCUE
_CP_PARENT = agent
_CP_PLANS = {}
_CP_PREVIOUS = {}
_CP_REPORT = {}
_CP_PRODUCTS = tuple(_PLANNER_NS['PRODUCTS'])
_CP_ANIMALS = _PLANNER_NS['ANIMALS']
_CP_CROPS = _PLANNER_NS['CROPS']
_CP_ACCESS = tuple(_PLANNER_NS['_shed_access_tiles'](10))


def _cp_reset(seat):
    _CP_PLANS.pop(seat, None)
    _CP_PREVIOUS[seat] = -1
    _CP_REPORT.clear()
    _CP_REPORT.update(
        cp_shadow_calls=0, cp_shadow_valid=0, cp_shadow_mismatch=0,
        cp_zero_slack_options=0, cp_certified_options=0, cp_commits=0,
        cp_changed_steps=0, cp_abandoned=0, cp_recovery_steps=0,
        cp_errors=0, cp_certificate_errors=0, cp_max_planning_ms=0.0,
        cp_trigger_steps=[], cp_witnesses=[])


def _cp_clone_schedule(schedule):
    return _PLANNER_NS['_clone_schedule'](schedule)


def _cp_commands(action, n):
    return _PLANNER_NS['_commands'](action, n)


def _cp_physical(obs):
    return _PLANNER_NS['physical_state'](obs)


def _cp_return(pos):
    return _PLANNER_NS['_return'](pos)


def _cp_validate_market(action):
    market = action.get('market', [])
    return isinstance(market, list) and len(market) <= 10 and all(
        isinstance(order, list) and len(order) == 3 and
        order[0] == 'SELL' and order[1] in _CP_PRODUCTS and
        type(order[2]) is int and order[2] >= 0
        for order in market)


def _cp_simulate(obs, config, schedule, final_liquidate=False, detailed=False):
    step = int(obs['step'])
    if step < 696 or step + len(schedule) - 1 != 718 or not schedule:
        raise ValueError('critical-path simulation requires current step through 718')
    if any(not _cp_validate_market(action) for action in schedule):
        raise ValueError('unsupported non-SELL market continuation')
    farm0, private0 = _cp_physical(obs)
    farm, private = _PLANNER_NS['_clone_state'](farm0, private0)
    n = 1 + len(farm['hands'])
    if len(private['inventories']) != n or n > 32:
        raise ValueError('invalid worker inventory shape')
    deposited = [dict() for _ in range(n)]
    sold = {}
    states = []
    rows = []
    executed = _cp_clone_schedule(schedule)
    overflow = 0
    for offset, action in enumerate(executed):
        turn = step + offset
        if detailed:
            states.append(_PLANNER_NS['_clone_state'](farm, private))
        if turn == 718 and final_liquidate:
            action = _parent_liquidate(farm, private, obs['market']['prices'])
            executed[offset] = action
        commands = _cp_commands(action, n)
        demand = {}
        for command in commands:
            if command and command[0] == 'PLANT':
                demand[command[1]] = demand.get(command[1], 0) + 1
        blocked = {item for item, count in demand.items()
                   if count > private['seeds'].get(item, 0)}
        for actor, command in enumerate(commands):
            if command[0] == 'PLANT' and command[1] in blocked:
                command = ['PASS']
            inv = private['inventories'][actor]
            before_inv = dict(inv)
            before_shed = dict(private['shed'])
            _PLANNER_NS['_apply_unit_action'](
                farm, private, actor, command, 10, turn // 24, 24, 100)
            delta = {item: amount - before_shed.get(item, 0)
                     for item, amount in private['shed'].items()
                     if amount > before_shed.get(item, 0)}
            for item, amount in delta.items():
                deposited[actor][item] = deposited[actor].get(item, 0) + amount
            if command[0] == 'DROP':
                overflow += sum(max(0, amount - inv.get(item, 0) - delta.get(item, 0))
                                for item, amount in before_inv.items())
        pre_market = dict(private['shed'])
        for _op, item, requested in action.get('market', []):
            quantity = min(max(0, requested), private['shed'].get(item, 0), 99999)
            if quantity:
                private['shed'][item] -= quantity
                sold[item] = sold.get(item, 0) + quantity
        _PLANNER_NS['_decay_plants'](farm, turn)
        rows.append({
            'pre_market_shed': pre_market,
            'post_market_shed': dict(private['shed']),
            'deposited_by_actor': [dict(value) for value in deposited],
            'sold': dict(sold),
        })
    if detailed:
        states.append(_PLANNER_NS['_clone_state'](farm, private))
    return {'rows': rows, 'states': states, 'actions': executed,
            'overflow_units': overflow, 'farm': farm, 'private': private,
            'sold': sold}


def _cp_shadow(obs, config, current_action):
    _CP_REPORT['cp_shadow_calls'] += 1
    seat = int(obs['player'])
    step = int(obs['step'])
    chassis = _IMPL.chassis
    state = chassis.players.get(seat)
    if not state or state.get('last_step') != step or state.get('route') != 2:
        return None
    if state.get('pending') or not _cp_validate_market(current_action):
        return None
    shadow = copy.copy(chassis)
    shadow.players = copy.deepcopy(chassis.players)
    shadow.diagnostics = {key: 0 for key in chassis.diagnostics}
    projected = copy.deepcopy(obs)
    baseline = [copy.deepcopy(current_action)]
    run = _cp_simulate(projected, config,
                       [current_action] + [copy.deepcopy(current_action)
                                           for _ in range(718 - step)],
                       detailed=False)
    # The first-state transition above used placeholder future actions; retain
    # only its first resulting row/state by running a one-step compatible tail.
    farm0, private0 = _cp_physical(projected)
    farm, private = _PLANNER_NS['_clone_state'](farm0, private0)
    one = _cp_simulate(projected, config,
                       [current_action] + [{'farmer':['PASS'],'hands':[], 'market':[]}
                                           for _ in range(718 - step)],
                       detailed=True)
    projected['farms'][seat] = one['states'][1][0]
    projected['farms'][seat]['money'] = obs['farms'][seat]['money']
    projected['private'] = one['states'][1][1]
    for turn in range(step + 1, 719):
        projected['step'] = turn
        projected['day'] = turn // 24
        projected['hour'] = turn % 24
        action = shadow.act(projected, config)
        if turn == 718:
            action = _parent_liquidate(projected['farms'][seat], projected['private'],
                                       projected['market']['prices'])
        if any(shadow.diagnostics.values()) or not _cp_validate_market(action):
            return None
        baseline.append(action)
        tail = [action] + [{'farmer':['PASS'], 'hands':[], 'market':[]}
                           for _ in range(718 - turn)]
        advanced = _cp_simulate(projected, config, tail, detailed=True)
        projected['farms'][seat] = advanced['states'][1][0]
        projected['farms'][seat]['money'] = obs['farms'][seat]['money']
        projected['private'] = advanced['states'][1][1]
    _CP_REPORT['cp_shadow_valid'] += 1
    return baseline


def _cp_resource_options(obs):
    step = int(obs['step'])
    remaining = 719 - step
    farm, private = _cp_physical(obs)
    positions = [farm['farmer'], *farm['hands']]
    prices = obs['market']['prices']
    options = []
    for actor, (position, inventory) in enumerate(zip(positions, private['inventories'])):
        route = _cp_return(tuple(position))
        units = sum(max(0, int(value)) for value in inventory.values())
        value = sum(max(0, int(value)) * int(prices.get(item, 0))
                    for item, value in inventory.items())
        if units and len(route) == remaining:
            options.append((value, units, actor, route, 'carried', dict(inventory)))
        for y, row in enumerate(farm['tiles']):
            for x, tile in enumerate(row):
                if not isinstance(tile, dict):
                    continue
                resources = []
                if tile.get('yield_units', 0) > 0:
                    if 'animal' in tile:
                        item = _CP_ANIMALS[tile['animal']]['product']
                        resources.append((['HARVEST'], item, int(tile['yield_units'])))
                    elif tile.get('kind') == 'PLANT':
                        crop = tile.get('crop')
                        age = step // 24 - int(tile.get('planted_day', step // 24))
                        if crop in _CP_CROPS and age >= _CP_CROPS[crop]['first_yield_day']:
                            resources.append((['HARVEST'], crop, int(tile['yield_units'])))
                if tile.get('fertilizer_available') and 'animal' in tile:
                    resources.append((['COLLECT_FERTILIZER'], 'FERTILIZER', 1))
                for command, item, quantity in resources:
                    route = (_PLANNER_NS['_walk'](tuple(position), (x, y)) +
                             [command] + _cp_return((x, y)))
                    if quantity > 0 and len(route) == remaining:
                        options.append((int(prices.get(item, 0)) * quantity,
                                        quantity, actor, route, item,
                                        {item: quantity}))
    options.sort(key=lambda value: (-value[0], -value[1], value[2],
                                    json.dumps(value[3], separators=(',', ':'))))
    return options


def _cp_candidate(obs, config, baseline, option):
    value, units, actor, route, kind, resource = option
    trial = _cp_clone_schedule(baseline)
    n = 1 + len(_cp_physical(obs)[0]['hands'])
    for index, command in enumerate(route):
        if actor == 0:
            trial[index]['farmer'] = command
        else:
            trial[index].setdefault('hands', [])
            while len(trial[index]['hands']) < n - 1:
                trial[index]['hands'].append(['PASS'])
            trial[index]['hands'][actor - 1] = command
    base = _cp_simulate(obs, config, baseline, detailed=True)
    candidate = _cp_simulate(obs, config, trial, final_liquidate=True, detailed=True)
    if not _PLANNER_NS['dominates'](candidate, base):
        return None
    base_dep = base['rows'][-1]['deposited_by_actor'][actor]
    new_dep = candidate['rows'][-1]['deposited_by_actor'][actor]
    gain = {item: new_dep.get(item, 0) - base_dep.get(item, 0)
            for item in set(base_dep) | set(new_dep)}
    gain = {item: amount for item, amount in gain.items() if amount > 0}
    if not gain:
        return None
    return {
        'accepted': True, 'step': int(obs['step']), 'actor': actor,
        'actions': candidate['actions'], 'baseline': _cp_clone_schedule(baseline),
        'expected_states': candidate['states'][:-1], 'deviated': False,
        'abandoned': False, 'witness': {'kind': kind, 'resource': resource,
        'gain': gain, 'value': value, 'units': units,
        'baseline_overflow': base['overflow_units'],
        'candidate_overflow': candidate['overflow_units']}
    }


def _cp_recover(obs, parent_action, plan):
    _CP_REPORT['cp_recovery_steps'] += 1
    farm, private = _cp_physical(obs)
    positions = [farm['farmer'], *farm['hands']]
    commands = []
    for position, inventory in zip(positions, private['inventories']):
        if any(value > 0 for value in inventory.values()):
            route = _cp_return(tuple(position))
            commands.append(route[0] if len(route) <= 719 - int(obs['step']) else ['PASS'])
        else:
            commands.append(['PASS'])
    return {'farmer': commands[0], 'hands': commands[1:],
            'market': copy.deepcopy(parent_action.get('market', []))}


def agent(observation, configuration=None):
    begun = _PLANNER_NS['perf_counter']()
    parent_action = _CP_PARENT(observation, configuration)
    try:
        seat = int(observation['player'])
        step = int(observation['step'])
        previous = _CP_PREVIOUS.get(seat, -1)
        if step == 0 or step <= previous:
            _cp_reset(seat)
        _CP_PREVIOUS[seat] = step
        plan = _CP_PLANS.get(seat)
        if plan and plan.get('accepted') and plan['step'] <= step <= 718:
            index = step - plan['step']
            expected = plan['expected_states'][index]
            if _cp_physical(observation) != expected:
                if not plan.get('abandoned'):
                    _CP_REPORT['cp_abandoned'] += 1
                plan['abandoned'] = True
            if plan.get('abandoned'):
                return _cp_recover(observation, parent_action, plan) if plan.get('deviated') else parent_action
            result = copy.deepcopy(plan['actions'][index])
            if step == 718:
                farm, private = _cp_physical(observation)
                result = _parent_liquidate(farm, private, observation['market']['prices'])
            n = 1 + len(_cp_physical(observation)[0]['hands'])
            if _cp_commands(result, n) != _cp_commands(parent_action, n):
                plan['deviated'] = True
                _CP_REPORT['cp_changed_steps'] += 1
            return result
        standard = configuration is None or all(configuration.get(key, value) == value for key, value in (
            ('boardSize', 10), ('turnsPerDay', 24), ('episodeSteps', 720),
            ('shedCapacity', 100), ('maxMarketOrdersPerTurn', 10)))
        if not standard or not 696 <= step <= 711:
            return parent_action
        options = _cp_resource_options(observation)
        _CP_REPORT['cp_zero_slack_options'] += len(options)
        if not options:
            return parent_action
        baseline = _cp_shadow(observation, configuration, parent_action)
        if baseline is None:
            return parent_action
        for option in options:
            plan = _cp_candidate(observation, configuration, baseline, option)
            if plan is None:
                continue
            _CP_REPORT['cp_certified_options'] += 1
            _CP_REPORT['cp_commits'] += 1
            _CP_REPORT['cp_trigger_steps'].append(step)
            _CP_REPORT['cp_witnesses'].append(copy.deepcopy(plan['witness']))
            _CP_PLANS[seat] = plan
            result = copy.deepcopy(plan['actions'][0])
            n = 1 + len(_cp_physical(observation)[0]['hands'])
            if _cp_commands(result, n) != _cp_commands(parent_action, n):
                plan['deviated'] = True
                _CP_REPORT['cp_changed_steps'] += 1
            return result
    except Exception:
        _CP_REPORT['cp_errors'] = _CP_REPORT.get('cp_errors', 0) + 1
    finally:
        _CP_REPORT['cp_max_planning_ms'] = max(
            _CP_REPORT.get('cp_max_planning_ms', 0.0),
            (_PLANNER_NS['perf_counter']() - begun) * 1000)
        _CP_REPORT.update(getattr(_CP_PARENT, 'telemetry', {}))
    return parent_action


agent.telemetry = _CP_REPORT
agent = globals().pop('agent')
'''


if __name__ == "__main__":
    main()
