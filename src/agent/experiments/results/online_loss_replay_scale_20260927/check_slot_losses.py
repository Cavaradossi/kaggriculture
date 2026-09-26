"""Gate G1 for one in-slot package: who beat us, how badly, and is the same team beating others too.

The input is the listing produced by tools/submission_episode_snapshot.py, which carries its own
`captured_at` and `source`; both are copied into the output so the derived table stays citable
(AGENTS.md rule 1). Raw bytes are not read here, only the per-episode results.

Run: python check_slot_losses.py --snapshot <listing.json> --submission 56575557 --out slot_losses.json
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from statistics import mean

# Some Kaggle team names carry emoji, and a Windows console defaults to a codec that cannot print them.
sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", required=True)
    parser.add_argument("--submission", required=True)
    parser.add_argument("--leaderboard",
                        help="a replay_catalog/references/top-live-*.json capture, to say which of these "
                             "opponents are currently top of the board")
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    ranks = {}
    if args.leaderboard:
        board = json.loads(open(args.leaderboard, encoding="utf-8").read())
        ranks = {row["team_name"]: {"rank": row["rank"], "score": row["leaderboard_score"],
                                    "captured_at": board.get("captured_at")}
                 for row in board["leaderboard"]}
    listing = json.loads(open(args.snapshot, encoding="utf-8").read())
    entry = listing["submissions"][args.submission]
    # The validation episode carries no opponent and no margin, so it is counted and set aside.
    rows = [row for row in entry["rows"] if row.get("margin") is not None]
    skipped = [{"episode_id": row["episode_id"], "episode_type": row.get("episode_type")}
               for row in entry["rows"] if row.get("margin") is None]
    by_opponent = defaultdict(list)
    for row in rows:
        by_opponent[(row["opponent_team_name"], row["opponent_team_id"])].append(row)

    losses = [row for row in rows if row["outcome"] == "L"]
    report = {
        "card_id": "CARD-ONLINE-LOSS-REPLAY-SCALE-20260927",
        "kind": "slot_loss_roster",
        "submission": args.submission,
        "captured_at": listing.get("captured_at"),
        "source": listing.get("source"),
        "this_command": " ".join(sys.argv),
        "summary": entry.get("summary"),
        "rows_without_margin": skipped,
        "losses": [{
            "episode_id": row["episode_id"], "created": row["create_time"],
            "margin": row["margin"], "our_reward": row["own_reward"],
            "opponent_reward": row["opponent_reward"],
            "opponent_team": row["opponent_team_name"], "opponent_team_id": row["opponent_team_id"],
            "opponent_board_position": ranks.get(row["opponent_team_name"]),
        } for row in losses],
        "per_opponent": [{
            "opponent_team": name, "opponent_team_id": team_id,
            "games": len(games),
            "wins": sum(1 for game in games if game["outcome"] == "W"),
            "losses": sum(1 for game in games if game["outcome"] == "L"),
            "mean_margin": round(mean(game["margin"] for game in games), 1),
            "worst_margin": min(game["margin"] for game in games),
            "best_margin": max(game["margin"] for game in games),
            "board_position": ranks.get(name),
        } for (name, team_id), games in sorted(
            by_opponent.items(), key=lambda item: mean(game["margin"] for game in item[1]))],
    }
    if ranks:
        played_top = [entry for entry in report["per_opponent"] if entry["board_position"]]
        report["against_the_current_top_twelve"] = {
            "teams_we_met": len(played_top),
            "games": sum(entry["games"] for entry in played_top),
            "wins": sum(entry["wins"] for entry in played_top),
            "losses": sum(entry["losses"] for entry in played_top),
            "leaderboard_capture": next((entry["board_position"]["captured_at"]
                                         for entry in played_top), None),
        }
    text = json.dumps(report, indent=1, ensure_ascii=False)
    open(args.out, "w", encoding="utf-8").write(text + "\n")
    print("losses: %d of %d episodes" % (len(losses), len(rows)))
    for row in report["losses"]:
        place = row["opponent_board_position"]
        print("  %d %s margin %8d  %s (%s)%s" % (row["episode_id"], row["created"][:16],
                                                 row["margin"], row["opponent_team"],
                                                 row["opponent_team_id"],
                                                 "" if not place else "  board #%d" % place["rank"]))
    print("weakest opponents against us:")
    for entry_row in report["per_opponent"][:8]:
        print("  %-28s games %2d  %dW%dL  mean %8.0f worst %8d"
              % (entry_row["opponent_team"][:28], entry_row["games"], entry_row["wins"],
                 entry_row["losses"], entry_row["mean_margin"], entry_row["worst_margin"]))


if __name__ == "__main__":
    main()
