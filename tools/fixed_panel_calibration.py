"""Runner for CARD-FIXED-PANEL-CALIBRATION-20260919.

One episode between two chassis yields both final cash values, so a pairing costs one episode per seed
cluster, not two. The unit of observation is the seed cluster; seat zero is the protocol seat, and a
separate block tests whether the opposite seat is an independent sample or a mirror duplicate.

Reported per pairing: the paired cash difference across clusters, its mean, standard deviation and
standard error, a cluster bootstrap interval, the minimum detectable difference at 80 percent power,
the share of clusters whose sign agrees with the mean, and the win-draw-loss count, because a promotion
gate reads signs rather than means.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import multiprocessing as mp
import os
import random
import statistics
import sys
import time
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from kaggle_environments import make  # noqa: E402

PROTOCOL_SEAT = 0
MIRROR_SEAT = 1
BOOTSTRAP_DRAWS = 20000


def source_hash(path):
    with open(path, "rb") as handle:
        return hashlib.sha256(handle.read().replace(b"\r\n", b"\n")).hexdigest()


def require_hash(path, expected, label):
    if not os.path.exists(path):
        raise SystemExit("missing %s: %s" % (label, path))
    actual = source_hash(path)
    if expected and actual != expected:
        raise SystemExit("%s identity mismatch: %s sha256=%s registered=%s"
                         % (label, path, actual, expected))
    return actual


def run_head_to_head(job):
    """One episode, both chassis' cash. Seat is which seat the first-named chassis occupies."""
    left_label, left_path, right_label, right_path, seed, seat, kind = job
    os.environ["PYTHONHASHSEED"] = "0"
    from tools.isolated_file_agent import IsolatedFileAgent

    try:
        with (IsolatedFileAgent(left_path, reload_on_reset=True) as left,
              IsolatedFileAgent(right_path, reload_on_reset=True) as right):
            pair = [left, right] if seat == 0 else [right, left]
            env = make("kaggriculture", configuration={"seed": int(seed)})
            env.run(pair)
        final = env.steps[-1]
        left_seat = 0 if seat == 0 else 1
        observation = final[left_seat].observation
    except BaseException as exc:
        return {"kind": kind, "seed": seed, "seat": seat, "left": left_label, "right": right_label,
                "status": "failed", "failure": repr(exc)}
    return {"kind": kind, "seed": seed, "seat": seat, "left": left_label, "right": right_label,
            "status": "done",
            "left_cash": float(final[left_seat].reward),
            "right_cash": float(final[1 - left_seat].reward),
            "statuses": [str(state.status) for state in final],
            "shops": list((observation.get("town") or {}).get("unlocked_shops") or [])}


