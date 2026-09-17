#!/usr/bin/env python3
"""Diagnostic census for named tape fork triggers."""
from __future__ import annotations

import argparse
import datetime as dt
import json
import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools import pipe7_joint_terminal_assignment as common  # noqa: E402
from tools.isolated_file_agent import IsolatedFileAgent, action_digest  # noqa: E402
from tools.tape_factory import record_episode  # noqa: E402


PREREG = ROOT / "src/agent/experiments/prereg/tape_fork_trigger_census.json"
DEFAULT_OUTPUT = ROOT / "src/agent/experiments/results/tape_fork_trigger_census/survey.json"


def load_prereg(path: Path = PREREG) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def resolve_opponents(prereg: dict) -> dict[str, Path]:
    out = {}
    for name, item in prereg["data"]["opponents"].items():
        path = ROOT / item["path"]
        actual = common.sha256_bytes(common.canonical_bytes(path))
        if actual != item["source_sha256"]:
            raise ValueError(f"opponent SHA-256 mismatch: {name}: {actual}")
        out[name] = path
    return out


def flatten_forks(recorded: dict) -> dict:
    events = recorded.get("fork_events") or {}
    f1 = events.get("F1_first_two_shops_step_144") or {}
    f2 = events.get("F2_yarn_in_first_two") or {}
    f4 = events.get("F4_later_shop_unlocks") or []
    return {
        "f1_step": f1.get("step"),
        "f1_pair": list(f1.get("pair") or []),
        "f2_yarn": bool(f2.get("yarn_in_first_two")),
        "f2_plan_id": f2.get("plan_id"),
        "f2_route_kind": f2.get("route_kind"),
        "f3_final_plan": bool(events.get("F3_final_plan_step_648")),
        "f4_count": len(f4),
        "f4_steps": [item.get("step") for item in f4],
    }


def run_survey(prereg: dict) -> tuple[list[dict], float]:
    from kaggle_environments import make  # noqa: F401  # imported here to fail before partial rows

    rows = []
    opponents = resolve_opponents(prereg)
    begun = time.perf_counter()
    production_path = ROOT / prereg["controls"]["production_source"]["path"]
    for opponent_name, opponent_path in opponents.items():
        with IsolatedFileAgent(production_path, startup_timeout=120, action_timeout=120,
                               reload_on_reset=True) as production, \
                IsolatedFileAgent(opponent_path, startup_timeout=120, action_timeout=120,
                                  reload_on_reset=True) as opponent:
            for seed in prereg["data"]["survey_seeds"]:
                for seat in (0, 1):
                    production.reset()
                    opponent.reset()
                    recorded = record_episode(
                        production, seed=seed, seat=seat,
                        opponent=opponent, opponent_id=opponent_name,
                    )
                    rewards = recorded.get("rewards") or [0.0, 0.0]
                    own = float(rewards[seat] if seat < len(rewards) else 0.0)
                    other = float(rewards[1 - seat] if len(rewards) > 1 else 0.0)
                    rows.append({
                        "opponent": opponent_name,
                        "seed": int(seed),
                        "seat": int(seat),
                        "status": recorded.get("status"),
                        "failure": recorded.get("crash"),
                        "illegal": bool(recorded.get("illegal")),
                        "n_actions": int(recorded.get("n_actions") or 0),
                        "action_sha256": recorded.get("action_sha256")
                        or action_digest(recorded.get("submitted_actions") or []),
                        "reward": own,
                        "opponent_reward": other,
                        "margin": own - other,
                        "forks": flatten_forks(recorded),
                        "route": recorded.get("route") or {},
                    })
    return rows, time.perf_counter() - begun


def _add_group(groups: dict, key: str, row: dict) -> None:
    groups.setdefault(key, []).append(row)


def _group_summary(rows: list[dict]) -> dict:
    margins = [float(row["margin"]) for row in rows]
    seeds = sorted({int(row["seed"]) for row in rows})
    return {
        "n": len(rows),
        "seed_clusters": len(seeds),
        "margin_mean": sum(margins) / len(margins) if margins else 0.0,
        "margin_min": min(margins) if margins else 0.0,
        "margin_max": max(margins) if margins else 0.0,
        "margin_stdev": statistics.pstdev(margins) if len(margins) > 1 else 0.0,
        "seeds": seeds,
    }


def summarize_rows(rows: list[dict]) -> dict:
    groups = {}
    for row in rows:
        forks = row.get("forks") or {}
        pair = forks.get("f1_pair") or []
        _add_group(groups, "F1:" + "|".join(pair or ["missing"]), row)
        _add_group(groups, "F2:yarn=%s" % bool(forks.get("f2_yarn")), row)
        _add_group(groups, "F3:final=%s" % bool(forks.get("f3_final_plan")), row)
        _add_group(groups, "F4:count=%s" % int(forks.get("f4_count") or 0), row)
    unknown_plan0 = sum(
        (row.get("route") or {}).get("plan_id") == 0 and
        (row.get("route") or {}).get("route_kind") == "unknown"
        for row in rows
    )
    return {
        "games": len(rows),
        "done_done": sum(row.get("status") == ["DONE", "DONE"] for row in rows),
        "hard_failures": sum(
            bool(row.get("failure")) or bool(row.get("illegal")) or
            row.get("status") != ["DONE", "DONE"] or int(row.get("n_actions") or 0) != 719
            for row in rows
        ),
        "unknown_plan0": unknown_plan0,
        "forks": {key: _group_summary(value) for key, value in sorted(groups.items())},
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--prereg", default=str(PREREG))
    parser.add_argument("--output", default=str(DEFAULT_OUTPUT))
    args = parser.parse_args()
    prereg = load_prereg(Path(args.prereg))
    rows, elapsed = run_survey(prereg)
    summary = summarize_rows(rows)
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    doc = {
        "schema_version": 1,
        "kind": "tape_fork_trigger_census",
        "captured_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "source": "python tools/tape_fork_trigger_census.py",
        "seeds": prereg["data"]["survey_seeds"],
        "opponents": prereg["data"]["opponents"],
        "wall_seconds": elapsed,
        "summary": summary,
        "rows": rows,
    }
    output.write_text(json.dumps(doc, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
