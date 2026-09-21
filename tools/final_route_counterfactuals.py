#!/usr/bin/env python3
"""CARD-FINAL-ROUTE-SELECTOR-648-20260921: counterfactual tail-arm labels for the step-648 choice.

The shipped entry hardcodes `state.plan = 2` at step 648 (main.py FINAL_PLAN_STEP block), so each
arm differs from base only in which tape it replays over steps 648..718. Prefixes are identical
through step 647 for a fixed (seed, seat); the engine is deterministic with PYTHONHASHSEED=0 and
the examiner runs through IsolatedFileAgent per episode, exactly as in tools/continuation_ceiling.py.

The decision-time feature vector is extracted from the observation the entry itself sees at step
648 (same information boundary as FarmView plus publicly visible opponent farms) and captured per
episode so arms can be cross-checked: all arms of one (seed, seat) must show byte-identical
features, which doubles as a prefix-identity audit. Offline tooling; never imported by online code.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import multiprocessing
import os
import shutil
import sys
import time
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

CARD = "CARD-FINAL-ROUTE-SELECTOR-648-20260921"
PREREG = "src/agent/experiments/prereg/final_route_selector_648_20260921.json"
RESULTS = os.path.join(ROOT, "src", "agent", "experiments", "results",
                       "final_route_selector_20260921")
ARMS_ROOT = os.path.join(RESULTS, "packages")
ONE_SIDED_Z = 1.6449
TRAIN_BAND = list(range(1080000, 1080032))
VALIDATION_BAND = list(range(1080032, 1080048))
# Arm census before any outcome run (see tail_arm_groups): plans 2..12 share one byte-identical
# tail over steps 648..718, so the 13-arm registered action set collapses to three distinct tails.
ARM_NAMES = ["tail0", "tail1", "tail2"]
CONTROL_ARM = "tail2"
REGISTERED_PLANS = list(range(13))


def tail_arm_groups():
    """sha256 grouping of the step-648..718 slices of the shipped tapes: registered-arm -> distinct tail."""
    tapes = json.loads(open(os.path.join(ROOT, "actions.json"), encoding="utf-8").read())
    groups = {}
    for plan in REGISTERED_PLANS:
        tail_hash = hashlib.sha256(
            json.dumps(tapes[plan][648:719], sort_keys=True).encode("utf-8")).hexdigest()
        groups.setdefault(tail_hash[:16], []).append(plan)
    return {"distinct_tails": {key: members for key, members in groups.items()},
            "control_group_contains_plan_2": any(2 in members for members in groups.values())}

FINAL_BLOCK = '''        if step == FINAL_PLAN_STEP:
            state.plan = 2
'''

TILE_CROP_KIND = "CROP"


def digest(path):
    with open(path, "rb") as handle:
        return hashlib.sha256(handle.read()).hexdigest()


def production_entry():
    spec = importlib.util.spec_from_file_location("final_route_entry_under_audit",
                                                  os.path.join(ROOT, "main.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def decision_features(observation):
    """Frozen ONLINE-legal feature map at step 648. Keys are the registered feature names; the
    list is part of the preregistered information boundary and must not grow after labels exist."""
    seat = int(observation["player"])
    entry = production_entry()
    farms = observation["farms"]
    own = farms[seat]
    opponent = farms[1 - seat]
    private = observation["private"]
    products = entry.PRODUCTS

    def farm_counts(farm):
        crop_counts = Counter()
        weed = 0
        for row in farm["tiles"]:
            for tile in row:
                if isinstance(tile, dict):
                    if tile.get("kind") == TILE_CROP_KIND:
                        crop = str(tile.get("crop", "unknown"))
                        stage = tile.get("stage")
                        crop_counts["%s@%s" % (crop, stage)] += 1
                        crop_counts["crop:" + crop] += 1
                    elif tile.get("kind") == "WEED":
                        weed += 1
        workers = 1 + sum(1 for hand in farm.get("hands", []) if hand)
        return crop_counts, weed, workers

    own_crops, own_weeds, own_workers = farm_counts(own)
    opp_crops, opp_weeds, opp_workers = farm_counts(opponent)
    shed = {item: max(0, int(qty)) for item, qty in private["shed"].items()} if private.get("shed") else {}
    features = {
        "money": float(own["money"]),
        "opponent_money": float(opponent["money"]),
        "workers": own_workers,
        "opponent_workers": opp_workers,
        "weeds": own_weeds,
        "opponent_weeds": opp_weeds,
        "fertiliser_in_shed": int(shed.get("FERTILIZER", 0)),
        "carrying_total": sum(int(qty) for inv in private.get("inventories", []) for qty in inv.values()),
    }
    for item in products:
        features["shed_" + item] = int(shed.get(item, 0))
    for item in products:
        features["price_" + item] = float(observation["market"]["prices"].get(item, 0.0))
    for key in sorted(set(list(own_crops) + list(opp_crops))):
        name = key.replace("@", "_at_").replace(":", "_")
        features.setdefault("own_" + name, 0)
        features.setdefault("opp_" + name, 0)
    for key, count in own_crops.items():
        features["own_" + key.replace("@", "_at_").replace(":", "_")] = count
    for key, count in opp_crops.items():
        features["opp_" + key.replace("@", "_at_").replace(":", "_")] = count
    for shop_index, shop in enumerate(observation["town"]["unlocked_shops"][:2]):
        features["route_shop_%d" % shop_index] = shop
    return features


def prepare_packages():
    """Base is the untouched entry folder; each arm folder replaces only the step-648 constant.
    Fails closed if the shipped block moved."""
    source = open(os.path.join(ROOT, "main.py"), encoding="utf-8").read()
    if source.count(FINAL_BLOCK) != 1:
        raise SystemExit("the step-648 final-plan block is not unique in main.py; re-audit before running")
    tapes = json.loads(open(os.path.join(ROOT, "actions.json"), encoding="utf-8").read())
    shutil.rmtree(ARMS_ROOT, ignore_errors=True)
    folders = {}
    for name, arm_index in [("base", None)] + [(arm, int(arm[4:])) for arm in ARM_NAMES]:
        folder = os.path.join(ARMS_ROOT, name)
        os.makedirs(folder, exist_ok=True)
        patched = source
        if arm_index is not None:
            patched = patched.replace(
                FINAL_BLOCK,
                "        if step == FINAL_PLAN_STEP:\n"
                "            state.plan = FORCED_TAIL_PLAN\n")
            patched = "FORCED_TAIL_PLAN = %d  # frozen by %s arm generation\n%s" % (
                arm_index, CARD, patched)
        with open(os.path.join(folder, "main.py"), "w", encoding="utf-8") as handle:
            handle.write(patched)
        with open(os.path.join(folder, "actions.json"), "w", encoding="utf-8") as handle:
            json.dump(tapes, handle)
        folders[name] = folder
    return folders


def play_one(job):
    """One episode of one tail-arm package against the examiner at one seed and our seat."""
    folder, seed, our_seat, examiner_path = job
    from kaggle_environments import make
    from tools.isolated_file_agent import IsolatedFileAgent

    spec = importlib.util.spec_from_file_location("final_route_entry_%s_%s_%s" % (
        os.getpid(), seed, our_seat), os.path.join(folder, "main.py"))
    entry = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(entry)
    policy = entry.Policy(folder)
    captured = {"features_at_final": None}

    def ours(observation, configuration=None):
        if int(observation["step"]) == entry.FINAL_PLAN_STEP and captured["features_at_final"] is None:
            captured["features_at_final"] = decision_features(observation)
        return policy.act(observation)

    started = time.time()
    note = ""
    cash = 0.0
    statuses = []
    try:
        with IsolatedFileAgent(examiner_path, reload_on_reset=True) as examiner:
            environment = make("kaggriculture", configuration={"seed": int(seed)})
            players = [ours, examiner] if our_seat == 0 else [examiner, ours]
            environment.run(players)
        last = environment.steps[-1]
        observation = last[our_seat].get("observation")
        cash = float(observation["farms"][our_seat]["money"])
        statuses = [str(last[seat].get("status", "unknown")) for seat in (0, 1)]
        if statuses != ["DONE", "DONE"]:
            note = "non-DONE statuses: %s" % statuses
    except Exception as error:      # a crash is a result, not a retry
        cash, note = 0.0, "%s: %s" % (type(error).__name__, error)
    return {"arm": os.path.basename(folder), "seed": int(seed), "seat": int(our_seat),
            "cash": cash, "features_at_final": captured["features_at_final"],
            "statuses": statuses, "seconds": round(time.time() - started, 2),
            "crash": note, "pythonhashseed": os.environ.get("PYTHONHASHSEED")}


def run_grid(arms, seeds, examiner_path, workers, log, jsonl=None):
    """Arm x seed x two-seat grid with the per-episode resumable ledger (card 20 pattern)."""
    jobs = [(os.path.join(ARMS_ROOT, arm), seed, seat, examiner_path)
            for arm in arms for seed in seeds for seat in (0, 1)]
    results = []
    done_keys = set()
    if jsonl and os.path.exists(jsonl):
        with open(jsonl, encoding="utf-8") as handle:
            for line in handle:
                item = json.loads(line)
                results.append(item)
                done_keys.add((item["arm"], item["seed"], item["seat"]))
        log("  resume: %d episodes already on disk" % len(results))
    pending = [job for job in jobs
               if (os.path.basename(job[0]), job[1], job[2]) not in done_keys]
    started = time.time()

    def record(result):
        results.append(result)
        if jsonl:
            with open(jsonl, "a", encoding="utf-8") as handle:
                handle.write(json.dumps(result, ensure_ascii=False) + "\n")
        return result

    if workers <= 1:
        for job in pending:
            record(play_one(job))
            log("  %d/%d episodes, %.0fs" % (len(results), len(jobs), time.time() - started))
        return results
    with ProcessPoolExecutor(max_workers=workers, mp_context=multiprocessing.get_context("spawn")) as pool:
        for result in pool.map(play_one, pending, chunksize=1):
            record(result)
            if len(results) % 50 == 0:
                log("  %d/%d episodes, %.0fs" % (len(results), len(jobs), time.time() - started))
    log("  %d episodes in %.0fs" % (len(results), time.time() - started))
    return results


def cluster_means(results):
    grouped = defaultdict(list)
    seat_cash = {}
    for item in results:
        grouped[(item["arm"], item["seed"])].append(item["cash"])
        seat_cash[(item["arm"], item["seed"], item["seat"])] = item["cash"]
    cash = {key: sum(values) / len(values) for key, values in grouped.items()}
    return cash, seat_cash


def merge_features(results):
    """Per (seed, seat) all arms must report identical features; disagreements are instrument bugs."""
    by_cell = defaultdict(dict)
    for item in results:
        if item["features_at_final"] is not None:
            by_cell[(item["seed"], item["seat"])][item["arm"]] = item["features_at_final"]
    consistent = {}
    disagreements = []
    for cell, per_arm in by_cell.items():
        values = {key: json.dumps(value, sort_keys=True) for key, value in per_arm.items()}
        if len(set(values.values())) != 1:
            disagreements.append({"cell": "%d|%d" % cell, "arms": sorted(values)})
        else:
            consistent[cell] = next(iter(per_arm.values()))
    return consistent, disagreements


def bound(values):
    count = len(values)
    mean = sum(values) / count
    spread = (sum((value - mean) ** 2 for value in values) / (count - 1)) ** 0.5 if count > 1 else 0.0
    se = spread / count ** 0.5
    return {"clusters": count, "mean": round(mean, 1), "cluster_sd": round(spread, 1),
            "standard_error": round(se, 1), "one_sided_95_lower": round(mean - ONE_SIDED_Z * se, 1)}


def oracle_stats(cash, seeds):
    per_seed = []
    winner_counts = Counter()
    for seed in seeds:
        base = cash[(CONTROL_ARM, seed)]
        best_arm = max(ARM_NAMES, key=lambda arm: cash[(arm, seed)])
        gain = cash[(best_arm, seed)] - base
        per_seed.append(gain)
        winner_counts[best_arm if best_arm != CONTROL_ARM else "control"] += 1
    row = bound(per_seed)
    row.update({"oracle_winner_per_cluster": dict(winner_counts),
                "clusters_where_oracle_left_control": sum(
                    count for arm, count in winner_counts.items() if arm != "control")})
    return row


def payload_for_stage(stage, results, seeds, examiner_sha):
    cash, seat_cash = cluster_means(results)
    consistent_features, disagreements = merge_features(results)
    identity = []
    for seed in seeds:
        for seat in (0, 1):
            identity.append(seat_cash[(CONTROL_ARM, seed, seat)] - seat_cash[("base", seed, seat)])
    per_arm = {arm: bound([cash[(arm, seed)] - cash[(CONTROL_ARM, seed)] for seed in seeds])
               for arm in ARM_NAMES if arm != CONTROL_ARM}
    feature_names = sorted(next(iter(consistent_features.values())).keys()) if consistent_features else []
    return {
        "kind": "final_route_counterfactuals", "card": CARD, "prereg": PREREG,
        "stage": stage, "seeds": seeds,
        "tail_arm_groups": tail_arm_groups(),
        "identity": "per (seed, seat): forced tail2 arm minus shipped entry must be exactly 0",
        "examiner": {"path": "tschinkel fixture by default", "sha256": examiner_sha},
        "run_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "episodes": len(results),
        "crash_count": sum(1 for item in results if item["crash"]),
        "crashes": [item for item in results if item["crash"]][:8],
        "identity_exact_zero_per_cell": all(value == 0.0 for value in identity),
        "identity_broken_cells": [value for value in identity if value != 0.0],
        "per_arm_gain_vs_forced_control": per_arm,
        "world_conditional_oracle": oracle_stats(cash, seeds),
        "feature_arm_disagreement_cells": disagreements,
        "feature_names": feature_names,
        "feature_cells_captured": len(consistent_features),
        "cash_by_arm_seed": {"%s|%s" % key: value for key, value in cash.items()},
        "cash_by_arm_seed_seat": {"%s|%s|%s" % key: value for key, value in seat_cash.items()},
        "features_by_seed_seat": {"%d|%d" % key: value for key, value in consistent_features.items()},
    }


def main():
    os.environ["PYTHONHASHSEED"] = "0"
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", choices=("s0", "train", "validate"), required=True)
    parser.add_argument("--examiner", default=os.path.join(
        ROOT, "tests", "fixtures", "submissions", "tschinkel", "main.py"))
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    entry_module = production_entry()
    if entry_module.FINAL_PLAN_STEP != 648:
        raise SystemExit("FINAL_PLAN_STEP moved off 648; re-audit the registered decision point")

    def log(message):
        print(message, flush=True)

    folders = prepare_packages()
    log("packages ready under %s" % ARMS_ROOT)
    examiner_sha = digest(args.examiner)
    os.makedirs(RESULTS, exist_ok=True)

    if args.stage == "s0":
        first = TRAIN_BAND[:4]
        arms = ["base"] + ARM_NAMES
        run_one = run_grid(arms, first, args.examiner, args.workers, log)
        run_two = run_grid(arms, first, args.examiner, args.workers, log)
        key_one = {(item["arm"], item["seed"], item["seat"]): (item["cash"], item["crash"])
                   for item in run_one}
        key_two = {(item["arm"], item["seed"], item["seat"]): (item["cash"], item["crash"])
                   for item in run_two}
        identity_ok = all(key_one[("tail2", s, t)][0] == key_one[("base", s, t)][0]
                          for s in first for t in (0, 1))
        payload = {"kind": "s0_instrument", "card": CARD, "seeds": first, "arms": arms,
                   "tail_arm_groups": tail_arm_groups(),
                   "two_process_probe_identical": key_one == key_two,
                   "identity_tail2_equals_base": identity_ok,
                   "first_run": {"%s|%d|%d" % key: list(value) for key, value in key_one.items()},
                   "second_run": {"%s|%d|%d" % key: list(value) for key, value in key_two.items()},
                   "examiner": {"path": args.examiner, "sha256": examiner_sha},
                   "run_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    else:
        seeds = TRAIN_BAND if args.stage == "train" else VALIDATION_BAND
        arms = ["base"] + ARM_NAMES
        results = run_grid(arms, seeds, args.examiner, args.workers, log,
                           jsonl=os.path.join(RESULTS, "%s_episodes.jsonl" % args.stage))
        payload = payload_for_stage(args.stage, results, seeds, examiner_sha)
    with open(args.out, "w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=1)
    log("wrote %s" % args.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
