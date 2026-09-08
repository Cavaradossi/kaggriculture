#!/usr/bin/env python3
"""Q56 Phase2: offline counterfactual crop-arm search and table distillation.

Arms (default-OFF layer supply_crop_controller):
  control  research layers OFF (production)
  pause    hold crop caps at standing units during [min_day, max_day]
  v1_push  Q54 crop-cap push
  distilled lookup table over Q56 signal features (only after oracle gap)

Horizons (steps, cheapest first):
  short 288  through end of day 11
  mid   432  through end of day 17
  long  720  full episode (promotion evidence only)

Metrics: own/opp cash and game margin at stop. Short/mid are diagnostic.
Do not treat truncated W/D/L as STRICTLY_BETTER.

Opponents are frozen worktree main.py files, never live self-play.
"""
from __future__ import annotations

import argparse
import json
import math
import multiprocessing as mp
import os
import sys
import time
import traceback
from collections import Counter, defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

PARENT = os.path.dirname(ROOT)
DEFAULT_INCUMBENT = os.path.join(PARENT, ".wt_champion_6ad08fe", "main.py")
DEFAULT_WEAK = os.path.join(PARENT, ".wt_af14b0f", "main.py")
SEED_ADDENDUM = os.path.join(
    ROOT, "src", "agent", "experiments", "prereg",
    "option_consumer_q56_seed_addendum.json")

HORIZON_STEPS = {"short": 288, "mid": 432, "long": 720}
CONTROL_LAYERS = {
    "fixed_expansion_targets": False,
    "reserve_guarded_expansion": False,
    "supply_conditioned_expansion": False,
    "supply_crop_controller": False,
}
CONTROLLER_CROPS = ("WHEAT", "STRAWBERRY", "MELON", "CARROT", "TOMATO")


def _parse_seeds(text):
    out = []
    for part in (text or "").split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            lo, hi = part.split("-", 1)
            out.extend(range(int(lo), int(hi) + 1))
        else:
            out.append(int(part))
    return out


def wilson_ci(k, n, z=1.96):
    if n <= 0:
        return (0.0, 0.0)
    p = k / n
    denom = 1 + z * z / n
    center = (p + z * z / (2 * n)) / denom
    margin = (z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))) / denom
    return (max(0.0, center - margin), min(1.0, center + margin))


def cvar10(values):
    if not values:
        return 0.0
    ordered = sorted(values)
    k = max(1, int(math.ceil(0.10 * len(ordered))))
    tail = ordered[:k]
    return sum(tail) / len(tail)


def load_done(path):
    done = set()
    if not os.path.exists(path):
        return done
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            rec = json.loads(line)
            if rec.get("status") == "ERROR":
                continue
            done.add((rec["arm"], rec["opponent"], rec["seed"], rec["seat"]))
    return done


def append_jsonl(path, rec):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec) + "\n")


def _arm_layers(arm):
    layers = dict(CONTROL_LAYERS)
    if arm == "control":
        return layers
    layers["supply_crop_controller"] = True
    return layers


def _arm_params(arm, min_day, max_day, table=None):
    if arm == "control":
        return {}
    chosen = arm
    params = {
        "min_day": int(min_day),
        "max_day": int(max_day),
        "arm": "distilled" if arm == "distilled" else chosen,
        "recent_net_window_days": 1,
    }
    if arm == "distilled":
        params["distilled_table"] = dict(table or {})
    return {"supply_crop_controller": params}


def _farm_money(obs, player):
    farm = obs.farms[player]
    try:
        return float(farm["money"])
    except Exception:
        return float(getattr(farm, "money", 0.0) or 0.0)


def _obs(obj):
    if isinstance(obj, dict):
        return obj
    to_dict = getattr(obj, "toDict", None)
    if callable(to_dict):
        return to_dict()
    return obj


def run_limited(agents, seed, max_steps):
    from kaggle_environments import make
    from tools.obs_codec import encode_observation
    env = make("kaggriculture", configuration={"seed": int(seed)})
    env.reset()
    steps = 0
    while (not env.done) and steps < int(max_steps):
        actions = []
        for i, agent in enumerate(agents):
            actions.append(agent(
                encode_observation(_obs(env.state[i].observation)),
                env.configuration,
            ))
        env.step(actions)
        steps += 1
    return env, steps


def _feature_mode(rows):
    if not rows:
        return None
    keys = [r.get("feature_key") for r in rows if r.get("feature_key")]
    if not keys:
        return None
    return Counter(keys).most_common(1)[0][0]


_OPP_CACHE = {}


