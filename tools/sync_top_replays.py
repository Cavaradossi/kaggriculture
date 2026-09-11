#!/usr/bin/env python3
"""Snapshot the live leaderboard and retain representative top-team replays."""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import io
import json
import os
import sys


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from tools.replay_io import (  # noqa: E402
    discover_episode_files, episode_record, load_episode, team_seat,
)
from tools.sync_submission_replays import run_cli  # noqa: E402
from tools.replay_budget import (  # noqa: E402
    DEFAULT_BUDGET_GB,
    EPISODE_BYTES_EST,
    budget_ok,
)


def csv_rows(output, id_field):
    lines = output.splitlines()
    header = next((index for index, line in enumerate(lines)
                   if line.split(",", 1)[0] == id_field), None)
    if header is None:
        return []
    return [row for row in csv.DictReader(io.StringIO("\n".join(lines[header:])))
            if str(row.get(id_field, "")).isdigit()]


def score(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return float("-inf")


def select_submission(team_submissions, leaderboard_score):
    """Select the active submission represented by the leaderboard score."""
    if not team_submissions:
        raise ValueError("team has no active submissions")
    matching = [row for row in team_submissions
                if abs(score(row.get("publicScore")) - leaderboard_score) < 1e-9]
    candidates = matching or team_submissions
    return max(candidates, key=lambda row: (score(row.get("publicScore")),
                                            row.get("dateSubmitted", "")))


def select_episodes(rows, limit):
    completed = [row for row in rows
                 if "COMPLETED" in row.get("state", "")
                 and "PUBLIC" in row.get("type", "")]
    completed.sort(key=lambda row: (row.get("endTime", ""), int(row["id"])),
                   reverse=True)
    return completed[:limit]


def sync(top_n, episodes_per_team, replay_root, output):
    leaderboard = csv_rows(run_cli(
        "competitions", "leaderboard", "kaggriculture", "-s", "--csv",
        "--page-size", max(20, top_n)), "teamId")[:top_n]
    captured_at = dt.datetime.now(dt.timezone.utc).isoformat()
    selections = []
    records = {}

    for rank, team in enumerate(leaderboard, 1):
        team_id = int(team["teamId"])
        team_name = team["teamName"]
        leaderboard_score = score(team.get("score"))
        submissions = csv_rows(run_cli(
            "competitions", "team-submissions", team_id, "--csv"), "id")
        selected = select_submission(submissions, leaderboard_score)
        submission_id = int(selected["id"])
        episodes = select_episodes(csv_rows(run_cli(
            "competitions", "episodes", submission_id, "--csv"), "id"),
            episodes_per_team)
        if not episodes:
            raise ValueError(f"no completed public episodes for {team_name}")

        chosen = []
        destination = replay_root
        os.makedirs(destination, exist_ok=True)
        for episode in episodes:
            episode_id = int(episode["id"])
            path = os.path.join(destination, f"episode-{episode_id}-replay.json")
            if not os.path.isfile(path):
                print(f"download rank={rank} team={team_name!r} episode={episode_id}")
                run_cli("competitions", "replay", episode_id, "-p", destination)
            replay = load_episode(path)
            seat = team_seat(replay, team_name)
            record = episode_record(path, raw_root=replay_root)
            records[episode_id] = record
            chosen.append({
                "episode_id": episode_id,
                "seat": seat,
                "created_at": episode.get("createTime"),
                "ended_at": episode.get("endTime"),
            })
        selections.append({
            "rank": rank,
            "team_id": team_id,
            "team_name": team_name,
            "leaderboard_score": leaderboard_score,
            "leaderboard_submission_date": team.get("submissionDate"),
            "submission_id": submission_id,
            "submission_score_at_capture": score(selected.get("publicScore")),
            "submission_date": selected.get("dateSubmitted"),
            "episodes": chosen,
        })

    document = {
        "schema_version": 1,
        "kind": "dynamic_top_reference",
        "competition": "kaggriculture",
        "captured_at": captured_at,
        "selection_policy": {
            "top_n": top_n,
            "episodes_per_team": episodes_per_team,
            "submission": "active submission matching leaderboard score; max score fallback",
            "episodes": "most recent completed public episodes",
        },
        "leaderboard": selections,
        "episodes": [episode_record(path, raw_root=replay_root)
                     for path in discover_episode_files(replay_root, strict=True)],
    }
    os.makedirs(os.path.dirname(os.path.abspath(output)), exist_ok=True)
    with open(output, "w", encoding="utf-8") as destination:
        json.dump(document, destination, indent=2, sort_keys=True, ensure_ascii=False)
        destination.write("\n")
    print(json.dumps({"teams": len(selections), "episodes": len(records),
                      "output": output}, ensure_ascii=False))
    return document


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--top", type=int, default=10)
    parser.add_argument("--episodes-per-team", type=int, default=2)
    parser.add_argument("--replay-root", default="replay/reference/top-live/episodes")
    parser.add_argument("--output", default="replay_catalog/references/top-live.json")
    parser.add_argument("--budget-gb", type=float, default=DEFAULT_BUDGET_GB,
                        help="Refuse the sync if replay/ would exceed this "
                             "quota after the incoming episodes. One current "
                             "API window is ~4 GB. Lower it to enforce a "
                             "tighter cap; --force bypasses.")
    parser.add_argument("--force", action="store_true",
                        help="Bypass the budget guard")
    args = parser.parse_args()
    if args.top < 1 or args.episodes_per_team < 1:
        raise SystemExit("--top and --episodes-per-team must be positive")
    if not args.force:
        est_incoming = args.top * args.episodes_per_team * EPISODE_BYTES_EST
        ok, cur_gb, msg = budget_ok(os.path.join(ROOT, "replay"),
                                    args.budget_gb, est_incoming)
        if not ok:
            print(f"[budget] REFUSED: {msg} (use --force to override)",
                  file=sys.stderr)
            raise SystemExit(2)
    sync(args.top, args.episodes_per_team, args.replay_root, args.output)


if __name__ == "__main__":
    main()
