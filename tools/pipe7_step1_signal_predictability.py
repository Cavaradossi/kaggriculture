#!/usr/bin/env python3
"""Fail-closed source identity/load audit for the preregistered signal study."""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import math
import sys
from collections import Counter
from copy import deepcopy
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.isolated_file_agent import IsolatedFileAgent  # noqa: E402
from tools.obs_codec import encode_observation  # noqa: E402

FEATURES = ("seat", "market_inventory", "market_price", "own_money",
            "opponent_money", "own_hands", "opponent_hands",
            "own_quadrants", "opponent_quadrants")
CLASSES = ("BUY", "SELL", "OTHER")


def canonical_bytes(path: Path) -> bytes:
    return path.read_bytes().replace(b"\r\n", b"\n")


def audit(prereg: dict, source_root: Path) -> dict:
    rows = []
    for item in prereg["data"]["source_manifest"]:
        path = source_root / item["path"]
        row = {"path": item["path"], "split": item["split"],
               "expected_sha256": item["source_sha256"]}
        try:
            source = canonical_bytes(path)
            actual = hashlib.sha256(source).hexdigest()
            row["actual_sha256"] = actual
            row["hash_match"] = actual == item["source_sha256"]
            if not row["hash_match"]:
                raise ValueError("source SHA-256 mismatch")
            compile(path.read_text(encoding="utf-8"), str(path), "exec")
            row["compile_ok"] = True
            row["error"] = None
        except BaseException as exc:
            row["compile_ok"] = False
            row["error"] = f"{type(exc).__name__}: {exc}"
        rows.append(row)
        if not row.get("hash_match") or not row["compile_ok"]:
            break
    return {
        "schema_version": 1,
        "kind": "pipe7_step1_signal_source_audit",
        "captured_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "source": "python tools/pipe7_step1_signal_predictability.py audit --source-root <local-source-root>",
        "card_id": prereg["card_id"],
        "rows": rows,
        "all_sources_ready": len(rows) == len(prereg["data"]["source_manifest"]) and
                             all(row.get("hash_match") and row["compile_ok"] for row in rows),
        "seeds_read": [],
    }


def label(action: dict) -> str:
    for order in (action or {}).get("market", []) or []:
        if not isinstance(order, list) or len(order) < 3 or order[1] != "WHEAT":
            continue
        try:
            quantity = int(order[2])
        except (TypeError, ValueError):
            continue
        if quantity <= 0:
            continue
        if order[0] == "BUY_PRODUCT":
            return "BUY"
        if order[0] == "SELL":
            return "SELL"
    return "OTHER"


def feature_row(observation: dict, seat: int) -> list[float]:
    other = 1 - seat
    farms = observation["farms"]
    return [
        float(seat),
        float(observation["market"]["inventory"]["WHEAT"]),
        float(observation["market"]["prices"]["WHEAT"]),
        float(farms[seat]["money"]),
        float(farms[other]["money"]),
        float(len(farms[seat]["hands"])),
        float(len(farms[other]["hands"])),
        float(len(farms[seat]["unlocked_quadrants"])),
        float(len(farms[other]["unlocked_quadrants"])),
    ]


def generate_split(prereg: dict, source_root: Path, split: str) -> list[dict]:
    from kaggle_environments import make

    pipe7_path = ROOT / prereg["controls"]["state_generator"]["source"]
    seeds = prereg["data"][f"{split}_seeds"]
    rows = []
    for source in prereg["data"]["source_manifest"]:
        if source["split"] != split:
            continue
        opponent_path = source_root / source["path"]
        with IsolatedFileAgent(pipe7_path, startup_timeout=120, action_timeout=120,
                               reload_on_reset=True) as pipe7, \
                IsolatedFileAgent(opponent_path, startup_timeout=120, action_timeout=120,
                                  reload_on_reset=True) as opponent:
            for seed in seeds:
                for seat in (0, 1):
                    pipe7.reset()
                    opponent.reset()
                    env = make("kaggriculture", configuration={"seed": seed})
                    env.reset()
                    other = 1 - seat
                    action0 = pipe7(env.state[seat].observation, env.configuration)
                    opponent0 = opponent(env.state[other].observation, env.configuration)
                    actions = [None, None]
                    actions[seat] = action0
                    actions[other] = opponent0
                    env.step(actions)
                    observation = encode_observation(env.state[seat].observation,
                                                     env.configuration)
                    opponent1 = opponent(env.state[other].observation, env.configuration)
                    rows.append({
                        "split": split, "seed": seed, "seat": seat,
                        "source_sha256": source["source_sha256"],
                        "features": feature_row(observation, seat),
                        "label": label(opponent1),
                    })
    return rows


def majority(labels: list[str]) -> str:
    counts = Counter(labels)
    return max(CLASSES, key=lambda value: (counts[value], -CLASSES.index(value)))


def gini(labels: list[str]) -> float:
    if not labels:
        return 0.0
    counts = Counter(labels)
    return 1.0 - sum((counts[value] / len(labels)) ** 2 for value in CLASSES)


