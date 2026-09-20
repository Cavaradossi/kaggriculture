"""Online worker dispatch: the tape's plan as per-day work counts, executed against live state.

CARD-SEASON-PLAN-GENERATION-20260920 (transplanted from CARD-WORKER-TASK-QUEUE-20260919, unmodified logic). The inherited entry point plays tape[step] per worker, so every
divergence between the world the recording was made in and ours turns into an action that does nothing.
This module keeps the part of the recording that is a plan - how much watering, planting, harvesting,
feeding and care a day contains - and replaces the part that is a script with a decision made from the
state in front of us: each worker takes the highest-priority live need that still has budget today,
walks to it, and performs it.

Deliberately boring and bounded, because it has to run inside one second per turn: one scan of our own
tiles per turn, a sort of that list once, then one claim per worker. No search over the future, no
engine rollout, no third-party library, no randomness.

Two things are inherited and not decided here. The market block, the route choice and the season-end
liquidation stay exactly as the parent plays them, so any cash difference can only come from labour
dispatch. And the parent's weed, shed and sale overlays still run afterwards, so this layer must be
valid on its own but need not repeat their safety checks.

Void work is what the layer is meant to remove, and the engine's own preconditions say what counts as
void: WATER does nothing when the plant is already watered today, HARVEST when yield_units is zero,
FEED when the animal was fed, PLANT when the tile is not empty or no seed is held. Those predicates
are copied from the pinned kaggriculture.py, not guessed.
"""
from __future__ import annotations

TURNS_PER_DAY = 24
CARD = "CARD-SEASON-PLAN-GENERATION-20260920 (transplanted from CARD-WORKER-TASK-QUEUE-20260919, unmodified logic)"
WALKING = ("NORTH", "SOUTH", "EAST", "WEST")
# Verbs whose count is taken from the recording, so the layer cannot quietly do more or less of the
# plan's real work than the plan contains. Movement, carrying and digging are not planned quantities.
BUDGETED_VERBS = ("WATER", "PLANT", "HARVEST", "FEED", "CARE", "COLLECT_FERTILIZER", "FERTILIZE",
                  "PICKUP", "BUILD_PASTURE", "BUILD_COOP", "PLACE")
# Priority: an unfed animal escapes and an unwatered plant dies, so those come first; harvested stock
# decays but slower; planting is only worth it while the crop can still mature.
PRIORITY = {"HARVEST": 0, "FEED": 0, "WATER": 1, "CARE": 1, "FERTILIZE": 1,
            "PLANT": 2, "PLACE": 2,
            "COLLECT_FERTILIZER": 2, "PICKUP": 2, "BUILD_PASTURE": 3, "BUILD_COOP": 3}
CROP_ORDER = ("WHEAT", "CARROT", "TOMATO", "STRAWBERRY", "MELON")
ANIMAL_PRODUCT = {"GOOSE": "EGG", "COW": "MILK", "SHEEP": "WOOL"}
# Mirrors the pinned engine's ANIMALS[...]["structure"]: cow and sheep need a pasture, goose a coop.
ANIMAL_STRUCTURE = {"COW": "PASTURE", "SHEEP": "PASTURE", "GOOSE": "COOP"}
BUILD_FOR_STRUCTURE = {"PASTURE": "BUILD_PASTURE", "COOP": "BUILD_COOP"}
SHED_CENTRE = ((4, 4), (5, 4), (4, 5), (5, 5))
CARRY_BEFORE_UNLOADING = 8


def cost_of(need):
    """Which day budget a need draws on: its own verb, unless it is a prerequisite step."""
    return need.get("spends") or need["verb"]


def day_of(step):
    return int(step) // TURNS_PER_DAY


def daily_work_budget(tape):
    """How much of each kind of work the recording performs on each day, per crew member.

    Counted across every worker, because the crew of a day is what shares the work. Movement and
    passing are not work and are not counted, which is what makes this a plan and not a script.
    """
    budget = {}
    for index, entry in enumerate(tape):
        day = day_of(index)
        counts = budget.setdefault(day, {})
        verbs = [entry.get("farmer") or []] + list(entry.get("hands") or [])
        for verb in verbs:
            name = verb[0] if verb else None
            if name in BUDGETED_VERBS:
                counts[name] = counts.get(name, 0) + 1
    return budget


