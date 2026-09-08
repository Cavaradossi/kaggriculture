#!/usr/bin/env python3
"""Correct yarn-branch herd lever probe (EXPERIMENT_HISTORY 16.18.1 OPEN).

The retired ``herd_sweep.py`` read the wrong observation field and reported
herd=0. This tool does not revive that scanner. It injects
``yarn_branch_animals`` in memory via ``strategy.temporary_overrides`` and
counts terminal COOP/PASTURE tiles with ``GameState.animal_structures()``,
plus occupied animals (``tile['animal']``) as a sanity check.

Usage:
  .venv\\Scripts\\python.exe tools/herd_lever.py --seeds 0,1,2,3,4,5,6,7,8,9,10,11 --workers 10
"""
from __future__ import annotations

import argparse
import json
import multiprocessing as mp
import os
import statistics
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

os.environ.setdefault("PYTHONHASHSEED", "0")

YARN_GRID = (12, 14, 16, 18)
_AGENT = None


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


def _as_obs(raw):
    if isinstance(raw, dict):
        return raw
    try:
        return dict(raw)
    except Exception:
        return raw


def _terminal_metrics(env, seat=0):
    from src.agent.state_parser import GameState

    obs = _as_obs(env.state[seat].observation)
    state = GameState(obs)
    structs = state.animal_structures()
    occupied = []
    species = {}
    kinds = {}
    for _x, _y, tile in structs:
        kind = tile.get("kind")
        kinds[kind] = kinds.get(kind, 0) + 1
        animal = tile.get("animal")
        if animal:
            occupied.append(animal)
            species[animal] = species.get(animal, 0) + 1
    shops = state.unlocked_shops()
    return {
        "reward": float(env.state[seat].reward or 0.0),
        "herd_structures": len(structs),
        "herd_occupied": len(occupied),
        "species": species,
        "kinds": kinds,
        "yarn_store": "YARN_STORE" in shops,
        "shops": shops,
        "hands": state.hand_count(),
        "quadrants": len(list(state.farm.get("unlocked_quadrants", ["NW"]))),
        "money": state.money(),
    }


def _run(job):
    seed, yarn_n = job
    from src.agent import strategy as STRAT
    from src.agent.policy import reset_sessions
    import kaggle_environments

    reset_sessions()
    with STRAT.temporary_overrides(
            layers={"staged_land_expansion": True},
            params_by_layer={"staged_land_expansion": {
                "yarn_branch_animals": int(yarn_n),
                "max_paid_land": 2,
            }}):
        env = kaggle_environments.make(
            "kaggriculture", configuration={"seed": seed})
        env.run([_AGENT, "pass"])
        metrics = _terminal_metrics(env, 0)
    metrics["seed"] = int(seed)
    metrics["yarn_branch_animals"] = int(yarn_n)
    return metrics


def _summarize(rows, baseline_by_seed=None):
    rewards = [r["reward"] for r in rows]
    structs = [r["herd_structures"] for r in rows]
    occ = [r["herd_occupied"] for r in rows]
    yarn_frac = sum(1 for r in rows if r["yarn_store"]) / len(rows)
    per_seed_ok = None
    if baseline_by_seed is not None:
        per_seed_ok = []
        for r in rows:
            base = baseline_by_seed[r["seed"]]
            per_seed_ok.append(r["reward"] >= 0.98 * base)
    return {
        "n": len(rows),
        "mean_reward": round(statistics.fmean(rewards), 1),
        "min_reward": round(min(rewards), 1),
        "max_reward": round(max(rewards), 1),
        "mean_structures": round(statistics.fmean(structs), 2),
        "min_structures": min(structs),
        "max_structures": max(structs),
        "mean_occupied": round(statistics.fmean(occ), 2),
        "min_occupied": min(occ),
        "max_occupied": max(occ),
        "yarn_frac": round(yarn_frac, 3),
        "per_seed_ge_0_98_baseline": (
            None if per_seed_ok is None else all(per_seed_ok)
        ),
        "n_seeds_ge_0_98_baseline": (
            None if per_seed_ok is None else sum(per_seed_ok)
        ),
        "failed_seeds": (
            None if per_seed_ok is None else
            [r["seed"] for r, ok in zip(rows, per_seed_ok) if not ok]
        ),
        "rewards": [round(x, 1) for x in rewards],
        "structures": structs,
        "occupied": occ,
        "rows": rows,
    }


