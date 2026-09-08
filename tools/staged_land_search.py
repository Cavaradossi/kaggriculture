#!/usr/bin/env python3
"""P9 Gate-B search over the JOINT STRATEGIC OPTION (EXPERIMENT_HISTORY §16.19.17).

Joint option = staged_land_expansion (land timing + crew scaling + animal ramp) ACTIVATED
TOGETHER WITH ROUTE-ZONE-001 (routing_mode "zone"). In production
(params/strategy.json) staged_land_expansion is ALREADY ON (line 7) but routing_mode is
"hungarian", so route_zone is dormant -- §16.6 says the neutral land-expansion
only turns positive when route_zone + crew scaling are added. This is the
distillation charter's "strategic-decision granularity" lever (land timing /
livestock targets / crew), distinct from the micro-behavior planner_behavior
layer that P4-P8 exhausted (0 survivors).

Injected ONLY via strategy.temporary_overrides(routing=, layers=,
params_by_layer=). Does NOT touch params/strategy.json. Not a revival of
param_search.py / herd_sweep.py / run_search_herd.sh.

Usage:
  .venv\\Scripts\\python.exe tools\\staged_cap2_search.py --workers 10
"""
from __future__ import annotations

import argparse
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


def _combo_key(spec):
    return json.dumps(spec, sort_keys=True, separators=(",", ":"))


def build_grid_p9():
    """Bounded diagnostic-first sweep of the joint strategic option.

    Control = pure production (routing hungarian, staged_land_expansion ON, route_zone
    dormant). Every other combo activates route_zone (routing='zone') and varies
    ONE facet at a time so we can localise what (if anything) lifts fragile seeds
    over the 0.98 floor. ~12 combos.
    """
    ZONE_DEF = {"zone_penalty": 6, "shed_penalty": 4}
    out = []
    # 1) pure route_zone activation on top of production
    out.append(({
        "routing": "zone",
        "layers": {"staged_land_expansion": True, "route_zone": True},
        "params": {"route_zone": dict(ZONE_DEF)},
    }, "p9_rz_on"))
    # 2) route_zone penalty sweep (routing zone)
    for zp in (4, 8):
        for sp in (2, 6):
            out.append(({
                "routing": "zone",
                "layers": {"staged_land_expansion": True, "route_zone": True},
                "params": {"route_zone": {"zone_penalty": zp, "shed_penalty": sp}},
            }, "p9_rz_pen"))
    # 3) crew scaling (expansion_hands) -- the §16.6 second required piece
    for h in (8, 10, 14):
        out.append(({
            "routing": "zone",
            "layers": {"staged_land_expansion": True, "route_zone": True},
            "params": {"staged_land_expansion": {"expansion_hands": h}},
        }, "p9_crew"))
    # 4) land timing (second_land_day)
    for d in (9, 10):
        out.append(({
            "routing": "zone",
            "layers": {"staged_land_expansion": True, "route_zone": True},
            "params": {"staged_land_expansion": {"second_land_day": d}},
        }, "p9_land"))
    # 5) cohort discipline reference
    out.append(({
        "routing": "zone",
        "layers": {"staged_land_expansion": True, "route_zone": True},
        "params": {"staged_land_expansion": {"cohort_control": True}},
    }, "p9_cohort"))
    # 6) joint best-guess (all pieces at §16.6-prescribed values)
    out.append(({
        "routing": "zone",
        "layers": {"staged_land_expansion": True, "route_zone": True},
        "params": {
            "route_zone": {"zone_penalty": 4, "shed_penalty": 4},
            "staged_land_expansion": {"expansion_hands": 12, "second_land_day": 10},
        },
    }, "p9_joint"))
    return out


def wilson_ci(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    denom = 1 + z * z / n
    center = (p + z * z / (2 * n)) / denom
    margin = (z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))) / denom
    return (max(0.0, center - margin), min(1.0, center + margin))