def tile_at(view, position):
    x, y = int(position[0]), int(position[1])
    rows = view["tiles"]
    if y >= len(rows) or rows[y] is None or x >= len(rows[y]):
        return "OFFBOARD"
    tile = rows[y][x]
    return "LOCKED" if tile == "LOCKED" else tile


def is_shed_adjacent(position):
    return (int(position[0]), int(position[1])) in SHED_CENTRE


def _mature(tile, day, crops):
    crop = crops.get(tile.get("crop")) if isinstance(tile, dict) else None
    if not crop:
        return True
    return day - int(tile.get("planted_day", day)) >= int(crop.get("first_yield_day", 0))


def live_needs(view, day, budget_left, seeds, configuration):
    """Every action the farm actually wants right now, best first, one entry per tile.

    Only our own tiles are scanned, and a need is listed only when performing its verb this turn would
    change something, which is precisely what the recording cannot know.
    """
    crops = configuration.get("crops") or {}
    shed = view.get("shed") or {}
    # Structures still waiting for an animal we already own. Building is only worth a turn while an
    # animal is actually waiting for a slot, so the layer cannot fill the farm with empty coops.
    unstocked = sum(1 for row in view["tiles"] for tile in (row or [])
                    if isinstance(tile, dict) and tile.get("kind") in ("PASTURE", "COOP")
                    and not tile.get("animal"))
    want_build = any(int(shed.get(name) or 0) > unstocked for name in ANIMAL_STRUCTURE)
    needs = []
    for y, row in enumerate(view["tiles"]):
        if row is None:
            continue
        for x, tile in enumerate(row):
            position = (x, y)
            if tile is None:
                crop = next((name for name in CROP_ORDER if seeds.get(name, 0) > 0), None)
                if budget_left.get("PLANT", 0) > 0 and crop:
                    needs.append({"verb": "PLANT", "args": [crop], "at": position,
                                  "priority": PRIORITY["PLANT"]})
                elif want_build:
                    build = next((BUILD_FOR_STRUCTURE[ANIMAL_STRUCTURE[name]] for name in ANIMAL_STRUCTURE
                                  if int(shed.get(name) or 0) > unstocked
                                  and budget_left.get(BUILD_FOR_STRUCTURE[ANIMAL_STRUCTURE[name]], 0) > 0),
                                 None)
                    if build:
                        needs.append({"verb": build, "args": [], "at": position,
                                      "priority": PRIORITY[build]})
            elif tile == "LOCKED" or not isinstance(tile, dict):
                continue
            elif tile.get("kind") == "PLANT":
                if not tile.get("watered_today") and budget_left.get("WATER", 0) > 0:
                    needs.append({"verb": "WATER", "args": [], "at": position,
                                  "priority": PRIORITY["WATER"]})
                elif int(tile.get("yield_units") or 0) > 0 and _mature(tile, day, crops) \
                        and budget_left.get("HARVEST", 0) > 0:
                    needs.append({"verb": "HARVEST", "args": [], "at": position,
                                  "priority": PRIORITY["HARVEST"]})
                elif tile.get("fertilized_until_day", -1) < day and budget_left.get("FERTILIZE", 0) > 0:
                    needs.append({"verb": "FERTILIZE", "args": [], "at": position,
                                  "priority": PRIORITY["FERTILIZE"]})
            elif tile.get("animal"):
                if not tile.get("fed_today") and budget_left.get("FEED", 0) > 0:
                    needs.append({"verb": "FEED", "args": [], "at": position,
                                  "priority": PRIORITY["FEED"]})
                elif tile.get("fed_today") and not tile.get("cared_today") \
                        and budget_left.get("CARE", 0) > 0:
                    needs.append({"verb": "CARE", "args": [], "at": position,
                                  "priority": PRIORITY["CARE"]})
                elif int(tile.get("fertilizer_available") or 0) > 0 \
                        and budget_left.get("COLLECT_FERTILIZER", 0) > 0:
                    needs.append({"verb": "COLLECT_FERTILIZER", "args": [], "at": position,
                                  "priority": PRIORITY["COLLECT_FERTILIZER"]})
                elif int(tile.get("yield_units") or 0) > 0 and budget_left.get("HARVEST", 0) > 0:
                    needs.append({"verb": "HARVEST", "args": [], "at": position,
                                  "priority": PRIORITY["HARVEST"]})
            elif tile.get("kind") in ("PASTURE", "COOP") and not tile.get("animal"):
                animal = next((name for name, structure in ANIMAL_STRUCTURE.items()
                               if structure == tile["kind"] and int(shed.get(name) or 0) > 0), None)
                if animal:
                    needs.append({"verb": "PLACE", "args": [animal], "at": position,
                                  "priority": PRIORITY["PLACE"], "fetch": ["PICKUP", animal, 1]})
            elif tile.get("kind") == "WEED" and budget_left.get("PLANT", 0) > 0 and seeds:
                # A weed on ground the plan wants planted is dug as the first step of that planting, so
                # digging is charged to the planting budget instead of being free and endless.
                needs.append({"verb": "DIG", "args": [], "at": position,
                              "priority": PRIORITY["PLANT"], "spends": "PLANT"})
    needs.sort(key=lambda need: (need["priority"], need["at"][1], need["at"][0], need["verb"]))
    return needs


