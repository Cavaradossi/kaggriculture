#!/usr/bin/env python3
"""Observe-only: TOP10 event envelope. Not teacher labels."""
from __future__ import annotations

import argparse
import json
import os
import statistics
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from tools.replay_io import load_episode, team_seat  # noqa: E402


def land2_day(record):
    for event in record.get("land_unlocks") or []:
        if int(event.get("total_quadrants") or 0) >= 2:
            try:
                return int(event.get("day"))
            except (TypeError, ValueError):
                return None
    return None


def summarize_team(team, replay_root):
    rows = []
    for chosen in team.get("episodes") or []:
        eid = int(chosen["episode_id"])
        path = os.path.join(replay_root, "episode-%s-replay.json" % eid)
        if not os.path.isfile(path):
            rows.append({"episode_id": eid, "missing": True})
            continue
        replay = load_episode(path)
        seat = chosen.get("seat")
        if seat is None:
            seat = team_seat(replay, team["team_name"])
        rewards = replay.get("rewards") or [0, 0]
        ours = float(rewards[int(seat)])
        opp = float(rewards[1 - int(seat)])
        seats = replay.get("info", {})
        # metrics from catalog if present later; compute land from steps via seats in record
        rec = {
            "episode_id": eid,
            "seat": int(seat),
            "our_reward": ours,
            "opp_reward": opp,
            "win": ours > opp,
            "draw": ours == opp,
            "loss": ours < opp,
        }
        rows.append(rec)
    wins = sum(1 for r in rows if r.get("win"))
    losses = sum(1 for r in rows if r.get("loss"))
    draws = sum(1 for r in rows if r.get("draw"))
    return {
        "rank": team.get("rank"),
        "team_name": team.get("team_name"),
        "leaderboard_score": team.get("leaderboard_score"),
        "submission_id": team.get("submission_id"),
        "n": len(rows),
        "wins": wins,
        "draws": draws,
        "losses": losses,
        "episodes": rows,
        "warning": "open-loop replay; not a teacher",
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--replay-root", required=True)
    ap.add_argument("--output", required=True)
    args = ap.parse_args()
    with open(args.manifest, encoding="utf-8") as fh:
        man = json.load(fh)
    teams = [summarize_team(t, args.replay_root) for t in man.get("leaderboard") or []]
    payload = {
        "kind": "observe_envelope_wld",
        "captured_at": man.get("captured_at"),
        "n_teams": len(teams),
        "teams": teams,
        "not_teacher": True,
    }
    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)
    with open(args.output, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=2, ensure_ascii=False)
        fh.write("\n")
    print(json.dumps({
        "teams": len(teams),
        "output": args.output,
        "wl": [(t["team_name"], t["wins"], t["losses"]) for t in teams],
    }, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
