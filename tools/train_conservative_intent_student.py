#!/usr/bin/env python3
"""Fit and group-audit conservative table/CART intent students."""

import argparse
import hashlib
import json
import math
import os
import statistics
import sys
from collections import defaultdict


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from src.agent.conservative_intent_policy import (  # noqa: E402
    PRODUCTION,
    extract_features,
    predict,
)


PREREG_SHA256 = "47bee33b56b1923c730910db481e8ed0b38bb9f09e1192de0189dedda9a14a60"
POSITIVE_RATE_MIN = 0.60
MIN_GROUPS = 3
TABLE_LEVELS = (
    ("phase", "self_paid_land", "cash_bucket", "self_animal_bucket",
     "self_crop_bucket", "shed_bucket"),
    ("phase", "self_paid_land", "self_animal_bucket", "self_crop_bucket"),
    ("phase", "self_paid_land"),
    ("phase",),
)
REQUIRED_VARIABLE_FEATURES = (
    "day", "self_cash", "self_paid_land", "self_crop_total",
    "self_animal_total", "opp_cash", "opp_crop_total", "opp_animal_total",
    "shed_total", "price_wheat", "market_wheat",
)
REQUIRED_PRESENT_FEATURES = ("self_crew", "opp_crew")


def sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def atomic_json(path, value):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    temporary = path + ".tmp-%s" % os.getpid()
    with open(temporary, "w", encoding="utf-8") as handle:
        json.dump(value, handle, indent=2, sort_keys=True)
        handle.write("\n")
    os.replace(temporary, path)


def quantile(values, probability):
    ordered = sorted(float(value) for value in values)
    if not ordered:
        return 0.0
    position = (len(ordered) - 1) * probability
    lower = int(math.floor(position))
    upper = int(math.ceil(position))
    if lower == upper:
        return ordered[lower]
    fraction = position - lower
    return ordered[lower] * (1 - fraction) + ordered[upper] * fraction


def load_rows(path):
    with open(path, encoding="utf-8") as handle:
        source = json.load(handle)
    rows = []
    options = [item["option"] for item in source["rows"][0]["options"]]
    if not options or options[0] != PRODUCTION:
        raise ValueError("production continuation must be option zero")
    for raw in source["rows"]:
        margins = {item["option"]: float(item["margin"]) for item in raw["options"]}
        baseline = margins[PRODUCTION]
        rows.append({
            "seed": int(raw["seed"]),
            "player": int(raw["player"]),
            "day": int(raw["day"]),
            "observation": raw["observation"],
            "features": extract_features(raw["observation"]),
            "advantages": {option: margins[option] - baseline for option in options},
        })
    return source, options, rows


def feature_audit(rows):
    names = sorted(rows[0]["features"])
    cardinality = {
        name: len({row["features"].get(name) for row in rows}) for name in names
    }
    missing = [
        name for name in REQUIRED_VARIABLE_FEATURES
        if any(name not in row["features"] for row in rows)
    ]
    missing.extend(
        name for name in REQUIRED_PRESENT_FEATURES
        if any(name not in row["features"] for row in rows)
    )
    unexpectedly_constant = [
        name for name in REQUIRED_VARIABLE_FEATURES
        if name in cardinality and cardinality[name] <= 1
    ]
    return {
        "feature_count": len(names),
        "cardinality": cardinality,
        "missing_required": missing,
        "unexpectedly_constant": unexpectedly_constant,
        "passed": not missing and not unexpectedly_constant,
    }


def stats(rows, option):
    values = [row["advantages"][option] for row in rows]
    groups = len({row["seed"] for row in rows})
    positives = sum(value > 0 for value in values)
    return {
        "groups": groups,
        "n": len(values),
        "positive_rate": positives / len(values) if values else 0.0,
        "median_advantage": statistics.median(values) if values else 0.0,
        "q25_advantage": quantile(values, 0.25),
        "q75_advantage": quantile(values, 0.75),
        "min_groups": MIN_GROUPS,
        "positive_rate_min": POSITIVE_RATE_MIN,
    }


def table_key(features, level):
    return "|".join(str(int(float(features.get(name, 0)))) for name in level)


