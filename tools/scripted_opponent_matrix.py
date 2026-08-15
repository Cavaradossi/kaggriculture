#!/usr/bin/env python3
"""Run current agent against offline scripted opponent archetypes."""
from __future__ import annotations

import argparse
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from kaggle_environments import make  # noqa: E402
from main import agent as candidate_agent  # noqa: E402
from src.agent.contracts import RunMode, set_run_mode  # noqa: E402
from src.agent.policy import reset_sessions  # noqa: E402
from tools.scripted_opponents import available_archetypes, make_scripted_opponent  # noqa: E402
from tools.winrate_gate import seed_cluster_summary  # noqa: E402


def parse_seeds(raw):
    return [int(token) for token in raw.split(",") if token != ""]


def run_one(opponent_name, seed, candidate_first):
    set_run_mode(RunMode.LOCAL_DEV)
    reset_sessions()
    opponent = make_scripted_opponent(opponent_name)
    agents = [candidate_agent, opponent] if candidate_first else [opponent, candidate_agent]
    env = make("kaggriculture", configuration={"seed": seed})
    env.run(agents)
    own = 0 if candidate_first else 1
    other = 1 - own
    return {
        "opponent": opponent_name,
        "seed": seed,
        "candidate_first": candidate_first,
        "candidate_reward": env.state[own].reward,
        "opponent_reward": env.state[other].reward,
        "candidate_status": env.state[own].status,
        "opponent_status": env.state[other].status,
    }


def summarize(rows):
    games = [
        (
            (row["opponent"], row["seed"]),
            row["candidate_reward"],
            row["opponent_reward"],
            row["candidate_status"],
        )
        for row in rows
    ]
    clusters = seed_cluster_summary(games)
    rewards = [row["candidate_reward"] for row in rows]
    return {
        "games": len(rows),
        "clusters": clusters["n"],
        "wins": clusters["wins"],
        "draws": clusters["draws"],
        "losses": clusters["losses"],
        "paired_score": clusters["paired_score"],
        "ci_low": clusters["ci_low"],
        "ci_high": clusters["ci_high"],
        "mean_reward": sum(rewards) / len(rewards) if rewards else 0.0,
        "min_reward": min(rewards) if rewards else 0.0,
        "candidate_crashes": sum(1 for row in rows if row["candidate_status"] != "DONE"),
        "opponent_crashes": sum(1 for row in rows if row["opponent_status"] != "DONE"),
    }


def build_report(opponents, seeds, mirror=True):
    rows = []
    seats = (True, False) if mirror else (True,)
    for opponent in opponents:
        for seed in seeds:
            for candidate_first in seats:
                rows.append(run_one(opponent, seed, candidate_first))
    by_opponent = {
        opponent: summarize([row for row in rows if row["opponent"] == opponent])
        for opponent in opponents
    }
    return {
        "id": "scripted-opponent-matrix-001",
        "schema_version": 1,
        "status": "FOUNDATION_COMPLETE",
        "scope": "offline scripted opponent matrix; not a promotion gate by itself",
        "opponents": list(opponents),
        "seeds": list(seeds),
        "mirror": mirror,
        "summary": summarize(rows),
        "summary_by_opponent": by_opponent,
        "rows": rows,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--opponents", default="all")
    parser.add_argument("--seeds", default="0,1")
    parser.add_argument("--no-mirror", action="store_true")
    parser.add_argument("--out-json", required=True)
    args = parser.parse_args()

    opponents = available_archetypes() if args.opponents == "all" else tuple(
        token for token in args.opponents.split(",") if token
    )
    unknown = sorted(set(opponents) - set(available_archetypes()))
    if unknown:
        parser.error("unknown scripted opponents: %s" % ",".join(unknown))
    report = build_report(opponents, parse_seeds(args.seeds), mirror=not args.no_mirror)
    os.makedirs(os.path.dirname(os.path.abspath(args.out_json)), exist_ok=True)
    with open(args.out_json, "w", encoding="utf-8") as handle:
        json.dump(report, handle, indent=2, sort_keys=True)
        handle.write("\n")
    print(
        "scripted_matrix opponents={opp} games={games} score={score:.3f} output={out}".format(
            opp=len(opponents),
            games=report["summary"]["games"],
            score=report["summary"]["paired_score"],
            out=args.out_json,
        )
    )
    return 0 if report["summary"]["candidate_crashes"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
