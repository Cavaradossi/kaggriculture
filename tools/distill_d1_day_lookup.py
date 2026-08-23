#!/usr/bin/env python3
"""Distill accepted D1 plans into a deterministic day-to-option lookup."""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PREREG = os.path.join(ROOT, "src", "agent", "experiments", "prereg", "d1_teacher_distill.json")
RESULT_ROOT = os.path.join(ROOT, "src", "agent", "experiments", "results", "frontier_oracle_gap_reverify")
REPLAY = os.path.join(RESULT_ROOT, "d1_beam32_full.json")
YARN = os.path.join(RESULT_ROOT, "d1_beam32_vs_yarn14.json")
PRODUCTION = "production_continuation"
CONSENSUS_MIN = 0.60


def _sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _plan_map(row):
    return {int(day): str(option) for day, option in row["best_plan"]}


def _select(rows, replay_ids=(), yarn_seeds=()):
    replay_ids = {int(value) for value in replay_ids}
    yarn_seeds = {int(value) for value in yarn_seeds}
    return [
        row for row in rows
        if ("episode_id" in row and int(row["episode_id"]) in replay_ids)
        or ("seed" in row and int(row["seed"]) in yarn_seeds)
    ]


def _metrics(rows, lookup, fallback_days):
    total = hits = fallback = 0
    by_day = {}
    for row in rows:
        for day, actual in _plan_map(row).items():
            predicted = lookup.get(str(day), PRODUCTION)
            total += 1
            hits += int(predicted == actual)
            fallback += int(day in fallback_days)
            bucket = by_day.setdefault(str(day), {"n": 0, "hits": 0})
            bucket["n"] += 1
            bucket["hits"] += int(predicted == actual)
    return {
        "n_labels": total,
        "exact_option_fidelity": hits / total if total else 0.0,
        "fallback_coverage": fallback / total if total else 1.0,
        "by_day": by_day,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    prereg = json.load(open(PREREG, encoding="utf-8"))
    replay = json.load(open(REPLAY, encoding="utf-8"))["games"]
    yarn = json.load(open(YARN, encoding="utf-8"))["games"]
    splits = prereg["splits"]
    train = _select(replay + yarn, splits["train_replay_episode_ids"], splits["train_yarn14_seeds"])
    validation = _select(replay + yarn, splits["validation_replay_episode_ids"], splits["validation_yarn14_seeds"])
    holdout_seeds = set(splits["sealed_holdout_yarn14_seeds"])
    if any(int(row.get("seed", -1)) in holdout_seeds for row in train + validation):
        raise SystemExit("sealed holdout leaked into train/validation")
    votes = {}
    for row in train:
        for day, option in _plan_map(row).items():
            votes.setdefault(day, Counter())[option] += 1
    majority_lookup = {}
    gated_lookup = {}
    fallback_days = set()
    consensus = {}
    for day, counter in sorted(votes.items()):
        option, count = sorted(counter.items(), key=lambda item: (-item[1], item[0]))[0]
        confidence = count / sum(counter.values())
        majority_lookup[str(day)] = option
        gated_lookup[str(day)] = option if confidence >= CONSENSUS_MIN else PRODUCTION
        if confidence < CONSENSUS_MIN:
            fallback_days.add(day)
        consensus[str(day)] = {"option": option, "confidence": confidence, "votes": dict(sorted(counter.items()))}
    report = {
        "kind": "d1_day_lookup_distillation",
        "teacher_decision": "DECIDED_ACCEPT_D1_TEACHER_GAP",
        "inputs": {"replay_sha256": _sha256(REPLAY), "yarn14_sha256": _sha256(YARN), "prereg_sha256": _sha256(PREREG)},
        "consensus_min": CONSENSUS_MIN,
        "train_rows": len(train),
        "validation_rows": len(validation),
        "sealed_holdout_read": False,
        "consensus": consensus,
        "candidates": {
            "majority_day_lookup": {
                "lookup": majority_lookup,
                "train": _metrics(train, majority_lookup, set()),
                "validation": _metrics(validation, majority_lookup, set())
            },
            "confidence_gated_day_lookup": {
                "lookup": gated_lookup,
                "fallback_days": sorted(fallback_days),
                "train": _metrics(train, gated_lookup, fallback_days),
                "validation": _metrics(validation, gated_lookup, fallback_days)
            }
        }
    }
    gate = prereg["validation_gate"]
    passing = []
    for name, candidate in report["candidates"].items():
        metrics = candidate["validation"]
        candidate["validation_pass"] = (
            metrics["exact_option_fidelity"] >= gate["exact_option_fidelity_min"]
            and metrics["fallback_coverage"] <= gate["fallback_coverage_max"]
        )
        if candidate["validation_pass"]:
            passing.append(name)
    report["selected_candidate"] = sorted(
        passing,
        key=lambda name: (-report["candidates"][name]["validation"]["exact_option_fidelity"], name),
    )[0] if passing else None
    report["validation_pass"] = bool(passing)
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as handle:
        json.dump(report, handle, indent=2, sort_keys=True)
        handle.write("\n")
    print(json.dumps({"candidates": report["candidates"], "selected_candidate": report["selected_candidate"], "validation_pass": report["validation_pass"]}, indent=2))
    return 0 if report["validation_pass"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
