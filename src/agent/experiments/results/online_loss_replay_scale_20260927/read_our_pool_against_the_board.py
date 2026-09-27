"""Read our own public games against the current board, so a win rate carries its opponent strength.

A win rate over the public pool says nothing without the pool. This joins the episode listing of one of our
submissions to a freshly captured leaderboard, bands the opponents by board position, and reports the record
per band. It is the same join the forum post of 2026-09-26 makes impossible for itself: 90% over the public
scripts and 90% over the field are different claims.

Run: python read_our_pool_against_the_board.py --snapshot <listing.json> --leaderboard <top.csv> \
         --submission 56575557 --out slot_pool_versus_board.json
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import os
import sys
from collections import defaultdict
from datetime import datetime, timezone
from statistics import mean

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

BANDS = ((1, 10, "rank_1_10"), (11, 25, "rank_11_25"), (26, 50, "rank_26_50"),
         (51, 100, "rank_51_100"), (101, None, "rank_101_plus"))


def board_rows(csv_text):
    """Rank, name, id and score from the leaderboard export, in the order the site returned them."""
    lines = [line for line in csv_text.splitlines() if line and "Page Token" not in line]
    reader = csv.DictReader(io.StringIO("\n".join(lines)))
    rows = [row for row in reader if str(row.get("teamId", "")).isdigit()]
    return [{"rank": index, "team_id": int(row["teamId"]), "team_name": row["teamName"],
             "score": float(row["score"])} for index, row in enumerate(rows, 1)]


def band_of(rank):
    if rank is None:
        return "off_the_captured_board"
    for low, high, label in BANDS:
        if rank >= low and (high is None or rank <= high):
            return label
    return "off_the_captured_board"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", required=True)
    parser.add_argument("--leaderboard", required=True)
    parser.add_argument("--identity", default="/d/project/kaggriculture/replay_catalog/references/"
                                              "operator-identity.json")
    parser.add_argument("--submission", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    listing = json.loads(open(args.snapshot, encoding="utf-8").read())
    board = board_rows(open(args.leaderboard, encoding="utf-8").read())
    by_name = {row["team_name"]: row for row in board}
    by_id = {row["team_id"]: row for row in board}
    team_id = int(json.loads(open(args.identity, encoding="utf-8").read())["team_id"])
    rows = [row for row in listing["submissions"][args.submission]["rows"]
            if row.get("margin") is not None]

    groups = defaultdict(list)
    for row in rows:
        place = by_id.get(row["opponent_team_id"]) or by_name.get(row["opponent_team_name"])
        groups[band_of(place["rank"] if place else None)].append((row, place))

    report = {
        "card_id": "CARD-ONLINE-LOSS-REPLAY-SCALE-20260927",
        "kind": "our_public_pool_versus_the_board",
        "submission": args.submission,
        "episode_listing_captured_at": listing.get("captured_at"),
        "episode_listing_source": listing.get("source"),
        "board_capture": {"rows": len(board), "leader": board[0]["team_name"],
                          "leader_score": board[0]["score"], "captured_at": "2026-09-26T23:28:14+00:00",
                          "source": "python tools/kaggle_cli.py competitions leaderboard kaggriculture -s"
                                    " --csv --page-size 100"},
        "this_command": " ".join(sys.argv),
        "our_position_on_the_captured_board": by_id.get(team_id),
        "per_band": {},
    }
    report["reading"] = {
        "what_this_join_shows": "Which band of the board our public pool actually comes from. The "
                                "band named off_the_captured_board means the opponent was not among the "
                                "top rows that were captured, not that it is a weak team.",
        "what_it_cannot_show": "Public scores are readings of different pools on different days and the "
                               "pool we are matched against is not randomised, so a score gap here is not "
                               "a paired strength gap. Only the count of games per band is a fact.",
        "board_is_dynamic": "The leader changed between the 23:11Z top-twelve capture and this 23:28Z "
                            "one-hundred-row capture, so every rank here carries its timestamp.",
    }
    for band, entries in sorted(groups.items()):
        games = [row for row, _ in entries]
        report["per_band"][band] = {
            "games": len(games),
            "wins": sum(1 for game in games if game["outcome"] == "W"),
            "losses": sum(1 for game in games if game["outcome"] == "L"),
            "draws": sum(1 for game in games if game["outcome"] == "D"),
            "win_rate": round(sum(1 for game in games if game["outcome"] == "W") / len(games), 3),
            "mean_margin": round(mean(game["margin"] for game in games), 1),
            "worst_margin": min(game["margin"] for game in games),
            "mean_opponent_score": round(mean(place["score"] for _, place in entries if place), 1)
            if any(place for _, place in entries) else None,
            "opponent_ranks": sorted(place["rank"] for _, place in entries if place),
        }
    text = json.dumps(report, indent=1, ensure_ascii=False)
    open(args.out, "w", encoding="utf-8").write(text + "\n")
    print("our place on the captured board:", json.dumps(report["our_position_on_the_captured_board"]))
    for band, entry in report["per_band"].items():
        print("%-22s games %3d  %2dW %2dL %2dD  win %5.3f  mean margin %8.1f  opp score %s"
              % (band, entry["games"], entry["wins"], entry["losses"], entry["draws"],
                 entry["win_rate"], entry["mean_margin"], entry["mean_opponent_score"]))


if __name__ == "__main__":
    main()
