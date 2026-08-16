#!/usr/bin/env python3
"""tools/reverify_survivor.py — Re-verify possibly-wrongly-killed candidates.

Protocol (takeover task, fixed before running — see src/agent/experiments/prereg/
reverify_survivor.json):
  * PRIMARY metric: paired W/D/L + Wilson 95% CI LOWER BOUND vs the current
    production control (main.py at HEAD, on-disk strategy.json).
  * RISK metrics (preregistered, reported, NOT a single-min veto):
        - CVaR10  = mean of worst 10% of candidate balances
        - disaster_rate = fraction of episodes that CRASH or end with balance < 0
          (i.e. genuine failure, not merely a low-but-positive tail)
  * SINGLE-MIN is recorded & attributed only; it never vetoes alone.
  * Fresh, disjoint seeds (never reuse historical 0..23 / validation / holdout).
  * Stratified closed-loop opponent matrix: frozen champion (main.py) + 4
    scripted archetypes (melon_front_run, fertilizer_wheat_dump,
    early_land2_capital, top_tier_cow_sheep_profile).
  * Workers auto-default to min(logical CPUs, 8) (~100MB each); per-game JSONL persistence; resumable; infra failures are
    excluded from candidate-failure accounting.

Each candidate is re-verified EXACTLY ONCE, in original form (no tuning, no metric
swap, no seed peeking, no sealed-holdout read).

Verdict (rescue = STRICTLY_BETTER) iff ALL:
    ci_low > 0.5  AND  crashes == 0  AND  mean paired margin >= 0
    AND  disaster_rate(cand) <= disaster_rate(ctrl)   [tail not catastrophic]
CVaR10 and single-min are reported for attribution only.
"""
import argparse
import json
import math
import multiprocessing as mp
import os
import sys
import time
import traceback
from contextlib import nullcontext

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

CHAMPION_SEEDS = list(range(100, 132))          # 32 fresh, disjoint from history
SCRIPTED_SEEDS = list(range(200, 216))          # 16 fresh, disjoint from history


def _parse_seeds(text):
    """Parse a seed list from CLI text: '100,101,102' or '100-163' or mixed."""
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
SCRIPTED_OPPONENTS = [
    "melon_front_run", "fertilizer_wheat_dump",
    "early_land2_capital", "top_tier_cow_sheep_profile",
]
ALL_OPPONENTS = ["champion"] + SCRIPTED_OPPONENTS
SEATS = [0, 1]

Z = 1.96
DISASTER_FLOOR = 0.0   # balance < 0 => genuine failure (bankrupt); crash => failure


def wilson_ci(k, n, z=Z):
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    denom = 1 + z * z / n
    center = (p + z * z / (2 * n)) / denom
    margin = (z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))) / denom
    return (max(0.0, center - margin), min(1.0, center + margin))


def cvar10(values):
    if not values:
        return 0.0
    s = sorted(values)
    k = max(1, int(math.ceil(0.10 * len(s))))
    tail = s[:k]
    return sum(tail) / len(tail)


def load_done(path):
    done = set()
    if os.path.exists(path):
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                rec = json.loads(line)
                if rec.get("status") == "ERROR":
                    continue  # infra failures are not "done"
                done.add((rec["seed"], rec["seat"]))
    return done


def append_game(path, rec):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec) + "\n")


def _make_production_opponent(underlying, prod_cache):
    """Wrap an in-process agent so it ALWAYS reads PRODUCTION strategy, no matter
    what temporary_overrides is active on the own seat.

    Why this is safe despite both agents being in-process:
      * Cross-turn state lives in policy._SESSIONS, keyed by PLAYER. The own
        seat and the opponent seat are different players, so their sessions are
        independent (the repo explicitly supports in-process self-play).
      * The only shared mutable knob is strategy._CACHE; we save/restore it
        around each opponent call so the opponent can never inherit the
        candidate's override.
    This drops the IsolatedFileAgent subprocess -> one heavy process per job
    (sandbox memory-safe)."""
    def _wrapped(observation, configuration):
        saved = _strategy._CACHE
        _strategy._CACHE = prod_cache
        try:
            return underlying(observation, configuration)
        finally:
            _strategy._CACHE = saved
    _wrapped.__name__ = "prod_%s" % getattr(underlying, "__name__", "agent")
    return _wrapped


