from src.agent.constants import CROPS, ANIMALS


def _is_plant(tile):
    return isinstance(tile, dict) and tile.get("kind") == "PLANT"


def _is_mature(tile, day):
    """Only harvest when it actually pays off.

    - Non-ongoing (WHEAT/CARROT/MELON): wait until the yield window has closed
      (day - planted_day >= max_yield_day). At that point yield_units is at its
      peak (4 for unfertilized wheat, 3 for carrot). Reaching max_yield requires
      fertilizer, which L1 does not apply, so gating on max_yield would never fire.
    - Ongoing (TOMATO/STRAWBERRY): harvest on each production event.
    """
    crop = tile.get("crop")
    spec = CROPS.get(crop)
    if spec is None:
        return tile.get("yield_units", 0) > 0
    if spec.get("ongoing"):
        return tile.get("yield_units", 0) > 0
    planted = tile.get("planted_day", 0)
    age = day - planted
    return tile.get("yield_units", 0) > 0 and age >= spec["max_yield_day"]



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
    # Deliver an owned animal into an empty coop FIRST (one-time placement).
    # Without this the goose stays stranded in the backpack -- _nearest_task
    # otherwise always routes the unit back to crops, so PLACE never fires and
    # the loop never completes. Placement is one-shot, so it does not starve
    # the crop economy long-term.
    if plan.get("enable_animals"):
        species = plan.get("animal_species", "GOOSE")
        if state.animals_in_backpack(species) > 0:
            for (sx, sy, stt) in state.animal_structures():
                if stt.get("animal") is None:
                    return (sx, sy)
    unwatered, mature, free = [], [], []
    for y in range(len(state.farm.get("tiles", []))):
        for x in range(len(state.farm["tiles"][y])):
            tile = state.farm["tiles"][y][x]
            if _is_plant(tile):
                if not tile.get("watered_today", False):
                    unwatered.append((x, y))
                elif _is_mature(tile, state.day):
                    mature.append((x, y))
            elif tile is None and state.is_unlocked(x, y) and not state.is_shed_access(x, y):
                free.append((x, y))
    for bucket in (unwatered, mature, free):
        candidate = _nearest(pos, bucket)
        if candidate is not None:
            return candidate
    atask = _nearest_animal_task(pos, state, plan)
    if atask is not None:
        return atask
    return None


def _unit_action(pos, state, plan):
    x, y = pos
    tile = state.tile(x, y)
    # 1) Harvest mature crop in place (crop priority)
    if _is_plant(tile) and _is_mature(tile, state.day):
        return ["HARVEST"]
    # 2) Water unwatered crop in place
    if _is_plant(tile) and not tile.get("watered_today", False):
        return ["WATER"]
    # 3) Free unlocked tile: build coop (animals) BEFORE planting -- never on a
    #    shed-access tile (would block the shed).
    if tile is None and state.is_unlocked(x, y) and not state.is_shed_access(x, y):
        if plan.get("enable_animals") and not state.animal_structures():
            struct = ANIMALS.get(plan.get("animal_species", "GOOSE"), "COOP")
            return ["BUILD_" + struct]          # BUILD_COOP / BUILD_PASTURE
        crop = _crop_to_plant(state, plan)
        if crop is not None and state.hour <= 22:
            return ["PLANT", crop]
    # 4) Animal in-place (LOWER priority than crops; protects 3500 baseline)
    a = _animal_in_place(pos, state, plan)
    if a is not None:
        return a
    # 5) Move toward nearest task (crops first, animals as fallback)
    target = _nearest_task(pos, state, plan)
    if target is not None:
        return _step_toward(pos, target)
    return ["PASS"]




def build_turn_actions(state, plan):
    return [_unit_action(pos, state, plan) for pos in state.unit_positions()]

def _animal_in_place(pos, state, plan):
    if not plan.get("enable_animals"):
        return None
    species = plan.get("animal_species", "GOOSE")
    x, y = pos
    # 0) On a shed-access tile: pull what the animal loop needs into the backpack.
    #    BUY_ANIMAL deposits the animal in private['shed']; FEED wants WHEAT from
    #    the backpack -- both must be PICKUP'd here before PLACE/FEED can fire.
    if state.is_shed_access(x, y):
        inv = state.farmer_inventory()
        if inv.get(species, 0) == 0 and state.shed().get(species, 0) > 0:
            return ["PICKUP", species, 1]
        if inv.get("WHEAT", 0) == 0 and state.shed().get("WHEAT", 0) > 0:
            return ["PICKUP", "WHEAT", 1]
        return None
    # 1) On an animal structure tile: place / tend.
    t = state.tile(x, y)
    if not (isinstance(t, dict) and t.get("kind") in ("COOP", "PASTURE")):
        return None
    # empty structure + animal in backpack -> PLACE
    if t.get("animal") is None:
        if state.animals_in_backpack(species) > 0:
            return ["PLACE", species]
        return None
    # occupied: harvest product, feed, care, collect fertilizer (priority order)
    if t.get("yield_units", 0) > 0:
        return ["HARVEST"]
    if not t.get("fed_today", False):
        if state.farmer_inventory().get("WHEAT", 0) > 0:
            return ["FEED"]
        return None  # no WHEAT in backpack -> movement layer routes to shed
    if not t.get("cared_today", False):
        return ["CARE"]
    if t.get("fertilizer_available", False):
        return ["COLLECT_FERTILIZER"]
    return None


def _nearest_animal_task(pos, state, plan):
    """Route the unit to build / place / tend the animal structure.

    Returns a target tile, or None if there is nothing animal-related to do this
    turn. Crop tasks always outrank this (see _nearest_task), so the 3500
    baseline is protected.
    """
    if not plan.get("enable_animals"):
        return None
    species = plan.get("animal_species", "GOOSE")
    structs = state.animal_structures()
    if not structs:
        # No coop yet -> go build on a free unlocked tile that is NOT a
        # shed-access tile (preserve shed access).
        if state.day >= 1:
            for y in range(len(state.farm.get("tiles", []))):
                for x in range(len(state.farm["tiles"][y])):
                    tile = state.farm["tiles"][y][x]
                    if (tile is None and state.is_unlocked(x, y)
                            and not state.is_shed_access(x, y)):
                        return (x, y)
        return None
    sx, sy, st = structs[0]  # single-species (goose) design for E3 step 3
    # need to place the animal?
    if st.get("animal") is None:
        if state.animals_in_backpack(species) > 0:
            return (sx, sy)
        if state.shed().get(species, 0) > 0:
            return _nearest(pos, state.shed_access_tiles())
        return None
    # occupied: tend it
    if st.get("yield_units", 0) > 0:
        return (sx, sy)
    if not st.get("fed_today", False):
        if state.farmer_inventory().get("WHEAT", 0) > 0:
            return (sx, sy)
        if state.shed().get("WHEAT", 0) > 0:
            return _nearest(pos, state.shed_access_tiles())
        return None
    if not st.get("cared_today", False):
        return (sx, sy)
    if st.get("fertilizer_available", False):
        return (sx, sy)
    return None
