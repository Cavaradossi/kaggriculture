"""Fast in-process re-test of the P8/P9 CONDITIONAL-strategy candidates.

Same gate and grid as tools/conditional_winrate_search.py, but the opponent is
run IN-PROCESS (no IsolatedFileAgent subprocess). The candidate is wrapped so
that temporary_overrides(...) is entered/exit-ed around EACH of its own turns;
because it restores _CACHE on exit, the opponent (plain BASE) always reads the
default params. No override leakage, no subprocess, ~12s/game on Mac instead of
the ~10min/game the IsolatedFileAgent path stalled at.

Gate (identical to P10 / conditional_winrate_search): paired win rate vs the
current production policy (already distilled to w50_m15_s34) over seeds 0..23,
both seats; Wilson ci_low > 0.5 AND mean non-regression vs the no-override
control => STRICTLY_BETTER. A STRICTLY_BETTER conditional candidate IS the
charter distillation artifact (compact IF rule), per MODELING 8.7:841 / 3.83.

Usage (any host with kaggle_environments==1.32.6):
  .venv/bin/python tools/conditional_winrate_fast.py --workers 10
"""

import os
import sys
import json
import time
import tempfile
import shutil
import argparse
import multiprocessing as mp

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import conditional_winrate_search as base  # build_grid, verdict helpers
from kaggle_environments import make
from src.agent.policy import agent as BASE
from src.agent import strategy as _strategy
from src.agent.contracts import RunMode, set_run_mode
from src.agent.policy import reset_sessions


def cand_agent(spec):
    """Return an in-process agent that applies `spec` only on its own turns."""
    if spec is None:
        return BASE

    def _a(obs, cfg):
        with _strategy.temporary_overrides(**spec):
            return BASE(obs, cfg)

    return _a


def evaluate_cell(spec, family, seeds):
    """Run both seat orientations per seed; return a verdict dict (no baseline)."""
    games = []
    cand = cand_agent(spec)
    for seed in seeds:
        for cand_first in (True, False):
            set_run_mode(RunMode.LOCAL_DEV)
            reset_sessions()
            env = make("kaggriculture", configuration={"seed": seed})
            agents = [cand, BASE] if cand_first else [BASE, cand]
            env.run(agents)
            own = 0 if cand_first else 1
            other = 1 - own
            games.append((seed,
                          float(env.state[own].reward or 0.0),
                          float(env.state[other].reward or 0.0),
                          env.state[own].status))
    cl = base.seed_cluster_summary(games)
    n = cl["n"]
    mean_c = sum(g[1] for g in games) / len(games) if games else 0.0
    min_c = min((g[1] for g in games), default=0.0)
    crashes = sum(1 for g in games if g[3] != "DONE")
    return {
        "family": family,
        "spec": spec,
        "n_clusters": n,
        "wins": cl["wins"], "draws": cl["draws"], "losses": cl["losses"],
        "paired_score": round(cl["paired_score"], 4),
        "ci_low": round(cl["ci_low"], 4), "ci_high": round(cl["ci_high"], 4),
        "mean_reward": round(mean_c, 1), "min_reward": round(min_c, 1),
        "crashes": crashes,
        "n_zero_reward": sum(1 for g in games if g[1] == 0.0),
    }


def _cell_job(item, dest):
    spec, family, seeds = item
    try:
        res = evaluate_cell(spec, family, seeds)
        res["_err"] = None
    except Exception:
        import traceback
        res = {"family": family, "_err": traceback.format_exc()}
    with open(dest, "w", encoding="utf-8") as f:
        json.dump(res, f)


def _run_cells(jobs, workers, seeds):
    tmp = tempfile.mkdtemp(prefix="cwf_cells_")
    results = [None] * len(jobs)
    next_i = 0
    active = []
    done = 0
    try:
        while next_i < len(jobs) or active:
            while next_i < len(jobs) and len(active) < workers:
                dest = os.path.join(tmp, "%d.json" % next_i)
                p = mp.Process(target=_cell_job, args=(jobs[next_i], dest))
                p.start()
                active.append((p, next_i, dest))
                next_i += 1
            time.sleep(0.3)
            still = []
            for p, i, dest in active:
                if p.is_alive():
                    still.append((p, i, dest))
                    continue
                p.join()
                with open(dest, encoding="utf-8") as fh:
                    results[i] = json.load(fh)
                done += 1
                res = results[i]
                if res.get("_err"):
                    print("  %d/%d %s ERROR" % (done, len(jobs), res.get("family")),
                          flush=True)
                else:
                    print("  %d/%d %-26s ci_low=%.3f score=%.3f mean=%.0f min=%.0f"
                          % (done, len(jobs), res["family"], res["ci_low"],
                             res["paired_score"], res["mean_reward"],
                             res["min_reward"]),
                          flush=True)
            active = still
        return results
    finally:
        for p, _, _ in active:
            if p.is_alive():
                p.terminate()
                p.join(timeout=2)
        shutil.rmtree(tmp, ignore_errors=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=10)
    ap.add_argument("--seeds",
                    default="0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23")
    ap.add_argument("--output",
                    default="replay_catalog/references/conditional_p8p9_winrate.json")
    args = ap.parse_args()

    seeds = [int(s) for s in args.seeds.split(",") if s != ""]
    cells = [(None, "control_default")] + [(s, f) for s, f in base.build_grid()]
    jobs = [(spec, fam, seeds) for spec, fam in cells]
    workers = max(1, min(args.workers, len(jobs)))
    print("grid=conditional-p8p9-fast cells=%d seeds=%s workers=%d"
          % (len(jobs), seeds, workers), flush=True)

    t0 = time.time()
    raw = _run_cells(jobs, workers, seeds)
    dt = time.time() - t0

    baseline = next((r for r in raw if r and r.get("family") == "control_default"
                     and not r.get("_err")), None)
    ranked = []
    for res in raw:
        if res is None:
            ranked.append({"family": "?", "error": "no result"})
            continue
        if res.get("_err"):
            ranked.append({"family": res.get("family"), "error": res["_err"]})
            continue
        if res["family"] == "control_default":
            ranked.append(res)
            continue
        verdict = base.classify_verdict(
            res["ci_low"], res["ci_high"], res["mean_reward"], res["min_reward"],
            res["crashes"], baseline=baseline)
        res["verdict"] = verdict
        ranked.append(res)
        print("%-30s ci_low=%.3f score=%.3f mean=%.0f min=%.0f crashes=%s -> %s"
              % (res["family"], res["ci_low"], res["paired_score"],
                 res["mean_reward"], res["min_reward"], res["crashes"], verdict),
              flush=True)

    survivors = [r for r in ranked
                 if isinstance(r, dict) and r.get("verdict") == "STRICTLY_BETTER"]
    out = {
        "grid": "conditional-p8p9 (in-process win-rate Gate-B re-test)",
        "gate": ("paired win rate vs current production (seeds, 2 seats) "
                 "Wilson ci_low > 0.5 AND mean non-regression vs control."),
        "n_cells": len(cells),
        "n_survivors": len(survivors),
        "workers": workers,
        "seconds": round(dt, 2),
        "baseline": baseline,
        "ranked": ranked,
        "survivors": survivors,
    }
    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)
    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)
    print("---")
    print("survivors=%d / %d  seconds=%.1f" % (len(survivors), len(cells), dt))
    print("wrote %s" % args.output)


if __name__ == "__main__":
    mp.freeze_support()
    method = "fork" if sys.platform != "win32" else "spawn"
    mp.set_start_method(method, force=True)
    main()
