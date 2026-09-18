"""Deterministic file-agent H2H for hash-sensitive OSS successors.

This is an offline intake helper. It pins PYTHONHASHSEED before spawning
isolated agents and uses reload_on_reset=True so module-level state does not
leak across paired games.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
from pathlib import Path

os.environ.setdefault("PYTHONHASHSEED", "0")
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from kaggle_environments import make  # noqa: E402

from tools.isolated_file_agent import IsolatedFileAgent  # noqa: E402


def wilson(successes: float, n: int, z: float = 1.959963984540054):
    if n <= 0:
        return (0.0, 0.0)
    p = successes / n
    denom = 1.0 + z * z / n
    center = p + z * z / (2 * n)
    delta = z * math.sqrt((p * (1 - p) + z * z / (4 * n)) / n)
    return ((center - delta) / denom, (center + delta) / denom)


def run_game(left, right, seed: int, left_seat: int):
    env = make("kaggriculture", configuration={"seed": int(seed)})
    if left_seat == 0:
        env.run([left, right])
        cand_reward = float(env.state[0].reward or 0.0)
        ctrl_reward = float(env.state[1].reward or 0.0)
        status = [str(env.state[0].status), str(env.state[1].status)]
    else:
        env.run([right, left])
        cand_reward = float(env.state[1].reward or 0.0)
        ctrl_reward = float(env.state[0].reward or 0.0)
        status = [str(env.state[1].status), str(env.state[0].status)]
    return {
        "seed": int(seed),
        "candidate_seat": int(left_seat),
        "candidate_reward": cand_reward,
        "control_reward": ctrl_reward,
        "margin": cand_reward - ctrl_reward,
        "status": status,
    }


def summarize(rows):
    clusters = []
    wins = draws = losses = crashes = 0
    game_wins = game_draws = game_losses = 0
    by_seed = {}
    for row in rows:
        if row["status"] != ["DONE", "DONE"]:
            crashes += 1
        if row["margin"] > 0:
            game_wins += 1
        elif row["margin"] < 0:
            game_losses += 1
        else:
            game_draws += 1
        by_seed.setdefault(row["seed"], []).append(row)
    for seed, games in sorted(by_seed.items()):
        margin = sum(g["margin"] for g in games)
        if margin > 0:
            outcome = 1.0
            wins += 1
        elif margin < 0:
            outcome = 0.0
            losses += 1
        else:
            outcome = 0.5
            draws += 1
        clusters.append({
            "seed": seed,
            "games": len(games),
            "margin_sum": margin,
            "mean_margin": margin / len(games),
            "outcome": outcome,
        })
    n = len(clusters)
    score = (wins + 0.5 * draws) / n if n else 0.0
    ci_low, ci_high = wilson(wins + 0.5 * draws, n)
    return {
        "n": n,
        "wins": wins,
        "draws": draws,
        "losses": losses,
        "paired_score": score,
        "ci_low": ci_low,
        "ci_high": ci_high,
        "game_count": len(rows),
        "game_wins": game_wins,
        "game_draws": game_draws,
        "game_losses": game_losses,
        "crashes": crashes,
        "clusters": clusters,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--candidate", required=True)
    parser.add_argument("--control", required=True)
    parser.add_argument("--seeds", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    seeds = [int(part) for part in args.seeds.split(",") if part.strip()]
    rows = []
    with IsolatedFileAgent(args.candidate, startup_timeout=120, action_timeout=120,
                           reload_on_reset=True) as cand, \
            IsolatedFileAgent(args.control, startup_timeout=120, action_timeout=120,
                              reload_on_reset=True) as ctrl:
        for seed in seeds:
            for seat in (0, 1):
                cand.reset()
                ctrl.reset()
                rows.append(run_game(cand, ctrl, seed, seat))
    report = {
        "candidate": str(Path(args.candidate)),
        "control": str(Path(args.control)),
        "seeds": seeds,
        "hashseed": os.environ.get("PYTHONHASHSEED"),
        "reload_on_reset": True,
        "rows": rows,
        **summarize(rows),
    }
    report["verdict"] = (
        "STRICTLY_BETTER"
        if report["wins"] > 0 and report["losses"] == 0 and report["ci_low"] > 0.5
        else "WORSE"
        if report["wins"] == 0 and report["losses"] > 0
        else "INCONCLUSIVE"
    )
    Path(args.out).write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps({k: report[k] for k in (
        "verdict", "n", "wins", "draws", "losses", "paired_score",
        "ci_low", "ci_high", "game_count", "game_wins", "game_draws",
        "game_losses", "crashes")}, indent=2))


if __name__ == "__main__":
    main()
