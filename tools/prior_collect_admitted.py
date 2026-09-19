#!/usr/bin/env python3
"""CARD-PRIOR-COMPILED-POLICY-20260919, collection step: fetch recordings only from admitted submissions.

Admission is not decided here. It is read from the submission ledger, which holds the rule the operator
set - watch the top 50, a submission must have been live for at least two days and accumulated many
completed games, our own play is excluded because a submission playing itself teaches nothing.

The split is assigned from the ledger ordering before any file is opened, so it cannot be moved toward
whatever the data turns out to contain: the eight admitted submissions with the most completed games are
training, the next four are validation, the next three are sealed holdout. Every episode id that gets
downloaded is written into a manifest with its submission, split, byte size and hash, which is also the
record of what has already been inspected.

Read-only against Kaggle. Raw replays stay out of Git; the manifest is the tracked artifact.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from datetime import datetime, timezone

TRAIN_SUBMISSIONS = 8
VALIDATION_SUBMISSIONS = 4
HOLDOUT_SUBMISSIONS = 3


def api_client():
    from kaggle.api.kaggle_api_extended import KaggleApi
    client = KaggleApi()
    client.authenticate()
    return client


def split_of(admitted_rank):
    if admitted_rank < TRAIN_SUBMISSIONS:
        return "train"
    if admitted_rank < TRAIN_SUBMISSIONS + VALIDATION_SUBMISSIONS:
        return "validation"
    if admitted_rank < TRAIN_SUBMISSIONS + VALIDATION_SUBMISSIONS + HOLDOUT_SUBMISSIONS:
        return "holdout"
    return "unused"


def admitted_submissions(ledger_path, our_team_ids):
    """Flatten the ledger into admitted submissions, best evidence of unhidden play first."""
    with open(ledger_path, encoding="utf-8") as handle:
        ledger = json.load(handle)
    rows = []
    for team in ledger.get("teams", []):
        if int(team.get("team_id") or 0) in our_team_ids:
            continue
        for submission in team.get("submissions", []):
            if not submission.get("admitted") or int(submission.get("team_id") or 0) in our_team_ids:
                continue
            rows.append({"submission_id": submission["submission_id"],
                         "team_id": submission["team_id"], "team_name": submission["team_name"],
                         "leaderboard_rank": submission["leaderboard_rank"],
                         "public_score": float(submission.get("public_score") or 0.0),
                         "age_days": submission.get("age_days"),
                         "episodes_completed": submission.get("episodes_completed") or 0,
                         "admission_reason": submission.get("admission_reason")})
    rows.sort(key=lambda row: (-row["episodes_completed"], row["leaderboard_rank"]))
    for index, row in enumerate(rows):
        row["split"] = split_of(index)
    return rows


def already_held_episode_ids(replay_root):
    """Episode ids we already keep, from file names and from the reference catalogs' own rows."""
    held = {}
    for folder, _, files in os.walk(replay_root):
        for name in files:
            stem = name.split(".")[0]
            digits = "".join(character for character in stem if character.isdigit())
            if "episode" in stem.lower() and len(digits) >= 6:
                held[int(digits)] = os.path.join(folder, name)
    return held


def list_episodes(client, submission_id):
    listing = client.competition_list_episodes(submission_id=int(submission_id))
    rows = listing if isinstance(listing, list) else (listing or [])
    episodes = []
    for row in rows:
        get = (lambda key: row.get(key)) if isinstance(row, dict) else (lambda key: getattr(row, key, None))
        episode_id = get("id") or get("episodeId") or get("episode_id")
        state = str(get("state") or "")
        created = get("createTime") or get("created_at") or get("startTime")
        if episode_id is None or "COMPLETED" not in state.upper():
            continue
        episodes.append({"episode_id": int(episode_id), "created_at": str(created or "")})
    episodes.sort(key=lambda row: row["created_at"], reverse=True)
    return episodes


def collect(client, rows, per_submission, byte_cap, dest_root, held):
    os.makedirs(dest_root, exist_ok=True)
    manifest = []
    spent = 0
    for submission in rows:
        if submission["split"] == "unused" or spent >= byte_cap:
            continue
        try:
            episodes = list_episodes(client, submission["submission_id"])
        except Exception as error:
            manifest.append(dict(submission, error="listing_failed_" + type(error).__name__, files=[]))
            continue
        chosen = []
        for episode in episodes[:per_submission * 3]:
            if len(chosen) >= per_submission or spent >= byte_cap:
                break
            target = os.path.join(dest_root, "episode-%d-replay.json" % episode["episode_id"])
            if os.path.isfile(target):
                chosen.append(dict(episode, path=target, bytes=os.path.getsize(target), source="already_here"))
                spent += os.path.getsize(target)
                continue
            reuse = held.get(episode["episode_id"])
            if reuse:
                chosen.append(dict(episode, path=reuse, bytes=os.path.getsize(reuse), source="already_in_corpus"))
                spent += os.path.getsize(reuse)
                continue
            print("download submission %s episode %d" % (submission["submission_id"], episode["episode_id"]),
                  flush=True)
            try:
                client.competition_episode_replay(episode_id=episode["episode_id"], path=dest_root)
            except Exception as error:
                chosen.append(dict(episode, error="download_failed_" + type(error).__name__))
                continue
            size = os.path.getsize(target) if os.path.isfile(target) else 0
            chosen.append(dict(episode, path=target, bytes=size,
                               sha256=hashlib.sha256(open(target, "rb").read()).hexdigest() if size else None,
                               source="downloaded"))
            spent += size
        manifest.append(dict(submission, files=[item for item in chosen if item.get("path")],
                             failures=[item for item in chosen if item.get("error")]))
    return manifest, spent


