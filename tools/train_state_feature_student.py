#!/usr/bin/env python3
"""Fit compact utility table and per-option shallow CART regressors."""
import argparse
from collections import defaultdict
import hashlib
import json
import os
import statistics
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
from src.agent.state_feature_student import (  # noqa: E402
    PRODUCTION, extract, predict_details, structured_key,
)

CARD_ID = "HIGH-CAPACITY-STATE-DISTILL-002"


def _sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _seed_range(value):
    first, last = (int(part) for part in str(value).split("-", 1))
    return tuple(range(first, last + 1))


def validate_formal_teacher(source, prereg, card_id=CARD_ID):
    context = source.get("context") or {}
    expected_seeds = _seed_range((prereg.get("splits") or {}).get("train"))
    expected_days = tuple(range(1, 30))
    games = source.get("games") or []
    expected_jobs = {(seed, first) for seed in expected_seeds for first in (True, False)}
    actual_jobs = {
        (int(game.get("seed", -1)), bool(game.get("candidate_first")))
        for game in games
    }
    failures = []
    if prereg.get("id") != card_id or context.get("card_id") != card_id:
        failures.append("card id")
    engine = prereg.get("engine") or {}
    if context.get("engine_package_version") != str(engine.get("package", "")).removeprefix("kaggle-environments=="):
        failures.append("engine package version")
    if context.get("engine_source_sha256") != engine.get("kaggriculture_py_sha256"):
        failures.append("engine source hash")
    if tuple(int(seed) for seed in (source.get("seeds") or ())) != expected_seeds:
        failures.append("train seeds")
    if tuple(int(day) for day in (source.get("days") or ())) != expected_days:
        failures.append("teacher days")
    if actual_jobs != expected_jobs or len(games) != len(expected_jobs):
        failures.append("mirrored jobs")
    if int(source.get("n_done", -1)) != len(expected_jobs):
        failures.append("job completion")
    if int(source.get("crashes", -1)) != 0 or any(game.get("crash") for game in games):
        failures.append("crash health")
    for game in games:
        rows = game.get("teacher_rows") or []
        if tuple(int(row.get("day", -1)) for row in rows) != expected_days:
            failures.append("day-boundary rows")
            break
        if any(
            not isinstance(row.get("option_values"), dict)
            or not isinstance(row.get("option_ranking"), list)
            or not isinstance(row.get("option_regret"), dict)
            or not isinstance(row.get("option_value_observed"), dict)
            or row.get("option_value_conditioning") != "best_plan_prefix_before_day"
            or not row.get("label_provenance")
            for row in rows
        ):
            failures.append("utility provenance")
            break
    if failures:
        raise SystemExit("formal teacher provenance failed: " + ", ".join(sorted(set(failures))))
    return expected_seeds


def _mean(rows):
    return statistics.mean(row["target"] for row in rows) if rows else 0.0


def _sse(rows):
    mean = _mean(rows)
    return sum((row["target"] - mean) ** 2 for row in rows)


