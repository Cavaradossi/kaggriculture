#!/usr/bin/env python3
"""Run the immutable h5 release confirmation registered for seeds 5472-5479."""
from __future__ import annotations

import argparse
import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.sale_race_continuation import resolve_source, sha256  # noqa: E402
from tools.sale_race_stage_p import _cluster_scores, _one_task  # noqa: E402

PREREG = ROOT / "src/agent/experiments/prereg/h5_sale_race_release_confirmation.json"
DEFAULT_OUT = ROOT / "src/agent/experiments/results/h5_sale_race_release_confirmation/confirmation.json"


def cvar10(values):
    ordered = sorted(float(value) for value in values)
    count = max(1, (len(ordered) + 9) // 10)
    return sum(ordered[:count]) / count


def confirm(prereg, source_root, workers=4):
    sources = prereg["sources"]
    candidate = resolve_source(sources["candidate"], source_root)
    control = resolve_source(sources["control"], source_root)
    if sha256(candidate) != sources["candidate_sha256"]:
        raise RuntimeError("candidate source hash mismatch")
    if sha256(control) != sources["control_sha256"]:
        raise RuntimeError("control source hash mismatch")

    tasks = []
    for opponent_id, raw_path in prereg["data"]["opponents"].items():
        opponent = resolve_source(raw_path, source_root)
        if not opponent.is_file():
            raise FileNotFoundError(opponent)
        for seed in prereg["data"]["confirmation_seeds"]:
            for seat in (0, 1):
                tasks.append((str(candidate), str(control), str(opponent), opponent_id,
                              seed, seat, 5))

    rows = []
    started = time.perf_counter()
    with ProcessPoolExecutor(max_workers=workers) as pool:
        futures = [pool.submit(_one_task, task) for task in tasks]
        for future in as_completed(futures):
            rows.append(future.result())
    rows.sort(key=lambda row: (row["opponent"], row["seed"], row["seat"]))
    summary = _cluster_scores(rows, 5)
    failures = [row for row in rows if row["candidate_failure"] or row["target_failure"]
                or row["candidate_status"] != ["DONE", "DONE"]
                or row["target_status"] != ["DONE", "DONE"]
                or row["telemetry"].get("lp_errors", 0)]
    nontrigger_mismatches = [row for row in rows
                             if row["telemetry"].get("lp_horizon_turns", 0) == 0
                             and row["changed_actions"] != 0]
    reasons = []
    if failures:
        reasons.append("crash_error_timeout_or_not_done")
    if summary["wilson_ci_low"] <= 0.5:
        reasons.append("wilson_superiority_failed")
    if min(summary["opponent_scores"].values()) < 0.5:
        reasons.append("opponent_protection_failed")
    if not any(row["changed_actions"] > 0 for row in rows):
        reasons.append("compiled_rule_did_not_change_actions")
    if nontrigger_mismatches:
        reasons.append("nontrigger_action_mismatch")
    margins = [row["seat_sum_delta"] for row in summary["clusters"]]
    return {
        "kind": "h5_sale_race_release_confirmation",
        "captured_at": datetime.now(timezone.utc).isoformat(),
        "source": "python tools/h5_release_confirmation.py run",
        "card_id": prereg["card_id"],
        "candidate_sha256": sha256(candidate), "control_sha256": sha256(control),
        "rows": rows,
        "paired": summary,
        "diagnostics": {
            "mean_seed_cluster_margin": sum(margins) / len(margins),
            "cvar10_seed_cluster_margin": cvar10(margins),
            "triggered_trajectories": sum(row["telemetry"].get("lp_horizon_turns", 0) > 0 for row in rows),
            "nontrigger_action_mismatches": len(nontrigger_mismatches),
        },
        "summary": {"tasks": len(tasks), "games": len(tasks) * 2,
                    "failures": len(failures),
                    "wall_clock_seconds": round(time.perf_counter() - started, 3)},
        "gate": {"passed": not reasons, "reasons": reasons},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("run",))
    parser.add_argument("--source-root", default=r"D:\project\Kaggriculture")
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args()
    prereg = json.loads(PREREG.read_text(encoding="utf-8"))
    report = confirm(prereg, args.source_root, args.workers)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"paired": report["paired"], "diagnostics": report["diagnostics"],
                      "summary": report["summary"], "gate": report["gate"]}, indent=2))
    return 0 if report["gate"]["passed"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