def _get_opp(opp_path):
    from tools.winrate_gate import IsolatedFileAgent
    opp = _OPP_CACHE.get(opp_path)
    if opp is None:
        opp = IsolatedFileAgent(opp_path)
        _OPP_CACHE[opp_path] = opp
    reset = getattr(opp, "reset", None)
    if callable(reset):
        try:
            reset()
        except Exception:
            pass
    return opp


def play_one(job):
    from src.agent.policy import agent as prod_agent
    from src.agent.contracts import RunMode, set_run_mode
    from src.agent.policy import reset_sessions
    from src.agent import strategy as _strategy
    from src.agent import planner_day as pd

    arm = job["arm"]
    seed = int(job["seed"])
    seat = int(job["seat"])
    max_steps = int(job["max_steps"])
    opp_path = job["opp_path"]
    min_day = int(job["min_day"])
    max_day = int(job["max_day"])
    table = job.get("distilled_table") or {}
    rec = {
        "arm": arm,
        "seed": seed,
        "seat": seat,
        "opponent": job["opponent"],
        "horizon": job["horizon"],
        "max_steps": max_steps,
        "status": "ERROR",
    }
    t0 = time.perf_counter()
    try:
        from tools.obs_codec import farm_money, terminal_rewards
        set_run_mode(RunMode.LOCAL_DEV)
        reset_sessions()
        pd.reset_crop_feature_log()
        opp = _get_opp(opp_path)
        ctx = _strategy.temporary_overrides(
            routing="hungarian",
            layers=_arm_layers(arm),
            params_by_layer=_arm_params(arm, min_day, max_day, table),
        )
        with ctx:
            agents = [prod_agent, opp] if seat == 0 else [opp, prod_agent]
            env, steps = run_limited(agents, seed, max_steps)
            own = seat
            rewards = terminal_rewards(env)
            own_cash = farm_money(env, own)
            opp_cash = farm_money(env, 1 - own)
            rec.update({
                "status": str(env.state[own].status),
                "steps": steps,
                "own_cash": own_cash,
                "opp_cash": opp_cash,
                "game_margin": own_cash - opp_cash,
                "reward": rewards[own],
                "opp_reward": rewards[1 - own],
                "feature_key": _feature_mode(pd.CROP_CONTROLLER_FEATURE_LOG),
                "n_feature_rows": len(pd.CROP_CONTROLLER_FEATURE_LOG),
                "elapsed_s": round(time.perf_counter() - t0, 3),
            })
    except BaseException:
        rec["error"] = traceback.format_exc()[-800:]
        rec["elapsed_s"] = round(time.perf_counter() - t0, 3)
    finally:
        reset_sessions()
    return rec


def _chunk_worker(jobs, jsonl):
    """Non-daemon process: one IsolatedFileAgent, many games."""
    for job in jobs:
        rec = play_one(job)
        append_jsonl(jsonl, rec)
        print("  %s s%d seat%d %s margin=%s" % (
            rec["arm"], rec["seed"], rec["seat"], rec["status"],
            rec.get("game_margin")), flush=True)


