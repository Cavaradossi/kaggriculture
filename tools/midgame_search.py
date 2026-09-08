#!/usr/bin/env python3
"""Midgame strategic search (EXPERIMENT_HISTORY 16.19.3 / 16.19.4 step 3).

Searches crop mix / herd / land timing / crew -- not raw (x,y,action).
Combos are injected in memory via strategy.temporary_overrides.

Two-stage filter, both required:
  1. vs-PASS screen: every seed >= 0.98 x that seed's production baseline,
     mean not worse, min >= 0.98 x baseline min (anti-overfit).
  2. tools/candidate_confirmation.py --mode pool STRICTLY_BETTER (Wilson ci_low>0.5
     and mean/min non-regression vs production on the frozen replay pool).

This is not a revival of param_search.py / herd_sweep.py.

Usage:
  .venv\\Scripts\\python.exe tools/midgame_search.py --workers 10
"""
from __future__ import annotations

import argparse
import itertools
import json
import multiprocessing as mp
import os
import statistics
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

os.environ.setdefault("PYTHONHASHSEED", "0")

_AGENT = None

PRODUCTION = {
    "yarn_branch_animals": 18,
    "first_land_day": 6,
    "second_land_day": 11,
    "expansion_hands": 12,
    "strawberry_pre_cap": 34,
    "strawberry_open_cap": 34,
    "strawberry_full_cap": 34,
    "max_paid_land": 2,
}

AXES = {
    "yarn_branch_animals": (12, 18),
    "first_land_day": (6, 8),
    "second_land_day": (10, 11),
    "expansion_hands": (8, 12),
    "strawberry_cap": (28, 34),
}


def _start_method():
    return "fork" if sys.platform != "win32" else "spawn"


def _init():
    global _AGENT
    os.chdir(ROOT)
    if ROOT not in sys.path:
        sys.path.insert(0, ROOT)
    from src.agent.contracts import RunMode, set_run_mode
    from src.agent.policy import reset_sessions
    from src.agent.policy import agent as a
    _AGENT = a
    set_run_mode(RunMode.LOCAL_DEV)
    reset_sessions()


def _combo_key(combo):
    return json.dumps(combo, sort_keys=True, separators=(",", ":"))


def build_grid():
    keys = ("yarn_branch_animals", "first_land_day", "second_land_day",
            "expansion_hands", "strawberry_cap")
    out = []
    for values in itertools.product(*(AXES[k] for k in keys)):
        yarn, first, second, hands, straw = values
        combo = {
            "yarn_branch_animals": yarn,
            "first_land_day": first,
            "second_land_day": second,
            "expansion_hands": hands,
            "strawberry_pre_cap": straw,
            "strawberry_open_cap": straw,
            "strawberry_full_cap": straw,
            "max_paid_land": 2,
        }
        out.append(combo)
    keys_present = {_combo_key(c) for c in out}
    if _combo_key(PRODUCTION) not in keys_present:
        out.append(dict(PRODUCTION))
    return out


def _terminal(env, seat=0):
    from src.agent.state_parser import GameState

    obs = env.state[seat].observation
    if not isinstance(obs, dict):
        obs = dict(obs)
    state = GameState(obs)
    structs = state.animal_structures()
    occupied = sum(1 for _x, _y, t in structs if t.get("animal"))
    return {
        "reward": float(env.state[seat].reward or 0.0),
        "herd_structures": len(structs),
        "herd_occupied": occupied,
        "yarn_store": "YARN_STORE" in state.unlocked_shops(),
        "quadrants": len(list(state.farm.get("unlocked_quadrants", ["NW"]))),
    }


def _run(job):
    seed, combo = job
    from src.agent import strategy as STRAT
    from src.agent.policy import reset_sessions
    import kaggle_environments

    reset_sessions()
    with STRAT.temporary_overrides(
            layers={"staged_land_expansion": True},
            params_by_layer={"staged_land_expansion": dict(combo)}):
        env = kaggle_environments.make(
            "kaggriculture", configuration={"seed": seed})
        env.run([_AGENT, "pass"])
        metrics = _terminal(env, 0)
    metrics["seed"] = int(seed)
    metrics["combo"] = combo
    return metrics


def _screen_gate(rewards, baseline_by_seed, seeds):
    """Return (ok, reason). All-seed 0.98 + mean/min dual gate."""
    b_rewards = [baseline_by_seed[s] for s in seeds]
    failed = [s for s in seeds if rewards[s] < 0.98 * baseline_by_seed[s]]
    mean_c = statistics.fmean(rewards[s] for s in seeds)
    mean_b = statistics.fmean(b_rewards)
    min_c = min(rewards[s] for s in seeds)
    min_b = min(b_rewards)
    if failed:
        return False, "seed_0.98_fail:%s" % failed
    if mean_c < mean_b:
        return False, "mean_regressed"
    if min_c < 0.98 * min_b:
        return False, "min_0.98_fail"
    return True, "pass"


