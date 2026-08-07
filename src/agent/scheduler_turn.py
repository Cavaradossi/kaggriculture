from src.agent.constants import CROPS


def _is_plant(tile):
    return isinstance(tile, dict) and tile.get("kind") == "PLANT"


def _is_mature(tile):
    """Only harvest when it actually pays off.

    - Non-ongoing (WHEAT/CARROT/MELON): wait until full yield (max_yield).
      Harvesting early discards the remaining yield_units and ends the plant.
    - Ongoing (TOMATO/STRAWBERRY): harvest on each production event.
    """
    crop = tile.get("crop")
    spec = CROPS.get(crop)
    if spec is None:
        return tile.get("yield_units", 0) > 0
    if spec.get("ongoing"):
        return tile.get("yield_units", 0) > 0
    return tile.get("yield_units", 0) >= spec["max_yield"]


def _crop_to_plant(state, plan):
    seeds = state.seeds()
    caps = plan["plant_caps"]
    if state.crop_count("WHEAT") < caps.get("WHEAT", 0) and seeds.get("WHEAT", 0) > 0:
        return "WHEAT"
    if state.crop_count("CARROT") < caps.get("CARROT", 0) and seeds.get("CARROT", 0) > 0:
        return "CARROT"
    return None


def _nearest(pos, candidates):
    if not candidates:
        return None
    return min(candidates, key=lambda c: abs(c[0] - pos[0]) + abs(c[1] - pos[1]))


def _step_toward(pos, target):
    x, y = pos
    tx, ty = target
    dx, dy = tx - x, ty - y
    if abs(dx) >= abs(dy) and dx != 0:
        return ["EAST"] if dx > 0 else ["WEST"]
    if dy != 0:
        return ["SOUTH"] if dy > 0 else ["NORTH"]
    if dx != 0:
        return ["EAST"] if dx > 0 else ["WEST"]
    return ["PASS"]


def _nearest_task(pos, state, plan):
    unwatered, mature, free = [], [], []
    for y in range(len(state.farm.get("tiles", []))):
        for x in range(len(state.farm["tiles"][y])):
            tile = state.farm["tiles"][y][x]
            if _is_plant(tile):
                if not tile.get("watered_today", False):
                    unwatered.append((x, y))
                elif _is_mature(tile):
                    mature.append((x, y))
            elif tile is None and state.in_nw(x, y):
                free.append((x, y))
    for bucket in (unwatered, mature, free):
        candidate = _nearest(pos, bucket)
        if candidate is not None:
            return candidate
    return None


def _unit_action(pos, state, plan):
    x, y = pos
    tile = state.tile(x, y)
    # 1) Harvest in place ONLY when the crop is mature (Bug C fix)
    if _is_plant(tile) and _is_mature(tile):
        return ["HARVEST"]
    # 2) Water an unwatered planted tile in place
    if _is_plant(tile) and not tile.get("watered_today", False):
        return ["WATER"]
    # 3) Plant in place if the tile is free and planting is allowed
    if tile is None and state.in_nw(x, y):
        crop = _crop_to_plant(state, plan)
        if crop is not None and state.hour <= 22:
            return ["PLANT", crop]
    # 4) Move toward the nearest task
    target = _nearest_task(pos, state, plan)
    if target is not None:
        return _step_toward(pos, target)
    return ["PASS"]


def build(state, plan):
    return [_unit_action(pos, state, plan) for pos in state.unit_positions()]
