#!/usr/bin/env python3
"""CARD-SEASON-PLAN-GENERATION-20260920: paired deterministic rollout of recorded season plans.

Reuses the mechanics of tools/tape_variant_rollout.py unchanged (fresh in-process Policy per episode,
examiner through IsolatedFileAgent with reload_on_reset, PYTHONHASHSEED pinned before workers start,
cluster = seed with one-sided normal bound at 1.6449). This driver only adds what the prior card's
harness fixed in place: the registered 500000-band seed list, a swapped-seat pass so each cluster
carries both seats of the season as one sample, and the splice of a recorded 719-step tape into the
plan 0 entry of an actions.json copy.

Offline tooling. Never imported by online code.
"""
from __future__ import annotations

import argparse
import json
import multiprocessing
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from tools.tape_variant_rollout import (ONE_SIDED_Z, clusters_needed, digest,
                                        paired_stats, play_one)

CARD = "CARD-SEASON-PLAN-GENERATION-20260920"
PREREG = "src/agent/experiments/prereg/season_plan_generation_20260920.json"
RESULTS = os.path.join(ROOT, "src", "agent", "experiments", "results", "season_plan_generation_20260920")
SHELF_ROWS = {"tschinkel-router": ("tests/fixtures/submissions/tschinkel/main.py", "e83be8fa"),
              "king-buy30-sell25": ("tests/fixtures/opponents/king-buy30-sell25/main.py", "708a5f03")}


def registered_examiner_check(path):
    """Fail closed unless the examiner is exactly one of the two shelf rows this card registered."""
    normalized = os.path.relpath(os.path.abspath(path), ROOT).replace(os.sep, "/")
    sha = digest(path)
    for name, (registered_path, sha_prefix) in SHELF_ROWS.items():
        if normalized == registered_path:
            if not sha.startswith(sha_prefix):
                raise SystemExit("examiner %s hash %s differs from shelf row %s"
                                 % (normalized, sha[:12], name))
            return name
    raise SystemExit("examiner %s is not a row registered on this card" % normalized)


def play_one_swapped(job):
    """Mirror of tape_variant_rollout.play_one with the two agents exchanged and our cash read seat 1."""
    folder, seed, examiner_path = job
    from kaggle_environments import make
    from tools.isolated_file_agent import IsolatedFileAgent

    import importlib.util
    spec = importlib.util.spec_from_file_location("package_entry_%s_%s" % (os.getpid(), seed),
                                                  os.path.join(folder, "main.py"))
    entry = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(entry)
    policy = entry.Policy(folder)

    def ours(observation, configuration=None):
        return policy.act(observation)

    started = time.time()
    note = ""
    try:
        with IsolatedFileAgent(examiner_path, reload_on_reset=True) as examiner:
            environment = make("kaggriculture", configuration={"seed": int(seed)})
            environment.run([examiner, ours])
        last = environment.steps[-1][1]
        observation = last.get("observation") if isinstance(last, dict) else last.observation
        cash = float(observation["farms"][1]["money"])
    except Exception as error:      # a crash is a result, not a retry
        cash, note = 0.0, "%s: %s" % (type(error).__name__, error)
    return {"folder": folder, "seed": int(seed), "cash": cash, "seat": 1,
            "seconds": round(time.time() - started, 2), "crash": note,
            "pythonhashseed": os.environ.get("PYTHONHASHSEED"), "pid": os.getpid()}


def splice_packages(candidate_tapes: dict[str, str], package_root: str):
    """One runnable folder per arm: root main.py plus actions.json with the plan 0 entry replaced.

    The base arm splices the shipped plan 0 into itself, which keeps every arm on one build path and
    makes the identity control exact by construction.
    """
    import shutil

    base_tapes = json.loads(open(os.path.join(ROOT, "actions.json"), encoding="utf-8").read())
    folders = {}
    os.makedirs(package_root, exist_ok=True)
    for arm, tape_path in candidate_tapes.items():
        tapes = json.loads(json.dumps(base_tapes))
        if tape_path is not None:
            tape = json.loads(open(tape_path, encoding="utf-8").read())
            if len(tape) != 719:
                raise SystemExit("candidate tape %s has %d steps, expected 719" % (tape_path, len(tape)))
            tapes[0] = tape
        folder = os.path.join(package_root, arm)
        os.makedirs(folder, exist_ok=True)
        shutil.copyfile(os.path.join(ROOT, "main.py"), os.path.join(folder, "main.py"))
        with open(os.path.join(folder, "actions.json"), "w", encoding="utf-8") as handle:
            json.dump(tapes, handle)
        folders[arm] = folder
    return folders


