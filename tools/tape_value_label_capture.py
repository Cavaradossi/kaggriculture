"""Capture the counterfactual labels and the legal pre-fork features for one seed band.

Stage labels runs all fourteen arms (the parent's own routing plus the thirteen forced
continuations) at every seed and both seats; stage features replays the parent arm and records
the observation the entry can actually see at steps 69 and 143, which are the two cut points the
card froze. Both stages append one flushed line per episode to a ledger, so an interrupted run
resumes by skipping cells already present rather than by restarting and losing what finished.

Reused rather than reimplemented: the arm patch text and the uniqueness check come from
tools/continuation_ceiling.py, and the field extraction comes from
tools/world_conditional_feature_capture.py, so a change in the shipped routing block breaks
this card too instead of silently diverging from the card that measured the oracle.
"""
from __future__ import annotations

import argparse
import ctypes
import hashlib
import importlib.util
import json
import multiprocessing
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.continuation_ceiling import ROUTING_BLOCK      # noqa: E402
from tools.world_conditional_feature_capture import (    # noqa: E402
    CAPTURE_STEPS, extract, load_module)

CARD = "CARD-LARGE-LABEL-TAPE-VALUE-MODEL-20260926"
PREREG = "src/agent/experiments/prereg/large_label_tape_value_model_20260926.json"
RESULTS = ROOT / "src" / "agent" / "experiments" / "results" / "large_label_tape_value_model_20260926"
ARMS_ROOT = RESULTS / "packages"
EXAMINER = ROOT / "tests" / "fixtures" / "submissions" / "tschinkel" / "main.py"
LABEL_BAND = list(range(960048, 960144))
OLD_BAND = list(range(960000, 960048))
ARM_NAMES = ["base"] + ["plan%d" % index for index in range(13)]


def digest(path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def worker_peak_rss():
    """Peak resident set size of this process in bytes, or None when the platform will not say.

    None rather than 0, because a silent zero reads as "the workers are small" to whoever sizes
    the next run. The handle's return type has to be declared before it is fetched: the current
    process pseudo-handle is (HANDLE)-1 widened to 64 bits, and ctypes hands a default c_int -1 to
    the API, which answers "invalid handle". That looked like an unmeasurable platform here for
    2,688 cells while a 14 MB interpreter was asking to be measured.
    """
    if sys.platform == "win32":
        from ctypes import wintypes

        class Counters(ctypes.Structure):
            _fields_ = [("cb", wintypes.DWORD),
                        ("page_faults", ctypes.c_size_t),
                        ("peak_working_set", ctypes.c_size_t),
                        ("working_set", ctypes.c_size_t),
                        ("quota_peak_paged", ctypes.c_size_t),
                        ("quota_paged", ctypes.c_size_t),
                        ("quota_peak_nonpaged", ctypes.c_size_t),
                        ("quota_nonpaged", ctypes.c_size_t),
                        ("usage", ctypes.c_size_t),
                        ("peak_pagefile", ctypes.c_size_t)]

        kernel32 = ctypes.windll.kernel32
        kernel32.GetCurrentProcess.restype = wintypes.HANDLE
        handle = kernel32.GetCurrentProcess()
        # Two exports for the same call, cross-checked: psapi's is a forwarder on modern Windows and
        # kernel32 spells it K32GetProcessMemoryInfo, so a version that drops one still answers.
        for library, export in (("kernel32", "K32GetProcessMemoryInfo"),
                                ("psapi", "GetProcessMemoryInfo")):
            try:
                getter = getattr(getattr(ctypes.windll, library), export)
            except (AttributeError, OSError):
                continue
            getter.argtypes = [wintypes.HANDLE, ctypes.POINTER(Counters), wintypes.DWORD]
            getter.restype = wintypes.BOOL
            info = Counters()
            info.cb = ctypes.sizeof(Counters)
            if getter(handle, ctypes.byref(info), info.cb):
                return int(info.peak_working_set)
        return None
    try:
        import resource
        return int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss) * 1024
    except Exception:
        return None


