#!/usr/bin/env python3
"""Build and evaluate the preregistered Pipe7 step-1 WHEAT netting candidate."""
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

from tools.isolated_file_agent import IsolatedFileAgent, ObservedAgent  # noqa: E402


MARKER = "# SELF-DEVELOPED PIPE7 STEP1 WHEAT NETTING"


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
    return {"parent_sha256": actual, "candidate_sha256": file_sha256(output),
            "output": str(output)}


def resolve_opponents(prereg: dict) -> dict[str, str]:
    result = {}
    for name, item in prereg["data"]["heterogeneous_opponents"].items():
        path = ROOT / item["path"]
        actual = sha256_bytes(canonical_bytes(path))
        if actual != item["source_sha256"]:
            raise ValueError(f"opponent SHA-256 mismatch: {name}: {actual}")
        result[name] = str(path)
    return result


def plain(value):
    return json.loads(json.dumps(value, allow_nan=False))


def own_physical(step, seat: int) -> dict:
    observation = step[seat].observation
    farm = plain(observation["farms"][seat])
    farm.pop("money", None)
    return {"farm": farm, "private": plain(observation["private"])}


def market_inventory(step) -> dict:
    return plain(step[0].observation["market"]["inventory"])


def run_one(agent_path: str | Path, opponent_path: str | Path, seed: int,
            candidate_first: bool, include_reward: bool) -> dict:
    from kaggle_environments import make

    with IsolatedFileAgent(agent_path, startup_timeout=120, action_timeout=120,
                           reload_on_reset=True) as agent, \
            IsolatedFileAgent(opponent_path, startup_timeout=120, action_timeout=120,
                              reload_on_reset=True) as opponent:
        observed_agent = ObservedAgent(agent)
        observed_opponent = ObservedAgent(opponent)
        agents = ([observed_agent, observed_opponent] if candidate_first
                  else [observed_opponent, observed_agent])
        begun = time.perf_counter()
        env = make("kaggriculture", configuration={"seed": seed})
        env.run(agents)
        seat = 0 if candidate_first else 1
        row = {
            "seed": seed,
            "seat": seat,
            "status": [str(item.status) for item in env.state],
            "failure": observed_agent.failure or observed_opponent.failure,
            "actions": observed_agent.actions[:3],
            "step2_own_physical": own_physical(env.steps[2], seat),
            "step2_market_inventory": market_inventory(env.steps[2]),
            "telemetry": agent.telemetry(),
            "wall_seconds": time.perf_counter() - begun,
        }
        if include_reward:
            row.update(
                own_reward=float(env.state[seat].reward or 0.0),
                opponent_reward=float(env.state[1 - seat].reward or 0.0),
            )
        return row


def run_instrumentation(candidate: Path, parent: Path, opponents: dict[str, str],
                        seeds: list[int]) -> tuple[list[dict], float]:
    rows = []
    begun = time.perf_counter()
    for opponent_name, opponent_path in opponents.items():
        for seed in seeds:
            for first in (True, False):
                candidate_row = run_one(candidate, opponent_path, seed, first, False)
                parent_row = run_one(parent, opponent_path, seed, first, False)
                rows.append({
                    "opponent": opponent_name,
                    "seed": seed,
                    "seat": candidate_row["seat"],
                    "status": candidate_row["status"],
                    "parent_status": parent_row["status"],
                    "failure": candidate_row["failure"] or parent_row["failure"],
                    "candidate_actions": candidate_row["actions"],
                    "parent_actions": parent_row["actions"],
                    "step2_own_physical_equal": (
                        candidate_row["step2_own_physical"] == parent_row["step2_own_physical"]),
                    "step2_market_inventory_equal": (
                        candidate_row["step2_market_inventory"] == parent_row["step2_market_inventory"]),
                    "telemetry": candidate_row["telemetry"],
                    "candidate_wall_seconds": candidate_row["wall_seconds"],
                    "parent_wall_seconds": parent_row["wall_seconds"],
                })
    return rows, time.perf_counter() - begun


