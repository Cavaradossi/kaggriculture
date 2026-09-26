"""Gate 2 of CARD-LARGE-LABEL-TAPE-VALUE-MODEL-20260926: does the selector earn +2,000 a cluster.

One measurement, on a band no other card has touched: 64 fresh seed clusters, both seats, two arms
(the selector overlay and the parent entry it was built from), 256 real seasons. The pass condition
is the one-sided 95 percent lower bound of the paired cluster difference reaching +2,000 cash, which
is the funding bar every card in this lane has been asked to clear.

The margin guard is read back out of stage 1 rather than retyped, so the object that is measured is
the object that passed the signal gate. The run is resumable per cell, so an interrupted grid replays
only what is missing.

The registered metric list also asks for "share of oracle headroom collected on the same band".
That denominator does not exist here: the hindsight oracle needs all fourteen arms on this band,
1,664 further seasons, which the registered budget does not contain. This tool therefore reports the
label band's ceiling as the reference and labels it as such instead of quietly reusing a number.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import statistics
import sys
import time
from collections import OrderedDict
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools import tape_value_overlay as overlay                                   # noqa: E402
from tools.tape_value_label_capture import cluster_table, pending_jobs, read_ledger  # noqa: E402

CARD = overlay.CARD
RESULTS = overlay.RESULTS
STAGE2_BAND = overlay.STAGE2_BAND      # declared once, in tools/tape_value_overlay.py
ARMS = ("selector", "base")
ONE_SIDED_Z = 1.6449
BAR = 2000.0


def plan_jobs(seeds, both_seats=True) -> list:
    seats = (0, 1) if both_seats else (0,)
    return [{"arm": arm, "seed": seed, "seat": seat} for seed in seeds for arm in ARMS for seat in seats]


def _play(job) -> dict:
    os.environ["PYTHONHASHSEED"] = "0"
    return overlay.run_cell(Path(job["folder"]), int(job["seed"]), int(job["seat"]),
                            job["arm"], probe=True)


def build_selector(model_path: Path, stage1_path: Path, out: Path) -> dict:
    """Write the candidate folder from the fitted model at the margin stage 1 gated on."""
    model = json.loads(Path(model_path).read_text(encoding="utf-8"))
    gate = json.loads(Path(stage1_path).read_text(encoding="utf-8"))
    try:
        margin = float(gate["hyper_parameters"]["margin"])
    except KeyError as missing:
        raise SystemExit("fail closed: stage1.json carries no %s, so the deployed margin is unknown"
                         % missing)
    manifest = overlay.build_package(Path(out) / "packages" / "selector", model, margin,
                                             "selector")
    manifest["margin_source"] = "stage1.json hyper_parameters"
    return manifest


def run(seeds, workers: int, out: Path, log=print) -> list:
    folders = {"selector": out / "packages" / "selector", "base": ROOT}
    if not (folders["selector"] / "main.py").exists():
        raise SystemExit("fail closed: build the selector package before spending seasons on it")
    jobs = plan_jobs(seeds)
    ledger = out / "stage2.jsonl"
    todo = pending_jobs(jobs, ledger)
    log("cells planned %d, already in the ledger %d, to run %d at %d workers"
        % (len(jobs), len(jobs) - len(todo), len(todo), workers))
    handle = ledger.open("a", encoding="utf-8")
    started = time.time()
    try:
        if workers <= 1:
            for job in todo:
                handle.write(json.dumps(_play(job)) + "\n")
                handle.flush()
        else:
            with ProcessPoolExecutor(max_workers=workers) as pool:
                for row in pool.map(_play, todo, chunksize=1):
                    handle.write(json.dumps(row) + "\n")
                    handle.flush()
    finally:
        handle.close()
    log("%d cells in %.1f s" % (len(todo), time.time() - started))
    return list(read_ledger(ledger).values())


def paired_read(rows: dict) -> dict:
    """Per-cluster candidate minus control, with the interval the gate is read against."""
    table = cluster_table(rows)                       # refuses crashes, non-DONE, and missing seats
    seeds = sorted(seed for seed, cluster in table.items() if set(cluster) >= set(ARMS))
    if not seeds:
        raise SystemExit("fail closed: no cluster carries both arms")
    partial = [seed for seed, cluster in table.items() if set(cluster) != set(ARMS)]
    if partial:
        raise SystemExit("fail closed: clusters missing an arm: %s" % partial[:4])
    values = [table[seed]["selector"] - table[seed]["base"] for seed in seeds]
    mean = sum(values) / len(values)
    sd = statistics.stdev(values) if len(values) > 1 else 0.0
    se = sd / math.sqrt(len(values))
    fired = [row for row in rows.values() if row["arm"] == "selector"
             and row.get("applied_plan") != row.get("parent_plan")]
    silent = [row for row in rows.values() if row["arm"] == "selector"
              and row.get("applied_plan") == row.get("parent_plan")]
    return {"clusters": len(values),
            "mean_gain_per_cluster": round(mean, 1),
            "median_gain": round(statistics.median(values), 1),
            "cluster_sd": round(sd, 1),
            "standard_error": round(se, 1),
            "one_sided_95_lower_bound": round(mean - ONE_SIDED_Z * se, 1),
            "positive_clusters": sum(1 for value in values if value > 0),
            "positive_share": round(sum(1 for value in values if value > 0) / len(values), 3),
            "cluster_values": {str(seed): round(value, 1) for seed, value in zip(seeds, values)},
            "cells_where_the_table_changed_the_plan": len(fired),
            "trigger_rate": round(len(fired) / max(1, len(fired) + len(silent)), 3),
            "selector_cash_mean": round(sum(table[s]["selector"] for s in seeds) / len(seeds), 1),
            "base_cash_mean": round(sum(table[s]["base"] for s in seeds) / len(seeds), 1)}


def analyse(out: Path, stage1_path: Path, log=print) -> dict:
    rows = read_ledger(out / "stage2.jsonl")
    read = paired_read(rows)
    stage1 = json.loads(Path(stage1_path).read_text(encoding="utf-8"))
    ceiling = float(stage1["hindsight_ceiling_on_held"]["mean_gain"])
    passes = read["one_sided_95_lower_bound"] >= BAR
    report = OrderedDict([
        ("kind", "tape_value_stage2"), ("card", CARD),
        ("band", {"stage2_fresh_band": "%d-%d" % (STAGE2_BAND[0], STAGE2_BAND[-1]),
                  "clusters_expected": len(STAGE2_BAND),
                  "episodes_in_ledger": len(rows),
                  "examiner": str(overlay.EXAMINER)}),
        ("gate", {"bar_cash_per_cluster": BAR, "rule": "one-sided 95 percent lower bound at or above bar",
                  "pass": bool(passes),
                  "distance_from_bar": round(read["one_sided_95_lower_bound"] - BAR, 1)}),
        ("paired_read", read),
        ("oracle_reference", {"label_band_hindsight_ceiling_per_cluster": ceiling,
                              "share_of_that_ceiling": (round(read["mean_gain_per_cluster"] / ceiling, 3)
                                                        if ceiling else None),
                              "why_not_same_band": "the same-band ceiling needs all fourteen arms on "
                                                   "these 64 clusters, 1,664 more seasons than this "
                                                   "card budgeted; the label band ceiling is the "
                                                   "nearest honest denominator and is named as such"}),
        ("signal_gate_carried_forward", {"stage1_mean_gain": stage1["primary_step_143"]["mean_gain"],
                                         "stage1_positive_share":
                                             stage1["primary_step_143"]["positive_share"]}),
        ("health", {"crashes": sorted(row["crash"] for row in rows.values() if row.get("crash")),
                    "non_done": sorted({str(status) for row in rows.values()
                                        for status in (row.get("statuses") or [])
                                        if str(status) != "DONE"}),
                    "feature_parity": sorted({row.get("feature_parity", "absent")
                                              for row in rows.values()}),
                    "median_seconds_per_episode": round(statistics.median(
                        [row["seconds"] for row in rows.values()]), 2),
                    "peak_rss_bytes_reported": sum(1 for row in rows.values()
                                                   if row.get("worker_peak_rss"))}),
        ("decision", "PASS_TO_GATE_3" if passes else
         "DECIDED_TAPE_SELECTION_HEADROOM_NOT_COLLECTABLE_BY_A_MODEL_ON_PUBLIC_STATE"),
        ("run_at_utc", datetime.now(timezone.utc).isoformat(timespec="seconds")),
    ])
    (out / "stage2.json").write_text(json.dumps(report, indent=1) + "\n", encoding="utf-8")
    log(json.dumps({"gate": report["gate"], "paired_read": {k: v for k, v in read.items()
                                                            if k != "cluster_values"}}, indent=1))
    return report


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--stage", choices=("build", "run", "analyse"), default="run")
    parser.add_argument("--seeds", default="960208-960271")
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--model", default=str(RESULTS / "model.json"))
    parser.add_argument("--stage1", default=str(RESULTS / "stage1.json"))
    parser.add_argument("--out-dir", default=str(RESULTS))
    args = parser.parse_args(argv)
    lo, hi = args.seeds.split("-")
    seeds = list(range(int(lo), int(hi) + 1))
    for seed in seeds:
        if seed not in STAGE2_BAND:
            raise SystemExit("fail closed: seed %d is outside the registered band %d-%d"
                             % (seed, STAGE2_BAND[0], STAGE2_BAND[-1]))
    out = Path(args.out_dir)
    if args.stage == "build":
        print(json.dumps(build_selector(Path(args.model), Path(args.stage1), out), indent=1))
    elif args.stage == "run":
        run(seeds, args.workers, out)
    else:
        analyse(out, Path(args.stage1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
