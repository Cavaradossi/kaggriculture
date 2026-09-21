"""Worker candidate enumeration for the learned executor (CARD-BC-PPO-TAPE-EQUIVALENT-EXECUTOR).

The pinned engine applies every worker verb to the tile the worker STANDS ON - work verbs
carry no target argument - so the whole legal move set of one worker is computable from the
observation alone: position, the tile there, that worker's inventory, seeds, shed contents
and shed adjacency. This module mirrors those engine predicates (kaggle_environments 1.32.7
_apply_unit_action) over literal copies of the pinned tables. An action this module calls
legal and the engine treats as a silent no-op wastes one step but is never illegal; the
teacher-coverage test in the trainer is what pins this copy against the real engine, so a
wrong predicate shows up as a missed label, not as a crash.

Pure Python standard library only: the same file text is imported by the offline trainer and
compiled verbatim into the deployed package.
"""

from __future__ import annotations

MOVE_DELTAS = {"NORTH": (0, -1), "SOUTH": (0, 1), "EAST": (1, 0), "WEST": (-1, 0)}

# Pinned from kaggle_environments 1.32.7 (CROPS / ANIMALS). Only decision-relevant fields.
CROPS = {
    "WHEAT": {"first_yield_day": 2, "max_yield_day": 4, "ongoing": False},
    "CARROT": {"first_yield_day": 2, "max_yield_day": 3, "ongoing": False},
    "TOMATO": {"first_yield_day": 8, "max_yield_day": 8, "ongoing": True},
    "STRAWBERRY": {"first_yield_day": 10, "max_yield_day": 10, "ongoing": True},
    "MELON": {"first_yield_day": 10, "max_yield_day": 12, "ongoing": False},
}
ANIMALS = {
    "GOOSE": {"structure": "COOP", "product": "EGG"},
    "COW": {"structure": "PASTURE", "product": "MILK"},
    "SHEEP": {"structure": "PASTURE", "product": "WOOL"},
}
ANIMAL_NAMES = tuple(ANIMALS)

BOARD_SIZE = 10
SHED_ACCESS = ((4, 4), (5, 4), (4, 5), (5, 5))


class WorkerState:
    """Everything about one worker that the engine's predicates read, from the observation."""

    def __init__(self, position, tile, inventory, seeds, shed, day):
        self.x, self.y = int(position[0]), int(position[1])
        self.tile = tile                      # dict | None | "LOCKED"
        self.inventory = inventory or {}
        self.seeds = seeds or {}
        self.shed = shed or {}
        self.day = int(day)

    @property
    def beside_shed(self):
        return (self.x, self.y) in SHED_ACCESS

    @property
    def has_animal(self):
        return isinstance(self.tile, dict) and "animal" in self.tile

    @property
    def tile_kind(self):
        return self.tile.get("kind") if isinstance(self.tile, dict) else self.tile


def _held(state, item):
    return int(state.inventory.get(item, 0))


def worker_candidates(state):
    """Deterministic ordered list of (candidate_key, action_list) legal at this position.

    candidate_key is a stable string for the policy head; action_list is what the engine
    receives. PASS is always present, so the list is never empty.
    """
    candidates = []
    for name, (dx, dy) in MOVE_DELTAS.items():
        if 0 <= state.x + dx < BOARD_SIZE and 0 <= state.y + dy < BOARD_SIZE:
            candidates.append((name, [name]))
    candidates.append(("PASS", ["PASS"]))

    tile = state.tile
    kind = state.tile_kind
    owned_tile = isinstance(tile, dict)          # LOCKED and None handled below

    if owned_tile and kind == "PLANT" and not tile.get("watered_today"):
        candidates.append(("WATER", ["WATER"]))
    if owned_tile and int(tile.get("yield_units", 0)) > 0:
        candidates.append(("HARVEST", ["HARVEST"]))
    if owned_tile and kind == "PLANT" and _held(state, "FERTILIZER") > 0:
        candidates.append(("FERTILIZE", ["FERTILIZE"]))
    if owned_tile and not state.has_animal:
        candidates.append(("DIG", ["DIG"]))
    if kind is None and tile is None:            # owned empty ground
        candidates.append(("BUILD_COOP", ["BUILD_COOP"]))
        candidates.append(("BUILD_PASTURE", ["BUILD_PASTURE"]))
    if state.has_animal:
        if not tile.get("fed_today") and _held(state, "WHEAT") > 0:
            candidates.append(("FEED", ["FEED"]))
        if not tile.get("cared_today"):
            candidates.append(("CARE", ["CARE"]))
        if tile.get("fertilizer_available"):
            candidates.append(("COLLECT_FERTILIZER", ["COLLECT_FERTILIZER"]))

    if tile is None:
        for crop in CROPS:
            if int(state.seeds.get(crop, 0)) > 0:
                candidates.append(("PLANT_" + crop, ["PLANT", crop]))

    if state.beside_shed:
        for item in sorted(state.shed):
            if int(state.shed[item]) > 0:
                # animals live in the shed too (PLACE parks them there before penning)
                candidates.append(("PICKUP_" + item, ["PICKUP", item, int(state.shed[item])]))
        if any(_held(state, item) > 0 for item in state.inventory):
            candidates.append(("DROP", ["DROP"]))
        for item in sorted(state.inventory):
            if _held(state, item) > 0 and item not in ANIMAL_NAMES:
                candidates.append(("PLACE_" + item, ["PLACE", item, _held(state, item)]))

    if state.has_animal is False and isinstance(tile, dict) and kind in ("COOP", "PASTURE"):
        for animal, spec in ANIMALS.items():
            if spec["structure"] == kind and _held(state, animal) > 0 and "animal" not in tile:
                candidates.append(("PLACE_" + animal, ["PLACE", animal]))
    return candidates


def candidate_key_for_action(action):
    """The candidate key a teacher action should appear under (labels for the BC phase)."""
    if not action:
        return "PASS"
    verb = action[0]
    if verb in ("PLANT", "PICKUP", "PLACE") and len(action) >= 2:
        return "%s_%s" % (verb, action[1])
    return verb
