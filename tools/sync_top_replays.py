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


def command_line() -> str:
    """The command that produced this capture, which AGENTS.md rule 1 requires on external evidence.

    Both documents written here carry `captured_at` and `kind` but had no `source`, so a reader could not
    tell which `--top` and `--episodes-per-team` produced a reference file.
    """
    script = os.path.relpath(os.path.abspath(sys.argv[0]), ROOT).replace(os.sep, "/")
    return " ".join(["python", script] + sys.argv[1:])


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


def loss_record_if_selected(replay, team_name, episode_id, ended_at, raw_path,
                            *, top_team_names=None, min_loss_margin=0.0,
                            require_winner_top=False):
    """Return a retained loss record, or None when quality filters reject it."""
    lost, seat, rewards = is_loss_for_team(replay, team_name)
    if not lost:
        return None
    names = (replay.get("info") or {}).get("TeamNames") or [None, None]
    winner_name = names[1 - seat] if len(names) > 1 - seat else None
    margin = rewards[1 - seat] - rewards[seat]
    if margin < float(min_loss_margin):
        return None
    if require_winner_top and winner_name not in (top_team_names or set()):
        return None
    return {
        "episode_id": int(episode_id),
        "seat": seat,
        "winner_seat": 1 - seat,
        "winner_name": winner_name,
        "team_reward": rewards[seat],
        "winner_reward": rewards[1 - seat],
        "loss_margin": margin,
        "ended_at": ended_at,
        "raw_path": os.path.basename(raw_path),
    }


def team_matches_filters(team, *, team_ids=None, name_contains=None):
    """Return True when a leaderboard row passes optional team selectors."""
    ids = {str(value) for value in (team_ids or [])}
    needles = [str(value).lower() for value in (name_contains or [])]
    if ids and str(team.get("teamId")) not in ids:
        return False
    if needles:
        name = str(team.get("teamName", "")).lower()
        if not any(needle in name for needle in needles):
            return False
    return True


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
        "source": command_line(),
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
                       *, min_loss_margin=0.0, require_winner_top=False,
                       team_ids=None, name_contains=None,
                       deprecated_focus_team=None):
    """Download recent public games until each top team has up to N cash losses.

    Episode listings have no scores; win/loss is known only after the replay
    JSON exists. This is open-loop contrast for how top-10 get beaten, not a
    paired gate and not an imitation corpus.
    """
    leaderboard = csv_rows(run_cli(
        "competitions", "leaderboard", "kaggriculture", "-s", "--csv",
        "--page-size", max(20, top_n)), "teamId")[:top_n]
    top_team_names = {row["teamName"] for row in leaderboard}
    captured_at = dt.datetime.now(dt.timezone.utc).isoformat()
    os.makedirs(replay_root, exist_ok=True)
    teams = []
    for rank, team in enumerate(leaderboard, 1):
        team_id = int(team["teamId"])
        team_name = team["teamName"]
        if not team_matches_filters(
                team, team_ids=team_ids, name_contains=name_contains):
            continue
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
            record = loss_record_if_selected(
                replay, team_name, episode_id, episode.get("endTime"), path,
                top_team_names=top_team_names,
                min_loss_margin=min_loss_margin,
                require_winner_top=require_winner_top,
            )
            if record is None:
                continue
            found.append(record)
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
            "min_loss_margin": float(min_loss_margin),
            "require_winner_top": bool(require_winner_top),
            "wins_in_scan": wins,
            "draws_in_scan": draws,
            "n_losses": len(found),
            "losses": found,
        })
    document = {
        "schema_version": 1,
        "kind": "top_tier_loss_sample",
        "captured_at": captured_at,
        "source": (
            "python tools/sync_top_replays.py --top %s --losses-per-team %s "
            "--loss-scan-limit %s --min-loss-margin %s%s%s%s" % (
                top_n, losses_per_team, scan_limit, min_loss_margin,
                " --require-winner-top" if require_winner_top else "",
                "".join(" --team-id " + str(v) for v in (team_ids or [])),
                "".join(" --team-name-contains " + str(v)
                        for v in (name_contains or [])))
        ),
        "competition": "kaggriculture",
        "selection_policy": {
            "top_n": top_n,
            "losses_per_team": losses_per_team,
            "scan_limit": scan_limit,
            "min_loss_margin": float(min_loss_margin),
            "require_winner_top": bool(require_winner_top),
            "team_ids": [str(value) for value in (team_ids or [])],
            "team_name_contains": list(name_contains or []),
            "deprecated_focus_team": deprecated_focus_team,
            "episodes": (
                "most recent completed public episodes, kept only when the "
                "top seat cash is strictly behind and all requested quality "
                "filters pass; not an imitation set"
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


def measured_tree(replay_root: str) -> str:
    """The tree the budget guard weighs: the replay folder the destination sits inside.

    The guard used to weigh `ROOT/replay` of whatever checkout the tool was run from. With
    `--replay-root` pointed at another checkout, that measured an empty directory and always passed,
    so the quota said nothing about the disk the downloads were about to fill.
    """
    destination = os.path.abspath(replay_root)
    path = destination
    while True:
        parent, name = os.path.split(path)
        if name == "replay":
            return path
        if parent == path:
            return destination
        path = parent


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
    parser.add_argument("--require-winner-top", action="store_true",
                        help="When collecting losses, keep only games where the winner is also in the captured top-N names.")
    parser.add_argument("--team-id", action="append", default=[],
                        help="When collecting losses, only scan this leaderboard team id. Repeatable.")
    parser.add_argument("--team-name-contains", action="append", default=[],
                        help="When collecting losses, only scan teams whose current name contains this text. Repeatable.")
    parser.add_argument("--focus-team",
                        help="Deprecated alias for --team-name-contains; kept for old commands.")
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
        ok, cur_gb, msg = budget_ok(measured_tree(args.replay_root),
                                    args.budget_gb, est_incoming)
        if not ok:
            print(f"[budget] REFUSED: {msg} (use --force to override)",
                  file=sys.stderr)
            raise SystemExit(2)
    if args.losses_per_team:
        name_contains = list(args.team_name_contains or [])
        if args.focus_team:
            name_contains.append(args.focus_team)
        collect_top_losses(args.top, args.losses_per_team, args.loss_scan_limit,
                           args.replay_root, args.output,
                           min_loss_margin=args.min_loss_margin,
                           require_winner_top=args.require_winner_top,
                           team_ids=args.team_id,
                           name_contains=name_contains,
                           deprecated_focus_team=args.focus_team)
        return
    sync(args.top, args.episodes_per_team, args.replay_root, args.output)


if __name__ == "__main__":
    main()
