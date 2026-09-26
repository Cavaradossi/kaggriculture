"""CARD-FASTSIM-ROLLOUT-SEARCH G2 screen: winner candidate stream vs the LIVE
tschinkel examiner on the pinned Python engine, 16 fresh clusters x both seat
orders, with the production control (base stream vs the same examiner, same
seats) replayed alongside so the reported statistic is the paired DELTA.

Candidate and control differ in exactly the three sell-quantity edits.
Crash/legality: statuses must be DONE/DONE; candidate plays as a recorded
stream (open loop), examiner is live.
"""
import json
import multiprocessing
import os
import subprocess
import sys
import time
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "fastsim"))

import fastsim_search as fs
import fastsim_gate as fg

EXAMINERS = {"tschinkel": os.path.join(ROOT, "tests", "fixtures", "submissions",
                                       "tschinkel", "main.py"),
             "pipe16": r"D:\project\kaggriculture\.research\community_chassis_20260921"
                       r"\pipe16\main.py"}
DEFAULT_WORKDIR = os.path.join(ROOT, "src", "agent", "experiments", "results",
                               "fastsim_rollout_search_20260921")
SEEDS = list(range(1200200, 1200216))
ONE_SIDED_Z = 1.6449
_streams_cache = {}


def streams_for(seed, workdir):
    key = (seed, workdir)
    if key in _streams_cache:
        return _streams_cache[key]
    edits = json.load(open(os.path.join(workdir, "candidate_train_0_edits.json"),
                           encoding="utf-8"))["edits"]
    base = fs.load_trace(os.path.join(fs.REFS, "ref_%d.txt" % seed))
    cand_path = os.path.join(workdir, "g2_cand_%d_%d.txt" % (seed, os.getpid()))
    fs.write_candidate(base, edits, cand_path)
    cand_trace = fs.load_trace(cand_path)
    os.remove(cand_path)
    out = {"cand": fg.stream_from_trace(cand_trace, 0),
           "base": fg.stream_from_trace(base, 0)}
    _streams_cache[key] = out
    return out


def play(job):
    seed, our_seat, arm, examiner_path, workdir = job
    from kaggle_environments import make
    from tools.isolated_file_agent import IsolatedFileAgent
    stream = streams_for(seed, workdir)[arm]

    def ours(observation, configuration=None):
        step = int(observation.get("step", 0))
        return stream[step] if 0 <= step < len(stream) else {"farmer": ["PASS"], "hands": [],
                                                             "market": []}
    started = time.time()
    note = ""
    our_cash = opp_cash = 0.0
    try:
        with IsolatedFileAgent(examiner_path, reload_on_reset=True) as examiner:
            env = make("kaggriculture", configuration={"seed": int(seed)})
            players = [ours, examiner] if our_seat == 0 else [examiner, ours]
            env.run(players)
        our_cash = float(env.steps[-1][our_seat]["observation"]["farms"][our_seat]["money"])
        opp_cash = float(env.steps[-1][1 - our_seat]["observation"]["farms"][1 - our_seat]["money"])
        statuses = [str(env.steps[-1][i].get("status")) for i in (our_seat, 1 - our_seat)]
        if set(statuses) != {"DONE"}:
            note = "statuses %s" % statuses
    except Exception as error:
        note = "%s: %s" % (type(error).__name__, error)
    return {"seed": int(seed), "seat": int(our_seat), "arm": arm,
            "margin": our_cash - opp_cash, "crash": note,
            "seconds": round(time.time() - started, 2)}


def main():
    os.environ["PYTHONHASHSEED"] = "0"
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--examiner", default="tschinkel", choices=sorted(EXAMINERS))
    parser.add_argument("--band", type=int, nargs=2, default=[1200200, 1200215])
    parser.add_argument("--out", default="g2_screen.json")
    parser.add_argument("--work-dir", default=DEFAULT_WORKDIR,
                        help="folder holding candidate_train_0_edits.json; the path travels to "
                             "each worker because the pool uses the spawn context")
    args = parser.parse_args()
    edits_file = os.path.join(args.work_dir, "candidate_train_0_edits.json")
    if not os.path.isfile(edits_file):
        raise SystemExit("no candidate edits in --work-dir: %s" % edits_file)
    seeds = list(range(args.band[0], args.band[1] + 1))
    jobs = [(s, seat, arm, EXAMINERS[args.examiner], args.work_dir)
            for s in seeds for seat in (0, 1) for arm in ("cand", "base")]
    results = []
    started = time.time()
    with ProcessPoolExecutor(max_workers=6, mp_context=multiprocessing.get_context("spawn")) as pool:
        for row in pool.map(play, jobs, chunksize=1):
            results.append(row)
            if len(results) % 16 == 0:
                print("  %d/%d games %.0fs" % (len(results), len(jobs), time.time() - started),
                      flush=True)
    per = defaultdict(dict)
    for row in results:
        per[(row["seed"], row["arm"])][row["seat"]] = row["margin"]
    deltas, cand_m, base_m = [], [], []
    for s in seeds:
        c = sum(per[(s, "cand")].values()) / 2
        b = sum(per[(s, "base")].values()) / 2
        cand_m.append(c)
        base_m.append(b)
        deltas.append(c - b)
    n = len(deltas)
    mean = sum(deltas) / n
    sd = (sum((d - mean) ** 2 for d in deltas) / (n - 1)) ** 0.5
    se = sd / n ** 0.5
    payload = {
        "kind": "g2_live_screen_card30",
        "examiner": args.examiner,
        "captured_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "seeds": seeds, "games": len(results),
        "crash_count": sum(1 for r in results if r["crash"]),
        "crashes": [r for r in results if r["crash"]][:4],
        "candidate_margin_vs_tschinkel": {"mean": round(sum(cand_m) / n, 1)},
        "control_margin_vs_tschinkel": {"mean": round(sum(base_m) / n, 1)},
        "delta_candidate_minus_control": {
            "mean": round(mean, 1), "cluster_sd": round(sd, 1), "se": round(se, 1),
            "one_sided_95_lower": round(mean - ONE_SIDED_Z * se, 1),
            "positive_clusters": sum(1 for d in deltas if d > 0), "clusters": n},
        "per_cluster_delta": [round(d, 1) for d in deltas],
        "gates_registered": "pass = LB>0 and >=12/16 positive",
        "work_dir": args.work_dir,
        "seconds_total": round(time.time() - started, 1)}
    out = os.path.join(args.work_dir, args.out)
    json.dump(payload, open(out, "w", encoding="utf-8"), indent=1)
    print("wrote", out)
    print(json.dumps(payload["delta_candidate_minus_control"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
