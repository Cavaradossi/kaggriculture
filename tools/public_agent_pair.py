"""Paired measurement of isolated file agents versus this worktree's production."""
from __future__ import annotations

import argparse
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from kaggle_environments import make  # noqa: E402
from src.agent.contracts import RunMode, set_run_mode  # noqa: E402
from src.agent.policy import reset_sessions  # noqa: E402
from tools.winrate_gate import (  # noqa: E402
    IsolatedFileAgent, cvar10, seed_cluster_summary, wilson_ci,
)


def _sell_count(action):
    market = (action or {}).get("market") or []
    n = 0
    for order in market:
        if order and order[0] == "SELL":
            n += 1
    return n


def _tile_count(observation, player):
    farms = observation.get("farms") or []
    if player >= len(farms):
        return 0
    tiles = farms[player].get("tiles") or []
    if not tiles:
        return 0
    return len(tiles) * len(tiles[0] or [])


def _land2_day(steps, player):
    for step in steps:
        observation = step[player].observation
        farms = observation.get("farms") or []
        if player >= len(farms):
            continue
        unlocked = farms[player].get("unlocked_quadrants") or []
        if len(unlocked) >= 3:
            return int(observation.get("day", -1))
    return None


def play(candidate_path, opponent_path, seed, candidate_first,
         candidate, opponent):
    set_run_mode(RunMode.LOCAL_DEV)
    reset_sessions()
    candidate.reset()
    opponent.reset()
    agents = [candidate, opponent] if candidate_first else [opponent, candidate]
    env = make("kaggriculture", configuration={"seed": seed})
    env.run(agents)
    own = 0 if candidate_first else 1
    other = 1 - own
    cand_sell = 0
    opp_sell = 0
    for step in env.steps:
        cand_sell += _sell_count(getattr(step[own], "action", None))
        opp_sell += _sell_count(getattr(step[other], "action", None))
    last = env.steps[-1]
    return {
        "seed": seed,
        "candidate_first": candidate_first,
        "candidate_reward": env.state[own].reward,
        "control_reward": env.state[other].reward,
        "status": [env.state[0].status, env.state[1].status],
        "candidate_sells": cand_sell,
        "control_sells": opp_sell,
        "candidate_land2_day": _land2_day(env.steps, own),
        "control_land2_day": _land2_day(env.steps, other),
        "candidate_tiles": _tile_count(last[own].observation, own),
        "control_tiles": _tile_count(last[other].observation, other),
    }


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--candidate", required=True)
    parser.add_argument("--opponent", default=os.path.join(ROOT, "main.py"))
    parser.add_argument("--seeds", default="2200-2215")
    parser.add_argument("--out-json", required=True)
    args = parser.parse_args(argv)

    if "-" in args.seeds and "," not in args.seeds:
        lo, hi = args.seeds.split("-", 1)
        seeds = list(range(int(lo), int(hi) + 1))
    else:
        seeds = [int(item) for item in args.seeds.split(",") if item != ""]

    os.makedirs(os.path.dirname(os.path.abspath(args.out_json)), exist_ok=True)
    rows = []
    with IsolatedFileAgent(args.candidate, startup_timeout=60.0, action_timeout=15.0) as candidate, \
            IsolatedFileAgent(args.opponent, startup_timeout=60.0, action_timeout=15.0) as opponent:
        for seed in seeds:
            for candidate_first in (True, False):
                row = play(args.candidate, args.opponent, seed, candidate_first,
                           candidate, opponent)
                rows.append(row)
                print(
                    "seed=%s first=%s cand=%.0f ctrl=%.0f sells=%s/%s land2=%s/%s %s"
                    % (seed, candidate_first, row["candidate_reward"],
                       row["control_reward"], row["candidate_sells"],
                       row["control_sells"], row["candidate_land2_day"],
                       row["control_land2_day"], row["status"]),
                    flush=True,
                )

    games = [(row["seed"], row["candidate_reward"], row["control_reward"],
              "DONE" if row["status"] == ["DONE", "DONE"] else "CRASH")
             for row in rows]
    clusters = seed_cluster_summary(games)
    cand_rewards = [row["candidate_reward"] for row in rows]
    ctrl_rewards = [row["control_reward"] for row in rows]
    payload = {
        "candidate": os.path.abspath(args.candidate),
        "opponent": os.path.abspath(args.opponent),
        "seeds": seeds,
        "rows": rows,
        "clusters": clusters,
        "candidate_mean": sum(cand_rewards) / len(cand_rewards),
        "control_mean": sum(ctrl_rewards) / len(ctrl_rewards),
        "candidate_cvar10": cvar10(cand_rewards),
        "control_cvar10": cvar10(ctrl_rewards),
        "candidate_mean_sells": sum(row["candidate_sells"] for row in rows) / len(rows),
        "control_mean_sells": sum(row["control_sells"] for row in rows) / len(rows),
        "crashes": sum(1 for row in rows if row["status"] != ["DONE", "DONE"]),
        "wilson": list(wilson_ci(clusters["wins"] + 0.5 * clusters["draws"], clusters["n"])),
    }
    with open(args.out_json, "w", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=2)
        handle.write("\n")
    print("wrote", args.out_json)
    print(
        "W/D/L=%s/%s/%s Wilson=[%.3f,%.3f] mean cand/ctrl=%.1f/%.1f CVaR10=%.1f/%.1f sells=%.1f/%.1f crashes=%s"
        % (clusters["wins"], clusters["draws"], clusters["losses"],
           payload["wilson"][0], payload["wilson"][1],
           payload["candidate_mean"], payload["control_mean"],
           payload["candidate_cvar10"], payload["control_cvar10"],
           payload["candidate_mean_sells"], payload["control_mean_sells"],
           payload["crashes"])
    )
    return 0 if payload["crashes"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
