#!/usr/bin/env python3
"""Build the submission ledger for the current top of the ladder: metadata only, no replay downloads.

Why this exists: the existing collector keeps one submission per team - the one whose score matches the
leaderboard - and only the most recent few episodes of it. That cannot answer the question that decides
whether a recording is worth learning from, namely how long that specific submission has been live and
how many games it has accumulated. A team that reaches the top and then swaps in a throwaway submission
looks, to the old tool, like a team worth studying, and a team whose real submission ran for days looks
like nothing at all.

The rule this serves, from the operator:
  - our own submissions playing each other carry no information and must be excluded;
  - watch the top 50;
  - a submission that has been running for two or more days and accumulated many games is the one worth
    learning from, because the owner is not hiding their score behind a junk submission.

Outputs, per team and per submission: upload time, age in days, episode count, first and last episode
time, and an admission flag with the reason. Replays are not touched here; this is the filter that says
which ones are worth fetching.

Read-only against Kaggle. Writes one JSON ledger with capture time and the exact command.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from tools.kaggle_cli import run_kaggle  # sets NO_PROXY and runs the pinned CLI

COMPETITION = "kaggriculture"
MIN_AGE_DAYS = 2.0
MIN_EPISODES = 20.0


def cli_rows(*args):
    """Run the Kaggle CLI and parse its CSV output into rows."""
    import csv


    completed = run_kaggle(*args, "--csv")
    raw = getattr(completed, "stdout", None)
    if raw is None or getattr(completed, "returncode", 0) != 0:
        # A listing that comes back empty is a data gap, not an empty history: the caller records it
        # as a failed listing so nobody reads zero episodes as evidence that a submission is new.
        return None
    text = raw if isinstance(raw, str) else raw.decode("utf-8", "replace")
    lines = [line for line in text.splitlines() if line.strip()]
    header = next((index for index, line in enumerate(lines) if "," in line), None)
    if header is None:
        return []
    reader = csv.DictReader(lines[header:])
    return [{(key or "").lstrip("﻿").strip(): (value or "").strip() for key, value in row.items()}
            for row in reader]


def parse_time(value):
    for pattern in ("%Y-%m-%d %H:%M:%S.%f", "%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S.%f", "%Y-%m-%dT%H:%M:%S"):
        try:
            parsed = datetime.strptime(str(value).strip(), pattern)
            return parsed.replace(tzinfo=timezone.utc)
        except ValueError:
            continue
    return None


def leaderboard(top_n):
    rows = cli_rows("competitions", "leaderboard", COMPETITION, "-s", "--page-size", str(max(20, top_n))) or []
    teams = []
    for row in rows[:top_n]:
        team_id = row.get("teamId") or row.get("TeamId")
        if not team_id:
            continue
        teams.append({"rank": int(row.get("rank") or row.get("Rank") or len(teams) + 1),
                      "team_id": int(team_id),
                      "team_name": row.get("teamName") or row.get("TeamName"),
                      "score": float(row.get("score") or row.get("submissionScore") or 0.0)})
    return teams


def submission_summary(team_id, episode_cap):
    """Every submission this team has ranked with, plus how much play each one accumulated."""
    rows = cli_rows("competitions", "team-submissions", str(team_id))
    summaries = []
    if rows is None:
        return [{"submission_id": 0, "listing_failed": True}]
    for row in rows:
        submission_id = row.get("id") or row.get("submissionId") or row.get("Ref")
        if not submission_id:
            continue
        uploaded = parse_time(row.get("dateSubmitted") or row.get("date") or row.get("submissionDate") or "")
        episodes = cli_rows("competitions", "episodes", str(submission_id))
        listing_failed = episodes is None
        episodes = episodes or []
        times = [time for time in (parse_time(item.get("createTime") or item.get("endTime") or "")
                                   for item in episodes) if time]
        completed = sum(1 for item in episodes
                        if "COMPLETED" in str(item.get("state", "")).upper())
        summaries.append({"submission_id": int(submission_id),
                          "public_score": row.get("publicScore") or row.get("score"),
                          "uploaded_at": uploaded.isoformat() if uploaded else None,
                          "age_days": round((datetime.now(timezone.utc) - uploaded).total_seconds() / 86400.0, 2)
                          if uploaded else None,
                          "episodes_listed": len(episodes),
                          "listing_failed": listing_failed,
                          "episodes_completed": completed,
                          "first_episode_at": min(times).isoformat() if times else None,
                          "last_episode_at": max(times).isoformat() if times else None,
                          "play_span_days": round((max(times) - min(times)).total_seconds() / 86400.0, 2)
                          if times else None})
        if len(summaries) >= episode_cap:
            break
    return summaries


def admit(submission, our_team_ids):
    """Admission by the operator's rule, with the reason kept next to the verdict."""
    if submission.get("listing_failed"):
        return False, "listing_failed"
    if int(submission.get("team_id") or 0) in our_team_ids:
        return False, "our_own_submission"
    if submission.get("uploaded_at") is None:
        return False, "no_upload_time"
    if (submission.get("age_days") or 0) < MIN_AGE_DAYS:
        return False, "younger_than_two_days"
    if (submission.get("episodes_completed") or 0) < MIN_EPISODES:
        return False, "too_few_completed_episodes"
    return True, "live_two_days_with_enough_games"


