#!/usr/bin/env python3
"""P1 search over the three graph-mined behavioral axes (EXPERIMENT_HISTORY §16.19.7).

Axes (behavioral_search layer only -- not production params):
  open_care / open_care_day
  early_wheat_procure / early_wheat_day
  large_herd_rebalance / large_herd_threshold

This is not a revival of param_search.py / herd_sweep.py / run_search_herd.sh.
Combos are injected via strategy.temporary_overrides on behavioral_search.

Two-stage filter, both required:
  1. vs-PASS screen on TRAIN then HELD-OUT: every seed >= 0.98 x that seed's
     production baseline, mean not worse, min >= 0.98 x baseline min.
  2. tools/candidate_confirmation.py --mode pool --layer behavioral_search
     STRICTLY_BETTER (Wilson ci_low>0.5 and mean/min non-regression).

Grid is singles (on/off + each threshold), not the full factorial. Pairwise
only if two or more axes pass both vs-PASS splits.

Usage:
  .venv\\Scripts\\python.exe tools/behavioral_search.py --workers 10
"""
from __future__ import annotations

import argparse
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

BASELINE = {
    "open_care": False,
    "open_care_day": 1,
    "early_wheat_procure": False,
    "early_wheat_day": 3,
    "large_herd_rebalance": False,
    "large_herd_threshold": 12,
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


def _axis_of(combo):
    flags = []
    if combo.get("open_care"):
        flags.append("open_care")
    if combo.get("early_wheat_procure"):
        flags.append("early_wheat_procure")
    if combo.get("large_herd_rebalance"):
        flags.append("large_herd_rebalance")
    return "+".join(flags) or "baseline"


def build_singles():
    out = [dict(BASELINE)]
    for day in (1, 2):
        c = dict(BASELINE)
        c["open_care"] = True
        c["open_care_day"] = day
        out.append(c)
    for day in (2, 3, 4):
        c = dict(BASELINE)
        c["early_wheat_procure"] = True
        c["early_wheat_day"] = day
        out.append(c)
    for thresh in (10, 12, 14):
        c = dict(BASELINE)
        c["large_herd_rebalance"] = True
        c["large_herd_threshold"] = thresh
        out.append(c)
    return out


def _merge_axes(a, b):
    c = dict(BASELINE)
    for src in (a, b):
        if src.get("open_care"):
            c["open_care"] = True
            c["open_care_day"] = src["open_care_day"]
        if src.get("early_wheat_procure"):
            c["early_wheat_procure"] = True
            c["early_wheat_day"] = src["early_wheat_day"]
        if src.get("large_herd_rebalance"):
            c["large_herd_rebalance"] = True
            c["large_herd_threshold"] = src["large_herd_threshold"]
    return c


def _run(job):
    seed, combo = job
    from src.agent import strategy as STRAT
    from src.agent.policy import reset_sessions
    import kaggle_environments

    reset_sessions()
    with STRAT.temporary_overrides(
            layers={"behavioral_search": True},
            params_by_layer={"behavioral_search": dict(combo)}):
        env = kaggle_environments.make(
            "kaggriculture", configuration={"seed": seed})
        env.run([_AGENT, "pass"])
        reward = float(env.state[0].reward or 0.0)
    return {"seed": int(seed), "combo": combo, "reward": reward}


def _screen_gate(rewards, baseline_by_seed, seeds):
    b_rewards = [baseline_by_seed[s] for s in seeds]
    failed = [s for s in seeds if rewards[s] < 0.98 * baseline_by_seed[s]]
    mean_c = statistics.fmean(rewards[s] for s in seeds)
    mean_b = statistics.fmean(b_rewards)
    min_c = min(rewards[s] for s in seeds)
    min_b = min(b_rewards)
    changed = [s for s in seeds if rewards[s] != baseline_by_seed[s]]
    per_seed = len(failed) == 0
    if failed:
        reason = "seed_0.98_fail:%s" % failed
    elif mean_c < mean_b:
        reason = "mean_regressed"
    elif min_c < 0.98 * min_b:
        reason = "min_0.98_fail"
    else:
        reason = "pass"
    ok = per_seed and mean_c >= mean_b and min_c >= 0.98 * min_b
    return {
        "per_seed_ge_0.98": per_seed,
        "failed_seeds": failed,
        "changed_seeds": changed,
        "n_seeds_changed": len(changed),
        "mean": round(mean_c, 1),
        "min": round(min_c, 1),
        "dmean": round(mean_c - mean_b, 1),
        "dmin": round(min_c - min_b, 1),
        "screen_ok": ok,
        "screen_reason": reason,
        "rewards": [round(rewards[s], 1) for s in seeds],
    }


def _summarize_combos(results, combos, train_seeds, held_seeds):
    by_key = {}
    for row in results:
        key = _combo_key(row["combo"])
        by_key.setdefault(key, {"combo": row["combo"], "rows": []})
        by_key[key]["rows"].append(row)
    for entry in by_key.values():
        entry["rows"].sort(key=lambda r: r["seed"])

    base_key = _combo_key(BASELINE)
    if base_key not in by_key:
        raise SystemExit("baseline combo missing")

    def _by_seed(entry, seeds):
        return {r["seed"]: r["reward"] for r in entry["rows"]
                if r["seed"] in seeds}

    train_base = _by_seed(by_key[base_key], train_seeds)
    held_base = _by_seed(by_key[base_key], held_seeds)
    ranked = []
    for combo in combos:
        key = _combo_key(combo)
        entry = by_key[key]
        train = _screen_gate(_by_seed(entry, train_seeds), train_base,
                             train_seeds)
        held = _screen_gate(_by_seed(entry, held_seeds), held_base, held_seeds)
        dual_ok = (train["screen_ok"] and held["screen_ok"]
                   and key != base_key
                   and (train["n_seeds_changed"] + held["n_seeds_changed"]) > 0)
        if (key != base_key
                and train["n_seeds_changed"] == 0
                and held["n_seeds_changed"] == 0):
            train["screen_reason"] = "null_alias"
            held["screen_reason"] = "null_alias"
        ranked.append({
            "combo": combo,
            "axis": _axis_of(combo),
            "is_baseline": key == base_key,
            "train": train,
            "held_out": held,
            "dual_ok": dual_ok,
            "h2h_ci_low": None,
            "n_strictly_better": 0,
            "stage2_verdict": None,
        })
    ranked.sort(key=lambda r: (
        r["dual_ok"], r["train"]["screen_ok"], r["held_out"]["screen_ok"],
        r["train"]["mean"], r["train"]["min"],
    ), reverse=True)
    return ranked, train_base, held_base


def _run_jobs(combos, seeds, workers):
    jobs = [(seed, combo) for combo in combos for seed in seeds]
    method = _start_method()
    n_workers = max(1, min(workers, len(jobs)))
    print(f"combos={len(combos)} jobs={len(jobs)} workers={n_workers} "
          f"start={method}", flush=True)
    t0 = time.time()
    if n_workers == 1:
        _init()
        results = [_run(job) for job in jobs]
    else:
        ctx = mp.get_context(method)
        with ctx.Pool(n_workers, initializer=_init) as pool:
            results = pool.map(_run, jobs)
    dt = time.time() - t0
    print(f"finished {len(results)} games in {dt:.1f}s "
          f"({len(results) / dt:.2f} g/s)", flush=True)
    return results, method, n_workers, dt


def _best_passing_by_axis(ranked):
    best = {}
    for rec in ranked:
        if rec["is_baseline"] or not rec["dual_ok"]:
            continue
        axis = rec["axis"]
        if "+" in axis:
            continue
        prev = best.get(axis)
        if prev is None or (rec["train"]["mean"], rec["train"]["min"]) > (
                prev["train"]["mean"], prev["train"]["min"]):
            best[axis] = rec
    return best


def _axis_verdicts(ranked):
    out = {}
    for axis in ("open_care", "early_wheat_procure", "large_herd_rebalance"):
        rows = [r for r in ranked if r["axis"] == axis]
        if not rows:
            out[axis] = {"verdict": "not_run", "reason": "no singles"}
            continue
        n_changed = sum(r["train"]["n_seeds_changed"]
                        + r["held_out"]["n_seeds_changed"] for r in rows)
        dual = [r for r in rows if r["dual_ok"]]
        sb = [r for r in dual
              if r.get("stage2_verdict") == "STRICTLY_BETTER"]
        if n_changed == 0:
            out[axis] = {
                "verdict": "falsified_no_signal",
                "reason": "reward vector identical to baseline on train+held-out",
            }
        elif sb:
            out[axis] = {
                "verdict": "strictly_better",
                "n_strictly_better": len(sb),
                "best_combo": sb[0]["combo"],
                "h2h_ci_low": sb[0].get("h2h_ci_low"),
            }
        elif dual:
            out[axis] = {
                "verdict": "dual_screen_pass",
                "n_dual_ok": len(dual),
                "best_combo": dual[0]["combo"],
                "h2h_ci_low": dual[0].get("h2h_ci_low"),
                "stage2_verdict": dual[0].get("stage2_verdict"),
            }
        else:
            fails = sorted({s for r in rows for s in (
                r["train"]["failed_seeds"] + r["held_out"]["failed_seeds"])})
            out[axis] = {
                "verdict": "not_robust",
                "reason": "knob moved some seeds but per_seed_ge_0.98 failed",
                "failed_seeds": fails,
            }
    return out


def _run_confirmation(search_json, output, best_json, top_k):
    cmd = [
        sys.executable, os.path.join(ROOT, "tools", "candidate_confirmation.py"),
        "--search-json", search_json,
        "--mode", "pool",
        "--layer", "behavioral_search",
        "--top-k", str(top_k),
        "--output", output,
        "--best-json", best_json,
    ]
    print("running", " ".join(cmd), flush=True)
    proc = subprocess.run(cmd, cwd=ROOT)
    return proc.returncode


def _print_ranked(ranked):
    print(f"{'axis':<28} {'tr_ok':>6} {'ho_ok':>6} {'tr_mean':>9} "
          f"{'tr_min':>8} {'dmean':>8} {'chg':>4} reason")
    for rec in ranked:
        tr, ho = rec["train"], rec["held_out"]
        print(f"{rec['axis']:<28} {str(tr['screen_ok']):>6} "
              f"{str(ho['screen_ok']):>6} {tr['mean']:>9.0f} "
              f"{tr['min']:>8.0f} {tr['dmean']:>+8.0f} "
              f"{tr['n_seeds_changed']:>4} {tr['screen_reason']}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", default="0,1,2,3,4,5,6,7,8,9,10,11",
                    help="train seeds")
    ap.add_argument("--held-out-seeds",
                    default="12,13,14,15,16,17,18,19,20,21,22,23")
    ap.add_argument("--workers", type=int, default=10)
    ap.add_argument("--top-k", type=int, default=8)
    ap.add_argument("--skip-stage2", action="store_true")
    ap.add_argument("--output",
                    default="replay_catalog/references/behavioral_search.json")
    args = ap.parse_args()
    os.chdir(ROOT)
    train_seeds = [int(s) for s in args.seeds.split(",") if s != ""]
    held_seeds = [int(s) for s in args.held_out_seeds.split(",") if s != ""]
    all_seeds = list(dict.fromkeys(train_seeds + held_seeds))
    combos = build_singles()
    results, method, workers, dt = _run_jobs(combos, all_seeds, args.workers)
    ranked, train_base, held_base = _summarize_combos(
        results, combos, train_seeds, held_seeds)

    best_axes = _best_passing_by_axis(ranked)
    pair_combos = []
    axes = list(best_axes.keys())
    if len(axes) >= 2:
        print("pairwise expansion: %s" % axes, flush=True)
        seen = {_combo_key(c) for c in combos}
        for i, a in enumerate(axes):
            for b in axes[i + 1:]:
                merged = _merge_axes(best_axes[a]["combo"],
                                     best_axes[b]["combo"])
                key = _combo_key(merged)
                if key not in seen:
                    pair_combos.append(merged)
                    seen.add(key)
        if pair_combos:
            extra, _, _, extra_dt = _run_jobs(
                pair_combos, all_seeds, args.workers)
            dt += extra_dt
            results.extend(extra)
            combos.extend(pair_combos)
            ranked, train_base, held_base = _summarize_combos(
                results, combos, train_seeds, held_seeds)

    _print_ranked(ranked)
    survivors = [{"combo": r["combo"], "mean": r["train"]["mean"],
                  "min": r["train"]["min"]}
                 for r in ranked if r["dual_ok"]]
    payload = {
        "layer": "behavioral_search",
        "opponent": "pass",
        "train_seeds": train_seeds,
        "held_out_seeds": held_seeds,
        "workers": workers,
        "start_method": method,
        "seconds": round(dt, 2),
        "n_combos": len(combos),
        "note": (
            "Singles only (3 axes x thresholds), not full factorial. "
            "Pairwise only if >=2 axes pass both vs-PASS splits. "
            "Not param_search.py / herd_sweep.py."
        ),
        "baseline": {
            "train_mean": round(statistics.fmean(train_base[s]
                                                 for s in train_seeds), 1),
            "train_min": round(min(train_base[s] for s in train_seeds), 1),
            "held_out_mean": round(statistics.fmean(held_base[s]
                                                    for s in held_seeds), 1),
            "held_out_min": round(min(held_base[s] for s in held_seeds), 1),
            "combo": BASELINE,
            "seed0": train_base.get(0),
        },
        "survivors": survivors,
        "ranked": ranked,
        "axis_verdict": _axis_verdicts(ranked),
    }
    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)
    with open(args.output, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=2)
    print("wrote", args.output)
    print("dual-split survivors", len(survivors))

    stage2_out = os.path.join(os.path.dirname(args.output),
                              "behavioral_stage2.json")
    stage2_best = os.path.join(os.path.dirname(args.output),
                               "behavioral_stage2_best.json")
    stage2_rc = None
    if args.skip_stage2:
        print("skipping stage2")
    elif not survivors:
        print("no dual-split survivors; stage2 not run")
    else:
        stage2_rc = _run_confirmation(args.output, stage2_out, stage2_best,
                                args.top_k)
        if os.path.exists(stage2_out):
            report = json.load(open(stage2_out, encoding="utf-8"))
            n_sb = int(report.get("n_strictly_better") or 0)
            by_key = {_combo_key(e["combo"]): e
                      for e in report.get("ranked", [])}
            for rec in ranked:
                hit = by_key.get(_combo_key(rec["combo"]))
                if hit:
                    rec["h2h_ci_low"] = hit.get("ci_low")
                    rec["stage2_verdict"] = hit.get("verdict")
                    rec["stage2_mean"] = hit.get("mean_reward")
                    rec["stage2_min"] = hit.get("min_reward")
                    rec["n_strictly_better"] = (
                        1 if hit.get("verdict") == "STRICTLY_BETTER" else 0)
            payload["ranked"] = ranked
            payload["stage2"] = {
                "n_strictly_better": n_sb,
                "best_combo": report.get("best_combo"),
                "baseline": report.get("baseline"),
                "ranked": report.get("ranked"),
            }
            payload["axis_verdict"] = _axis_verdicts(ranked)
            with open(args.output, "w", encoding="utf-8") as fh:
                json.dump(payload, fh, indent=2)
            print("stage2 STRICTLY_BETTER", n_sb,
                  "best", report.get("best_combo"))
    return 0 if stage2_rc in (None, 0) else stage2_rc


if __name__ == "__main__":
    mp.freeze_support()
    raise SystemExit(main())