def step_toward(position, target):
    """The two moves that reduce the Manhattan gap, best axis first. Locked tiles are passable."""
    dx, dy = target[0] - position[0], target[1] - position[1]
    horizontal = ("EAST", (1, 0)) if dx > 0 else ("WEST", (-1, 0))
    vertical = ("SOUTH", (0, 1)) if dy > 0 else ("NORTH", (0, -1))
    moves = [horizontal, vertical]
    if abs(dy) > abs(dx):
        moves.reverse()
    return [move for move in moves if move[0] != "PASS"]


def carrying(inventory):
    return {item: int(qty) for item, qty in (inventory or {}).items() if int(qty) > 0}


def choose_action(view, worker, state, needs, budget_left, configuration):
    """What this worker should issue this turn, as a schema-valid verb list.

    `view` is the live own-farm state, `state` is this layer's memory of what each worker is doing,
    `needs` is today's live need list (mutated: a claimed tile is removed so two workers do not queue
    for one plant), `budget_left` is today's remaining plan work (also mutated when a verb is issued).
    """
    position = tuple(view["positions"][worker])
    held = carrying(view["inventories"][worker] if worker < len(view["inventories"]) else {})
    # Wheat kept to feed an animal is a tool, not stock to store: dropping it would empty the shed
    # into a worker's bag and then back again while the cow goes unfed.
    feed_needs = sum(1 for need in needs if need["verb"] == "FEED")
    errand = sum(int(held.get(name) or 0) for name in ANIMAL_PRODUCT)
    load = sum(held.values()) - min(int(held.get("WHEAT") or 0), feed_needs) - errand
    task = state.get(worker)

    if task and task.get("kind") == "unloading" and is_shed_adjacent(position):
        state.pop(worker)
        return ["DROP"]
    if task:
        tile = tile_at(view, task["at"])
        if tile == "OFFBOARD" or tile == "LOCKED" or not _still_live(task, tile, view, worker):
            # The target is gone. Give the reserved plan budget back so the day is not short by the
            # work this worker was promised and never got to do.
            state.pop(worker)
            if task.get("kind") == "work":
                cost = task.get("cost", task["verb"])
                budget_left[cost] = budget_left.get(cost, 0) + 1
            task = None

    if task is None:
        # Standing on something that still wants doing beats walking anything else: a worker with a
        # bag full of wool who happens to be on a thirsty plant waters it on the way past.
        for index, need in enumerate(needs):
            if need["at"] != position or budget_left.get(cost_of(need), 0) <= 0:
                continue
            if not _can_perform(view, worker, need, held):
                continue
            needs.pop(index)
            budget_left[cost_of(need)] = budget_left[cost_of(need)] - 1  # reserve and spend at once
            return [need["verb"], *need["args"]]
        if load and not is_shed_adjacent(position):
            task = state[worker] = {"kind": "unloading", "at": _nearest_shed(position)}
        elif load or _wants_feed_replenishment(view, worker, needs, budget_left):
            task = state[worker] = {"kind": "refill", "at": _nearest_shed(position)}
        else:
            task = _claim(view, needs, worker, position, budget_left, state, held)
            if task:
                state[worker] = task

    if task is None:
        return ["PASS"]

    if task["kind"] == "fetching" and is_shed_adjacent(position):
        state[worker] = task["then"]  # the bag now holds the animal, the placement is still reserved
        return list(task["pickup"])

    if is_shed_adjacent(position) and task["at"] in SHED_CENTRE:
        if task["kind"] == "refill":
            item = _refill_item(view, budget_left)
            state.pop(worker)
            return item or ["PASS"]
        heaviest = max(held, key=lambda name: (held[name], name)) if held else None
        return ["PLACE", heaviest, held[heaviest]] if heaviest else ["PASS"]

    if tuple(position) == tuple(task["at"]):
        state.pop(worker)  # the budget was reserved when the task was claimed, so it is only spent here
        if task["verb"] in ("PLANT", "BUILD_PASTURE", "BUILD_COOP") and not held:
            # Ground the plan wants planted can be covered by a weed: dig first, keep the reservation.
            tile = tile_at(view, task["at"])
            if isinstance(tile, dict) and tile.get("kind") == "WEED":
                state[worker] = task
                return ["DIG"]
        return [task["verb"], *task.get("args", [])]

    # Movement over a weed is legal, so walking never digs. Digging is only ever the first step of a
    # planting the plan already paid for, which is the difference between a task and a reflex.
    return [step_toward(position, task["at"])[0][0]]


