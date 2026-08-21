#!/usr/bin/env python3
"""Play a file agent against a frozen public-replay seat. Offline Falsify only."""
from __future__ import annotations

import argparse
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
PARENT = os.path.abspath(os.path.join(ROOT, ".."))
if PARENT not in sys.path:
    sys.path.insert(0, PARENT)

from tools.replay_io import load_episode  # noqa: E402


def file_replay_agent(path, seat):
    replay = load_episode(path)
    seat = int(seat)
    canned = []
    for row in replay.get("steps") or []:
        if not isinstance(row, list) or seat >= len(row):
            canned.append({"farmer": ["PASS"], "hands": [], "market": []})
            continue
        item = row[seat] or {}
        action = item.get("action")
        if isinstance(action, dict):
            canned.append(action)
        else:
            canned.append({"farmer": ["PASS"], "hands": [], "market": []})

    def agent(obs, _config):
        try:
            step = int(obs.get("step", 0) or 0)
        except (TypeError, ValueError):
            step = 0
        if 0 <= step < len(canned):
            return canned[step]
        return {"farmer": ["PASS"], "hands": [], "market": []}

    return agent


def run_one(cand_path, replay_path, replay_seat, candidate_first):
    from kaggle_environments import make
    from src.agent.contracts import RunMode, set_run_mode
    from tools.obs_codec import terminal_rewards
    from tools.winrate_gate import IsolatedFileAgent

    set_run_mode(RunMode.LOCAL_DEV)
    replay = load_episode(replay_path)
    info = replay.get("info") or {}
    seed = info.get("seed")
    opp_seat = int(replay_seat)
    opp = file_replay_agent(replay_path, opp_seat)
    rec = {
        "replay_path": replay_path,
        "replay_seat": opp_seat,
        "candidate_first": bool(candidate_first),
        "replay_seed": seed,
        "crash": False,
        "illegal": False,
    }
    try:
        with IsolatedFileAgent(cand_path) as cand:
            cand.reset()
            cfg = {}
            if seed is not None:
                cfg["seed"] = int(seed)
            env = make("kaggriculture", configuration=cfg)
            agents = [cand, opp] if candidate_first else [opp, cand]
            env.run(agents)
            rewards = terminal_rewards(env)
            if candidate_first:
                rec["candidate_reward"] = float(rewards[0])
                rec["opponent_reward"] = float(rewards[1])
                rec["status_candidate"] = str(env.state[0].status)
                rec["status_opponent"] = str(env.state[1].status)
            else:
                rec["candidate_reward"] = float(rewards[1])
                rec["opponent_reward"] = float(rewards[0])
                rec["status_candidate"] = str(env.state[1].status)
                rec["status_opponent"] = str(env.state[0].status)
            rec["game_margin"] = rec["candidate_reward"] - rec["opponent_reward"]
            rec["win"] = rec["game_margin"] > 0
    except Exception as exc:
        rec["crash"] = True
        rec["error"] = "%s: %s" % (type(exc).__name__, exc)
        rec["game_margin"] = 0.0
        rec["win"] = False
    return rec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--candidate", required=True)
    ap.add_argument("--replay", required=True)
    ap.add_argument("--replay-seat", type=int, required=True)
    ap.add_argument("--candidate-first", action="store_true")
    ap.add_argument("--output")
    args = ap.parse_args()
    rec = run_one(args.candidate, args.replay, args.replay_seat, args.candidate_first)
    print(json.dumps(rec, ensure_ascii=False, indent=2))
    if args.output:
        os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)
        with open(args.output, "w", encoding="utf-8") as fh:
            json.dump(rec, fh, indent=2, ensure_ascii=False)
            fh.write("\n")
    return 1 if rec.get("crash") or rec.get("illegal") else 0


if __name__ == "__main__":
    raise SystemExit(main())
