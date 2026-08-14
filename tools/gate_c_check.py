#!/usr/bin/env python3
"""P11 Gate-C distillation verification (BLUEPRINT §16.19.20).

Purpose
-------
P10 found a win-rate Gate-B survivor: crop caps w50_m15_s34
(wheat_full_cap=50, melon_early_cap=15, strawberry_*_cap=34) beats the
production champion 17/0/7 (ci_low=0.508) under the paired win-rate gate.

P11 distills that survivor into the production default by editing
`src/agent/params/strategy.json` (staged_cap2 caps). After the edit, this
harness re-confirms the *baked-in* default still beats the *old champion*
under the SAME win-rate gate (Gate C). Promotion (committing the
strategy.json edit) is only authorized if this returns STRICTLY_BETTER.

Why not `winrate_gate --mode file`?
    In --mode file both candidate and opponent are file agents that read the
    SAME on-disk strategy.json. Once the distilled caps are baked in, the
    opponent would read the distilled config too, so it would not compare
    against the old champion. Here the opponent re-applies the OLD champion
    caps via temporary_overrides on the same agent module, while the candidate
    reads the edited strategy.json with NO override. That is the exact
    distilled-vs-champion comparison Gate C requires.

Gate definition (identical to P10, hardcoded, not tunable)
    paired win rate vs champion over seeds 0..23, both seats
    Wilson ci_low > 0.5 AND mean non-regression vs champion => STRICTLY_BETTER

Parameterized distillation check
    The candidate reads the EDITED strategy.json (no override), so you must first
    edit params/staged_cap2 to the survivor you want to verify. Pass --wheat/--melon/
    --straw to (a) name the output JSON and (b) guard that the on-disk caps actually
    match what you intend to verify (the harness ABORTS on mismatch). The opponent is
    always the OLD champion (wheat=40/melon=20/straw=34) via temporary_overrides.

Usage (run on the Windows/Cursor side, AFTER editing strategy.json to the survivor)
    .venv\\Scripts\\python.exe tools\\gate_c_check.py --workers 10 --wheat 50 --melon 15 --straw 34
"""
import argparse
import json
import math
import multiprocessing as mp
import os
import sys
import traceback

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

# --- copied verbatim from tools/winrate_gate.py (lazy so this compiles w/o engine) ---

def wilson_ci(k, n, z=1.96):
    if n == 0:
        return (0.0, 1.0)
    p = k / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = (z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))) / denom
    return (max(0.0, centre - half), min(1.0, centre + half))


def seed_cluster_summary(games):
    """games: list of (seed, cand_reward, opp_reward, status)."""
    clusters = {}
    for seed, cr, orr, st in games:
        c = clusters.setdefault(seed, {"w": 0, "d": 0, "l": 0, "n": 0,
                                       "cand": [], "opp": [], "min_lead": 1e9})
        c["n"] += 1
        c["cand"].append(cr)
        c["opp"].append(orr)
        if cr > orr:
            c["w"] += 1
        elif cr == orr:
            c["d"] += 1
        else:
            c["l"] += 1
    wins = draws = losses = n = 0
    for c in clusters.values():
        wins += c["w"]; draws += c["d"]; losses += c["l"]; n += c["n"]
    paired_score = (wins + 0.5 * draws) / n if n else 0.0
    ci_low, ci_high = wilson_ci(wins + draws * 0.5, n)
    rows = [{"seed": s, **c} for s, c in clusters.items()]
    return {"n": n, "wins": wins, "draws": draws, "losses": losses,
            "paired_score": paired_score, "ci_low": ci_low, "ci_high": ci_high,
            "rows": rows}


def classify_verdict(ci_low, ci_high, mean_reward, min_reward, crashes, baseline=None):
    if crashes and crashes > 0:
        return "CRASH"
    if ci_low <= 0.5:
        return "INCONCLUSIVE"
    if baseline is not None:
        bmean = baseline.get("mean_reward")
        bmin = baseline.get("min_reward")
        if bmean is not None and mean_reward < bmean:
            return "REGRESS_MEAN"
        if bmin is not None and min_reward < bmin:
            return "REGRESS_MIN"
    return "STRICTLY_BETTER"


