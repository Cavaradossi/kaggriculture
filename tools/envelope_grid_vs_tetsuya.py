#!/usr/bin/env python3
"""Envelope-constrained strategy.json search vs frozen tetsuya traces. Offline."""
from __future__ import annotations

import json
import os
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from tools.teacher_vs_replay import run_one  # noqa: E402

PARENT = os.path.abspath(os.path.join(ROOT, ".."))
YARN = os.path.join(PARENT, ".wt_yarn_herd14", "dist", "yarn-herd14-on")
OUT_DIST = os.path.join(ROOT, "dist", "grid-cells")


def _ignore(directory, names):
    return {n for n in names if n == "__pycache__" or n.endswith(".pyc")}


def make_cell(name, patch):
    dest = os.path.join(OUT_DIST, name)
    if os.path.isdir(dest):
        shutil.rmtree(dest)
    shutil.copytree(YARN, dest, ignore=_ignore)
    path = os.path.join(dest, "src", "agent", "params", "strategy.json")
    with open(path, encoding="utf-8") as fh:
        strat = json.load(fh)
    staged = (strat.get("params") or {}).get("staged_cap2") or {}
    staged.update(patch)
    strat.setdefault("params", {})["staged_cap2"] = staged
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(strat, fh, indent=2)
        fh.write("\n")
    return os.path.join(dest, "main.py")


def eval_cell(name, cand, team, replay_root):
    games = []
    for chosen in team["episodes"]:
        path = os.path.join(replay_root, "episode-%s-replay.json" % chosen["episode_id"])
        rec = run_one(cand, path, int(chosen["seat"]), candidate_first=False)
        rec["episode_id"] = chosen["episode_id"]
        games.append(rec)
        print(name, chosen["episode_id"], "margin", rec.get("game_margin"),
              "win", rec.get("win"), flush=True)
    wins = sum(1 for g in games if g.get("win") and not g.get("crash"))
    return {
        "name": name,
        "n": len(games),
        "wins": wins,
        "crashes": sum(1 for g in games if g.get("crash")),
        "mean_margin": sum(float(g.get("game_margin") or 0) for g in games) / max(1, len(games)),
        "games": games,
    }


def main():
    man_path, replay_root, out_path = sys.argv[1], sys.argv[2], sys.argv[3]
    with open(man_path, encoding="utf-8") as fh:
        man = json.load(fh)
    team = next(t for t in man["leaderboard"] if int(t["rank"]) == 1)
    cells = [
        ("yarn14", {}),
        ("land_day7", {"first_land_day": 7}),
        ("min_herd4", {"first_land_min_herd": 4}),
        ("max_paid3", {"max_paid_land": 3}),
        ("land_day6_herd4_paid3", {
            "first_land_day": 6,
            "first_land_min_herd": 4,
            "max_paid_land": 3,
        }),
    ]
    results = []
    for name, patch in cells:
        cand = make_cell(name, patch)
        results.append(eval_cell(name, cand, team, replay_root))
    ranked = sorted(results, key=lambda r: (r["wins"], r["mean_margin"]), reverse=True)
    payload = {
        "kind": "envelope_grid_vs_tetsuya_open_loop",
        "warning": "Open-loop traces; not live tetsuya. Do not distill from a cell that only exploits non-reactive replay.",
        "team": team["team_name"],
        "ranked": [{"name": r["name"], "wins": r["wins"], "mean_margin": r["mean_margin"]}
                   for r in ranked],
        "cells": results,
    }
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=2, default=str, ensure_ascii=False)
        fh.write("\n")
    print(json.dumps(payload["ranked"], ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
