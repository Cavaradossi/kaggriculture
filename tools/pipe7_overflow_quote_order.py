#!/usr/bin/env python3
"""Build and evaluate ordering of R148-certified overflow quotes."""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
import time
from collections import Counter
from copy import deepcopy
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from kaggle_environments import make
from tools import pipe7_joint_terminal_assignment as common
from tools.isolated_file_agent import IsolatedFileAgent, ObservedAgent


MARKER = "# SELF-DEVELOPED PIPE7 OVERFLOW QUOTE ORDER"


def build_candidate(parent: Path, output: Path, expected_sha: str) -> dict:
    parent_bytes = common.canonical_bytes(parent)
    actual = common.sha256_bytes(parent_bytes)
    if actual != expected_sha:
        raise ValueError(f"parent SHA-256 mismatch: {actual} != {expected_sha}")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(parent_bytes + b"\n" + _SUFFIX.lstrip().encode("utf-8"))
    return {"parent_sha256": actual, "candidate_sha256": common.file_sha256(output),
            "output": str(output)}


def normalized_order(order):
    return tuple(json.dumps(order, sort_keys=True, separators=(",", ":")))


def order_multiset(action):
    return Counter(normalized_order(order) for order in (action.get("market") or []))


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


def attribution(candidate_action: dict, parent_action: dict, event: dict) -> dict:
    prefix_len = int(event["prefix_len"])
    candidate_market = candidate_action.get("market") or []
    parent_market = parent_action.get("market") or []
    fields_equal = (candidate_action.get("farmer") == parent_action.get("farmer") and
                    candidate_action.get("hands") == parent_action.get("hands"))
    prefix_equal = candidate_market[:prefix_len] == parent_market[:prefix_len]
    multiset_equal = order_multiset(candidate_action) == order_multiset(parent_action)
    suffix_is_sell = all(len(order) >= 3 and order[0] == "SELL"
                         for order in candidate_market[prefix_len:])
    return {"fields_equal": fields_equal, "prefix_equal": prefix_equal,
            "multiset_equal": multiset_equal, "suffix_is_sell": suffix_is_sell,
            "valid": fields_equal and prefix_equal and multiset_equal and suffix_is_sell}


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
                    checks = []
                    for event in telemetry.get("oq_events", []):
                        step = int(event["step"])
                        if step >= len(shadow.actions):
                            checks.append({"valid": False, "reason": "missing action", "step": step})
                        else:
                            checks.append({"step": step, **attribution(
                                shadow.actions[step], shadow.parent_actions[step], event)})
                    rows.append({
                        "opponent": opponent_name, "seed": seed,
                        "seat": 0 if first else 1,
                        "status": [str(value.status) for value in env.state],
                        "failure": shadow.failure or observed_opponent.failure,
                        "same_protocol_action_differences": sum(
                            left != right for left, right in zip(
                                shadow.actions, shadow.parent_actions)),
                        "attribution_checks": checks,
                        "telemetry": telemetry,
                    })
    return rows, time.perf_counter() - begun


