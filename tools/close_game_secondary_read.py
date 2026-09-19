#!/usr/bin/env python3
"""CARD-CLOSE-GAME-DECIDER-20260919: the reporting the preregistration asked for on top of the
corpus pass. It separates our own close games from other teams' close games, locates where in the
season a close margin actually appears, and checks this instrument against the numbers already
recorded by CARD-TOP-TIER-CASH-PROVENANCE-20260919.

Reads derived reports and recorded replays only. Runs no engine episode and touches no production.

Usage:
    python tools/close_game_secondary_read.py --report <close_games.json> \
        --out <secondary_read.json> \
        [--census <v49_census.json> --census-episodes <directory of the same episodes>]
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from tools.close_game_curve import load_episode, seat_actions, team_of  # noqa: E402

OUR_TEAM = "OnlyFarms"


def sign_test(plus, minus):
    """Two-sided exact binomial test over the non-tied games."""
    decided = plus + minus
    if decided == 0:
        return 1.0
    smaller = min(plus, minus)
    tail = sum(math.comb(decided, i) for i in range(smaller + 1)) / (2 ** decided)
    return min(1.0, 2 * tail)


def quantiles(values):
    values = sorted(values)
    if not values:
        return {}

    def at(fraction):
        index = max(0, min(len(values) - 1, int(round(fraction * (len(values) - 1)))))
        return values[index]

    return {"n": len(values), "min": round(values[0], 4), "p25": round(at(.25), 4),
            "median": round(at(.5), 4), "p75": round(at(.75), 4), "max": round(values[-1], 4)}


def state_value(game, field):
    return (game["winner_state"].get(field), game["loser_state"].get(field))


def late_actions(game, verb):
    return (game["winner_late_actions"].get(verb, 0), game["loser_late_actions"].get(verb, 0))


def late_orders(game, verb):
    return (game["winner_late_orders"].get(verb, 0), game["loser_late_orders"].get(verb, 0))


QUANTITY_READERS = {}
for field in ("quadrants", "workers", "planted_tiles", "fertilised_tiles", "shed_product_units",
              "seeds_held"):
    QUANTITY_READERS[f"endstate:{field}"] = (lambda game, field=field: state_value(game, field))
for verb in ("PLANT", "WATER", "HARVEST", "FERTILIZE", "COLLECT_FERTILIZER", "PICKUP", "DROP",
             "PLACE", "MOVE", "CARE", "FEED", "DIG", "PASS"):
    QUANTITY_READERS[f"action:{verb}"] = (lambda game, verb=verb: late_actions(game, verb))
for verb in ("SELL", "HIRE", "BUY_LAND", "BUY_SEED", "BUY_PRODUCT", "BUY_ANIMAL"):
    QUANTITY_READERS[f"order:{verb}"] = (lambda game, verb=verb: late_orders(game, verb))


def contrast(subset, reader):
    pairs = []
    for game in subset:
        winner_value, loser_value = reader(game)
        if winner_value is None or loser_value is None:
            continue
        pairs.append((winner_value, loser_value, game["winner_team"]))
    if not pairs:
        return None
    winner_mean = sum(winner for winner, _loser, _team in pairs) / len(pairs)
    loser_mean = sum(loser for _winner, loser, _team in pairs) / len(pairs)
    winner_higher = sum(1 for winner, loser, _team in pairs if winner > loser)
    loser_higher = sum(1 for winner, loser, _team in pairs if winner < loser)
    winners = {team for winner, loser, team in pairs if winner > loser}
    decided = winner_higher + loser_higher
    return {"winner_mean": round(winner_mean, 3), "loser_mean": round(loser_mean, 3),
            "winner_minus_loser_mean": round(winner_mean - loser_mean, 3),
            "games": len(pairs), "winner_higher": winner_higher, "loser_higher": loser_higher,
            "direction_consistency": round(max(winner_higher, loser_higher) / decided, 3) if decided else None,
            "distinct_winners_on_that_side": len(winners),
            "sign_test_p": round(sign_test(winner_higher, loser_higher), 4)}


def our_game_row(game):
    """One of our close games read from our own side of the seat pair, won or lost."""
    we_won = team_of(game["winner_team"]) == OUR_TEAM
    ours, theirs = ("winner", "loser") if we_won else ("loser", "winner")
    return {"episode_id": game["episode_id"], "seed": game["seed"], "we_won": we_won,
            "opponent": game[f"{theirs}_team"], "margin_share": game["margin_share"],
            "gap_day_20": game["gap_at_day"].get("20"), "gap_day_25": game["gap_at_day"].get("25"),
            "gap_day_29": game["gap_at_day"].get("29"),
            "our_late_daily_growth": game["late_daily_growth"][ours],
            "their_late_daily_growth": game["late_daily_growth"][theirs],
            "our_end_state": game[f"{ours}_state"], "their_end_state": game[f"{theirs}_state"],
            "our_late_orders": game[f"{ours}_late_orders"], "their_late_orders": game[f"{theirs}_late_orders"]}


def reproduce_against_provenance_card(census_path, episodes_directory):
    """Recount whole-game market units with this card's own reader and compare to the retained rows."""
    census = json.load(open(census_path, encoding="utf-8"))
    compared = 0
    mismatches = []
    for profile in census["profiles"]:
        path = os.path.join(episodes_directory, f"episode-{profile['episode_id']}-replay.json")
        if not os.path.isfile(path):
            continue
        document = load_episode(path)
        _work, _orders, units = seat_actions(document["steps"], int(profile["seat"]), 0)
        for quantity, recorded in (profile.get("units_issued") or {}).items():
            compared += 1
            if units.get(quantity, 0) != recorded:
                mismatches.append({"episode_id": profile["episode_id"], "seat": profile["seat"],
                                   "quantity": quantity, "provenance_card": recorded,
                                   "close_game_recount": units.get(quantity, 0)})
    return {"quantities_compared": compared, "mismatch_count": len(mismatches),
            "mismatches": mismatches[:10]}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--report", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--census")
    parser.add_argument("--census-episodes")
    args = parser.parse_args()

    document = json.load(open(args.report, encoding="utf-8"))
    games = document["games"]
    involves_us = lambda game: OUR_TEAM in (team_of(game["winner_team"]), team_of(game["loser_team"]))
    ours = [game for game in games if involves_us(game)]
    others = [game for game in games if not involves_us(game)]

    def ranked(subset):
        rows = [(name, contrast(subset, reader)) for name, reader in QUANTITY_READERS.items()]
        rows = [(name, row) for name, row in rows if row]
        rows.sort(key=lambda pair: (pair[1]["sign_test_p"], -abs(pair[1]["winner_minus_loser_mean"])))
        return [{"quantity": name, **row} for name, row in rows[:8]]

    gap_days = ("5", "10", "15", "20", "25", "29")
    margins_at_day_20 = [game["gap_at_day"].get("20") for game in games if game["gap_at_day"].get("20") is not None]
    summary = {
        "card": document["card"],
        "primary_reading": document["verdict"],
        "corpus": {"close_games": len(games), "distinct_teams": document["coverage"]["distinct_teams"],
                   "games_involving_us": len(ours), "games_between_other_teams": len(others)},
        "margin_timeline_by_day": {day: quantiles([game["gap_at_day"].get(day) for game in games
                                                   if game["gap_at_day"].get(day) is not None])
                                   for day in gap_days},
        "at_day_20": {"eventual_winner_ahead_by_any_amount": sum(1 for value in margins_at_day_20 if value > 0),
                      "eventual_winner_behind_by_any_amount": sum(1 for value in margins_at_day_20 if value < 0),
                      "inside_one_percent": sum(1 for value in margins_at_day_20 if abs(value) <= 0.01)},
        "strongest_contrasts_pooled": ranked(games),
        "strongest_contrasts_excluding_our_own_games": ranked(others),
        "multiplicity_note": f"{len(QUANTITY_READERS)} quantities compared per stratum; one survivor near "
                             "p=0.05 is expected by chance and cannot carry a lever",
        "our_close_games": [our_game_row(game) for game in ours],
    }
    if args.census and args.census_episodes:
        summary["reproduction_against_provenance_card"] = reproduce_against_provenance_card(
            args.census, args.census_episodes)

    with open(args.out, "w", encoding="utf-8") as handle:
        json.dump(summary, handle, indent=1, ensure_ascii=False)
    print(json.dumps({"close_games": len(games), "ours": len(ours), "others": len(others),
                      "out": args.out}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