def _run(job):
    seed, spec = job
    from src.agent import strategy as STRAT
    from src.agent.policy import reset_sessions
    import kaggle_environments

    reset_sessions()
    if spec is None:
        # pure production baseline (routing hungarian, staged_land_expansion ON, rz dormant)
        ctx = STRAT.temporary_overrides()
    else:
        ctx = STRAT.temporary_overrides(
            routing=spec.get("routing"),
            layers=spec.get("layers"),
            params_by_layer=spec.get("params"),
        )
    with ctx:
        env = kaggle_environments.make(
            "kaggriculture", configuration={"seed": seed})
        env.run([_AGENT, "pass"])
        reward = float(env.state[0].reward or 0.0)
    return {
        "seed": int(seed),
        "spec": spec,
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


def _spec_label(spec):
    if spec is None:
        return "CONTROL(prod: hungarian, staged ON, rz dormant)"
    parts = ["rz=%s" % spec.get("routing")]
    p = spec.get("params", {})
    rz = p.get("route_zone")
    if rz:
        parts.append("zp=%s sp=%s" % (rz.get("zone_penalty"), rz.get("shed_penalty")))
    sc = p.get("staged_land_expansion")
    if sc:
        for k in ("expansion_hands", "second_land_day", "cohort_control"):
            if k in sc:
                parts.append("%s=%s" % (k, sc[k]))
    return " ".join(parts)


def _evaluate(spec, family, rewards, baseline, train, held):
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
        "params": spec,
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
    ap.add_argument("--workers", type=int, default=10)
    ap.add_argument("--output", default="")
    args = ap.parse_args()
    os.chdir(ROOT)
    if not args.output:
        args.output = "replay_catalog/references/staged_cap2_p9_search.json"

    combos = build_grid_p9()
    print(f"grid=p9 combos={len(combos)} seeds={ALL_SEEDS}", flush=True)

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
        key = _combo_key(row["spec"])
        by_key.setdefault(key, []).append(row)

    ranked = []
    for spec, family in combos:
        key = _combo_key(spec)
        rewards = _by_seed(by_key[key], ALL_SEEDS)
        miss = [s for s in ALL_SEEDS if s not in rewards]
        if miss:
            raise SystemExit("combo %s missing seeds %s" % (spec, miss))
        ranked.append(_evaluate(spec, family, rewards, baseline, TRAIN, HELD))

    ranked.sort(key=lambda r: (
        r["stage2_pass"], r["stage1_pass"], r["wilson_ci_low"],
        r["mean_delta"], r["min_delta"], r["train_min_ratio"],
    ), reverse=True)
    survivors = [r for r in ranked if r["stage2_pass"]]
    stage1_n = sum(1 for r in ranked if r["stage1_pass"])

    print(f"stage1 pass {stage1_n}/{len(ranked)}")
    print(f"stage2 survivors {len(survivors)}/{len(ranked)}")
    print(f"{'family':<12} {'s1':>4} {'s2':>4} {'ci_low':>7} "
          f"{'dmean':>8} {'dmin':>8} {'ratio':>8} spec")
    for rec in ranked[:20]:
        print(f"{rec['family']:<12} {str(rec['stage1_pass']):>4} "
              f"{str(rec['stage2_pass']):>4} {rec['wilson_ci_low']:>7.3f} "
              f"{rec['mean_delta']:>+8.0f} {rec['min_delta']:>+8.0f} "
              f"{rec['train_min_ratio']:>8.4f} "
              f"{_spec_label(rec['params'])}")

    payload = {
        "layer": "joint_strategic_option",
        "opponent": "pass",
        "train_seeds": TRAIN,
        "held_out_seeds": HELD,
        "workers": workers,
        "start_method": method,
        "seconds": round(dt_base + dt_combo, 2),
        "n_combos": len(ranked),
        "grid": "p9",
        "note": (
            "P9 joint strategic-option Gate-B search (EXPERIMENT_HISTORY §16.19.17). "
            "Activates ROUTE-ZONE-001 (routing='zone'; production is 'hungarian' "
            "so route_zone is dormant) jointly with staged_land_expansion land/crew/cohort "
            "timing. staged_land_expansion is ALREADY ON in production strategy.json -- the "
            "novel lever is route_zone activation + the §16.6 joint option. "
            "Injected only via temporary_overrides; strategy.json untouched. "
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