# Old champion caps (production BEFORE the P11 distillation edit).
CHAMPION_CAPS = {
    "wheat_full_cap": 40,
    "melon_early_cap": 20,
    "strawberry_pre_cap": 34,
    "strawberry_open_cap": 34,
    "strawberry_full_cap": 34,
}


def _load_strategy_staged_cap2(path):
    with open(path) as f:
        cfg = json.load(f)
    sc = cfg["params"]["staged_cap2"]
    return {
        "wheat_full_cap": sc["wheat_full_cap"],
        "melon_early_cap": sc["melon_early_cap"],
        "strawberry_pre_cap": sc["strawberry_pre_cap"],
        "strawberry_open_cap": sc["strawberry_open_cap"],
        "strawberry_full_cap": sc["strawberry_full_cap"],
    }


def _verify_on_disk_against_args(strategy_path, wheat, melon, straw):
    """Abort unless the on-disk strategy.json already encodes the distilled caps
    we are about to verify. Prevents silently running Gate C on the wrong config."""
    disk = _load_strategy_staged_cap2(strategy_path)
    expect = {
        "wheat_full_cap": wheat,
        "melon_early_cap": melon,
        "strawberry_pre_cap": straw,
        "strawberry_open_cap": straw,
        "strawberry_full_cap": straw,
    }
    mism = {k: (disk.get(k), v) for k, v in expect.items() if disk.get(k) != v}
    if mism:
        raise SystemExit(
            "ABORT: on-disk strategy.json caps do not match the distilled caps "
            "you are about to verify.\n  mismatches=%s\n  => edit strategy.json so "
            "wheat_full_cap=%d melon_early_cap=%d strawberry_*_cap=%d, or pass "
            "matching --wheat/--melon/--straw." % (mism, wheat, melon, straw))
    return disk


def _isolated_agent_worker(q_in, q_out):
    """Worker that imports main.agent once and serves (state)->action."""
    try:
        from src.agent.contracts import RunMode, set_run_mode
        from src.agent.policy import reset_sessions
        from src.agent import strategy as _strategy
        from main import agent as imported_agent

        set_run_mode(RunMode.LOCAL_DEV)
        reset_sessions()

        while True:
            msg = q_in.get()
            if msg is None:
                break
            req_id, state, override_caps = msg
            try:
                if override_caps is None:
                    action = imported_agent(state)
                else:
                    with _strategy.temporary_overrides(
                            layers={"staged_cap2": True},
                            params_by_layer={"staged_cap2": override_caps}):
                        action = imported_agent(state)
                q_out.put((req_id, action, None))
            except Exception:
                q_out.put((req_id, None, traceback.format_exc()))
    except Exception:
        q_out.put((None, None, traceback.format_exc()))


class IsolatedCapAgent:
    """Drives a worker process; override_caps=None => reads edited strategy.json,
    override_caps=dict => forces champion caps via temporary_overrides."""

    def __init__(self, override_caps):
        ctx = mp.get_context("spawn")
        self.q_in = ctx.Queue()
        self.q_out = ctx.Queue()
        self.proc = ctx.Process(target=_isolated_agent_worker,
                                args=(self.q_in, self.q_out))
        self.proc.start()
        self.override_caps = override_caps
        self._req = 0

    def __call__(self, state):
        self._req += 1
        self.q_in.put((self._req, state, self.override_caps))
        rid, action, err = self.q_out.get()
        if err is not None:
            raise RuntimeError("agent worker error:\n" + err)
        return action

    def close(self):
        try:
            self.q_in.put(None)
            self.proc.join(timeout=5)
        except Exception:
            pass


