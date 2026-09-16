#!/usr/bin/env python3
"""Build and instrument bounded V45 commitment-finance candidates."""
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


OPTIONS = (
    "parent_continuation",
    "cash_only_exact_seed_prefund",
    "financed_prefund_parent_sale_due_order",
    "financed_prefund_current_marginal_quote_order",
    "financed_prefund_overflow_then_parent_due_order",
)


def file_sha256(path: str | Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def compiled_suffix(option: str) -> str:
    if option not in OPTIONS:
        raise ValueError(f"unknown option: {option}")
    return _SUFFIX.replace("__CF_OPTION__", repr(option))


def build_candidate(parent: str | Path, output: str | Path, option: str) -> dict:
    parent = Path(parent)
    output = Path(output)
    parent_bytes = parent.read_bytes()
    compiled = parent_bytes + b"\n" + compiled_suffix(option).lstrip().encode("utf-8")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(compiled)
    return {
        "option": option,
        "parent": str(parent),
        "parent_sha256": file_sha256(parent),
        "output": str(output),
        "output_sha256": file_sha256(output),
    }


def run_instrumentation(candidate_path, opponents, seeds):
    from kaggle_environments import make

    rows = []
    started = time.perf_counter()
    for opponent_id, opponent_path in opponents.items():
        with IsolatedFileAgent(candidate_path, startup_timeout=120, action_timeout=120) as candidate, \
                IsolatedFileAgent(opponent_path, startup_timeout=120, action_timeout=120) as opponent:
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
                    telemetry = candidate.telemetry()
                    rows.append({
                        "opponent": opponent_id,
                        "seed": seed,
                        "seat": seat,
                        "candidate_reward": float(env.state[seat].reward or 0.0),
                        "opponent_reward": float(env.state[1 - seat].reward or 0.0),
                        "status": [str(state.status) for state in env.state],
                        "failure": observed_candidate.failure or observed_opponent.failure,
                        "telemetry": telemetry,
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


def summarize_against_parent(rows, parent_rows):
    parent = {(row["opponent"], row["seed"], row["seat"]): row for row in parent_rows}
    paired, hard_errors, changed_clusters = [], 0, set()
    for row in rows:
        key = (row["opponent"], row["seed"], row["seat"])
        control = parent[key]
        delta = row["candidate_reward"] - control["candidate_reward"]
        outcome = 1.0 if delta > 0 else 0.5 if delta == 0 else 0.0
        telemetry = row.get("telemetry") or {}
        errors = sum(int(telemetry.get(name, 0)) for name in (
            "cf_seed_arrival_errors", "cf_birth_errors", "cf_debt_expiry_errors",
            "cf_invariant_errors", "cf_wrapper_errors",
        ))
        hard_errors += errors
        changed = int(telemetry.get("cf_transactions", 0)) > 0
        if changed:
            changed_clusters.add(row["seed"])
        paired.append({
            "opponent": row["opponent"], "seed": row["seed"], "seat": row["seat"],
            "candidate_reward": row["candidate_reward"],
            "parent_reward": control["candidate_reward"], "delta": delta,
            "outcome": outcome, "changed": changed, "hard_errors": errors,
        })

    def cluster(selected):
        groups = {}
        for row in selected:
            groups.setdefault(row["seed"], []).append(row)
        values, details = [], []
        for seed in sorted(groups):
            items = groups[seed]
            outcome = sum(row["outcome"] for row in items) / len(items)
            delta = sum(row["delta"] for row in items) / len(items)
            values.append(outcome)
            details.append({"seed": seed, "outcome": outcome, "mean_delta": delta,
                            "games": len(items)})
        score = sum(values) / len(values) if values else 0.0
        low, high = wilson_interval(score * len(values), len(values))
        return {
            "n": len(values), "wins": sum(value > 0.5 for value in values),
            "draws": sum(value == 0.5 for value in values),
            "losses": sum(value < 0.5 for value in values),
            "paired_score": score, "wilson_low": low, "wilson_high": high,
            "rows": details,
        }

    overall = cluster(paired)
    strata = {name: cluster([row for row in paired if row["opponent"] == name])
              for name in sorted({row["opponent"] for row in paired})}
    return {
        "overall": overall, "opponents": strata,
        "mean_delta": sum(row["delta"] for row in paired) / len(paired) if paired else 0.0,
        "min_delta": min((row["delta"] for row in paired), default=0.0),
        "changed_seed_clusters": len(changed_clusters), "hard_errors": hard_errors,
        "paired_rows": paired,
    }


def main():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)

    build = sub.add_parser("build")
    build.add_argument("--parent", required=True)
    build.add_argument("--output-dir", required=True)

    instrument = sub.add_parser("instrument")
    instrument.add_argument("--prereg", default="src/agent/experiments/prereg/v45_commitment_finance_macro.json")
    instrument.add_argument("--candidate", required=True)
    instrument.add_argument("--asset-root", help="root containing optional audited .research assets")
    instrument.add_argument("--output", default="src/agent/experiments/results/v45_commitment_finance_macro/instrumentation.json")

    stage = sub.add_parser("stage-option")
    stage.add_argument("--prereg", default="src/agent/experiments/prereg/v45_commitment_finance_macro.json")
    stage.add_argument("--candidate", required=True)
    stage.add_argument("--option", choices=OPTIONS, required=True)
    stage.add_argument("--block", choices=("stage_p_train", "stage_p_validation", "stage_s_holdout"), required=True)
    stage.add_argument("--asset-root", help="root containing optional audited .research assets")
    stage.add_argument("--parent-result", help="parent-continuation result for paired summary")
    stage.add_argument("--output", required=True)

    args = parser.parse_args()
    if args.command == "build":
        rows = []
        for option in OPTIONS:
            rows.append(build_candidate(
                args.parent, Path(args.output_dir) / option / "main.py", option))
        print(json.dumps(rows, indent=2))
        return

    prereg_path = ROOT / args.prereg
    prereg = json.loads(prereg_path.read_text(encoding="utf-8"))
    parent_sha = prereg["controls"]["mechanism_control"]["source_sha256"]
    candidate_path = Path(args.candidate)
    candidate_bytes = candidate_path.read_bytes()
    marker_bytes = b"# SELF-DEVELOPED COMMITMENT-FINANCE MACRO"
    marker = candidate_bytes.find(marker_bytes)
    if marker < 0:
        raise SystemExit("candidate wrapper marker missing")
    parent_bytes = candidate_bytes[:marker]
    if not parent_bytes.endswith(b"\n"):
        raise SystemExit("compiled candidate delimiter missing")
    parent_bytes = parent_bytes[:-1]
    if hashlib.sha256(parent_bytes).hexdigest() != parent_sha:
        raise SystemExit("compiled candidate parent SHA-256 mismatch")
    option = "parent_continuation" if args.command == "instrument" else args.option
    candidate_source = candidate_bytes.decode("utf-8")
    if f"_CF_OPTION = {option!r}" not in candidate_source:
        raise SystemExit(f"compiled candidate option mismatch: {option}")
    opponents = prereg["data"]["opponents"]
    asset_root = Path(args.asset_root) if args.asset_root else None
    for key, value in list(opponents.items()):
        path = Path(value)
        if not path.is_absolute():
            local = ROOT / path
            external = asset_root / path if asset_root else None
            path = local if local.exists() else external
        if path is None or not path.exists():
            raise SystemExit(f"opponent asset missing: {key}: {value}")
        opponents[key] = str(path)
    seed_key = "instrumentation_seeds" if args.command == "instrument" else f"{args.block}_seeds"
    seeds = prereg["data"][seed_key]
    if args.command == "stage-option":
        rows, wall_seconds = run_instrumentation(str(candidate_path), opponents, seeds)
        document = {
            "kind": "v45_commitment_finance_stage_option",
            "captured_at": dt.datetime.now(dt.timezone.utc).isoformat(),
            "source": (
                f"python tools/v45_commitment_finance.py stage-option --prereg {args.prereg} "
                f"--candidate <sha256:{file_sha256(candidate_path)}> --option {option} "
                f"--block {args.block} --asset-root {args.asset_root or '<none>'} "
                f"--parent-result {args.parent_result or '<none>'} --output {args.output}"
            ),
            "option": option, "block": args.block, "seeds": seeds,
            "candidate_sha256": file_sha256(candidate_path), "parent_sha256": parent_sha,
            "wall_seconds": wall_seconds, "rows": rows,
        }
        if option != "parent_continuation":
            if not args.parent_result:
                raise SystemExit("non-parent option requires --parent-result")
            parent_result = json.loads((ROOT / args.parent_result).read_text(encoding="utf-8"))
            if parent_result.get("block") != args.block or parent_result.get("option") != "parent_continuation":
                raise SystemExit("parent result block/option mismatch")
            document["summary"] = summarize_against_parent(rows, parent_result["rows"])
        output = ROOT / args.output
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(document.get("summary", {"rows": len(rows)}), indent=2))
        return
    rows, wall_seconds = run_instrumentation(str(candidate_path), opponents, seeds)
    summary = {
        key: sum(int((row["telemetry"] or {}).get(key, 0)) for row in rows)
        for key in (
            "cf_potential_shortages", "cf_financing_required",
            "cf_cash_only_available", "cf_invariant_errors", "cf_wrapper_errors",
        )
    }
    clusters = {}
    for row in rows:
        key = str(row["seed"])
        data = clusters.setdefault(key, {"potential": 0, "financing": 0})
        data["potential"] += int((row["telemetry"] or {}).get("cf_potential_shortages", 0))
        data["financing"] += int((row["telemetry"] or {}).get("cf_financing_required", 0))
    summary["triggered_seed_clusters"] = sum(row["potential"] > 0 for row in clusters.values())
    summary["financing_seed_clusters"] = sum(row["financing"] > 0 for row in clusters.values())
    summary["failures"] = sum(bool(row["failure"] or row["status"] != ["DONE", "DONE"])
                            for row in rows)
    document = {
        "kind": "v45_commitment_finance_instrumentation",
        "captured_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "source": (
            f"python tools/v45_commitment_finance.py instrument --prereg {args.prereg} "
            f"--candidate <sha256:{file_sha256(candidate_path)}> "
            f"--asset-root {args.asset_root or '<none>'} --output {args.output}"
        ),
        "candidate_sha256": file_sha256(candidate_path),
        "parent_sha256": parent_sha,
        "seeds": seeds,
        "summary": summary,
        "clusters": clusters,
        "wall_seconds": wall_seconds,
        "rows": rows,
    }
    output = ROOT / args.output
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))


