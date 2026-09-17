#!/usr/bin/env python3
"""Build and evaluate CARD-PIPE7-OPENING-MICROSTRUCTURE."""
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

from kaggle_environments import make  # noqa: E402
from tools import pipe7_joint_terminal_assignment as common  # noqa: E402
from tools.isolated_file_agent import IsolatedFileAgent, ObservedAgent  # noqa: E402


MARKER = "# SELF-DEVELOPED PIPE7 OPENING MICROSTRUCTURE"
DEFAULT_PREREG = "src/agent/experiments/prereg/pipe7_opening_microstructure.json"
DEFAULT_RESULTS = "src/agent/experiments/results/pipe7_opening_microstructure"


def load_prereg(path: str) -> dict:
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def build_candidate(parent: Path, output: Path, expected_sha: str) -> dict:
    parent_bytes = common.canonical_bytes(parent)
    actual = common.sha256_bytes(parent_bytes)
    if actual != expected_sha:
        raise ValueError(f"parent SHA-256 mismatch: {actual} != {expected_sha}")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(parent_bytes + b"\n" + _SUFFIX.lstrip().encode("utf-8"))
    source = output.read_text(encoding="utf-8")
    compile(source, str(output), "exec")
    return {
        "parent_sha256": actual,
        "candidate_sha256": common.file_sha256(output),
        "output": str(output),
    }


def verify_candidate(candidate: Path, parent_sha: str) -> None:
    source = candidate.read_text(encoding="utf-8")
    marker = source.find(MARKER)
    if marker < 0:
        raise SystemExit("candidate marker missing")
    prefix = (source[:marker].rstrip("\n") + "\n").encode()
    if common.sha256_bytes(prefix) != parent_sha:
        raise SystemExit("candidate parent identity mismatch")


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
                    candidate.reset()
                    parent.reset()
                    opponent.reset()
                    shadow = ShadowAgent(candidate, parent)
                    observed_opponent = ObservedAgent(opponent)
                    agents = [shadow, observed_opponent] if first else [observed_opponent, shadow]
                    env = make("kaggriculture", configuration={"seed": seed})
                    env.run(agents)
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
                        "first_difference_steps": differences[:10],
                        "candidate_telemetry": candidate.telemetry(),
                        "shadow_parent_telemetry": parent.telemetry(),
                    })
    return rows, time.perf_counter() - begun


def summarize_instrumentation(rows: list[dict]) -> dict:
    transform = {}
    pressure = {}
    behavior = {}
    counters = {
        "opening_step0_transforms": 0,
        "opening_step1_prefix_removed": 0,
        "opening_pressure_buys": 0,
        "opening_pressure_sells": 0,
        "opening_errors": 0,
    }
    for row in rows:
        seed = row["seed"]
        telemetry = row.get("candidate_telemetry") or {}
        transform[seed] = transform.get(seed, False) or bool(
            telemetry.get("opening_step0_transforms", 0)
        )
        pressure[seed] = pressure.get(seed, False) or bool(
            telemetry.get("opening_pressure_buys", 0)
        )
        behavior[seed] = behavior.get(seed, False) or bool(
            row["same_protocol_action_differences"]
        )
        for key in counters:
            counters[key] += int(telemetry.get(key, 0))
    return {
        "games": len(rows),
        "done_done": sum(row["status"] == ["DONE", "DONE"] for row in rows),
        "hard_failures": sum(
            bool(row["failure"]) or row["status"] != ["DONE", "DONE"] for row in rows
        ),
        "opening_transform_seed_clusters": sum(transform.values()),
        "pressure_buy_seed_clusters": sum(pressure.values()),
        "behavior_different_seed_clusters": sum(behavior.values()),
        "same_protocol_action_differences": sum(
            row["same_protocol_action_differences"] for row in rows
        ),
        **counters,
    }