def _g1_table(by_yarn, seeds, yarn_vals):
    """Per-seed herd↔balance table (G1 intervention evidence)."""
    out = []
    for seed in seeds:
        rec = {"seed": seed}
        for n in yarn_vals:
            row = next(r for r in by_yarn[n] if r["seed"] == seed)
            rec["y%d_structures" % n] = row["herd_structures"]
            rec["y%d_occupied" % n] = row["herd_occupied"]
            rec["y%d_balance" % n] = round(row["reward"], 1)
            rec["y%d_yarn_store" % n] = row["yarn_store"]
        rec["structures_moved"] = (
            rec["y%d_structures" % yarn_vals[0]]
            != rec["y%d_structures" % yarn_vals[-1]]
        )
        rec["occupied_moved"] = (
            rec["y%d_occupied" % yarn_vals[0]]
            != rec["y%d_occupied" % yarn_vals[-1]]
        )
        out.append(rec)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", default="0,1,2,3,4,5,6,7,8,9,10,11",
                    help="screen seeds")
    ap.add_argument("--held-out-seeds", default="",
                    help="held-out seeds, summarized separately vs own baseline")
    ap.add_argument("--yarn", default="12,14,16,18")
    ap.add_argument("--workers", type=int, default=10)
    ap.add_argument("--output",
                    default="replay_catalog/references/herd_lever.json")
    args = ap.parse_args()
    os.chdir(ROOT)
    screen_seeds = [int(s) for s in args.seeds.split(",") if s != ""]
    held_seeds = [int(s) for s in args.held_out_seeds.split(",") if s != ""]
    yarn_vals = [int(s) for s in args.yarn.split(",") if s != ""]
    all_seeds = list(dict.fromkeys(screen_seeds + held_seeds))
    jobs = [(seed, yarn_n) for yarn_n in yarn_vals for seed in all_seeds]
    method = _start_method()
    workers = max(1, min(args.workers, len(jobs)))
    print(f"jobs={len(jobs)} workers={workers} start={method} "
          f"yarn={yarn_vals} screen={screen_seeds} held_out={held_seeds}",
          flush=True)
    t0 = time.time()
    if workers == 1:
        _init()
        results = [_run(job) for job in jobs]
    else:
        ctx = mp.get_context(method)
        with ctx.Pool(workers, initializer=_init) as pool:
            results = pool.map(_run, jobs)
    dt = time.time() - t0
    print(f"finished {len(results)} games in {dt:.1f}s "
          f"({len(results) / dt:.2f} g/s)", flush=True)

    def _pack(seed_list, label):
        by_yarn = {n: [] for n in yarn_vals}
        for row in results:
            if row["seed"] in seed_list:
                by_yarn[row["yarn_branch_animals"]].append(row)
        for n in yarn_vals:
            by_yarn[n].sort(key=lambda r: r["seed"])
        baseline_n = 18 if 18 in by_yarn else yarn_vals[-1]
        baseline_by_seed = {r["seed"]: r["reward"] for r in by_yarn[baseline_n]}
        summaries = {str(n): _summarize(by_yarn[n], baseline_by_seed)
                     for n in yarn_vals}
        print(f"== {label} seeds={seed_list} ==")
        print(f"{'yarn':>6} {'mean_bal':>10} {'min_bal':>10} {'dmean':>8} "
              f"{'mean_st':>8} {'mean_occ':>8} {'yarn%':>6} {'min>=0.98':>10}")
        base_mean = summaries[str(baseline_n)]["mean_reward"]
        for n in yarn_vals:
            s = summaries[str(n)]
            dmean = s["mean_reward"] - base_mean
            gate = s["per_seed_ge_0_98_baseline"]
            print(f"{n:>6} {s['mean_reward']:>10.0f} {s['min_reward']:>10.0f} "
                  f"{dmean:>+8.0f} {s['mean_structures']:>8.2f} "
                  f"{s['mean_occupied']:>8.2f} {100 * s['yarn_frac']:>5.0f}% "
                  f"{str(gate):>10} fail={s['failed_seeds']}")
        return {
            "seeds": seed_list,
            "baseline_yarn_branch_animals": baseline_n,
            "g1_table": _g1_table(by_yarn, seed_list, yarn_vals),
            "summaries": summaries,
        }

    screen = _pack(screen_seeds, "screen")
    held = _pack(held_seeds, "held_out") if held_seeds else None
    payload = {
        "opponent": "pass",
        "yarn_grid": yarn_vals,
        "workers": workers,
        "start_method": method,
        "seconds": round(dt, 2),
        "metric": (
            "GameState.animal_structures() counts COOP/PASTURE tiles; "
            "herd_occupied counts those with tile['animal'] set"
        ),
        "screen": screen,
        "held_out": held,
        "note": (
            "Primary herd metric is GameState.animal_structures() "
            "(COOP/PASTURE tiles). herd_occupied counts tiles with animal set. "
            "yarn_branch_animals only binds after day 12 on the yarn shop "
            "branch; day 11 still targets 14, and targets never shrink. "
            "Screen and held-out each pair against yarn=18 on the SAME seed list."
        ),
    }
    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)
    with open(args.output, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=2)
    print("wrote", args.output)
    return 0


if __name__ == "__main__":
    mp.freeze_support()
    raise SystemExit(main())