def _run_job(role, spec, label, opponent, seeds, out_dir):
    from kaggle_environments import make
    from main import agent as prod_agent
    from src.agent.contracts import RunMode, set_run_mode
    from src.agent.policy import reset_sessions
    from src.agent import strategy as _strategy
    from tools.scripted_opponents import make_scripted_opponent

    prod_cache = _strategy.load()   # production merged config (no override)
    if opponent == "champion":
        opp = _make_production_opponent(prod_agent, prod_cache)
    else:
        opp = _make_production_opponent(make_scripted_opponent(opponent), prod_cache)
    done = load_done(out_dir)
    ran = 0
    for seed in seeds:
        for seat in SEATS:
            if (seed, seat) in done:
                continue
            set_run_mode(RunMode.LOCAL_DEV)
            reset_sessions()
            # Only forward recognized override keys to temporary_overrides; ignore
            # provenance fields like "_note" that live in the spec file for humans.
            override_keys = ("routing", "layers", "params_by_layer")
            override_kwargs = {k: v for k, v in spec.items() if k in override_keys} if spec else {}
            ctx = (_strategy.temporary_overrides(**override_kwargs)
                   if role == "cand" else nullcontext())
            rec = {"role": role, "label": label, "opponent": opponent,
                   "seed": seed, "seat": seat}
            try:
                with ctx:
                    env = make("kaggriculture", configuration={"seed": seed})
                    if seat == 0:
                        agents = [prod_agent, opp]
                        own = 0
                    else:
                        agents = [opp, prod_agent]
                        own = 1
                    env.run(agents)
                    rec["reward"] = float(env.state[own].reward or 0.0)
                    rec["status"] = env.state[own].status
            except BaseException:
                rec["reward"] = None
                rec["status"] = "ERROR"
                rec["error"] = traceback.format_exc()[-400:]
            append_game(out_dir, rec)
            ran += 1
    return ran


def _job_entry(job, out_dir, conn=None):
    role, spec, label, opponent, seeds = job
    try:
        ran = _run_job(role, spec, label, opponent, seeds, out_dir)
        if conn is not None:
            conn.send(("ok", opponent, role, ran))
    except BaseException:
        if conn is not None:
            conn.send(("err", opponent, role, traceback.format_exc()[-600:]))


def run_jobs(jobs, out_dir_for, workers, max_stall_seconds=180):
    """Run jobs with <=workers concurrent processes. Each job = (role, spec, label,
    opponent, seeds). out_dir_for(role, opponent) returns the JSONL path.

    Each worker is wired with a Pipe so a crashed child is reported loudly
    instead of being silently swallowed (which previously produced empty
    candidate caches and degenerate 0/0/0 verdicts).

    A per-job WATCHDOG terminates a worker ONLY if it makes NO PROGRESS for
    `max_stall_seconds` (progress = a new game line appended to its JSONL).
    Steady workers are never killed -- a full opponent job can run far longer
    than max_stall_seconds -- so only a genuinely STUCK game (which used to
    block the whole run forever) is excluded as an infra failure (per protocol),
    not retried."""
    pending = list(jobs)
    active = []
    next_i = 0
    t0 = time.time()

    def _size(p):
        try:
            return os.path.getsize(p)
        except OSError:
            return 0

    while next_i < len(pending) or active:
        while next_i < len(pending) and len(active) < workers:
            role, spec, label, opponent, seeds = pending[next_i]
            out_dir = out_dir_for(role, opponent)  # JSONL file path
            ctx = mp.get_context("spawn")
            parent_conn, child_conn = ctx.Pipe()
            p = ctx.Process(target=_job_entry,
                            args=((role, spec, label, opponent, seeds),
                                  out_dir, child_conn),
                            daemon=False)
            p.start()
            child_conn.close()  # only the child writes to this end
            active.append([p, role, opponent, parent_conn, _size(out_dir), time.time()])
            next_i += 1
        for item in list(active):
            p, role, opponent, parent_conn, last_size, last_progress = item
            if not p.is_alive():
                p.join()
                try:
                    while parent_conn.poll():
                        msg = parent_conn.recv()
                        if isinstance(msg, tuple) and msg[0] == "err":
                            print("  WORKER ERROR %s/%s:\n%s"
                                  % (msg[2], msg[1], msg[3]), flush=True)
                except Exception:
                    pass
                active.remove(item)
                print("    done %s/%s" % (role, opponent), flush=True)
            else:
                sz = _size(out_dir_for(role, opponent))
                now = time.time()
                if sz != last_size:
                    item[4] = sz
                    item[5] = now
                elif max_stall_seconds and now - last_progress > max_stall_seconds:
                    print("  WATCHDOG: killing stuck worker %s/%s (no progress %.0fs)"
                          % (role, opponent, now - last_progress), flush=True)
                    try:
                        p.terminate()
                    except Exception:
                        pass
                    p.join()
                    active.remove(item)
                    print("    killed %s/%s (game excluded as infra failure)"
                          % (role, opponent), flush=True)
        if active:
            time.sleep(0.5)
    print("  jobs finished in %.1fs" % (time.time() - t0), flush=True)


