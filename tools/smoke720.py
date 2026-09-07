#!/usr/bin/env python3
"""Run the packaged entrypoint semantics for a complete 720-turn episode.

This is deliberately an *agent* smoke test, not an environment smoke test:
the candidate is loaded from the root ``main.py`` file exactly as Kaggle loads
a submission.  A historical version ran ``pass`` vs ``pass`` and could remain
green while the submitted agent was completely broken.
"""
from __future__ import annotations

import argparse
import os
import time

from kaggle_environments import make


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AGENT_FILE = os.path.join(ROOT, "main.py")


def run_smoke(agent_file, seed, candidate_first=True):
    t0 = time.perf_counter()
    env = make("kaggriculture", configuration={"seed": seed})
    pair = [agent_file, "pass"] if candidate_first else ["pass", agent_file]
    env.run(pair)
    elapsed = time.perf_counter() - t0
    seat = 0 if candidate_first else 1
    status_list = [s.status for s in env.state]
    reward_list = [s.reward for s in env.state]
    num_steps = len(env.steps)
    candidate_actions = [
        step[seat].action for step in env.steps
        if step and getattr(step[seat], "action", None)
    ]
    empty = {"farmer": ["PASS"], "hands": [], "market": []}
    non_empty = sum(action != empty for action in candidate_actions)
    return {
        "agent": agent_file,
        "seed": seed,
        "candidate_first": candidate_first,
        "steps": num_steps,
        "status": status_list,
        "reward": reward_list,
        "candidate_reward": reward_list[seat],
        "non_empty": non_empty,
        "elapsed": elapsed,
    }


def _check(row):
    print("agent :", row["agent"])
    print("seed  :", row["seed"], "candidate_first=", row["candidate_first"])
    print("steps :", row["steps"], "(expect 720)")
    print("status:", row["status"], "(expect ['DONE', 'DONE'])")
    print("reward:", row["reward"])
    print("non-empty candidate actions:", row["non_empty"])
    print("t_episode = %.3fs" % row["elapsed"])
    assert row["steps"] == 720
    assert row["status"] == ["DONE", "DONE"]
    assert row["candidate_reward"] > 3000.0, "candidate never converted its opening into income"
    assert row["non_empty"] > 0, "candidate emitted only the engine default PASS"
    print("SMOKE720 AGENT OK")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--agent", default=AGENT_FILE)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--both-seats", action="store_true")
    args = parser.parse_args()
    agent_file = os.path.abspath(args.agent)
    seats = [True, False] if args.both_seats else [True]
    for candidate_first in seats:
        _check(run_smoke(agent_file, args.seed, candidate_first))


if __name__ == "__main__":
    main()
