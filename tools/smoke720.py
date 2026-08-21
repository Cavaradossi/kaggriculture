#!/usr/bin/env python3
"""Run the packaged entrypoint semantics for a complete 720-turn episode.

This is deliberately an *agent* smoke test, not an environment smoke test:
the candidate is loaded from the root ``main.py`` file exactly as Kaggle loads
a submission.  A historical version ran ``pass`` vs ``pass`` and could remain
green while the submitted agent was completely broken.
"""
from __future__ import annotations

import os
import time

from kaggle_environments import make


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AGENT_FILE = os.path.join(ROOT, "main.py")


def main():
    t0 = time.perf_counter()
    env = make("kaggriculture", configuration={"seed": 0})
    env.run([AGENT_FILE, "pass"])
    elapsed = time.perf_counter() - t0

    status_list = [s.status for s in env.state]
    reward_list = [s.reward for s in env.state]
    num_steps = len(env.steps)
    candidate_actions = [
        step[0].action for step in env.steps
        if step and getattr(step[0], "action", None)
    ]
    non_empty = sum(
        action != {"farmer": ["PASS"], "hands": [], "market": []}
        for action in candidate_actions
    )

    print("agent :", AGENT_FILE)
    print("steps :", num_steps, "(expect 720)")
    print("status:", status_list, "(expect ['DONE', 'DONE'])")
    print("reward:", reward_list)
    print("non-empty candidate actions:", non_empty)
    print("t_episode = %.3fs" % elapsed)

    assert num_steps == 720
    assert status_list == ["DONE", "DONE"]
    assert reward_list[0] > 3000.0, "candidate never converted its opening into income"
    assert non_empty > 0, "candidate emitted only the engine default PASS"
    print("SMOKE720 AGENT OK")


if __name__ == "__main__":
    main()
