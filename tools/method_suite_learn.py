"""Special action 2026-09-19: machine-learning and reinforcement-learning lanes on the base tape.

Both lanes consume exactly what the beam produced: logged paired shifts of each arm against the
control, on the same cells, with the step-144 state that a live agent can observe. The learning
target is the route decision itself - which already-generated tape suits this opening - compiled
into the same shape the public route-selector packages use: a small deterministic table plus the
parent as fallback, no training library on the online path.

  cart  : depth-limited greedy regression tree on (shops, money, prices) fitted to the shifts.
  rl    : batch policy-gradient over the same logged data with full feedback (every arm's outcome
          is known for each context), behaviour-cloned warm start from the globally best arm.
  oracle: hindsight per-context best arm, reported as the ceiling the two learners are chasing,
          never as a candidate.

Offline research tooling; the compiled packages are experiment artifacts and never enter the repo.
"""
from __future__ import annotations

import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import method_suite_run as runner  # noqa: E402
from method_suite_arms import ARMS, build_variant_tapes, base_tapes  # noqa: E402

RESULTS = runner.RESULTS
VARIANTS = runner.VARIANTS
HOLDOUT_A = list(range(7301, 7317))
HOLDOUT_B = list(range(7317, 7333))
ARM_SLOTS = [1] + list(range(3, 13))  # slot 2 stays the shared endgame tape


# ---------------------------------------------------------------------------
# features a live agent can read at the routing step


def observe_features(observation):
    farms = observation["farms"]
    mine = farms[observation["player"]]
    shops = (observation.get("town") or {}).get("unlocked_shops") or []
    prices = (observation.get("market") or {}).get("prices") or {}
    return {
        "shops2": ",".join(shops[:2]),
        "money": float(mine.get("money") or 0.0),
        "wheat_price": float(prices.get("WHEAT") or 0),
        "wool_price": float(prices.get("WOOL") or 0),
    }


def row_features(row):
    features = row.get("features144") or {}
    prices = features.get("prices") or {}
    return {
        "shops2": features.get("shops2", ""),
        "money": float(features.get("money") or 0),
        "wheat_price": float(prices.get("WHEAT") or 0),
        "wool_price": float(prices.get("WOOL") or 0),
    }


# ---------------------------------------------------------------------------
# tiny deterministic CART on paired shifts (numpy only)


def _split_score(samples, feature, threshold):
    left = [s for s in samples if s["x"][feature] <= threshold]
    right = [s for s in samples if s["x"][feature] > threshold]
    if not left or not right:
        return None
    def value(group):
        arms = {}
        for s in group:
            for arm, delta in s["shifts"].items():
                arms.setdefault(arm, []).extend(delta)
        means = {a: sum(v) / len(v) for a, v in arms.items()}
        best = max(means.items(), key=lambda item: item[1])
        return best
    parent_best = value(samples)
    left_best, right_best = value(left), value(right)
    gain = (len(left) * left_best[1] + len(right) * right_best[1]) / len(samples) - parent_best[1]
    if min(len(left), len(right)) < 4:
        return None
    return {"gain": gain, "feature": feature, "threshold": threshold,
            "parent_best": parent_best, "left_best": left_best, "right_best": right_best}


def fit_tree(samples, features, depth=2):
    def leaf(group):
        arms = {}
        for s in group:
            for arm, delta in s["shifts"].items():
                arms.setdefault(arm, []).extend(delta)
        means = {a: sum(v) / len(v) for a, v in arms.items()}
        best_arm, best_value = max(means.items(), key=lambda item: item[1])
        return {"leaf_arm": best_arm, "value": round(best_value, 1), "n": len(group)}
    if depth <= 0:
        return leaf(samples)
    best = None
    for feature in features:
        values = sorted({s["x"][feature] for s in samples})
        for threshold in values[1:]:
            score = _split_score(samples, feature, threshold)
            if score and (best is None or score["gain"] > best["gain"]):
                best = score
    if not best or best["gain"] <= 0:
        return leaf(samples)
    left = [s for s in samples if s["x"][best["feature"]] <= best["threshold"]]
    right = [s for s in samples if s["x"][best["feature"]] > best["threshold"]]
    return {"feature": best["feature"], "threshold": best["threshold"],
            "left": fit_tree(left, features, depth - 1),
            "right": fit_tree(right, features, depth - 1),
            "gain": round(best["gain"], 1)}


