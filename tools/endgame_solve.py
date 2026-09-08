#!/usr/bin/env python3
"""Endgame-solve prototype -- verify last-2 comeback feasibility (EXPERIMENT_HISTORY 16.19.4).

The production agent already has a built-in endgame liquidation: from
LIQUIDATE_FROM_DAY (default 28, market_planner.py:15) it dumps ALL shed stock
regardless of price (market_planner.py:360-362,402). This tool isolates the
single most important endgame decision -- WHEN to start dumping -- and measures
its impact on final bank balance vs PASS. That magnitude is the de-risking
signal for whether a full backward-induction endgame solver can ever flip a
close last-2 game.

It is deliberately a 1-D sensitivity sweep, NOT a full MCTS/backward induction:
if moving the liquidation day shifts balance by <~2%, a perfect endgame solver
cannot flip a close game and the compute is better spent elsewhere. The single-
agent (vs PASS) number is an UPPER BOUND on real-game leverage, because a real
opponent also optimizes, so the marginal endgame gain in a live match is <= this.

Usage:
  ./.venv/bin/python tools/endgame_solve.py --seeds 0,1,2,3,4 \
      --liquidate-days 24,26,27,28,29,31
"""
from __future__ import annotations
import argparse
import json
import os
import statistics
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)


def run_one(liquidate_day, seed, opponent):
    """Run one full 30-day game with the endgame trigger monkeypatched."""
    import kaggle_environments
    from src.agent import market_planner as mp
    from src.agent.contracts import RunMode, set_run_mode
    from src.agent.policy import reset_sessions
    from src.agent.policy import agent

    mp.LIQUIDATE_FROM_DAY = liquidate_day  # monkeypatch the endgame trigger
    set_run_mode(RunMode.LOCAL_DEV)
    reset_sessions()
    env = kaggle_environments.make("kaggriculture", configuration={"seed": seed})
    env.run([agent, opponent])
    return float(env.state[0].reward or 0.0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", default="0,1,2,3,4")
    ap.add_argument("--liquidate-days", default="24,26,27,28,29,31")
    ap.add_argument("--opponent", default="pass")
    args = ap.parse_args()

    os.chdir(ROOT)
    seeds = [int(s) for s in args.seeds.split(",") if s != ""]
    days = [int(d) for d in args.liquidate_days.split(",") if d != ""]
    baseline_day = 28

    rows = []
    for d in days:
        rewards = [run_one(d, s, args.opponent) for s in seeds]
        rows.append({
            "liquidate_from_day": d,
            "mean": round(statistics.fmean(rewards), 1),
            "min": round(min(rewards), 1),
            "rewards": [round(r, 1) for r in rewards],
        })

    base = next(r for r in rows if r["liquidate_from_day"] == baseline_day)
    print(f"seeds={seeds} opponent={args.opponent} (single-agent upper bound)")
    print(f"{'liq_day':>8} {'mean':>10} {'min':>10} {'dmean_vs28':>12}")
    for r in rows:
        dm = r["mean"] - base["mean"]
        print(f"{r['liquidate_from_day']:>8} {r['mean']:>10.0f} {r['min']:>10.0f} {dm:>+12.0f}")

    out = {"seeds": seeds, "opponent": args.opponent,
           "baseline_day": baseline_day, "rows": rows}
    os.makedirs("replay_catalog/references", exist_ok=True)
    with open("replay_catalog/references/endgame_solve.json", "w") as fh:
        json.dump(out, fh, indent=2)
    print("wrote replay_catalog/references/endgame_solve.json")


if __name__ == "__main__":
    raise SystemExit(main())
