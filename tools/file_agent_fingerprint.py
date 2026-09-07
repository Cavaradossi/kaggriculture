"""Seed-0 versus PASS action digest for isolated file agents."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from kaggle_environments import make  # noqa: E402


def action_digest(agent_file, seed=0, candidate_first=True):
    env = make("kaggriculture", configuration={"seed": seed})
    pair = [agent_file, "pass"] if candidate_first else ["pass", agent_file]
    env.run(pair)
    seat = 0 if candidate_first else 1
    digest = hashlib.sha256()
    for step in env.steps:
        action = getattr(step[seat], "action", None)
        blob = json.dumps(action, sort_keys=True, separators=(",", ":")).encode()
        digest.update(len(blob).to_bytes(8, "big"))
        digest.update(blob)
    reward = env.state[seat].reward
    status = [item.status for item in env.state]
    return {
        "agent": os.path.abspath(agent_file),
        "seed": seed,
        "candidate_first": candidate_first,
        "digest": digest.hexdigest(),
        "reward": reward,
        "status": status,
        "steps": len(env.steps),
    }


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("agent")
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--seat1", action="store_true")
    args = parser.parse_args(argv)
    row = action_digest(args.agent, args.seed, candidate_first=not args.seat1)
    print(json.dumps(row, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