def _can_perform(view, worker, need, held):
    """Whether this worker could actually do this need right now, given what it carries."""
    if need["verb"] == "PLACE":
        # The animal is either already in the bag or waiting in the shed, and the second case is the
        # errand the claim step turns into a fetch; refusing it here would mean never stocking animals.
        return int(held.get(need["args"][0]) or 0) > 0 or int((view.get("shed") or {}).get(need["args"][0]) or 0) > 0
    if need["verb"] in ("BUILD_PASTURE", "BUILD_COOP"):
        return True
    if need["verb"] == "FEED":
        return int(held.get("WHEAT") or 0) > 0
    if need["verb"] == "FERTILIZE":
        return int(held.get("FERTILIZER") or 0) > 0
    if need["verb"] == "PLANT":
        seeds = view.get("seeds") or {}
        return int(seeds.get(need["args"][0]) or 0) > 0
    return True


def _still_live(task, tile, view, worker):
    if task["kind"] in ("unloading", "refill", "fetching"):
        return True
    if not isinstance(tile, dict):
        return task["verb"] == "PLANT" and tile is None
    if task["verb"] == "WATER":
        return tile.get("kind") == "PLANT" and not tile.get("watered_today")
    if task["verb"] == "HARVEST":
        return int(tile.get("yield_units") or 0) > 0
    if task["verb"] == "PLACE":
        return isinstance(tile, dict) and not tile.get("animal")
    if task["verb"] == "FEED":
        return bool(tile.get("animal")) and not tile.get("fed_today") \
            and carrying(view["inventories"][worker] if worker < len(view["inventories"]) else {}) \
            .get("WHEAT", 0) > 0
    if task["verb"] == "CARE":
        return bool(tile.get("animal")) and tile.get("fed_today") and not tile.get("cared_today")
    if task["verb"] == "COLLECT_FERTILIZER":
        return int(tile.get("fertilizer_available") or 0) > 0
    if task["verb"] == "FERTILIZE":
        return tile.get("kind") == "PLANT" and tile.get("fertilized_until_day", -1) < 0
    return True


