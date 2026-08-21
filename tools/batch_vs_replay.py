#!/usr/bin/env python3
"""Batch open-loop Falsify: file agent vs TOP team replay seats."""
from __future__ import annotations

import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from tools.teacher_vs_replay import run_one  # noqa: E402


def main():
    man_path = sys.argv[1]
    replay_root = sys.argv[2]
    cand = sys.argv[3]
    team_rank = int(sys.argv[4])
    out_path = sys.argv[5]
    with open(man_path, encoding="utf-8") as fh:
        man = json.load(fh)
    team = next(t for t in man["leaderboard"] if int(t["rank"]) == team_rank)
    games = []
    for chosen in team["episodes"]:
        path = os.path.join(replay_root, "episode-%s-replay.json" % chosen["episode_id"])
        rec = run_one(cand, path, int(chosen["seat"]), candidate_first=False)
        rec["episode_id"] = chosen["episode_id"]
        games.append(rec)
        print("episode", chosen["episode_id"], "margin", rec.get("game_margin"),
              "win", rec.get("win"), "crash", rec.get("crash"), flush=True)
    wins = sum(1 for g in games if g.get("win") and not g.get("crash"))
    payload = {
        "kind": "open_loop_replay_falsify",
        "warning": "Winning a frozen trace is not beating that team's live policy.",
        "team": team["team_name"],
        "rank": team["rank"],
        "candidate": cand,
        "n": len(games),
        "wins": wins,
        "crashes": sum(1 for g in games if g.get("crash")),
        "mean_margin": sum(float(g.get("game_margin") or 0) for g in games) / max(1, len(games)),
        "games": games,
    }
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=2, ensure_ascii=False)
        fh.write("\n")
    print(json.dumps({k: payload[k] for k in ("team", "n", "wins", "mean_margin", "crashes")},
                     ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
