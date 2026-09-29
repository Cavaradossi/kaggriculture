#!/usr/bin/env python3
"""CARD-MEDAL-ZONE-REPLAY-GAP-20260929: bucket our own public games by the opponent's board rank.

The claim under test came from the operator: against the medal zone (roughly the top 1000 teams)
our win rate has always been low. That is a distribution statement, and the distribution is already
sitting in the observation cache - every replay the observer downloaded carries both team names and
both final rewards, so this instrument only joins those names to a freshly captured full leaderboard.

Two read rules make this honest rather than a histogram:

1. The result is recomputed from the rewards here and compared against the letter the observer
   itself recorded for the same episode (`own_results`). A mismatch means the join or the reward
   semantics are wrong, and it bars every bucket claim in the output.
2. A name that does not join the board is counted and shown, never dropped. Team names in this
   cache are known to carry corrupted non-ASCII characters, so "unjoinable" is an expected
   category with a measured size, not a silent filter.

Nothing here plays an engine game; it reads one cache file and one board snapshot.
"""
from __future__ import annotations

import argparse
import ast
import csv
import datetime
import io
import json
import pathlib
import statistics
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import winrate_gate

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUR_TEAM = "OnlyFarms"
BUCKETS = [(1, 100), (101, 500), (501, 1000), (1001, 3000), (3001, 10 ** 9)]
UNJOINABLE = "unjoinable"
BUCKET_LABELS = ["%d-%s" % (lo, "inf" if hi > 10 ** 8 else str(hi)) for lo, hi in BUCKETS] + [UNJOINABLE]
MEDAL_LABELS = BUCKET_LABELS[:3]


def bucket_of(rank):
    if rank is None:
        return UNJOINABLE
    for low, high in BUCKETS:
        if low <= rank <= high:
            return "%d-%s" % (low, "inf" if high > 10 ** 8 else str(high))
    return UNJOINABLE


def load_board(path):
    board = json.load(io.open(path, encoding="utf-8"))
    by_name, duplicates = {}, set()
    for row in board["rows"]:
        name = row["TeamName"]
        if name in by_name:
            duplicates.add(name)
        else:
            by_name[name] = int(row["Rank"])
    ours = next(r for r in board["rows"] if r["TeamId"] == "16658365")
    return board, by_name, duplicates, int(ours["Rank"]), float(ours["Score"])


def load_state(path):
    state = json.load(io.open(path, encoding="utf-8"))
    items = state["items"]
    if isinstance(items, dict):
        items = list(items.values())
    episodes = []
    unparsed = 0
    for item in items:
        if item.get("kind") != "replay":
            continue
        summary = item.get("summary")
        if isinstance(summary, str):
            try:
                summary = ast.literal_eval(summary)
            except (ValueError, SyntaxError):
                unparsed += 1
                continue
        if not isinstance(summary, dict) or len(summary.get("teams", [])) != 2:
            unparsed += 1
            continue
        episodes.append({
            "episode_id": str(summary["episode_id"]),
            "teams": list(summary["teams"]),
            "rewards": [float(r) for r in summary["rewards"]],
            "statuses": list(summary.get("statuses", [])),
            "steps": summary.get("steps"),
            "captured_at": item.get("captured_at", ""),
        })
    letters = {}
    for submission, rows in (state.get("own_results") or {}).items():
        for episode_id, letter in (rows or {}).items():
            letters.setdefault(str(episode_id), []).append((submission, letter))
    return episodes, letters, unparsed, len(state.get("own_results") or {})


def load_dates(directory):
    """episode id -> createTime, from `competitions episodes <ref> --csv` files saved by name."""
    dates = {}
    if not directory:
        return dates
    for path in sorted(pathlib.Path(directory).glob("*.csv")):
        text = path.read_text(encoding="utf-8-sig").strip()
        if not text:
            continue
        for row in csv.DictReader(io.StringIO(text)):
            key = (row.get("id") or "").strip()
            value = (row.get("createTime") or "").strip()
            if key and value:
                dates[key] = {"created": value[:10], "submission": path.stem.split("__")[-1]}
    return dates


def result_letter(ours, theirs):
    return "W" if ours > theirs else "L" if ours < theirs else "D"


def gain_curve(rows, gains):
    """Re-decide each game as if our final cash were higher by X, holding the opponent fixed.

    This is arithmetic on the recorded rewards, not a counterfactual about the engine: real extra
    spending by us changes the same market the opponent is trading in. It is kept as a planning
    reading for how many games live inside a given coin band.
    """
    n = len(rows)
    baseline = sum(1 for r in rows if r["our_cash"] > r["opponent_cash"])
    curve = {"0": {"wins": baseline, "draws": sum(1 for r in rows if r["our_cash"] == r["opponent_cash"]),
                   "win_rate": round(baseline / n, 4) if n else None, "win_rate_change_vs_no_gain": 0.0}}
    for gain in gains:
        wins = sum(1 for r in rows if r["our_cash"] + gain > r["opponent_cash"])
        draws = sum(1 for r in rows if r["our_cash"] + gain == r["opponent_cash"])
        curve[str(gain)] = {"wins": wins, "draws": draws,
                            "win_rate": round(wins / n, 4) if n else None,
                            "win_rate_change_vs_no_gain": round((wins - baseline) / n, 4) if n else None}
    return curve