def build(top_n, our_team_ids, submissions_per_team):
    ledger = []
    for team in leaderboard(top_n):
        summaries = submission_summary(team["team_id"], submissions_per_team)
        for item in summaries:
            item["team_id"] = team["team_id"]
            item["team_name"] = team["team_name"]
            item["leaderboard_rank"] = team["rank"]
            admitted, reason = admit(item, our_team_ids)
            item["admitted"] = admitted
            item["admission_reason"] = reason
        best = [item for item in summaries if item["admitted"]] or summaries
        ledger.append(dict(team, submissions=summaries,
                           best_submission=max(best, key=lambda item: item.get("episodes_completed") or 0)
                           if best else None))
    return ledger


def self_test():
    checks = []
    record = lambda label, ok: checks.append((label, bool(ok)))
    old = {"team_id": 1, "uploaded_at": "2026-09-16T00:00:00+00:00", "age_days": 3.4, "episodes_completed": 180}
    record("a submission running for days with many games is admitted", admit(old, set()) == (True, "live_two_days_with_enough_games"))
    young = dict(old, age_days=0.5)
    record("a fresh submission is refused no matter how high its score", admit(young, set())[1] == "younger_than_two_days")
    thin = dict(old, episodes_completed=4)
    record("four games is not evidence of anything", admit(thin, set())[1] == "too_few_completed_episodes")
    mine = dict(old, team_id=77)
    record("our own play is never admitted as a teacher", admit(mine, {77})[1] == "our_own_submission")
    missing = {"team_id": 2}
    record("an unparseable upload time is refused instead of guessed", admit(missing, set())[1] == "no_upload_time")
    record("the two-day and twenty-game bars are stated as numbers not vibes",
           MIN_AGE_DAYS == 2.0 and MIN_EPISODES == 20.0)
    failed = [label for label, ok in checks if not ok]
    print({"checks": len(checks), "failed": failed})
    return 1 if failed else 0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--top", type=int, default=50)
    parser.add_argument("--out", default="")
    parser.add_argument("--identity", default=os.path.join(ROOT, "replay_catalog", "references", "operator-identity.json"))
    parser.add_argument("--submissions-per-team", type=int, default=6)
    arguments = parser.parse_args()
    if arguments.self_test:
        return self_test()
    if not arguments.out:
        raise SystemExit("--out is required")
    identity = json.load(open(arguments.identity, encoding="utf-8"))
    own = identity.get("team_ids") or [identity.get("team_id")]
    our_team_ids = {int(value) for value in own if value}
    started = datetime.now(timezone.utc)
    ledger = build(arguments.top, our_team_ids, arguments.submissions_per_team)
    admitted = [row for team in ledger for row in team["submissions"] if row["admitted"]]
    document = {"schema_version": 1, "kind": "top_submission_ledger",
                "captured_at": started.isoformat(), "source": " ".join(sys.argv),
                "rules": {"watch": arguments.top, "min_age_days": MIN_AGE_DAYS,
                          "min_completed_episodes": MIN_EPISODES, "self_play_excluded": True},
                "teams": ledger,
                "summary": {"teams": len(ledger), "submissions_seen": sum(len(t["submissions"]) for t in ledger),
                            "admitted_submissions": len(admitted),
                            "admitted_teams": len({row["team_id"] for row in admitted})},
                "wall_seconds": round((datetime.now(timezone.utc) - started).total_seconds(), 1)}
    os.makedirs(os.path.dirname(os.path.abspath(arguments.out)), exist_ok=True)
    with open(arguments.out, "w", encoding="utf-8") as handle:
        json.dump(document, handle, indent=1, ensure_ascii=False)
    print(json.dumps(dict(document["summary"], wall_seconds=document["wall_seconds"]), ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