def summarize_instrumentation(rows: list[dict]) -> dict:
    counters = ("wn_eligible", "wn_transformed", "wn_unknown", "wn_errors")
    summary = {key: sum(int((row.get("telemetry") or {}).get(key, 0))
                        for row in rows) for key in counters}
    summary["games"] = len(rows)
    summary["hard_failures"] = sum(bool(
        row["failure"] or row["status"] != ["DONE", "DONE"] or
        row["parent_status"] != ["DONE", "DONE"] or
        int((row.get("telemetry") or {}).get("wn_errors", 0))
    ) for row in rows)
    summary["own_physical_mismatches"] = sum(
        not row["step2_own_physical_equal"] for row in rows
        if int((row.get("telemetry") or {}).get("wn_transformed", 0)))
    summary["market_inventory_mismatches"] = sum(
        not row["step2_market_inventory_equal"] for row in rows
        if int((row.get("telemetry") or {}).get("wn_transformed", 0)))
    transformed_clusters = {}
    behavior_clusters = {}
    for row in rows:
        transformed = bool((row.get("telemetry") or {}).get("wn_transformed", 0))
        transformed_clusters[row["seed"]] = transformed_clusters.get(row["seed"], False) or transformed
        different = row["candidate_actions"] != row["parent_actions"]
        behavior_clusters[row["seed"]] = behavior_clusters.get(row["seed"], False) or different
    summary["transformed_seed_clusters"] = sum(transformed_clusters.values())
    summary["behavior_different_seed_clusters"] = sum(behavior_clusters.values())
    summary["max_wrapper_ms"] = max(
        (float((row.get("telemetry") or {}).get("wn_max_ms", 0.0)) for row in rows),
        default=0.0)
    return summary


def run_stage(agent_path: Path, opponents: dict[str, str], seeds: list[int]) -> tuple[list, float]:
    rows = []
    begun = time.perf_counter()
    for opponent_name, opponent_path in opponents.items():
        for seed in seeds:
            for first in (True, False):
                row = run_one(agent_path, opponent_path, seed, first, True)
                row.pop("actions", None)
                row.pop("step2_own_physical", None)
                row.pop("step2_market_inventory", None)
                row["opponent"] = opponent_name
                rows.append(row)
    return rows, time.perf_counter() - begun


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
    return {"n": len(values), "wins": sum(value > 0.5 for value in values),
            "draws": sum(value == 0.5 for value in values),
            "losses": sum(value < 0.5 for value in values), "paired_score": score,
            "wilson_low": low, "wilson_high": high}


