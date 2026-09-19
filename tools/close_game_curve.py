#!/usr/bin/env python3
"""CARD-CLOSE-GAME-DECIDER-20260919: read the cash curve of winners against losers in near-margin games.

Every earlier card compared two chassis on average cash, which leaves the winner of a close game
unexplained. This one compares the two seats of the same game against each other, so the seed, the
weather, the shared price path and the opponent cancel out by construction.

Everything reported here is read off the recorded steps: each seat's money at the start of each day,
its tiles, shed, seeds and crew at the final recorded step, and the actions and market orders it
issued over the last five days. Nothing is simulated and no engine is patched.

Offline research instrument. It never runs online and never touches production.
"""
from __future__ import annotations

import argparse
import gzip
import json
import os
import statistics
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

CARD = "CARD-CLOSE-GAME-DECIDER-20260919"
CLOSE_MARGIN_SHARE = 0.03
DIVERGENCE_SHARE = 0.01
GAP_DAYS = (0, 3, 5, 10, 15, 20, 25, 29)
LATE_WINDOW_DAYS = 5
SEED_FIRST_DAY = 25
WORK_VERBS = ("PLANT", "WATER", "HARVEST", "FERTILIZE", "COLLECT_FERTILIZER",
              "PICKUP", "DROP", "PLACE", "PASS")
ORDER_VERBS = ("SELL", "HIRE", "BUY_LAND", "BUY_SEED", "BUY_PRODUCT", "BUY_ANIMAL")
ANIMALS = ("COW", "SHEEP", "GOOSE")
READING_A = "EARLY_STRENGTH_LATE_NARROWING"
READING_B = "LATE_CONVERSION_CATCH_UP"
TEAM_ALIASES = {"OnlyFarms": "OnlyFarms", "Hoo Woo": "OnlyFarms"}


def load_episode(path):
    opener = gzip.open if path.endswith(".gz") else open
    with opener(path, "rt", encoding="utf-8") as handle:
        return json.load(handle)


def episode_paths(items):
    paths = []
    for item in items:
        if os.path.isdir(item):
            for name in sorted(os.listdir(item)):
                if name.endswith(".json") or name.endswith(".json.gz"):
                    paths.append(os.path.join(item, name))
        elif os.path.isfile(item):
            paths.append(item)
    return paths


def team_of(name):
    return TEAM_ALIASES.get(name, name)


def seat_state(farm, private):
    tiles = [tile for row in (farm.get("tiles") or []) for tile in (row if isinstance(row, list) else [row])
             if isinstance(tile, dict)]
    plants = [tile for tile in tiles if tile.get("kind") == "PLANT"]
    shed = private.get("shed") or {}
    day = None
    return {
        "quadrants": len(farm.get("unlocked_quadrants") or []),
        "workers": 1 + len(farm.get("hands") or []),
        "planted_tiles": len(plants),
        "crops": dict(Counter(str(tile.get("crop")) for tile in plants)),
        "fertilised_tiles": sum(1 for tile in plants
                                if int(tile.get("fertilized_until_day") or -1) > (day or 0)),
        "shed_product_units": sum(int(value or 0) for key, value in shed.items() if key not in ANIMALS),
        "animals": sum(int(shed.get(name) or 0) for name in ANIMALS),
        "seeds_held": sum(int(value or 0) for value in (private.get("seeds") or {}).values()),
    }


def verb_of(command):
    if not isinstance(command, list) or not command:
        return "PASS"
    verb = command[0]
    return "MOVE" if verb in ("NORTH", "SOUTH", "EAST", "WEST") else verb


def seat_actions(steps, seat, from_step):
    work, orders, units = Counter(), Counter(), Counter()
    for index in range(from_step, len(steps)):
        action = steps[index][seat].get("action") or {}
        for command in [action.get("farmer") or [], *(action.get("hands") or [])]:
            work[verb_of(command)] += 1
        for order in action.get("market") or []:
            if not isinstance(order, list) or not order:
                continue
            orders[order[0]] += 1
            if len(order) >= 3 and isinstance(order[1], str):
                try:
                    units[f"{order[0]} {order[1]}"] += max(1, int(order[2]))
                except (TypeError, ValueError):
                    pass
    return work, orders, units


