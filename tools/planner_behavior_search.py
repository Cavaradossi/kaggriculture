#!/usr/bin/env python3
"""P6/P7/P8 Gate-B search over planner_behavior (EXPERIMENT_HISTORY §16.19.12–16.19.15).

Planner-level knobs (NOT the P0 scheduler-layer behavioral_search search).
Injected only via strategy.temporary_overrides on planner_behavior.
Does not touch params/strategy.json. Not a revival of param_search.py /
herd_sweep.py / run_search_herd.sh.

Usage:
  .venv\\Scripts\\python.exe tools/planner_behavior_search.py --grid p7 --workers 10
"""
from __future__ import annotations

import argparse
import itertools
import json
import math
import multiprocessing as mp
import os
import statistics
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

os.environ.setdefault("PYTHONHASHSEED", "0")

_AGENT = None

HEALTHY_SEED0_REWARD = 128672.0
TRAIN = list(range(12))
HELD = list(range(12, 24))
ALL_SEEDS = TRAIN + HELD

CARE_DAYS = (1, 2, 3)
WHEAT_DAYS = (2, 3, 4)
HERD_THRESH = (10, 12, 14)
CROP_FACTORS = (0.3, 0.5, 0.7)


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


def build_grid_p6():
    coupled = []
    for care_day, wheat_day, thresh, factor in itertools.product(
            CARE_DAYS, WHEAT_DAYS, HERD_THRESH, CROP_FACTORS):
        coupled.append({
            "route_animal_care": True,
            "route_animal_care_day": care_day,
            "early_wheat_priority": True,
            "early_wheat_day": wheat_day,
            "large_herd_redirect": True,
            "large_herd_threshold": thresh,
            "large_herd_crop_factor": factor,
        })
    control = []
    for wheat_day, thresh, factor in itertools.product(
            WHEAT_DAYS, HERD_THRESH, CROP_FACTORS):
        control.append({
            "route_animal_care": False,
            "route_animal_care_day": 3,
            "early_wheat_priority": True,
            "early_wheat_day": wheat_day,
            "large_herd_redirect": True,
            "large_herd_threshold": thresh,
            "large_herd_crop_factor": factor,
        })
    return [(c, "coupled") for c in coupled] + [
        (c, "control_no_care") for c in control]


def build_grid_p7():
    """Axis-1/2 only. large_herd_redirect stays False."""
    out = []
    for care_day, wheat_day in itertools.product(CARE_DAYS, WHEAT_DAYS):
        out.append(({
            "route_animal_care": True,
            "route_animal_care_day": care_day,
            "early_wheat_priority": True,
            "early_wheat_day": wheat_day,
            "large_herd_redirect": False,
        }, "p7_care_wheat"))
    return out


def build_grid_p8():
    """P8 conditional-strategy Gate-B search (EXPERIMENT_HISTORY §16.19.15).

    Axis-1 care routing is gated on an OBSERVABLE state predicate (uncared
    animals) instead of a fixed day window. The OLD fixed window forced care
    onto every seed during opening days and crashed fragile seeds (P6/P7 Gate-B,
    train min ratio 0.8477). Axis-3 large_herd_redirect is already CONDITIONAL in
    code (fires only when uncared animals exist), so we sweep it as the boolean
    True with threshold/factor. early_wheat_priority is held False (= production
    default) so the ONLY swept variable is the care gate; route_animal_care still
    forces the coupled wheat topup whenever it fires. A single mode="day" day=3
    reference reproduces the P7 binding for a like-for-like compare.
    """
    modes = ("uncared", "uncared_herd")
    days = (3, 9)
    herd_variants = [
        False,
        (10, 0.3), (10, 0.5), (12, 0.3), (12, 0.5),
    ]
    out = []
    for mode in modes:
        for day in days:
            for herd in herd_variants:
                combo = {
                    "route_animal_care": True,
                    "route_animal_care_mode": mode,
                    "route_animal_care_day": day,
                    "route_animal_care_herd_min": 8,  # only used by uncared_herd
                    "early_wheat_priority": False,    # production default
                }
                if herd:
                    th, fac = herd
                    combo["large_herd_redirect"] = True
                    combo["large_herd_threshold"] = th
                    combo["large_herd_crop_factor"] = fac
                else:
                    combo["large_herd_redirect"] = False
                out.append((combo, "p8_conditional"))
    # Reference: reproduce the P7 binding (fixed day window) under the new harness
    # for a like-for-like compare vs the conditional gate.
    out.append(({
        "route_animal_care": True,
        "route_animal_care_mode": "day",
        "route_animal_care_day": 3,
        "early_wheat_priority": False,
        "large_herd_redirect": False,
    }, "p8_ref_day"))
    # Control: production alias (every axis OFF).
    out.append(({
        "route_animal_care": False,
        "route_animal_care_day": 3,
        "early_wheat_priority": False,
        "early_wheat_day": 3,
        "large_herd_redirect": False,
    }, "p8_control"))
    return out