def fit_table(rows, options):
    cells = {}
    for level_index, level in enumerate(TABLE_LEVELS):
        grouped = defaultdict(list)
        for row in rows:
            grouped[table_key(row["features"], level)].append(row)
        for key, members in grouped.items():
            cells[str(level_index) + ":" + key] = {
                option: stats(members, option) for option in options if option != PRODUCTION
            }
    return {
        "kind": "structured_table",
        "levels": [list(level) for level in TABLE_LEVELS],
        "cells": cells,
        "default": {
            option: stats(rows, option) for option in options if option != PRODUCTION
        },
    }


def impurity(rows, option):
    if not rows:
        return 0.0
    positive = sum(row["advantages"][option] > 0 for row in rows) / len(rows)
    return len(rows) * positive * (1.0 - positive)


def candidate_thresholds(rows, feature):
    values = sorted({float(row["features"].get(feature, 0)) for row in rows})
    if len(values) <= 1:
        return ()
    if len(values) > 24:
        values = sorted({quantile(values, index / 16.0) for index in range(1, 16)})
    return tuple((left + right) / 2.0 for left, right in zip(values, values[1:]))


def fit_tree(rows, option, feature_names, depth=0, max_depth=4):
    leaf = stats(rows, option)
    if depth >= max_depth or len(rows) < 24:
        return leaf
    parent = impurity(rows, option)
    best = None
    for feature in feature_names:
        for threshold in candidate_thresholds(rows, feature):
            left = [row for row in rows if float(row["features"].get(feature, 0)) <= threshold]
            right = [row for row in rows if float(row["features"].get(feature, 0)) > threshold]
            if len(left) < 12 or len(right) < 12:
                continue
            if len({row["seed"] for row in left}) < MIN_GROUPS:
                continue
            if len({row["seed"] for row in right}) < MIN_GROUPS:
                continue
            gain = parent - impurity(left, option) - impurity(right, option)
            candidate = (gain, feature, -threshold, left, right)
            if best is None or candidate[:3] > best[:3]:
                best = candidate
    if best is None or best[0] <= 0:
        return leaf
    _, feature, negative_threshold, left, right = best
    threshold = -negative_threshold
    return {
        "feature": feature,
        "threshold": threshold,
        "left": fit_tree(left, option, feature_names, depth + 1, max_depth),
        "right": fit_tree(right, option, feature_names, depth + 1, max_depth),
    }


def fit_cart(rows, options):
    excluded = {"hour", "liquidation_horizon"}
    feature_names = [
        name for name in sorted(rows[0]["features"])
        if name not in excluded and len({row["features"].get(name) for row in rows}) > 1
    ]
    return {
        "kind": "pairwise_cart",
        "features": feature_names,
        "trees": {
            option: fit_tree(rows, option, feature_names)
            for option in options if option != PRODUCTION
        },
    }


def fit_artifact(rows, options):
    return {
        "kind": "conservative_intent_student_artifact",
        "schema_version": 1,
        "prereg_sha256": PREREG_SHA256,
        "options": list(options),
        "primary": None,
        "models": {
            "compact_structured_table": fit_table(rows, options),
            "shallow_pairwise_cart": fit_cart(rows, options),
        },
    }


def evaluate(rows, artifact, model_name):
    triggers = 0
    positive = 0
    exact = 0
    regrets = []
    intents = defaultdict(int)
    unknown = 0
    for row in rows:
        option = predict(row["observation"], artifact, model_name)
        intents[option] += 1
        if option not in artifact["options"]:
            unknown += 1
            option = PRODUCTION
        values = row["advantages"]
        best = max(values, key=lambda name: (values[name], name == PRODUCTION, name))
        exact += option == best
        regrets.append(values[best] - values[option])
        if option != PRODUCTION:
            triggers += 1
            positive += values[option] > 0
    production_regrets = [max(row["advantages"].values()) for row in rows]
    return {
        "rows": len(rows),
        "triggers": triggers,
        "fallback_coverage": 1.0 - triggers / len(rows),
        "positive_advantage_precision": positive / triggers if triggers else 0.0,
        "top1_fidelity": exact / len(rows),
        "median_regret": statistics.median(regrets),
        "p90_regret": quantile(regrets, 0.90),
        "production_median_regret": statistics.median(production_regrets),
        "median_regret_not_worse_than_production": (
            statistics.median(regrets) <= statistics.median(production_regrets)
        ),
        "unknown_intents": unknown,
        "intent_distribution": dict(sorted(intents.items())),
    }