def tree_predict(node, x):
    while "leaf_arm" not in node:
        node = node["left"] if x[node["feature"]] <= node["threshold"] else node["right"]
    return node["leaf_arm"]


# ---------------------------------------------------------------------------
# batch policy gradient with full feedback and behaviour-clone warm start


def fit_policy_gradient(samples, arms, epochs=400, lr=0.4, bc_arm=None):
    """softmax over arms with per-context scores; advantage against the control is the reward."""
    import numpy as np
    contexts = sorted({s["context"] for s in samples})
    index = {c: i for i, c in enumerate(contexts)}
    arm_index = {a: j for j, a in enumerate(arms)}
    scores = np.zeros((len(contexts), len(arms)))
    if bc_arm in arm_index:
        scores[:, arm_index[bc_arm]] = 3.0  # behaviour clone: start trusting the known winner
    rows = []
    for sample in samples:
        rewards = {a: sum(sample["shifts"].get(a, [0.0])) / max(1, len(sample["shifts"].get(a, [0.0])))
                   for a in arms}
        rows.append((index[sample["context"]], rewards))
    for _ in range(epochs):
        for ci, rewards in rows:
            logits = scores[ci]
            shifted = logits - logits.max()
            probabilities = np.exp(shifted)
            probabilities /= probabilities.sum()
            advantage = np.array([rewards[a] for a in arms])
            advantage = advantage - (probabilities * advantage).sum()  # full-feedback baseline
            scores[ci] += lr * probabilities * advantage
    policy = {context: arms[int(scores[index[context]].argmax())] for context in contexts}
    return policy, scores


# ---------------------------------------------------------------------------
# compiling a table back into the shipped shape: same entry, same guard, new route source


ROUTE_LINE = "            state.plan = SHOP_PLANS.get(tuple(shops[:2]), 0)"
SELECTOR_SNIPPET = '''
# Compiled route table (special action 2026-09-19, experiment artifact, not production).
# Contexts the policy does not name keep the shipped routing exactly as it is, so a holdout
# difference against the control package is the policy's, not the router's.
_MS_ARMS = %s
_MS_POLICY = %s  # context key -> arm name; unnamed contexts play the shipped route

def _ms_context(observation):
    farms = observation["farms"]
    mine = farms[observation["player"]]
    shops = (observation.get("town") or {}).get("unlocked_shops") or []
    return ",".join(shops[:2]) + "|" + ("rich" if float(mine.get("money") or 0) >= 900 else "poor")

def _ms_select_plan(observation):
    try:
        shops = (observation.get("town") or {}).get("unlocked_shops") or []
        parent_plan = int(SHOP_PLANS.get(tuple(shops[:2]), 0))
        arm = _MS_POLICY.get(_ms_context(observation))
        if arm is None:
            return parent_plan
        return int(_MS_ARMS.get(arm, parent_plan))
    except Exception:
        return 0
'''


def build_selector_package(name, arm_assignment, policy_by_context):
    """arm_assignment: {arm name -> tape slot}; policy: {context -> arm}."""
    parent = base_tapes()
    slot_tapes = {}
    for arm, slot in arm_assignment.items():
        variant, _changed, _applied = build_variant_tapes(arm)
        slot_tapes[slot] = variant[0]
    tapes = list(parent)
    for slot, tape in slot_tapes.items():
        tapes[slot] = tape
    source = open(os.path.join(ROOT, "main.py"), encoding="utf-8").read()
    if ROUTE_LINE not in source:
        raise SystemExit("route line moved; the selector compiler refuses to patch blind")
    snippet = SELECTOR_SNIPPET % (json.dumps({a: s for a, s in arm_assignment.items() if a != "control"}),
                                  json.dumps(policy_by_context))
    patched = source.replace(ROUTE_LINE, "            state.plan = _ms_select_plan(observation)")
    patched = patched.replace("class FarmView:", snippet + "\n\nclass FarmView:", 1)
    folder = os.path.join(VARIANTS, name)
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, "actions.json"), "w", encoding="utf-8") as handle:
        json.dump(tapes, handle, separators=(",", ":"))
    with open(os.path.join(folder, "main.py"), "w", encoding="utf-8") as handle:
        handle.write(patched)
    with open(os.path.join(ROOT, "LICENSE.txt"), "rb") as reader, \
            open(os.path.join(folder, "LICENSE.txt"), "wb") as writer:
        writer.write(reader.read())
    return folder