def summarize_instrumentation(rows: list[dict]) -> dict:
    trigger_seeds, difference_seeds = {}, {}
    for row in rows:
        seed = row["seed"]
        trigger_seeds[seed] = trigger_seeds.get(seed, False) or bool(
            (row.get("telemetry") or {}).get("oq_multi_product_triggers", 0))
        difference_seeds[seed] = difference_seeds.get(seed, False) or bool(
            row.get("same_protocol_action_differences", 0))
    telemetry = [row.get("telemetry") or {} for row in rows]
    checks = [check for row in rows for check in row.get("attribution_checks", [])]
    return {
        "games": len(rows),
        "done_done": sum(row["status"] == ["DONE", "DONE"] for row in rows),
        "hard_failures": sum(bool(row["failure"]) or row["status"] != ["DONE", "DONE"]
                             for row in rows),
        "multi_product_triggers": sum(int(row.get("oq_multi_product_triggers", 0))
                                      for row in telemetry),
        "reordered_turns": sum(int(row.get("oq_reordered_turns", 0)) for row in telemetry),
        "same_protocol_action_differences": sum(
            int(row.get("same_protocol_action_differences", 0)) for row in rows),
        "trigger_seed_clusters": sum(trigger_seeds.values()),
        "behavior_different_seed_clusters": sum(difference_seeds.values()),
        "attribution_checks": len(checks),
        "parity_failures": sum(not check.get("valid", False) for check in checks),
        "warehouse_contract_errors": sum(int(row.get("overflow_contract_errors", 0))
                                         for row in telemetry),
        "oq_errors": sum(int(row.get("oq_errors", 0)) for row in telemetry),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)
    build = sub.add_parser("build")
    build.add_argument("--prereg", default="src/agent/experiments/prereg/pipe7_overflow_quote_order.json")
    build.add_argument("--output", required=True)
    instrument = sub.add_parser("instrument")
    instrument.add_argument("--prereg", default="src/agent/experiments/prereg/pipe7_overflow_quote_order.json")
    instrument.add_argument("--candidate", required=True)
    instrument.add_argument("--output", default="src/agent/experiments/results/pipe7_overflow_quote_order/instrumentation.json")
    stage = sub.add_parser("stage")
    stage.add_argument("--prereg", default="src/agent/experiments/prereg/pipe7_overflow_quote_order.json")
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
        document = {"schema_version": 1, "kind": "pipe7_overflow_quote_order_instrumentation",
                    "captured_at": dt.datetime.now(dt.timezone.utc).isoformat(),
                    "source": f"python tools/pipe7_overflow_quote_order.py instrument --candidate <sha256:{common.file_sha256(candidate)}>",
                    "candidate_sha256": common.file_sha256(candidate),
                    "parent_sha256": parent["source_sha256"], "seeds": seeds,
                    "opponents": prereg["data"]["heterogeneous_opponents"],
                    "wall_seconds": elapsed, "summary": summary, "rows": rows}
    else:
        seeds = prereg["data"][f"{args.block}_seeds"]
        candidate_rows, candidate_elapsed = common.run_games(candidate, opponents, seeds)
        parent_rows, parent_elapsed = common.run_games(parent_path, opponents, seeds)
        summary = common.summarize_stage(candidate_rows, parent_rows)
        document = {"schema_version": 1, "kind": "pipe7_overflow_quote_order_stage",
                    "captured_at": dt.datetime.now(dt.timezone.utc).isoformat(),
                    "source": f"python tools/pipe7_overflow_quote_order.py stage --candidate <sha256:{common.file_sha256(candidate)}> --block {args.block}",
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
# SELF-DEVELOPED PIPE7 OVERFLOW QUOTE ORDER
_OQ_PARENT_AGENT = agent
_OQ_PARENT_OVERFLOW = _r148_overflow
_OQ_REPORT = dict(oq_multi_product_triggers=0, oq_reordered_turns=0,
                  oq_errors=0, oq_events=[])


def _oq_revenue(obs, order, prefix):
    item, quantity = order[1], max(0, int(order[2]))
    inventory = int(obs['market']['inventory'].get(item, 0))
    inventory += sum(max(0, int(existing[2])) for existing in prefix
                     if len(existing) >= 3 and existing[:2] == ['SELL', item])
    return sum(_r37_market_price(item, inventory + offset)
               for offset in range(quantity))


def _r148_overflow(obs, action):
    parent = _OQ_PARENT_OVERFLOW(obs, action)
    try:
        original = action.get('market') or []
        changed = parent.get('market') or []
        if len(changed) <= len(original) or changed[:len(original)] != original:
            return parent
        appended = changed[len(original):]
        if len(appended) < 2 or len({order[1] for order in appended
                                    if len(order) >= 3 and order[0] == 'SELL'}) < 2:
            return parent
        if not all(len(order) >= 3 and order[0] == 'SELL' for order in appended):
            return parent
        _OQ_REPORT['oq_multi_product_triggers'] += 1
        indexed = list(enumerate(appended))
        ranked = sorted(indexed, key=lambda pair: (-_oq_revenue(obs, pair[1], original), pair[0]))
        ordered = [order for _, order in ranked]
        if ordered == appended:
            return parent
        result = dict(parent, market=list(original) + [list(order) for order in ordered])
        _OQ_REPORT['oq_reordered_turns'] += 1
        _OQ_REPORT['oq_events'].append({
            'step': int(obs['step']), 'prefix_len': len(original),
            'before': [list(order) for order in appended],
            'after': [list(order) for order in ordered],
            'expected_warehouse': dict(_R148_PENDING.get(int(obs['player']), (None, {}))[1])})
        return result
    except Exception:
        _OQ_REPORT['oq_errors'] += 1
        return parent


def agent(observation, configuration=None):
    if int(observation.get('step', 0)) == 0:
        _OQ_REPORT.update(oq_multi_product_triggers=0, oq_reordered_turns=0,
                          oq_errors=0, oq_events=[])
    result = _OQ_PARENT_AGENT(observation, configuration)
    _OQ_REPORT.update(getattr(_OQ_PARENT_AGENT, 'telemetry', {}))
    return result


agent.telemetry = _OQ_REPORT
agent = globals().pop('agent')
'''


if __name__ == "__main__":
    main()