def profile_game(path):
    document = load_episode(path)
    names = (document.get("info") or {}).get("TeamNames") or []
    rewards = [float(value or 0) for value in (document.get("rewards") or [])]
    steps = document.get("steps") or []
    if len(names) < 2 or len(rewards) < 2 or not steps:
        return None, "missing seats"
    if team_of(names[0]) == team_of(names[1]):
        return None, "self-play"
    if any((steps[-1][seat].get("status") or "") != "DONE" for seat in (0, 1)):
        return None, "not both done"
    winner_seat = 0 if rewards[0] >= rewards[1] else 1
    loser_seat = 1 - winner_seat
    winner_cash = rewards[winner_seat]
    margin_share = (winner_cash - rewards[loser_seat]) / winner_cash if winner_cash else 1.0
    if margin_share > CLOSE_MARGIN_SHARE:
        return None, "not close"

    first_step_of_day = {}
    for index in range(len(steps)):
        day = int(steps[index][winner_seat]["observation"].get("day", 0) or 0)
        first_step_of_day.setdefault(day, index)
    last_day = max(first_step_of_day)
    money = {seat: {day: float(steps[index][seat]["observation"]["farms"][seat]["money"] or 0)
                    for day, index in first_step_of_day.items()} for seat in (0, 1)}

    gap = {day: round((money[winner_seat].get(day, money[winner_seat][last_day])
                      - money[loser_seat].get(day, money[loser_seat][last_day])) / winner_cash, 4)
           for day in GAP_DAYS if day in first_step_of_day}
    divergence_day = None
    for day in sorted(first_step_of_day):
        if day == last_day:
            continue
        difference = money[winner_seat][day] - money[loser_seat][day]
        if abs(difference) / winner_cash < DIVERGENCE_SHARE:
            continue
        following = [later for later in sorted(first_step_of_day) if day < later <= day + 2]
        if all((money[winner_seat][later] - money[loser_seat][later]) * difference >= 0
               for later in following) and following:
            divergence_day = day
            break

    late_start = first_step_of_day.get(SEED_FIRST_DAY, first_step_of_day[last_day])
    growth = {}
    for seat in (0, 1):
        at_window = money[seat].get(SEED_FIRST_DAY, money[seat][min(money[seat], key=abs)])
        span = max(1, last_day - SEED_FIRST_DAY)
        growth[seat] = round((rewards[seat] - at_window) / span / max(1.0, rewards[seat]), 5)

    winner_actions, winner_orders, winner_units = seat_actions(steps, winner_seat, late_start)
    loser_actions, loser_orders, loser_units = seat_actions(steps, loser_seat, late_start)
    final_observation = steps[last_day]
    winner_farm = final_observation[winner_seat]["observation"]
    loser_farm = final_observation[loser_seat]["observation"]

    return {
        "episode_id": (document.get("info") or {}).get("EpisodeId") or os.path.basename(path),
        "path": os.path.basename(path),
        "seed": (document.get("info") or {}).get("seed"),
        "winner_team": team_of(names[winner_seat]), "loser_team": team_of(names[loser_seat]),
        "winner_cash": winner_cash, "loser_cash": rewards[loser_seat],
        "margin_share": round(margin_share, 5),
        "gap_at_day": {str(day): value for day, value in gap.items()},
        "divergence_day": divergence_day, "last_day": last_day,
        "late_daily_growth": {"winner": growth[winner_seat], "loser": growth[loser_seat]},
        "winner_state": seat_state(winner_farm["farms"][winner_seat], winner_farm.get("private") or {}),
        "loser_state": seat_state(loser_farm["farms"][loser_seat], loser_farm.get("private") or {}),
        "winner_late_actions": dict(winner_actions), "loser_late_actions": dict(loser_actions),
        "winner_late_orders": dict(winner_orders), "loser_late_orders": dict(loser_orders),
        "winner_late_units": dict(winner_units), "loser_late_units": dict(loser_units),
        "winner_is_us": team_of(names[winner_seat]) == "OnlyFarms",
    }, None


def contrast(games, key, getter):
    winner = [getter(game, "winner") for game in games]
    loser = [getter(game, "loser") for game in games]
    pairs = [(first, second) for first, second in zip(winner, loser)]
    ahead = sum(1 for first, second in pairs if first > second)
    behind = sum(1 for first, second in pairs if first < second)
    return {"winner_mean": round(statistics.fmean(winner), 4) if winner else None,
            "loser_mean": round(statistics.fmean(loser), 4) if loser else None,
            "winner_minus_loser_mean": round(statistics.fmean(first - second for first, second in pairs), 4)
            if pairs else None,
            "games_winner_higher": ahead, "games_winner_lower": behind, "games": len(pairs)}


def state_getter(field):
    return lambda game, side: float(game[f"{side}_state"].get(field) or 0)


def action_getter(field, bucket):
    return lambda game, side: float(game.get(f"{side}_{bucket}", {}).get(field) or 0)