# ---------------------------------------------------------------------------


def collect_training_samples():
    """One sample per (examiner, seed, seat) live cell: features plus per-arm paired shift."""
    import method_suite_arms as arms_module
    _done, rows = runner.load_done("screen")
    _done, confirm_rows = runner.load_done("confirm")
    shop_plans = runner.parent_shop_plans()
    by_cell = {}
    for row in rows:
        if runner.is_plan0_live(row, shop_plans):
            by_cell.setdefault((row["examiner"], row["seed"], row["seat"]), []).append(row)
    shift_rows = runner.paired_shift_rows([r for cell in by_cell.values() for r in cell])
    samples = []
    for (examiner, seed, seat), cell_rows in by_cell.items():
        anchor = next((r for r in cell_rows if r["arm"] == "control"), None)
        if anchor is None:
            continue
        shifts = {arm: [values[(examiner, seed)]] for arm, values in shift_rows.items()
                  if values.get((examiner, seed)) is not None}
        x = row_features(anchor)
        samples.append({"context": "%s|poor" % x["shops2"] if x["money"] < 900 else "%s|rich" % x["shops2"],
                        "x": x, "shifts": shifts, "cell": (examiner, seed, seat)})
    return samples


def command_learn(workers):
    samples = collect_training_samples()
    if not samples:
        raise SystemExit("no plan0-live training cells yet; run screen and confirm first")
    with open(os.path.join(RESULTS, "screen_summary.json"), encoding="utf-8") as handle:
        screen = json.load(handle)
    survivors = screen["survivors"]
    verdicts = {}
    verdict_path = os.path.join(RESULTS, "confirm_verdicts.json")
    if os.path.isfile(verdict_path):
        with open(verdict_path, encoding="utf-8") as handle:
            verdicts = json.load(handle)
    positive = [arm for arm, entry in verdicts.items()
                if entry["verdict"].startswith("IMPROVED")]
    if survivors:
        ranked_pool = survivors
    else:
        # nothing beat the control on average; the selector task becomes "find the contexts where a
        # near-miss arm is nonetheless positive", which is the honest reading of a negative beam.
        pool = [(arm, entry["mean_shift"]) for arm, entry in screen["per_arm"].items()
                if arm != "control" and entry["rng"] == "neutral"]
        ranked_pool = [arm for arm, _ in sorted(pool, key=lambda item: -item[1])[:6]]
    arms_in_play = list(dict.fromkeys(["control"] + positive + ranked_pool))
    gates = {"training_cells": len(samples), "arms_in_play": arms_in_play,
             "unconditional_survivors": survivors,
             "no_positive_arm": not survivors and not positive}
    feature_names = ["money", "wheat_price", "wool_price"]
    tree = fit_tree(samples, feature_names, depth=2)
    global_best = max(arms_in_play,
                      key=lambda arm: sum(sum(s["shifts"].get(arm, [0.0])) / max(1, len(s["shifts"].get(arm, [1])))
                                          for s in samples))
    policy, _scores = fit_policy_gradient(samples, arms_in_play, bc_arm=global_best)
    # hindsight ceiling for reporting only
    oracle = {}
    for sample in samples:
        best = max(arms_in_play, key=lambda a: sum(sample["shifts"].get(a, [0.0])) / max(1, len(sample["shifts"].get(a, [1]))))
        oracle[sample["context"]] = best
    cart_policy = {}
    for sample in samples:
        cart_policy[sample["context"]] = tree_predict(tree, sample["x"])

    def to_assignment(policy):
        assignment, contexts = {}, {}
        chosen = sorted(a for a in set(policy.values()) if a != "control")
        for slot, arm in zip(ARM_SLOTS, chosen):
            assignment[arm] = slot
        for context, arm in policy.items():
            contexts[context] = arm if (arm == "control" or arm in assignment) else "control"
        return assignment, contexts

    packages = {}
    for label, policy in (("cart", cart_policy), ("rl", policy), ("oracle", oracle),
                          ("best", {context: global_best for context in set(list(policy) + list(oracle))})):
        assignment, contexts = to_assignment(policy)
        folder = build_selector_package("selector_" + label, assignment, contexts)
        packages[label] = {"folder": folder, "assignment": assignment, "policy": contexts,
                           "tree": tree if label == "cart" else None}
    with open(os.path.join(RESULTS, "learning_models.json"), "w", encoding="utf-8") as handle:
        json.dump({"gates": gates, "global_best": global_best,
                   "tree": tree, "rl_policy": policy, "cart_policy": cart_policy,
                   "oracle_policy": oracle, "assignments": {k: v["assignment"] for k, v in packages.items()},
                   "compiled_policies": {k: v["policy"] for k, v in packages.items()}},
                  handle, indent=1, ensure_ascii=False)
    # holdout evaluation: every selector plus the control, both examiners, both seats
    job_list = []
    for seeds in (HOLDOUT_A, HOLDOUT_B):
        for seed in seeds:
            for examiner in runner.EXAMINERS:
                for seat in (0, 1):
                    for package in ("control", "selector_cart", "selector_rl", "selector_best", "selector_oracle"):
                        job_list.append((package, examiner, seed, seat))
    ran = runner.run_jobs("learning", job_list, workers)
    print("learning: %d new games" % ran)
    return summarize_learning()


