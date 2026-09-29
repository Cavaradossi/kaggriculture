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
from datetime import datetime, timezone

CROP = "PLANT"
COVER_DAYS = 2          # engine L481: fertilising at `day` covers day, day+1, day+2.
FERTILISER = "FERTILIZER"


def would_extend_cover(cover, day):
    """Does fertilising this tile now actually buy cover? The engine takes `max(cover, day + 2)`."""
    return int(cover if cover is not None else -1) < day + COVER_DAYS


def is_crop(cell):
    return isinstance(cell, dict) and cell.get("kind") == CROP


def tile_at(tiles, x, y):
    row = tiles[y] if y < len(tiles) else None
    return row[x] if isinstance(row, list) and x < len(row) else None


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
    """Score one seat. Every action is judged against the observation it was issued from.

    The engine writes at row `i` both the action that was decided from row `i-1`'s view and the
    observation AFTER that action landed. Reading positions, cover and bags out of row `i` therefore
    describes a board this very action already changed - which is how a season of 112 fertilise actions
    first came out as "0.9 of them taken on a lapsed tile".
    """
    steps = episode["steps"]
    chances = gratis = fertilize_attempted = fertilize_executed = fertilize_effective = 0
    lapsed = lapsed_chances = covered_chances = 0
    verbs = Counter()
    for index in range(1, len(steps)):
        record = steps[index][seat]
        observation = (steps[index - 1][seat].get("observation") or {})
        farm = (observation.get("farms") or [{}, {}])[seat]
        tiles = farm.get("tiles") or []
        after_farm = ((record.get("observation") or {}).get("farms") or [{}, {}])[seat]
        day = int(observation.get("day") or 0)
        private = observation.get("private") or {}
        inventories = private.get("inventories") or []
        action = record.get("action")
        if not isinstance(action, dict):
            action = {}
        stocked = int((private.get("shed") or {}).get(FERTILISER) or 0) > 0 or any(
            int((bag or {}).get(FERTILISER) or 0) > 0 for bag in inventories)
        for bag_index, position, taken in units(farm, action):
            x, y = position[0], position[1]
            cell = tile_at(tiles, x, y)
            after_tiles = after_farm.get("tiles") or []
            bag = inventories[bag_index] if bag_index < len(inventories) else {}
            verb = taken[0] if isinstance(taken, list) and taken else "PASS"
            crop_ok = is_crop(cell) and would_extend_cover(int(cell.get("fertilized_until_day") or -1), day)
            if verb == "FERTILIZE":
                fertilize_attempted += 1
                if is_crop(cell) and int(cell.get("fertilized_until_day") or -1) < day:
                    lapsed += 1
                # The engine consumes one FERTILIZER from THIS unit's bag and writes
                # `fertilized_until_day = max(existing, day + 2)`; either can fail silently, and a legal
                # action on a tile already covered to day+2 burns the unit for nothing.
                if is_crop(cell) and int(bag.get(FERTILISER) or 0) > 0:
                    fertilize_executed += 1
                    after = tile_at(after_tiles, x, y)
                    if int(after.get("fertilized_until_day") or -1) > int(
                            cell.get("fertilized_until_day") or -1):
                        fertilize_effective += 1
                continue
            if not crop_ok:
                continue
            if int(bag.get(FERTILISER) or 0) > 0:
                chances += 1
                verbs["IDLE" if verb == "PASS" else str(verb)] += 1
                if int(cell.get("fertilized_until_day") or -1) < day:
                    lapsed_chances += 1
                else:
                    covered_chances += 1
            elif verb == "PASS" and stocked:
                # An idle hand standing where fertiliser would still buy cover, but the unit holds none:
                # capturing this step is NOT free, it first costs the walk to the bag and back, and the
                # tile keeps losing growth meanwhile. Counted separately from a loaded hand for that reason.
                gratis += 1
    return {"chances": chances, "gratis_chances": gratis, "fertilize_attempted": fertilize_attempted,
            "fertilize_executed": fertilize_executed, "fertilize_effective": fertilize_effective,
            "fertilize_actions_taken_under_lapsed_cover": lapsed,
            "chances_on_lapsed_tile": lapsed_chances, "chances_on_still_covered_tile": covered_chances,
            "chance_verbs": dict(verbs)}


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
            totals["chances_on_lapsed_tile"] += scored["chances_on_lapsed_tile"]
            totals["chances_on_still_covered_tile"] += scored["chances_on_still_covered_tile"]
            totals["gratis"] += scored["gratis_chances"]
            totals["attempted"] += scored["fertilize_attempted"]
            totals["executed"] += scored["fertilize_executed"]
            totals["effective"] += scored["fertilize_effective"]
            totals["fertilize_under_lapsed"] += scored["fertilize_actions_taken_under_lapsed_cover"]
            totals.update(Counter({"verb:" + k: v for k, v in scored["chance_verbs"].items()}))
            totals["seat_games"] += 1
            row["seats"][str(seat)] = scored
        per_game.append(row)
        if games % 10 == 0:
            print("  read", games, "games", flush=True)

    seat_games = max(1, totals["seat_games"])
    document = {"kind": "fertiliser-substitution-chances",
                "captured_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                "source": "%s %s" % (pathlib.Path(__file__).name, " ".join(
                    argv if argv is not None else sys.argv[1:])),
                "games": games, "seat_games": seat_games,
                "ours_only": args.ours_only, "refused": refused,
                "chances_per_seat_game": round(totals["chances"] / seat_games, 1),
                "chances_on_lapsed_tile_per_seat_game":
                    round(totals["chances_on_lapsed_tile"] / seat_games, 1),
                "chances_on_still_covered_tile_per_seat_game":
                    round(totals["chances_on_still_covered_tile"] / seat_games, 1),
                "gratis_chances_per_seat_game": round(totals["gratis"] / seat_games, 1),
                "fertilize_attempted_per_seat_game": round(totals["attempted"] / seat_games, 1),
                "fertilize_executed_per_seat_game": round(totals["executed"] / seat_games, 1),
                "fertilize_effective_per_seat_game": round(totals["effective"] / seat_games, 1),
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
    print("chances per seat-game: %.1f   FERTILIZE attempted %.1f / executed %.1f / effective %.1f "
          "(attempted on a lapsed tile: %.1f)"
          % (document["chances_per_seat_game"], document["fertilize_attempted_per_seat_game"],
             document["fertilize_executed_per_seat_game"], document["fertilize_effective_per_seat_game"],
             document["fertilize_taken_under_lapsed_cover_per_seat_game"]))
    print("chances on a tile whose cover has ALREADY lapsed: %.1f   on a tile still covered tomorrow: %.1f"
          % (document["chances_on_lapsed_tile_per_seat_game"],
             document["chances_on_still_covered_tile_per_seat_game"]))
    print("idle hand on a lapsed crop but fertiliser NOT in this bag (needs a fetch, so not free):  %.1f"
          % document["gratis_chances_per_seat_game"])
    print("what the missed chances were spending their step on:",
          json.dumps(document["chance_verbs_per_seat_game"], ensure_ascii=False))
    print("wrote", out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
