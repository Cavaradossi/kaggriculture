#!/usr/bin/env python3
"""What had the winner already built by the time the cash says nothing?

The cash windows show that no one has separated anyone by day 9 (0-84 coins, inside the 0-100
identical-play floor), and that the top pool's cash gain by day 9 is about a fifth of ours - they are
spending it. So an opening-quality claim has to be read off capital standing on the board, not off cash:
crops in the ground by commodity, how much of the land is open, pasture, fertilised tiles, quadrants
unlocked, and payroll.

Offline and read-only: 0 engine games, no network.

Run:  python tools/capital_formation.py --episode-list <paths> [--days 9,15,21,25,30] [--out <json>]
"""
from __future__ import annotations

import argparse
import json
import pathlib
import statistics
import sys
from collections import Counter
from datetime import datetime, timezone

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from episode_cash_trajectory import label  # same filename rule as the other two readers
from operator_identity import is_our_team_name

STEPS_PER_DAY = 24
DEFAULT_DAYS = "9,15,21,25,30"


def capital(record, seat):
    """One seat's board, payroll and cash at the moment this observation was taken."""
    farms = (record.get("observation") or {}).get("farms") or []
    if len(farms) <= seat:
        return {}
    farm = farms[seat]
    crops, pasture, planted, fertilised, open_tiles = Counter(), 0, 0, 0, 0
    day = (record.get("observation") or {}).get("day")
    for row in (farm.get("tiles") or []):
        for cell in (row or []):
            if cell is None:
                # A harvested tile is `None`; a locked one is the string "LOCKED". Only the first is land.
                open_tiles += 1
                continue
            if isinstance(cell, dict):
                open_tiles += 1
                kind = cell.get("kind")
                if kind == "PLANT":
                    planted += 1
                    crops[str(cell.get("crop"))] += 1
                    if int(cell.get("fertilized_until_day") or -1) >= int(day or 0):
                        fertilised += 1
                elif kind == "PASTURE":
                    pasture += 1
    hands = farm.get("hands") or []
    return {"cash": farm.get("money"), "open_tiles": open_tiles, "planted_tiles": planted,
            "pasture_tiles": pasture, "fertilised_tiles": fertilised, "crops": dict(crops),
            "quadrants": len(farm.get("unlocked_quadrants") or []), "workers": len(hands)}


def at_day(episode, seat, season_day):
    steps = episode["steps"]
    index = min(season_day * STEPS_PER_DAY - 1, len(steps) - 1)
    return capital(steps[index][seat], seat)


def seat_of(episode, is_ours):
    """Which seat our team plays, or None when neither name is ours (a third-party game)."""
    names = (episode.get("info") or {}).get("TeamNames") or []
    return next((index for index, name in enumerate(names) if is_ours(name)), None)