def write_json(path: Path, document: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)
    build = sub.add_parser("build")
    build.add_argument("--prereg", default=DEFAULT_PREREG)
    build.add_argument("--output", default=f"{DEFAULT_RESULTS}/candidate.py")
    instrument = sub.add_parser("instrument")
    instrument.add_argument("--prereg", default=DEFAULT_PREREG)
    instrument.add_argument("--candidate", default=f"{DEFAULT_RESULTS}/candidate.py")
    instrument.add_argument("--output", default=f"{DEFAULT_RESULTS}/instrumentation.json")
    stage = sub.add_parser("stage")
    stage.add_argument("--prereg", default=DEFAULT_PREREG)
    stage.add_argument("--candidate", default=f"{DEFAULT_RESULTS}/candidate.py")
    stage.add_argument(
        "--block",
        choices=("stage_p_train", "stage_p_validation", "stage_s_holdout"),
        required=True,
    )
    stage.add_argument("--output", required=True)
    args = parser.parse_args()

    prereg = load_prereg(args.prereg)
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
        document = {
            "schema_version": 1,
            "kind": "pipe7_opening_microstructure_instrumentation",
            "captured_at": dt.datetime.now(dt.timezone.utc).isoformat(),
            "source": "python tools/pipe7_opening_microstructure.py instrument",
            "candidate_sha256": common.file_sha256(candidate),
            "parent_sha256": parent["source_sha256"],
            "seeds": seeds,
            "opponents": prereg["data"]["heterogeneous_opponents"],
            "wall_seconds": elapsed,
            "summary": summary,
            "rows": rows,
        }
    else:
        seeds = prereg["data"][f"{args.block}_seeds"]
        candidate_rows, candidate_elapsed = common.run_games(candidate, opponents, seeds)
        parent_rows, parent_elapsed = common.run_games(parent_path, opponents, seeds)
        summary = common.summarize_stage(candidate_rows, parent_rows)
        document = {
            "schema_version": 1,
            "kind": "pipe7_opening_microstructure_stage",
            "captured_at": dt.datetime.now(dt.timezone.utc).isoformat(),
            "source": (
                "python tools/pipe7_opening_microstructure.py "
                f"stage --block {args.block}"
            ),
            "block": args.block,
            "candidate_sha256": common.file_sha256(candidate),
            "parent_sha256": parent["source_sha256"],
            "seeds": seeds,
            "opponents": prereg["data"]["heterogeneous_opponents"],
            "wall_seconds": candidate_elapsed + parent_elapsed,
            "candidate_rows": candidate_rows,
            "parent_rows": parent_rows,
            "summary": summary,
        }
    write_json(ROOT / args.output, document)
    print(json.dumps(summary, indent=2))


_SUFFIX = r'''
# SELF-DEVELOPED PIPE7 OPENING MICROSTRUCTURE
_OPEN_MICRO_PARENT = agent
_OPEN_MICRO_PRESSURE = {}
_OPEN_MICRO_REPORT = dict(
    opening_step0_transforms=0,
    opening_step1_prefix_removed=0,
    opening_pressure_buys=0,
    opening_pressure_sells=0,
    opening_errors=0,
)


def _open_micro_standard_config(configuration):
    return configuration is None or all(
        configuration.get(k, v) == v
        for k, v in [
            ('boardSize', 10),
            ('turnsPerDay', 24),
            ('shedCapacity', 100),
            ('maxMarketOrdersPerTurn', 10),
            ('startingMoney', 3000),
        ]
    )


def agent(observation, configuration=None):
    action = _OPEN_MICRO_PARENT(observation, configuration)
    try:
        step = int(observation.get('step', 0))
        player = int(observation.get('player', 0))
        if step == 0:
            _OPEN_MICRO_PRESSURE[player] = False
            _OPEN_MICRO_REPORT.update(
                opening_step0_transforms=0,
                opening_step1_prefix_removed=0,
                opening_pressure_buys=0,
                opening_pressure_sells=0,
                opening_errors=0,
            )
        if not _open_micro_standard_config(configuration):
            _OPEN_MICRO_REPORT.update(getattr(_OPEN_MICRO_PARENT, 'telemetry', {}))
            return action
        market = [list(order) for order in (action.get('market') or [])]
        if step == 0 and market == [
            ['BUY_PRODUCT', 'WHEAT', 5],
            ['BUY_PRODUCT', 'WHEAT', 10],
            ['SELL', 'WHEAT', 60],
        ]:
            _OPEN_MICRO_PRESSURE[player] = False
            _OPEN_MICRO_REPORT['opening_step0_transforms'] += 1
            action = dict(action, market=[
                ['BUY_PRODUCT', 'WHEAT', 7],
                ['SELL', 'WHEAT', 2],
            ])
        elif step == 1 and len(market) >= 2 and market[:2] == [
            ['SELL', 'WHEAT', 13],
            ['BUY_PRODUCT', 'WHEAT', 5],
        ]:
            market = market[2:]
            _OPEN_MICRO_REPORT['opening_step1_prefix_removed'] += 1
            own_money = float(observation['farms'][player].get('money', 0.0) or 0.0)
            if own_money >= 2860:
                market = [['BUY_PRODUCT', 'WHEAT', 30]] + market[:9]
                _OPEN_MICRO_PRESSURE[player] = True
                _OPEN_MICRO_REPORT['opening_pressure_buys'] += 1
            else:
                _OPEN_MICRO_PRESSURE[player] = False
            action = dict(action, market=market)
        elif step == 2 and _OPEN_MICRO_PRESSURE.get(player):
            market = [['SELL', 'WHEAT', 30]] + market[:9]
            _OPEN_MICRO_PRESSURE[player] = False
            _OPEN_MICRO_REPORT['opening_pressure_sells'] += 1
            action = dict(action, market=market)
    except Exception:
        _OPEN_MICRO_REPORT['opening_errors'] += 1
    _OPEN_MICRO_REPORT.update(getattr(_OPEN_MICRO_PARENT, 'telemetry', {}))
    return action


agent.telemetry = _OPEN_MICRO_REPORT
agent = globals().pop('agent')
'''


if __name__ == "__main__":
    main()
