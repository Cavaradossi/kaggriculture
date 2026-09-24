"""Re-price two point-positive mechanisms on the pinned engine against the promotion controls.

CARD-POINT-UNIT-PROMOTION-RERUN-20260924. One question, from the registration in
src/agent/experiments/prereg/point_unit_promotion_rerun_20260924.json: mechanisms whose recorded paired
readings have a positive one-sided lower bound when converted to win-rate points - do they keep it when
replayed against the two frozen promotion examiners?

Order of work, because each step can stop the card cheaply:
  G0a  re-record the reference traces the rollout arm needs and match every hash to the committed
       manifest. A clean checkout has the manifest but not the traces, so without this the arm's number
       cannot even be re-derived by someone else.
  G0b  reproduce each arm's own recorded reading with its own harness on its own band and examiner.
  G1   the identity arms must read zero, cluster by cluster.
  G2   paired engine runs against the promotion fixtures, converted to points beside the coin reading.

Nothing here decides promotion: a surviving arm still faces EVAL-01 closed-loop and the release path, and
the +2,000 coins per cluster bar is reported untouched next to every point figure.
"""
from __future__ import annotations

import argparse
import json
import math
import multiprocessing
import os
import statistics
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

os.environ.setdefault("PYTHONHASHSEED", "0")

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import tools.fastsim_g2_screen as rollout  # noqa: E402
import tools.market_order_index_screen as placement  # noqa: E402
from tools.fastsim_record_refs import main as record_refs_main  # noqa: E402
from tools.winrate_unit_mechanism_ranking import lift_points, margin_sample  # noqa: E402

ONE_SIDED_Z = 1.645
RESULTS = ROOT / "src/agent/experiments/results/point_unit_promotion_rerun_20260924"
PROMOTION_EXAMINERS = {
    "countering-big3": ROOT / "tests/fixtures/opponents/oss-countering-big3/main.py",
    "v53-opening-signature": ROOT / "tests/fixtures/opponents/oss-v53-opening-signature/main.py",
}
ROLLOUT_RECORDED = {"band": [1200216, 1200247], "examiner": "tschinkel",
                    "examiner_path": rollout.EXAMINERS["tschinkel"],
                    "mean": 324.8, "cluster_sd": 356.4, "positive_clusters": 27, "clusters": 32}
ROLLOUT_RECORDED_FILE = (ROOT / "src/agent/experiments/results/fastsim_rollout_search_20260921"
                         / "g3_tschinkel.json")
PLACEMENT_RECORDED = {"band": [1650508, 1650523], "mean": 82.0, "sd": 97.0, "clusters": 32}
ROLLOUT_GATE_BAND = [1200216, 1200231]
PLACEMENT_GATE_BAND = [1900156, 1900171]


def cluster_table(pairs):
    """pairs: iterable of (cluster_key, delta). Returns mean, cluster sd, n, positive count."""
    clusters = {}
    for key, delta in pairs:
        clusters.setdefault(key, []).append(delta)
    means = [statistics.fmean(values) for values in clusters.values()]
    if len(means) < 2:
        return {"clusters": len(means), "mean": None, "cluster_sd": None, "positive": None}
    return {"clusters": len(means), "mean": round(statistics.fmean(means), 2),
            "cluster_sd": round(statistics.stdev(means), 2),
            "positive": sum(1 for value in means if value > 0),
            "per_cluster": {"|".join(str(part) for part in (key if isinstance(key, tuple) else (key,))): round(statistics.fmean(values), 2)
                            for key, values in sorted(clusters.items(), key=lambda kv: str(kv[0]))}}


def with_points(summary, margins, base_win):
    if summary.get("mean") is None:
        return dict(summary, win_rate_points=None, win_rate_points_at_lower_bound=None)
    se = summary["cluster_sd"] / math.sqrt(summary["clusters"]) if summary["cluster_sd"] else 0.0
    lower = summary["mean"] - ONE_SIDED_Z * se
    return dict(summary, standard_error_coins=round(se, 2), one_sided_95_coins=round(lower, 2),
                clears_the_2000_coin_bar=lower >= 2000.0,
                win_rate_points=lift_points(margins, base_win, summary["mean"], summary["cluster_sd"]),
                win_rate_points_at_lower_bound=lift_points(margins, base_win, lower, summary["cluster_sd"]))