def prepare_arm_packages(arms_root: Path) -> dict:
    """Base is the untouched entry; an arm is the same file with the routing line frozen."""
    source = (ROOT / "main.py").read_text(encoding="utf-8")
    if source.count(ROUTING_BLOCK) != 1:
        raise SystemExit("the step-144 routing block is not unique in main.py; re-audit before running")
    tapes = json.loads((ROOT / "actions.json").read_text(encoding="utf-8"))
    folders = {}
    for name in ARM_NAMES:
        arm_index = None if name == "base" else int(name[4:])
        folder = arms_root / name
        folder.mkdir(parents=True, exist_ok=True)
        patched = source
        if arm_index is not None:
            patched = patched.replace(
                ROUTING_BLOCK,
                "        if step == ROUTE_STEP:\n"
                "            shops = observation[\"town\"][\"unlocked_shops\"]\n"
                "            state.plan = FORCED_CONTINUATION\n")
            patched = "FORCED_CONTINUATION = %d  # frozen by %s\n%s" % (arm_index, CARD, patched)
        (folder / "main.py").write_text(patched, encoding="utf-8")
        (folder / "actions.json").write_text(json.dumps(tapes), encoding="utf-8")
        folders[name] = folder
    return folders


def plan_jobs(arms, seeds, both_seats: bool) -> list:
    seats = (0, 1) if both_seats else (0,)
    return [{"arm": arm, "seed": int(seed), "seat": seat}
            for seed in seeds for seat in seats for arm in arms]


def read_ledger(path: Path) -> dict:
    """One row per (arm, seed, seat); a re-run of a finished cell may repeat, never contradict."""
    rows = {}
    if not Path(path).exists():
        return rows
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        key = (row["arm"], int(row["seed"]), int(row["seat"]))
        if key in rows and float(rows[key]["cash"]) != float(row["cash"]):
            raise ValueError("cell %s replayed with a different cash: %s then %s"
                             % (key, rows[key]["cash"], row["cash"]))
        rows[key] = row
    return rows


def pending_jobs(jobs, path) -> list:
    done = set(read_ledger(Path(path)))
    return [job for job in jobs if (job["arm"], int(job["seed"]), int(job["seat"])) not in done]


def two_run_determinism(first: dict, second: dict) -> dict:
    """The engine is deterministic for pinned bytes, so two runs of a cell must agree exactly."""
    shared = sorted(set(first) & set(second))
    differing = [key for key in shared if abs(float(first[key]) - float(second[key])) > 0.005]
    return {"cells_compared": len(shared),
            "cells_missing_from_one_run": sorted(str(key) for key in
                                                 set(first) ^ set(second))[:6],
            "differing_cells": [[list(key), first[key], second[key]]
                                for key in differing][:6],
            "pass": bool(shared) and not differing and not (set(first) ^ set(second))}


def cluster_table(rows: dict) -> dict:
    """Average the two seats of one seed into one cluster value; refuse anything else."""
    by_seed: dict = {}
    for (arm, seed, seat), row in rows.items():
        if row.get("crash"):
            raise ValueError("a crashed cell cannot enter the labels: %s|%s|%s %s"
                             % (arm, seed, seat, row["crash"]))
        for status in row.get("statuses") or []:
            if str(status) != "DONE":
                raise ValueError("a non-DONE step cannot enter the labels: %s|%s|%s %s"
                                 % (arm, seed, seat, status))
        by_seed.setdefault(seed, {}).setdefault(arm, []).append((seat, float(row["cash"])))
    table = {}
    for seed, arms in by_seed.items():
        cluster = {}
        for arm, cells in arms.items():
            seats = sorted(seat for seat, _ in cells)
            if seats != [0, 1]:
                raise ValueError("seed %s arm %s is missing a seat, saw %s" % (seed, arm, seats))
            cluster[arm] = sum(cash for _, cash in cells) / 2.0
        table[seed] = cluster
    return table


