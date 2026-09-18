"""Select teams that remain in the leaderboard top-N across dated snapshots."""
from __future__ import annotations

import argparse
import datetime as dt
import json
from pathlib import Path


def parse_time(value: str) -> dt.datetime:
    text = value.replace("Z", "+00:00")
    return dt.datetime.fromisoformat(text)


def load_snapshot(path: Path, top: int):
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
