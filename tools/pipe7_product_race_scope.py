#!/usr/bin/env python3
"""Build and evaluate product-scoped EXP283 sale-race escalation."""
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


MARKER = "# SELF-DEVELOPED PIPE7 PRODUCT RACE SCOPE"


def build_candidate(parent: Path, output: Path, expected_sha: str) -> dict:
    parent_bytes = common.canonical_bytes(parent)
    actual = common.sha256_bytes(parent_bytes)
    if actual != expected_sha:
        raise ValueError(f"parent SHA-256 mismatch: {actual} != {expected_sha}")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(parent_bytes + b"\n" + _SUFFIX.lstrip().encode("utf-8"))
    return {"parent_sha256": actual, "candidate_sha256": common.file_sha256(output),
            "output": str(output)}


def market_for(action: dict, item: str) -> list[list]:
    return [list(order) for order in (action.get("market") or [])
            if len(order) > 1 and order[1] == item]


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
                    agents = ([shadow, observed_opponent] if first
                              else [observed_opponent, shadow])
                    env = make("kaggriculture", configuration={"seed": seed})
                    env.run(agents)
                    telemetry = candidate.telemetry()
                    evidenced_parity = True
                    scoped_differences = 0
                    invalid_differences = []
                    for event in telemetry.get("ps_scope_events", []):
                        step = int(event["step"])
                        if step >= len(shadow.actions):
                            evidenced_parity = False
                            invalid_differences.append({"step": step, "reason": "missing action"})
                            continue
                        candidate_action = shadow.actions[step]
                        parent_action = shadow.parent_actions[step]
                        evidenced = set(event["evidenced_products"])
                        for item in evidenced:
                            if market_for(candidate_action, item) != market_for(parent_action, item):
                                evidenced_parity = False
                                invalid_differences.append({"step": step, "item": item,
                                                            "reason": "evidenced product differs"})
                        if candidate_action != parent_action:
                            changed_products = {
                                order[1] for action in (candidate_action, parent_action)
                                for order in (action.get("market") or [])
                                if len(order) > 1
                            }
                            if changed_products & evidenced:
                                evidenced_parity = False
                            else:
                                scoped_differences += 1
                    rows.append({
                        "opponent": opponent_name, "seed": seed,
                        "seat": 0 if first else 1,
                        "status": [str(value.status) for value in env.state],
                        "failure": shadow.failure or observed_opponent.failure,
                        "candidate_steps": len(shadow.actions),
                        "shadow_parent_steps": len(shadow.parent_actions),
                        "same_protocol_action_differences": sum(
                            left != right for left, right in
                            zip(shadow.actions, shadow.parent_actions)),
                        "scoped_differences": scoped_differences,
                        "evidenced_product_parity": evidenced_parity,
                        "invalid_differences": invalid_differences,
                        "telemetry": telemetry,
                    })
    return rows, time.perf_counter() - begun