_SUFFIX = r'''
# SELF-DEVELOPED COMMITMENT-FINANCE MACRO
_CF_PARENT = agent
_CF_OPTION = __CF_OPTION__
_CF_STATES = {}
_CF_REPORT = {}
_CF_SEED_COST = {'WHEAT': 10, 'CARROT': 20, 'TOMATO': 50, 'STRAWBERRY': 100, 'MELON': 80}
_CF_ACCESS = ((4, 4), (5, 4), (4, 5), (5, 5))


def _cf_reset(player):
    _CF_STATES[player] = {'step': -1, 'debts': {}, 'deadlines': {}, 'seed_check': None, 'birth_check': None}
    _CF_REPORT.clear()
    _CF_REPORT.update(
        cf_potential_shortages=0,
        cf_financing_required=0,
        cf_cash_only_available=0,
        cf_transactions=0,
        cf_financed_transactions=0,
        cf_seed_units=0,
        cf_sale_units=0,
        cf_suppressed_units=0,
        cf_seed_arrival_checks=0,
        cf_seed_arrival_errors=0,
        cf_birth_checks=0,
        cf_birth_errors=0,
        cf_debt_expiry_errors=0,
        cf_invariant_errors=0,
        cf_wrapper_errors=0,
    )
    return _CF_STATES[player]


def _cf_commands(action):
    return [action.get('farmer') or ['PASS'], *(action.get('hands') or [])]


def _cf_suppress(action, state, step):
    debts = state['debts']
    if not debts:
        return action
    changed = False
    market = []
    for raw in action.get('market') or []:
        order = list(raw)
        if len(order) >= 3 and order[0] == 'SELL' and debts.get(order[1], 0) > 0:
            cut = min(max(0, int(order[2])), debts[order[1]])
            order[2] -= cut
            debts[order[1]] -= cut
            _CF_REPORT['cf_suppressed_units'] += cut
            changed = changed or cut > 0
        if len(order) < 3 or order[0] != 'SELL' or order[2] > 0:
            market.append(order)
    for item in list(debts):
        if debts[item] <= 0:
            debts.pop(item, None)
            state['deadlines'].pop(item, None)
        elif step > state['deadlines'].get(item, step):
            _CF_REPORT['cf_debt_expiry_errors'] += 1
            state['deadlines'][item] = step
    return dict(action, market=market) if changed else action


def _cf_future_action(obs, offset):
    player = int(obs['player'])
    step = int(obs['step']) + offset
    native = _IMPL.chassis.players[player]
    route = 2 if step >= 648 else native['route']
    return _IMPL.chassis.routes[route][step]


def _cf_shortage(obs, action):
    step = int(obs['step'])
    orders = action.get('market') or []
    if step < 24 or step >= 695 or step % 24 in (22, 23) or len(orders) >= 10:
        return None
    future = _cf_future_action(obs, 1)
    commands = _cf_commands(future)
    if not any(len(command) > 1 and command[0] == 'PLANT' for command in commands):
        return None
    if any(order and order[0] == 'BUY_LAND' for order in orders):
        return None
    if not _r97_budget(obs, orders):
        return None
    farm, private = _r127_fields(obs, action)
    positions = [tuple(farm['farmer']), *map(tuple, farm['hands'])]
    for order in orders:
        if order and order[0] == 'HIRE':
            pos = min(_CF_ACCESS, key=lambda value: (positions.count(value), _CF_ACCESS.index(value)))
            positions.append(pos)
            farm['hands'].append(list(pos))
            private['inventories'].append({})
        elif len(order) > 2 and order[0] == 'BUY_SEED':
            private['seeds'][order[1]] = private['seeds'].get(order[1], 0) + max(0, int(order[2]))
    available = dict(private['seeds'])
    intended = {}
    for command in commands:
        if len(command) > 1 and command[0] == 'PLANT':
            intended[command[1]] = intended.get(command[1], 0) + 1
    for item, count in intended.items():
        private['seeds'][item] = available.get(item, 0) + count
    before = dict(private['seeds'])
    targets = []
    for actor, command in enumerate(commands[:len(private['inventories'])]):
        position = farm['farmer'] if actor == 0 else farm['hands'][actor - 1]
        old = private['seeds'].get(command[1], 0) if len(command) > 1 and command[0] == 'PLANT' else None
        _PLANNER_NS['_apply_unit_action'](farm, private, actor, command, 10, step // 24, 24, 100)
        if old is not None and private['seeds'].get(command[1], 0) < old:
            targets.append((list(position), command[1]))
    consumed = {item: before[item] - private['seeds'].get(item, 0) for item in intended}
    shortage = {item: max(0, count - available.get(item, 0)) for item, count in consumed.items()}
    shortage = {item: count for item, count in shortage.items() if count > 0}
    if not shortage or len(orders) + len(shortage) > 10:
        return None
    return {'shortage': shortage, 'targets': targets, 'shed': dict(private['shed']), 'orders': list(orders)}


def _cf_future_sales(obs, shed, current_orders):
    due = []
    totals = {}
    for offset in range(1, 25):
        for index, order in enumerate(_cf_future_action(obs, offset).get('market') or []):
            if len(order) >= 3 and order[0] == 'SELL' and order[1] != 'WHEAT':
                item = order[1]
                quantity = max(0, int(order[2]))
                if quantity:
                    due.append((offset, index, item, quantity))
                    totals[item] = totals.get(item, 0) + quantity
    current = {}
    for order in current_orders:
        if len(order) >= 3 and order[0] == 'SELL':
            current[order[1]] = current.get(order[1], 0) + max(0, int(order[2]))
    available = {
        item: min(quantity, max(0, int(shed.get(item, 0)) - current.get(item, 0)))
        for item, quantity in totals.items()
    }
    return due, {item: quantity for item, quantity in available.items() if quantity > 0}


def _cf_order_items(obs, due, available):
    first_due = {}
    due_order = []
    for offset, index, item, _quantity in due:
        first_due.setdefault(item, (offset, index))
        if item not in due_order:
            due_order.append(item)
    if _CF_OPTION == 'financed_prefund_parent_sale_due_order':
        return due_order
    if _CF_OPTION == 'financed_prefund_current_marginal_quote_order':
        prices = obs['market']['prices']
        return sorted(available, key=lambda item: (-int(prices.get(item, 0)), first_due[item], item))
    return sorted(available, key=lambda item: (-available[item], first_due[item], item))


def _cf_apply(obs, action, state):
    plan = _cf_shortage(obs, action)
    if plan is None:
        return action
    _CF_REPORT['cf_potential_shortages'] += 1
    buys = [['BUY_SEED', item, count] for item, count in sorted(plan['shortage'].items())]
    cash_only = plan['orders'] + buys
    if _r97_budget(obs, cash_only):
        _CF_REPORT['cf_cash_only_available'] += 1
        if _CF_OPTION == 'parent_continuation':
            return action
        proposed = cash_only
        financed = False
        sold = {}
    else:
        _CF_REPORT['cf_financing_required'] += 1
        if _CF_OPTION in ('parent_continuation', 'cash_only_exact_seed_prefund'):
            return action
        due, available = _cf_future_sales(obs, plan['shed'], plan['orders'])
        sold = {}
        proposed = None
        for item in _cf_order_items(obs, due, available):
            while sold.get(item, 0) < available[item]:
                trial = dict(sold)
                trial[item] = trial.get(item, 0) + 1
                sale_orders = [['SELL', product, quantity] for product, quantity in trial.items()]
                if len(sale_orders) + len(plan['orders']) + len(buys) > 10:
                    break
                sold = trial
                candidate = sale_orders + plan['orders'] + buys
                if _r97_budget(obs, candidate):
                    proposed = candidate
                    break
            if proposed is not None:
                break
        if proposed is None:
            return action
        financed = True
    if len(proposed) > 10:
        _CF_REPORT['cf_invariant_errors'] += 1
        return action
    step = int(obs['step'])
    for item, quantity in sold.items():
        state['debts'][item] = state['debts'].get(item, 0) + quantity
        state['deadlines'][item] = max(state['deadlines'].get(item, 0), step + 24)
    state['seed_check'] = {'step': step + 1, 'shortage': dict(plan['shortage'])}
    state['birth_check'] = {'step': step + 2, 'targets': plan['targets'], 'day': (step + 1) // 24}
    _CF_REPORT['cf_transactions'] += 1
    _CF_REPORT['cf_financed_transactions'] += int(financed)
    _CF_REPORT['cf_seed_units'] += sum(plan['shortage'].values())
    _CF_REPORT['cf_sale_units'] += sum(sold.values())
    return dict(action, market=proposed)


def _cf_checks(obs, state):
    step = int(obs['step'])
    pending = state.get('seed_check')
    if pending and step >= pending['step']:
        _CF_REPORT['cf_seed_arrival_checks'] += 1
        seeds = obs['private']['seeds']
        if step != pending['step'] or any(int(seeds.get(item, 0)) < count for item, count in pending['shortage'].items()):
            _CF_REPORT['cf_seed_arrival_errors'] += 1
        state['seed_check'] = None
    pending = state.get('birth_check')
    if pending and step >= pending['step']:
        _CF_REPORT['cf_birth_checks'] += 1
        tiles = obs['farms'][int(obs['player'])]['tiles']
        for position, crop in pending['targets']:
            tile = tiles[position[1]][position[0]]
            if not (isinstance(tile, dict) and tile.get('crop') == crop and tile.get('planted_day') == pending['day']):
                _CF_REPORT['cf_birth_errors'] += 1
        state['birth_check'] = None


def agent(observation, configuration=None):
    action = _CF_PARENT(observation, configuration)
    try:
        player = int(observation['player'])
        step = int(observation['step'])
        state = _CF_STATES.get(player)
        if state is None or step <= state['step']:
            state = _cf_reset(player)
        state['step'] = step
        _cf_checks(observation, state)
        action = _cf_suppress(action, state, step)
        standard = configuration is None or all(configuration.get(key, value) == value for key, value in (
            ('boardSize', 10), ('turnsPerDay', 24), ('shedCapacity', 100),
            ('maxMarketOrdersPerTurn', 10), ('farmHandCostMult', 1)))
        if standard:
            action = _cf_apply(observation, action, state)
    except Exception:
        _CF_REPORT['cf_wrapper_errors'] = _CF_REPORT.get('cf_wrapper_errors', 0) + 1
    _CF_REPORT.update(getattr(_CF_PARENT, 'telemetry', {}))
    return action


agent.telemetry = _CF_REPORT
agent = globals().pop('agent')
'''


if __name__ == "__main__":
    main()