def identity_report(stored: dict, replayed: dict) -> dict:
    """Engine cash is an integer-valued float, so identity means bit-exact, not close."""
    keys = sorted(set(stored) & set(replayed))
    exact = [key for key in keys if float(stored[key]) == float(replayed[key])]
    return {"cells": len(keys), "exact_cells": len(exact),
            "tolerance": "bit-exact, no rounding allowed",
            "missing": sorted(set(stored) - set(replayed))[:6],
            "mismatched": [[list(key), stored[key], replayed[key]]
                           for key in keys if key not in exact][:6],
            "pass": bool(keys) and len(exact) == len(keys) and not (set(stored) - set(replayed))}


def validate_feature_row(row: dict) -> dict:
    for step in (str(value) for value in CAPTURE_STEPS):
        if step not in row.get("features") or not row["features"][step]:
            raise ValueError("feature row seed %s seat %s is missing the step %s snapshot"
                             % (row.get("seed"), row.get("seat"), step))
    return row


def play_cell(job: dict) -> dict:
    """One episode: one arm, one seed, one seat, against the frozen examiner."""
    from kaggle_environments import make
    from tools.isolated_file_agent import IsolatedFileAgent

    folder = ARMS_ROOT / job["arm"]
    spec = importlib.util.spec_from_file_location(
        "tape_value_entry_%s_%s_%s" % (os.getpid(), job["seed"], job["seat"]),
        str(folder / "main.py"))
    entry = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(entry)
    policy = entry.Policy(str(folder))
    wanted = set(str(step) for step in CAPTURE_STEPS) if job.get("want_features") else set()
    captured = {step: None for step in wanted}
    seat = int(job["seat"])
    started = time.time()
    cash, statuses, note = 0.0, [], ""
    try:
        with IsolatedFileAgent(str(Path(job["examiner"])), reload_on_reset=True) as examiner:
            def ours(observation, configuration=None):
                step = str(int(observation.get("step", -1)))
                if step in captured and captured[step] is None:
                    captured[step] = extract(observation, int(step))
                return policy.act(observation)
            environment = make("kaggriculture", configuration={"seed": int(job["seed"])})
            seat = int(job["seat"])
            environment.run([ours, examiner] if seat == 0 else [examiner, ours])
            last = environment.steps[-1]
            cash = float(last[seat]["observation"]["farms"][seat]["money"])
            statuses = [str(last[index].get("status", "unknown")) for index in (0, 1)]
            if statuses != ["DONE", "DONE"]:
                note = "non-DONE statuses: %s" % statuses
    except Exception as error:                      # a crash is a result, not a retry
        cash, note = 0.0, "%s: %s" % (type(error).__name__, error)
    row = {"arm": job["arm"], "seed": int(job["seed"]), "seat": seat, "cash": cash,
           "statuses": statuses, "seconds": round(time.time() - started, 2),
           "worker_peak_rss": worker_peak_rss(), "pid": os.getpid(),
           "pythonhashseed": os.environ.get("PYTHONHASHSEED"), "crash": note}
    if wanted:
        row["features"] = {step: captured[step] for step in sorted(wanted)}
        validate_feature_row(row)
    return row


def _play_cell(job):
    os.environ["PYTHONHASHSEED"] = "0"
    return play_cell(job)


def run_cells(jobs, workers: int, ledger: Path, log) -> list:
    """Run the pending jobs, appending every finished episode to the ledger as it lands."""
    remaining = pending_jobs(jobs, ledger)
    log("cells planned %d, already in the ledger %d, to run %d at %d workers"
        % (len(jobs), len(jobs) - len(remaining), len(remaining), workers))
    ledger.parent.mkdir(parents=True, exist_ok=True)
    finished = []
    handle = ledger.open("a", encoding="utf-8")
    try:
        if workers <= 1:
            for job in remaining:
                row = _play_cell(job)
                handle.write(json.dumps(row) + "\n")
                handle.flush()
                finished.append(row)
                log("  %d/%d %s seed %d seat %d cash %.1f %.2fs%s"
                    % (len(finished), len(remaining), row["arm"], row["seed"], row["seat"],
                       row["cash"], row["seconds"], " CRASH " + row["crash"] if row["crash"] else ""))
        else:
            with ProcessPoolExecutor(max_workers=workers,
                                     mp_context=multiprocessing.get_context("spawn")) as pool:
                for row in pool.map(_play_cell, remaining, chunksize=1):
                    handle.write(json.dumps(row) + "\n")
                    handle.flush()
                    finished.append(row)
                    if len(finished) % 20 == 0 or row["crash"]:
                        log("  %d/%d last %s seed %d seat %d cash %.1f %.2fs%s"
                            % (len(finished), len(remaining), row["arm"], row["seed"], row["seat"],
                               row["cash"], row["seconds"],
                               " CRASH " + row["crash"] if row["crash"] else ""))
    finally:
        handle.close()
    measured = [row["worker_peak_rss"] for row in finished if row.get("worker_peak_rss")]
    log("worker peak resident observed this run: %s"
        % ("%.0f MiB over %d cells" % (max(measured) / 1048576.0, len(measured))
           if measured else "not reported by this platform"))
    return finished


