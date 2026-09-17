#!/usr/bin/env python3
"""Build and instrument the preregistered Pipe7 commitment-finance scan."""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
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
from tools.isolated_file_agent import IsolatedFileAgent, ObservedAgent  # noqa: E402


OPTIONS = (
    "parent_continuation",
    "parent_due_order",
    "current_marginal_quote_order",
    "overflow_then_parent_due_order",
)

MARKER = b"# SELF-DEVELOPED PIPE7 COMMITMENT-FINANCE SCAN"


def file_sha256(path: str | Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def canonical_bytes(path: str | Path) -> bytes:
    return Path(path).read_bytes().replace(b"\r\n", b"\n")


def canonical_sha256(path: str | Path) -> str:
    return hashlib.sha256(canonical_bytes(path)).hexdigest()


def compiled_suffix(option: str) -> str:
    if option not in OPTIONS:
        raise ValueError(f"unknown option: {option}")
    return _SUFFIX.replace("__PCF_OPTION__", repr(option))


def build_candidate(parent: str | Path, output: str | Path, option: str) -> dict:
    parent = Path(parent)
    output = Path(output)
    parent_bytes = canonical_bytes(parent)
    compiled = parent_bytes + b"\n" + compiled_suffix(option).lstrip().encode("utf-8")
    compile(compiled.decode("utf-8"), str(output), "exec")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(compiled)
    return {
        "option": option,
        "parent": str(parent),
        "parent_sha256": hashlib.sha256(parent_bytes).hexdigest(),
        "output": str(output),
        "output_sha256": file_sha256(output),
    }


def verify_compiled_candidate(path: Path, expected_parent_sha: str, option: str) -> None:
    source = path.read_bytes()
    marker = source.find(MARKER)
    if marker < 0:
        raise SystemExit("candidate wrapper marker missing")
    parent = source[:marker]
    if not parent.endswith(b"\n"):
        raise SystemExit("compiled candidate delimiter missing")
    parent = parent[:-1]
    if hashlib.sha256(parent).hexdigest() != expected_parent_sha:
        raise SystemExit("compiled candidate parent SHA-256 mismatch")
    decoded = source.decode("utf-8")
    if f"_PCF_OPTION = {option!r}" not in decoded:
        raise SystemExit(f"compiled candidate option mismatch: {option}")


def resolve_opponents(prereg: dict) -> dict[str, str]:
    opponents = {}
    for key, row in prereg["data"]["heterogeneous_opponents"].items():
        path = ROOT / row["path"]
        if not path.exists():
            raise SystemExit(f"opponent asset missing: {key}: {path}")
        actual = canonical_sha256(path)
        if actual != row["source_sha256"]:
            raise SystemExit(f"opponent SHA mismatch for {key}: {actual}")
        opponents[key] = str(path)
    return opponents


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
    started = time.perf_counter()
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
                    begun = time.perf_counter()
                    env = make("kaggriculture", configuration={"seed": seed})
                    env.run(agents)
                    telemetry = candidate.telemetry()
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
                        "first_difference_step": differences[0] if differences else None,
                        "telemetry": telemetry,
                        "wall_seconds": time.perf_counter() - begun,
                    })
    return rows, time.perf_counter() - started


def run_games(candidate_path: Path, opponents: dict[str, str], seeds: list[int]) -> tuple[list[dict], float]:
    rows = []
    started = time.perf_counter()
    for opponent_name, opponent_path in opponents.items():
        with IsolatedFileAgent(candidate_path, startup_timeout=120, action_timeout=120,
                               reload_on_reset=True) as candidate, \
                IsolatedFileAgent(opponent_path, startup_timeout=120, action_timeout=120,
                                  reload_on_reset=True) as opponent:
            for seed in seeds:
                for first in (True, False):
                    candidate.reset(); opponent.reset()
                    observed_candidate = ObservedAgent(candidate)
                    observed_opponent = ObservedAgent(opponent)
                    agents = [observed_candidate, observed_opponent] if first else [observed_opponent, observed_candidate]
                    begun = time.perf_counter()
                    env = make("kaggriculture", configuration={"seed": seed})
                    env.run(agents)
                    seat = 0 if first else 1
                    rows.append({
                        "opponent": opponent_name,
                        "seed": seed,
                        "seat": seat,
                        "candidate_reward": float(env.state[seat].reward or 0.0),
                        "opponent_reward": float(env.state[1 - seat].reward or 0.0),
                        "status": [str(value.status) for value in env.state],
                        "failure": observed_candidate.failure or observed_opponent.failure,
                        "telemetry": candidate.telemetry(),
                        "wall_seconds": time.perf_counter() - begun,
                    })
    return rows, time.perf_counter() - started


