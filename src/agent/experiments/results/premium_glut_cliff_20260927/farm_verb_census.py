"""What does the opponent's season DO that ours does not?

The coin ledger says our deficit against the same tape shape is a wheat-unit term of about +4,700 a
season plus an occasional tomato line we never plant, not a price term. A board snapshot cannot see
that, because annual crops are replanted all season, so this counts the verbs each seat issued over
the whole recorded season: plants put in by crop, seed bought, harvests performed, workers hired,
land bought, units sold and bought per item.

Read-only over recorded episodes; nothing here is an online input. Usage:
  python farm_verb_census.py EPISODE.json [...]
"""
from __future__ import annotations

import collections
import json
import pathlib
import statistics
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))

from tools.replay_io import load_episode  # noqa: E402
from tools.operator_identity import is_our_team_name  # noqa: E402

CROPS = ("WHEAT", "CARROT", "TOMATO", "STRAWBERRY", "MELON")
ANIMALS = ("COW", "SHEEP", "GOOSE")


def count_verbs(steps, seat):
    tally = collections.Counter()
    units = collections.Counter()
    for row in range(1, len(steps)):
        entry = steps[row][seat]
        action = entry.get("action") if isinstance(entry, dict) else None
        if not isinstance(action, dict):
            continue
        verbs = [action.get("farmer")] + list(action.get("hands") or [])
        for verb in verbs:
            if not isinstance(verb, list) or not verb:
                continue
            name = str(verb[0])
            tally[name] += 1
            if name == "PLANT" and len(verb) > 1:
                tally["PLANT_" + str(verb[1])] += 1
        market = action.get("market") or []
        orders = [market] if market and all(isinstance(x, str) for x in market) else market
        for order in orders:
            if not isinstance(order, list) or not order:
                continue
            name = str(order[0])
            tally["ORDER_" + name] += 1
            if name in ("BUY_SEED", "BUY_ANIMAL") and len(order) > 2:
                quantity = order[2] if isinstance(order[2], (int, float)) else 1
                units[str(order[1])] += int(quantity)
            elif name == "SELL" and len(order) > 2:
                quantity = order[2] if isinstance(order[2], (int, float)) else 1
                units["sold_" + str(order[1])] += int(quantity)
    return tally, units


def main(paths):
    per_seat_rows = []
    for argument in paths:
        path = pathlib.Path(argument)
        replay_dict = load_episode(path)
        steps = replay_dict["steps"]
        names = (replay_dict.get("info") or {}).get("TeamNames") or ["seat0", "seat1"]
        if len(set(names)) < 2:
            continue
        for seat in (0, 1):
            tally, units = count_verbs(steps, seat)
            row = dict(tally)
            row.update({"units_" + key: value for key, value in units.items()})
            row.update({"episode": path.name,
                        "seed": (replay_dict.get("info") or {}).get("seed"),
                        "team": names[seat], "ours": bool(is_our_team_name(names[seat])),
                        "money": float(replay_dict["rewards"][seat])})
            per_seat_rows.append(row)
    print(json.dumps(per_seat_rows))


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
