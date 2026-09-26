"""Value model over the shipped continuations, and its pure-Python export.

One gradient-boosted tree ensemble per continuation predicts that continuation's cash gain over
the parent's own routing, from the observation the entry can legitimately see at the fork step.
The selector plays argmax over the arms and keeps the parent's tape when nothing clears the
margin guard, so a silent selector is the same object as the base behaviour.

Only the standard library is used, on purpose: the fitted model is compiled into a literal
decision table, and a contract test proves the table answers every captured row the same way the
in-memory model does. That is what lets a learned component ship inside the one-second per-turn
limit without a runtime dependency.
"""
from __future__ import annotations

import argparse
import json
import math
import statistics
from collections import OrderedDict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "src" / "agent" / "experiments" / "results" / "large_label_tape_value_model_20260926"
LEARNING_RATE = 0.05


def folds_by_cluster(rows, folds: int) -> list:
    """Split by seed cluster, never by row, so the two seats of a world cannot straddle a fold."""
    clusters = OrderedDict()
    for row in rows:
        clusters.setdefault(int(row["seed"]), []).append(row)
    if len(clusters) < folds:
        raise ValueError("asked for %d folds over only %d clusters" % (folds, len(clusters)))
    buckets = [[] for _ in range(folds)]
    for offset, seed in enumerate(sorted(clusters)):
        buckets[offset % folds].extend(clusters[seed])
    return [bucket for bucket in buckets if bucket]


def _candidate_thresholds(values, cap: int = 24) -> list:
    distinct = sorted(set(values))
    if len(distinct) < 2:
        return []
    if len(distinct) > cap:
        step = len(distinct) / float(cap)
        distinct = [distinct[int(round(index * step))] for index in range(cap)]
        distinct = sorted(set(distinct))
    return [(distinct[index] + distinct[index + 1]) / 2.0
            for index in range(len(distinct) - 1)]


def _sse(values: list) -> float:
    if not values:
        return 0.0
    mean = sum(values) / len(values)
    return sum((value - mean) ** 2 for value in values)


def _grow(target: list, rows: list, keys: list, depth: int, min_leaf: int):
    indices = list(range(len(target)))
    node_value = sum(target[i] for i in indices) / len(indices)
    if depth <= 0 or len(indices) <= 2 * min_leaf:
        return {"leaf": node_value}
    best = None
    for position, key in enumerate(keys):
        column = [row["features"][key] for row in rows]
        for threshold in _candidate_thresholds([column[index] for index in indices]):
            left = [index for index in indices if column[index] <= threshold]
            right = [index for index in indices if column[index] > threshold]
            if len(left) < min_leaf or len(right) < min_leaf:
                continue
            gain = (_sse([target[index] for index in indices])
                    - _sse([target[index] for index in left])
                    - _sse([target[index] for index in right]))
            if gain <= 1e-9:
                continue
            if best is None or gain > best["gain"]:
                best = {"gain": gain, "position": position, "key": key,
                        "threshold": threshold, "left": left, "right": right}
    if best is None:
        return {"leaf": node_value}
    return {"key": best["key"], "threshold": best["threshold"],
            "left": _grow_branch(target, rows, keys, best["left"], depth - 1, min_leaf),
            "right": _grow_branch(target, rows, keys, best["right"], depth - 1, min_leaf)}


def _grow_branch(target, rows, keys, indices, depth, min_leaf):
    branch_rows = [rows[index] for index in indices]
    branch_target = [target[index] for index in indices]
    return _grow(branch_target, branch_rows, keys, depth, min_leaf)


def fit_forest(cells, arms, keys, step: str = "69", depth: int = 3, rounds: int = 120,
               min_leaf: int = 20, seed: int = 0) -> dict:
    """Fit one ensemble per arm on the gain over the parent's own routing."""
    rows = []
    for cell in cells:
        features = dict(cell["features"][step])
        for key in keys:
            if key not in features:
                raise KeyError("captured row seed %s seat %s has no field %s"
                               % (cell.get("seed"), cell.get("seat"), key))
            features[key] = float(features[key])
        rows.append({"seed": int(cell["seed"]), "seat": int(cell["seat"]), "features": features})
    models = OrderedDict()
    for arm in arms:
        target = [float(cell["gains"][arm]) for cell in cells]
        init = sum(target) / len(target) if target else 0.0
        prediction = [init] * len(target)
        trees = []
        for _ in range(rounds):
            residual = [target[index] - prediction[index] for index in range(len(target))]
            tree = _grow(residual, rows, keys, depth, min_leaf)
            scale(tree, LEARNING_RATE)
            trees.append(tree)
            for index in range(len(prediction)):
                prediction[index] += walk(tree, rows[index]["features"])
            if max(abs(value) for value in residual) < 1e-9:
                break
        models[arm] = {"init": init, "trees": trees}
    return {"kind": "tape_value_forest", "step": step, "keys": list(keys),
            "fit_rows": len(rows), "depth": depth, "rounds": rounds, "min_leaf": min_leaf,
            "learning_rate": LEARNING_RATE, "seed": seed, "arms": models}


