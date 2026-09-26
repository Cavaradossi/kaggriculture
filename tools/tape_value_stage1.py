"""Fit the continuation value model on the label band and apply the preregistered signal gate.

Stage 1 is the only decision stage that reads stored labels. It fits on the declared fit clusters,
predicts on the declared held-out clusters, and reports the same three numbers for the ridge
control the closed card used, so a pass cannot be attributed to a definition change. Nothing here
tunes: depth, rounds, minimum leaf, learning rate, margin and the split are fixed by the
preregistration, and a failure closes the card.

The gain of an arm at one cell is that arm's cash minus the parent arm's cash at the same seed and
seat, so the comparison is paired inside the world rather than between worlds.
"""
from __future__ import annotations

import argparse
import json
import math
import statistics
import sys
from collections import OrderedDict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.tape_value_forest import (  # noqa: E402
    choose_arm, compile_pure_python, fit_forest, predict_gains)

CARD = "CARD-LARGE-LABEL-TAPE-VALUE-MODEL-20260926"
PREREG = "src/agent/experiments/prereg/large_label_tape_value_model_20260926.json"
RESULTS = ROOT / "src" / "agent" / "experiments" / "results" / "large_label_tape_value_model_20260926"
LABEL_BAND = list(range(960048, 960144))
FIT_CLUSTERS = LABEL_BAND[:72]
HELD_OUT_CLUSTERS = LABEL_BAND[72:]
ARMS = ["plan%d" % index for index in range(13)]
ONE_SIDED_Z = 1.6449
GATE = {"mean_gain_required": 1000.0, "positive_share_required": 0.25}
# Frozen here, before any fit on this band, with the reason recorded rather than hidden: the
# decision happens at step 143, so the model is fitted on the snapshot the entry actually holds at
# that moment. Step 69 is reported next to it as the closed card's better-behaved cut point, and
# neither one gates on the other's outcome.
PRIMARY_STEP = "143"
SECONDARY_STEP = "69"


def read_jsonl(path: Path) -> list:
    if not path.exists():
        raise SystemExit("fail closed: %s is missing, the capture stage must run first" % path)
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def build_cells(label_rows, feature_rows, keys) -> list:
    """One cell per (seed, seat): the legal features and every arm's paired gain over the parent."""
    base = {}
    cash = {}
    for row in label_rows:
        key = (int(row["seed"]), int(row["seat"]))
        if row.get("crash"):
            raise SystemExit("fail closed: crashed cell %s|%s: %s"
                             % (row["arm"], key, row["crash"]))
        if row["arm"] == "base":
            base[key] = float(row["cash"])
        cash[(row["arm"],) + key] = float(row["cash"])
    features = {}
    for row in feature_rows:
        key = (int(row["seed"]), int(row["seat"]))
        for step in (PRIMARY_STEP, SECONDARY_STEP):
            snapshot = (row.get("features") or {}).get(step)
            if not snapshot:
                raise SystemExit("fail closed: feature row %s has no step %s snapshot" % (key, step))
        features[key] = {step: {name: float(snapshot[name]) for name in keys}
                         for step, snapshot in row["features"].items()
                         if snapshot}
    cells = []
    for key, own_base in sorted(base.items()):
        if key not in features:
            continue
        gains = OrderedDict()
        for arm in ARMS:
            cell_key = (arm, key[0], key[1])
            if cell_key in cash:
                gains[arm] = cash[cell_key] - own_base
        gains["base"] = 0.0
        cells.append({"seed": key[0], "seat": key[1], "features": features[key],
                      "gains": gains, "base_cash": own_base})
    return cells


def paired_gain(cells, model, step: str, margin: float) -> dict:
    """Per-cluster gain of the arm the selector chooses, against the parent's own tape."""
    by_cluster: dict = {}
    triggered = 0
    for cell in cells:
        arm = choose_arm(model, cell["features"][step], margin=margin, default_arm="base")
        gain = cell["gains"][arm]
        triggered += arm != "base"
        by_cluster.setdefault(cell["seed"], []).append(gain)
    cluster_values = [sum(values) / len(values) for values in by_cluster.values()]
    averaged = {seed: sum(values) / len(values) for seed, values in by_cluster.items()}
    mean = sum(cluster_values) / len(cluster_values) if cluster_values else 0.0
    sd = statistics.stdev(cluster_values) if len(cluster_values) > 1 else 0.0
    se = sd / math.sqrt(len(cluster_values)) if cluster_values else 0.0
    return {"clusters": len(cluster_values),
            "mean_gain": round(mean, 1),
            "cluster_sd": round(sd, 1),
            "standard_error": round(se, 1),
            "one_sided_95_lower_bound": round(mean - ONE_SIDED_Z * se, 1),
            "positive_clusters": sum(1 for value in cluster_values if value > 0),
            "positive_share": round(sum(1 for value in cluster_values if value > 0)
                                     / len(cluster_values), 3) if cluster_values else 0.0,
            "median_gain": round(statistics.median(cluster_values), 1) if cluster_values else 0.0,
            "triggered_cells": triggered,
            "trigger_rate": round(triggered / len(cells), 3) if cells else 0.0,
            "cluster_values": {str(seed): round(value, 1) for seed, value in sorted(averaged.items())}}


