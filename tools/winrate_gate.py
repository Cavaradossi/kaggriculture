"""Paired win-rate gate: prove the candidate beats a baseline, excluding luck.

The frozen double gate (`run_replay_pool.py`) only reports mean/min absolute
reward over 6 episodes -- far too few games to separate a real improvement
from noise, and it optimizes the wrong objective (absolute reward, not win
rate). This tool upgrades that to a *paired* evaluation:

  - it tallies win / draw / loss per game (candidate balance vs opponent
    balance),
  - it reports a Wilson 95% confidence interval on the paired win rate, and
  - it can compare mean/min balance + win rate against a stored baseline
    (the last submission's pool run) with `--baseline-json`.

Modes
-----
  --pool           candidate vs every seat of the frozen replay pool (real
                   opponents; the controlled "field"). Default.
  --builtin X      candidate vs a built-in opponent (pass|random|starter)
                   over --seeds.

Options
-------
  --seeds 0,1,...  seed list for --builtin (default 0..7)
  --baseline-json F compare against a stored result, e.g.
                   {"mean_reward":..,"min_reward":..,"win_rate":..}.
  --out-json F     write this run's {mean_reward,min_reward,win_rate} for use
                   as a future --baseline-json.
  --no-mirror      run candidate only as seat 0 (skip the mirrored seat).

Verdict
-------
  STRICTLY_BETTER  win-rate Wilson CI low > 0.5 AND mean non-regressed
  WORSE             win-rate Wilson CI high < 0.5 (or mean regressed vs baseline)
  INCONCLUSIVE      otherwise

Exit code is 0; the verdict is informational. Use --require-better to make a
non-STRICTLY_BETTER result exit non-zero (for a submit gate).
"""
import argparse
import json
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from kaggle_environments import make  # noqa: E402
from main import agent as candidate  # noqa: E402
from src.agent.contracts import RunMode, set_run_mode  # noqa: E402
from src.agent.policy import reset_sessions  # noqa: E402
from tests.fixtures.replay_opponents import load_pool, replay_agent  # noqa: E402


def wilson_ci(k, n, z=1.96):
    """Wilson score interval for a binomial proportion k/n."""
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    denom = 1 + z * z / n
    center = (p + z * z / (2 * n)) / denom
    margin = (z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))) / denom
    return (max(0.0, center - margin), min(1.0, center + margin))


def run_game(opp, seed, candidate_first):
    set_run_mode(RunMode.LOCAL_DEV)
    reset_sessions()
    agents = [candidate, opp] if candidate_first else [opp, candidate]
    env = make("kaggriculture", configuration={"seed": seed})
    env.run(agents)
    own = 0 if candidate_first else 1
    other = 1 - own
    return env.state[own].reward, env.state[other].reward, env.state[own].status


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["pool", "builtin"], default="pool")
    ap.add_argument("--builtin", default="pass")
    ap.add_argument("--seeds", default="0,1,2,3,4,5,6,7")
    ap.add_argument("--baseline-json", default=None)
    ap.add_argument("--out-json", default=None)
    ap.add_argument("--no-mirror", action="store_true")
    ap.add_argument("--require-better", action="store_true")
    args = ap.parse_args()

    games = []  # (seed, cand_reward, opp_reward, status)
    if args.mode == "pool":
        for ep in load_pool()["episodes"]:
            for source_seat in (0, 1):
                opp = replay_agent(ep["episode_id"], source_seat)
                seats = [True, False] if not args.no_mirror else [True]
                for cand_first in seats:
                    cr, orr, st = run_game(opp, ep["seed"], cand_first)
                    games.append((ep["seed"], cr, orr, st))
    else:
        seeds = [int(s) for s in args.seeds.split(",") if s != ""]
        seats = [True, False] if not args.no_mirror else [True]
        for seed in seeds:
            for cand_first in seats:
                cr, orr, st = run_game(args.builtin, seed, cand_first)
                games.append((seed, cr, orr, st))

    wins = sum(1 for _, cr, orr, _ in games if cr > orr)
    draws = sum(1 for _, cr, orr, _ in games if cr == orr)
    losses = sum(1 for _, cr, orr, _ in games if cr < orr)
    n = len(games)
    wr_excl = wins / (wins + losses) if (wins + losses) else 0.0
    ci_low, ci_high = wilson_ci(wins, wins + losses)
    mean_cand = sum(cr for _, cr, _, _ in games) / n if n else 0.0
    min_cand = min((cr for _, cr, _, _ in games), default=0.0)
    crashes = sum(1 for _, _, _, st in games if st != "DONE")

    print("episode/seed,cand_reward,opp_reward,status")
    for seed, cr, orr, st in games:
        print(f"{seed},{cr},{orr},{st}")
    print("---")
    print(f"games={n} wins={wins} draws={draws} losses={losses}")
    print(f"paired_win_rate(excl draws)={wr_excl:.3f} "
          f"Wilson95%=[{ci_low:.3f},{ci_high:.3f}]")
    print(f"mean_cand={mean_cand:.1f} min_cand={min_cand:.1f} crashes={crashes}")

    verdict = "INCONCLUSIVE"
    if ci_low > 0.5:
        verdict = "STRICTLY_BETTER"
    elif ci_high < 0.5:
        verdict = "WORSE"

    if args.baseline_json:
        with open(args.baseline_json) as f:
            base = json.load(f)
        bmean = base.get("mean_reward")
        bmin = base.get("min_reward")
        bwr = base.get("win_rate")
        if bmean is not None:
            print(f"baseline mean={bmean:.1f} delta_mean={mean_cand - bmean:+.1f}")
        if bmin is not None:
            print(f"baseline min={bmin:.1f} delta_min={min_cand - bmin:+.1f}")
        if bwr is not None:
            print(f"baseline win_rate={bwr:.3f} delta_win_rate={wr_excl - bwr:+.3f}")
        if bmean is not None and mean_cand < bmean:
            verdict = "WORSE (mean regressed)"

    print(f"VERDICT={verdict}")

    if args.out_json:
        with open(args.out_json, "w") as f:
            json.dump({
                "n": n, "wins": wins, "draws": draws, "losses": losses,
                "win_rate": wr_excl, "ci_low": ci_low, "ci_high": ci_high,
                "mean_reward": mean_cand, "min_reward": min_cand,
                "crashes": crashes,
            }, f, indent=2)
        print(f"wrote {args.out_json}")

    sys.exit(1 if (args.require_better and verdict != "STRICTLY_BETTER") else 0)


if __name__ == "__main__":
    main()
