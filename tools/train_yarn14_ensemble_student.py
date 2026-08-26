#!/usr/bin/env python3
"""Fit and grouped-OOF audit compact residual-intent tree models."""

import argparse
import hashlib
import json
import math
import os
import random
import statistics
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from src.agent.conservative_intent_policy import PRODUCTION, extract_features, predict_details  # noqa: E402

CARD_ID = "YARN14-CALIBRATED-ENSEMBLE-DISTILL-001"
PREREG_SHA256 = "88622fd48c930282cd1d0247168e02b1bb059b7f1bf2142862e5ed588b70de03"
RANKING_SHA256 = "fd8da42a5d58f35a36fed0e8d40d68da15d84567618f3ba476b305f25d51346d"
TEACHER_SHA256 = "4cde5519743c3e991d7d83727757fb7bbb4363b5d12ed93a1b7c0cef27bcd800"
OPTION_REGISTRY_SHA256 = "8d0921c3b5bf20db678e1f87a58554a82fcc1368999765174dceac9c31eeaa5b"
CLIP_LOW, CLIP_HIGH = -30000.0, 30000.0
MAX_DEPTH, GBDT_DEPTH = 4, 2
MIN_LEAF_ROWS, MIN_LEAF_CLUSTERS = 12, 3
BAG_ESTIMATORS, BAG_RANDOM_SEED = 31, 237001
GBDT_ESTIMATORS, GBDT_LEARNING_RATE = 24, 0.08
MODEL_NAME = "calibrated_grouped_bagged_cart"
REQUIRED_VARIABLE_FEATURES = (
    "day", "self_cash", "self_paid_land", "self_crop_total", "self_animal_total",
    "opp_cash", "opp_crop_total", "opp_animal_total", "shed_total", "price_wheat",
    "market_wheat",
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
    lower, upper = int(math.floor(position)), int(math.ceil(position))
    if lower == upper:
        return ordered[lower]
    fraction = position - lower
    return ordered[lower] * (1 - fraction) + ordered[upper] * fraction


def clip(value):
    return max(CLIP_LOW, min(CLIP_HIGH, float(value)))


def load_rows(path):
    with open(path, encoding="utf-8") as handle:
        source = json.load(handle)
    if sha256(path) != RANKING_SHA256:
        raise ValueError("ranking dataset hash mismatch")
    context = source.get("context", {})
    if context.get("teacher_sha256") != TEACHER_SHA256:
        raise ValueError("teacher hash mismatch")
    if context.get("option_registry_sha256") != OPTION_REGISTRY_SHA256:
        raise ValueError("option registry hash mismatch")
    options = [item["option"] for item in source["rows"][0]["options"]]
    if not options or options[0] != PRODUCTION:
        raise ValueError("production continuation must be option zero")
    rows = []
    for raw in source["rows"]:
        margins = {item["option"]: float(item["margin"]) for item in raw["options"]}
        baseline = margins[PRODUCTION]
        rows.append({
            "seed": int(raw["seed"]), "player": int(raw["player"]),
            "day": int(raw["day"]), "observation": raw["observation"],
            "features": extract_features(raw["observation"]),
            "advantages": {option: clip(margins[option] - baseline) for option in options},
        })
    if sorted({row["seed"] for row in rows}) != list(range(23000, 23006)):
        raise ValueError("ranking seed clusters mismatch")
    return source, options, rows


def feature_audit(rows):
    names = sorted(rows[0]["features"])
    cardinality = {name: len({row["features"].get(name) for row in rows}) for name in names}
    missing = [
        name for name in REQUIRED_VARIABLE_FEATURES + REQUIRED_PRESENT_FEATURES
        if any(name not in row["features"] for row in rows)
    ]
    constant = [name for name in REQUIRED_VARIABLE_FEATURES if cardinality.get(name, 0) <= 1]
    return {
        "feature_count": len(names), "cardinality": cardinality,
        "missing_required": missing, "unexpectedly_constant": constant,
        "passed": not missing and not constant,
    }


def feature_names(rows):
    return [
        name for name in sorted(rows[0]["features"])
        if name != "hour" and len({row["features"].get(name) for row in rows}) > 1
    ]


def candidate_thresholds(rows, feature):
    values = sorted({float(row["features"].get(feature, 0)) for row in rows})
    if len(values) <= 1:
        return ()
    if len(values) > 24:
        values = sorted({quantile(values, index / 16.0) for index in range(1, 16)})
    return tuple((left + right) / 2.0 for left, right in zip(values, values[1:]))


def squared_error(values):
    if not values:
        return 0.0
    mean = sum(values) / len(values)
    return sum((value - mean) ** 2 for value in values)


def fit_regression_tree(rows, targets, names, depth=0, max_depth=MAX_DEPTH):
    values = [float(targets[id(row)]) for row in rows]
    leaf = {"value": sum(values) / len(values) if values else 0.0}
    if depth >= max_depth or len(rows) < 2 * MIN_LEAF_ROWS:
        return leaf
    parent, best = squared_error(values), None
    for feature in names:
        for threshold in candidate_thresholds(rows, feature):
            left = [row for row in rows if float(row["features"].get(feature, 0)) <= threshold]
            right = [row for row in rows if float(row["features"].get(feature, 0)) > threshold]
            if len(left) < MIN_LEAF_ROWS or len(right) < MIN_LEAF_ROWS:
                continue
            if len({row["seed"] for row in left}) < MIN_LEAF_CLUSTERS:
                continue
            if len({row["seed"] for row in right}) < MIN_LEAF_CLUSTERS:
                continue
            loss = squared_error([targets[id(row)] for row in left])
            loss += squared_error([targets[id(row)] for row in right])
            candidate = (parent - loss, feature, -threshold, left, right)
            if best is None or candidate[:3] > best[:3]:
                best = candidate
    if best is None or best[0] <= 1e-9:
        return leaf
    _, feature, negative_threshold, left, right = best
    return {
        "feature": feature, "threshold": -negative_threshold,
        "left": fit_regression_tree(left, targets, names, depth + 1, max_depth),
        "right": fit_regression_tree(right, targets, names, depth + 1, max_depth),
    }


def tree_value(tree, features):
    node = tree
    while isinstance(node, dict) and "feature" in node:
        value = float(features.get(node["feature"], 0) or 0)
        node = node["left"] if value <= float(node["threshold"]) else node["right"]
    return float((node or {}).get("value", 0.0))


def target_map(rows, option, values=None):
    if values is not None:
        return {id(row): float(values[id(row)]) for row in rows}
    return {id(row): row["advantages"][option] for row in rows}


def fit_single(rows, options):
    names = feature_names(rows)
    return {"kind": "regression_cart", "features": names, "trees": {
        option: fit_regression_tree(rows, target_map(rows, option), names)
        for option in options if option != PRODUCTION
    }}


def bootstrap_rows(rows, rng):
    seeds = sorted({row["seed"] for row in rows})
    while True:
        sampled = [rng.choice(seeds) for _ in range(6)]
        if len(set(sampled)) >= MIN_LEAF_CLUSTERS:
            break
    by_seed = {seed: [row for row in rows if row["seed"] == seed] for seed in seeds}
    return [row for seed in sampled for row in by_seed[seed]], sampled


def fit_bagged(rows, options):
    names, estimators, rng = feature_names(rows), [], random.Random(BAG_RANDOM_SEED)
    for _ in range(BAG_ESTIMATORS):
        sample, sampled_seeds = bootstrap_rows(rows, rng)
        estimators.append({"sampled_seed_clusters": sampled_seeds, "trees": {
            option: fit_regression_tree(sample, target_map(sample, option), names)
            for option in options if option != PRODUCTION
        }})
    return {
        "kind": "calibrated_grouped_bagged_cart", "features": names,
        "aggregation": "committee_vote_q10",
        "vote_fraction_min": 0.80, "advantage_quantile": 0.10,
        "estimators": estimators,
    }


def fit_gbdt_option(rows, option, names):
    observed = [row["advantages"][option] for row in rows]
    baseline = sum(observed) / len(observed)
    predictions = {id(row): baseline for row in rows}
    trees = []
    for _ in range(GBDT_ESTIMATORS):
        residuals = {id(row): row["advantages"][option] - predictions[id(row)] for row in rows}
        tree = fit_regression_tree(rows, residuals, names, max_depth=GBDT_DEPTH)
        trees.append(tree)
        for row in rows:
            predictions[id(row)] += GBDT_LEARNING_RATE * tree_value(tree, row["features"])
    return {"baseline": baseline, "trees": trees}


def fit_gbdt(rows, options):
    names = feature_names(rows)
    return {
        "kind": "compact_gbdt", "features": names, "learning_rate": GBDT_LEARNING_RATE,
        "models": {option: fit_gbdt_option(rows, option, names)
                   for option in options if option != PRODUCTION},
    }


def fit_model(rows, options, model_name):
    if model_name == "single_regression_cart":
        return fit_single(rows, options)
    if model_name == "grouped_bagged_cart":
        return fit_bagged(rows, options)
    if model_name == "compact_gbdt":
        return fit_gbdt(rows, options)
    raise ValueError("unknown model " + model_name)


def fit_artifact(rows, options):
    return {
        "kind": "yarn14_calibrated_ensemble_intent_student_artifact", "schema_version": 3,
        "card": CARD_ID, "prereg_sha256": PREREG_SHA256, "options": list(options),
        "primary": MODEL_NAME, "models": {MODEL_NAME: fit_bagged(rows, options)},
    }


def metrics_from_predictions(predictions, options):
    triggers = [(row, option) for row, option, _ in predictions if option != PRODUCTION]
    regrets, production_regrets = [], []
    vote_fractions, lower_advantages = [], []
    exact = positive = unknown = 0
    intents = {}
    for row, option, details in predictions:
        stats = details.get("stats", {}) if isinstance(details, dict) else {}
        if "vote_fraction" in stats:
            vote_fractions.append(float(stats["vote_fraction"]))
        if "q10_advantage" in stats:
            lower_advantages.append(float(stats["q10_advantage"]))
        intents[option] = intents.get(option, 0) + 1
        if option not in options:
            unknown += 1
            option = PRODUCTION
        values = row["advantages"]
        best = max(options, key=lambda name: (values[name], -options.index(name)))
        exact += option == best
        positive += option != PRODUCTION and values[option] > 0
        regrets.append(values[best] - values[option])
        production_regrets.append(values[best] - values[PRODUCTION])
    return {
        "rows": len(predictions), "triggers": len(triggers),
        "nonproduction_prediction_rate": len(triggers) / len(predictions),
        "fallback_coverage": 1.0 - len(triggers) / len(predictions),
        "positive_advantage_precision": positive / len(triggers) if triggers else 0.0,
        "top1_fidelity": exact / len(predictions), "mean_regret": sum(regrets) / len(regrets),
        "median_regret": statistics.median(regrets), "p90_regret": quantile(regrets, 0.90),
        "production_mean_regret": sum(production_regrets) / len(production_regrets),
        "production_median_regret": statistics.median(production_regrets),
        "production_p90_regret": quantile(production_regrets, 0.90),
        "unknown_intents": unknown, "intent_distribution": dict(sorted(intents.items())),
        "committee_vote_fraction": {"p50": quantile(vote_fractions, 0.5), "p90": quantile(vote_fractions, 0.9), "max": max(vote_fractions, default=0.0)},
        "committee_q10_advantage": {"p10": quantile(lower_advantages, 0.1), "p50": quantile(lower_advantages, 0.5), "p90": quantile(lower_advantages, 0.9)},
    }


def grouped_oof(rows, options):
    folds, combined = [], []
    for seed in sorted({row["seed"] for row in rows}):
        train = [row for row in rows if row["seed"] != seed]
        test = [row for row in rows if row["seed"] == seed]
        artifact = fit_artifact(train, options)
        predictions = []
        for row in test:
            details = predict_details(row["observation"], artifact, MODEL_NAME)
            predictions.append((row, details["intent"], details))
        fold = metrics_from_predictions(predictions, options)
        fold["held_out_seed"] = seed
        folds.append(fold)
        combined.extend(predictions)
    result = metrics_from_predictions(combined, options)
    result["folds"] = folds
    return result


def serialized_bytes(value):
    return len(json.dumps(value, sort_keys=True, separators=(",", ":")).encode())


def eligible(metrics, artifact_bytes):
    return (
        metrics["unknown_intents"] == 0
        and metrics["positive_advantage_precision"] >= 0.60
        and metrics["median_regret"] <= metrics["production_median_regret"]
        and metrics["p90_regret"] <= metrics["production_p90_regret"]
        and 0.01 <= metrics["nonproduction_prediction_rate"] <= 0.50
        and artifact_bytes <= 16 * 1024 * 1024
    )


def write_module(path, artifact):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    temporary = path + ".tmp-%s" % os.getpid()
    with open(temporary, "w", encoding="utf-8", newline="\n") as handle:
        handle.write('\"\"\"Generated frozen yarn14 ensemble intent artifact.\"\"\"\n\n')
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
    audit = feature_audit(rows)
    oof = grouped_oof(rows, options)
    full_model = fit_bagged(rows, options)
    model_bytes = serialized_bytes(full_model)
    passed = audit["passed"] and eligible(oof, model_bytes)
    primary = MODEL_NAME if passed else None
    artifact = {
        "kind": "yarn14_calibrated_ensemble_intent_student_artifact", "schema_version": 3,
        "card": CARD_ID, "prereg_sha256": PREREG_SHA256, "options": list(options),
        "primary": primary, "models": {MODEL_NAME: full_model},
        "source": {"ranking_sha256": sha256(args.ranking_json),
                   "teacher_sha256": source["context"]["teacher_sha256"],
                   "option_registry_sha256": source["context"]["option_registry_sha256"],
                   "rows": len(rows), "seeds": sorted({row["seed"] for row in rows})},
        "offline_diagnostics": {"feature_audit": audit, "grouped_oof": oof,
                                "model_bytes": model_bytes,
                                "passed": passed},
    }
    atomic_json(args.out, artifact)
    write_module(args.module_out, artifact)
    print(json.dumps({"passed": passed, "primary": primary,
                      "model_bytes": model_bytes,
                      "metrics": oof}, sort_keys=True))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