def oracle_gain(cells) -> dict:
    """The hindsight ceiling on these same cells: the best arm had we known which one it was."""
    values = [max(value for name, value in cell["gains"].items() if name != "base")
              for cell in cells]
    by_cluster: dict = {}
    for cell, value in zip(cells, values):
        by_cluster.setdefault(cell["seed"], []).append(value)
    cluster_values = [sum(item) / len(item) for item in by_cluster.values()]
    return {"clusters": len(cluster_values),
            "mean_gain": round(sum(cluster_values) / len(cluster_values), 1) if cluster_values else 0.0}


def gate_verdict(scored: dict) -> bool:
    """Both conditions or nothing: the closed card's failure was partly a share-only pass."""
    return (scored["mean_gain"] >= GATE["mean_gain_required"]
            and scored["positive_share"] >= GATE["positive_share_required"])


def fit_linear_control(fit_rows, keys, step: str) -> dict:
    """The closed card's estimator family, refitted here so a pass cannot be a definition change.

    One ridge per arm, standardised on the fitted rows, alpha selected by an inner split of the
    fit band only.
    """
    import numpy as np
    matrix = np.array([[cell["features"][step][name] for name in keys] for cell in fit_rows], float)
    centre, spread = matrix.mean(axis=0), matrix.std(axis=0)
    spread[spread == 0.0] = 1.0
    scaled = (matrix - centre) / spread
    fitted = {}
    for arm in ARMS:
        target = np.array([cell["gains"][arm] for cell in fit_rows], float)
        alphas = [0.01, 0.1, 1.0, 10.0, 100.0, 1000.0, 10000.0]
        best = None
        for alpha in alphas:
            for fold in range(2):
                train = [index for index in range(len(fit_rows))
                         if (fit_rows[index]["seed"] % 2) != fold]
                test = [index for index in range(len(fit_rows))
                        if (fit_rows[index]["seed"] % 2) == fold]
                if len(train) < 20 or len(test) < 5:
                    continue
                design = np.column_stack([np.ones(len(train)), scaled[train]])
                penalty = np.eye(design.shape[1]) * alpha
                penalty[0, 0] = 0.0
                coef = np.linalg.solve(design.T @ design + penalty, design.T @ target[train])
                prediction = np.column_stack([np.ones(len(test)), scaled[test]]) @ coef
                error = float(((prediction - target[test]) ** 2).mean())
                if best is None or error < best[0]:
                    best = (error, coef)
        fitted[arm] = {"coef": [float(value) for value in (best[1] if best else [0.0] * (len(keys) + 1))],
                       "alpha": alphas[0]}
    return {"keys": list(keys), "centre": [float(value) for value in centre],
            "spread": [float(value) for value in spread], "arms": fitted}


def paired_gain_linear(cells, control, step: str, margin: float) -> dict:
    """The same paired read for the linear control: per cell pick an arm, average within a cluster."""
    import numpy as np
    centre, spread = np.array(control["centre"]), np.array(control["spread"])
    by_cluster: dict = {}
    triggered = 0
    for cell in cells:
        row = np.array([cell["features"][step][name] for name in control["keys"]], float)
        scaled = (row - centre) / spread
        best_arm, best_value = "base", 0.0
        for arm, fitted in control["arms"].items():
            value = float(fitted["coef"][0] + np.dot(fitted["coef"][1:], scaled))
            if value > best_value and value > margin:
                best_arm, best_value = arm, value
        triggered += best_arm != "base"
        by_cluster.setdefault(cell["seed"], []).append(cell["gains"][best_arm])
    values = [sum(item) / len(item) for item in by_cluster.values()]
    mean = sum(values) / len(values) if values else 0.0
    return {"clusters": len(values), "mean_gain": round(mean, 1),
            "positive_share": round(sum(1 for value in values if value > 0) / len(values), 3)
                if values else 0.0,
            "trigger_rate": round(triggered / len(cells), 3) if cells else 0.0}


