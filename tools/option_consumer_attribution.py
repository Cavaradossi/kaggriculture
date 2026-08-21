#!/usr/bin/env python3
"""Summarize option-consumer train deltas.

This is an offline attribution tool. It does not run episodes and does not read
validation or holdout; it only aggregates an existing train matrix artifact.
"""
from __future__ import annotations

import argparse
import json
import os
from collections import defaultdict


def _load(path):
    with open(path, encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data, dict):
        raise ValueError("input must be a JSON object")
    return data


def _mean(values):
    return sum(values) / len(values) if values else 0.0


def _group_rows(rows, keys):
    grouped = defaultdict(list)
    for row in rows:
        grouped[tuple(row.get(key) for key in keys)].append(row)
    result = []
    for key, items in sorted(grouped.items()):
        reward_deltas = [
            float(item["candidate_reward"]) - float(item["control_reward"])
            for item in items
        ]
        margin_deltas = [float(item["delta_margin"]) for item in items]
        result.append({
            **{keys[index]: key[index] for index in range(len(keys))},
            "games": len(items),
            "mean_reward_delta": _mean(reward_deltas),
            "min_reward_delta": min(reward_deltas),
            "mean_margin_delta": _mean(margin_deltas),
            "margin_delta_sum": sum(margin_deltas),
            "negative_reward_rows": sum(1 for value in reward_deltas if value < 0),
            "negative_margin_rows": sum(1 for value in margin_deltas if value < 0),
        })
    return result


def build_attribution(data):
    delta = data.get("candidate_vs_control")
    if not isinstance(delta, dict):
        raise ValueError("input missing candidate_vs_control")
    rows = delta.get("rows")
    if not isinstance(rows, list):
        raise ValueError("candidate_vs_control.rows must be a list")
    for row in rows:
        for key in ("opponent", "seed", "candidate_first", "candidate_reward",
                    "control_reward", "delta_margin"):
            if key not in row:
                raise ValueError("delta row missing %s" % key)

    reward_deltas = [
        float(row["candidate_reward"]) - float(row["control_reward"])
        for row in rows
    ]
    margin_deltas = [float(row["delta_margin"]) for row in rows]
    by_opponent = _group_rows(rows, ("opponent",))
    by_cluster = _group_rows(rows, ("opponent", "seed"))
    by_seat = _group_rows(rows, ("candidate_first",))
    negative_clusters = [
        item for item in by_cluster if item["margin_delta_sum"] < 0
    ]
    worst_reward_row = min(
        rows,
        key=lambda row: float(row["candidate_reward"]) - float(row["control_reward"]),
    ) if rows else None
    if worst_reward_row:
        worst_reward_row = dict(worst_reward_row)
        worst_reward_row["reward_delta"] = (
            float(worst_reward_row["candidate_reward"])
            - float(worst_reward_row["control_reward"])
        )

    return {
        "id": "option-consumer-001-attribution",
        "source_id": data.get("id"),
        "source_status": data.get("status"),
        "scope": "train artifact attribution only; validation and holdout unread",
        "summary": {
            "rows": len(rows),
            "mean_reward_delta": _mean(reward_deltas),
            "min_reward_delta": min(reward_deltas) if reward_deltas else 0.0,
            "mean_margin_delta": _mean(margin_deltas),
            "min_margin_delta": min(margin_deltas) if margin_deltas else 0.0,
            "negative_reward_rows": sum(1 for value in reward_deltas if value < 0),
            "negative_margin_rows": sum(1 for value in margin_deltas if value < 0),
        },
        "by_opponent": by_opponent,
        "by_cluster": by_cluster,
        "by_seat": by_seat,
        "negative_clusters": negative_clusters,
        "worst_reward_row": worst_reward_row,
        "decision": {
            "train_gate": "failed lower-tail despite positive mean",
            "next_step": (
                "Do not tune option thresholds. If continuing P2, instrument "
                "per-day option activation and resource trajectories against "
                "top_tier_cow_sheep_profile before designing a new consumer."
            ),
        },
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--out-json", required=True)
    args = parser.parse_args()
    data = _load(args.input)
    result = build_attribution(data)
    os.makedirs(os.path.dirname(os.path.abspath(args.out_json)), exist_ok=True)
    with open(args.out_json, "w", encoding="utf-8") as handle:
        json.dump(result, handle, indent=2, sort_keys=True)
        handle.write("\n")
    summary = result["summary"]
    print(
        "option_attribution rows={rows} mean_reward_delta={mean_reward_delta:.1f} "
        "min_reward_delta={min_reward_delta:.1f} negative_clusters={neg} output={out}".format(
            rows=summary["rows"],
            mean_reward_delta=summary["mean_reward_delta"],
            min_reward_delta=summary["min_reward_delta"],
            neg=len(result["negative_clusters"]),
            out=args.out_json,
        )
    )


if __name__ == "__main__":
    main()