def dedupe_by_payload(tapes: dict, wanted: list):
    """Arms whose tape bytes match a previous arm share one package; duplicates are reported.

    Two template halves that compile to the same 719 steps are one candidate, not two: playing the
    duplicate only spends the cluster budget and re-tests the identical payload.
    """
    representatives, duplicates = [], {}
    seen = {}
    for arm in wanted:
        digest_value = digest(tapes[arm])
        if digest_value in seen:
            duplicates[arm] = seen[digest_value]
            continue
        seen[digest_value] = arm
        representatives.append(arm)
    return representatives, duplicates


def run_pair(folders, arms, seeds, examiner_path, workers, swapped, log):
    runner = play_one_swapped if swapped else play_one
    jobs = [(folders[arm], seed, examiner_path) for arm in ["base"] + arms for seed in seeds]
    results = []
    started = time.time()
    if workers <= 1:
        for job in jobs:
            results.append(runner(job))
            log("  %d/%d episodes, %.0fs" % (len(results), len(jobs), time.time() - started))
        return results
    with ProcessPoolExecutor(max_workers=workers, mp_context=multiprocessing.get_context("spawn")) as pool:
        for result in pool.map(runner, jobs, chunksize=1):
            results.append(result)
            if len(results) % 25 == 0:
                log("  %d/%d episodes, %.0fs" % (len(results), len(jobs), time.time() - started))
    log("  %d episodes in %.0fs" % (len(results), time.time() - started))
    return results