def summarize_stage(candidate_rows: list[dict], parent_rows: list[dict]) -> dict:
    parents = {(row["opponent"], row["seed"], row["seat"]): row for row in parent_rows}
    paired = []
    for candidate in candidate_rows:
        parent = parents[(candidate["opponent"], candidate["seed"], candidate["seat"])]
        candidate_margin = candidate["own_reward"] - candidate["opponent_reward"]
        parent_margin = parent["own_reward"] - parent["opponent_reward"]
        delta = candidate_margin - parent_margin
        failure = bool(
            candidate["failure"] or parent["failure"] or
            candidate["status"] != ["DONE", "DONE"] or parent["status"] != ["DONE", "DONE"] or
            int((candidate.get("telemetry") or {}).get("wn_errors", 0)))
        paired.append({"opponent": candidate["opponent"], "seed": candidate["seed"],
                       "seat": candidate["seat"], "candidate_margin": candidate_margin,
                       "parent_margin": parent_margin, "game_margin_delta": delta,
                       "outcome": 1.0 if delta > 0 else 0.5 if delta == 0 else 0.0,
                       "hard_failure": failure})
    deltas = sorted(row["game_margin_delta"] for row in paired)
    tail_n = max(1, math.ceil(0.1 * len(deltas))) if deltas else 0
    return {
        "metric": "(candidate own-opponent) - (parent own-opponent)",
        "overall": cluster_summary(paired),
        "opponents": {name: cluster_summary([row for row in paired if row["opponent"] == name])
                      for name in sorted({row["opponent"] for row in paired})},
        "mean_game_margin_delta": sum(deltas) / len(deltas) if deltas else 0.0,
        "cvar10_game_margin_delta": sum(deltas[:tail_n]) / tail_n if tail_n else 0.0,
        "hard_failures": sum(row["hard_failure"] for row in paired),
        "paired_rows": paired,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)
    build = sub.add_parser("build")
    build.add_argument("--prereg", default="src/agent/experiments/prereg/pipe7_step1_wheat_netting.json")
    build.add_argument("--output", required=True)
    instrument = sub.add_parser("instrument")
    instrument.add_argument("--prereg", default="src/agent/experiments/prereg/pipe7_step1_wheat_netting.json")
    instrument.add_argument("--candidate", required=True)
    instrument.add_argument("--output", default="src/agent/experiments/results/pipe7_step1_wheat_netting/instrumentation.json")
    stage = sub.add_parser("stage")
    stage.add_argument("--prereg", default="src/agent/experiments/prereg/pipe7_step1_wheat_netting.json")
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
    if marker < 0:
        raise SystemExit("candidate marker missing")
    parent_text = source[:marker].rstrip("\n") + "\n"
    if sha256_bytes(parent_text.encode()) != parent["source_sha256"]:
        raise SystemExit("compiled parent identity mismatch")
    opponents = resolve_opponents(prereg)
    if args.command == "instrument":
        seeds = prereg["data"]["instrumentation_seeds"]
        rows, elapsed = run_instrumentation(candidate, parent_path, opponents, seeds)
        summary = summarize_instrumentation(rows)
        document = {"schema_version": 1, "kind": "pipe7_step1_wheat_netting_instrumentation",
                    "captured_at": dt.datetime.now(dt.timezone.utc).isoformat(),
                    "source": f"python tools/pipe7_step1_wheat_netting.py instrument --candidate <sha256:{file_sha256(candidate)}>",
                    "candidate_sha256": file_sha256(candidate),
                    "parent_sha256": parent["source_sha256"], "seeds": seeds,
                    "opponents": prereg["data"]["heterogeneous_opponents"],
                    "wall_seconds": elapsed, "summary": summary, "rows": rows}
    else:
        seeds = prereg["data"][f"{args.block}_seeds"]
        candidate_rows, candidate_elapsed = run_stage(candidate, opponents, seeds)
        parent_rows, parent_elapsed = run_stage(parent_path, opponents, seeds)
        summary = summarize_stage(candidate_rows, parent_rows)
        document = {"schema_version": 1, "kind": "pipe7_step1_wheat_netting_stage",
                    "captured_at": dt.datetime.now(dt.timezone.utc).isoformat(),
                    "source": f"python tools/pipe7_step1_wheat_netting.py stage --candidate <sha256:{file_sha256(candidate)}> --block {args.block}",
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
# SELF-DEVELOPED PIPE7 STEP1 WHEAT NETTING
import math as _WN_MATH
import time as _WN_TIME

_WN_PARENT = agent
_WN_REPORT = dict(wn_eligible=0, wn_transformed=0, wn_unknown=0,
                  wn_errors=0, wn_max_ms=0.0)


def _wn_wheat_price(inventory):
    # Pinned kaggle-environments 1.32.7 WHEAT curve.
    if inventory < 10000:
        return max(1, int(round(25 + (20 / _WN_MATH.sqrt(400)) *
                                    _WN_MATH.sqrt(10000 - inventory))))
    return max(1, int(round(25 - (5 / _WN_MATH.log(401)) *
                                _WN_MATH.log(1 + inventory - 10000))))


def _wn_parent_completion_proved(observation, configuration):
    try:
        private = observation['private']
        shed = private['shed']
        wheat = int(shed.get('WHEAT', 0))
        capacity = int(configuration.get('shedCapacity', 100))
        max_orders = int(configuration.get('maxMarketOrdersPerTurn', 10))
        inventory = int(observation['market']['inventory']['WHEAT'])
        money = float(observation['farms'][int(observation['player'])]['money'])
        if wheat < 13 or sum(max(0, int(v)) for v in shed.values()) > capacity:
            return False
        if capacity != 100 or max_orders != 10:
            return False
        # Before/during our index-1 BUY, at most two opponent WHEAT orders can
        # reduce shared inventory. Each successful BUY is bounded by shed capacity.
        worst_inventory = inventory + 13 - 2 * capacity
        worst_buy_cost = sum(_wn_wheat_price(worst_inventory - unit)
                             for unit in range(1, 6))
        # Parent SELL earns at least the price floor per successful unit.
        return money + 13 >= worst_buy_cost
    except (KeyError, TypeError, ValueError, IndexError, OverflowError):
        return False


def agent(observation, configuration=None):
    begun = _WN_TIME.perf_counter()
    action = _WN_PARENT(observation, configuration)
    try:
        step = int(observation['step'])
        if step == 0:
            _WN_REPORT.update(wn_eligible=0, wn_transformed=0, wn_unknown=0,
                              wn_errors=0, wn_max_ms=0.0)
        standard = configuration is not None and all(
            configuration.get(key, value) == value for key, value in (
                ('boardSize', 10), ('turnsPerDay', 24), ('shedCapacity', 100),
                ('maxMarketOrdersPerTurn', 10), ('startingMoney', 3000)))
        market = action.get('market', [])
        prefix = [['SELL', 'WHEAT', 13], ['BUY_PRODUCT', 'WHEAT', 5]]
        if standard and step == 1 and market[:2] == prefix:
            _WN_REPORT['wn_eligible'] += 1
            if _wn_parent_completion_proved(observation, configuration):
                action = dict(action, market=[['SELL', 'WHEAT', 8]] +
                                             [list(order) for order in market[2:]])
                _WN_REPORT['wn_transformed'] += 1
            else:
                _WN_REPORT['wn_unknown'] += 1
    except Exception:
        _WN_REPORT['wn_errors'] += 1
    _WN_REPORT.update(getattr(_WN_PARENT, 'telemetry', {}))
    _WN_REPORT['wn_max_ms'] = max(_WN_REPORT['wn_max_ms'],
                                  (_WN_TIME.perf_counter() - begun) * 1000)
    return action


agent.telemetry = _WN_REPORT
agent = globals().pop('agent')
'''


if __name__ == "__main__":
    main()