def wilson_interval(successes: float, total: int, z: float = 1.96) -> tuple[float, float]:
    if not total:
        return 0.0, 0.0
    p = successes / total
    denominator = 1 + z * z / total
    center = (p + z * z / (2 * total)) / denominator
    margin = z * math.sqrt(p * (1 - p) / total + z * z / (4 * total * total)) / denominator
    return max(0.0, center - margin), min(1.0, center + margin)


def summarize_against_parent(rows: list[dict], parent_rows: list[dict]) -> dict:
    parent = {(row["opponent"], row["seed"], row["seat"]): row for row in parent_rows}
    paired = []
    changed_clusters = set()
    hard_errors = 0
    for row in rows:
        control = parent[(row["opponent"], row["seed"], row["seat"])]
        delta = row["candidate_reward"] - control["candidate_reward"]
        outcome = 1.0 if delta > 0 else 0.5 if delta == 0 else 0.0
        telemetry = row.get("telemetry") or {}
        hard_errors += int(bool(row.get("failure") or row.get("status") != ["DONE", "DONE"]))
        hard_errors += sum(int(telemetry.get(key, 0)) for key in (
            "pcf_invariant_errors", "pcf_reconnect_errors", "pcf_wrapper_errors"))
        if int(telemetry.get("pcf_transactions", 0)) > 0:
            changed_clusters.add(row["seed"])
        paired.append({
            "opponent": row["opponent"],
            "seed": row["seed"],
            "seat": row["seat"],
            "candidate_reward": row["candidate_reward"],
            "parent_reward": control["candidate_reward"],
            "delta": delta,
            "outcome": outcome,
        })

    def cluster(selected: list[dict]) -> dict:
        groups = {}
        for row in selected:
            groups.setdefault(row["seed"], []).append(row)
        values = []
        for seed in sorted(groups):
            items = groups[seed]
            values.append(sum(row["outcome"] for row in items) / len(items))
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

    return {
        "overall": cluster(paired),
        "opponents": {
            name: cluster([row for row in paired if row["opponent"] == name])
            for name in sorted({row["opponent"] for row in paired})
        },
        "mean_delta": sum(row["delta"] for row in paired) / len(paired) if paired else 0.0,
        "min_delta": min((row["delta"] for row in paired), default=0.0),
        "changed_seed_clusters": len(changed_clusters),
        "hard_errors": hard_errors,
        "paired_rows": paired,
    }