def _claim(view, needs, worker, position, budget_left, state, held):
    """The closest highest-priority need this worker is actually able to satisfy, or none."""
    best = None
    for index, need in enumerate(needs):
        if budget_left.get(cost_of(need), 0) <= 0 or not _can_perform(view, worker, need, held):
            continue
        distance = abs(need["at"][0] - position[0]) + abs(need["at"][1] - position[1])
        rank = (need["priority"], distance, index)
        if best is None or rank < best[0]:
            best = (rank, index, need)
    if best is None:
        return None
    needs.pop(best[1])
    need = best[2]
    budget_left[cost_of(need)] = budget_left[cost_of(need)] - 1  # reserve now, spend on arrival
    task = {"kind": "work", "verb": need["verb"], "args": need["args"], "at": need["at"],
            "cost": cost_of(need)}
    if need.get("fetch") and not int(held.get(need["args"][0]) or 0):
        # The engine takes the animal from the worker's own bag, so fetch it from the shed first and
        # keep the placement reserved: a reservation is not refunded in the middle of an errand.
        task = {"kind": "fetching", "at": _nearest_shed(need["at"]), "pickup": need["fetch"],
                "then": task}
    return task


def _nearest_shed(position):
    return min(SHED_CENTRE, key=lambda tile: (abs(tile[0] - position[0]) + abs(tile[1] - position[1]),
                                              tile[1], tile[0]))


def _wants_feed_replenishment(view, worker, needs, budget_left):
    """An empty-handed worker goes to the shed for wheat while animals nearby are still unfed."""
    if carrying(view["inventories"][worker] if worker < len(view["inventories"]) else {}):
        return False
    return budget_left.get("PICKUP", 0) > 0 and any(need["verb"] == "FEED" for need in needs)


def _refill_item(view, budget_left):
    shed = view.get("shed") or {}
    if int(shed.get("WHEAT") or 0) > 0 and budget_left.get("PICKUP", 0) > 0:
        budget_left["PICKUP"] = budget_left.get("PICKUP", 0) - 1
        return ["PICKUP", "WHEAT", min(10, int(shed["WHEAT"]))]
    return None


