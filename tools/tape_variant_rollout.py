#!/usr/bin/env python3
"""CARD-TAPE-VARIANT-ROLLOUT-SEARCH-20260919: paired full-season rollouts of base versus variant.

The engine is deterministic for a fixed seed, configuration and interpreter hash seed, so a variant and
the base played against the same examiner on the same seed differ by exactly the edit. That makes the
paired difference the quantity of interest and cheap to obtain: about two and a half seconds an episode
when our own policy runs in-process, which is what lets this card screen two dozen edits at a resolution
earlier knob experiments did not have.

Our side runs from a Policy built over the variant's own actions.json in a fresh object per episode, so
no state crosses episodes. The examiner runs through IsolatedFileAgent so its module-level state cannot
leak between episodes either, which is the recorded hazard for in-process agent loading.

Offline tooling. Never imported by online code.
"""
from __future__ import annotations

import argparse
import hashlib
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

CARD = "CARD-TAPE-VARIANT-ROLLOUT-SEARCH-20260919"
PREREG = "src/agent/experiments/prereg/tape_variant_rollout_search_20260919.json"
VARIANT_ROOT = os.path.join(ROOT, "src", "agent", "experiments", "results",
                            "tape_variant_rollout_search_20260919", "variants")
SCREEN_BAND = list(range(34000, 34016))
CONFIRM_BAND = list(range(900000, 900032))
ONE_SIDED_Z = 1.6449            # 95 percent one-sided normal quantile, stated rather than hidden
IDENTITY_CONTROLS_ARE_EXACT = True


def digest(path):
    with open(path, "rb") as handle:
        return hashlib.sha256(handle.read()).hexdigest()


def package_folder(variant_id):
    """A folder the shipped entry point can run from: main.py plus this variant's actions.json."""
    return os.path.join(VARIANT_ROOT, variant_id, "package")


def prepare_packages(variant_list_path):
    """Materialise a package folder for the base and for every variant in the registered list."""
    import shutil

    record = json.load(open(variant_list_path, encoding="utf-8"))
    from tools import tape_variant_enumerator as enumerator
    base_tapes = json.loads(open(os.path.join(ROOT, "actions.json"), encoding="utf-8").read())
    folders = {"base": None}
    os.makedirs(VARIANT_ROOT, exist_ok=True)
    base_folder = package_folder("base")
    os.makedirs(base_folder, exist_ok=True)
    shutil.copyfile(os.path.join(ROOT, "main.py"), os.path.join(base_folder, "main.py"))
    with open(os.path.join(base_folder, "actions.json"), "w", encoding="utf-8") as handle:
        json.dump(base_tapes, handle)
    folders["base"] = base_folder
    prepared = 0
    for item in record["variants"]:
        identifier = item["identifier"]
        if item["shape_failures"]:
            continue
        for name, description, edit in enumerator.variants():
            if name != identifier:
                continue
            tapes, _report = enumerator.build(base_tapes, identifier, edit)
            folder = package_folder(identifier)
            os.makedirs(folder, exist_ok=True)
            shutil.copyfile(os.path.join(ROOT, "main.py"), os.path.join(folder, "main.py"))
            with open(os.path.join(folder, "actions.json"), "w", encoding="utf-8") as handle:
                json.dump(tapes, handle)
            folders[identifier] = folder
            prepared += 1
    return folders, prepared


def play_one(job):
    """One episode: our package against the examiner at this seed. Runs in a pool worker."""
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
            environment.run([ours, examiner])
        last = environment.steps[-1][0]
        observation = last.get("observation") if isinstance(last, dict) else last.observation
        cash = float(observation["farms"][0]["money"])
    except Exception as error:      # a crash is a result, not a retry
        cash, note = 0.0, "%s: %s" % (type(error).__name__, error)
    return {"folder": folder, "seed": int(seed), "cash": cash, "seconds": round(time.time() - started, 2),
            "crash": note, "pythonhashseed": os.environ.get("PYTHONHASHSEED"), "pid": os.getpid()}


def pair_runs(folders, variants, seeds, examiner_path, workers, log):
    jobs = []
    for identifier in ["base"] + list(variants):
        for seed in seeds:
            jobs.append((folders[identifier], seed, examiner_path))
    results = []
    started = time.time()
    if workers <= 1:
        for job in jobs:
            results.append(play_one(job))
            log("  %d/%d episodes, %.0fs" % (len(results), len(jobs), time.time() - started))
        return results
    with ProcessPoolExecutor(max_workers=workers, mp_context=multiprocessing.get_context("spawn")) as pool:
        for result in pool.map(play_one, jobs, chunksize=1):
            results.append(result)
            if len(results) % 25 == 0:
                log("  %d/%d episodes, %.0fs" % (len(results), len(jobs), time.time() - started))
    log("  %d episodes in %.0fs" % (len(results), time.time() - started))
    return results