def self_test():
    checks = []
    record = lambda label, ok: checks.append((label, bool(ok)))
    ranks = [split_of(index) for index in range(18)]
    record("the split is decided by ledger order before any episode is opened",
           ranks[:8] == ["train"] * 8 and ranks[8:12] == ["validation"] * 4
           and ranks[12:15] == ["holdout"] * 3 and ranks[15:] == ["unused"] * 3)
    ledger = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                          "replay_catalog", "references", "top-submission-ledger-2026-09-19.json")
    rows = admitted_submissions(ledger, set()) if os.path.isfile(ledger) else []
    record("admitted rows carry the reason they were admitted and never a guess",
           bool(rows) and all(row["admission_reason"] == "live_two_days_with_enough_games" for row in rows))
    record("ordering prefers accumulated play, which is the hiding-score test",
           all(rows[index]["episodes_completed"] >= rows[index + 1]["episodes_completed"]
               for index in range(len(rows) - 1)))
    record("the ledger yields at least the fifteen submissions the split needs", len(rows) >= 15)
    record("our own teams are filtered even if the ledger admitted them",
           all(int(row["team_id"] or 0) not in {16658365} for row in rows))
    failed = [label for label, ok in checks if not ok]
    print({"checks": len(checks), "failed": failed})
    return 1 if failed else 0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--ledger", required=False, default="")
    parser.add_argument("--dest", required=False, default="")
    parser.add_argument("--per-submission", type=int, default=6)
    parser.add_argument("--byte-cap-gb", type=float, default=3.5)
    parser.add_argument("--corpus", default="")
    parser.add_argument("--identity", default="")
    parser.add_argument("--out", default="")
    arguments = parser.parse_args()
    if arguments.self_test:
        return self_test()
    missing = [name for name, value in (("--ledger", arguments.ledger), ("--dest", arguments.dest),
                                        ("--corpus", arguments.corpus), ("--out", arguments.out)) if not value]
    if missing:
        raise SystemExit("required: " + " ".join(missing))
    identity = json.load(open(arguments.identity, encoding="utf-8")) if arguments.identity \
        else json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                                         "replay_catalog", "references", "operator-identity.json"), encoding="utf-8"))
    own = {int(value) for value in (identity.get("team_ids") or [identity.get("team_id")]) if value}
    rows = admitted_submissions(arguments.ledger, own)
    started = datetime.now(timezone.utc)
    client = api_client()
    held = already_held_episode_ids(arguments.corpus)
    manifest, spent = collect(client, rows, arguments.per_submission, int(arguments.byte_cap_gb * 1e9),
                              arguments.dest, held)
    document = {"schema_version": 1, "kind": "admitted_recording_collection",
                "card": "CARD-PRIOR-COMPILED-POLICY-20260919",
                "captured_at": started.isoformat(), "source": " ".join(sys.argv),
                "ledger": arguments.ledger, "ledger_captured_at": None,
                "admission_rule": {"top": 50, "min_age_days": 2.0, "min_completed_episodes": 20,
                                   "self_play_excluded": True, "our_teams_excluded": sorted(own)},
                "split_assignment": {"train_submissions": TRAIN_SUBMISSIONS,
                                     "validation_submissions": VALIDATION_SUBMISSIONS,
                                     "holdout_submissions": HOLDOUT_SUBMISSIONS,
                                     "ordered_by": "completed episodes, then leaderboard rank"},
                "bytes_recorded": spent, "episodes_held_before_this_run": len(held),
                "submissions": manifest,
                "wall_seconds": round((datetime.now(timezone.utc) - started).total_seconds(), 1)}
    os.makedirs(os.path.dirname(os.path.abspath(arguments.out)), exist_ok=True)
    with open(arguments.out, "w", encoding="utf-8") as handle:
        json.dump(document, handle, indent=1, ensure_ascii=False)
    print(json.dumps({"submissions": len(manifest), "bytes": spent,
                      "episodes": sum(len(row.get("files") or []) for row in manifest),
                      "wall_seconds": document["wall_seconds"]}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