def run_rollout(seeds, examiner_path, workers):
    jobs = [(seed, seat, arm, str(examiner_path))
            for seed in seeds for seat in (0, 1) for arm in ("cand", "base")]
    rows = []
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for index, row in enumerate(pool.map(rollout.play, jobs), 1):
            rows.append(row)
            if index % 16 == 0:
                print("rollout games played %d/%d" % (index, len(jobs)), flush=True)
    return rows


def paired_rollout(rows):
    by_key = {(row["seed"], row["seat"], row["arm"]): row["margin"] for row in rows if not row["crash"]}
    pairs = []
    for row in rows:
        if row["arm"] != "cand" or row["crash"]:
            continue
        base = by_key.get((row["seed"], row["seat"], "base"))
        if base is not None:
            pairs.append(((row["seed"],), row["margin"] - base))
    clusters = {}
    for (seed,), delta in pairs:
        clusters.setdefault(seed, []).append(delta)
    return [(seed, statistics.fmean(values)) for seed, values in sorted(clusters.items())]


def placement_episode(job):
    """One placement game, written so a spawn worker can run it.

    Card 36's harness looks examiners up in a module table that points at machine-local paths, and a
    spawn worker re-imports that module, so patching the table in the parent never reaches the children:
    every episode came back with a KeyError and run_stage's own row list - which is built only from
    cached rows - came back empty and looked like an unused band.
    """
    folder, examiner_name, examiner_path, seed, seat = job
    import contextlib
    import io

    from kaggle_environments import make

    row = {"ours": str(folder), "arm": Path(folder).name, "examiner": examiner_name, "seed": seed,
           "seat": seat, "error": None}
    try:
        ours = placement.load(Path(folder), "p%ds%do" % (seed, seat))
        examiner = placement.load(Path(examiner_path), "p%ds%de" % (seed, seat))
        agents = [None, None]
        agents[seat] = ours.agent
        agents[1 - seat] = examiner.agent
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            env = make("kaggriculture", configuration={"episodeSteps": 720, "seed": seed}, debug=False)
            env.run(agents)
        farms = env.steps[-1][0]["observation"]["farms"]
        row["cash"] = [int(farms[0]["money"]), int(farms[1]["money"])]
        row["bad"] = [t for t, step in enumerate(env.steps) for state in step
                      if isinstance(state, dict) and state.get("status") not in (None, "ACTIVE", "DONE")]
        census = getattr(ours, "_INDEX_CENSUS", None) or {}
        row["census"] = {k: v for k, v in census.items() if k != "list_lengths"}
        row["list_lengths"] = census.get("list_lengths", {})
    except Exception as error:
        row["error"] = "%s: %s" % (type(error).__name__, error)
    return row


def run_placement(band, examiners, workers):
    """Packages built by card 36's own compiler, games played through the function above."""
    placement.RESULTS = RESULTS / "placement"
    placement.PACKAGES = placement.RESULTS / "packages"
    placement.RESULTS.mkdir(parents=True, exist_ok=True)
    control = placement.build_control()
    folders = {arm: placement.build_package(arm, census=False)
               for arm in ("advance_sell_1", "identity")}
    jobs = [(str(folder), name, str(examiners[name]), seed, seat)
            for name in sorted(examiners)
            for seed in range(band[0], band[1] + 1)
            for seat in (0, 1)
            for folder in list(folders.values()) + [control]]
    print("placement games to play: %d" % len(jobs), flush=True)
    fresh = []
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for index, row in enumerate(pool.map(placement_episode, jobs), 1):
            fresh.append(row)
            if index % 24 == 0:
                print("placement games played %d/%d" % (index, len(jobs)), flush=True)
    for row in fresh:
        if "cash" in row:
            target = placement.cache_path("g3", Path(row["ours"]), row["examiner"], row["seed"], row["seat"])
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(json.dumps(row), encoding="utf-8")
    rows = [json.loads(path.read_text(encoding="utf-8"))
            for path in sorted((placement.RESULTS / "g3").glob("*.json"))]
    if not rows:
        raise SystemExit("TOOLING: no placement episode produced cash. First error text: %s"
                         % (next((row["error"] for row in fresh if row.get("error")), "none recorded")))
    errored = [row for row in rows if row.get("error")]
    if errored:
        print("placement episodes that errored: %d, first: %s" % (len(errored), errored[0]["error"][:220]))
    return rows