def merge_seats(primary, swapped):
    """Cluster value per arm and seed: mean of the two seats' cash; one seed stays one cluster."""
    tables = [primary, swapped] if swapped else [primary]
    keyed = [{(item["folder"], item["seed"]): item["cash"] for item in table} for table in tables]
    folders = {folder for (folder, _) in keyed[0]}
    merged = []
    for folder in folders:
        for seed in sorted(seed for (fld, seed) in keyed[0] if fld == folder):
            values = [table[(folder, seed)] for table in keyed if (folder, seed) in table]
            merged.append({"folder": folder, "seed": seed,
                           "cash": sum(values) / len(values) if values else 0.0,
                           "crash": "", "seats_seen": len(values)})
    return merged


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results-dir", default=RESULTS,
                        help="card results directory; packages are written under it")
    parser.add_argument("--band-base", type=int, default=500000,
                        help="first registered screen seed; confirm band starts at base+16")
    parser.add_argument("--card", default=CARD)
    parser.add_argument("--prereg", default=PREREG)
    parser.add_argument("--tapes-dir", default=None,
                        help="directory of <arm>.json recorded 719-step tapes; base needs no file")
    parser.add_argument("--arms", default="", help="comma separated arm ids, empty means every tape file")
    parser.add_argument("--band", choices=("screen", "confirm"), default="screen")
    parser.add_argument("--examiner", required=True)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--no-swap", action="store_true",
                        help="seat-0 episodes only (determinism probes and identity controls)")
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    os.environ["PYTHONHASHSEED"] = "0"

    def log(message):
        print(message, flush=True)

    screen_band = list(range(args.band_base, args.band_base + 16))
    confirm_band = list(range(args.band_base + 16, args.band_base + 48))
    seeds = screen_band if args.band == "screen" else confirm_band
    if args.limit:
        seeds = seeds[:args.limit]
    examiner_row = registered_examiner_check(args.examiner)
    examiner_sha = digest(args.examiner)

    tapes_dir = args.tapes_dir or os.path.join(args.results_dir, "tapes")
    tapes = {}
    if os.path.isdir(tapes_dir):
        for name in sorted(os.listdir(tapes_dir)):
            if name.endswith(".json"):
                tapes[name[:-5]] = os.path.join(tapes_dir, name)
    wanted = ([item.strip() for item in args.arms.split(",") if item.strip()] or list(tapes))
    missing = [arm for arm in wanted if arm not in tapes]
    if missing:
        raise SystemExit("no recorded tape for arms: %s" % missing)
    wanted, duplicate_arms = dedupe_by_payload(tapes, wanted)
    candidate_tapes = {"base": None}
    candidate_tapes.update({arm: tapes[arm] for arm in wanted})
    package_root = os.path.join(args.results_dir, "packages", args.band)
    folders = splice_packages(candidate_tapes, package_root)
    log("spliced %d arm packages (%d duplicate payloads held out), %d clusters, examiner %s sha %s"
        % (len(folders), len(duplicate_arms), len(seeds), args.examiner, examiner_sha[:12]))

    primary = run_pair(folders, wanted, seeds, args.examiner, args.workers, swapped=False, log=log)
    swapped_results = [] if args.no_swap else run_pair(folders, wanted, seeds, args.examiner,
                                                       args.workers, swapped=True, log=log)
    combined = merge_seats(primary, swapped_results)

    folders_for_stats = dict(folders)
    table = {}
    for arm in wanted:
        table[arm] = paired_stats_from(combined, folders_for_stats, arm, seeds)
    crashes = [item for item in primary + swapped_results if item["crash"]]
    spread = max((row.get("cluster_standard_deviation", 0) for row in table.values()), default=0)
    payload = {
        "schema_version": 1, "kind": "paired_rollout_season_plan", "card": args.card, "prereg": args.prereg,
        "run_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "band": args.band, "band_base": args.band_base, "seeds": seeds,
        "seats": "one cluster per seed, cluster cash is the mean of seat-0 and swapped-seat episodes",
        "examiner": {"row": examiner_row, "path": args.examiner, "sha256": examiner_sha},
        "base_package_actions_sha256": digest(os.path.join(folders["base"], "actions.json")),
        "statistics": "cluster is one seed; two seats of one season enter one cluster as a mean, not "
                      "as two samples; one-sided bound at quantile %.4f" % ONE_SIDED_Z,
        "crash_count": len(crashes), "crashes": crashes[:5],
        "pythonhashseed_observed_in_workers": sorted({item["pythonhashseed"] for item in primary}),
        "reference": {"largest_cluster_standard_deviation": spread,
                      "clusters_needed_to_resolve_1000_cash_at_that_spread": clusters_needed(1000, spread)},
        "per_arm": table,
        "duplicate_payloads_held_out": duplicate_arms,
    }
    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=1)
    for arm, row in sorted(table.items(), key=lambda item: -item[1].get("mean_paired_cash_difference", -1e18)):
        log("%-36s clusters %2d  mean %+9.1f  se %7.1f  lower %+9.1f  +/0/- %d/%d/%d"
            % (arm, row.get("clusters", 0), row.get("mean_paired_cash_difference", 0),
               row.get("standard_error", 0), row.get("one_sided_95_lower_bound", 0),
               row.get("positive_on_clusters", 0), row.get("exactly_zero_on_clusters", 0),
               row.get("negative_on_clusters", 0)))
    log("wrote %s (crashes %d)" % (args.out, len(crashes)))
    return 0


def paired_stats_from(combined, folders, identifier, seeds):
    """Same arithmetic as tape_variant_rollout.paired_stats over the merged cluster table."""
    base = {item["seed"]: item["cash"] for item in combined if item["folder"] == folders["base"]}
    ours = {item["seed"]: item["cash"] for item in combined if item["folder"] == folders[identifier]}
    differences = [ours[seed] - base[seed] for seed in seeds if seed in ours and seed in base]
    count = len(differences)
    if count == 0:
        return {"clusters": 0}
    mean = sum(differences) / count
    if count > 1:
        spread = (sum((value - mean) ** 2 for value in differences) / (count - 1)) ** 0.5
        standard_error = spread / count ** 0.5
    else:
        spread = standard_error = 0.0
    return {"clusters": count, "mean_paired_cash_difference": round(mean, 1),
            "cluster_standard_deviation": round(spread, 1),
            "standard_error": round(standard_error, 1),
            "one_sided_95_lower_bound": round(mean - ONE_SIDED_Z * standard_error, 1),
            "positive_on_clusters": sum(1 for value in differences if value > 0),
            "exactly_zero_on_clusters": sum(1 for value in differences if value == 0),
            "negative_on_clusters": sum(1 for value in differences if value < 0),
            "differences": [round(value, 1) for value in differences]}


if __name__ == "__main__":
    sys.exit(main())
