"""Wrap the field-cash ladder analysis in the provenance AGENTS.md requires for a committed reference.

The ladder samples other teams' episodes, and the raw replays are deleted after extraction, so the
only durable record is this aggregate. It carries the three fields a reference file must have
(captured_at, source, kind), plus the limits that bound what the numbers may prove.

Our own band is not re-derived here. A few statistics are quoted together with the name of the
committed file they come from, so the ladder and our own games can be read side by side without
pretending that one artifact contains the other's raw data.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRATCH = ROOT / ".research" / "field_ladder"
TEAMS = SCRATCH / "teams.json"
OUR_BAND_FILE = (ROOT / "replay_catalog" / "references"
                 / "live_field_margin_measurement-2026-09-23T1556Z.json")
OUT_DIR = ROOT / "replay_catalog" / "references"

LIMITS = [
    "Sampled by board rank at capture time, one team per rank, most recent completed public episodes"
    " of that team's score-matched submission. Kaggle's slot pairing decides the opponents, so which"
    " seats a top team occupied against other top teams is not controlled here.",
    "A team's cash level is partly a property of whom it is paired with: two heavy sellers on the"
    " same board depress each other's prices, so cross-team cash comparisons carry the pool, not only"
    " the policy. The within-game margin and the cash share are the pool-corrected statistics.",
    "Only both seats' identity and final cash are read. Opponent code, logs, and in-game decisions"
    " are not part of this instrument and are not recoverable from these files, so every margin here"
    " is an outcome with no mechanism attached.",
    "Board rank is a dynamic Bradley-Terry reading of a publicScore, and this instrument treats the"
    " export's rank ordering as the ladder position. A rank is not a cash measurement, and the"
    " recorded reading precision of a frozen package's publicScore is about plus or minus 25 points.",
    "Each rank is a handful of games, so a rung with one or two games is a single draw from a wide"
    " distribution and not a level estimate. The thinness gradient is read off the rungs that carry"
    " at least five games, and the report keeps the per-team game counts for that check.",
    "The pooled coins-per-rating-point slope is reported with its rejection attached. It is not a"
    " price for rank one and must not be scaled to a ranking gap; only the directly measured cash and"
    " margin differences against our own games may be quoted.",
]


def board_export():
    """How large the export that produced this ladder was, and when it was read."""
    if not TEAMS.exists():
        return None
    body = json.loads(TEAMS.read_text(encoding="utf-8"))
    return {"captured_at": body.get("captured_at"), "board_rows": body.get("board_rows")}


def our_band():
    """A few numbers from our own live games, with the file they come from."""
    if not OUR_BAND_FILE.exists():
        return None
    body = json.loads(OUR_BAND_FILE.read_text(encoding="utf-8"))
    margin = body["coin_margin"]
    thin = body["how_thin_the_games_are"]["share_of_games_decided_by_less_than"]
    wins, draws, losses = body["win_draw_loss"]
    return {
        "source_file": OUR_BAND_FILE.name,
        "captured_at": body["captured_at"],
        "games": body["games_recorded"],
        "win_draw_loss": [wins, draws, losses],
        "mean_margin": round(margin["mean"], 1),
        "median_margin": margin["median"],
        "margin_sd": round(margin["sd"], 1),
        "share_of_games_decided_by_less_than_2000": thin["2000"],
        "mean_cash_share": round(margin["mean_cash_share"], 4),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", type=Path, default=SCRATCH / "report.json")
    parser.add_argument("--out", type=Path, default=None)
    args = parser.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    report = json.loads(args.report.read_text(encoding="utf-8"))
    captured_at = dt.datetime.now(dt.timezone.utc)
    artifact = {
        "kind": "field cash ladder",
        "captured_at": captured_at.isoformat(),
        "source": "python tools/field_cash_ladder.py --ranks %s --episodes-per-team 5"
                  " --out .research/field_ladder/report.json (collection), then the same file with"
                  " --analyse-only (analysis)" % " ".join(
                      str(rank) for rank in sorted(
                          {row["rank"] for row in _ledger_rows()})),
        "instrument": ("tools/field_cash_ladder.py. The collection ran from the byte-identical"
                       " pre-promotion copy at .research/measure_field_ladder.py; the analysis in this"
                       " file was recomputed with the committed tool."),
        "raw_ledger": ".research/field_ladder/games.jsonl (one row per episode: both team names,"
                      " both final rewards, board rank of the sampled team; no replay bytes kept)",
        "what_this_is": (
            "Final cash and within-game margin measured on other teams' live episodes, arranged by"
            " board rank, to answer two questions our own replays cannot: how much a game at the top"
            " of the board is actually decided by, and whether the money distance to rank one is"
            " reachable by the mechanisms we have priced."
        ),
        "leaderboard_export": board_export(),
        "games_recorded": report["games_recorded"],
        "games_joined_to_board_scores": report["games_joined_to_board_scores"],
        "margins_by_board_level": report["margins_by_board_level"],
        "rank_versus_cash_level": report["rank_versus_cash_level"],
        "per_sampled_team": report["per_sampled_team"],
        "coins_per_rating_point": report["coins_per_rating_point"],
        "against_our_recorded_cash": report["against_our_recorded_cash"],
        "rejected_coins_to_the_top_by_pooled_slope":
            report["rejected_coins_to_the_top_by_pooled_slope"],
        "our_own_band_for_comparison": our_band(),
        "limits": LIMITS + list(report.get("limits", [])),
    }

    missing = [key for key in ("kind", "captured_at", "source") if not artifact.get(key)]
    if missing:
        raise SystemExit("refusing to emit a reference without %s" % ", ".join(missing))
    for key in ("margins_by_board_level", "against_our_recorded_cash"):
        if not artifact.get(key):
            raise SystemExit("refusing to emit a reference with an empty %s" % key)

    out = args.out or OUT_DIR / ("field_cash_ladder-%s.json" % captured_at.strftime("%Y-%m-%dT%H%MZ"))
    out.write_text(json.dumps(artifact, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("wrote", out)
    print("games:", artifact["games_recorded"], "rungs:", list(artifact["margins_by_board_level"]))
    print("our band:", artifact["our_own_band_for_comparison"])


def _ledger_rows():
    ledger = SCRATCH / "games.jsonl"
    if not ledger.exists():
        return []
    return [json.loads(line) for line in ledger.read_text(encoding="utf-8").splitlines() if line.strip()]


if __name__ == "__main__":
    main()