def summarize_instrumentation(rows: list[dict]) -> dict:
    telemetry = [row.get("telemetry") or {} for row in rows]
    lost_by_seed = {}
    diff_by_seed = {}
    for row in rows:
        seed = row["seed"]
        lost_by_seed[seed] = lost_by_seed.get(seed, False) or bool(
            (row.get("telemetry") or {}).get("ps_lost_events", 0))
        diff_by_seed[seed] = diff_by_seed.get(seed, False) or bool(
            row.get("same_protocol_action_differences", 0))
    return {
        "games": len(rows),
        "done_done": sum(row["status"] == ["DONE", "DONE"] for row in rows),
        "hard_failures": sum(bool(row["failure"]) or row["status"] != ["DONE", "DONE"]
                             for row in rows),
        "parent_race_lost_events": sum(int(row.get("race_lost_races", 0))
                                       for row in telemetry),
        "candidate_lost_events": sum(int(row.get("ps_lost_events", 0))
                                     for row in telemetry),
        "scope_events": sum(len(row.get("ps_scope_events", [])) for row in telemetry),
        "same_protocol_action_differences": sum(
            int(row.get("same_protocol_action_differences", 0)) for row in rows),
        "scoped_differences": sum(int(row.get("scoped_differences", 0)) for row in rows),
        "evidenced_product_parity_failures": sum(
            not row.get("evidenced_product_parity", False) for row in rows),
        "ps_errors": sum(int(row.get("ps_errors", 0)) for row in telemetry),
        "lost_race_seed_clusters": sum(lost_by_seed.values()),
        "behavior_different_seed_clusters": sum(diff_by_seed.values()),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)
    build = sub.add_parser("build")
    build.add_argument("--prereg", default="src/agent/experiments/prereg/pipe7_product_race_scope.json")
    build.add_argument("--output", required=True)
    instrument = sub.add_parser("instrument")
    instrument.add_argument("--prereg", default="src/agent/experiments/prereg/pipe7_product_race_scope.json")
    instrument.add_argument("--candidate", required=True)
    instrument.add_argument("--output", default="src/agent/experiments/results/pipe7_product_race_scope/instrumentation.json")
    stage = sub.add_parser("stage")
    stage.add_argument("--prereg", default="src/agent/experiments/prereg/pipe7_product_race_scope.json")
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
    source = candidate.read_text(encoding="utf-8")
    marker = source.find(MARKER)
    if marker < 0 or common.sha256_bytes((source[:marker].rstrip("\n") + "\n").encode()) != parent["source_sha256"]:
        raise SystemExit("candidate parent identity mismatch")
    opponents = common.resolve_opponents(prereg)
    if args.command == "instrument":
        seeds = prereg["data"]["instrumentation_seeds"]
        rows, elapsed = run_instrumentation(candidate, parent_path, opponents, seeds)
        summary = summarize_instrumentation(rows)
        document = {"schema_version": 1, "kind": "pipe7_product_race_scope_instrumentation",
                    "captured_at": dt.datetime.now(dt.timezone.utc).isoformat(),
                    "source": f"python tools/pipe7_product_race_scope.py instrument --candidate <sha256:{common.file_sha256(candidate)}>",
                    "candidate_sha256": common.file_sha256(candidate),
                    "parent_sha256": parent["source_sha256"], "seeds": seeds,
                    "opponents": prereg["data"]["heterogeneous_opponents"],
                    "wall_seconds": elapsed, "summary": summary, "rows": rows}
    else:
        seeds = prereg["data"][f"{args.block}_seeds"]
        candidate_rows, candidate_elapsed = common.run_games(candidate, opponents, seeds)
        parent_rows, parent_elapsed = common.run_games(parent_path, opponents, seeds)
        summary = common.summarize_stage(candidate_rows, parent_rows)
        document = {"schema_version": 1, "kind": "pipe7_product_race_scope_stage",
                    "captured_at": dt.datetime.now(dt.timezone.utc).isoformat(),
                    "source": f"python tools/pipe7_product_race_scope.py stage --candidate <sha256:{common.file_sha256(candidate)}> --block {args.block}",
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
# SELF-DEVELOPED PIPE7 PRODUCT RACE SCOPE
_PS_PARENT_AGENT = agent
_PS_PARENT_RESERVE = _r36_reserve
_PS_PRODUCTS = {}
_PS_REPORT = dict(ps_lost_events=0, ps_errors=0, ps_scope_events=[])


def _ps_lost_products(observation, state):
    prev = state.get('prev') if state else None
    prev_action = state.get('prev_action') if state else None
    if prev is None or prev_action is None:
        return set()
    step = int(observation['step'])
    if step != prev['step'] + 1 or step % 24 == 0:
        return set()
    shed = observation['private']['shed']
    inventory = observation['market']['inventory']
    town = _race_town(step - 1, prev['shops'])
    sold = {order[1] for order in prev_action.get('market', [])
            if len(order) >= 3 and order[0] == 'SELL' and order[1] in _RACE_ITEMS}
    result = set()
    for item in _RACE_ITEMS:
        held = int(shed.get(item, 0))
        before = int(prev['view'].shed.get(item, 0))
        if held <= before or item in sold or prev['prices'].get(item, 0) <= 1:
            continue
        rival = int(inventory[item]) - int(prev['inventory'][item]) + town.get(item, 0)
        if rival > 0:
            result.add(item)
    return result


def _r36_reserve(obs, action):
    player = int(obs['player'])
    state = _RACE_STATE.get(player, {})
    if state.get('horizon', 0) <= _R37_HORIZONS.get(player, 2):
        return _PS_PARENT_RESERVE(obs, action)
    step = int(obs['step'])
    if not 216 <= step < 696:
        return action
    native = _IMPL.chassis.players[player]
    tape = _IMPL.chassis.routes[native['route']]
    commands = [action.get('farmer') or ['PASS'], *(action.get('hands') or [])]
    view = FarmView(obs)
    if any(len(command) > 1 and command[0] == 'PLACE' and command[1] in ANIMAL_STRUCTURE
           and view.inv(index).get(command[1], 0) > 0
           for index, command in enumerate(commands[:len(view.positions)])):
        return action
    stock = projected_shed(action, view)
    market = action.get('market', [])
    blocked = {order[1] for order in market
               if len(order) > 1 and order[0] in ('SELL', 'BUY_PRODUCT')}
    blocked.update(command[1] for command in commands
                   if len(command) > 1 and command[0] == 'PICKUP')
    blocked.update(command[1] for queue in native['pending'].values() for _, command in queue
                   if len(command) > 1 and command[0] == 'PICKUP')
    debts = native['sell_state'].setdefault('r36_debts', {})
    evidenced = _PS_PRODUCTS.get(player, set())
    for item in PRODUCTS:
        if item in ('WHEAT', 'FERTILIZER') or item in blocked or view.prices.get(item, 0) < 2:
            continue
        available = max(0, int(stock.get(item, 0)))
        if not available or len(market) >= 10:
            continue
        horizon = _RACE_HORIZON_ESCALATED if item in evidenced else _RACE_HORIZON_CLONE
        end = min(695, step + horizon, (step // 72 + 1) * 72 - 1)
        reservations = []
        for due_step in range(step + 1, end + 1):
            future = tape[due_step]
            work = [future.get('farmer') or ['PASS'], *(future.get('hands') or [])]
            if any(len(command) > 1 and command[:2] == ['PICKUP', item] for command in work):
                break
            if any(len(order) > 1 and order[:2] == ['BUY_PRODUCT', item]
                   for order in future.get('market', [])):
                break
            planned = sum(max(0, int(order[2])) for order in future.get('market', [])
                          if len(order) >= 3 and order[:2] == ['SELL', item])
            amount = min(available, max(0, planned - debts.get(due_step, {}).get(item, 0)))
            if amount:
                reservations.append((due_step, amount)); available -= amount
            if not available:
                break
        quantity = sum(value for _, value in reservations)
        if quantity:
            market.append(['SELL', item, quantity])
            for due, value in reservations:
                debt = debts.setdefault(due, {})
                debt[item] = debt.get(item, 0) + value
            _R36_SALE_REPORT['sale_reserved_units'] += quantity
            _R36_SALE_REPORT['sale_reservations'] += 1
    return action


def agent(observation, configuration=None):
    player = int(observation.get('player', 0))
    step = int(observation.get('step', 0))
    if step == 0:
        _PS_PRODUCTS[player] = set()
        _PS_REPORT.update(ps_lost_events=0, ps_errors=0, ps_scope_events=[])
    try:
        state = _RACE_STATE.get(player)
        lost = _ps_lost_products(observation, state)
        if lost:
            _PS_PRODUCTS.setdefault(player, set()).update(lost)
            _PS_REPORT['ps_lost_events'] += 1
    except Exception:
        _PS_REPORT['ps_errors'] += 1
    result = _PS_PARENT_AGENT(observation, configuration)
    try:
        state = _RACE_STATE.get(player, {})
        evidenced = sorted(_PS_PRODUCTS.get(player, set()))
        if state.get('horizon', 0) >= _RACE_HORIZON_CLONE and evidenced:
            _PS_REPORT['ps_scope_events'].append(
                {'step': step, 'evidenced_products': evidenced,
                 'market': [list(order) for order in result.get('market', [])]})
    except Exception:
        _PS_REPORT['ps_errors'] += 1
    _PS_REPORT.update(getattr(_PS_PARENT_AGENT, 'telemetry', {}))
    return result


agent.telemetry = _PS_REPORT
agent = globals().pop('agent')
'''


if __name__ == "__main__":
    main()