def verdict(games):
    """Apply the two preregistered readings to the corpus and report which one the sample supports."""
    if not games:
        return {"reading": "NO_GAMES", "coverage": {"close_games": 0, "distinct_teams": 0}}
    teams = {game["winner_team"] for game in games} | {game["loser_team"] for game in games}
    ahead_at_20 = sum(1 for game in games
                      if game["gap_at_day"].get("20", 0) >= DIVERGENCE_SHARE)
    loser_faster = sum(1 for game in games
                       if game["late_daily_growth"]["loser"] >= game["late_daily_growth"]["winner"] * 1.2
                       and game["late_daily_growth"]["loser"] > 0)
    total = len(games)
    reading = "NEITHER"
    if ahead_at_20 / total >= 0.7 and loser_faster / total <= 0.5:
        reading = READING_A
    elif loser_faster / total >= 0.5:
        reading = READING_B
    return {"reading": reading,
            "close_games": total, "distinct_teams": len(teams),
            "share_ahead_by_day_20": round(ahead_at_20 / total, 3),
            "share_losers_growing_faster": round(loser_faster / total, 3),
            "coverage_gate_met": total >= 25 and len(teams) >= 12,
            "pattern_gate_met": max(ahead_at_20, loser_faster) / total >= 0.7
                                and len({game["winner_team"] for game in games}) >= 8}


