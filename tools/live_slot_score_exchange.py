#!/usr/bin/env python3
"""Pooled exchange rate between a package's recent win rate and its public score.

`tools/live_slot_strength_panel.py` answers "which way is this package drifting right now" and
`tools/live_slot_panel_drift.py` differences two chosen readings. Both leave the question the slot
decision actually needs unanswered, because that question is quantitative: **how many leaderboard
points is one more public game worth at a given recent win rate?** With that number, "should we wait"
stops being a judgement call: at the measured rate a package held at 0.65 gains about X points per
hour and the deadline is Y hours away.

Reads only tracked artifacts under `replay_catalog/references/live_slot_strength_panel_*.json`, so
every figure in the output carries the capture time of the reading it came from. Two results are
reported side by side and must not be merged:

* idle pairs - a submission whose game count did not change. Its score change is *measured*, which is
  how the reading noise (and any platform-side re-scoring) becomes visible instead of assumed away;
* active pairs - game count increased. Only these are fitted, with points-per-game regressed on
  `win_rate_held - 0.5` taken from the later reading.

Offline and read-only apart from `--out`. It decides nothing: the slot choice belongs to the operator.
"""
from __future__ import annotations

import argparse
import glob
import io
import json
import statistics
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BANDS = ((0.0, 0.35), (0.35, 0.45), (0.45, 0.55), (0.55, 0.65), (0.65, 0.80), (0.80, 1.01))


def _time(value):
    if not value:
        return None
    try:
        return datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None


def load_panels(directory):
    documents, skipped = [], []
    for path in sorted(glob.glob(str(Path(directory) / "live_slot_strength_panel_*.json"))):
        document = json.loads(Path(path).read_text(encoding="utf-8"))
        if _time(document.get("captured_at")) is None:
            skipped.append(Path(path).name)
            continue
        document.setdefault("_path", Path(path).name)
        documents.append(document)
    return documents, skipped


def pairs(documents):
    """Consecutive same-submission pairs across readings ordered by their own capture time."""
    series = {}
    for document in documents:
        captured = _time(document["captured_at"])
        for row in document.get("ranked", []):
            submission_id = int(row["submission_id"])
            if row.get("public_score_now") is None or row.get("public_games") is None:
                continue
            series.setdefault(submission_id, []).append(
                (captured, float(row["public_score_now"]), int(row["public_games"]),
                 float(row.get("win_rate_held") or 0.0), document.get("_path", "passed-in-memory")))
    out = []
    for submission_id, readings in series.items():
        readings.sort(key=lambda item: item[0])
        for first, second in zip(readings, readings[1:]):
            hours = (second[0] - first[0]).total_seconds() / 3600.0
            if hours <= 0:
                continue
            out.append({"submission_id": submission_id, "hours": round(hours, 3),
                        "score_change": round(second[1] - first[1], 3),
                        "games_added": second[2] - first[2], "held_win_rate": second[3],
                        "score": second[1], "early_panel": first[4], "late_panel": second[4]})
    return out


def fit(points):
    """Least squares of points-per-game on (held win rate - 0.5); None without two distinct rates."""
    xs = [p["held_win_rate"] - 0.5 for p in points]
    ys = [p["score_change"] / p["games_added"] for p in points]
    if len(xs) < 2 or len(set(xs)) < 2:
        return None
    mean_x, mean_y = statistics.fmean(xs), statistics.fmean(ys)
    spread = sum((x - mean_x) ** 2 for x in xs)
    slope = sum((x - mean_x) * (y - mean_y) for x, y in zip(xs, ys)) / spread
    intercept = mean_y - slope * mean_x
    residuals = [y - (intercept + slope * x) for x, y in zip(xs, ys)]
    standard_error = (sum(r * r for r in residuals) / (len(xs) - 2)) ** 0.5 / spread ** 0.5
    return {"pairs": len(xs), "slope": round(slope, 3), "slope_standard_error": round(standard_error, 3),
            "intercept": round(intercept, 3),
            "points_per_game_at_held": {("%.2f" % held): round(intercept + slope * (held - 0.5), 3)
                                        for held in (0.35, 0.45, 0.50, 0.55, 0.65, 0.75)}}


def summarise(all_pairs):
    idle = [p for p in all_pairs if p["games_added"] == 0]
    active = [p for p in all_pairs if p["games_added"] > 0]
    bands = {}
    for low, high in BANDS:
        chosen = [p for p in active if low <= p["held_win_rate"] < high]
        if chosen:
            per_game = [p["score_change"] / p["games_added"] for p in chosen]
            bands["%.2f-%.2f" % (low, high)] = {
                "pairs": len(chosen),
                "median_points_per_game": round(statistics.median(per_game), 3),
                "mean_points_per_game": round(statistics.fmean(per_game), 3),
                "min": round(min(per_game), 2), "max": round(max(per_game), 2)}
    return {"pairs": len(all_pairs), "idle_pairs": len(idle), "active_pairs": len(active),
            "idle_abs_change_median": round(statistics.median([abs(p["score_change"]) for p in idle]), 3) if idle else None,
            "idle_abs_change_max": round(max([abs(p["score_change"]) for p in idle]), 3) if idle else None,
            "bands": bands, "fit": fit(active)}


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--references", default=str(ROOT / "replay_catalog/references"))
    parser.add_argument("--out", default=str(ROOT / "src/agent/experiments/results/live-slot-score-exchange/exchange_rate.json"))
    args = parser.parse_args()

    documents, skipped = load_panels(Path(args.references))
    result = summarise(pairs(documents))
    document = {
        "kind": "live_slot_score_exchange_rate",
        "captured_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source": " ".join([sys.executable, "tools/live_slot_score_exchange.py", "--references", str(Path(args.references))]),
        "panel_readings_used": len(documents),
        "panel_readings_skipped_no_capture_time": skipped,
        "submissions_involved": len({p["submission_id"] for p in pairs(documents)}) if documents else 0,
        "result": result,
        "caveats": [
            "publicScore here is read from the submissions listing, so an idle package's change measures "
            "whether the platform re-scores it at all; it is not a claim about the leaderboard's own re-estimation",
            "consecutive pairs of one package are not independent observations, so the fit is a magnitude, "
            "not a confidence interval, and the slope standard error is reported only to show how thin it is",
            "held win rate is measured in the later reading, which absorbs part of the same noise it explains",
            "points-per-game is scale-dependent: packages sit at different scores and matchmaking strength, "
            "so the per-band medians are the citable numbers and the pooled fit is a summary",
        ],
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(document, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print("panel readings used %d; pairs %d (idle %d, active %d)"
          % (len(documents), result["pairs"], result["idle_pairs"], result["active_pairs"]))
    print("idle |change| median %s max %s" % (result["idle_abs_change_median"], result["idle_abs_change_max"]))
    for band, row in result["bands"].items():
        print("  held %-10s pairs %-3d median %+.2f pts/game (mean %+.2f, range %+.1f..%+.1f)"
              % (band, row["pairs"], row["median_points_per_game"], row["mean_points_per_game"], row["min"], row["max"]))
    if result["fit"]:
        print("  fit: pts/game = %+.2f %+.2f x (held - 0.5), slope se %.2f, n %d"
              % (result["fit"]["intercept"], result["fit"]["slope"], result["fit"]["slope_standard_error"], result["fit"]["pairs"]))
    print("wrote", out)


if __name__ == "__main__":
    main()