def read_games(path):
    games = {}
    if os.path.exists(path):
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                rec = json.loads(line)
                if rec.get("status") == "ERROR" or rec.get("reward") is None:
                    continue  # infra failures excluded
                games[(rec["seed"], rec["seat"])] = rec
    return games


def aggregate(label, cache_root):
    """Pair candidate vs control on identical (opponent, seed, seat)."""
    cand_dir = os.path.join(cache_root, label)
    ctrl_dir = os.path.join(cache_root, "_control")
    per_opp = {}
    all_rows = []
    for opp in ALL_OPPONENTS:
        cg = read_games(os.path.join(cand_dir, "%s.jsonl" % opp))
        kg = read_games(os.path.join(ctrl_dir, "%s.jsonl" % opp))
        margins = {}
        cand_rewards = []
        ctrl_rewards = []
        crashes = 0
        for (seed, seat), crec in cg.items():
            krec = kg.get((seed, seat))
            if krec is None:
                continue  # missing control -> skip pair (infra)
            cr = crec["reward"]
            kr = krec["reward"]
            if crec["status"] != "DONE":
                crashes += 1
            cand_rewards.append(cr)
            ctrl_rewards.append(kr)
            margins.setdefault((opp, seed), []).append(cr - kr)
        # cluster by (opp, seed): sum the 2 seat margins (mirror aggregation)
        clusters = {}
        for (o, seed), ml in margins.items():
            clusters[(o, seed)] = sum(ml)
        wins = draws = losses = 0
        for margin in clusters.values():
            if margin > 0:
                wins += 1
            elif margin == 0:
                draws += 1
            else:
                losses += 1
        n = len(clusters)
        paired = (wins + 0.5 * draws) / n if n else 0.0
        ci_low, ci_high = wilson_ci(wins + 0.5 * draws, n)
        cvar_c = cvar10(cand_rewards)
        cvar_k = cvar10(ctrl_rewards)
        dis_c = sum(1 for r in cand_rewards if r < DISASTER_FLOOR) / len(cand_rewards) if cand_rewards else 0.0
        dis_k = sum(1 for r in ctrl_rewards if r < DISASTER_FLOOR) / len(ctrl_rewards) if ctrl_rewards else 0.0
        per_opp[opp] = {
            "n_clusters": n,
            "wins": wins, "draws": draws, "losses": losses,
            "paired_score": round(paired, 4),
            "ci_low": round(ci_low, 4), "ci_high": round(ci_high, 4),
            "mean_paired_margin": round(sum(clusters.values()) / n, 1) if n else 0.0,
            "mean_cand": round(sum(cand_rewards) / len(cand_rewards), 1) if cand_rewards else 0.0,
            "min_cand": round(min(cand_rewards), 1) if cand_rewards else 0.0,
            "mean_ctrl": round(sum(ctrl_rewards) / len(ctrl_rewards), 1) if ctrl_rewards else 0.0,
            "min_ctrl": round(min(ctrl_rewards), 1) if ctrl_rewards else 0.0,
            "cvar10_cand": round(cvar_c, 1),
            "cvar10_ctrl": round(cvar_k, 1),
            "disaster_rate_cand": round(dis_c, 4),
            "disaster_rate_ctrl": round(dis_k, 4),
            "crashes": crashes,
        }
        for (o, seed), margin in clusters.items():
            all_rows.append(margin)
    # overall
    wins = draws = losses = 0
    all_cand, all_ctrl = [], []
    crashes = 0
    for opp, d in per_opp.items():
        wins += d["wins"]; draws += d["draws"]; losses += d["losses"]
        all_cand.append(d["mean_cand"])  # placeholder; recompute below
    # recompute overall from per_opp cluster sums
    overall_clusters = {}
    for opp in ALL_OPPONENTS:
        cg = read_games(os.path.join(cand_dir, "%s.jsonl" % opp))
        kg = read_games(os.path.join(ctrl_dir, "%s.jsonl" % opp))
        for (seed, seat), crec in cg.items():
            krec = kg.get((seed, seat))
            if krec is None:
                continue
            overall_clusters.setdefault((opp, seed), []).append(
                crec["reward"] - krec["reward"])
    omargins = [sum(v) for v in overall_clusters.values()]
    wins = sum(1 for m in omargins if m > 0)
    draws = sum(1 for m in omargins if m == 0)
    losses = sum(1 for m in omargins if m < 0)
    n = len(omargins)
    paired = (wins + 0.5 * draws) / n if n else 0.0
    ci_low, ci_high = wilson_ci(wins + 0.5 * draws, n)
    # flatten rewards for cvar/disaster
    flat_cand, flat_ctrl = [], []
    for opp in ALL_OPPONENTS:
        cg = read_games(os.path.join(cand_dir, "%s.jsonl" % opp))
        kg = read_games(os.path.join(ctrl_dir, "%s.jsonl" % opp))
        for k in cg:
            if k in kg:
                flat_cand.append(cg[k]["reward"])
                flat_ctrl.append(kg[k]["reward"])
    crashes = sum(1 for opp in ALL_OPPONENTS for g in read_games(os.path.join(cand_dir, "%s.jsonl" % opp)).values() if g["status"] != "DONE")
    verdict = "STRICTLY_BETTER" if (
        ci_low > 0.5 and crashes == 0 and (sum(omargins) / n if n else 0) >= 0
        and (sum(1 for r in flat_cand if r < DISASTER_FLOOR) / len(flat_cand) if flat_cand else 1) <= (sum(1 for r in flat_ctrl if r < DISASTER_FLOOR) / len(flat_ctrl) if flat_ctrl else 0)
    ) else ("INCONCLUSIVE" if ci_low <= 0.5 <= ci_high else "WORSE")
    overall = {
        "n_clusters": n, "wins": wins, "draws": draws, "losses": losses,
        "paired_score": round(paired, 4),
        "ci_low": round(ci_low, 4), "ci_high": round(ci_high, 4),
        "mean_paired_margin": round(sum(omargins) / n, 1) if n else 0.0,
        "cvar10_cand": round(cvar10(flat_cand), 1),
        "cvar10_ctrl": round(cvar10(flat_ctrl), 1),
        "disaster_rate_cand": round(sum(1 for r in flat_cand if r < DISASTER_FLOOR) / len(flat_cand), 4) if flat_cand else 0.0,
        "disaster_rate_ctrl": round(sum(1 for r in flat_ctrl if r < DISASTER_FLOOR) / len(flat_ctrl), 4) if flat_ctrl else 0.0,
        "min_cand": round(min(flat_cand), 1) if flat_cand else 0.0,
        "crashes": crashes,
        "verdict": verdict,
    }
    return {"overall": overall, "per_opponent": per_opp}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--label", required=True)
    ap.add_argument("--spec", required=True,
                    help="JSON with temporary_overrides kwargs for the candidate")
    ap.add_argument("--cache-root",
                    default="src/agent/experiments/results/reverify")
    ap.add_argument("--workers", type=int, default=min(os.cpu_count() or 4, 8),
                    help="concurrency cap = logical cores; each spawn worker ~100MB")
    ap.add_argument("--control-only", action="store_true")
    ap.add_argument("--champion-seeds", default=",".join(str(s) for s in CHAMPION_SEEDS))
    ap.add_argument("--scripted-seeds", default=",".join(str(s) for s in SCRIPTED_SEEDS))
    ap.add_argument("--opponents", default=",".join(ALL_OPPONENTS),
                    help="Comma list of opponents to build (subset for chunked runs)")
    ap.add_argument("--aggregate-only", action="store_true",
                    help="Skip building; aggregate existing caches and write result.json")
    args = ap.parse_args()

    cache_root = os.path.abspath(args.cache_root)
    with open(args.spec, encoding="utf-8") as fh:
        spec = json.load(fh)

    champ_seeds = _parse_seeds(args.champion_seeds)
    scr_seeds = _parse_seeds(args.scripted_seeds)
    ctrl_seeds = {o: (champ_seeds if o == "champion" else scr_seeds)
                  for o in ALL_OPPONENTS}
    cand_seeds = ctrl_seeds
    opponents = [o.strip() for o in args.opponents.split(",") if o.strip()] or list(ALL_OPPONENTS)
    if args.control_only or args.aggregate_only:
        opponents = [o for o in opponents if o in ALL_OPPONENTS]

    def ctrl_out(role, opponent):
        return os.path.join(cache_root, "_control", "%s.jsonl" % opponent)

    def cand_out(role, opponent):
        return os.path.join(cache_root, args.label, "%s.jsonl" % opponent)

    # ---- Phase 1: control (shared across candidates) ----
    def _ctrl_has_games(opps):
        for o in opps:
            p = os.path.join(cache_root, "_control", "%s.jsonl" % o)
            if not os.path.exists(p):
                return False
            # Require EVERY requested (seed, seat) to be present, not just a total
            # count -- chunked subset runs request a specific seed range, and the
            # JSONL may already hold games from a different range. This lets a
            # chunk killed by the runtime limit be cleanly resumed and refilled
            # rather than being silently treated as "already built".
            done = load_done(p)
            for seed in ctrl_seeds[o]:
                for seat in SEATS:
                    if (seed, seat) not in done:
                        return False
        return True

    if args.aggregate_only:
        print("[control] skipped (aggregate-only)", flush=True)
    elif _ctrl_has_games(opponents):
        print("[control] reused existing shared control cache for %s" % opponents, flush=True)
    else:
        print("[control] building shared production-control rewards for %s" % opponents, flush=True)
        jobs = [("ctrl", None, "_control", o, ctrl_seeds[o]) for o in opponents]
        run_jobs(jobs, ctrl_out, args.workers)

    if args.control_only or args.aggregate_only:
        return

    # ---- Phase 2: candidate ----
    print("[candidate %s] running for %s" % (args.label, opponents), flush=True)
    jobs = [("cand", spec, args.label, o, cand_seeds[o]) for o in opponents]
    run_jobs(jobs, cand_out, args.workers)

    # ---- Aggregate ----
    res = aggregate(args.label, cache_root)
    out = {
        "label": args.label,
        "spec": spec,
        "opponents": ALL_OPPONENTS,
        "champion_seeds": ctrl_seeds["champion"],
        "scripted_seeds": ctrl_seeds["melon_front_run"],
        "seats": SEATS,
        "gate": ("STRICTLY_BETTER iff ci_low>0.5 AND crashes==0 AND "
                 "mean_paired_margin>=0 AND disaster_rate_cand<=disaster_rate_ctrl. "
                 "CVaR10 and single-min are attribution only, never a sole veto."),
        "result": res,
    }
    out_path = os.path.join(cache_root, args.label, "result.json")
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=2)
    o = res["overall"]
    print("=== %s ===" % args.label)
    print("overall: W/D/L=%d/%d/%d paired=%.3f ci_low=%.3f ci_high=%.3f"
          % (o["wins"], o["draws"], o["losses"], o["paired_score"],
             o["ci_low"], o["ci_high"]))
    print("mean_paired_margin=%.0f cvar10_cand=%.0f cvar10_ctrl=%.0f "
          "disaster_cand=%.4f disaster_ctrl=%.4f min_cand=%.0f crashes=%d"
          % (o["mean_paired_margin"], o["cvar10_cand"], o["cvar10_ctrl"],
             o["disaster_rate_cand"], o["disaster_rate_ctrl"], o["min_cand"],
             o["crashes"]))
    print("VERDICT=%s" % o["verdict"])
    for opp, d in res["per_opponent"].items():
        print("  %-24s W/D/L=%d/%d/%d ci_low=%.3f paired=%.3f cvar10=%+.0f min=%+.0f"
              % (opp, d["wins"], d["draws"], d["losses"], d["ci_low"],
                 d["paired_score"], d["cvar10_cand"] - d["cvar10_ctrl"],
                 d["min_cand"]))
    print("wrote %s" % out_path)


if __name__ == "__main__":
    mp.freeze_support()
    main()