def parse_seeds(text: str) -> list:
    if "-" in text:
        lo, hi = (int(part) for part in text.split("-"))
        return list(range(lo, hi + 1))
    return [int(part) for part in text.split(",") if part.strip()]


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--stage", required=True,
                        choices=("labels", "features", "identity", "prefix"))
    parser.add_argument("--seeds", default="%d-%d" % (LABEL_BAND[0], LABEL_BAND[-1]))
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--max-cells", type=int, default=0,
                        help="stop after this many cells this invocation, for segmenting a long stage")
    parser.add_argument("--examiner", default=str(EXAMINER))
    parser.add_argument("--out-dir", default=str(RESULTS))
    args = parser.parse_args(argv)

    os.environ["PYTHONHASHSEED"] = "0"
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    examiner = Path(args.examiner)
    if not examiner.is_file():
        print("fail closed: examiner missing %s" % examiner, file=sys.stderr)
        return 1
    seeds = parse_seeds(args.seeds)

    def log(message):
        print(message, flush=True)

    folders = prepare_arm_packages(ARMS_ROOT)
    log("arm packages rebuilt under %s (main.py %s, actions.json %s, examiner %s)"
        % (ARMS_ROOT, digest(ROOT / "main.py")[:12], digest(ROOT / "actions.json")[:12],
           digest(examiner)[:12]))

    if args.stage == "labels":
        jobs = plan_jobs(ARM_NAMES, seeds, both_seats=True)
    elif args.stage == "features":
        jobs = plan_jobs(["base"], seeds, both_seats=True)
    elif args.stage == "identity":
        return run_identity_stage(seeds, examiner, out, args.workers, log)
    else:
        return run_prefix_stage(seeds, examiner, out, args.workers, log)
    for job in jobs:
        job["examiner"] = str(examiner)
        job["want_features"] = args.stage == "features"
    if args.max_cells:
        jobs = jobs[:args.max_cells]
    ledger = out / ("labels.jsonl" if args.stage == "labels" else "features.jsonl")
    if args.stage == "labels":
        run_cells(jobs, args.workers, ledger, log)
        rows = read_ledger(ledger)
        log("ledger rows %d of %d planned cells" % (len(rows), len(plan_jobs(ARM_NAMES, seeds, True))))
    else:
        run_cells(jobs, args.workers, ledger, log)
        rows = read_ledger(ledger)
        for row in rows.values():
            validate_feature_row(row)
        log("feature rows %d, both cut points present in every one" % len(rows))
    return 0


