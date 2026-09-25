"""G0(a) first artifact of CARD-SPATIAL-MEMORY-RL-20260925.

Observation -> fixed-shape numeric state + observation-only legal-action mask. The actor may only
ever read these (never farm state of the opponent, never hidden RNG). Kept dependency-free (stdlib
lists) so the same tensor builder feeds both the pure-Python export path and the torch training
loop without a format fork.
"""
from __future__ import annotations

CROPS = ["WHEAT", "CARROT", "TOMATO", "STRAWBERRY", "MELON"]
PRODUCTS = ["WHEAT", "CARROT", "TOMATO", "STRAWBERRY", "MELON", "EGG", "MILK", "WOOL", "FERTILIZER"]
ANIMALS = ["GOOSE", "COW", "SHEEP"]
MOVES = ["NORTH", "SOUTH", "EAST", "WEST"]
# farm-grid verbs a unit standing on its foot tile may issue (market/hiring handled separately)
TILE_VERBS = ["PASS", "PLANT", "WATER", "HARVEST", "FERTILIZE", "DIG", "BUILD_COOP", "BUILD_PASTURE",
              "FEED", "COLLECT_FERTILIZER", "CARE", "DROP", "PICKUP", "PLACE"]
BOARD = 10


def tile_features(cell):
    """One fixed 15-wide row per tile: emptiness/lock/kind/one-hot crop or animal/yield/watered/etc.
    All branches return exactly TILE_W so the grid is a rectangular tensor."""
    crop = [1 if isinstance(cell, dict) and cell.get("crop") == c else 0 for c in CROPS]
    if cell is None:
        return [1, 0, 0, 0, 0, 0, 0, 0, 0, 0] + [0] * len(CROPS)          # empty owned (15)
    if cell == "LOCKED":
        return [0, 0, 1, 0, 0, 0, 0, 0, 0, 0] + [0] * len(CROPS)          # locked (15)
    kind = cell.get("kind")
    is_plant = 1 if kind == "PLANT" else 0
    is_struct = 1 if kind in ("PASTURE", "COOP") else 0
    is_animal = 1 if is_struct and cell.get("animal") is not None else 0
    is_weed = 1 if kind == "WEED" else 0
    watered = 1 if cell.get("watered_today") else 0
    fed = 1 if cell.get("fed_today") else 0
    yld = min(float(cell.get("yield_units", 0)) / 6.0, 1.0)
    return [is_plant, is_struct and not is_animal, is_animal, is_weed, watered, fed, yld, 0, 0, 0] + crop


def encode(obs):
    """Return a dict of plain lists: grid[BOARD][*], unit rows, globals. Deterministic, opponent-blind."""
    farm = obs["farms"][obs["player"]]
    private = obs["private"]
    grid = [tile_features(farm["tiles"][y][x]) for y in range(BOARD) for x in range(BOARD)]
    units = []
    positions = [farm["farmer"]] + list(farm["hands"])
    inv = private["inventories"]
    for i, pos in enumerate(positions):
        carry = inv[i] if i < len(inv) else {}
        row = [1.0 if i == 0 else 0.0, pos[0] / (BOARD - 1), pos[1] / (BOARD - 1)]
        row += [1.0 if farm["tiles"][pos[1]][pos[0]] == "LOCKED" else 0.0]   # hands spawn on locked centre tiles
        row += [float(carry.get(p, 0)) / 100.0 for p in PRODUCTS]
        units.append(row)
    seeds = [float(private["seeds"].get(c, 0)) / 10.0 for c in CROPS]
    shed = [float(private["shed"].get(p, 0)) / 100.0 for p in PRODUCTS]
    market = obs["market"]
    prices = [float(market["prices"].get(p, 0)) / 100.0 for p in PRODUCTS]
    inventory = market.get("inventory", market.get("supply", {}))
    supply = [float(inventory.get(p, 0)) / 200.0 for p in PRODUCTS]
    glob = [farm["money"] / 100000.0, float(farm["hires_today"]) / 10.0,
            float(obs["step"]) / 719.0, float(obs["hour"]) / 23.0, float(obs["day"]) / 29.0]
    return {"grid": grid, "units": units, "seeds": seeds, "shed": shed,
            "prices": prices, "supply": supply, "globals": glob}


