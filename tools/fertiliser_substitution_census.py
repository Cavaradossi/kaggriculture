"""How many fertiliser chances does a season actually offer, when a hand may be BUSY doing something else?

Why: `docs/CLOSED_AXES.md` row 48 closed fertiliser as `DECIDED_FERTILIZER_DELIVERY_UNREACHABLE_BY_A_WRAPPER`
- of 194.4 crops a seat sees in a season only 3.2 fired, because the wrapper was allowed to act only on a
hand that was already idle in that step. The top pool's own games record 188.9 FERTILIZE actions a season
per seat with fewer workers and less idle time than ours, so they are not waiting for free hands - they are
substituting the verb. This census counts substitution chances, which is the part the closure never
measured, so the row's scope can be stated instead of assumed.

Shape read off the files: the engine acts on the tile under a hand as `farm["tiles"][y][x]`, a live field
cell is a dict with `kind`/`crop`/`fertilized_until_day`, a locked cell is the string "LOCKED", an emptied
cell is `None`. `FEED`/fertilising take the item from the ACTING hand's own inventory
(`private["inventories"][hand]`), and `observation.farms[seat]["hands"]` lists the positions in the same
order as `action.hands`.

Reads only. 0 engine games.

    python tools/fertiliser_substitution_census.py --episode-list FILE [--ours-only] --out PATH
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys
from collections import Counter

CROP = "PLANT"
COVER_DAYS = 2          # engine L481: fertilising at `day` covers day, day+1, day+2.
FERTILISER = "FERTILIZER"


def would_extend_cover(cover, day):
    """Does fertilising this tile now actually buy cover? The engine takes `max(cover, day + 2)`."""
    return int(cover if cover is not None else -1) < day + COVER_DAYS


def is_crop(cell):
    return isinstance(cell, dict) and cell.get("kind") == CROP


def units(farm, action):
    """Every unit of this seat in the engine's own indexing: farmer at 0, then hired hands.

    `_farmer_inventory` documents `private["inventories"]` as `[main_farmer, *hands]`, so a hand at index i
    of `farm["hands"]` holds bag i + 1. Reading hand i against bag i was this instrument's first bug: it
    turned a pool that fertilises 188.9 times a season into a reported `fired` of 0.0.
    """
    out = []
    farmer_position = farm.get("farmer")
    farmer_action = action.get("farmer")
    if isinstance(farmer_action, str):
        farmer_action = [farmer_action]
    if isinstance(farmer_position, list):
        out.append((0, farmer_position, farmer_action or []))
    positions = farm.get("hands") or []
    taken = action.get("hands") or []
    for index, position in enumerate(positions):
        if isinstance(position, list):
            out.append((index + 1, position, taken[index] if index < len(taken) else []))
    return out


def census(episode, seat):
    chances = fertilize_actions = 0
    lapsed = 0
    verbs = Counter()
    for step in episode["steps"]:
        record = step[seat]
        observation = record.get("observation") or {}
        farm = (observation.get("farms") or [{}, {}])[seat]
        tiles = farm.get("tiles") or []
        day = int(observation.get("day") or 0)
        inventories = (observation.get("private") or {}).get("inventories") or []
        action = record.get("action")
        if not isinstance(action, dict):
            action = {}
        for index, position, taken in units(farm, action):
            x, y = position[0], position[1]
            row = tiles[y] if y < len(tiles) else None
            cell = row[x] if isinstance(row, list) and x < len(row) else None
            bag = inventories[index] if index < len(inventories) else {}
            verb = taken[0] if isinstance(taken, list) and taken else "PASS"
            if verb == "FERTILIZE":
                fertilize_actions += 1
                if is_crop(cell) and int((cell or {}).get("fertilized_until_day") or -1) < day:
                    lapsed += 1
                continue
            if not is_crop(cell) or int(bag.get(FERTILISER) or 0) <= 0:
                continue
            cover = int(cell.get("fertilized_until_day") or -1)
            if not would_extend_cover(cover, day):
                continue
            chances += 1
            verbs["IDLE" if verb == "PASS" else str(verb)] += 1
    return {"chances": chances, "fertilize_actions": fertilize_actions,
            "fertilize_actions_taken_under_lapsed_cover": lapsed, "chance_verbs": dict(verbs)}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--episode-list", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--ours-only", action="store_true",
                        help="score only the OnlyFarms seat; default scores every seat and reports per seat")
    args = parser.parse_args(argv)

    paths = [line.strip() for line in open(args.episode_list, encoding="utf-8") if line.strip()]
    totals = Counter()
    games = refused = 0
    per_game = []
    for path in paths:
        try:
            episode = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
        except Exception as error:
            refused += 1
            print("FAILED", path[-24:], type(error).__name__, str(error)[:120], flush=True)
            continue
        names = (episode.get("info") or {}).get("TeamNames") or []
        seats = ([index for index, name in enumerate(names) if "OnlyFarms" in name] if args.ours_only
                 else list(range(len(names))))
        if not seats:
            refused += 1
            continue
        games += 1
        row = {"file": pathlib.Path(path).name, "teams": names, "seats": {}}
        for seat in seats:
            scored = census(episode, seat)
            totals["chances"] += scored["chances"]
            totals["fertilize_actions"] += scored["fertilize_actions"]
            totals["fertilize_under_lapsed"] += scored["fertilize_actions_taken_under_lapsed_cover"]
            totals.update(Counter({"verb:" + k: v for k, v in scored["chance_verbs"].items()}))
            totals["seat_games"] += 1
            row["seats"][str(seat)] = scored
        per_game.append(row)
        if games % 10 == 0:
            print("  read", games, "games", flush=True)

    seat_games = max(1, totals["seat_games"])
    document = {"kind": "fertiliser-substitution-chances", "games": games, "seat_games": seat_games,
                "ours_only": args.ours_only, "refused": refused,
                "chances_per_seat_game": round(totals["chances"] / seat_games, 1),
                "fertilize_actions_per_seat_game": round(totals["fertilize_actions"] / seat_games, 1),
                "fertilize_taken_under_lapsed_cover_per_seat_game":
                    round(totals["fertilize_under_lapsed"] / seat_games, 1),
                "chance_verbs_per_seat_game": {k[5:]: round(v / seat_games, 1)
                                               for k, v in sorted(totals.items())
                                               if k.startswith("verb:")},
                "per_game": per_game}
    out = pathlib.Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(document, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print("games", games, "seat_games", seat_games, "refused", refused)
    print("chances per seat-game: %.1f   FERTILIZE actions per seat-game: %.1f "
          "(of which taken on a lapsed tile: %.1f)"
          % (document["chances_per_seat_game"], document["fertilize_actions_per_seat_game"],
             document["fertilize_taken_under_lapsed_cover_per_seat_game"]))
    print("what the missed chances were spending their step on:",
          json.dumps(document["chance_verbs_per_seat_game"], ensure_ascii=False))
    print("wrote", out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
