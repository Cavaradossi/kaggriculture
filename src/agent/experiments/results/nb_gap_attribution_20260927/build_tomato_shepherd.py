"""Build the tomato shepherd arm: our own field-verb rule wrapped around the shipped composite.

Gate G1 of CARD-NB-GAP-ATTRIBUTION-20260927. The measurements that justify it:

* the gap between our in-slot bytes and nb1-shepherds-ledger closes exactly on revenue plus spending,
  and one commodity carries it - tomato, 3,641 coins a season, while we sell none;
* both packages commit the same ten BUY_SEED TOMATO orders; nb1 ends with ten live tomato plants and
  we end with none, so we pay for seed and never put it in the ground;
* land is not the obstacle (we finish with 73 empty owned tiles, all four quadrants unlocked) and
  neither is labour: idle hand capacity is the same in both packages, about 0.57 idle workers per step
  plus 63 steps where the farmer itself is idle.

So the rule spends only capacity the shipped plan leaves unused. It never overrides a non-PASS action,
which keeps the reading interpretable: any gain is work nobody was doing.

Priorities for an idle unit, in order: put down tomato it is holding (PLACE, which needs shed
adjacency), harvest a ripe plant it stands on, water a plant that has not had its daily water, plant
seed it owns on the empty tile under it, otherwise walk one step toward the most urgent job. A plant
misses two day refreshes without water and becomes a weed, so a plant already one day short is the
first destination.

Run: python src/agent/experiments/results/nb_gap_attribution_20260927/build_tomato_shepherd.py
"""
from __future__ import annotations

import base64
import zlib
from pathlib import Path

SHIPPED = Path("D:/project/kaggriculture/.research/slot_matrix_20260927/"
               "in-slot-melon-takeover__d84bb60b0547.py")
OUT = Path(__file__).with_name("arms") / "tomato_shepherd.py"