def summarise(games):
    if not games:
        return {"games": 0}
    def mean(pick):
        values = [pick(game) for game in games]
        values = [v for v in values if v is not None]
        return round(statistics.fmean(values), 1) if values else None
    crop_totals = Counter()
    for game in games:
        crop_totals.update(game["crops"])
    return {"games": len(games),
            "cash": mean(lambda g: g["cash"]),
            "planted_tiles": mean(lambda g: g["planted_tiles"]),
            "pasture_tiles": mean(lambda g: g["pasture_tiles"]),
            "fertilised_tiles": mean(lambda g: g["fertilised_tiles"]),
            "open_tiles": mean(lambda g: g["open_tiles"]),
            "quadrants": mean(lambda g: g["quadrants"]),
            "workers": mean(lambda g: g["workers"]),
            "crops_per_game": {item: round(count / len(games), 1)
                               for item, count in crop_totals.most_common(8)}}


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--episode-list", required=True)
    parser.add_argument("--days", default=DEFAULT_DAYS, help="1-based season days to read at")
    parser.add_argument("--pool", default="own")
    parser.add_argument("--split-by-team", action="store_true",
                        help="also group seats by whether the team name is ours")
    parser.add_argument("--out", default=None)
    args = parser.parse_args()

    days = [int(value) for value in args.days.split(",")]
    paths = [line.strip() for line in
             pathlib.Path(args.episode_list).read_text(encoding="utf-8").splitlines() if line.strip()]
    games = []
    skipped = 0
    for path in paths:
        episode = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
        rewards = episode.get("rewards") or [None, None]
        if rewards[0] is None or rewards[0] == rewards[1] or len(episode["steps"]) < STEPS_PER_DAY:
            skipped += 1
            continue
        winner, loser = (0, 1) if rewards[0] > rewards[1] else (1, 0)
        game = {"file": pathlib.Path(path).name,
                "winner": {day: at_day(episode, winner, day) for day in days},
                "loser": {day: at_day(episode, loser, day) for day in days}}
        if args.split_by_team:
            ours = seat_of(episode, is_our_team_name)
            game["ours"] = None if ours is None else {
                day: at_day(episode, ours, day) for day in days}
            game["theirs"] = None if ours is None else {
                day: at_day(episode, 1 - ours, day) for day in days}
        games.append(game)
        print("  read", label(path), flush=True)

    document = {"kind": "capital-formation", "pool": args.pool, "captured_at":
                datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                "source": " ".join([sys.executable, "tools/capital_formation.py"] + sys.argv[1:]),
                "decisive_games": len(games), "games_skipped": skipped, "days": days,
                "by_day": {str(day): {"winner": summarise([g["winner"][day] for g in games]),
                                      "loser": summarise([g["loser"][day] for g in games])}
                           for day in days},
                "caveats": [
                    "a tile is capital only in the sense that it stands on the board at that boundary; "
                    "what it is worth at season end is a separate question this tool does not price",
                    "winner and loser are labelled by the result of the same game, so every column is a "
                    "paired within-game comparison, not a comparison between opponent pools",
                    "in our own games only one of the two seats is ours, so a cross-pool contrast must be "
                    "read from by_day_who (when --split-by-team is given), never from those two columns",
                ]}
    if args.split_by_team:
        paired = [game for game in games if game.get("ours")]
        document["games_with_our_seat"] = len(paired)
        document["by_day_who"] = {
            str(day): {"ours": summarise([game["ours"][day] for game in paired]),
                       "theirs": summarise([game["theirs"][day] for game in paired])}
            for day in days}
        for day in days:
            who = document["by_day_who"][str(day)]
            print("  day %-3s OURS cash %8s planted %5s open %5s quad %4s workers %5s | "
                  "theirs cash %8s planted %5s open %5s quad %4s workers %5s"
                  % (day, who["ours"]["cash"], who["ours"]["planted_tiles"], who["ours"]["open_tiles"],
                     who["ours"]["quadrants"], who["ours"]["workers"],
                     who["theirs"]["cash"], who["theirs"]["planted_tiles"], who["theirs"]["open_tiles"],
                     who["theirs"]["quadrants"], who["theirs"]["workers"]), flush=True)
    for day in days:
        w, l = document["by_day"][str(day)]["winner"], document["by_day"][str(day)]["loser"]
        print("  day %-3s winner cash %8s planted %5s pasture %5s fert %5s open %5s quad %4s workers %5s | "
              "loser cash %8s planted %5s pasture %5s fert %5s open %5s quad %4s workers %5s"
              % (day, w["cash"], w["planted_tiles"], w["pasture_tiles"], w["fertilised_tiles"],
                 w["open_tiles"], w["quadrants"], w["workers"],
                 l["cash"], l["planted_tiles"], l["pasture_tiles"], l["fertilised_tiles"],
                 l["open_tiles"], l["quadrants"], l["workers"]), flush=True)
    if args.out:
        out = pathlib.Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(document, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        print("wrote", out)


if __name__ == "__main__":
    main()