def _run_confirmation(search_json, output, best_json, top_k):
    cmd = [
        sys.executable, os.path.join(ROOT, "tools", "candidate_confirmation.py"),
        "--search-json", search_json,
        "--mode", "pool",
        "--top-k", str(top_k),
        "--output", output,
        "--best-json", best_json,
    ]
    print("running", " ".join(cmd), flush=True)
    proc = subprocess.run(cmd, cwd=ROOT)
    return proc.returncode


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", default="0,1,2,3,4,5,6,7,8,9,10,11")
    ap.add_argument("--workers", type=int, default=10)
    ap.add_argument("--top-k", type=int, default=8)
    ap.add_argument("--skip-stage2", action="store_true")
    ap.add_argument("--output",
                    default="replay_catalog/references/midgame_search.json")
    args = ap.parse_args()
    os.chdir(ROOT)
    seeds = [int(s) for s in args.seeds.split(",") if s != ""]
    combos = build_grid()
    jobs = [(seed, combo) for combo in combos for seed in seeds]
    method = _start_method()
    workers = max(1, min(args.workers, len(jobs)))
    print(f"combos={len(combos)} jobs={len(jobs)} workers={workers} "
          f"start={method}", flush=True)
    t0 = time.time()
    if workers == 1:
        _init()
        results = [_run(job) for job in jobs]
    else:
        ctx = mp.get_context(method)
        with ctx.Pool(workers, initializer=_init) as pool:
            results = pool.map(_run, jobs)
    dt = time.time() - t0
    print(f"screen {len(results)} games in {dt:.1f}s "
          f"({len(results) / dt:.2f} g/s)", flush=True)

    by_key = {}
    for row in results:
        key = _combo_key(row["combo"])
        by_key.setdefault(key, {"combo": row["combo"], "rows": []})
        by_key[key]["rows"].append(row)
    for entry in by_key.values():
        entry["rows"].sort(key=lambda r: r["seed"])

    prod_key = _combo_key(PRODUCTION)
    if prod_key not in by_key:
        raise SystemExit("production combo missing from grid")
    baseline_by_seed = {r["seed"]: r["reward"] for r in by_key[prod_key]["rows"]}
    base_mean = statistics.fmean(baseline_by_seed[s] for s in seeds)
    base_min = min(baseline_by_seed[s] for s in seeds)

    ranked = []
    survivors = []
    for key, entry in by_key.items():
        rewards = {r["seed"]: r["reward"] for r in entry["rows"]}
        ok, reason = _screen_gate(rewards, baseline_by_seed, seeds)
        mean_r = statistics.fmean(rewards[s] for s in seeds)
        min_r = min(rewards[s] for s in seeds)
        rec = {
            "combo": entry["combo"],
            "mean": round(mean_r, 1),
            "min": round(min_r, 1),
            "dmean": round(mean_r - base_mean, 1),
            "dmin": round(min_r - base_min, 1),
            "mean_occupied": round(statistics.fmean(
                r["herd_occupied"] for r in entry["rows"]), 2),
            "screen_ok": ok,
            "screen_reason": reason,
            "is_production": key == prod_key,
            "rewards": [round(rewards[s], 1) for s in seeds],
        }
        ranked.append(rec)
        if ok and key != prod_key:
            survivors.append({"combo": entry["combo"],
                              "mean": rec["mean"], "min": rec["min"]})
    ranked.sort(key=lambda r: (r["screen_ok"], r["mean"], r["min"]),
                reverse=True)
    survivors.sort(key=lambda r: (r["mean"], r["min"]), reverse=True)

    print(f"production mean={base_mean:.0f} min={base_min:.0f}")
    print(f"screen survivors={len(survivors)} / {len(combos) - 1}")
    for rec in ranked[:12]:
        mark = "SURV" if rec["screen_ok"] and not rec["is_production"] else (
            "PROD" if rec["is_production"] else rec["screen_reason"])
        print(f"  {mark:16} mean={rec['mean']:.0f} min={rec['min']:.0f} "
              f"dmean={rec['dmean']:+.0f} occ={rec['mean_occupied']:.1f} "
              f"{rec['combo']}")

    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)
    search_json = {
        "opponent": "pass",
        "seeds": seeds,
        "workers": workers,
        "start_method": method,
        "seconds": round(dt, 2),
        "baseline": {"mean": round(base_mean, 1), "min": round(base_min, 1),
                     "combo": PRODUCTION},
        "n_combos": len(combos),
        "survivors": survivors,
        "ranked": ranked,
    }
    with open(args.output, "w", encoding="utf-8") as fh:
        json.dump(search_json, fh, indent=2)
    print("wrote", args.output)

    stage2_out = os.path.join(
        os.path.dirname(args.output), "midgame_stage2.json")
    stage2_best = os.path.join(
        os.path.dirname(args.output), "midgame_stage2_best.json")
    stage2_rc = None
    if args.skip_stage2:
        print("skipping stage2")
    elif not survivors:
        print("no screen survivors; stage2 not run")
    else:
        stage2_rc = _run_confirmation(args.output, stage2_out, stage2_best,
                                args.top_k)
        if os.path.exists(stage2_out):
            report = json.load(open(stage2_out, encoding="utf-8"))
            search_json["stage2"] = {
                "n_strictly_better": report.get("n_strictly_better"),
                "best_combo": report.get("best_combo"),
                "baseline": report.get("baseline"),
                "ranked": report.get("ranked"),
            }
            with open(args.output, "w", encoding="utf-8") as fh:
                json.dump(search_json, fh, indent=2)
            print("stage2 STRICTLY_BETTER", report.get("n_strictly_better"),
                  "best", report.get("best_combo"))
    return 0 if stage2_rc in (None, 0) else stage2_rc


if __name__ == "__main__":
    mp.freeze_support()
    raise SystemExit(main())