def _run_one_game(args):
    seed, cand_first, champion_caps = args
    from kaggle_environments import make
    from src.agent.contracts import RunMode, set_run_mode
    from src.agent.policy import reset_sessions

    set_run_mode(RunMode.LOCAL_DEV)
    reset_sessions()

    candidate = IsolatedCapAgent(override_caps=None)       # reads edited strategy.json
    opponent = IsolatedCapAgent(override_caps=champion_caps)  # forces old champion caps
    try:
        agents = ([candidate, opponent] if cand_first
                  else [opponent, candidate])
        env = make("kaggriculture", configuration={"seed": seed})
        env.run(agents)
        own = 0 if cand_first else 1
        other = 1 - own
        return {
            "seed": seed,
            "cand_reward": env.state[own].reward,
            "opp_reward": env.state[other].reward,
            "status": env.state[own].status,
        }
    finally:
        candidate.close()
        opponent.close()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=10)
    ap.add_argument("--wheat", type=int, default=50,
                    help="distilled wheat_full_cap (must match edited strategy.json)")
    ap.add_argument("--melon", type=int, default=15,
                    help="distilled melon_early_cap (must match edited strategy.json)")
    ap.add_argument("--straw", type=int, default=34,
                    help="distilled strawberry_*_cap (must match edited strategy.json)")
    ap.add_argument("--strategy",
                    default=os.path.join(ROOT, "src", "agent", "params", "strategy.json"))
    ap.add_argument("--seeds",
                    default="0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23")
    ap.add_argument("--output", default=None,
                    help="default: replay_catalog/references/gate_c_w<wheat>_m<melon>_s<straw>.json")
    args = ap.parse_args()

    if args.output is None:
        args.output = ("replay_catalog/references/gate_c_w%d_m%d_s%d.json"
                       % (args.wheat, args.melon, args.straw))

    # Guard: the candidate reads the on-disk strategy.json, so it MUST already
    # encode the distilled caps we are verifying. Abort on any mismatch.
    _verify_on_disk_against_args(args.strategy, args.wheat, args.melon, args.straw)
    print("verified on-disk distilled caps: wheat=%d melon=%d straw=%d"
          % (args.wheat, args.melon, args.straw))

    seeds = [int(s) for s in args.seeds.split(",") if s != ""]
    tasks = [(s, cf, CHAMPION_CAPS) for s in seeds for cf in (True, False)]

    if args.workers and args.workers > 1:
        ctx = mp.get_context("spawn")
        with ctx.Pool(args.workers) as pool:
            results = pool.map(_run_one_game, tasks)
    else:
        results = [_run_one_game(t) for t in tasks]

    games = [(r["seed"], r["cand_reward"], r["opp_reward"], r["status"])
             for r in results]
    clusters = seed_cluster_summary(games)
    n = clusters["n"]
    crashes = sum(1 for _, _, _, st in games if st != "DONE")
    mean_cand = sum(cr for _, cr, _, _ in games) / n if n else 0.0
    min_cand = min((cr for _, cr, _, _ in games), default=0.0)

    verdict = classify_verdict(clusters["ci_low"], clusters["ci_high"],
                               mean_cand, min_cand, crashes, baseline=None)
    print("independent_clusters=%d wins=%d draws=%d losses=%d"
          % (n, clusters["wins"], clusters["draws"], clusters["losses"]))
    print("Wilson95%%=[%.3f,%.3f] paired_score=%.3f"
          % (clusters["ci_low"], clusters["ci_high"], clusters["paired_score"]))
    print("mean_cand=%.1f min_cand=%.1f crashes=%d" % (mean_cand, min_cand, crashes))
    print("VERDICT=%s" % verdict)

    out = {
        "gate": "Gate C: distilled default vs old champion, win-rate, ci_low>0.5 (BLUEPRINT 16.19.21)",
        "champion_caps": CHAMPION_CAPS,
        "distilled_caps": {"wheat_full_cap": args.wheat, "melon_early_cap": args.melon,
                            "strawberry_pre_cap": args.straw, "strawberry_open_cap": args.straw,
                            "strawberry_full_cap": args.straw},
        "n": n, "wins": clusters["wins"], "draws": clusters["draws"],
        "losses": clusters["losses"], "paired_score": clusters["paired_score"],
        "ci_low": clusters["ci_low"], "ci_high": clusters["ci_high"],
        "mean_reward": mean_cand, "min_reward": min_cand, "crashes": crashes,
        "verdict": verdict,
        "note": ("STRICTLY_BETTER => promote the strategy.json edit (commit it). "
                 "Anything else => revert the edit, do NOT commit, report."),
    }
    with open(args.output, "w") as f:
        json.dump(out, f, indent=2)
    print("wrote %s" % args.output)
    import sys as _sys
    _sys.exit(0 if verdict == "STRICTLY_BETTER" else 1)


if __name__ == "__main__":
    main()