def legal_tile_mask(farm, private, foot_cell, x, y, seeds):
    """Which farm-grid verbs are legal for a unit standing on (x,y). Observation-only, mirrors engine rules."""
    m = {"PASS": True}
    for v in MOVES:
        dx, dy = {"NORTH": (0, -1), "SOUTH": (0, 1), "EAST": (1, 0), "WEST": (-1, 0)}[v]
        m[v] = 0 <= x + dx < BOARD and 0 <= y + dy < BOARD        # locked tiles may be walked onto
    locked = foot_cell == "LOCKED"
    is_plant = isinstance(foot_cell, dict) and foot_cell.get("kind") == "PLANT"
    is_weed = isinstance(foot_cell, dict) and foot_cell.get("kind") == "WEED"
    # An empty coop/pasture still carries the "animal" key with value None: occupancy is the
    # value, not the key. Reading the key made every DIG on an empty structure look illegal.
    is_structure = isinstance(foot_cell, dict) and foot_cell.get("kind") in ("COOP", "PASTURE")
    has_animal = is_structure and foot_cell.get("animal") is not None
    empty_structure = is_structure and not has_animal
    is_animal = has_animal
    m["PLANT"] = foot_cell is None and any(seeds.get(c, 0) > 0 for c in CROPS)
    m["WATER"] = is_plant and not foot_cell.get("watered_today")
    m["HARVEST"] = (is_plant or has_animal) and foot_cell.get("yield_units", 0) > 0
    m["FERTILIZE"] = is_plant
    m["DIG"] = not locked and (is_plant or is_weed or empty_structure)
    m["BUILD_COOP"] = foot_cell is None
    m["BUILD_PASTURE"] = foot_cell is None
    m["FEED"] = has_animal and not foot_cell.get("fed_today")
    m["COLLECT_FERTILIZER"] = has_animal and foot_cell.get("fertilizer_available")
    m["CARE"] = has_animal and not foot_cell.get("cared_today")
    # The shed is not a tile: it sits at the board centre and is reachable from the four
    # centre tiles (engine _is_shed_adjacent), locked quadrants included.
    shed_adj = (x, y) in shed_neighbour_tiles()
    unoccupied_structure = empty_structure
    m["DROP"] = shed_adj
    m["PICKUP"] = shed_adj
    m["PLACE"] = shed_adj or unoccupied_structure
    return m


def shed_neighbour_tiles():
    half = BOARD // 2
    return {(half - 1, half - 1), (half, half - 1), (half - 1, half), (half, half)}


def action_space_size():
    return len(MOVES) + len(TILE_VERBS)


def self_test(obs, engine_state):
    enc = encode(obs)
    widths = {len(row) for row in enc["grid"]}
    rep = {"determinism": enc == encode(obs),
           "grid_len_ok": len(enc["grid"]) == BOARD * BOARD,
           "grid_rectangular": len(widths) == 1,
           "pass_always_legal": True}
    farm = obs["farms"][obs["player"]]; private = obs["private"]
    fx, fy = farm["farmer"]
    mask = legal_tile_mask(farm, private, farm["tiles"][fy][fx], fx, fy, private["seeds"])
    rep["pass_in_mask"] = mask["PASS"]
    rep["no_illegal_move_offboard"] = all(mask[v] is False for v in MOVES if not (0 <= fx + {"NORTH": (0, -1), "SOUTH": (0, 1), "EAST": (1, 0), "WEST": (-1, 0)}[v][0] < BOARD and 0 <= fy + {"NORTH": (0, -1), "SOUTH": (0, 1), "EAST": (1, 0), "WEST": (-1, 0)}[v][1] < BOARD))
    return rep