def prediction_error(cells, model, control, step: str) -> dict:
    """The registered error metric: same cells, same arms, primary against the linear control.

    Every arm in every cell carries a real label, so both estimators are scored on an identical set
    of (cell, arm) targets and neither can win by being asked about easier cells. The zero column is
    the floor: a model that cannot beat "no continuation is worth deviating for" has learned nothing
    about this decision, whatever its chosen-arm gain happens to read.
    """
    import numpy as np
    centre, spread = np.array(control["centre"]), np.array(control["spread"])
    squares = {"primary": [], "linear_control": [], "predict_zero": []}
    for cell in cells:
        row = np.array([cell["features"][step][name] for name in control["keys"]], float)
        scaled = (row - centre) / spread
        forest = predict_gains(model, cell["features"][step], model["keys"])
        for arm, actual in cell["gains"].items():
            if arm == "base" or arm not in forest:
                continue
            fitted = control["arms"][arm]["coef"]
            linear = float(fitted[0] + np.dot(fitted[1:], scaled))
            squares["primary"].append((forest[arm] - actual) ** 2)
            squares["linear_control"].append((linear - actual) ** 2)
            squares["predict_zero"].append(actual ** 2)
    report = {name: (round(math.sqrt(sum(values) / len(values)), 1) if values else None)
              for name, values in squares.items()}
    report["pairs"] = len(squares["primary"])
    report["unit"] = "cash per (cell, arm) prediction"
    return report


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--labels", default=str(RESULTS / "labels.jsonl"))
    parser.add_argument("--features", default=str(RESULTS / "features.jsonl"))
    parser.add_argument("--margin", type=float, default=0.0)
    parser.add_argument("--depth", type=int, default=3)
    parser.add_argument("--rounds", type=int, default=120)
    parser.add_argument("--min-leaf", type=int, default=20)
    parser.add_argument("--out-dir", default=str(RESULTS))
    args = parser.parse_args(argv)

    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    label_rows = read_jsonl(Path(args.labels))
    feature_rows = read_jsonl(Path(args.features))
    keys = sorted(name for name in feature_rows[0]["features"][PRIMARY_STEP]
                  if name != "ordered_first_two" and name not in ("step", "seed", "seat",
                                                                  "day", "hour"))
    cells = build_cells(label_rows, feature_rows, keys)
    fit_rows = [cell for cell in cells if cell["seed"] in set(FIT_CLUSTERS)]
    held = [cell for cell in cells if cell["seed"] in set(HELD_OUT_CLUSTERS)]
    if not fit_rows or not held:
        raise SystemExit("fail closed: fit %d held %d cells" % (len(fit_rows), len(held)))

    model = fit_forest(fit_rows, ARMS, keys, step=PRIMARY_STEP, depth=args.depth,
                       rounds=args.rounds, min_leaf=args.min_leaf, seed=0)
    scored = paired_gain(held, model, PRIMARY_STEP, args.margin)
    secondary = paired_gain(held, fit_forest(fit_rows, ARMS, keys, step=SECONDARY_STEP,
                                             depth=args.depth, rounds=args.rounds,
                                             min_leaf=args.min_leaf, seed=0),
                            SECONDARY_STEP, args.margin)
    ceiling = oracle_gain(held)
    control = fit_linear_control(fit_rows, keys, PRIMARY_STEP)
    linear_scored = paired_gain_linear(held, control, PRIMARY_STEP, args.margin)
    gate_pass = gate_verdict(scored)
    report = OrderedDict([
        ("kind", "tape_value_stage1"), ("card", CARD), ("prereg", PREREG),
        ("which_step_gates", {
            "primary_step": PRIMARY_STEP, "reported_step": SECONDARY_STEP,
            "reason": "the fork happens at step 143, so the primary model sees what the entry "
                      "sees at that moment; declared before any fit on this band and not "
                      "chosen by an outcome"}),
        ("band", {"label_band": "%d-%d" % (LABEL_BAND[0], LABEL_BAND[-1]),
                  "fit_clusters": len(FIT_CLUSTERS), "held_out_clusters": len(HELD_OUT_CLUSTERS),
                  "cells_fit": len(fit_rows), "cells_held": len(held)}),
        ("fields", {"count": len(keys), "source": "captured snapshots, identity fields dropped"}),
        ("hyper_parameters", {"depth": args.depth, "rounds": args.rounds,
                              "min_leaf": args.min_leaf, "learning_rate": 0.05,
                              "margin": args.margin}),
        ("gate", dict(GATE, **{"pass": bool(gate_pass),
                               "applies_to": "the primary model at step %s" % PRIMARY_STEP})),
        ("primary_step_143", scored),
        ("reported_step_69", secondary),
        ("linear_control_step_143", linear_scored),
        ("prediction_error_on_held_out", prediction_error(held, model, control, PRIMARY_STEP)),
        ("hindsight_ceiling_on_held", ceiling),
        ("share_of_ceiling_collected", round(scored["mean_gain"] / ceiling["mean_gain"], 3)
            if ceiling["mean_gain"] else None),
        ("control_note", "the tree model and the linear control see exactly the same fit cells and "
                         "the same held-out cells; only the estimator differs"),
        ("run_at_utc", datetime.now(timezone.utc).isoformat(timespec="seconds")),
    ])
    (out / "stage1.json").write_text(json.dumps(report, indent=1) + "\n", encoding="utf-8")
    (out / "model.json").write_text(json.dumps(model, indent=1) + "\n", encoding="utf-8")
    (out / "linear_control.json").write_text(json.dumps(control, indent=1) + "\n", encoding="utf-8")
    (out / "selector_compiled.py").write_text(
        compile_pure_python(model, keys, args.margin), encoding="utf-8", newline="\n")
    print(json.dumps({key: value for key, value in report.items()
                      if key in ("gate", "primary_step_143", "reported_step_69",
                                 "linear_control_step_143", "hindsight_ceiling_on_held",
                                 "share_of_ceiling_collected")},
                     indent=1))
    return 0 if gate_pass else 1


if __name__ == "__main__":
    raise SystemExit(main())