def _annotate_collapse(ranked):
    groups = {}
    for rec in ranked:
        sig = tuple(rec["per_seed_reward"])
        groups.setdefault(sig, []).append(rec)
    for recs in groups.values():
        canon = min(recs, key=lambda r: (
            r["params"].get("route_animal_care_day", 99),
            r["params"].get("early_wheat_day", 99),
        ))
        care_days = {r["params"].get("route_animal_care_day") for r in recs}
        wheat_days = {r["params"].get("early_wheat_day") for r in recs}
        if len(wheat_days) > 1 and len(care_days) == 1:
            label = "route_animal_care_day=%s" % canon["params"][
                "route_animal_care_day"]
        else:
            label = _combo_key(canon["params"])
        for rec in recs:
            if rec.get("n_seeds_changed") == 0:
                rec["collapsed_to"] = "baseline"
            else:
                rec["collapsed_to"] = label
            same_care = [
                x for x in ranked
                if x["params"].get("route_animal_care_day")
                == rec["params"].get("route_animal_care_day")
            ]
            rec["wheat_day_null"] = len({
                tuple(x["per_seed_reward"]) for x in same_care
            }) == 1


def wilson_ci(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    denom = 1 + z * z / n
    center = (p + z * z / (2 * n)) / denom
    margin = (z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))) / denom
    return (max(0.0, center - margin), min(1.0, center + margin))


def _run(job):
    seed, combo = job
    from src.agent import strategy as STRAT
    from src.agent.policy import reset_sessions
    import kaggle_environments

    reset_sessions()
    if combo is None:
        ctx = STRAT.temporary_overrides()
    else:
        ctx = STRAT.temporary_overrides(
            layers={"planner_behavior": True},
            params_by_layer={"planner_behavior": dict(combo)},
        )
    with ctx:
        env = kaggle_environments.make(
            "kaggriculture", configuration={"seed": seed})
        env.run([_AGENT, "pass"])
        reward = float(env.state[0].reward or 0.0)
    return {
        "seed": int(seed),
        "combo": combo,
        "reward": reward,
    }


def _run_jobs(jobs, workers):
    method = _start_method()
    n_workers = max(1, min(workers, len(jobs)))
    print(f"jobs={len(jobs)} workers={n_workers} start={method}", flush=True)
    t0 = time.time()
    if n_workers == 1:
        _init()
        results = [_run(job) for job in jobs]
    else:
        ctx = mp.get_context(method)
        results = []
        with ctx.Pool(n_workers, initializer=_init) as pool:
            for i, row in enumerate(pool.imap_unordered(_run, jobs, chunksize=2),
                                    1):
                results.append(row)
                if i % 48 == 0 or i == len(jobs):
                    dt = time.time() - t0
                    print(f"  {i}/{len(jobs)} {i / dt:.2f} g/s", flush=True)
    dt = time.time() - t0
    print(f"finished {len(results)} games in {dt:.1f}s "
          f"({len(results) / max(dt, 1e-9):.2f} g/s)", flush=True)
    return results, method, n_workers, dt


def _by_seed(rows, seeds):
    out = {}
    for r in rows:
        if r["seed"] in seeds:
            out[r["seed"]] = r["reward"]
    return out