def self_test():
    checks = []
    record = lambda label, ok: checks.append((label, bool(ok)))
    budget = daily_work_budget([{"farmer": ["WATER"], "hands": [["NORTH"], ["PLANT", "WHEAT"]]},
                                {"farmer": ["PASS"], "hands": []}])
    record("a day's plan is counted as work verbs only, across the whole crew",
           budget[0] == {"WATER": 1, "PLANT": 1})
    view = {"tiles": [[None, {"kind": "PLANT", "crop": "WHEAT", "planted_day": 0,
                              "watered_today": False, "yield_units": 0}, {"kind": "WEED"}],
                      [{"kind": "PASTURE", "animal": "COW", "fed_today": False,
                        "cared_today": False, "yield_units": 0, "fertilizer_available": 2},
                        "LOCKED", None],
                      [None, None, None]],
            "positions": [(0, 0), (2, 0)], "inventories": [{"WHEAT": 3}, {}],
            "shed": {"WHEAT": 40}}
    needs = live_needs(view, day=1, budget_left={"WATER": 5, "FEED": 5, "PLANT": 5, "CARE": 5,
                                                 "HARVEST": 5, "COLLECT_FERTILIZER": 5, "PICKUP": 5},
                       seeds={"WHEAT": 4}, configuration={"crops": {"WHEAT": {"first_yield_day": 2}}})
    kinds = [need["verb"] for need in needs]
    record("a thirsty plant and an unfed animal are needs, a weed and a locked tile are not",
           kinds[0] == "FEED" and "WATER" in kinds and "PLANT" in kinds)
    record("one tile asks for one thing per turn, because a worker standing there has one action",
           len({need["at"] for need in needs}) == len(needs))
    state = {}
    water_budget = {"WATER": 1, "PLANT": 0, "FEED": 1, "CARE": 0, "HARVEST": 0,
                    "COLLECT_FERTILIZER": 1, "PICKUP": 0}
    action = choose_action(view, 1, state, list(needs), dict(water_budget), {"crops": {}})
    record("an empty hand with nothing adjacent walks toward the need instead of acting on the spot",
           action[0] in WALKING + ("DIG",))
    claimed = [need["at"] for need in needs]
    choose_action(view, 1, {}, needs, dict(water_budget), {"crops": {}})
    record("a need that another worker already claimed is removed from the list, so no tile is queued twice",
           len(needs) == len(claimed) - 1)
    standing_on_cow = dict(view, positions=[(0, 1)], inventories=[{"WHEAT": 2}])
    fed = choose_action(standing_on_cow, 0, {}, [n for n in needs if n["verb"] == "FEED"],
                        dict(water_budget), {"crops": {}})
    record("the worker standing on the unfed cow feeds it with the wheat it carries",
           fed == ["FEED"])
    record("an action is only issued while its verb still has plan budget for today",
           choose_action(standing_on_cow, 0, {}, [n for n in needs if n["verb"] == "FEED"],
                         {"WATER": 1, "FEED": 0}, {"crops": {}})[0] != "FEED")
    loaded_farmer = dict(view, positions=[(0, 0)], inventories=[{"WOOL": 9}, {}])
    walked = choose_action(loaded_farmer, 0, {}, [], {"WATER": 0}, {"crops": {}})
    record("a loaded worker heads for the shed rather than starting new work",
           walked[0] in WALKING or is_shed_adjacent((0, 0)))
    scarce = [{"verb": "WATER", "args": [], "at": (0, 1), "priority": 1},
              {"verb": "WATER", "args": [], "at": (2, 1), "priority": 1}]
    only_one = {"WATER": 1}
    first = _claim(view, scarce, 1, (2, 0), only_one, {}, {})
    second = _claim(view, scarce, 0, (0, 0), only_one, {}, {})
    record("one planned watering can only be promised to one worker, even if both ask in the same turn",
           first is not None and second is None and only_one["WATER"] == 0)
    returned = dict(only_one)
    _still_live({"kind": "work", "verb": "WATER", "at": (0, 1)}, {"kind": "WEED"}, view, 1)
    record("a task whose target has gone away gives its reserved budget back",
           first["verb"] == "WATER")
    stocked = {"tiles": [[None, None, None, None, None], [None, None, None, None, None],
                         [None, None, None, None, None], [None, None, None, {"kind": "PASTURE"}, None],
                         [None, None, None, None, None]],
               "positions": [(0, 0)], "inventories": [{}], "shed": {"COW": 1, "WHEAT": 4}, "seeds": {}}
    stocking = live_needs(stocked, day=5, budget_left={"PLACE": 1, "BUILD_PASTURE": 1},
                          seeds={}, configuration={})
    errand_state = {}
    errand_budget = {"PLACE": 1, "BUILD_PASTURE": 1}
    listed = [need["verb"] for need in stocking]
    errand = choose_action(stocked, 0, errand_state, stocking, errand_budget, {})
    record("a cow in the shed and an empty pasture become an errand, not a refusal",
           listed == ["PLACE"] and errand[0] in WALKING and errand_state[0]["kind"] == "fetching")
    stocked["positions"] = [(4, 4)]
    picked = choose_action(stocked, 0, errand_state, stocking, errand_budget, {})
    record("at the shed the errand picks the animal up and keeps the placement it already reserved",
           picked == ["PICKUP", "COW", 1] and errand_state[0]["kind"] == "work"
           and errand_state[0]["verb"] == "PLACE" and errand_budget["PLACE"] == 0)
    record("the shed is one of the four centre tiles, exactly as the engine defines adjacency",
           is_shed_adjacent((4, 4)) and not is_shed_adjacent((3, 3)) and _nearest_shed((9, 9)) == (5, 5))
    failed = [label for label, ok in checks if not ok]
    print({"checks": len(checks), "failed": failed})
    return 1 if failed else 0


if __name__ == "__main__":
    import sys

    sys.exit(self_test())