def summarise(pairing, episodes, left_label, right_label):
    """Cluster level statistics for one pairing."""
    gaps = [row["right_cash"] - row["left_cash"] for row in episodes]
    ratios = [gap / row["left_cash"] for gap, row in zip(gaps, episodes)]
    counts = len(ratios)
    if counts == 0:
        return {"pairing": pairing, "clusters": 0}
    mean = statistics.mean(ratios)
    standard_deviation = statistics.stdev(ratios) if counts > 1 else 0.0
    standard_error = standard_deviation / counts ** 0.5
    rng = random.Random(20260919)
    draws = []
    for _ in range(BOOTSTRAP_DRAWS):
        sample = [rng.choice(ratios) for _ in range(counts)]
        draws.append(statistics.mean(sample))
    draws.sort()
    signs_same = sum(1 for value in ratios if (value > 0) == (mean > 0) and value != 0)
    wins = sum(1 for gap in gaps if gap > 0)
    losses = sum(1 for gap in gaps if gap < 0)
    mean_left = statistics.mean([row["left_cash"] for row in episodes])
    return {
        "pairing": pairing,
        "reference": left_label,
        "compared": right_label,
        "clusters": counts,
        "mean_cash": {left_label: round(mean_left, 1),
                      right_label: round(statistics.mean([row["right_cash"] for row in episodes]), 1)},
        "mean_gap_pct_of_reference": round(100.0 * mean, 3),
        "standard_deviation_pct": round(100.0 * standard_deviation, 3),
        "standard_error_pct": round(100.0 * standard_error, 3),
        "bootstrap_95_interval_pct": [round(100.0 * draws[int(0.025 * BOOTSTRAP_DRAWS)], 3),
                                      round(100.0 * draws[int(0.975 * BOOTSTRAP_DRAWS)], 3)],
        "minimum_detectable_difference_80pct_power_pct": round(100.0 * 2.8 * standard_error, 3),
        "sign_agreement_share": round(signs_same / counts, 3),
        "win_draw_loss_for_compared": "%dW/%dD/%dL" % (wins, counts - wins - losses, losses),
        "per_cluster_gap_pct": {str(row["seed"]): round(100.0 * row["right_cash"] / row["left_cash"] - 100.0, 2)
                                for row in sorted(episodes, key=lambda item: item["seed"])},
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--chassis", action="append", required=True, help="label=path=expected-sha256")
    parser.add_argument("--examiner", action="append", required=True, help="label=path=expected-sha256")
    parser.add_argument("--pair", action="append", required=True, help="left vs right, repeatable")
    parser.add_argument("--clusters", required=True, help="lo-hi seed block for the panel")
    parser.add_argument("--mirror-seeds", help="lo-hi seed block for the seat duplication check")
    parser.add_argument("--mirror-pair", help="pairing used for the duplication check, left vs right")
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--out", required=True)
    arguments = parser.parse_args()

    paths = {}
    hashes = {}
    for spec in arguments.chassis + arguments.examiner:
        label, path, expected = spec.split("=", 2)
        absolute = os.path.abspath(path)
        hashes[label] = require_hash(absolute, expected, label)
        paths[label] = absolute

    low, high = (int(value) for value in arguments.clusters.split("-"))
    cluster_seeds = list(range(low, high + 1))
    examiner_labels = [spec.split("=", 1)[0] for spec in arguments.examiner]

    jobs = []
    pairings = []
    for spec in arguments.pair:
        left, right = (part.strip() for part in spec.split("vs"))
        pairings.append((spec, left, right))
        for seed in cluster_seeds:
            jobs.append((left, paths[left], right, paths[right], seed, PROTOCOL_SEAT, "panel"))
    for chassis in sorted({label for _, left, right in pairings for label in (left, right)}):
        for examiner in examiner_labels:
            spec = "%s field vs %s" % (chassis, examiner)
            pairings.append((spec, chassis, examiner))
            for seed in cluster_seeds:
                jobs.append((chassis, paths[chassis], examiner, paths[examiner], seed,
                             PROTOCOL_SEAT, "field"))

    if arguments.mirror_seeds and arguments.mirror_pair:
        mirror_low, mirror_high = (int(value) for value in arguments.mirror_seeds.split("-"))
        left, right = (part.strip() for part in arguments.mirror_pair.split("vs"))
        for seed in range(mirror_low, mirror_high + 1):
            jobs.append((left, paths[left], right, paths[right], seed, PROTOCOL_SEAT, "mirror"))
            jobs.append((left, paths[left], right, paths[right], seed, MIRROR_SEAT, "mirror"))

    started = time.perf_counter()
    if arguments.workers <= 1:
        results = [run_head_to_head(job) for job in jobs]
    else:
        from concurrent.futures import ProcessPoolExecutor

        with ProcessPoolExecutor(max_workers=arguments.workers,
                                 mp_context=mp.get_context("spawn")) as pool:
            results = list(pool.map(run_head_to_head, jobs))
    elapsed = time.perf_counter() - started

    done = [row for row in results if row["status"] == "done"]
    panels = []
    for spec, left, right in pairings:
        subset = [row for row in done if row["kind"] in ("panel", "field")
                  and row["left"] == left and row["right"] == right]
        if subset:
            panels.append(summarise(spec, subset, left, right))

    mirror = [row for row in done if row["kind"] == "mirror"]
    mirror_report = {"seeds_tested": 0, "exact_duplicates": 0, "mismatched_seeds": []}
    by_seed = {}
    for row in mirror:
        by_seed.setdefault(row["seed"], {})[row["seat"]] = row
    for seed, seats in sorted(by_seed.items()):
        if PROTOCOL_SEAT not in seats or MIRROR_SEAT not in seats:
            continue
        mirror_report["seeds_tested"] += 1
        first, second = seats[PROTOCOL_SEAT], seats[MIRROR_SEAT]
        same = (abs(first["left_cash"] - second["left_cash"]) < 1e-6
                and abs(first["right_cash"] - second["right_cash"]) < 1e-6)
        if same:
            mirror_report["exact_duplicates"] += 1
        else:
            mirror_report["mismatched_seeds"].append(
                {"seed": seed, "protocol_seat_left_cash": first["left_cash"],
                 "mirror_seat_left_cash": second["left_cash"]})

    payload = {
        "schema_version": 1, "kind": "fixed_panel_calibration",
        "card": "CARD-FIXED-PANEL-CALIBRATION-20260919",
        "captured_at": datetime.now(timezone.utc).isoformat(),
        "source": " ".join(sys.argv),
        "engine_pin": "kaggle-environments==1.32.7",
        "chassis": {label: {"path": paths[label], "source_sha256": hashes[label]} for label in paths},
        "protocol_seat": PROTOCOL_SEAT,
        "cluster_seeds": [low, high], "mirror_seeds": arguments.mirror_seeds,
        "episodes_expected": len(jobs), "episodes_done": len(done),
        "failed": [row for row in results if row["status"] != "done"],
        "non_done_status_rows": [row for row in done if row["statuses"] != ["DONE", "DONE"]],
        "wall_seconds": elapsed,
        "pairings": panels,
        "seat_duplication_check": mirror_report,
        "episodes": done,
    }
    os.makedirs(arguments.out, exist_ok=True)
    destination = os.path.join(arguments.out, "calibration.json")
    with open(destination, "w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=1)
    print(json.dumps({"episodes_done": len(done), "wall_seconds": round(elapsed, 1),
                      "seat_duplication_check": mirror_report,
                      "pairings": [{key: value for key, value in item.items()
                                    if key != "per_cluster_gap_pct"} for item in panels]},
                     indent=1))
    print("wrote", destination)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