def summarize_learning():
    _done, rows = runner.load_done("learning")
    verdicts = {}
    halves = {"A": [r for r in rows if r["seed"] in set(HOLDOUT_A)],
              "B": [r for r in rows if r["seed"] in set(HOLDOUT_B)]}
    for package in ("selector_cart", "selector_rl", "selector_best", "selector_oracle"):
        per_half, signs = {}, []
        for half, subset in halves.items():
            summary = runner.summarize_split(subset)
            entry = summary.get(package)
            per_half[half] = entry
            if entry:
                signs.append(entry["mean_shift"] > 0)
        if not signs:
            verdict = "no data"
        elif any((per_half[h] or {}).get("crashes_or_errors") for h in per_half):
            verdict = "REJECTED_FOR_CRASH"
        else:
            mags = [(abs(per_half[h]["mean_shift"]), per_half[h]["standard_error"] or 1.0)
                    for h in per_half if per_half.get(h)]
            if all(m <= max(50.0, 1.0 * se) for m, se in mags):
                verdict = "EQUIVALENT_TO_CONTROL"  # degenerate policies compiled to the shipped behaviour
            elif all(per_half[h]["mean_shift"] > (per_half[h]["standard_error"] or 1.0) for h in per_half if per_half.get(h)):
                verdict = "IMPROVED"
            elif all(per_half[h]["mean_shift"] < -(per_half[h]["standard_error"] or 1.0) for h in per_half if per_half.get(h)):
                verdict = "REGRESSED"
            else:
                verdict = "INCONCLUSIVE"
        verdicts[package] = {"bands": per_half, "verdict": verdict}
    from datetime import datetime as _dt, timezone as _tz
    document = {"captured_at": _dt.now(_tz.utc).isoformat(),
                "kind": "learning_lane_verdicts", "source": " ".join(sys.argv),
                "games": len(rows), "verdicts": verdicts}
    with open(os.path.join(RESULTS, "learning_verdicts.json"), "w", encoding="utf-8") as handle:
        json.dump(document, handle, indent=1, ensure_ascii=False)
    print(json.dumps({k: v["verdict"] for k, v in verdicts.items()}, indent=1))
    return 0


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=("learn", "summarize"))
    parser.add_argument("--workers", type=int, default=8)
    args = parser.parse_args()
    raise SystemExit(command_learn(args.workers) if args.command == "learn" else summarize_learning())