def by_cluster(results):
    table = {}
    for item in results:
        table[(item["folder"], item["seed"])] = item
    return table


def paired_stats(folders, identifier, seeds, results):
    """Per-cluster differences, then their mean, standard error and one-sided lower bound."""
    base = {item["seed"]: item["cash"] for item in results if item["folder"] == folders["base"]}
    ours = {item["seed"]: item["cash"] for item in results if item["folder"] == folders[identifier]}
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
            "negative_on_clusters": sum(1 for value in differences if value < 0),
            "exactly_zero_on_clusters": sum(1 for value in differences if value == 0),
            "differences": [round(value, 1) for value in differences]}


def clusters_needed(target, spread, z=ONE_SIDED_Z):
    """Clusters needed for the one-sided lower bound to clear a target effect at this spread."""
    if spread <= 0:
        return 1
    return int((z * spread / target) ** 2) + 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--variant-list", default=os.path.join(
        ROOT, "src", "agent", "experiments", "results", "tape_variant_rollout_search_20260919",
        "variant_list.json"))
    parser.add_argument("--only", default="", help="comma separated identifiers, empty means all")
    parser.add_argument("--band", choices=("screen", "confirm"), default="screen")
    parser.add_argument("--examiner", default=os.path.join(
        ROOT, "tests", "fixtures", "opponents", "king-buy30-sell25", "main.py"))
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--limit", type=int, default=0,
                        help="use only the first N clusters, for the smoke run and the determinism probe")
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    def log(message):
        print(message, flush=True)

    seeds = SCREEN_BAND if args.band == "screen" else CONFIRM_BAND
    if args.limit:
        seeds = seeds[:args.limit]
    folders, prepared = prepare_packages(args.variant_list)
    record = json.load(open(args.variant_list, encoding="utf-8"))
    identifiers = ([item.strip() for item in args.only.split(",") if item.strip()]
                   or [item["identifier"] for item in record["variants"]])
    log("prepared %d variant packages, %d clusters, examiner %s sha %s"
        % (prepared, len(seeds), args.examiner, digest(args.examiner)[:12]))
    results = pair_runs(folders, identifiers, seeds, args.examiner, args.workers, log)
    table = {identifier: paired_stats(folders, identifier, seeds, results) for identifier in identifiers}
    crashes = [item for item in results if item["crash"]]
    spread = max((row.get("cluster_standard_deviation", 0) for row in table.values()), default=0)
    payload = {
        "schema_version": 1, "kind": "paired_rollout", "card": CARD, "prereg": PREREG,
        "run_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "band": args.band, "seeds": seeds,
        "seeds_reused_from_earlier_cards": args.band == "screen",
        "examiner": {"path": args.examiner, "sha256": digest(args.examiner)},
        "base_package_actions_sha256": digest(os.path.join(folders["base"], "actions.json")),
        "our_side": "in-process Policy rebuilt per episode, no state crosses episodes",
        "examiner_side": "IsolatedFileAgent per episode, no module-level state crosses episodes",
        "statistics": "cluster is one seed; two seats of one episode are not two samples; "
                      "one-sided bound uses the normal quantile %.4f" % ONE_SIDED_Z,
        "crash_count": len(crashes), "crashes": crashes[:5],
        "pythonhashseed_observed_in_workers": sorted({item["pythonhashseed"] for item in results}),
        "reference": {"largest_cluster_standard_deviation": spread,
                      "clusters_needed_to_resolve_1000_cash_at_that_spread": clusters_needed(1000, spread)},
        "per_variant": table,
    }
    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=1)
    for identifier, row in sorted(table.items(),
                                  key=lambda item: -item[1].get("mean_paired_cash_difference", -1e18)):
        log("%-36s clusters %2d  mean %+9.1f  se %7.1f  lower %+9.1f  +/0/- %d/%d/%d"
            % (identifier, row.get("clusters", 0), row.get("mean_paired_cash_difference", 0),
               row.get("standard_error", 0), row.get("one_sided_95_lower_bound", 0),
               row.get("positive_on_clusters", 0), row.get("exactly_zero_on_clusters", 0),
               row.get("negative_on_clusters", 0)))
    log("wrote %s (crashes %d)" % (args.out, len(crashes)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