def _drop_errors(jsonl):
    if not os.path.exists(jsonl):
        return
    keep = []
    with open(jsonl, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            rec = json.loads(line)
            if rec.get("status") != "ERROR":
                keep.append(rec)
    tmp = jsonl + ".rewrite"
    with open(tmp, "w", encoding="utf-8") as fh:
        for rec in keep:
            fh.write(json.dumps(rec) + "\n")
    os.replace(tmp, jsonl)


def run_jobs(jobs, jsonl, workers):
    if not jobs:
        return
    if workers <= 1 or len(jobs) == 1:
        _chunk_worker(jobs, jsonl)
        return
    ctx = mp.get_context("spawn")
    chunks = [[] for _ in range(workers)]
    for i, job in enumerate(jobs):
        chunks[i % workers].append(job)
    procs = []
    worker_paths = []
    for i, chunk in enumerate(chunks):
        if not chunk:
            continue
        path = jsonl + (".w%d" % i)
        if os.path.exists(path):
            os.remove(path)
        worker_paths.append(path)
        p = ctx.Process(target=_chunk_worker, args=(chunk, path), daemon=False)
        p.start()
        procs.append(p)
    for p in procs:
        p.join()
    for path in worker_paths:
        if not os.path.exists(path):
            continue
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if line:
                    append_jsonl(jsonl, json.loads(line))
        os.remove(path)


def summarize_arm(rows, control_by_key):
    paired = []
    for rec in rows:
        key = (rec["opponent"], rec["seed"], rec["seat"])
        ctrl = control_by_key.get(key)
        if not ctrl or rec.get("status") == "ERROR" or ctrl.get("status") == "ERROR":
            continue
        d_margin = rec["game_margin"] - ctrl["game_margin"]
        if d_margin > 0:
            outcome = 1.0
        elif d_margin < 0:
            outcome = 0.0
        else:
            outcome = 0.5
        paired.append({
            "key": key,
            "d_margin": d_margin,
            "outcome": outcome,
            "own": rec["own_cash"],
            "opp": rec["opp_cash"],
            "margin": rec["game_margin"],
            "feature_key": rec.get("feature_key"),
        })
    n = len(paired)
    wins = sum(p["outcome"] == 1.0 for p in paired)
    draws = sum(p["outcome"] == 0.5 for p in paired)
    losses = sum(p["outcome"] == 0.0 for p in paired)
    mean_d = sum(p["d_margin"] for p in paired) / n if n else 0.0
    low, high = wilson_ci(wins + 0.5 * draws, n) if n else (0.0, 0.0)
    return {
        "n": n,
        "paired_W": wins,
        "paired_D": draws,
        "paired_L": losses,
        "mean_paired_game_delta": mean_d,
        "cvar10_margin": cvar10([p["margin"] for p in paired]),
        "cvar10_delta": cvar10([p["d_margin"] for p in paired]),
        "wilson95": [low, high],
        "crashes": sum(r.get("status") == "ERROR" for r in rows),
        "rows": paired,
    }


def distill_table(train_rows_by_arm, control_by_key):
    """Majority-vote arm per feature key using hindsight best arm on train."""
    votes = defaultdict(Counter)
    for arm, rows in train_rows_by_arm.items():
        if arm == "control":
            continue
        for rec in rows:
            key = rec.get("feature_key")
            if not key:
                continue
            ck = (rec["opponent"], rec["seed"], rec["seat"])
            ctrl = control_by_key.get(ck)
            if not ctrl:
                continue
            d = rec["game_margin"] - ctrl["game_margin"]
            votes[key][arm] += d
    table = {}
    for key, counter in votes.items():
        best_arm, best_d = counter.most_common(1)[0]
        table[key] = best_arm if best_d > 0 else "base"
    return table


def fidelity(table, holdout_by_arm, control_by_key):
    """Share of holdout clusters where table's arm matches hindsight winner."""
    arms = [a for a in holdout_by_arm if a != "control"]
    n = 0
    hit = 0
    keys = set()
    for rows in holdout_by_arm.values():
        for rec in rows:
            keys.add((rec["opponent"], rec["seed"], rec["seat"]))
    for ck in keys:
        margins = {}
        feat = None
        for arm in arms:
            rec = next((r for r in holdout_by_arm[arm]
                        if (r["opponent"], r["seed"], r["seat"]) == ck), None)
            if rec is None:
                continue
            ctrl = control_by_key.get(ck)
            if not ctrl:
                continue
            margins[arm] = rec["game_margin"] - ctrl["game_margin"]
            feat = rec.get("feature_key") or feat
        if not margins:
            continue
        hindsight = max(margins, key=margins.get)
        pred = table.get(feat, "base")
        n += 1
        if pred == hindsight:
            hit += 1
    return {"n": n, "hits": hit, "fidelity": (hit / n) if n else 0.0}


def load_rows(jsonl):
    rows = []
    if not os.path.exists(jsonl):
        return rows
    with open(jsonl, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--horizon", choices=list(HORIZON_STEPS), default="short")
    ap.add_argument("--seeds", default="")
    ap.add_argument("--seats", default="0,1")
    ap.add_argument("--opponents", default="incumbent")
    ap.add_argument("--arms", default="control,pause,v1_push")
    ap.add_argument("--min-day", type=int, default=9)
    ap.add_argument("--max-day", type=int, default=11)
    ap.add_argument("--workers", type=int, default=0)
    ap.add_argument("--cache-root", default=os.path.join(
        ROOT, "src", "agent", "experiments", "results", "q56_distill"))
    ap.add_argument("--incumbent-path", default=DEFAULT_INCUMBENT)
    ap.add_argument("--weak-path", default=DEFAULT_WEAK)
    ap.add_argument("--distilled-table", default="")
    ap.add_argument("--smoke", action="store_true")
    ap.add_argument("--aggregate-only", action="store_true")
    args = ap.parse_args()

    addendum = json.load(open(SEED_ADDENDUM, encoding="utf-8"))
    if args.smoke:
        seeds = [500]
        seats = [0]
        opponents = ["incumbent"]
        args.horizon = "short"
        args.max_day = 11
    else:
        if args.seeds:
            seeds = _parse_seeds(args.seeds)
        else:
            split = addendum["splits"]["phase2_train"]
            seeds = list(range(split["lo"], split["hi"] + 1))
        seats = [int(x) for x in args.seats.split(",") if x != ""]
        opponents = [x.strip() for x in args.opponents.split(",") if x.strip()]

    max_steps = HORIZON_STEPS[args.horizon]
    arms = [x.strip() for x in args.arms.split(",") if x.strip()]
    table = {}
    if args.distilled_table:
        table = json.load(open(args.distilled_table, encoding="utf-8"))
        if "distilled" not in arms:
            arms.append("distilled")

    opp_paths = {
        "incumbent": os.path.abspath(args.incumbent_path),
        "weak": os.path.abspath(args.weak_path),
    }
    for name in opponents:
        path = opp_paths[name]
        if not os.path.isfile(path):
            raise SystemExit("missing frozen opponent %s: %s" % (name, path))

    os.makedirs(args.cache_root, exist_ok=True)
    jsonl = os.path.join(args.cache_root, "games_%s.jsonl" % args.horizon)
    summary_path = os.path.join(args.cache_root, "summary_%s.json" % args.horizon)
    if not args.aggregate_only:
        _drop_errors(jsonl)

    jobs = []
    done = load_done(jsonl)
    for arm in arms:
        for opp_name in opponents:
            for seed in seeds:
                for seat in seats:
                    key = (arm, opp_name, seed, seat)
                    if key in done:
                        continue
                    jobs.append({
                        "arm": arm,
                        "opponent": opp_name,
                        "opp_path": opp_paths[opp_name],
                        "seed": seed,
                        "seat": seat,
                        "horizon": args.horizon,
                        "max_steps": max_steps,
                        "min_day": args.min_day,
                        "max_day": args.max_day,
                        "distilled_table": table,
                    })

    workers = args.workers or max(1, min((os.cpu_count() or 4) - 1, 16))
    print("Q56 distill horizon=%s jobs=%d workers=%d jsonl=%s" % (
        args.horizon, len(jobs), workers, jsonl), flush=True)

    if not args.aggregate_only and jobs:
        run_jobs(jobs, jsonl, workers)

    rows = load_rows(jsonl)
    by_arm = defaultdict(list)
    for rec in rows:
        if rec.get("horizon") != args.horizon:
            continue
        if rec.get("status") == "ERROR":
            continue
        by_arm[rec["arm"]].append(rec)
    control_by_key = {
        (r["opponent"], r["seed"], r["seat"]): r
        for r in by_arm.get("control", [])
        if r.get("status") != "ERROR"
    }
    report = {
        "experiment_id": "Q56",
        "horizon": args.horizon,
        "max_steps": max_steps,
        "min_day": args.min_day,
        "max_day": args.max_day,
        "seeds": seeds,
        "seats": seats,
        "opponents": opponents,
        "n_rows": len(rows),
        "arms": {},
        "seed_addendum": os.path.relpath(SEED_ADDENDUM, ROOT),
        "note": "truncated horizons are diagnostic; promotion requires long/720 paired W/D/L",
    }
    for arm, arm_rows in sorted(by_arm.items()):
        report["arms"][arm] = summarize_arm(arm_rows, control_by_key)
        # drop bulky row payloads from disk summary except counts
        report["arms"][arm]["n_feature_keys"] = len({
            r.get("feature_key") for r in report["arms"][arm].pop("rows")
            if r.get("feature_key")
        })

    if "pause" in by_arm and "v1_push" in by_arm and "control" in by_arm:
        table_out = distill_table(by_arm, control_by_key)
        table_path = os.path.join(args.cache_root, "distilled_table_%s.json" % args.horizon)
        with open(table_path, "w", encoding="utf-8") as fh:
            json.dump(table_out, fh, indent=2, sort_keys=True)
        report["distilled_table_path"] = os.path.relpath(table_path, ROOT)
        report["distilled_table_size"] = len(table_out)
        report["hindsight_oracle_note"] = (
            "table maps feature_key -> arm with positive train paired delta vs control"
        )

    with open(summary_path, "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2)
    print(json.dumps({k: report[k] for k in report if k != "arms"}, indent=2))
    print("arms:", json.dumps({
        a: {k: v for k, v in s.items() if k != "rows"}
        for a, s in report["arms"].items()
    }, indent=2))
    print("wrote", summary_path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