def scale(node, factor: float) -> None:
    if "leaf" in node:
        node["leaf"] *= factor
        return
    scale(node["left"], factor)
    scale(node["right"], factor)


def walk(node, features: dict) -> float:
    while "leaf" not in node:
        if node["key"] not in features:
            raise KeyError(node["key"])
        node = node["left"] if features[node["key"]] <= node["threshold"] else node["right"]
    return node["leaf"]


def predict_gains(model: dict, features: dict, keys: list) -> dict:
    missing = [key for key in keys if key not in features]
    if missing:
        raise KeyError(missing[0])
    clean = {key: float(features[key]) for key in keys}
    gains = OrderedDict()
    for arm, fitted in model["arms"].items():
        total = fitted["init"]
        for tree in fitted["trees"]:
            total += walk(tree, clean)
        gains[arm] = total
    return gains


def choose_arm(model: dict, features: dict, margin: float, default_arm: str = "base") -> str:
    gains = predict_gains(model, features, model["keys"])
    if not gains:
        return default_arm
    best = max(gains, key=lambda arm: gains[arm])
    return best if gains[best] > margin else default_arm


def compile_node(node, indent: str, keys: list) -> str:
    if "leaf" in node:
        return "%sreturn %r\n" % (indent, float(node["leaf"]))
    return ("%sif features[%r] <= %r:\n%s"
            % (indent, node["key"], node["threshold"],
               compile_node(node["left"], indent + "    ", keys))
            + "%selse:\n%s" % (indent, compile_node(node["right"], indent + "    ", keys)))


def compile_pure_python(model: dict, keys: list, margin: float, default_arm: str = "base") -> str:
    """Emit the fitted model as a literal decision table over those fields."""
    def function_name(arm: str) -> str:
        return "_gain_" + arm

    parts = ['"""Generated by tools/tape_value_forest.py. Frozen thresholds, no dependencies."""',
             "INIT = %r" % {arm: float(fitted["init"]) for arm, fitted in model["arms"].items()},
             "MARGIN = %r" % float(margin),
             "DEFAULT_ARM = %r" % default_arm,
             ""]
    body = []
    for arm, fitted in model["arms"].items():
        parts.append("def %s(features):" % function_name(arm))
        parts.append("    total = INIT[%r]" % arm)
        for position, tree in enumerate(fitted["trees"]):
            tree_name = "_tree_%s_%d" % (arm, position)
            parts.append("    def %s(features):" % tree_name)
            parts.extend("    " + line.rstrip()
                         for line in compile_node(tree, "        ", keys).splitlines())
            parts.append("    total += %s(features)" % tree_name)
        parts.append("    return total")
        parts.append("")
    body.append("def decide(features):")
    body.append("    gains = {}")
    for arm in model["arms"]:
        body.append("    gains[%r] = %s(features)" % (arm, function_name(arm)))
    body.extend(["    if not gains:",
                 "        return DEFAULT_ARM",
                 "    best = max(gains, key=lambda arm: gains[arm])",
                 "    return best if gains[best] > MARGIN else DEFAULT_ARM",
                 ""])
    return "\n".join(parts + body)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--model", required=True, help="fitted model json to export")
    parser.add_argument("--out", required=True)
    parser.add_argument("--margin", type=float, default=0.0)
    args = parser.parse_args(argv)
    model = json.loads(Path(args.model).read_text(encoding="utf-8"))
    source = compile_pure_python(model, model["keys"], args.margin)
    Path(args.out).write_text(source, encoding="utf-8", newline="\n")
    print("wrote %s (%d lines, %d arms, %d fields)"
          % (args.out, source.count("\n") + 1, len(model["arms"]), len(model["keys"])))
    compile(source, str(args.out), "exec")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