def summarize_instrumentation(rows: list[dict]) -> dict:
    clusters = {}
    p99_values = []
    for row in rows:
        seed = row["seed"]
        telemetry = row.get("telemetry") or {}
        data = clusters.setdefault(seed, {"actionable": 0, "transactions": 0, "differences": 0})
        data["actionable"] += int(telemetry.get("pcf_actionable_commitments", 0))
        data["transactions"] += int(telemetry.get("pcf_transactions", 0))
        data["differences"] += int(row.get("same_protocol_action_differences", 0))
        p99_values.append(float(telemetry.get("pcf_max_ms", 0.0)))
    return {
        "games": len(rows),
        "done_done": sum(row["status"] == ["DONE", "DONE"] for row in rows),
        "hard_failures": sum(bool(row["failure"]) or row["status"] != ["DONE", "DONE"] for row in rows),
        "actionable_seed_clusters": sum(data["actionable"] > 0 for data in clusters.values()),
        "transaction_seed_clusters": sum(data["transactions"] > 0 for data in clusters.values()),
        "behavior_different_seed_clusters": sum(data["differences"] > 0 for data in clusters.values()),
        "same_protocol_action_differences": sum(row["same_protocol_action_differences"] for row in rows),
        "potential_commitments": sum(int((row.get("telemetry") or {}).get("pcf_potential_commitments", 0)) for row in rows),
        "actionable_commitments": sum(int((row.get("telemetry") or {}).get("pcf_actionable_commitments", 0)) for row in rows),
        "transactions": sum(int((row.get("telemetry") or {}).get("pcf_transactions", 0)) for row in rows),
        "financed_units_sold": sum(int((row.get("telemetry") or {}).get("pcf_sale_units", 0)) for row in rows),
        "invariant_errors": sum(int((row.get("telemetry") or {}).get("pcf_invariant_errors", 0)) for row in rows),
        "reconnect_errors": sum(int((row.get("telemetry") or {}).get("pcf_reconnect_errors", 0)) for row in rows),
        "wrapper_errors": sum(int((row.get("telemetry") or {}).get("pcf_wrapper_errors", 0)) for row in rows),
        "max_ms": max(p99_values, default=0.0),
        "clusters": clusters,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)

    build = sub.add_parser("build")
    build.add_argument("--prereg", default="src/agent/experiments/prereg/pipe7_commitment_finance_scan.json")
    build.add_argument("--output-dir", required=True)

    instrument = sub.add_parser("instrument")
    instrument.add_argument("--prereg", default="src/agent/experiments/prereg/pipe7_commitment_finance_scan.json")
    instrument.add_argument("--candidate", required=True)
    instrument.add_argument("--option", choices=OPTIONS, default="parent_due_order")
    instrument.add_argument("--output", default="src/agent/experiments/results/pipe7_commitment_finance_scan/instrumentation.json")

    stage = sub.add_parser("stage-option")
    stage.add_argument("--prereg", default="src/agent/experiments/prereg/pipe7_commitment_finance_scan.json")
    stage.add_argument("--candidate", required=True)
    stage.add_argument("--option", choices=OPTIONS, required=True)
    stage.add_argument("--block", choices=("stage_p_train", "stage_p_validation", "stage_s_holdout"), required=True)
    stage.add_argument("--parent-result")
    stage.add_argument("--output", required=True)

    args = parser.parse_args()
    prereg = json.loads((ROOT / args.prereg).read_text(encoding="utf-8"))
    parent = prereg["controls"]["mechanism_control"]
    parent_path = ROOT / parent["source"]
    parent_sha = parent["source_sha256"]
    if canonical_sha256(parent_path) != parent_sha:
        raise SystemExit("parent source SHA-256 mismatch")

    if args.command == "build":
        rows = [
            build_candidate(parent_path, Path(args.output_dir) / option / "main.py", option)
            for option in OPTIONS
        ]
        print(json.dumps(rows, indent=2))
        return

    option = args.option
    candidate_path = ROOT / args.candidate
    verify_compiled_candidate(candidate_path, parent_sha, option)
    opponents = resolve_opponents(prereg)
    seed_key = "instrumentation_seeds" if args.command == "instrument" else f"{args.block}_seeds"
    seeds = prereg["data"][seed_key]

    if args.command == "instrument":
        rows, wall_seconds = run_instrumentation(candidate_path, parent_path, opponents, seeds)
        document = {
            "kind": "pipe7_commitment_finance_instrumentation",
            "captured_at": dt.datetime.now(dt.timezone.utc).isoformat(),
            "source": (
                f"python tools/pipe7_commitment_finance_scan.py instrument --prereg {args.prereg} "
                f"--candidate <sha256:{file_sha256(candidate_path)}> --option {option} --output {args.output}"
            ),
            "option": option,
            "candidate_sha256": file_sha256(candidate_path),
            "parent_sha256": parent_sha,
            "seeds": seeds,
            "wall_seconds": wall_seconds,
            "summary": summarize_instrumentation(rows),
            "rows": rows,
        }
    else:
        rows, wall_seconds = run_games(candidate_path, opponents, seeds)
        document = {
            "kind": "pipe7_commitment_finance_stage_option",
            "captured_at": dt.datetime.now(dt.timezone.utc).isoformat(),
            "source": (
                f"python tools/pipe7_commitment_finance_scan.py stage-option --prereg {args.prereg} "
                f"--candidate <sha256:{file_sha256(candidate_path)}> --option {option} "
                f"--block {args.block} --parent-result {args.parent_result or '<none>'} --output {args.output}"
            ),
            "option": option,
            "block": args.block,
            "candidate_sha256": file_sha256(candidate_path),
            "parent_sha256": parent_sha,
            "seeds": seeds,
            "wall_seconds": wall_seconds,
            "rows": rows,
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
    print(json.dumps(document.get("summary", {"rows": len(document["rows"])}), indent=2))


_SUFFIX = r'''
# SELF-DEVELOPED PIPE7 COMMITMENT-FINANCE SCAN
_PCF_PARENT = agent
_PCF_OPTION = __PCF_OPTION__
_PCF_STATES = {}
_PCF_REPORT = {}
_PCF_SEED_PRICE = {'WHEAT': 10, 'CARROT': 20, 'TOMATO': 50, 'STRAWBERRY': 100, 'MELON': 80}
_PCF_ACCESS = ((4, 4), (5, 4), (4, 5), (5, 5))
_PCF_BUY_OPS = {'BUY_SEED', 'BUY_PRODUCT', 'HIRE', 'BUY_LAND'}


def _pcf_reset(player):
    _PCF_STATES[player] = {'step': -1, 'debts': {}, 'deadlines': {}, 'confirm': None}
    _PCF_REPORT.clear()
    _PCF_REPORT.update(
        pcf_potential_commitments=0,
        pcf_actionable_commitments=0,
        pcf_transactions=0,
        pcf_financed_transactions=0,
        pcf_sale_units=0,
        pcf_suppressed_units=0,
        pcf_confirm_checks=0,
        pcf_reconnect_errors=0,
        pcf_invariant_errors=0,
        pcf_wrapper_errors=0,
        pcf_max_ms=0.0,
    )
    return _PCF_STATES[player]


def _pcf_future_action(obs, offset):
    step = int(obs['step']) + offset
    native = _IMPL.chassis.players[int(obs['player'])]
    route = 2 if step >= 648 else native['route']
    return _IMPL.chassis.routes[route][step]


def _pcf_suppress(action, state, step):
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
            changed = changed or cut > 0
            _PCF_REPORT['pcf_suppressed_units'] += cut
        if len(order) < 3 or order[0] != 'SELL' or order[2] > 0:
            market.append(order)
    for item in list(debts):
        if debts[item] <= 0:
            debts.pop(item, None)
            state['deadlines'].pop(item, None)
        elif step > state['deadlines'].get(item, step):
            _PCF_REPORT['pcf_invariant_errors'] += 1
            state['deadlines'][item] = step
    return dict(action, market=market) if changed else action


def _pcf_cost(order, prices, hire_index):
    if not order:
        return 0
    op = order[0]
    if op == 'HIRE':
        return _v219_fib(hire_index)
    if op == 'BUY_LAND':
        return 4000
    if len(order) >= 3 and op == 'BUY_PRODUCT':
        return max(0, int(order[2])) * int(prices[order[1]])
    if len(order) >= 3 and op == 'BUY_SEED':
        return max(0, int(order[2])) * _PCF_SEED_PRICE[order[1]]
    return 0


def _pcf_existing_hires(orders):
    return sum(1 for order in orders if order and order[0] == 'HIRE')


def _pcf_cash_short_prefix(obs, orders):
    if _r97_budget(obs, orders):
        return None
    cash = int(obs['farms'][int(obs['player'])]['money'])
    prices = obs['market']['prices']
    hires = 1 + len(obs['farms'][int(obs['player'])].get('hands') or [])
    prefix = []
    for order in orders:
        prefix.append(list(order))
        if order and order[0] == 'SELL':
            item = order[1]
            quantity = max(0, int(order[2])) if len(order) >= 3 else 0
            cash += quantity * int(prices.get(item, 0))
        elif order and order[0] in _PCF_BUY_OPS:
            cost = _pcf_cost(order, prices, hires)
            if order[0] == 'HIRE':
                hires += 1
            cash -= cost
            if cash < 0:
                return {'order': list(order), 'prefix': prefix, 'shortfall': -cash}
    return None


def _pcf_future_sales(obs, current_orders):
    current = {}
    for order in current_orders:
        if len(order) >= 3 and order[0] == 'SELL':
            current[order[1]] = current.get(order[1], 0) + max(0, int(order[2]))
    shed = obs['private']['shed']
    due, totals = [], {}
    for offset in range(1, 25):
        for index, order in enumerate(_pcf_future_action(obs, offset).get('market') or []):
            if len(order) >= 3 and order[0] == 'SELL':
                item, qty = order[1], max(0, int(order[2]))
                if item == 'WHEAT':
                    qty = max(0, qty - _pcf_feed_reserve(obs, offset))
                available = max(0, int(shed.get(item, 0)) - current.get(item, 0) - totals.get(item, 0))
                qty = min(qty, available)
                if qty:
                    due.append((offset, index, item, qty))
                    totals[item] = totals.get(item, 0) + qty
    return due, totals


def _pcf_feed_reserve(obs, offset):
    needed = 0
    for look in range(1, min(5, offset) + 1):
        future = _pcf_future_action(obs, look)
        for command in [future.get('farmer') or ['PASS'], *(future.get('hands') or [])]:
            if command and command[0] == 'FEED':
                needed += 1
    return needed


def _pcf_item_order(obs, due, totals):
    first_due = {}
    due_order = []
    for offset, index, item, _qty in due:
        first_due.setdefault(item, (offset, index))
        if item not in due_order:
            due_order.append(item)
    if _PCF_OPTION == 'parent_due_order':
        return due_order
    if _PCF_OPTION == 'current_marginal_quote_order':
        prices = obs['market']['prices']
        return sorted(totals, key=lambda item: (-int(prices.get(item, 0)), first_due[item], item))
    return sorted(totals, key=lambda item: (-totals[item], first_due[item], item))


def _pcf_finance(obs, action):
    orders = [list(order) for order in (action.get('market') or [])]
    if not orders or len(orders) >= 10:
        return action, None
    short = _pcf_cash_short_prefix(obs, orders)
    if short is None:
        return action, None
    _PCF_REPORT['pcf_potential_commitments'] += 1
    if _PCF_OPTION == 'parent_continuation':
        return action, None
    due, totals = _pcf_future_sales(obs, orders)
    if not totals:
        return action, None
    sold = {}
    proposed = None
    for item in _pcf_item_order(obs, due, totals):
        while sold.get(item, 0) < totals[item]:
            trial = dict(sold)
            trial[item] = trial.get(item, 0) + 1
            sale_orders = [['SELL', product, quantity] for product, quantity in trial.items()]
            if len(sale_orders) + len(orders) > 10:
                break
            candidate = sale_orders + orders
            if _r97_budget(obs, candidate):
                proposed = candidate
                sold = trial
                break
            sold = trial
        if proposed is not None:
            break
    if proposed is None:
        return action, None
    _PCF_REPORT['pcf_actionable_commitments'] += 1
    return dict(action, market=proposed), {'sold': sold, 'order': short['order']}


def _pcf_checks(obs, state):
    pending = state.get('confirm')
    step = int(obs['step'])
    if pending and step >= pending['step']:
        _PCF_REPORT['pcf_confirm_checks'] += 1
        state['confirm'] = None


def _pcf_apply(obs, action, state):
    result, transaction = _pcf_finance(obs, action)
    if transaction is None:
        return action
    step = int(obs['step'])
    for item, qty in transaction['sold'].items():
        state['debts'][item] = state['debts'].get(item, 0) + qty
        state['deadlines'][item] = max(state['deadlines'].get(item, 0), step + 24)
    state['confirm'] = {'step': step + 1, 'order': transaction['order']}
    _PCF_REPORT['pcf_transactions'] += 1
    _PCF_REPORT['pcf_financed_transactions'] += 1
    _PCF_REPORT['pcf_sale_units'] += sum(transaction['sold'].values())
    return result


def agent(observation, configuration=None):
    action = _PCF_PARENT(observation, configuration)
    started = perf_counter() if 'perf_counter' in globals() else None
    try:
        player = int(observation['player'])
        step = int(observation['step'])
        state = _PCF_STATES.get(player)
        if state is None or step <= state['step']:
            state = _pcf_reset(player)
        state['step'] = step
        _pcf_checks(observation, state)
        action = _pcf_suppress(action, state, step)
        standard = configuration is None or all(configuration.get(k, v) == v for k, v in (
            ('boardSize', 10), ('turnsPerDay', 24), ('shedCapacity', 100),
            ('maxMarketOrdersPerTurn', 10), ('farmHandCostMult', 1)))
        if standard:
            action = _pcf_apply(observation, action, state)
    except Exception:
        _PCF_REPORT['pcf_wrapper_errors'] = _PCF_REPORT.get('pcf_wrapper_errors', 0) + 1
    if started is not None:
        elapsed = (perf_counter() - started) * 1000.0
        _PCF_REPORT['pcf_max_ms'] = max(_PCF_REPORT.get('pcf_max_ms', 0.0), elapsed)
    _PCF_REPORT.update(getattr(_PCF_PARENT, 'telemetry', {}))
    return action


agent.telemetry = _PCF_REPORT
'''


if __name__ == "__main__":
    main()
