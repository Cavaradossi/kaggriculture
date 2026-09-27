"""Select teams that remain in the leaderboard top-N across dated snapshots."""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import io
import json
import re
import zipfile
from pathlib import Path


def parse_time(value: str) -> dt.datetime:
    text = value.replace("Z", "+00:00")
    return dt.datetime.fromisoformat(text)


# Kaggle's own leaderboard export is a CSV (sometimes wrapped in the zip the CLI writes) and its
# capture time lives only in the file name, e.g.
# `kaggriculture-publicleaderboard-2026-09-27T08_54_38.csv`. Reading it here rather than
# hand-converting each download keeps the snapshot comparable with the JSON rows already in
# `replay_catalog/references/`, and refusing a name without a timestamp is what stops an
# undated board from entering a cohort.
CAPTURE_IN_NAME = re.compile(r"(\d{4}-\d{2}-\d{2})T(\d{2})_(\d{2})_(\d{2})")


def _capture_from_name(name: str) -> dt.datetime:
    found = CAPTURE_IN_NAME.search(name)
    if not found:
        raise ValueError(
            "leaderboard export %s carries no capture time in its file name; a board whose "
            "observation time is unknown cannot enter a cohort" % name)
    day, hour, minute, second = found.groups()
    return dt.datetime.fromisoformat("%sT%s:%s:%s+00:00" % (day, hour, minute, second))


def _csv_export_rows(path: Path):
    if path.suffix.lower() == ".zip":
        with zipfile.ZipFile(path) as archive:
            members = [n for n in archive.namelist() if n.lower().endswith(".csv")]
            if len(members) != 1:
                raise ValueError("%s holds %d CSV members; expected the single-board export"
                                 % (path.name, len(members)))
            handle = io.TextIOWrapper(archive.open(members[0]), encoding="utf-8-sig", newline="")
            try:
                return list(csv.DictReader(handle))
            finally:
                handle.close()
    return list(csv.DictReader(io.StringIO(path.read_text(encoding="utf-8-sig"))))


def load_snapshot(path: Path, top: int):
    path = Path(path)
    if path.suffix.lower() in (".csv", ".zip"):
        captured_at = _capture_from_name(path.name)
        raw_rows = _csv_export_rows(path)
        rows = []
        for row in raw_rows:
            rank = int(row["Rank"])
            if rank <= top:
                rows.append({
                    "team_id": str(row["TeamId"]),
                    "team_name": row.get("TeamName"),
                    "rank": rank,
                    "score": row.get("Score"),
                    "captured_at": captured_at.isoformat(),
                    "snapshot": str(path),
                })
        return captured_at, rows

    data = json.loads(path.read_text(encoding="utf-8"))
    captured_at = parse_time(data["captured_at"])
    rows = []
    for row in data.get("leaderboard", []):
        rank = int(row["rank"])
        if rank <= top:
            rows.append({
                "team_id": str(row["team_id"]),
                "team_name": row.get("team_name"),
                "rank": rank,
                "score": row.get("score"),
                "captured_at": captured_at.isoformat(),
                "snapshot": str(path),
            })
    return captured_at, rows



def stable_cohort(snapshot_paths, top=50, min_days=2.0):
    teams = {}
    captures = []
    for path in snapshot_paths:
        captured_at, rows = load_snapshot(Path(path), top)
        captures.append(captured_at)
        for row in rows:
            teams.setdefault(row["team_id"], []).append(row)
    cohort = []
    min_span = dt.timedelta(days=float(min_days))
    for team_id, rows in teams.items():
        rows.sort(key=lambda row: parse_time(row["captured_at"]))
        span = (parse_time(rows[-1]["captured_at"])
                - parse_time(rows[0]["captured_at"]))
        if span < min_span:
            continue
        cohort.append({
            "team_id": team_id,
            "team_name_latest": rows[-1]["team_name"],
            "first_seen": rows[0]["captured_at"],
            "last_seen": rows[-1]["captured_at"],
            "span_days": span.total_seconds() / 86400.0,
            "best_rank": min(row["rank"] for row in rows),
            "worst_rank": max(row["rank"] for row in rows),
            "appearances": len(rows),
            "rows": rows,
        })
    cohort.sort(key=lambda row: (row["best_rank"], row["worst_rank"], row["team_name_latest"] or ""))
    return {
        "schema_version": 1,
        "kind": "stable_leaderboard_cohort",
        "top_n": int(top),
        "min_days": float(min_days),
        "snapshot_count": len(snapshot_paths),
        "snapshot_window": {
            "first": min(captures).isoformat() if captures else None,
            "last": max(captures).isoformat() if captures else None,
        },
        "cohort": cohort,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("snapshots", nargs="+")
    parser.add_argument("--top", type=int, default=50)
    parser.add_argument("--min-days", type=float, default=2.0)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    result = stable_cohort(args.snapshots, top=args.top, min_days=args.min_days)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({
        "cohort": len(result["cohort"]),
        "window": result["snapshot_window"],
        "out": str(out),
    }, ensure_ascii=False))


if __name__ == "__main__":
    main()