def run_identity_stage(seeds, examiner, out, workers, log) -> int:
    """Replay the parent arm on the closed card's own seeds and require the stored cash exactly."""
    stored_path = ROOT / "src/agent/experiments/results/continuation_selector_ceiling_20260920/train_grid.json"
    stored_grid = json.loads(stored_path.read_text(encoding="utf-8"))
    stored = {}
    for key, cash in stored_grid["cash_by_arm_seed_seat"].items():
        arm, seed, seat = key.split("|")
        stored[(arm, int(seed), int(seat))] = float(cash)
    replayed = {}
    runs = []
    for repeat in (1, 2):
        jobs = [{"arm": "base", "seed": seed, "seat": seat, "examiner": str(examiner)}
                for seed in seeds for seat in (0, 1)]
        ledger = out / ("identity_run%d.jsonl" % repeat)
        if ledger.exists():
            ledger.unlink()
        table = {}
        for row in run_cells(jobs, workers, ledger, log):
            table[(row["arm"], row["seed"], row["seat"])] = row["cash"]
        runs.append(table)
        replayed = table
    base_stored = {key: value for key, value in stored.items()
                   if key[0] == "base" and key[1] in set(seeds)}
    report = {
        "kind": "tape_value_identity", "card": CARD, "prereg": PREREG,
        "seeds": seeds,
        "world_identity": identity_report(base_stored, replayed),
        "two_run_determinism": two_run_determinism(runs[0], runs[1]),
        "throughput": throughput_report(out, runs),
        "run_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    (out / "stage0_identity.json").write_text(json.dumps(report, indent=1) + "\n", encoding="utf-8")
    log(json.dumps({key: value for key, value in report.items()
                    if key not in ("seeds", "prereg")}, indent=1))
    if not (report["world_identity"]["pass"] and report["two_run_determinism"]["pass"]):
        return 1
    return 0


def throughput_report(out: Path, runs) -> dict:
    """G0(d): the rate and memory this harness actually reached, recorded before budget is spent."""
    seconds, peaks = [], []
    for name in ("identity_run1.jsonl", "identity_run2.jsonl"):
        for row in read_ledger(out / name).values():
            seconds.append(float(row.get("seconds") or 0.0))
            if row.get("worker_peak_rss"):
                peaks.append(int(row["worker_peak_rss"]))
    ordered = sorted(seconds)
    return {"episodes": len(ordered),
            "median_seconds_per_episode": ordered[len(ordered) // 2] if ordered else None,
            "max_seconds_per_episode": ordered[-1] if ordered else None,
            "worker_peak_rss_mib": round(max(peaks) / 1048576.0, 1) if peaks else None,
            "worker_peak_rss_cells_reporting": len(peaks)}


def run_prefix_stage(seeds, examiner, out, workers, log) -> int:
    """Prove on the new band that the arms really do share the pre-fork trajectory."""
    jobs = [{"arm": arm, "seed": seed, "seat": 0, "examiner": str(examiner),
             "want_features": True} for seed in seeds for arm in ARM_NAMES]
    ledger = out / "prefix_probe.jsonl"
    if ledger.exists():
        ledger.unlink()
    run_cells(jobs, workers, ledger, log)
    rows = read_ledger(ledger)
    report = {"kind": "tape_value_prefix_property", "card": CARD, "seeds": seeds, "seats": [0]}
    per_seed = {}
    for seed in seeds:
        fingerprints = {}
        for arm in ARM_NAMES:
            row = rows.get((arm, seed, 0))
            features = (row or {}).get("features") or {}
            fingerprints[arm] = {step: json.dumps(features.get(step), sort_keys=True)
                                 for step in ("69", "143")}
        shared_69 = len({fingerprints[arm]["69"] for arm in ARM_NAMES})
        shared_143 = {arm for arm in ARM_NAMES
                      if fingerprints[arm]["143"] == fingerprints["base"]["143"]}
        per_seed[str(seed)] = {
            "distinct_step69_snapshots_across_14_arms": shared_69,
            "arms_sharing_the_base_step143_snapshot": sorted(shared_143),
            "count": len(shared_143),
        }
    report["per_seed"] = per_seed
    report["all_arms_identical_at_step_69"] = all(
        value["distinct_step69_snapshots_across_14_arms"] == 1 for value in per_seed.values())
    report["at_least_twelve_of_thirteen_arms_match_at_step_143"] = all(
        value["count"] >= 13 for value in per_seed.values())
    (out / "stage0_prefix.json").write_text(json.dumps(report, indent=1) + "\n", encoding="utf-8")
    log(json.dumps({key: value for key, value in report.items() if key != "per_seed"}, indent=1))
    return 0 if (report["all_arms_identical_at_step_69"]
                 and report["at_least_twelve_of_thirteen_arms_match_at_step_143"]) else 1


if __name__ == "__main__":
    raise SystemExit(main())