SHEPHERD = '''

# --------------------------------------------------------------------------------------
# Tomato shepherd, written for CARD-NB-GAP-ATTRIBUTION-20260927. Only spare capacity is used.
# --------------------------------------------------------------------------------------

_SHEPHERD_PLANT_CAP = 8
_SHED_NEIGHBOURS = ((4, 5), (6, 5), (5, 4), (5, 6))
_BASE_AGENT = agent


def _shepherd_plants(farm):
    return {(x, y): tile for y, row in enumerate(farm["tiles"]) for x, tile in enumerate(row)
            if isinstance(tile, dict) and tile.get("kind") == "PLANT" and tile.get("crop") == "TOMATO"}


def _shepherd_step_targets(plants, farm, seeds):
    """Jobs an idle unit can walk toward, most urgent first.

    Only real tomato work counts. An early version listed empty tiles even when the package held no
    seeds, so from step zero the shepherd sent the farmer walking toward a tile it could not plant on,
    the shipped tape lost its own schedule, and the arm gave up 101,796 coins a season.
    """
    if seeds <= 0 and not plants:
        return []
    urgent = [pos for pos, tile in plants.items()
              if not tile.get("watered_today") and tile.get("consecutive_unwatered", 0) >= 1]
    thirsty = [pos for pos, tile in plants.items() if not tile.get("watered_today")]
    ripe = [pos for pos, tile in plants.items() if tile.get("yield_units", 0) > 0]
    empty = []
    if seeds > 0 and len(plants) < _SHEPHERD_PLANT_CAP:
        empty = [(x, y) for y, row in enumerate(farm["tiles"]) for x, tile in enumerate(row)
                 if tile is None]
        near_shed = [spot for spot in empty
                     if any(abs(spot[0] - sx) + abs(spot[1] - sy) == 1 for sx, sy in _SHED_NEIGHBOURS)]
        empty = near_shed + [spot for spot in empty if spot not in near_shed]
    return [("WATER", pos) for pos in urgent] + [("HARVEST", pos) for pos in ripe] + \\
           [("WATER", pos) for pos in thirsty] + [("PLANT", pos) for pos in empty[:4]]


def _shepherd_step_toward(pos, target):
    x, y = pos
    tx, ty = target
    if tx != x:
        return ["EAST" if tx > x else "WEST"]
    if ty != y:
        return ["SOUTH" if ty > y else "NORTH"]
    return None


def _shepherd_observation(observation):
    if not isinstance(observation, dict):
        return None
    seat = observation.get("player")
    farms = observation.get("farms")
    private = observation.get("private")
    if seat is None or not farms or seat >= len(farms) or not private:
        return None
    farm = farms[seat]
    if not isinstance(farm, dict) or "tiles" not in farm:
        return None
    return seat, farm, private


def _shepherded(observation, base):
    viewed = _shepherd_observation(observation)
    if viewed is None or not isinstance(base, dict):
        return base
    seat, farm, private = viewed
    step = observation.get("step") or 0
    day = step // 24
    seeds = int((private.get("seeds") or {}).get("TOMATO", 0))
    shed = int((private.get("shed") or {}).get("TOMATO", 0))
    held = private.get("inventories") or []
    plants = _shepherd_plants(farm)
    targets = _shepherd_step_targets(plants, farm, seeds)
    units = [list(farm.get("farmer") or [])] + [list(pos) for pos in (farm.get("hands") or [])]
    actions = dict(base)
    farmer_action = actions.get("farmer") or ["PASS"]
    hand_actions = [list(entry) if isinstance(entry, list) else ["PASS"]
                    for entry in (actions.get("hands") or [])]
    used = set()

    for index, position in enumerate(units):
        if len(position) != 2 or any(value != int(value) for value in position):
            continue
        pos = (int(position[0]), int(position[1]))
        idle = (farmer_action[0] == "PASS") if index == 0 else (
            index - 1 < len(hand_actions) and hand_actions[index - 1][0] == "PASS")
        inventory = held[index] if index < len(held) else {}
        tomato_held = int(inventory.get("TOMATO", 0))
        if not idle:
            continue
        if tomato_held and pos in _SHED_NEIGHBOURS:
            command = ["PLACE", "TOMATO", tomato_held]
        elif pos in plants and plants[pos].get("yield_units", 0) > 0:
            command = ["HARVEST"]
        elif pos in plants and not plants[pos].get("watered_today"):
            command = ["WATER"]
        elif seeds > 0 and len(plants) < _SHEPHERD_PLANT_CAP and farm["tiles"][pos[1]][pos[0]] is None:
            command = ["PLANT", "TOMATO"]
        else:
            command = None
            for kind, target in targets:
                if target in used:
                    continue
                step_toward = _shepherd_step_toward(pos, target)
                if step_toward is None:
                    continue
                command = step_toward
                used.add(target)
                break
            if command is None:
                continue
        if index == 0:
            farmer_action = command
        else:
            while len(hand_actions) < index:
                hand_actions.append(["PASS"])
            hand_actions[index - 1] = command
        actions["farmer"] = farmer_action
        actions["hands"] = hand_actions

    market = list(actions.get("market") or [])
    if shed and len(market) < 10 and day >= 20:
        market.append(["SELL", "TOMATO", min(shed, 4)])
        actions["market"] = market
    return actions


def agent(observation, configuration=None):
    """One call to the shipped plan per step, then the shepherd spends only what it left idle.

    The shipped composite reads a tape with a step counter of its own, so calling it twice in one step
    advances that schedule by two and destroys the plan. An early version did exactly that on its
    error paths and the arm lost 101,796 coins a season, which is the size of a package that never
    plays at all rather than one that plays badly.
    """
    base = _BASE_AGENT(observation, configuration)
    if not isinstance(base, dict):
        return base
    try:
        return _shepherded(observation, base)
    except Exception:
        return base
'''


def main():
    source = SHIPPED.read_text(encoding="utf-8")
    assert "def agent(" in source, "the shipped payload must expose agent"
    arm = source + SHEPHERD
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(arm, encoding="utf-8")
    import hashlib
    print("wrote %s (%d bytes, sha256 %s)"
          % (OUT.name, OUT.stat().st_size, hashlib.sha256(arm.encode("utf-8")).hexdigest()[:12]))
    print("embedded shipped source verbatim: %s" % (arm.startswith(source)))


if __name__ == "__main__":
    main()