def fit_regression_tree(rows, features, depth=0, max_depth=5, min_leaf=12):
    leaf = {"value": _mean(rows), "n": len(rows)}
    if depth >= max_depth or len(rows) < 2 * min_leaf or _sse(rows) <= 1e-12:
        return leaf
    base = _sse(rows)
    best = None
    for feature in features:
        values = sorted({float(row["features"].get(feature, 0.0)) for row in rows})
        if len(values) > 64:
            step = max(1, len(values) // 64)
            values = values[::step]
        for left_value, right_value in zip(values, values[1:]):
            threshold = (left_value + right_value) / 2.0
            left = [row for row in rows if row["features"].get(feature, 0) <= threshold]
            right = [row for row in rows if row["features"].get(feature, 0) > threshold]
            if len(left) < min_leaf or len(right) < min_leaf:
                continue
            loss = _sse(left) + _sse(right)
            candidate = (loss, feature, threshold, left, right)
            if best is None or candidate[:3] < best[:3]:
                best = candidate
    if best is None or best[0] >= base - 1e-12:
        return leaf
    _, feature, threshold, left, right = best
    return {
        "feature": feature,
        "threshold": threshold,
        "left": fit_regression_tree(left, features, depth + 1, max_depth, min_leaf),
        "right": fit_regression_tree(right, features, depth + 1, max_depth, min_leaf),
    }


def load_rows(source, require_utilities=False):
    options = set(source.get("option_names") or [])
    for game in source.get("games") or []:
        options.update(name for _day, name in (game.get("best_plan") or []))
    options.add(PRODUCTION)
    options = tuple(sorted(options))
    rows = []
    utility_rows = 0
    for game in source.get("games") or []:
        seed = int(game.get("seed", -1))
        seat = 0 if bool(game.get("candidate_first")) else 1
        for trace in game.get("teacher_rows") or []:
            day = int(trace.get("day", -1))
            if not 1 <= day <= 30:
                continue
            values = trace.get("option_values")
            if isinstance(values, dict) and values:
                utilities = {option: float(values.get(option, min(values.values())))
                             for option in options}
                utility_rows += 1
                label_mode = "engine_option_utility"
            else:
                teacher = str(trace.get("teacher_option") or PRODUCTION)
                utilities = {option: float(option == teacher) for option in options}
                label_mode = "top1_compatibility_only"
            best = max(options, key=lambda option: (utilities[option], option == PRODUCTION, option))
            rows.append({
                "features": extract(trace.get("observation") or {}),
                "utilities": utilities,
                "teacher_option": best,
                "seed": seed,
                "seat": seat,
                "day": day,
                "label_mode": label_mode,
            })
    if not rows:
        raise SystemExit("teacher dataset has no day-boundary rows")
    if require_utilities and utility_rows != len(rows):
        raise SystemExit("formal fit requires option_values on every teacher row")
    return options, rows, utility_rows


def fit_table(rows, options):
    buckets = defaultdict(lambda: defaultdict(list))
    defaults = defaultdict(list)
    for row in rows:
        key = structured_key(row["features"])
        for option in options:
            value = row["utilities"][option]
            buckets[key][option].append(value)
            defaults[option].append(value)
    return {
        "defaults": {option: statistics.mean(defaults[option]) for option in options},
        "table": {
            key: {option: statistics.mean(values[option]) for option in options}
            for key, values in buckets.items()
        },
    }


def fit_cart(rows, options, max_depth, min_leaf):
    feature_names = tuple(sorted(rows[0]["features"]))
    trees = {}
    for option in options:
        option_rows = [
            {"features": row["features"], "target": row["utilities"][option]}
            for row in rows
        ]
        trees[option] = fit_regression_tree(
            option_rows, feature_names, max_depth=max_depth, min_leaf=min_leaf
        )
    return {"trees": trees}


def metrics(rows, artifact, model_name):
    hits = fallback = 0
    regrets = []
    buckets = defaultdict(lambda: {"n": 0, "triggers": 0, "hits": 0})
    for row in rows:
        details = predict_details(row["raw_observation"], artifact, model_name)
        option = details["option"]
        best_value = max(row["utilities"].values())
        regrets.append(best_value - row["utilities"].get(option, min(row["utilities"].values())))
        hits += option == row["teacher_option"]
        fallback += option == PRODUCTION
        key = "seat%s/day%s" % (row["seat"], row["day"])
        buckets[key]["n"] += 1
        buckets[key]["triggers"] += option != PRODUCTION
        buckets[key]["hits"] += option == row["teacher_option"]
    n = len(rows)
    return {
        "n": n,
        "option_fidelity": hits / n,
        "mean_option_regret": statistics.mean(regrets),
        "p95_option_regret": sorted(regrets)[min(n - 1, int(0.95 * n))],
        "action_change_rate_diagnostic": 1.0 - fallback / n,
        "fallback_coverage": fallback / n,
        "seat_day": dict(sorted(buckets.items())),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--teacher-json", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--max-depth", type=int, default=5)
    parser.add_argument("--min-leaf", type=int, default=12)
    parser.add_argument("--require-utilities", action="store_true")
    parser.add_argument("--formal", action="store_true")
    parser.add_argument("--prereg")
    parser.add_argument("--card-id", default=CARD_ID)
    args = parser.parse_args()
    with open(args.teacher_json, encoding="utf-8") as handle:
        source = json.load(handle)
    prereg = None
    if args.formal:
        if not args.prereg:
            raise SystemExit("formal fit requires --prereg")
        with open(args.prereg, encoding="utf-8") as handle:
            prereg = json.load(handle)
        validate_formal_teacher(source, prereg, args.card_id)
    options, rows, utility_rows = load_rows(source, args.require_utilities)
    # Preserve observations for metric inference without placing them in artifact.
    game_traces = []
    for game in source.get("games") or []:
        for trace in game.get("teacher_rows") or []:
            if 1 <= int(trace.get("day", -1)) <= 30:
                game_traces.append(trace.get("observation") or {})
    for row, observation in zip(rows, game_traces):
        row["raw_observation"] = observation
    artifact = {
        "kind": "high_capacity_state_student_artifact",
        "schema_version": 1,
        "teacher_run_key": source.get("run_key"),
        "teacher_sha256": _sha256(args.teacher_json),
        "card_id": args.card_id,
        "formal_training": bool(args.formal),
        "prereg_sha256": _sha256(args.prereg) if args.prereg else None,
        "options": list(options),
        "label_mode": (
            "engine_option_utility" if utility_rows == len(rows)
            else "top1_compatibility_only"
        ),
        "models": {
            "structured_table": fit_table(rows, options),
            "shallow_cart": fit_cart(rows, options, args.max_depth, args.min_leaf),
        },
    }
    artifact["train_metrics"] = {
        name: metrics(rows, artifact, name)
        for name in ("structured_table", "shallow_cart")
    }
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    temporary = args.out + ".tmp-%s" % os.getpid()
    with open(temporary, "w", encoding="utf-8") as handle:
        json.dump(artifact, handle, indent=2, sort_keys=True)
        handle.write("\n")
    os.replace(temporary, args.out)
    print(json.dumps({
        "label_mode": artifact["label_mode"],
        "options": list(options),
        "train_metrics": artifact["train_metrics"],
    }, sort_keys=True))


if __name__ == "__main__":
    main()
