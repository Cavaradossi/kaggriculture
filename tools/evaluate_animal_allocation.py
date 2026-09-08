"""Run the offline detailed E4 grid and emit a compact reproducible report."""
import argparse
from collections import Counter
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from src.agent.ledger.param_grid import build_param_grid  # noqa: E402


KEEP = (
    "binding_constraint", "constraint_slack", "clearable_revenue",
    "terminal_value", "terminal_balance", "min_cash_balance", "shed_peak",
    "shed_overflow", "sale_timing_value_gap", "latest_commitment_day",
    "route_violation_days", "feasible", "violations", "uncertain",
    "ledger_schema_version",
)


def compact(candidate):
    return {
        "params": candidate["params"],
        "score": {key: candidate["score"][key] for key in KEEP},
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="src/agent/experiments/results/e4_l2b.json")
    args = parser.parse_args()
    result = build_param_grid(detailed=True)
    ranked = sorted(result["feasible"],
                    key=lambda c: c["score"]["terminal_value"], reverse=True)
    violations = Counter(
        tuple(candidate["score"]["violations"])
        for candidate in result["candidates"] if candidate["score"] is not None
    )
    report = {
        "schema_version": 1, "stage": "E4", "environment": "kaggriculture 1.32.6",
        "candidate_count": len(result["candidates"]),
        "feasible_count": len(result["feasible"]),
        "baseline_terminal_value": result["baseline_terminal_value"],
        "winner": compact(result["winner"]) if result["winner"] else None,
        "top_candidates": [compact(candidate) for candidate in ranked[:10]],
        "violation_counts": {"|".join(key) if key else "none": value
                             for key, value in violations.items()},
        "status": "closed-unified-timeline-screening",
        "interpretation": (
            "The live 1 COW + 4 SHEEP archetype now shares the crop candidates' "
            "turn-ordered cash, market, shed, task, feed, fertilizer and product "
            "timeline. Terminal balance is a mean-field feasibility score, not a "
            "prediction of live reward; realized shops, weeds and route geometry "
            "remain explicit uncertainties."
        ),
    }
    os.makedirs(os.path.dirname(args.output), exist_ok=True)
    with open(args.output, "w", encoding="utf-8") as handle:
        json.dump(report, handle, ensure_ascii=False, indent=2, sort_keys=True)
        handle.write("\n")


if __name__ == "__main__":
    main()