def _evaluate(combo, family, rewards, baseline, train, held):
    tr = [rewards[s] for s in train]
    ho = [rewards[s] for s in held]
    btr = [baseline[s] for s in train]
    bho = [baseline[s] for s in held]
    ratios = [rewards[s] / baseline[s] for s in train]
    train_min_ratio = min(ratios)
    stage1 = train_min_ratio >= 0.98
    ho_mean = statistics.fmean(ho)
    ho_min = min(ho)
    b_mean = statistics.fmean(bho)
    b_min = min(bho)
    n_wins = sum(1 for s in held if rewards[s] > baseline[s])
    ci_low, ci_high = wilson_ci(n_wins, len(held))
    stage2 = (stage1
              and ho_min >= b_min
              and ho_mean >= b_mean
              and ci_low > 0.5)
    return {
        "params": combo,
        "family": family,
        "per_seed_reward": [round(rewards[s], 1) for s in ALL_SEEDS],
        "stage1_pass": stage1,
        "stage2_pass": stage2,
        "train_min_ratio": round(train_min_ratio, 6),
        "n_wins_held_out": n_wins,
        "wilson_ci_low": round(ci_low, 6),
        "wilson_ci_high": round(ci_high, 6),
        "mean": round(ho_mean, 1),
        "min": round(ho_min, 1),
        "mean_delta": round(ho_mean - b_mean, 1),
        "min_delta": round(ho_min - b_min, 1),
        "train_mean": round(statistics.fmean(tr), 1),
        "train_min": round(min(tr), 1),
        "train_mean_delta": round(statistics.fmean(tr) - statistics.fmean(btr), 1),
        "n_seeds_changed": sum(1 for s in ALL_SEEDS
                               if rewards[s] != baseline[s]),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--grid", choices=["p6", "p7", "p8"], default="p6")
    ap.add_argument("--workers", type=int, default=10)
    ap.add_argument("--output", default="")
    args = ap.parse_args()
    os.chdir(ROOT)
    if not args.output:
        if args.grid == "p8":
            args.output = "replay_catalog/references/planner_behavior_p8_search.json"
        elif args.grid == "p7":
            args.output = "replay_catalog/references/planner_behavior_p7_search.json"
        else:
            args.output = "replay_catalog/references/planner_behavior_search.json"

    if args.grid == "p8":
        combos = build_grid_p8()
    elif args.grid == "p7":
        combos = build_grid_p7()
    else:
        combos = build_grid_p6()
    print(f"grid={args.grid} combos={len(combos)} seeds={ALL_SEEDS}",
          flush=True)

    base_jobs = [(s, None) for s in ALL_SEEDS]
    combo_jobs = [(s, c) for c, _fam in combos for s in ALL_SEEDS]
    base_rows, method, workers, dt_base = _run_jobs(base_jobs, args.workers)
    baseline = _by_seed(base_rows, ALL_SEEDS)
    missing = [s for s in ALL_SEEDS if s not in baseline]
    if missing:
        raise SystemExit("baseline missing seeds %s" % missing)
    if baseline[0] != HEALTHY_SEED0_REWARD:
        raise SystemExit(
            "Gate A broken: seed0 baseline %s != %s"
            % (baseline[0], HEALTHY_SEED0_REWARD))
    print(f"baseline seed0={baseline[0]} train_mean="
          f"{statistics.fmean(baseline[s] for s in TRAIN):.1f} "
          f"held_mean={statistics.fmean(baseline[s] for s in HELD):.1f}",
          flush=True)

    combo_rows, _, _, dt_combo = _run_jobs(combo_jobs, args.workers)
    by_key = {}
    for row in combo_rows:
        key = _combo_key(row["combo"])
        by_key.setdefault(key, []).append(row)

    ranked = []
    for combo, family in combos:
        key = _combo_key(combo)
        rewards = _by_seed(by_key[key], ALL_SEEDS)
        miss = [s for s in ALL_SEEDS if s not in rewards]
        if miss:
            raise SystemExit("combo %s missing seeds %s" % (combo, miss))
        ranked.append(_evaluate(combo, family, rewards, baseline, TRAIN, HELD))

    ranked.sort(key=lambda r: (
        r["stage2_pass"], r["stage1_pass"], r["wilson_ci_low"],
        r["mean_delta"], r["min_delta"], r["train_min_ratio"],
    ), reverse=True)
    _annotate_collapse(ranked)
    survivors = [r for r in ranked if r["stage2_pass"]]
    stage1_n = sum(1 for r in ranked if r["stage1_pass"])

    print(f"stage1 pass {stage1_n}/{len(ranked)}")
    print(f"stage2 survivors {len(survivors)}/{len(ranked)}")
    print(f"{'family':<16} {'s1':>4} {'s2':>4} {'ci_low':>7} "
          f"{'dmean':>8} {'dmin':>8} {'ratio':>8} params")
    for rec in ranked[:15]:
        p = rec["params"]
        if args.grid == "p8":
            herd = p.get("large_herd_redirect", False)
            herd_s = (
                f"{herd}/{p.get('large_herd_threshold')}/"
                f"{p.get('large_herd_crop_factor')}"
                if herd else str(herd)
            )
            param_s = (
                f"mode={p.get('route_animal_care_mode', '-')} "
                f"day={p.get('route_animal_care_day')} "
                f"herd={herd_s}"
            )
        else:
            param_s = (
                f"care={p['route_animal_care']}/{p['route_animal_care_day']} "
                f"w={p.get('early_wheat_day')} "
                f"herd={p.get('large_herd_redirect', False)}"
            )
        print(f"{rec['family']:<16} {str(rec['stage1_pass']):>4} "
              f"{str(rec['stage2_pass']):>4} {rec['wilson_ci_low']:>7.3f} "
              f"{rec['mean_delta']:>+8.0f} {rec['min_delta']:>+8.0f} "
              f"{rec['train_min_ratio']:>8.4f} "
              f"{param_s} -> {rec.get('collapsed_to')}")

    payload = {
        "layer": "planner_behavior",
        "opponent": "pass",
        "train_seeds": TRAIN,
        "held_out_seeds": HELD,
        "workers": workers,
        "start_method": method,
        "seconds": round(dt_base + dt_combo, 2),
        "n_combos": len(ranked),
        "grid": args.grid,
        "note": (
            "P8 planner-level conditional-strategy search. Axis-1 care routing "
            "gated on observable upkeep backlog (route_animal_care_mode in "
            "{uncared, uncared_herd}); Axis-3 large_herd_redirect already "
            "conditional in code. early_wheat_priority held False (production "
            "default) so the only swept variable is the care gate. Not "
            "param_search.py. Stage1 = min_s reward[s]/baseline[s] >= 0.98 on "
            "seeds 0-11. Stage2 = held-out 12-23 mean/min non-regression AND "
            "Wilson ci_low of P(combo>baseline) > 0.5."
            if args.grid == "p8" else
            "planner-level search. Not param_search.py. "
            "Stage1 = min_s reward[s]/baseline[s] >= 0.98 on seeds 0-11. "
            "Stage2 = held-out 12-23 mean/min non-regression AND Wilson "
            "ci_low of P(combo>baseline) > 0.5. "
            "P7: large_herd_redirect=False; 9 cells care_day x wheat_day."
            if args.grid == "p7" else
            "P6 planner-level search. Axes 1-3 ON (81) plus "
            "route_animal_care=False control (27). Not param_search.py. "
            "Stage1 = min_s reward[s]/baseline[s] >= 0.98 on seeds 0-11. "
            "Stage2 = held-out 12-23 mean/min non-regression AND Wilson "
            "ci_low of P(combo>baseline) > 0.5."
        ),
        "baseline": {
            "per_seed_reward": [round(baseline[s], 1) for s in ALL_SEEDS],
            "train_mean": round(statistics.fmean(baseline[s] for s in TRAIN), 1),
            "train_min": round(min(baseline[s] for s in TRAIN), 1),
            "held_out_mean": round(statistics.fmean(baseline[s] for s in HELD), 1),
            "held_out_min": round(min(baseline[s] for s in HELD), 1),
            "seed0": baseline[0],
        },
        "n_stage1_pass": stage1_n,
        "n_stage2_pass": len(survivors),
        "survivors": survivors,
        "ranked": ranked,
    }
    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)
    with open(args.output, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=2)
    print("wrote", args.output)
    print("SURVIVORS", len(survivors))
    return 0


if __name__ == "__main__":
    mp.freeze_support()
    raise SystemExit(main())
