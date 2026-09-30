"""Census: which of our submissions does the public leaderboard actually score?

Read-only. It downloads nothing itself: it consumes the two Kaggle CLI dumps the
operator can re-run, and answers one question that the official text leaves open
(`docs/COMPETITION_OVERVIEW.md` 3.4 item 4 - is the shown team score the best of
the latest two submissions, or the best of every submission the team ever made?).

It also reports the upload-age bands across all teams as a *prior only*. That
table is a cross-individual comparison with an obvious confound (teams that keep
iterating are also teams that upload late), so it does not support any mechanical
claim and must not be cited as one.

Usage (from a checkout of this branch):

    D:/project/kaggriculture/.venv/Scripts/python.exe tools/kaggle_cli.py \
        competitions leaderboard kaggriculture --download -p <dir>
    D:/project/kaggriculture/.venv/Scripts/python.exe tools/kaggle_cli.py \
        competitions submissions kaggriculture --csv > <dir>/subs.csv
    python src/agent/experiments/results/leaderboard_slot_semantics_20260930/census.py \
        --leaderboard-zip <dir>/kaggriculture.zip --submissions-csv <dir>/subs.csv \
        --out src/agent/experiments/results/leaderboard_slot_semantics_20260930/census.json
"""
from __future__ import annotations

import argparse
import csv
import datetime
import io
import json
import statistics
import zipfile
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[5]
assert (ROOT / "tools" / "kaggle_cli.py").exists(), "wrong repo root: %s" % ROOT

TEAM_ID = "16658365"
USERNAME = "hoowoo"
BANDS = ((0, 24), (24, 72), (72, 168), (168, 10_000_000))


def read_leaderboard(zip_path: Path) -> tuple[str, list[dict[str, str]]]:
    with zipfile.ZipFile(zip_path) as archive:
        name = archive.namelist()[0]
        rows = list(csv.DictReader(io.StringIO(archive.read(name).decode("utf-8-sig"))))
    return name, rows


def read_submissions(csv_path: Path) -> list[dict[str, str]]:
    # DictReader wants an iterable of LINES. Handing it a str iterates characters, which
    # yields rows with no usable keys and silently parses the whole file into nothing.
    with csv_path.open(encoding="utf-8", newline="") as handle:
        rows = [r for r in csv.DictReader(handle) if r.get("ref")]
    if not rows:
        raise ValueError("no submission rows parsed from %s; header is %r"
                         % (csv_path, csv_path.read_text(encoding="utf-8").splitlines()[:1]))
    return rows


def tracked_two(submissions: list[dict[str, str]]) -> list[dict[str, str]]:
    """The latest two submissions by their own `date` field, newest first."""
    return sorted(submissions, key=lambda r: r["date"], reverse=True)[:2]


def public_score(row: dict[str, str]) -> float:
    return float(row["publicScore"])


def hours_since(value: str, now: datetime.datetime) -> float:
    """Leaderboard dates are naive UTC; subtracting them from an aware clock raises TypeError."""
    stamp = value.split(".")[0]
    parsed = datetime.datetime.strptime(stamp, "%Y-%m-%d %H:%M:%S")
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=datetime.timezone.utc)
    return (now - parsed).total_seconds() / 3600.0


def age_bands(rows: list[dict[str, str]], now: datetime.datetime) -> list[dict[str, object]]:
    out = []
    for low, high in BANDS:
        members = [r for r in rows if low <= hours_since(r["LastSubmissionDate"], now) < high]
        if not members:
            continue
        out.append({
            "hours_since_last_submission": "%d-%s" % (low, "inf" if high > 10000 else high),
            "teams": len(members),
            "median_score": round(statistics.median(float(r["Score"]) for r in members), 1),
            "best_rank": min(int(r["Rank"]) for r in members),
            "median_rank": round(statistics.median(float(r["Rank"]) for r in members), 1),
        })
    return out


