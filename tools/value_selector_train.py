#!/usr/bin/env python3
"""CARD-VALUE-SELECTOR-BASELINE-20260920: learn which shipped continuation to run at step 144.

Card 20 stored the counterfactual outcomes (48 seed clusters x 13 arms x 2 seats, identity cells
exact zero, examiner tschinkel-router). This tool captures the step-144 observable features for the
same 96 (seed, seat) worlds by replaying the base package only - the engine is deterministic and
every arm shares the base prefix through step 143, so the join is exact - then fits two registered
deterministic learners:

  cart  : depth-2 greedy tree over the registered feature list, leaves carry an arm and its mean
          paired gain; a leaf whose best gain is <= 0 abstains and plays the shipped router.
  table : policy-gradient over quantised contexts (shop pair + money band + shed band), softmax with
          a behaviour-cloned warm start on the router's own arm and a full-feedback baseline.

The compiled candidate is the shipped entry with one line changed at the routing decision: the
router dict lookup is replaced by a walk of the frozen artifact, falling back to the router. Offline
research tooling; never imported by online code. Hyperparameters are frozen in the preregistration
and are not retuned after any evaluation number is seen.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import multiprocessing
import os
import shutil
import sys
import time
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

CARD = "CARD-VALUE-SELECTOR-BASELINE-20260920"
PREREG = "src/agent/experiments/prereg/value_selector_baseline_20260920.json"
RESULTS = os.path.join(ROOT, "src", "agent", "experiments", "results", "value_selector_baseline_20260920")
LABELS_DIR = os.path.join(ROOT, "src", "agent", "experiments", "results", "continuation_selector_ceiling_20260920")
PACKAGES = os.path.join(RESULTS, "packages")
SCREEN_BAND = list(range(1010000, 1010016))
CONFIRM_BAND = list(range(1010016, 1010048))
TRAIN_LOW, TRAIN_HIGH = 960000, 960047
ONE_SIDED_Z = 1.6449
ARMS = ["plan%d" % i for i in range(13)]
FEATURES = ["shops2", "money", "crew", "unlocked_count", "shed_total", "wheat_seed",
            "strawberry_seed", "weed_tiles", "tilled_tiles", "wheat_price", "wool_price"]
ROUTE_LINE = "            state.plan = SHOP_PLANS.get(tuple(shops[:2]), 0)"

SELECTOR_SNIPPET = '''
# Compiled value-selector artifact for %(card)s: frozen literal, offline-trained, no library.
_V21_MODEL = %(model)s      # cart node dict or context->arm table; shape named by _V21_KIND
_V21_KIND = "%(kind)s"

def _v21_features(observation):
    mine = observation["farms"][observation["player"]]
    private = observation["private"]
    shops = (observation.get("town") or {}).get("unlocked_shops") or []
    prices = (observation.get("market") or {}).get("prices") or {}
    tiles = mine.get("tiles") or []
    weed = tilled = 0
    for row in tiles:
        for tile in row or []:
            kind = tile.get("kind") if isinstance(tile, dict) else None
            weed += kind == "WEED"
            tilled += kind == "TILLED"
    seeds = {}
    for pack in private.get("inventories") or []:
        for item, qty in (pack or {}).items():
            if item.endswith("_SEED"):
                seeds[item] = seeds.get(item, 0) + int(qty)
    shed = {k: int(v) for k, v in (private.get("shed") or {}).items()}
    return {"shops2": ",".join(shops[:2]), "money": float(mine.get("money") or 0),
            "crew": 1 + len(mine.get("hands") or []), "unlocked_count": len(shops),
            "shed_total": sum(shed.values()), "wheat_seed": seeds.get("WHEAT_SEED", 0),
            "strawberry_seed": seeds.get("STRAWBERRY_SEED", 0), "weed_tiles": weed,
            "tilled_tiles": tilled, "wheat_price": float(prices.get("WHEAT") or 0),
            "wool_price": float(prices.get("WOOL") or 0)}

def _v21_select_plan(observation):
    try:
        shops = (observation.get("town") or {}).get("unlocked_shops") or []
        parent_plan = int(SHOP_PLANS.get(tuple(shops[:2]), 0))
        x = _v21_features(observation)
        if _V21_KIND == "cart":
            node = _V21_MODEL
            while "leaf_arm" not in node:
                node = node["left"] if x[node["feature"]] <= node["threshold"] else node["right"]
            arm = node["leaf_arm"] if node.get("value", -1) > 0 else None
        else:
            band = "rich" if x["money"] >= 6000 else ("mid" if x["money"] >= 3000 else "poor")
            key = x["shops2"] + "|" + band + ("|loaded" if x["shed_total"] >= 20 else "|light")
            arm = _V21_MODEL.get(key)
        if arm is None or arm == "router":
            return parent_plan
        return int(arm[4:])
    except Exception:
        return 0
'''


def digest(path):
    with open(path, "rb") as handle:
        return hashlib.sha256(handle.read()).hexdigest()


def production_entry():
    import importlib.util
    spec = importlib.util.spec_from_file_location("production_entry_under_audit",
                                                  os.path.join(ROOT, "main.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def router_arm(pair):
    return "plan%d" % (production_entry().SHOP_PLANS.get(tuple(pair.split(",")), 0)
                       if pair else 0)


# --------------------------------------------------------------------------- capture


def capture_one(job):
    seed, seat, examiner_path = job
    from kaggle_environments import make
    from tools.isolated_file_agent import IsolatedFileAgent
    import importlib.util
    spec = importlib.util.spec_from_file_location("v21_entry_%s_%s" % (os.getpid(), seed),
                                                  os.path.join(ROOT, "main.py"))
    entry = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(entry)
    policy = entry.Policy(ROOT)
    captured = {}

    def ours(observation, configuration=None):
        if int(observation["step"]) == entry.ROUTE_STEP and not captured:
            mine = observation["farms"][observation["player"]]
            private = observation["private"]
            shops = observation["town"]["unlocked_shops"]
            prices = observation["market"]["prices"]
            weed = tilled = 0
            for row in mine["tiles"]:
                for tile in row:
                    kind = tile.get("kind") if isinstance(tile, dict) else None
                    weed += kind == "WEED"
                    tilled += kind == "TILLED"
            seeds = {}
            for pack in private["inventories"]:
                for item, qty in (pack or {}).items():
                    if item.endswith("_SEED"):
                        seeds[item] = seeds.get(item, 0) + int(qty)
            captured.update({
                "shops2": ",".join(shops[:2]), "money": float(mine["money"]),
                "crew": 1 + len(mine.get("hands") or []), "unlocked_count": len(shops),
                "shed_total": sum(int(v) for v in (private.get("shed") or {}).values()),
                "wheat_seed": seeds.get("WHEAT_SEED", 0),
                "strawberry_seed": seeds.get("STRAWBERRY_SEED", 0),
                "weed_tiles": weed, "tilled_tiles": tilled,
                "wheat_price": float(prices.get("WHEAT") or 0),
                "wool_price": float(prices.get("WOOL") or 0)})
        return policy.act(observation)

    with IsolatedFileAgent(examiner_path, reload_on_reset=True) as examiner:
        environment = make("kaggriculture", configuration={"seed": int(seed)})
        players = [ours, examiner] if seat == 0 else [examiner, ours]
        environment.run(players)
    return {"seed": int(seed), "seat": seat, "features144": captured}


def run_capture(examiner_path, workers):
    jobs = [(seed, seat, examiner_path)
            for seed in range(TRAIN_LOW, TRAIN_HIGH + 1) for seat in (0, 1)]
    os.environ["PYTHONHASHSEED"] = "0"
    results = []
    with ProcessPoolExecutor(max_workers=workers, mp_context=multiprocessing.get_context("spawn")) as pool:
        for item in pool.map(capture_one, jobs, chunksize=1):
            results.append(item)
            if len(results) % 20 == 0:
                print("  captured %d/%d" % (len(results), len(jobs)), flush=True)
    return results


# --------------------------------------------------------------------------- learners


def build_samples(captures):
    labels = {}
    for grid in ("train_grid.json", "confirm_grid.json"):
        table = json.load(open(os.path.join(LABELS_DIR, grid), encoding="utf-8"))["cash_by_arm_seed_seat"]
        labels.update(table)
    samples = []
    for cell in captures:
        key = (cell["seed"], cell["seat"])
        base = labels.get("base|%d|%d" % key)
        if base is None:
            continue
        shifts = {arm: labels["%s|%d|%d" % (arm, key[0], key[1])] - base for arm in ARMS}
        samples.append({"x": cell["features144"], "shifts": shifts,
                        "context": cell["features144"]["shops2"], "cell": "%d|%d" % key})
    return samples


def best_of(group):
    arms = defaultdict(list)
    for sample in group:
        for arm, delta in sample["shifts"].items():
            arms[arm].append(delta)
    means = {arm: sum(values) / len(values) for arm, values in arms.items()}
    arm, value = max(means.items(), key=lambda item: item[1])
    return arm, value


def fit_cart(samples, features, depth=2, min_leaf=4):
    def leaf(group):
        arm, value = best_of(group)
        return {"leaf_arm": arm if value > 0 else "router", "value": round(value, 1), "n": len(group)}
    if depth <= 0:
        return leaf(samples)
    parent_arm, parent_value = best_of(samples)
    best = None
    for feature in features:
        values = sorted({s["x"][feature] for s in samples})
        for threshold in values[1:]:
            left = [s for s in samples if s["x"][feature] <= threshold]
            right = [s for s in samples if s["x"][feature] > threshold]
            if min(len(left), len(right)) < min_leaf:
                continue
            left_arm, left_value = best_of(left)
            right_arm, right_value = best_of(right)
            gain = (len(left) * left_value + len(right) * right_value) / len(samples) - parent_value
            if gain > 0 and (best is None or gain > best["gain"]):
                best = {"gain": gain, "feature": feature, "threshold": threshold,
                        "left": leaf_of(left, depth - 1, min_leaf), "right": leaf_of(right, depth - 1, min_leaf)}
    return best or leaf(samples)


def leaf_of(group, depth, min_leaf):
    return fit_cart(group, FEATURES, depth, min_leaf)


def fit_table(samples):
    """Quantised-context policy gradient with router behaviour-clone warm start and a
    full-feedback softmax baseline; deterministic, stdlib only."""
    import math

    def context_of(x):
        band = "rich" if x["money"] >= 6000 else ("mid" if x["money"] >= 3000 else "poor")
        return x["shops2"] + "|" + band + ("|loaded" if x["shed_total"] >= 20 else "|light")

    rows = [(context_of(s["x"]), s["shifts"]) for s in samples]
    scores = {}
    for ctx, _shifts in rows:
        scores.setdefault(ctx, {arm: 0.0 for arm in ARMS})
        scores[ctx][router_arm(ctx.split("|")[0])] += 3.0        # behaviour clone the router
    for _epoch in range(400):
        for ctx, shifts in rows:
            logits = scores[ctx]
            top = max(logits.values())
            weights = {arm: math.exp(value - top) for arm, value in logits.items()}
            total = sum(weights.values())
            probabilities = {arm: weight / total for arm, weight in weights.items()}
            rewards = {arm: shifts.get(arm, 0.0) for arm in ARMS}
            baseline = sum(probabilities[arm] * rewards[arm] for arm in ARMS)
            for arm in ARMS:
                scores[ctx][arm] += 0.4 * probabilities[arm] * (rewards[arm] - baseline)
    return {ctx: max(values, key=values.get) for ctx, values in scores.items()}


# --------------------------------------------------------------------------- compile


def materialise_base_package():
    folder = os.path.join(PACKAGES, "base_parent")
    os.makedirs(folder, exist_ok=True)
    shutil.copyfile(os.path.join(ROOT, "main.py"), os.path.join(folder, "main.py"))
    shutil.copyfile(os.path.join(ROOT, "actions.json"), os.path.join(folder, "actions.json"))
    shutil.copyfile(os.path.join(ROOT, "LICENSE.txt"), os.path.join(folder, "LICENSE.txt"))
    return folder


def compile_selector(name, kind, model):
    source = open(os.path.join(ROOT, "main.py"), encoding="utf-8").read()
    if source.count(ROUTE_LINE) != 1:
        raise SystemExit("the routing line moved; the compiler refuses to patch blind")
    snippet = SELECTOR_SNIPPET % {"card": CARD, "model": json.dumps(model), "kind": kind}
    patched = source.replace(ROUTE_LINE, "            state.plan = _v21_select_plan(observation)")
    patched = patched.replace("class FarmView:", snippet + "\n\nclass FarmView:", 1)
    folder = os.path.join(PACKAGES, name)
    os.makedirs(folder, exist_ok=True)
    shutil.copyfile(os.path.join(ROOT, "main.py"), os.path.join(folder, "main.py.bundled_parent"))
    with open(os.path.join(folder, "main.py"), "w", encoding="utf-8") as handle:
        handle.write(patched)
    shutil.copyfile(os.path.join(ROOT, "actions.json"), os.path.join(folder, "actions.json"))
    shutil.copyfile(os.path.join(ROOT, "LICENSE.txt"), os.path.join(folder, "LICENSE.txt"))
    return folder, digest(os.path.join(folder, "main.py"))


# --------------------------------------------------------------------------- evaluate


def play_one(job):
    folder, seed, seat, examiner_path = job
    from kaggle_environments import make
    from tools.isolated_file_agent import IsolatedFileAgent
    import importlib.util
    spec = importlib.util.spec_from_file_location("v21_eval_%s_%s_%s" % (os.getpid(), seed, seat),
                                                  os.path.join(folder, "main.py"))
    entry = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(entry)
    policy = entry.Policy(folder)

    def ours(observation, configuration=None):
        return policy.act(observation)

    started = time.time()
    note = ""
    cash = 0.0
    try:
        with IsolatedFileAgent(examiner_path, reload_on_reset=True) as examiner:
            environment = make("kaggriculture", configuration={"seed": int(seed)})
            players = [ours, examiner] if seat == 0 else [examiner, ours]
            environment.run(players)
        last = environment.steps[-1]
        observation = last[seat].get("observation")
        cash = float(observation["farms"][seat]["money"])
    except Exception as error:
        cash, note = 0.0, "%s: %s" % (type(error).__name__, error)
    return {"folder": folder, "seed": int(seed), "seat": int(seat), "cash": cash,
            "seconds": round(time.time() - started, 2), "crash": note,
            "pythonhashseed": os.environ.get("PYTHONHASHSEED")}


def run_folder(folder, seeds, examiner_path, workers, ledger):
    jobs = [(folder, seed, seat, examiner_path) for seed in seeds for seat in (0, 1)]
    done = set()
    results = []
    if os.path.exists(ledger):
        for line in open(ledger, encoding="utf-8"):
            item = json.loads(line)
            results.append(item)
            done.add((item["seed"], item["seat"]))
    pending = [job for job in jobs if (job[1], job[2]) not in done]

    def record(result):
        results.append(result)
        with open(ledger, "a", encoding="utf-8") as handle:
            handle.write(json.dumps(result, ensure_ascii=False) + "\n")

    if pending:
        with ProcessPoolExecutor(max_workers=workers, mp_context=multiprocessing.get_context("spawn")) as pool:
            for result in pool.map(play_one, pending, chunksize=1):
                record(result)
                print("  %d/%d" % (len(results), len(jobs)), flush=True)
    return results


def paired_stats(seeds, ours_rows, base_rows):
    ours = {}
    for item in ours_rows:
        ours.setdefault(item["seed"], []).append(item["cash"])
    base = {}
    for item in base_rows:
        base.setdefault(item["seed"], []).append(item["cash"])
    values = []
    for seed in seeds:
        if seed in ours and seed in base:
            values.append(sum(ours[seed]) / len(ours[seed]) - sum(base[seed]) / len(base[seed]))
    count = len(values)
    if count == 0:
        return {"clusters": 0}
    mean = sum(values) / count
    spread = (sum((value - mean) ** 2 for value in values) / (count - 1)) ** 0.5 if count > 1 else 0.0
    se = spread / count ** 0.5
    return {"clusters": count, "mean": round(mean, 1), "cluster_sd": round(spread, 1),
            "standard_error": round(se, 1), "one_sided_95_lower": round(mean - ONE_SIDED_Z * se, 1),
            "positive_clusters": sum(1 for value in values if value > 0), "differences": values}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", choices=("capture", "train", "evaluate"), required=True)
    parser.add_argument("--features", default=os.path.join(RESULTS, "features_train.json"))
    parser.add_argument("--model-out", default=os.path.join(RESULTS, "g0_learner.json"))
    parser.add_argument("--band", choices=("screen", "confirm"), default="screen")
    parser.add_argument("--examiner", default=os.path.join(
        ROOT, "tests", "fixtures", "submissions", "tschinkel", "main.py"))
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    os.environ["PYTHONHASHSEED"] = "0"
    os.makedirs(RESULTS, exist_ok=True)

    if args.stage == "capture":
        captures = run_capture(args.examiner, args.workers)
        with open(args.features, "w", encoding="utf-8") as handle:
            json.dump(captures, handle, ensure_ascii=False)
        print("wrote %d feature cells" % len(captures))
        return 0

    if args.stage == "train":
        captures = json.load(open(args.features, encoding="utf-8"))
        samples = build_samples(captures)
        cart = fit_cart(samples, FEATURES)
        table = fit_table(samples)
        artifacts = {"card": CARD, "prereg": PREREG, "samples": len(samples),
                     "cart": cart, "table": table, "features": FEATURES}
        with open(args.model_out, "w", encoding="utf-8") as handle:
            json.dump(artifacts, handle, ensure_ascii=False, indent=1)
        base_folder, base_sha = compile_selector("cart_selector", "cart", cart)
        table_folder, table_sha = compile_selector("table_selector", "table", table)
        print(json.dumps({"samples": len(samples),
                          "cart_root_feature": cart.get("feature", "(root leaf)"),
                          "cart_sha256": base_sha, "table_sha256": table_sha}, ensure_ascii=False))
        return 0

    seeds = SCREEN_BAND if args.band == "screen" else CONFIRM_BAND
    artifacts = json.load(open(args.model_out, encoding="utf-8"))
    cart_folder, cart_sha = compile_selector("cart_selector", "cart", artifacts["cart"])
    table_folder, table_sha = compile_selector("table_selector", "table", artifacts["table"])
    base_folder = materialise_base_package()
    payload = {"card": CARD, "prereg": PREREG, "stage": "evaluate", "band": args.band,
               "seeds": seeds, "examiner": {"path": args.examiner, "sha256": digest(args.examiner)},
               "models": {"cart_sha256": cart_sha, "table_sha256": table_sha,
                          "parent_main_sha256": digest(os.path.join(ROOT, "main.py"))},
               "run_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    base_rows = run_folder(base_folder, seeds, args.examiner, args.workers,
                           os.path.join(RESULTS, "base_%s.jsonl" % args.band))
    for name, folder in (("cart", cart_folder), ("table", table_folder)):
        rows = run_folder(folder, seeds, args.examiner, args.workers,
                          os.path.join(RESULTS, "%s_%s.jsonl" % (name, args.band)))
        stats = paired_stats(seeds, rows, base_rows)
        stats["crashes"] = sum(1 for item in rows if item["crash"])
        payload[name] = stats
    with open(args.out, "w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=1)
    print("wrote", args.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
