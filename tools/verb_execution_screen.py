#!/usr/bin/env python3
"""Did the engine actually perform the actions a package issued, or did it shrug them off?

The pinned engine processes an illegal or inapplicable action as a silent no-op (kaggriculture.py
`_apply_unit_action`: "Invalid / illegal actions are silent no-ops"), and a replay records the action
whether or not anything happened. So a season of verbs is not a season of effects, and this repository
has never measured the difference for any verb except fertilising.

What is checked, per unit action that is not `PASS`: did ANYTHING LOCAL to that unit change between the
observation it was decided from (row `i-1`) and the observation that row `i` records after it landed -
its position, its own bag, or the tile under it. `local_change == 0` therefore means "no evidence this
action did anything", and it is an UPPER BOUND on silent rejection, not a count of defects:

  * an idempotent legal action (watering a tile that is already watered) leaves nothing local to show;
  * the market block is not covered here at all - it is scored by tools/recorded_episode_ledger.py;
  * another unit touching the same tile in the same step shows up as a change attributed to this one.

The known-answer control named in the brief: the `FERTILIZE` row must land near the numbers measured
under conditions in docs/RESEARCH.md 4.51 追加九 - ours 113.2 attempted / 112.2 executed / 111.8
effective per seat-season, top pool 209.4 / 209.3 / 209.3. If it does not, this screen is wrong and no
cross-verb conclusion may be drawn from it.

Offline and read-only apart from --out. 0 engine games.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys
from collections import Counter
from datetime import datetime, timezone



def _observation_farm(record, seat):
    farms = (record.get("observation") or {}).get("farms") or []
    return farms[seat] if seat < len(farms) else None


def _tile(farm, x, y):
    row = (farm.get("tiles") or [])
    row = row[y] if y < len(row) else None
    return row[x] if isinstance(row, list) and x < len(row) else None


def _units(farm):
    """`(bag index, position)` for the farmer then each hired hand, in the engine's own indexing.

    `private["inventories"]` is `[main_farmer, *hands]`, so hand `i` of `farm["hands"]` carries bag `i+1`.
    """
    out = []
    if isinstance(farm.get("farmer"), list):
        out.append((0, tuple(farm["farmer"])))
    for index, position in enumerate(farm.get("hands") or []):
        if isinstance(position, list):
            out.append((index + 1, tuple(position)))
    return out


def _bags(record):
    return ((record.get("observation") or {}).get("private") or {}).get("inventories") or []


def _local_state(farm, bags, bag_index, position):
    bag = bags[bag_index] if bag_index < len(bags) else {}
    return (position, dict(bag or {}), _tile(farm, position[0], position[1]))


def tally(episode, seat=0):
    """Score one seat of one recorded episode: every non-PASS unit action, and whether anything local moved."""
    steps = episode.get("steps") or []
    verbs = {}
    refused = Counter()
    totals_unattributable = 0
    for index in range(1, len(steps)):
        record = steps[index][seat]
        prior = steps[index - 1][seat]
        before_farm = _observation_farm(prior, seat)
        after_farm = _observation_farm(record, seat)
        action = record.get("action")
        if not isinstance(action, dict):
            refused["row carries no action dict"] += 1
            continue
        if before_farm is None or after_farm is None:
            refused["one of the two rows carries no farm for this seat"] += 1
            continue
        before_units, after_units = _units(before_farm), _units(after_farm)
        before_bags, after_bags = _bags(prior), _bags(record)
        issued = [action.get("farmer") or []] + list(action.get("hands") or [])
        unattributable = 0
        for position_in_roster, (bag_index, was_at) in enumerate(before_units):
            taken = issued[position_in_roster] if position_in_roster < len(issued) else []
            if not isinstance(taken, list) or not taken:
                continue
            verb = str(taken[0])
            if verb == "PASS":
                continue
            if position_in_roster >= len(after_units):
                # The roster itself shrank between the two rows (it empties at day boundaries), which is
                # not something this unit's action can explain. Report it rather than dropping the step,
                # because dropping it hid 85 unit-steps a season from every verb on this screen.
                unattributable += 1
                continue
            _, now_at = after_units[position_in_roster]
            counts = verbs.setdefault(verb, {"attempted": 0, "local_change": 0})
            counts["attempted"] += 1
            before_state = _local_state(before_farm, before_bags, bag_index, was_at)
            after_bag_index = after_units[position_in_roster][0]
            after_state = _local_state(after_farm, after_bags, after_bag_index, now_at)
            if before_state != after_state:
                counts["local_change"] += 1
        totals_unattributable += unattributable
    return {"verbs": verbs, "refused_steps": sum(refused.values()),
            "refusal_reasons": dict(refused), "unattributable_units": totals_unattributable}


def seat_games_of(episode, ours_only):
    names = (episode.get("info") or {}).get("TeamNames") or []
    return [index for index, name in enumerate(names)
            if not ours_only or "OnlyFarms" in name]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--episode-list", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--ours-only", action="store_true",
                        help="score only the OnlyFarms seat; default scores every seat and reports per seat")
    args = parser.parse_args(argv)

    paths = [line.strip() for line in open(args.episode_list, encoding="utf-8") if line.strip()]
    totals = Counter()
    games = seats = refused_games = 0
    for path in paths:
        try:
            episode = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
        except Exception as error:
            refused_games += 1
            print("FAILED", path[-24:], type(error).__name__, str(error)[:120], flush=True)
            continue
        for seat in seat_games_of(episode, args.ours_only):
            scored = tally(episode, seat)
            seats += 1
            totals["refused_steps"] += scored["refused_steps"]
            totals["unattributable"] += scored["unattributable_units"]
            for reason, count in scored["refusal_reasons"].items():
                totals["refusal|" + reason] += count
            for verb, counts in scored["verbs"].items():
                totals["%s:attempted" % verb] += counts["attempted"]
                totals["%s:local_change" % verb] += counts["local_change"]
        games += 1
        if games % 10 == 0:
            print("  read", games, "games", flush=True)

    per_seat = max(1, seats)
    verbs = {}
    for verb in sorted({key.split(":")[0] for key in totals if ":" in key}):
        attempted = totals["%s:attempted" % verb] / per_seat
        changed = totals["%s:local_change" % verb] / per_seat
        verbs[verb] = {"attempted_per_seat_game": round(attempted, 1),
                       "local_change_per_seat_game": round(changed, 1),
                       "no_local_change_per_seat_game": round(attempted - changed, 1),
                       "no_local_change_share": round(1 - changed / attempted, 4) if attempted else None}
    document = {"kind": "verb-execution-screen",
                "captured_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                "source": "%s %s" % (pathlib.Path(__file__).name,
                                     " ".join(argv if argv is not None else sys.argv[1:])),
                "ours_only": args.ours_only, "games": games, "seat_games": seats,
                "games_refused": refused_games,
                "refused_steps_per_seat_game": round(totals["refused_steps"] / per_seat, 2),
                "unattributable_units_per_seat_game": round(totals["unattributable"] / per_seat, 2),
                "refusal_reasons_per_seat_game": {key.split("|", 1)[1]: round(value / per_seat, 2)
                                                 for key, value in sorted(totals.items())
                                                 if key.startswith("refusal|")},
                "unit_actions_attempted_per_seat_game": round(
                    sum(value["attempted_per_seat_game"] for value in verbs.values()), 1),
                "no_local_change_per_seat_game": round(
                    sum(value["no_local_change_per_seat_game"] for value in verbs.values()), 1),
                "reading_is_an_upper_bound_on_silent_rejection": True,
                "verbs": verbs}
    out = pathlib.Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(document, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")

    print("games", games, "seat_games", seats, "refused games", refused_games,
          "refused steps/seat", document["refused_steps_per_seat_game"],
          "unattributable units/seat", document["unattributable_units_per_seat_game"])
    print("why those steps were refused:", json.dumps(document["refusal_reasons_per_seat_game"]))
    print("all verbs together: %.1f unit actions per seat-game, %.1f with no local change (%.3f%%)"
          % (document["unit_actions_attempted_per_seat_game"], document["no_local_change_per_seat_game"],
             100.0 * document["no_local_change_per_seat_game"]
             / document["unit_actions_attempted_per_seat_game"]))
    print("%-20s %10s %12s %10s" % ("verb", "attempted", "no change", "share"))
    for verb, row in sorted(verbs.items(), key=lambda kv: -kv[1]["attempted_per_seat_game"]):
        print("%-20s %10.1f %12.1f %9.1f%%" % (verb, row["attempted_per_seat_game"],
                                               row["no_local_change_per_seat_game"],
                                               100.0 * (row["no_local_change_share"] or 0.0)))
    print("wrote", out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
