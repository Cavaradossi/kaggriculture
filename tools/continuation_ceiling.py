#!/usr/bin/env python3
"""CARD-CONTINUATION-SELECTOR-CEILING-20260920: how much is a hindsight-best choice among the
thirteen shipped continuations worth against the production shop-pair router?

The routing event is the entry point's own step-144 plan choice, so an arm differs from base only
in which tape it replays over steps 144..647 (the entry's 648 final-plan override keeps every arm
on tape 2's suffix). Prefixes are byte-identical through step 143, the engine is deterministic for
a fixed seed with PYTHONHASHSEED=0, and the examiner runs through IsolatedFileAgent per episode.
Arm selection is exact counterfactual enumeration, not exploration, and no model is trained here.

Statistics: a cluster is one seed, the two seats of an episode are averaged inside the cluster and
never counted as two samples. Identity control: for each world the arm the router itself would
pick must equal base to the coin, which simultaneously audits cross-process determinism and
packaging. Offline tooling; never imported by online code.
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

CARD = "CARD-CONTINUATION-SELECTOR-CEILING-20260920"
PREREG = "src/agent/experiments/prereg/continuation_selector_ceiling_20260920.json"
RESULTS = os.path.join(ROOT, "src", "agent", "experiments", "results",
                       "continuation_selector_ceiling_20260920")
ARMS_ROOT = os.path.join(RESULTS, "packages")
ONE_SIDED_Z = 1.6449
TRAIN_BAND = list(range(960000, 960016))
CONFIRM_BAND = list(range(960016, 960048))
SPOT_SEATS = list(range(960016, 960024))
ARM_NAMES = ["plan%d" % index for index in range(13)]

ROUTING_BLOCK = '''        if step == ROUTE_STEP:
            shops = observation["town"]["unlocked_shops"]
            state.plan = SHOP_PLANS.get(tuple(shops[:2]), 0)
'''


def digest(path):
    with open(path, "rb") as handle:
        return hashlib.sha256(handle.read()).hexdigest()


def production_entry():
    spec = importlib.util.spec_from_file_location("production_entry_under_audit",
                                                  os.path.join(ROOT, "main.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def prepare_packages():
    """Base is the untouched entry folder; each arm folder is the same file with the routing
    assignment replaced by a frozen continuation index. Fails closed if the shipped block moved."""
    source = open(os.path.join(ROOT, "main.py"), encoding="utf-8").read()
    if source.count(ROUTING_BLOCK) != 1:
        raise SystemExit("the step-144 routing block is not unique in main.py; re-audit before running")
    tapes = json.loads(open(os.path.join(ROOT, "actions.json"), encoding="utf-8").read())
    folders = {"base": os.path.join(ARMS_ROOT, "base")}
    shutil.rmtree(ARMS_ROOT, ignore_errors=True)
    for name, arm_index in [("base", None)] + [(arm, int(arm[4:])) for arm in ARM_NAMES]:
        folder = os.path.join(ARMS_ROOT, name)
        os.makedirs(folder, exist_ok=True)
        patched = source
        if arm_index is not None:
            patched = patched.replace(
                ROUTING_BLOCK,
                "        if step == ROUTE_STEP:\n"
                "            shops = observation[\"town\"][\"unlocked_shops\"]\n"
                "            state.plan = FORCED_CONTINUATION\n")
            patched = "FORCED_CONTINUATION = %d  # frozen by %s arm generation\n%s" % (
                arm_index, CARD, patched)
        with open(os.path.join(folder, "main.py"), "w", encoding="utf-8") as handle:
            handle.write(patched)
        with open(os.path.join(folder, "actions.json"), "w", encoding="utf-8") as handle:
            json.dump(tapes, handle)
        folders[name] = folder
    return folders


def play_one(job):
    """One episode of one arm package against the examiner at one seed and our seat."""
    folder, seed, our_seat, examiner_path = job
    from kaggle_environments import make
    from tools.isolated_file_agent import IsolatedFileAgent

    spec = importlib.util.spec_from_file_location("ceiling_entry_%s_%s_%s" % (
        os.getpid(), seed, our_seat), os.path.join(folder, "main.py"))
    entry = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(entry)
    policy = entry.Policy(folder)
    captured = {"shops_at_route": None}

    def ours(observation, configuration=None):
        if int(observation["step"]) == entry.ROUTE_STEP and captured["shops_at_route"] is None:
            captured["shops_at_route"] = list(observation["town"]["unlocked_shops"][:2])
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
            "cash": cash, "shops_at_route": captured["shops_at_route"], "statuses": statuses,
            "seconds": round(time.time() - started, 2), "crash": note,
            "pythonhashseed": os.environ.get("PYTHONHASHSEED")}


def run_grid(arms, seeds, examiner_path, workers, log, jsonl=None):
    """Run the arm x seed x two-seat grid, appending each finished episode to jsonl.

    The per-episode file is the resumable ledger: rerunning a killed stage replays only the
    missing episodes, and the engine determinism proven by the identity control makes the
    merged result identical to one uninterrupted run.
    """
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
    """cash[(arm, seed)] = mean over the two seats; seat_cash keeps per-seat detail.

    The shop pair seen at step 144 is captured per seat: the same seed can draw different
    unlocked shops at different seats (the town RNG is coupled to play), so every decision-time
    quantity must key on the seat's own observable pair, never one seat's pair for the cluster.
    """
    grouped = defaultdict(list)
    seat_cash = {}
    seat_pairs = {}
    for item in results:
        grouped[(item["arm"], item["seed"])].append(item["cash"])
        seat_cash[(item["arm"], item["seed"], item["seat"])] = item["cash"]
        seat_pairs[(item["seed"], item["seat"])] = tuple(item["shops_at_route"] or ())
    cash = {key: sum(values) / len(values) for key, values in grouped.items()}
    return cash, seat_cash, seat_pairs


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
        base = cash[("base", seed)]
        best_arm = max(ARM_NAMES, key=lambda arm: cash[(arm, seed)])
        gain = cash[(best_arm, seed)] - base
        per_seed.append(gain)
        winner_counts[best_arm if gain > 0 else "base"] += 1
    not_base = sum(count for arm, count in winner_counts.items() if arm != "base")
    row = bound(per_seed)
    row.update({"oracle_winner_per_cluster": dict(winner_counts),
                "clusters_where_oracle_left_base": not_base,
                "share_left_base": round(not_base / len(seeds), 3)})
    return row


def pair_key(pair):
    return ",".join(pair) if pair else "no-pair-seen"


def fit_pair_selector(seat_cash, seat_pairs, seeds, router_choice_for):
    """Fit per ordered shop pair the best-mean-gain arm, keying every (seed, seat) cell by that
    seat's own observable pair, which is what an online selector sees at its decision point."""
    gains_by_pair = defaultdict(lambda: defaultdict(list))
    for seed in seeds:
        for seat in (0, 1):
            pair = seat_pairs.get((seed, seat), ())
            router_arm = router_choice_for(pair)
            for arm in ARM_NAMES:
                gains_by_pair[pair][arm].append(
                    seat_cash[(arm, seed, seat)] - seat_cash[("base", seed, seat)])
    table = {}
    for pair, arm_values in gains_by_pair.items():
        means = {arm: sum(values) / len(values) for arm, values in arm_values.items()}
        best_arm = max(means, key=means.get)
        if means[best_arm] <= 0:
            best_arm = router_choice_for(pair)
        table[pair_key(pair)] = {"arm": best_arm, "cells": sum(len(v) for v in arm_values.values()) // len(arm_values)}
    return table


def pair_selector_gain(seat_cash, seat_pairs, seeds, table):
    values = []
    for seed in seeds:
        per_seat = []
        for seat in (0, 1):
            chosen = table.get(pair_key(seat_pairs.get((seed, seat), ())), {}).get("arm", "base")
            per_seat.append(seat_cash[(chosen, seed, seat)] - seat_cash[("base", seed, seat)])
        values.append(sum(per_seat) / len(per_seat))
    return values


def identity_rows(seat_cash, seat_pairs, seeds, router_choice_for):
    """Per (seed, seat): the arm that seat's own pair routes to must replay base to the coin."""
    rows = []
    for seed in seeds:
        for seat in (0, 1):
            pair = seat_pairs.get((seed, seat), ())
            router_arm = router_choice_for(pair)
            rows.append({"seed": seed, "seat": seat, "pair": list(pair), "router_arm": router_arm,
                         "difference": seat_cash[(router_arm, seed, seat)] - seat_cash[("base", seed, seat)]})
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", choices=("s0", "train", "confirm", "spot"), required=True)
    parser.add_argument("--examiner", default=os.path.join(
        ROOT, "tests", "fixtures", "submissions", "tschinkel", "main.py"))
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    os.environ["PYTHONHASHSEED"] = "0"
    entry_module = production_entry()

    def log(message):
        print(message, flush=True)

    folders = prepare_packages()
    log("packages ready under %s" % ARMS_ROOT)
    examiner_sha = digest(args.examiner)

    if args.stage == "s0":
        first = TRAIN_BAND[:4]
        run_one = run_grid(["base"], first, args.examiner, args.workers, log)
        run_two = run_grid(["base"], first, args.examiner, args.workers, log)
        table_one = {(item["seed"], item["seat"]): item["cash"] for item in run_one}
        table_two = {(item["seed"], item["seat"]): item["cash"] for item in run_two}
        identical = table_one == table_two
        payload = {"kind": "determinism_probe", "card": CARD, "seeds": first,
                   "pass": identical,
                   "first_run": {"%d|%d" % key: value for key, value in table_one.items()},
                   "second_run": {"%d|%d" % key: value for key, value in table_two.items()},
                   "run_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    else:
        if args.stage == "train":
            seeds, arms = TRAIN_BAND, ["base"] + ARM_NAMES
        elif args.stage == "confirm":
            seeds, arms = CONFIRM_BAND, ["base"] + ARM_NAMES
        else:
            top_path = os.path.join(RESULTS, "train_oracle_winners.json")
            with open(top_path, encoding="utf-8") as handle:
                arms_spot = json.load(handle)["top_three_non_base"]
            seeds, arms = SPOT_SEATS, ["base"] + arms_spot
            log("spot examiner %s arms %s" % (args.examiner, arms))
        results = run_grid(arms, seeds, args.examiner, args.workers, log,
                           jsonl=os.path.join(RESULTS, "%s_episodes.jsonl" % args.stage))
        cash, seat_cash, seat_pairs = cluster_means(results)
        def router_choice_for(pair):
            return "plan%d" % (entry_module.SHOP_PLANS.get(tuple(pair), 0) if pair else 0)
        identity = identity_rows(seat_cash, seat_pairs, seeds, router_choice_for)
        identity_exact = all(row["difference"] == 0 for row in identity)
        per_arm = {arm: bound([cash[(arm, seed)] - cash[("base", seed)] for seed in seeds])
                   for arm in ARM_NAMES}
        oracle = oracle_stats(cash, seeds)
        payload = {"kind": "continuation_ceiling_grid", "card": CARD, "prereg": PREREG,
                   "stage": args.stage, "seeds": seeds,
                   "identity": "per (seed, seat): arm chosen by that seat's own shop pair equals base",
                   "examiner": {"path": args.examiner, "sha256": examiner_sha},
                   "run_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                   "crash_count": sum(1 for item in results if item["crash"]),
                   "crashes": [item for item in results if item["crash"]][:8],
                   "identity_control_exact_zero": identity_exact,
                   "identity_broken_rows": [row for row in identity if row["difference"] != 0],
                   "per_arm_gain_vs_base": per_arm, "world_conditional_oracle": oracle,
                   "cash_by_arm_seed": {"%s|%s" % key: value for key, value in cash.items()},
                   "cash_by_arm_seed_seat": {"%s|%s|%s" % key: value for key, value in seat_cash.items()},
                   "pair_by_seed_seat": {"%s|%s" % key: list(value) for key, value in seat_pairs.items()}}
        if args.stage in ("train", "confirm"):
            winners = sorted(oracle["oracle_winner_per_cluster"].items(),
                             key=lambda item: -item[1])
            if args.stage == "train":
                with open(os.path.join(RESULTS, "train_oracle_winners.json"), "w",
                          encoding="utf-8") as handle:
                    json.dump({"stage": args.stage, "top_three_non_base":
                               [arm for arm, _count in winners if arm != "base"][:3],
                               "winners": dict(winners)}, handle, indent=1)
                table = fit_pair_selector(seat_cash, seat_pairs, seeds, router_choice_for)
                payload["pair_selector_fitted_on_train"] = table
            else:
                with open(os.path.join(RESULTS, "train_grid.json"), encoding="utf-8") as handle:
                    train = json.load(handle)
                fitted = train["pair_selector_fitted_on_train"]
                gains = pair_selector_gain(seat_cash, seat_pairs, seeds, fitted)
                payload["pair_selector_train_to_confirm"] = bound(gains)
                payload["pair_selector_gain_per_cluster"] = [round(value, 1) for value in gains]
    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=1)
    log("wrote %s" % args.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
