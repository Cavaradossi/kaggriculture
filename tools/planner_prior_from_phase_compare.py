#!/usr/bin/env python3
"""Build a compact planning prior from replay phase profiles.

This is descriptive evidence only. It turns a large phase_compare report into a
small set of observed gaps and falsifiable planning hints, without treating
replay correlation as a counterfactual value estimate.
"""
from __future__ import annotations

import argparse
import json
import statistics
from collections import defaultdict
from pathlib import Path


KEY_DAYS = (12, 18, 23, 27, 29)
PRODUCTS = (
    "WHEAT",
    "CARROT",
    "TOMATO",
    "STRAWBERRY",
    "MELON",
    "EGG",
    "MILK",
    "WOOL",
    "FERTILIZER",
)


def mean(values):
    return statistics.fmean(values) if values else None


def safe_float(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def phase_value(row, phase, key):
    value = ((row.get("phase_counts") or {}).get(phase) or {}).get(key)
    return safe_float(value) or 0.0


def first_land_day(row, quadrants):
    days = []
    for event in row.get("land_unlocks") or []:
        try:
            if int(event.get("quadrants", event.get("total_quadrants", 0))) >= quadrants:
                days.append(int(event.get("day")))
        except (TypeError, ValueError):
            continue
    return min(days) if days else None


def group_rows(rows):
    grouped = defaultdict(list)
    for row in rows:
        grouped[(row.get("group"), row.get("role"))].append(row)
    return dict(grouped)


def summarize_rows(rows):
    crop_keys = sorted({key for row in rows for key in (row.get("peak_crops") or {})})
    animal_keys = sorted({key for row in rows for key in (row.get("peak_animals") or {})})
    result = {
        "rows": len(rows),
        "reward_mean": mean([safe_float(row.get("reward")) for row in rows if safe_float(row.get("reward")) is not None]),
        "margin_mean": mean([safe_float(row.get("margin")) for row in rows if safe_float(row.get("margin")) is not None]),
        "production_sell_commands_mean": mean([phase_value(row, "production", "verb:SELL") for row in rows]),
        "liquidation_sell_commands_mean": mean([phase_value(row, "liquidation", "verb:SELL") for row in rows]),
        "land3_day_mean": mean([day for row in rows for day in [first_land_day(row, 3)] if day is not None]),
        "day_end_cash_mean": {},
        "production_sell_units_mean": {},
        "peak_crops_mean": {},
        "peak_animals_mean": {},
    }
    for day in KEY_DAYS:
        values = []
        for row in rows:
            snapshot = (row.get("day_end") or {}).get(str(day)) or {}
            value = safe_float(snapshot.get("money"))
            if value is not None:
                values.append(value)
        result["day_end_cash_mean"][str(day)] = mean(values)
    for product in PRODUCTS:
        result["production_sell_units_mean"][product] = mean([
            phase_value(row, "production", f"sell:{product}") for row in rows
        ])
    for product in crop_keys:
        result["peak_crops_mean"][product] = mean([
            safe_float((row.get("peak_crops") or {}).get(product)) or 0.0
            for row in rows
        ])
    for animal in animal_keys:
        result["peak_animals_mean"][animal] = mean([
            safe_float((row.get("peak_animals") or {}).get(animal)) or 0.0
            for row in rows
        ])
    return result


def diff_metric(left, right, key):
    lv = left.get(key)
    rv = right.get(key)
    if lv is None or rv is None:
        return None
    return lv - rv


def nested_diff(left, right, section):
    keys = sorted(set(left.get(section) or {}) | set(right.get(section) or {}))
    output = {}
    for key in keys:
        lv = (left.get(section) or {}).get(key)
        rv = (right.get(section) or {}).get(key)
        output[key] = None if lv is None or rv is None else lv - rv
    return output


def build_prior(phase_report, top_loss_catalog=None):
    groups = group_rows(phase_report.get("rows") or [])
    summaries = {
        "%s:%s" % key: summarize_rows(rows)
        for key, rows in sorted(groups.items())
    }
    winner = summaries.get("top_loss:loss_winner_seat")
    loser = summaries.get("top_loss:top_loss_seat")
    v44 = next((value for key, value in summaries.items() if key.startswith("56258575:")), None)
    contrasts = {}
    if winner and loser:
        contrasts["top_loss_winner_minus_loser"] = {
            "production_sell_commands_mean": diff_metric(winner, loser, "production_sell_commands_mean"),
            "liquidation_sell_commands_mean": diff_metric(winner, loser, "liquidation_sell_commands_mean"),
            "land3_day_mean": diff_metric(winner, loser, "land3_day_mean"),
            "day_end_cash_mean": nested_diff(winner, loser, "day_end_cash_mean"),
            "production_sell_units_mean": nested_diff(winner, loser, "production_sell_units_mean"),
            "peak_crops_mean": nested_diff(winner, loser, "peak_crops_mean"),
            "peak_animals_mean": nested_diff(winner, loser, "peak_animals_mean"),
        }
    if winner and v44:
        contrasts["top_loss_winner_minus_v44"] = {
            "production_sell_commands_mean": diff_metric(winner, v44, "production_sell_commands_mean"),
            "liquidation_sell_commands_mean": diff_metric(winner, v44, "liquidation_sell_commands_mean"),
            "land3_day_mean": diff_metric(winner, v44, "land3_day_mean"),
            "day_end_cash_mean": nested_diff(winner, v44, "day_end_cash_mean"),
            "production_sell_units_mean": nested_diff(winner, v44, "production_sell_units_mean"),
            "peak_crops_mean": nested_diff(winner, v44, "peak_crops_mean"),
            "peak_animals_mean": nested_diff(winner, v44, "peak_animals_mean"),
        }
    quality = None
    if top_loss_catalog:
        teams = top_loss_catalog.get("leaderboard") or []
        losses = [loss for team in teams for loss in team.get("losses") or []]
        quality = {
            "captured_at": top_loss_catalog.get("captured_at"),
            "n_losses": len(losses),
            "min_loss_margin": min((loss.get("loss_margin") for loss in losses), default=None),
            "median_loss_margin": statistics.median([loss.get("loss_margin") for loss in losses]) if losses else None,
            "max_action_match_rate": max((loss.get("seat_action_match_rate") for loss in losses), default=None),
            "losses_per_team_target": (top_loss_catalog.get("selection_policy") or {}).get("losses_per_team"),
            "scan_limit": (top_loss_catalog.get("selection_policy") or {}).get("scan_limit"),
            "teams": [
                {
                    "rank": team.get("rank"),
                    "team_id": team.get("team_id"),
                    "scanned_public": team.get("scanned_public"),
                    "candidate_losses_in_scan": team.get("candidate_losses_in_scan"),
                    "kept_losses": team.get("n_losses"),
                    "skipped_close_losses": team.get("skipped_close_losses"),
                    "skipped_action_similar_losses": team.get("skipped_action_similar_losses"),
                }
                for team in teams
            ],
        }
    return {
        "schema_version": 1,
        "kind": "continuation_aware_planner_prior",
        "source": "tools/planner_prior_from_phase_compare.py",
        "phase_compare_source": phase_report.get("source"),
        "warning": "Descriptive replay prior only; not counterfactual value or promotion evidence.",
        "sample_quality": quality,
        "groups": summaries,
        "contrasts": contrasts,
        "planning_hints": [
            {
                "id": "production_turnover_gap",
                "observation": "Filtered top-loss winners show more production-phase SELL activity than the defeated top seats and source-locked V44.",
                "prediction": "A useful planner must improve paired W/D/L through continuation-aware inventory turnover, not merely increase SELL count.",
                "status": "WEAK_PRIOR",
            },
            {
                "id": "terminal_liquidation_not_primary",
                "observation": "Top-loss winners do not show larger liquidation SELL command counts than top-loss losers.",
                "prediction": "A terminal-only patch should not explain the observed gap; reject variants that only move day-27+ actions.",
                "status": "WEAK_PRIOR",
            },
            {
                "id": "portfolio_and_reserve_coupling",
                "observation": "Product and animal exposure differ across groups, so market actions must be interpreted with crop, herd, reserve, and future-plan context.",
                "prediction": "Planner candidates that ignore future parent sales, feed reserves, harvest/drop capacity, or crop maturity should regress protection cells.",
                "status": "WEAK_PRIOR",
            },
        ],
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--phase-compare", required=True)
    parser.add_argument("--top-loss-catalog")
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    phase_report = json.loads(Path(args.phase_compare).read_text(encoding="utf-8"))
    top_loss_catalog = (
        json.loads(Path(args.top_loss_catalog).read_text(encoding="utf-8"))
        if args.top_loss_catalog else None
    )
    report = build_prior(phase_report, top_loss_catalog=top_loss_catalog)
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({
        "output": str(output),
        "groups": len(report["groups"]),
        "contrasts": sorted(report["contrasts"]),
        "hints": [hint["id"] for hint in report["planning_hints"]],
    }, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
