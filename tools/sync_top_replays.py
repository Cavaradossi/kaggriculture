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
    discover_episode_files, episode_record, iter_commands, load_episode, team_seat,
)
from tools.sync_submission_replays import run_cli  # noqa: E402
from tools.replay_budget import budget_ok  # noqa: E402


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


def is_loss_for_team(replay, team_name):
    """True when this team's seat cash is strictly behind the opponent."""
    seat = team_seat(replay, team_name)
    rewards = [float(item or 0.0) for item in replay["rewards"][:2]]
    return rewards[seat] < rewards[1 - seat], seat, rewards


def seat_action_signature(replay, seat):
    """Canonical per-turn action strings for coarse mirror/clone screening."""
    signatures = []
    for step in replay.get("steps") or []:
        if not isinstance(step, list) or seat >= len(step):
            continue
        action = (step[seat] or {}).get("action")
        if not isinstance(action, dict):
            signatures.append("null")
            continue
        commands = list(iter_commands(action))
        signatures.append(json.dumps(commands, sort_keys=True, separators=(",", ":")))
    return signatures


def action_match_rate(left, right):
    total = max(len(left), len(right))
    if not total:
        return 0.0
    same = sum(1 for a, b in zip(left, right) if a == b)
    return same / total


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


def collect_top_losses(top_n, losses_per_team, scan_limit, replay_root, output,
                       min_loss_margin=0.0, max_action_match_rate=1.0):
    """Download recent public games until each top team has up to N cash losses.

    Episode listings have no scores; win/loss is known only after the replay
    JSON exists. This is open-loop contrast for how top-10 get beaten, not a
    paired gate and not an imitation corpus.
    """
    leaderboard = csv_rows(run_cli(
        "competitions", "leaderboard", "kaggriculture", "-s", "--csv",
        "--page-size", max(20, top_n)), "teamId")[:top_n]
    captured_at = dt.datetime.now(dt.timezone.utc).isoformat()
    os.makedirs(replay_root, exist_ok=True)
    teams = []
    for rank, team in enumerate(leaderboard, 1):
        team_id = int(team["teamId"])
        team_name = team["teamName"]
        leaderboard_score = score(team.get("score"))
        submissions = csv_rows(run_cli(
            "competitions", "team-submissions", team_id, "--csv"), "id")
        selected = select_submission(submissions, leaderboard_score)
        submission_id = int(selected["id"])
        public = select_episodes(csv_rows(run_cli(
            "competitions", "episodes", submission_id, "--csv"), "id"),
            scan_limit)
        found = []
        scanned = 0
        wins = 0
        draws = 0
        skipped_close = 0
        skipped_similar = 0
        candidate_losses = 0
        for episode in public:
            if len(found) >= losses_per_team:
                break
            episode_id = int(episode["id"])
            path = os.path.join(replay_root, f"episode-{episode_id}-replay.json")
            if not os.path.isfile(path):
                print("download-loss rank=%s team=%r episode=%s" % (
                    rank, team_name, episode_id), flush=True)
                run_cli("competitions", "replay", episode_id, "-p", replay_root)
            replay = load_episode(path)
            lost, seat, rewards = is_loss_for_team(replay, team_name)
            scanned += 1
            if rewards[seat] > rewards[1 - seat]:
                wins += 1
            elif rewards[seat] == rewards[1 - seat]:
                draws += 1
            if not lost:
                continue
            candidate_losses += 1
            loss_margin = rewards[1 - seat] - rewards[seat]
            left_actions = seat_action_signature(replay, seat)
            right_actions = seat_action_signature(replay, 1 - seat)
            match_rate = action_match_rate(left_actions, right_actions)
            mirror_like = match_rate > max_action_match_rate
            if loss_margin < min_loss_margin:
                skipped_close += 1
                continue
            if mirror_like:
                skipped_similar += 1
                continue
            names = (replay.get("info") or {}).get("TeamNames") or [None, None]
            found.append({
                "episode_id": episode_id,
                "seat": seat,
                "winner_seat": 1 - seat,
                "winner_name": names[1 - seat] if len(names) > 1 - seat else None,
                "team_reward": rewards[seat],
                "winner_reward": rewards[1 - seat],
                "loss_margin": loss_margin,
                "seat_action_match_rate": match_rate,
                "mirror_like": mirror_like,
                "ended_at": episode.get("endTime"),
                "raw_path": os.path.basename(path),
            })
            print("loss rank=%s team=%r episode=%s have=%s/%s" % (
                rank, team_name, episode_id, len(found), losses_per_team),
                flush=True)
        teams.append({
            "rank": rank,
            "team_id": team_id,
            "team_name": team_name,
            "leaderboard_score": leaderboard_score,
            "submission_id": submission_id,
            "scanned_public": scanned,
            "scan_limit": scan_limit,
            "wins_in_scan": wins,
            "draws_in_scan": draws,
            "candidate_losses_in_scan": candidate_losses,
            "skipped_close_losses": skipped_close,
            "skipped_action_similar_losses": skipped_similar,
            "n_losses": len(found),
            "losses": found,
        })
    document = {
        "schema_version": 1,
        "kind": "top_tier_loss_sample",
        "captured_at": captured_at,
        "source": (
            "python tools/sync_top_replays.py --top %s --losses-per-team %s "
            "--loss-scan-limit %s --min-loss-margin %s "
            "--max-action-match-rate %s" % (
                top_n, losses_per_team, scan_limit,
                min_loss_margin, max_action_match_rate,
            )
        ),
        "competition": "kaggriculture",
        "selection_policy": {
            "top_n": top_n,
            "losses_per_team": losses_per_team,
            "scan_limit": scan_limit,
            "min_loss_margin": min_loss_margin,
            "max_action_match_rate": max_action_match_rate,
            "episodes": (
                "most recent completed public episodes, kept only when the "
                "top-10 seat cash is strictly behind by at least min_loss_margin "
                "and the two seats are not too action-similar; not an imitation set"
            ),
        },
        "leaderboard": teams,
        "n_losses": sum(row["n_losses"] for row in teams),
    }
    os.makedirs(os.path.dirname(os.path.abspath(output)), exist_ok=True)
    with open(output, "w", encoding="utf-8") as destination:
        json.dump(document, destination, indent=2, sort_keys=True, ensure_ascii=False)
        destination.write("\n")
    print(json.dumps({"teams": len(teams), "n_losses": document["n_losses"],
                      "output": output}, ensure_ascii=False))
    return document


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--top", type=int, default=10)
    parser.add_argument("--episodes-per-team", type=int, default=2)
    parser.add_argument("--losses-per-team", type=int, default=0,
                        help="If >0, collect cash losses instead of the recent-N snapshot.")
    parser.add_argument("--loss-scan-limit", type=int, default=20,
                        help="Max recent public episodes to open per team while hunting losses.")
    parser.add_argument("--min-loss-margin", type=float, default=0.0,
                        help="When collecting losses, keep only losses by at least this cash margin.")
    parser.add_argument("--max-action-match-rate", type=float, default=1.0,
                        help="When collecting losses, skip games whose seat action match rate is above this value.")
    parser.add_argument("--replay-root", default="replay/reference/top-live/episodes")
    parser.add_argument("--output", default="replay_catalog/references/top-live.json")
    parser.add_argument("--budget-gb", type=float, default=8.0,
                        help="Refuse the sync if replay/ would exceed this "
                             "quota after the incoming episodes (review pt 4). "
                             "Lower it to enforce a tighter cap; --force bypasses.")
    parser.add_argument("--force", action="store_true",
                        help="Bypass the budget guard")
    args = parser.parse_args()
    if args.top < 1:
        raise SystemExit("--top must be positive")
    if args.losses_per_team:
        if args.losses_per_team < 1 or args.loss_scan_limit < 1:
            raise SystemExit("--losses-per-team and --loss-scan-limit must be positive")
        n_est = args.top * args.loss_scan_limit
    else:
        if args.episodes_per_team < 1:
            raise SystemExit("--episodes-per-team must be positive")
        n_est = args.top * args.episodes_per_team
    if not args.force:
        est_incoming = n_est * 22_000_000
        ok, cur_gb, msg = budget_ok(os.path.join(ROOT, "replay"),
                                    args.budget_gb, est_incoming)
        if not ok:
            print(f"[budget] REFUSED: {msg} (use --force to override)",
                  file=sys.stderr)
            raise SystemExit(2)
    if args.losses_per_team:
        if args.min_loss_margin < 0:
            raise SystemExit("--min-loss-margin must be non-negative")
        if not 0 <= args.max_action_match_rate <= 1:
            raise SystemExit("--max-action-match-rate must be in [0, 1]")
        collect_top_losses(args.top, args.losses_per_team, args.loss_scan_limit,
                           args.replay_root, args.output,
                           min_loss_margin=args.min_loss_margin,
                           max_action_match_rate=args.max_action_match_rate)
        return
    sync(args.top, args.episodes_per_team, args.replay_root, args.output)


if __name__ == "__main__":
    main()
