#!/usr/bin/env python3
"""Audit top-tier supply-pressure labels for actionable trigger coverage.

This is an offline diagnostic. It joins the tracked top-tier label artifact
with local raw replay observations to recover current self shed inventory, then
summarizes whether a visible opponent supply-pressure trigger would coincide
with our own sellable or harvestable units.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from tools.replay_io import load_episode  # noqa: E402


def _safe_int(value, default=0):
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _safe_float(value, default=0.0):
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _self_shed_by_step(raw_replay_root, sequence):
    path = os.path.join(raw_replay_root, sequence["raw_path"])
    replay = load_episode(path)
    seat = int(sequence["seat"])
    out = {}
    for index, row in enumerate(replay.get("steps") or []):
        step = row[seat] if isinstance(row, list) and seat < len(row) else {}
        obs = (step or {}).get("observation") or {}
        private = obs.get("private") if isinstance(obs.get("private"), dict) else {}
        shed = private.get("shed") if isinstance(private.get("shed"), dict) else {}
        out[index] = {key: _safe_int(value) for key, value in shed.items()}
    return out


def iter_joined_rows(report, raw_replay_root, product, window):
    window = str(window)
    for sequence in report.get("sequences") or []:
        shed_by_step = _self_shed_by_step(raw_replay_root, sequence)
        for row in sequence.get("labels") or []:
            labels = row.get("labels", {}).get(window, {})
            reachable = row.get("mature_reachable_units", {})
            market = row.get("market", {}).get(product, {})
            step = _safe_int(row.get("step"))
            self_shed = shed_by_step.get(step, {}).get(product, 0)
            self_reachable = (
                reachable.get("self", {}).get(window, {}).get(product, 0)
            )
            opponent_reachable = (
                reachable.get("opponent", {}).get(window, {}).get(product, 0)
            )
            yield {
                "team": sequence.get("team"),
                "episode_id": sequence.get("episode_id"),
                "seat": sequence.get("seat"),
                "step": step,
                "day": _safe_int(row.get("day")),
                "hour": _safe_int(row.get("hour")),
                "product": product,
                "window": int(window),
                "price": _safe_float(market.get("price")),
                "market_inventory": _safe_float(market.get("inventory")),
                "self_shed": _safe_int(self_shed),
                "self_reachable": _safe_int(self_reachable),
                "self_executable_units": _safe_int(self_shed) + _safe_int(self_reachable),
                "opponent_reachable": _safe_int(opponent_reachable),
                "future_self_sell": _safe_int(
                    labels.get("self_sell_volume", {}).get(product, 0)
                ),
                "future_opponent_sell": _safe_int(
                    labels.get("opponent_sell_volume", {}).get(product, 0)
                ),
            }


def summarize_coverage(
        rows, day_min, day_max, visible_threshold, sell_threshold,
        self_threshold, example_limit=20):
    scoped = [row for row in rows if day_min <= row["day"] <= day_max]
    visible = [
        row for row in scoped
        if row["opponent_reachable"] >= visible_threshold
    ]
    label_positive = [
        row for row in scoped
        if row["future_opponent_sell"] >= sell_threshold
    ]
    actionable = [
        row for row in visible
        if row["self_executable_units"] >= self_threshold
    ]
    true_positive = [
        row for row in visible
        if row["future_opponent_sell"] >= sell_threshold
    ]
    actionable_true_positive = [
        row for row in actionable
        if row["future_opponent_sell"] >= sell_threshold
    ]
    false_visible = [
        row for row in visible
        if row["future_opponent_sell"] < sell_threshold
    ]
    missed_label = [
        row for row in label_positive
        if row["opponent_reachable"] < visible_threshold
    ]
    by_day = Counter(row["day"] for row in scoped)
    visible_by_day = Counter(row["day"] for row in visible)
    action_by_day = Counter(row["day"] for row in actionable)
    return {
        "scoped_rows": len(scoped),
        "visible_pressure_rows": len(visible),
        "label_positive_rows": len(label_positive),
        "actionable_visible_rows": len(actionable),
        "visible_true_positive_rows": len(true_positive),
        "actionable_true_positive_rows": len(actionable_true_positive),
        "false_visible_rows": len(false_visible),
        "missed_label_positive_rows": len(missed_label),
        "rates": {
            "visible_over_scoped": len(visible) / len(scoped) if scoped else 0.0,
            "label_over_scoped": len(label_positive) / len(scoped) if scoped else 0.0,
            "actionable_over_visible": len(actionable) / len(visible) if visible else 0.0,
            "precision_visible": len(true_positive) / len(visible) if visible else 0.0,
            "recall_visible": len(true_positive) / len(label_positive) if label_positive else 0.0,
            "precision_actionable": (
                len(actionable_true_positive) / len(actionable) if actionable else 0.0
            ),
        },
        "by_day": {
            str(day): {
                "rows": by_day.get(day, 0),
                "visible_pressure_rows": visible_by_day.get(day, 0),
                "actionable_visible_rows": action_by_day.get(day, 0),
            }
            for day in range(day_min, day_max + 1)
        },
        "examples": {
            "actionable_visible": actionable[:example_limit],
            "false_visible": false_visible[:example_limit],
            "missed_label_positive": missed_label[:example_limit],
        },
    }


def build_report(
        diagnostic_path, raw_replay_root, product="MELON", window=24,
        day_min=9, day_max=11, visible_threshold=24, sell_threshold=12,
        self_threshold=1):
    with open(diagnostic_path, encoding="utf-8") as source:
        diagnostic = json.load(source)
    rows = list(iter_joined_rows(diagnostic, raw_replay_root, product, window))
    return {
        "id": "top-tier-pressure-coverage-001",
        "schema_version": 1,
        "scope": "offline top-tier supply-pressure trigger coverage audit",
        "source_diagnostic": os.path.relpath(os.path.abspath(diagnostic_path), ROOT),
        "raw_replay_root": raw_replay_root,
        "parameters": {
            "product": product,
            "window": int(window),
            "day_min": int(day_min),
            "day_max": int(day_max),
            "visible_threshold": int(visible_threshold),
            "sell_threshold": int(sell_threshold),
            "self_threshold": int(self_threshold),
        },
        "summary": summarize_coverage(
            rows, int(day_min), int(day_max), int(visible_threshold),
            int(sell_threshold), int(self_threshold),
        ),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--diagnostic", default="replay_catalog/references/top-tier-diagnostics-001.json")
    parser.add_argument("--raw-replay-root", default="replay/reference/top-live/episodes")
    parser.add_argument("--product", default="MELON")
    parser.add_argument("--window", type=int, default=24)
    parser.add_argument("--day-min", type=int, default=9)
    parser.add_argument("--day-max", type=int, default=11)
    parser.add_argument("--visible-threshold", type=int, default=24)
    parser.add_argument("--sell-threshold", type=int, default=12)
    parser.add_argument("--self-threshold", type=int, default=1)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    report = build_report(
        args.diagnostic, args.raw_replay_root, product=args.product,
        window=args.window, day_min=args.day_min, day_max=args.day_max,
        visible_threshold=args.visible_threshold,
        sell_threshold=args.sell_threshold, self_threshold=args.self_threshold,
    )
    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)
    with open(args.output, "w", encoding="utf-8") as destination:
        json.dump(report, destination, indent=2, sort_keys=True)
        destination.write("\n")
    summary = report["summary"]
    print(
        "pressure_coverage rows={scoped_rows} visible={visible_pressure_rows} "
        "actionable={actionable_visible_rows} label_positive={label_positive_rows} "
        "precision={precision_visible:.3f} recall={recall_visible:.3f} output={output}".format(
            output=args.output, **summary, **summary["rates"]
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