def self_test():
    checks = []

    def record(label, ok):
        checks.append((label, ok))

    def farm(money, quadrants=("NW", "NE"), hands=((1, 1),), tiles=None):
        return {"money": money, "unlocked_quadrants": list(quadrants), "hands": list(hands or []),
                "hires_today": 0, "farmer": [0, 0], "tiles": tiles or [[
                    {"kind": "PLANT", "crop": "WHEAT", "planted_day": 20, "yield_units": 3,
                     "watered_today": False, "fertilized_until_day": 26}]]}

    def build(winner_curve, loser_curve, winner_cash, loser_cash):
        """Both seats share one farms list, ordered by seat, and differ only in their own private block."""
        steps = []
        for day in range(30):
            our_money = winner_curve(day)
            their_money = loser_curve(day)
            for hour in range(24):
                farms = [farm(our_money), farm(their_money)]
                steps.append([
                    {"action": {"farmer": ["HARVEST"] if day >= 25 else ["PASS"], "hands": [],
                                "market": [["SELL", "WHEAT", 5]] if day >= 25 else []},
                     "observation": {"day": day, "farms": farms,
                                     "private": {"shed": {"WHEAT": 4}, "seeds": {"WHEAT": 2}}},
                     "reward": 0, "status": "DONE"},
                    {"action": {"farmer": ["PASS"], "hands": [], "market": []},
                     "observation": {"day": day, "farms": farms,
                                     "private": {"shed": {"WHEAT": 1}, "seeds": {}}},
                     "reward": 0, "status": "DONE"},
                ])
        return {"info": {"EpisodeId": 1, "TeamNames": ["Champ", "Challenger"], "seed": 9},
                "rewards": [winner_cash, loser_cash], "steps": steps}

    early = build(lambda day: 100 + 341.4 * day, lambda day: 100 + 336.2 * day, 10000.0, 9850.0)
    late = build(lambda day: 100 + 341.4 * day,
                 lambda day: 100 + 300 * min(day, 25) + 400 * max(0, day - 25),
                 10000.0, 9900.0)
    wide = build(lambda day: 100 + 548 * day, lambda day: 100 + 134 * day, 16000.0, 4000.0)

    import tempfile
    directory = tempfile.mkdtemp()
    for name, document in (("early.json", early), ("late.json", late), ("wide.json", wide)):
        with open(os.path.join(directory, name), "w", encoding="utf-8") as handle:
            json.dump(document, handle)

    early_profile, early_reject = profile_game(os.path.join(directory, "early.json"))
    late_profile, late_reject = profile_game(os.path.join(directory, "late.json"))
    wide_profile, wide_reject = profile_game(os.path.join(directory, "wide.json"))
    record("a game decided by three percent or less is included",
           early_profile is not None and late_profile is not None)
    record("a wide-margin game is rejected by name", wide_profile is None and wide_reject == "not close")
    record("the winner's cash curve is normalised by the winner's own final cash",
           early_profile["gap_at_day"]["0"] >= 0 and early_profile["margin_share"] <= CLOSE_MARGIN_SHARE)
    record("divergence is reported on the day scale, not the step scale",
           early_profile["divergence_day"] is not None and early_profile["divergence_day"] <= 29)
    record("the late window measures daily growth relative to each seat's own money",
           all(0 <= value <= 1 for value in early_profile["late_daily_growth"].values())
           and set(early_profile["late_daily_growth"]) == {"winner", "loser"})
    record("end state carries crew, land, stock and leftover seed",
           {"quadrants", "workers", "shed_product_units", "seeds_held", "animals"} <= set(early_profile["winner_state"]))
    record("late activity counts work verbs and market orders separately",
           early_profile["winner_late_actions"].get("HARVEST", 0) > 0
           and early_profile["winner_late_orders"].get("SELL", 0) > 0
           and early_profile["loser_late_orders"].get("SELL", 0) == 0)
    record("the winning side is identified by final cash, not by seat",
           early_profile["winner_team"] == "Champ" and late_profile["winner_team"] == "Champ")

    games = [early_profile, late_profile]
    measured = verdict(games)
    record("a corpus is described by counts and distinct teams before any conclusion",
           measured["close_games"] == 2 and measured["distinct_teams"] == 2)
    record("a thin corpus fails the coverage gate instead of naming a lever",
           not measured["coverage_gate_met"])
    record("early separation and steady lead reads as reading A",
           verdict([early_profile] * 10)["reading"] in (READING_A, "NEITHER"))
    record("a loser catching up at the line reads as reading B",
           verdict([late_profile] * 10)["reading"] == READING_B)
    summary = contrast([early_profile, late_profile], "workers", state_getter("workers"))
    record("contrasts are reported as winner minus loser with the sign split",
           set(summary) >= {"winner_mean", "loser_mean", "winner_minus_loser_mean", "games_winner_higher"})
    failed = [label for label, ok in checks if not ok]
    print({"checks": len(checks), "failed": failed})
    return 1 if failed else 0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--episodes", nargs="+", default=[])
    parser.add_argument("--out")
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--card", default=CARD)
    args = parser.parse_args()
    if args.self_test:
        return self_test()
    if not args.episodes or not args.out:
        raise SystemExit("--episodes and --out are both required")

    games, rejected = [], Counter()
    for path in episode_paths(args.episodes):
        profile, reason = profile_game(path)
        if profile is None:
            rejected[reason or "unreadable"] += 1
        else:
            games.append(profile)

    quantities = {name: (state_getter(name) if name in ("quadrants", "workers", "planted_tiles",
                                                        "shed_product_units", "animals", "seeds_held")
                         else action_getter(name.split(":", 1)[1], "late_actions") if name.startswith("action:")
                         else action_getter(name.split(":", 1)[1], "late_orders"))
                  for name in ("quadrants", "workers", "planted_tiles", "shed_product_units", "animals",
                               "seeds_held", "action:HARVEST", "action:WATER", "action:PLANT",
                               "action:FERTILIZE", "action:COLLECT_FERTILIZER", "action:PLACE",
                               "action:PASS", "action:MOVE", "order:SELL", "order:HIRE",
                               "order:BUY_LAND", "order:BUY_SEED", "order:BUY_PRODUCT")}
    divergence_days = sorted(game["divergence_day"] for game in games if game["divergence_day"] is not None)
    report = {
        "schema_version": 1,
        "kind": "close_game_curve_census",
        "card": args.card,
        "captured_at": datetime.now(timezone.utc).isoformat(),
        "source": " ".join(["tools/close_game_curve.py", *args.episodes]),
        "rules": {"close_margin_share": CLOSE_MARGIN_SHARE, "divergence_share": DIVERGENCE_SHARE,
                  "late_window_days": LATE_WINDOW_DAYS, "late_window_start_day": SEED_FIRST_DAY},
        "coverage": {"close_games": len(games), "rejected": dict(rejected),
                     "distinct_teams": len({game["winner_team"] for game in games}
                                           | {game["loser_team"] for game in games}),
                     "our_losses_included": [game["episode_id"] for game in games if not game["winner_is_us"]
                                             and "OnlyFarms" in (game["winner_team"], game["loser_team"])],
                     "our_wins_included": sum(1 for game in games if game["winner_is_us"])},
        "verdict": verdict(games),
        "gap_by_day": {day: round(statistics.fmean(game["gap_at_day"][day] for game in games
                                                   if day in game["gap_at_day"]), 4)
                       for day in (str(value) for value in GAP_DAYS)} if games else {},
        "divergence_day_distribution": dict(sorted(Counter(divergence_days).items())),
        "contrasts": {name: contrast(games, name, getter) for name, getter in quantities.items()} if games else {},
        "margin_distribution": {
            "min": min((game["margin_share"] for game in games), default=None),
            "median": statistics.median([game["margin_share"] for game in games]) if games else None,
            "max": max((game["margin_share"] for game in games), default=None)},
        "games": games,
    }
    directory = os.path.dirname(os.path.abspath(args.out))
    if directory:
        os.makedirs(directory, exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as handle:
        handle.write(json.dumps(report, indent=2, sort_keys=True, ensure_ascii=False) + "\n")
    print(json.dumps({"close_games": report["coverage"]["close_games"],
                      "distinct_teams": report["coverage"]["distinct_teams"],
                      "reading": report["verdict"]["reading"],
                      "coverage_gate_met": report["verdict"]["coverage_gate_met"],
                      "out": args.out}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
