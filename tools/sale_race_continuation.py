#!/usr/bin/env python3
"""Instrument the preregistered EXP283 Stage-P sale-race window."""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.isolated_file_agent import IsolatedFileAgent, ObservedAgent  # noqa: E402

PREREG = ROOT / "src/agent/experiments/prereg/ledger_pruned_sale_race_continuation.json"
DEFAULT_OUT = ROOT / "src/agent/experiments/results/ledger_pruned_sale_race_continuation/instrumentation.json"


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def resolve_source(path, source_root):
    candidate = Path(path)
    if candidate.is_absolute():
        return candidate
    local = ROOT / candidate
    if local.is_file():
        return local
    return Path(source_root) / candidate


def run(agent, opponent, seed, seat):
    from kaggle_environments import make

    observed = ObservedAgent(agent)
    pair = [observed, opponent] if seat == 0 else [opponent, observed]
    env = make("kaggriculture", configuration={"seed": int(seed)})
    env.run(pair)
    rewards = [float(row.reward or 0.0) for row in env.state]
    return {
        "status": [str(row.status) for row in env.state],
        "reward": rewards[seat],
        "opponent_reward": rewards[1 - seat],
        "actions": observed.actions,
        "failure": observed.failure,
        "telemetry": deepcopy(agent.telemetry()),
    }


def action_delta(candidate, parent):
    changed = []
    market_changed = []
    for step, (left, right) in enumerate(zip(candidate, parent)):
        if left != right:
            changed.append(step)
        if (left or {}).get("market") != (right or {}).get("market"):
            market_changed.append(step)
    return {
        "changed_actions": len(changed),
        "first_changed_step": changed[0] if changed else None,
        "last_changed_step": changed[-1] if changed else None,
        "changed_market_actions": len(market_changed),
        "changed_outside_exp283_window": sum(step < 216 or step >= 696 for step in changed),
    }


def instrument(prereg, source_root):
    sources = prereg["sources"]
    parent = resolve_source(sources["parent"], source_root)
    target = resolve_source(sources["parity_target"], source_root)
    if sha256(parent) != sources["parent_sha256"]:
        raise RuntimeError("parent source hash mismatch")
    if sha256(target) != sources["parity_target_sha256"]:
        raise RuntimeError("parity target source hash mismatch")

    rows = []
    started = time.perf_counter()
    for opponent_id, raw_path in prereg["data"]["opponents"].items():
        opponent_path = resolve_source(raw_path, source_root)
        if not opponent_path.is_file():
            raise FileNotFoundError(opponent_path)
        for seed in prereg["data"]["instrumentation_seeds"]:
            for seat in (0, 1):
                with IsolatedFileAgent(target, startup_timeout=120, action_timeout=120) as target_agent:
                    with IsolatedFileAgent(parent, startup_timeout=120, action_timeout=120) as parent_agent:
                        with IsolatedFileAgent(opponent_path, startup_timeout=120, action_timeout=120) as opponent:
                            target_run = run(target_agent, opponent, seed, seat)
                            opponent.reset()
                            parent_run = run(parent_agent, opponent, seed, seat)
                telemetry = target_run["telemetry"]
                delta = action_delta(target_run["actions"], parent_run["actions"])
                rows.append({
                    "opponent": opponent_id,
                    "seed": seed,
                    "seat": seat,
                    "target_status": target_run["status"],
                    "parent_status": parent_run["status"],
                    "target_failure": target_run["failure"],
                    "parent_failure": parent_run["failure"],
                    "target_reward": target_run["reward"],
                    "parent_reward": parent_run["reward"],
                    "reward_delta": target_run["reward"] - parent_run["reward"],
                    "race_clone_turns": int(telemetry.get("race_clone_turns", 0)),
                    "race_horizon_turns": int(telemetry.get("race_horizon_turns", 0)),
                    "race_lost_races": int(telemetry.get("race_lost_races", 0)),
                    "race_escalations": int(telemetry.get("race_escalations", 0)),
                    "race_errors": int(telemetry.get("race_errors", 0)),
                    **delta,
                })
    triggered_clusters = {
        (row["opponent"], row["seed"])
        for row in rows if row["race_horizon_turns"] > 0
    }
    action_clusters = {
        (row["opponent"], row["seed"])
        for row in rows if row["changed_actions"] > 0
    }
    failures = [row for row in rows if row["target_failure"] or row["parent_failure"]
                or row["target_status"] != ["DONE", "DONE"]
                or row["parent_status"] != ["DONE", "DONE"]]
    reasons = []
    if failures:
        reasons.append("crash_or_not_done")
    if sum(row["race_errors"] for row in rows):
        reasons.append("race_telemetry_errors")
    if len(triggered_clusters) < 2:
        reasons.append("fewer_than_two_triggered_seed_clusters")
    if not action_clusters:
        reasons.append("mechanism_triggered_but_no_action_effect")
    return {
        "kind": "ledger_pruned_sale_race_instrumentation",
        "captured_at": datetime.now(timezone.utc).isoformat(),
        "source": "python tools/sale_race_continuation.py instrument",
        "card_id": prereg["card_id"],
        "parent_sha256": sha256(parent),
        "parity_target_sha256": sha256(target),
        "rows": rows,
        "summary": {
            "games": len(rows),
            "triggered_seed_clusters": len(triggered_clusters),
            "action_changed_seed_clusters": len(action_clusters),
            "race_clone_turns": sum(row["race_clone_turns"] for row in rows),
            "race_lost_races": sum(row["race_lost_races"] for row in rows),
            "race_escalations": sum(row["race_escalations"] for row in rows),
            "changed_actions": sum(row["changed_actions"] for row in rows),
            "changed_outside_exp283_window": sum(row["changed_outside_exp283_window"] for row in rows),
            "failures": len(failures),
            "wall_clock_seconds": round(time.perf_counter() - started, 3),
        },
        "gate": {"passed": not reasons, "reasons": reasons},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("instrument",))
    parser.add_argument("--source-root", default=r"D:\project\Kaggriculture")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args()
    prereg = json.loads(PREREG.read_text(encoding="utf-8"))
    report = instrument(prereg, args.source_root)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"summary": report["summary"], "gate": report["gate"]}, indent=2))
    return 0 if report["gate"]["passed"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