def fit_tree(rows: list[dict], depth: int = 0) -> dict:
    labels = [row["label"] for row in rows]
    node = {"prediction": majority(labels), "support": dict(Counter(labels))}
    if depth >= 2 or len(set(labels)) == 1:
        return node
    parent_impurity = gini(labels)
    best = None
    for feature in range(len(FEATURES)):
        values = sorted({row["features"][feature] for row in rows})
        for left_value, right_value in zip(values, values[1:]):
            threshold = (left_value + right_value) / 2
            left = [row for row in rows if row["features"][feature] <= threshold]
            right = [row for row in rows if row["features"][feature] > threshold]
            if len(left) < 4 or len(right) < 4:
                continue
            weighted = (len(left) * gini([row["label"] for row in left]) +
                        len(right) * gini([row["label"] for row in right])) / len(rows)
            gain = parent_impurity - weighted
            key = (gain, -feature, -threshold)
            if best is None or key > best[0]:
                best = (key, feature, threshold, left, right)
    if best is None or best[0][0] <= 0:
        return node
    _, feature, threshold, left, right = best
    node.update(feature=FEATURES[feature], feature_index=feature, threshold=threshold,
                left=fit_tree(left, depth + 1), right=fit_tree(right, depth + 1))
    return node


def predict(tree: dict, features: list[float]) -> str:
    node = tree
    while "feature_index" in node:
        node = node["left"] if features[node["feature_index"]] <= node["threshold"] else node["right"]
    return node["prediction"]


def metrics(rows: list[dict], predictions: list[str]) -> dict:
    confusion = {actual: {predicted: 0 for predicted in CLASSES} for actual in CLASSES}
    for row, predicted in zip(rows, predictions):
        confusion[row["label"]][predicted] += 1
    per_class = {}
    f1s = []
    for value in CLASSES:
        tp = confusion[value][value]
        support = sum(confusion[value].values())
        predicted = sum(confusion[actual][value] for actual in CLASSES)
        precision = tp / predicted if predicted else 0.0
        recall = tp / support if support else 0.0
        f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
        per_class[value] = {"support": support, "precision": precision,
                            "recall": recall, "f1": f1}
        f1s.append(f1)
    return {"rows": len(rows), "confusion": confusion, "per_class": per_class,
            "macro_f1": sum(f1s) / len(f1s)}


def gate(report: dict, baseline: dict) -> bool:
    return (report["per_class"]["BUY"]["support"] >= 4 and
            report["per_class"]["SELL"]["support"] >= 4 and
            report["macro_f1"] >= baseline["macro_f1"] + 0.15 and
            report["per_class"]["BUY"]["recall"] >= 0.5 and
            report["per_class"]["SELL"]["recall"] >= 0.5)


def run(prereg: dict, source_root: Path) -> dict:
    identity = audit(prereg, source_root)
    if not identity["all_sources_ready"]:
        return {"identity": identity, "decision": "REJECT_SOURCE_GATE"}
    train = generate_split(prereg, source_root, "train")
    tree = fit_tree(train)
    train_majority = majority([row["label"] for row in train])
    train_report = metrics(train, [predict(tree, row["features"]) for row in train])
    validation = generate_split(prereg, source_root, "validation")
    validation_report = metrics(validation, [predict(tree, row["features"]) for row in validation])
    validation_baseline = metrics(validation, [train_majority] * len(validation))
    validation_pass = gate(validation_report, validation_baseline)
    document = {"identity": identity, "features": FEATURES, "tree": tree,
                "train_majority": train_majority, "train_rows": train,
                "train_metrics": train_report, "validation_rows": validation,
                "validation_metrics": validation_report,
                "validation_baseline": validation_baseline,
                "validation_pass": validation_pass, "holdout_rows": [],
                "holdout_metrics": None, "holdout_baseline": None}
    if not validation_pass:
        document["decision"] = "DECIDED_REJECT_VALIDATION"
        return document
    holdout = generate_split(prereg, source_root, "holdout")
    holdout_report = metrics(holdout, [predict(tree, row["features"]) for row in holdout])
    holdout_baseline = metrics(holdout, [train_majority] * len(holdout))
    holdout_pass = gate(holdout_report, holdout_baseline) and (
        holdout_report["macro_f1"] > holdout_baseline["macro_f1"] + 0.15)
    document.update(holdout_rows=holdout, holdout_metrics=holdout_report,
                    holdout_baseline=holdout_baseline, holdout_pass=holdout_pass,
                    decision=("DECIDED_ACCEPT_FOUNDATION" if holdout_pass
                              else "DECIDED_REJECT_HOLDOUT"))
    return document


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=("audit", "run"))
    parser.add_argument("--prereg", default="src/agent/experiments/prereg/pipe7_step1_signal_predictability.json")
    parser.add_argument("--source-root", required=True)
    parser.add_argument("--output", default="src/agent/experiments/results/pipe7_step1_signal_predictability/source_audit.json")
    args = parser.parse_args()
    prereg = json.loads((ROOT / args.prereg).read_text(encoding="utf-8"))
    if args.command == "audit":
        document = audit(prereg, Path(args.source_root))
    else:
        payload = run(prereg, Path(args.source_root))
        document = {"schema_version": 1,
                    "kind": "pipe7_step1_signal_predictability_result",
                    "captured_at": dt.datetime.now(dt.timezone.utc).isoformat(),
                    "source": "python tools/pipe7_step1_signal_predictability.py run --source-root <local-source-root>",
                    "card_id": prereg["card_id"], **payload}
    output = ROOT / args.output
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(document, indent=2))
    if args.command == "audit" and not document["all_sources_ready"]:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
