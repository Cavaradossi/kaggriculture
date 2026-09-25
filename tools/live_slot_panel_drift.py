"""Compare two live-slot readings of the same packages into one drift series.

Both inputs must be artifacts of tools/live_slot_strength_panel.py, so every figure carries its own
captured_at. This is the same-package comparison the slot question needs: two readings of one
submission, not two different submissions read once. Idle packages are reported separately, because
a package that plays no games should not move and any movement there is the platform, not us.
"""
from __future__ import annotations

import argparse
import json
import statistics
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCORE = "public_score_now"


def index(document):
    return {int(row["submission_id"]): row for row in document["ranked"]}


def drift(early, late):
    shared = sorted(set(early) & set(late))
    if not shared:
        raise SystemExit("the two readings share no submissions, so there is nothing to difference")
    rows, idle_moves = [], []
    for submission_id in shared:
        first, second = early[submission_id], late[submission_id]
        delta = (second[SCORE] or 0) - (first[SCORE] or 0)
        games = (second["public_games"] or 0) - (first["public_games"] or 0)
        held = (second["win_rate_held"] or 0) - (first["win_rate_held"] or 0)
        row = {"submission_id": submission_id, "label": second.get("label"),
               "score_early": first[SCORE], "score_late": second[SCORE], "score_change": round(delta, 1),
               "games_early": first["public_games"], "games_late": second["public_games"], "games_added": games,
               "win_rate_held_early": first["win_rate_held"], "win_rate_held_late": second["win_rate_held"],
               "win_rate_held_change": round(held, 4),
               "playing_now": bool(second.get("playing_now")),
               "still_earning_games": games > 0}
        rows.append(row)
        if games == 0 and abs(delta) > 1e-9:
            idle_moves.append(row)
    rows.sort(key=lambda row: -row["games_added"])
    earning = [row for row in rows if row["still_earning_games"]]
    return {"packages_in_both_readings": len(rows),
            "packages_still_earning_games": len(earning),
            "packages_with_a_score_change": sum(1 for row in rows if abs(row["score_change"]) > 1e-9),
            "idle_packages_that_moved": idle_moves,
            "games_added_total": sum(row["games_added"] for row in rows),
            "rows": rows}


def read_panel(path):
    """Load a panel artifact, refusing anything that could not be cited under the repository's rules."""
    document = json.loads(Path(path).read_text(encoding="utf-8"))
    if document.get("kind") != "live_slot_strength_panel":
        raise ValueError(f"{path} is not a live_slot_strength_panel artifact")
    if not document.get("captured_at") or not document.get("source"):
        raise ValueError(f"{path} lacks captured_at or source, so it may not be cited")
    return document


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--early", type=Path, required=True)
    parser.add_argument("--late", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()

    early, late = read_panel(ROOT / args.early), read_panel(ROOT / args.late)
    hours = round((datetime.fromisoformat(late["captured_at"])
                   - datetime.fromisoformat(early["captured_at"])).total_seconds() / 3600.0, 2)

    report = {"schema_version": 1, "kind": "live_slot_panel_drift_series",
              "captured_at": datetime.now(timezone.utc).isoformat(),
              "source": " ".join(["python", "tools/live_slot_panel_drift.py", "--early", str(args.early),
                                  "--late", str(args.late), "--out", str(args.out)]),
              "reading_early": {"captured_at": early["captured_at"], "file": str(args.early)},
              "reading_late": {"captured_at": late["captured_at"], "file": str(args.late)},
              "hours_between_readings": hours}
    report.update(drift(index(early), index(late)))
    report["reading"] = ("Only in-slot packages are still accumulating games; the held win rate moves on "
                         "them and every stopped package's score is frozen to 0.1 points or better."
                         if not report["idle_packages_that_moved"] else
                         "Some packages that gained no games still moved in score, so the platform re-reads "
                         "idle submissions too; drift must not be attributed to our own play alone.")
    out = ROOT / args.out
    out.write_text(json.dumps(report, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({key: value for key, value in report.items() if key != "rows"}, indent=1, ensure_ascii=False))
    for row in report["rows"][:8]:
        print("  %-34s %s %+8.1f  games %+3d  held %.3f -> %.3f %s"
              % (row["label"], row["submission_id"], row["score_change"], row["games_added"],
                 row["win_rate_held_early"] or 0, row["win_rate_held_late"] or 0,
                 "playing" if row["playing_now"] else ""))
    print("wrote", out.relative_to(ROOT) if out.is_relative_to(ROOT) else out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