def summarise(rows):
    """rows: list of dicts with gap/winner flags already computed for one bucket."""
    n = len(rows)
    if not n:
        return None
    wins = sum(1 for r in rows if r["letter"] == "W")
    losses = sum(1 for r in rows if r["letter"] == "L")
    draws = n - wins - losses
    low, high = winrate_gate.wilson_ci(wins, n)
    gaps = [r["gap"] for r in rows]
    return {
        "games": n,
        "wins": wins,
        "losses": losses,
        "draws": draws,
        "win_rate": round(wins / n, 4),
        "wilson_95": [round(low, 4), round(high, 4)],
        "distinct_opposing_teams": len({r["opponent"] for r in rows}),
        "median_gap_coins": round(statistics.median(gaps), 1),
        "mean_gap_coins": round(sum(gaps) / n, 1),
        "worst_gap_coins": round(min(gaps), 1),
        "best_gap_coins": round(max(gaps), 1),
        "verdict": ("UNRESOLVED_SMALL_N" if n < 20 or len({r["opponent"] for r in rows}) < 3
                    else "MEASURED"),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--state", default="D:/project/kaggriculture/.research/competition-observer/state.json",
                        help="observer cache index; read-only here")
    parser.add_argument("--board", default=str(ROOT / "replay_catalog/references/leaderboard-full-2026-09-29T0539Z.json"))
    parser.add_argument("--own-dates", default="", help="directory of `episodes --csv` files named <ref>__<submission>.csv")
    parser.add_argument("--gains", default="350,700,1400,2000",
                        help="coin amounts to re-decide each game at, comma separated")
    parser.add_argument("--out", default=str(ROOT / "src/agent/experiments/results/medal-zone-replay-gap/bucketed_own_games.json"))
    args = parser.parse_args()
    gains = [int(x) for x in args.gains.split(",") if x.strip()]

    board, rank_by_name, duplicates, our_rank, our_score = load_board(pathlib.Path(args.board))
    episodes, letters, unparsed, own_submission_count = load_state(pathlib.Path(args.state))
    dates = load_dates(args.own_dates)

    def with_curve(rows):
        entry = summarise(rows)
        if entry:
            entry["gain_curve"] = gain_curve(rows, gains)
        return entry

    own, third_party, mismatches = [], [], []
    for episode in episodes:
        teams, rewards = episode["teams"], episode["rewards"]
        if OUR_TEAM not in teams:
            third_party.append(episode)
            continue
        seat = teams.index(OUR_TEAM)
        if teams.count(OUR_TEAM) != 1:
            mismatches.append({"episode_id": episode["episode_id"], "why": "both seats are ours"})
            continue
        ours, theirs = rewards[seat], rewards[1 - seat]
        letter = result_letter(ours, theirs)
        recorded = letters.get(episode["episode_id"])
        if recorded and recorded[0][1] != letter:
            mismatches.append({"episode_id": episode["episode_id"], "recomputed": letter,
                               "observer_recorded": recorded[0][1],
                               "submission": recorded[0][0], "ours": ours, "theirs": theirs})
        opponent = teams[1 - seat]
        rank = None if opponent in duplicates else rank_by_name.get(opponent)
        own.append({
            "episode_id": episode["episode_id"],
            "our_seat": seat,
            "opponent": opponent,
            "opponent_rank": rank,
            "bucket": bucket_of(rank),
            "gap": ours - theirs,
            "letter": letter,
            "our_cash": ours,
            "opponent_cash": theirs,
            "statuses": episode["statuses"],
            "captured_at": episode["captured_at"],
            "date": (dates.get(episode["episode_id"]) or {}).get("created", ""),
            "recorded_submission": recorded[0][0] if recorded else "",
        })

    by_bucket = {}
    for label in BUCKET_LABELS:
        rows = [r for r in own if r["bucket"] == label]
        if rows:
            by_bucket[label] = with_curve(rows)
    medal_zone = [r for r in own if r["bucket"] in MEDAL_LABELS]
    sub_top = []
    for episode in third_party:
        ranks = [None if t in duplicates else rank_by_name.get(t) for t in episode["teams"]]
        if all(r is not None and r <= 1000 for r in ranks):
            winner = int(max(range(2), key=lambda i: episode["rewards"][i]))
            sub_top.append({
                "episode_id": episode["episode_id"],
                "teams": episode["teams"],
                "ranks": ranks,
                "winner": episode["teams"][winner],
                "margin_coins": round(abs(episode["rewards"][0] - episode["rewards"][1]), 1),
                "winner_cash": episode["rewards"][winner],
                "loser_cash": episode["rewards"][1 - winner],
                "tie": episode["rewards"][0] == episode["rewards"][1],
            })

    by_opponent = {}
    for row in own:
        entry = by_opponent.setdefault(row["opponent"], {"rank": row["opponent_rank"], "games": 0, "wins": 0,
                                                        "gaps": [], "captured_at": row["captured_at"]})
        entry["games"] += 1
        entry["wins"] += row["letter"] == "W"
        entry["gaps"].append(row["gap"])
    opponents = sorted(by_opponent.items(), key=lambda kv: kv[1]["rank"] if kv[1]["rank"] else 10 ** 9)

    document = {
        "kind": "medal-zone-replay-gap-bucketed-own-games",
        "captured_at": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source": "python tools/medal_zone_replay_gap.py" + (" --own-dates %s" % args.own_dates if args.own_dates else ""),
        "board_snapshot": str(pathlib.Path(args.board).name),
        "board_row_count": board["row_count"],
        "our_row_at_capture": {"rank": our_rank, "score": our_score},
        "cache_state": str(pathlib.Path(args.state)),
        "replay_summaries_read": len(episodes),
        "replay_summaries_unparsed": unparsed,
        "own_submissions_in_cache": own_submission_count,
        "identity_control": {
            "episodes_with_an_observer_recorded_letter": len(letters),
            "own_episodes_recomputed": len(own),
            "mismatches": len(mismatches),
            "mismatch_rows": mismatches[:10],
            "bars_bucket_claims": bool(mismatches),
        },
        "duplicate_team_names_on_board": sorted(duplicates)[:10],
        "duplicate_name_count": len(duplicates),
        "own_games_by_opponent_bucket": by_bucket,
        "own_games_all": with_curve(own),
        "own_games_vs_medal_zone": with_curve(medal_zone),
        "own_games_vs_outside_medal_zone": with_curve([r for r in own
                                                       if r["bucket"] not in MEDAL_LABELS + [UNJOINABLE]]),
        "unjoinable_games": len([r for r in own if r["bucket"] == UNJOINABLE]),
        "unjoinable_examples": sorted({r["opponent"] for r in own if r["bucket"] == UNJOINABLE})[:12],
        "own_games_with_a_date_from_the_episode_listing": len([r for r in own if r["date"]]),
        "third_party_medal_zone_matches": {
            "games": len(sub_top),
            "median_margin_coins": round(statistics.median([m["margin_coins"] for m in sub_top]), 1) if sub_top else None,
            "median_winner_cash": round(statistics.median([m["winner_cash"] for m in sub_top]), 1) if sub_top else None,
            "median_loser_cash": round(statistics.median([m["loser_cash"] for m in sub_top]), 1) if sub_top else None,
            "ties": len([m for m in sub_top if m["tie"]]),
            "top5_by_margin": sorted(sub_top, key=lambda m: -m["margin_coins"])[:5],
            "rows": sub_top,
        },
        "per_opponent": [{"opponent": name, "rank": entry["rank"], "games": entry["games"],
                          "wins": entry["wins"], "median_gap": round(statistics.median(entry["gaps"]), 1)}
                         for name, entry in opponents],
        "own_rows": own,
        "caveats": [
            "Ranks are a dynamic public observation from the board captured with this file's board_snapshot; "
            "an opponent played the game at some earlier rank, and the bucket is the rank measured now.",
            "A bucket's win rate is over our own episodes in the observation cache, which is a sample the "
            "observer chose by listing order, not a random sample of the field.",
            "Rewards are final cash. A win here is the platform's own comparison at that seat, not a "
            "paired counterfactual: opponent strength and seat are not controlled.",
            "The medal-zone bucket merges opponents we met; it does not identify which of our packages lost.",
        ],
    }
    out = pathlib.Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(document, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print("identity control: %d own episodes, %d mismatches" % (len(own), len(mismatches)))
    for label in sorted(by_bucket, key=lambda k: (k == UNJOINABLE, k)):
        row = by_bucket[label]
        curve = " ".join("gain %s: %.3f" % (k, v["win_rate"]) for k, v in sorted(
            row["gain_curve"].items(), key=lambda kv: int(kv[0])))
        print("  bucket %-10s n=%-4d W%-4d L%-4d D%-3d win %.3f %s median %+8.1f mean %+8.1f  %s | %s"
              % (label, row["games"], row["wins"], row["losses"], row["draws"], row["win_rate"],
                 str(row["wilson_95"]), row["median_gap_coins"], row["mean_gap_coins"], row["verdict"], curve))
    third = document["third_party_medal_zone_matches"]
    print("  third-party medal-zone games %d, median margin %s, winner cash %s, loser cash %s, ties %d"
          % (third["games"], third["median_margin_coins"], third["median_winner_cash"],
             third["median_loser_cash"], third["ties"]))
    print("wrote", out)


if __name__ == "__main__":
    main()