def build(leaderboard_zip: Path, submissions_csv: Path, now: datetime.datetime) -> dict[str, object]:
    sheet_name, rows = read_leaderboard(leaderboard_zip)
    submissions = read_submissions(submissions_csv)
    if len(rows) < 5000:
        raise ValueError("leaderboard parsed %d rows; a truncated parse is not evidence" % len(rows))
    ours = [r for r in rows if r["TeamId"] == TEAM_ID]
    if len(ours) != 1:
        raise ValueError("expected exactly one row for team %s, found %d" % (TEAM_ID, len(ours)))
    ours = ours[0]

    shown = float(ours["Score"])
    tracked = tracked_two(submissions)
    in_window_max = max(public_score(r) for r in tracked)
    all_time_max = max(public_score(r) for r in submissions)
    excluded = [r for r in submissions if public_score(r) > in_window_max]

    counts = Counter(r["SubmissionCount"] for r in rows)
    verdict = (
        "SHOWN_SCORE_IS_MAX_OF_LATEST_TWO"
        if shown == in_window_max and all_time_max > in_window_max
        else "AMBIGUOUS: shown %.1f equals neither the latest-two max %.1f nor the all-time max %.1f"
             % (shown, in_window_max, all_time_max)
    )

    return {
        "kind": "leaderboard_slot_semantics_census",
        "captured_at": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source": " ".join([
            "python tools/kaggle_cli.py competitions leaderboard kaggriculture --download -p <dir>",
            "python tools/kaggle_cli.py competitions submissions kaggriculture --csv > <dir>/subs.csv",
            "python src/agent/experiments/results/leaderboard_slot_semantics_20260930/census.py "
            "--leaderboard-zip <dir>/kaggriculture.zip --submissions-csv <dir>/subs.csv --out <this file>",
        ]),
        "leaderboard_member": sheet_name,
        "leaderboard_rows": len(rows),
        "submission_rows_in_csv": len(submissions),
        "our_row": {k: ours[k] for k in ("Rank", "TeamId", "TeamName", "LastSubmissionDate",
                                        "Score", "SubmissionCount")},
        "tracked_latest_two": [{"submission_id": r["ref"], "date": r["date"],
                                "public_score": public_score(r), "file_name": r["fileName"]}
                               for r in tracked],
        "shown_team_score": shown,
        "latest_two_max_score": in_window_max,
        "all_time_max_score": all_time_max,
        "submissions_scoring_higher_than_the_window": [
            {"submission_id": r["ref"], "date": r["date"], "public_score": public_score(r),
             "file_name": r["fileName"]} for r in excluded],
        "verdict": verdict,
        "submission_count_histogram_top": sorted(counts.items(), key=lambda kv: -kv[1])[:6],
        "teams_reporting_more_than_two": [
            {"rank": int(r["Rank"]), "team_id": r["TeamId"], "score": float(r["Score"]),
             "submission_count": int(r["SubmissionCount"])}
            for r in rows if int(r["SubmissionCount"]) > 2],
        "upload_age_bands": age_bands(rows, now),
        "caveats": [
            "The `Score` on the leaderboard is a dynamic public reading. Per AGENTS.md the final "
            "ranking comes from a Bradley-Terry tournament over episodes collected for about two "
            "weeks after the deadline, so this census says nothing about the final result.",
            "upload_age_bands is a cross-individual comparison with a confound in the same "
            "direction as the finding (teams that still iterate also upload late). It is a prior "
            "only and must not be cited as a mechanism or as a reason to upload.",
            "This reads the same interface twice: the leaderboard row's Score equals the newest "
            "in-window submission's publicScore, which is what makes the verdict a measurement "
            "rather than an interpretation.",
        ],
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--leaderboard-zip", type=Path, required=True)
    parser.add_argument("--submissions-csv", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    now = datetime.datetime.now(datetime.timezone.utc)
    report = build(args.leaderboard_zip, args.submissions_csv, now)
    args.out.write_bytes(json.dumps(report, indent=1, ensure_ascii=False).encode("utf-8") + b"\n")
    print(json.loads(args.out.read_text(encoding="utf-8"))["verdict"])
    print("written:", args.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
