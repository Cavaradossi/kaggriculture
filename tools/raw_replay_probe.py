#!/usr/bin/env python3
"""Run an agent against one seat's recorded actions from raw Kaggle replays.

This is an open-loop diagnostic. It can reproduce pressure from a public replay
well enough to locate crashes, invalid assumptions, and broad cash divergence,
but it is not a paired win-rate gate.
"""

import argparse
import hashlib
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

from kaggle_environments import make

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.isolated_file_agent import IsolatedFileAgent  # noqa: E402


def load_replay(path):
    raw = Path(path).read_bytes()
    replay = json.loads(raw.decode("utf-8"))
    return replay, hashlib.sha256(raw).hexdigest()


def replay_action_agent(replay, seat):
    def agent(observation, _configuration):
        step = int(observation.get("step", 0))
        rows = replay.get("steps") or []
        if 0 <= step < len(rows):
            row = rows[step]
            if isinstance(row, list) and len(row) > seat:
                action = (row[seat] or {}).get("action")
                if isinstance(action, dict):
                    return action
        return {"farmer": ["PASS"], "hands": [], "market": []}

    return agent


def find_team_seat(replay, team_name):
    names = replay.get("info", {}).get("TeamNames") or []
    matches = [index for index, name in enumerate(names) if name == team_name]
    if len(matches) != 1:
        raise ValueError(f"team {team_name!r} must match exactly one seat; names={names!r}")
    return matches[0]


def run_probe(agent_path, replay_path, team_name):
    replay, raw_sha256 = load_replay(replay_path)
    our_seat = find_team_seat(replay, team_name)
    opponent_seat = 1 - our_seat
    seed = int(replay.get("info", {}).get("seed"))
    candidate = IsolatedFileAgent(agent_path)
    opponent = replay_action_agent(replay, opponent_seat)
    agents = [None, None]
    agents[our_seat] = candidate
    agents[opponent_seat] = opponent
    env = make("kaggriculture", configuration={"seed": seed})
    env.run(agents)
    rewards = [float(state.reward or 0.0) for state in env.state]
    statuses = [state.status for state in env.state]
    original_rewards = [float(value or 0.0) for value in replay.get("rewards", [0.0, 0.0])[:2]]
    return {
        "episode_id": int(replay.get("info", {}).get("EpisodeId")),
        "seed": seed,
        "teams": replay.get("info", {}).get("TeamNames"),
        "raw_path": str(Path(replay_path)).replace("\\", "/"),
        "raw_sha256": raw_sha256,
        "our_seat": our_seat,
        "opponent_seat": opponent_seat,
        "statuses": statuses,
        "replayed_rewards": rewards,
        "original_rewards": original_rewards,
        "replayed_margin": rewards[our_seat] - rewards[opponent_seat],
        "original_margin": original_rewards[our_seat] - original_rewards[opponent_seat],
        "margin_delta": (
            rewards[our_seat] - rewards[opponent_seat]
            - (original_rewards[our_seat] - original_rewards[opponent_seat])
        ),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--agent", required=True)
    parser.add_argument("--team-name", default="OnlyFarms")
    parser.add_argument("--out", required=True)
    parser.add_argument("replays", nargs="+")
    args = parser.parse_args()

    rows = [run_probe(args.agent, replay, args.team_name) for replay in args.replays]
    payload = {
        "schema_version": 1,
        "kind": "raw_replay_open_loop_probe",
        "captured_at": datetime.now(timezone.utc).isoformat(),
        "source": "python tools/raw_replay_probe.py --agent <agent> --team-name <team> --out <out> <raw replay files>",
        "agent_path": args.agent,
        "team_name": args.team_name,
        "interpretation": (
            "Open-loop replay pressure only. Results diagnose reproducibility and "
            "cash divergence against recorded opponent actions; they are not a "
            "paired win-rate claim."
        ),
        "rows": rows,
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"out": str(out), "episodes": len(rows)}, indent=2))


if __name__ == "__main__":
    main()