def cross_validate(rows, options, model_name):
    folds = []
    predictions = []
    for seed in sorted({row["seed"] for row in rows}):
        train = [row for row in rows if row["seed"] != seed]
        test = [row for row in rows if row["seed"] == seed]
        artifact = fit_artifact(train, options)
        artifact["primary"] = model_name
        fold = evaluate(test, artifact, model_name)
        fold["held_out_seed"] = seed
        folds.append(fold)
        for row in test:
            predictions.append((row, predict(row["observation"], artifact, model_name)))
    triggers = [(row, option) for row, option in predictions if option != PRODUCTION]
    regrets = []
    exact = 0
    positive = 0
    intents = defaultdict(int)
    for row, option in predictions:
        intents[option] += 1
        values = row["advantages"]
        best = max(values, key=lambda name: (values[name], name == PRODUCTION, name))
        exact += option == best
        positive += option != PRODUCTION and values[option] > 0
        regrets.append(values[best] - values[option])
    production_regrets = [max(row["advantages"].values()) for row, _ in predictions]
    return {
        "folds": folds,
        "rows": len(predictions),
        "triggers": len(triggers),
        "fallback_coverage": 1.0 - len(triggers) / len(predictions),
        "positive_advantage_precision": positive / len(triggers) if triggers else 0.0,
        "top1_fidelity": exact / len(predictions),
        "median_regret": statistics.median(regrets),
        "p90_regret": quantile(regrets, 0.90),
        "production_median_regret": statistics.median(production_regrets),
        "median_regret_not_worse_than_production": statistics.median(regrets) <= statistics.median(production_regrets),
        "unknown_intents": 0,
        "intent_distribution": dict(sorted(intents.items())),
    }


def write_module(path, artifact):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    temporary = path + ".tmp-%s" % os.getpid()
    with open(temporary, "w", encoding="utf-8", newline="\n") as handle:
        handle.write('"""Generated frozen conservative intent artifact."""\n\n')
        handle.write("ARTIFACT = ")
        handle.write(repr(artifact))
        handle.write("\n")
    os.replace(temporary, path)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--ranking-json", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--module-out", required=True)
    args = parser.parse_args()

    source, options, rows = load_rows(args.ranking_json)
    if sha256(args.ranking_json) != "fd8da42a5d58f35a36fed0e8d40d68da15d84567618f3ba476b305f25d51346d":
        raise ValueError("ranking dataset hash mismatch")
    audit = feature_audit(rows)
    cross_validation = {
        model: cross_validate(rows, options, model)
        for model in ("compact_structured_table", "shallow_pairwise_cart")
    }
    eligible = [
        model for model, metrics in cross_validation.items()
        if metrics["positive_advantage_precision"] >= POSITIVE_RATE_MIN
        and metrics["median_regret_not_worse_than_production"]
        and metrics["unknown_intents"] == 0
    ]
    eligible.sort(key=lambda model: (
        cross_validation[model]["positive_advantage_precision"],
        -cross_validation[model]["median_regret"],
        cross_validation[model]["top1_fidelity"],
        model,
    ), reverse=True)
    artifact = fit_artifact(rows, options)
    primary = eligible[0] if eligible and audit["passed"] else None
    artifact["primary"] = primary
    artifact["source"] = {
        "ranking_sha256": sha256(args.ranking_json),
        "teacher_sha256": source["context"]["teacher_sha256"],
        "option_registry_sha256": source["context"]["option_registry_sha256"],
        "rows": len(rows),
        "seeds": sorted({row["seed"] for row in rows}),
    }
    artifact["offline_diagnostics"] = {
        "feature_audit": audit,
        "cross_validation": cross_validation,
        "eligible_models": eligible,
        "passed": primary is not None,
    }
    atomic_json(args.out, artifact)
    write_module(args.module_out, artifact)
    print(json.dumps({
        "passed": primary is not None,
        "primary": primary,
        "eligible": eligible,
        "feature_audit": audit,
        "metrics": cross_validation,
    }, sort_keys=True))
    return 0 if primary is not None else 2


if __name__ == "__main__":
    raise SystemExit(main())