def paired_placement(rows, arm):
    control = {(r["examiner"], r["seed"], r["seat"]): placement.margin(r)
               for r in rows if r["arm"] == "control" and not r.get("error")}
    pairs = []
    for row in rows:
        if row["arm"] != arm or row.get("error"):
            continue
        key = (row["examiner"], row["seed"], row["seat"])
        if key in control:
            pairs.append(((row["examiner"], row["seed"]), placement.margin(row) - control[key]))
    return pairs


def reproduce_refs():
    """Re-record the reference traces and match them against the committed manifest hashes."""
    manifest_path = ROOT / "tools/fastsim/refs/refs_manifest.json"
    committed = json.loads(manifest_path.read_text(encoding="utf-8"))
    wanted = [str(seed) for seed in range(ROLLOUT_RECORDED["band"][0], ROLLOUT_RECORDED["band"][1] + 1)]
    missing = [seed for seed in wanted if seed not in committed]
    subprocess.run([sys.executable, str(ROOT / "tools/fastsim_record_refs.py"), "--band",
                    str(ROLLOUT_RECORDED["band"][0]), str(ROLLOUT_RECORDED["band"][1])], check=True)
    after = json.loads(manifest_path.read_text(encoding="utf-8"))
    mismatched = [seed for seed in wanted
                  if seed in after and seed in committed and after[seed]["sha256"] != committed[seed]["sha256"]]
    absent = [seed for seed in wanted if seed not in after]
    return {"seeds_needed": len(wanted), "not_in_committed_manifest": missing,
            "not_reproduced": absent, "hash_mismatches": mismatched,
            "G0a": "PASS" if not missing and not absent and not mismatched else "FAIL"}


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--workers", type=int, default=3)
    parser.add_argument("--skip-g0a", action="store_true", help="reuse traces already on disk")
    parser.add_argument("--limit", type=int, default=0,
                        help="dry run: keep only this many seeds per band and skip nothing else")
    args = parser.parse_args()
    RESULTS.mkdir(parents=True, exist_ok=True)
    margins, base_win = margin_sample()
    report = {"card": "CARD-POINT-UNIT-PROMOTION-RERUN-20260924",
              "captured_at": datetime.now(timezone.utc).isoformat(),
              "source": " ".join(["python", "tools/point_unit_promotion_rerun.py", *sys.argv[1:]]),
              "margin_sample": {"games": len(margins), "base_win_rate": base_win},
              "coin_bar_left_untouched": 2000.0}
    print("margin sample: %d episodes, base win rate %s" % (len(margins), base_win), flush=True)
    if not args.skip_g0a:
        report["G0a_reference_traces"] = reproduce_refs()
        print("G0a %s" % report["G0a_reference_traces"]["G0a"], flush=True)
        if report["G0a_reference_traces"]["G0a"] != "PASS":
            (RESULTS / "gate.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
            raise SystemExit("G0a FAIL: the rollout arm's inputs are not reproducible; no verdict is recorded")

    print("G0b rollout reproduction on its own band and examiner", flush=True)
    seeds = list(range(ROLLOUT_RECORDED["band"][0], ROLLOUT_RECORDED["band"][1] + 1))
    if args.limit:
        seeds = seeds[:args.limit]
        ROLLOUT_GATE_BAND[:] = seeds[:1] + seeds[-1:]
        PLACEMENT_GATE_BAND[:] = seeds[:1] + seeds[-1:]
    rows = run_rollout(seeds, ROLLOUT_RECORDED["examiner_path"], args.workers)
    summary = with_points(cluster_table(paired_rollout(rows)), margins, base_win)
    report["dry_run_limit"] = args.limit or None
    recorded_per_cluster = dict(zip(json.loads(
        ROLLOUT_RECORDED_FILE.read_text(encoding="utf-8"))["seeds"],
        json.loads(ROLLOUT_RECORDED_FILE.read_text(encoding="utf-8"))["per_cluster_delta"]))
    reproduced_per_cluster = {int(key.split("|")[0]): value
                              for key, value in (summary.get("per_cluster") or {}).items()}
    compared = {seed: (recorded_per_cluster[seed], value)
                for seed, value in sorted(reproduced_per_cluster.items()) if seed in recorded_per_cluster}
    mismatches = {str(seed): {"recorded": recorded, "reproduced": value}
                  for seed, (recorded, value) in compared.items()
                  if abs(recorded - value) > 1.0}
    report["G0b_rollout_reproduction"] = {
        "recorded_aggregate": {k: ROLLOUT_RECORDED[k] for k in ("mean", "cluster_sd",
                                                                "positive_clusters", "clusters")},
        "reproduced_aggregate_of_played_seeds": {k: summary.get(k) for k in ("mean", "cluster_sd",
                                                                            "positive", "clusters")},
        "criterion": "every played cluster must match the recorded per-cluster delta within 1 coin. The "
                     "aggregate is not the criterion: a subset of clusters cannot reproduce a 32-cluster mean",
        "clusters_compared": len(compared), "mismatches": mismatches,
        "G0b": ("PASS" if compared and not mismatches else "FAIL")}
    print("G0b rollout %s: %s" % (report["G0b_rollout_reproduction"]["G0b"], summary), flush=True)

    gate = {}
    for name, path in PROMOTION_EXAMINERS.items():
        rows = run_rollout(list(range(ROLLOUT_GATE_BAND[0], ROLLOUT_GATE_BAND[1] + 1)), path, args.workers)
        gate[name] = with_points(cluster_table(paired_rollout(rows)), margins, base_win)
        print("G2 rollout vs %s: %s" % (name, gate[name]), flush=True)
    report["G2_rollout_gate"] = {"band": ROLLOUT_GATE_BAND, "per_examiner": gate,
                                 "survives": bool(gate) and all(
                                     (row.get("win_rate_points_at_lower_bound") or -1) > 0
                                     for row in gate.values())}

    print("placement arm through card 36's harness on the new band", flush=True)
    rows = run_placement(PLACEMENT_GATE_BAND, dict(PROMOTION_EXAMINERS), args.workers)
    (RESULTS / "placement_rows.json").write_text(json.dumps(rows), encoding="utf-8")
    identity = with_points(cluster_table(paired_placement(rows, "identity")), margins, base_win)
    arm = with_points(cluster_table(paired_placement(rows, "advance_sell_1")), margins, base_win)
    broken = [row for row in rows if row.get("error")]
    report["G1_identity_placement"] = {"summary": identity, "errored_games": len(broken),
                                       "G1": "PASS" if identity.get("mean") == 0.0 and not broken else "FAIL"}
    gate_placement = {name: with_points(cluster_table([pair for pair in paired_placement(rows, "advance_sell_1")
                                                       if pair[0][0] == name]), margins, base_win)
                      for name in PROMOTION_EXAMINERS}
    report["G2_placement_gate"] = {"band": PLACEMENT_GATE_BAND, "per_examiner": gate_placement,
                                   "pooled": arm,
                                   "recorded_reading": PLACEMENT_RECORDED,
                                   "survives": bool(gate_placement) and all(
                                       (row.get("win_rate_points_at_lower_bound") or -1) > 0
                                       for row in gate_placement.values())}
    report["any_arm_survives"] = bool(report["G2_rollout_gate"]["survives"]
                                      or report["G2_placement_gate"]["survives"])
    (RESULTS / "gate.json").write_text(json.dumps(report, indent=1, sort_keys=True), encoding="utf-8")
    print(json.dumps({"G0a": report.get("G0a_reference_traces", {}).get("G0a"),
                      "G0b": report["G0b_rollout_reproduction"]["G0b"],
                      "G1": report["G1_identity_placement"]["G1"],
                      "rollout_survives": report["G2_rollout_gate"]["survives"],
                      "placement_survives": report["G2_placement_gate"]["survives"]}), flush=True)


if __name__ == "__main__":
    main()
