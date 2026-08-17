from src.agent.constants import (CROPS, ANIMALS, ANIMAL_COST, SHED_CAPACITY,
                                 _CROP_PLANT_PRIORITY, FERTILIZE_CROPS,
                                 is_production_day, is_fertilizer_day,
                                 ripening_window)
from src.agent.routing import assign
from src.agent.routing import hungarian_assignment, task_cost, zone_task_cost
from src.agent.routing import unit_home_quadrant
from src.agent.strategy import routing_mode as strategy_routing_mode
from src.agent.strategy import route_zone_params
from src.agent import strategy as _strategy  # P0: behavioral_search layer access



def _is_plant(tile):
    return isinstance(tile, dict) and tile.get("kind") == "PLANT"


def _is_weed(tile):
    """A dead crop. WEED tiles are permanent until DIG'd (engine:471-477).

    This matters more than it looks: a crop that misses two waterings becomes a
    WEED, and without DIG the tile is lost for the rest of the season. Traces
    showed 45 of 50 tiles weeded out by day 29 -- the board choked and the farm
    had nowhere left to plant.
    """
    return isinstance(tile, dict) and tile.get("kind") == "WEED"


def _is_mature(tile, day):
    """Only harvest when it actually pays off.

    HARVEST is refused by the engine before first_yield_day (kaggriculture.py:440),
    and it frees the tile for a replant, so the goal is to harvest at PEAK yield
    and not one day later.

    - Non-ongoing: yield_units starts at 1 and each WATER inside the window
      [(max_yield_day+1)//2, max_yield_day] adds +1 (engine:427-430). So the
      moment yield_units hits max_yield there is nothing left to gain -- harvest
      and recycle the tile. MELON matters here: max_yield 6 is reachable by
      age 10 (its first_yield_day) but max_yield_day is 12, so the old
      `age >= max_yield_day` rule wasted 2 days per melon tile.
      Unfertilized WHEAT/CARROT can't reach max_yield, so they still fall
      through to the age gate exactly as before.
    - Ongoing (TOMATO/STRAWBERRY): harvest on each production event.
    """
    crop = tile.get("crop")
    spec = CROPS.get(crop)
    units = tile.get("yield_units", 0)
    if spec is None:
        return units > 0
    if units <= 0:
        return False
    age = day - tile.get("planted_day", 0)
    if age < spec["first_yield_day"]:
        return False        # engine would reject the HARVEST
    if spec.get("ongoing"):
        return True
    return units >= spec["max_yield"] or age >= spec["max_yield_day"]


def _is_production_day(tile, day, spec=None):
    """Settle-day predicate. Single source of truth in constants (engine mirror).

    It is exactly on these days that the fertilizer bonus is decided; on any
    other day, watering an ongoing tile buys nothing but death-avoidance.
    """
    return is_production_day(tile, day, spec)


def _fertilizer_pays(crop):
    """Is FERTILIZE on this crop worth more than selling the unit?

    Derived, not imitated -- see tools/fertilizer_roi.py for the arithmetic and
    the FERTILIZE_CROPS block in constants.py for why that tool's verdict on the
    one-shot crops was wrong. Short version: it charged every unit at the 100
    base, but we never buy fertilizer -- we collect ~269/season free off the
    animals and dump 242 into a market with no town sink, so the marginal unit is
    worth far less than 100 and WHEAT's +2 units (at a realised 46.2, not the 25
    base) clear it ON PER-TILE ARITHMETIC. MELON genuinely gains nothing (+0
    units, its window already reaches the cap); CARROT clears by too little on 3
    tiles to be worth routing.

    WHEAT is nevertheless NOT in the set: the paired ablation rejected it 2/5
    seeds, mean -2278, because labour, forgone fertilizer sales and shed overflow
    eat a margin that a per-tile NPV cannot see. Read the constants.py block
    before ever flipping it back -- the arithmetic there is an argument FOR wheat
    and the measurement below it is the argument that beat the arithmetic.
    """
    return crop in FERTILIZE_CROPS


def _needs_fertilizer(tile, day, inv=None):
    """Should this plant be fertilized right now, on THIS day?

    One FERTILIZE covers day..day+2 inclusive (engine:468). The obvious reading
    -- "fertilize whenever a production day falls in the next 3 days" -- throws
    away half the value, because WHERE the window starts decides how many
    settle days it catches. For STRAWBERRY (interval 2, events at ages
    10,12,14,16):

        fertilize ON age 10  -> covers 10,11,12 -> catches events 10 AND 12
        fertilize ON age  9  -> covers  9,10,11 -> catches event 10 only

    Same unit, half the return. So the rule is: spend only when TODAY is itself
    a settle day and today is not already covered. For any interval that lands
    the window on an event and reaches as far forward as the interval allows,
    which is the maximum a single unit can do. Two units then cover all four
    strawberry events (ages 10 and 14), which is the +280/tile in
    tools/fertilizer_roi.py.

    The cost of this precision is that a tile missed on its settle day loses
    that event outright -- there is no early-fertilize safety net. That is a
    deliberate throughput bet, and it is what the measurement has to justify.

    FERT-ONESHOT-001: the "which day" question is now delegated to
    constants.is_fertilizer_day, because the two crop families are paid by
    DIFFERENT engine paths and therefore want different days:
        ongoing  -> the settle night pays  -> spend ON the settle day
        one-shot -> the WATER handler pays -> spend the day BEFORE the ripening
                    window opens, so the flag is already down when the first
                    in-window water lands and cannot lose an intra-turn race.
    Using the settle predicate for both (the old behaviour) silently answered
    "never" for every one-shot crop.
    """
    if not _is_plant(tile):
        return False
    if not _fertilizer_pays(tile.get("crop")):
        return False
    if inv is not None and int(inv.get("FERTILIZER", 0) or 0) <= 0:
        return False
    if int(tile.get("fertilized_until_day", -1)) >= day:
        return False            # today's settle is already paid for
    return is_fertilizer_day(tile, day)


def _fertilizer_demand(state):
    """How many tiles want a FERTILIZER unit today (ignoring who carries it)."""
    n = 0
    for y, row in enumerate(state.farm.get("tiles", [])):
        for x, tile in enumerate(row):
            if state.is_unlocked(x, y) and _needs_fertilizer(tile, state.day):
                n += 1
    return n


def _fertilizer_pickup(state, unit_idx, n_units=1):
    """Units of FERTILIZER this unit should lift off the shed, or 0.

    Sized to today's actual settle-day demand split across the crew, so a
    single unit does not walk off with the whole stock and leave the other
    hands empty-handed in front of tiles that pay 120 tonight.
    """
    inv = state.farmer_inventory(unit_idx)
    if int(inv.get("FERTILIZER", 0) or 0) > 0:
        return 0
    stock = int(state.shed().get("FERTILIZER", 0) or 0)
    if stock <= 0:
        return 0
    demand = _fertilizer_demand(state)
    if demand <= 0:
        return 0
    share = -(-demand // max(1, int(n_units)))       # ceil
    return max(1, min(stock, share))


def _needs_water(tile, day):
    """Should this plant be watered right now?

    Three reasons, all worth an action:
      1. DEATH: consecutive_unwatered >= 1 means one more dry day-end turns the
         tile into a WEED (engine:770). Note _new_plant seeds this at 1, so a
         crop MUST be watered on its planting day or it dies that night.
      2. YIELD (non-ongoing): every water inside the yield window adds +1 unit.
         Watering only to dodge death (the old behaviour) waters every OTHER day
         and so collects roughly half the window -- ~25% of wheat and ~33% of
         melon yield left on the table.
      3. YIELD (ongoing, NEW): the old comment here claimed "ongoing crops gain
         no yield from water". That is half true and it cost us the single
         largest per-tile lever on the board. The engine settles an ongoing
         production event as
             yield += 2 if (was_watered and fertilized) else 1     (engine:786)
         so water alone gives +1 and fertilizer alone gives +1 -- but the PAIR
         gives +2. Water is therefore worthless on a bare ongoing tile and
         doubles a fertilized one, on its production day only. STRAWBERRY is
         base 120, so that pair is worth +280/tile net of the fertilizer
         (tools/fertilizer_roi.py).
    """
    if tile.get("watered_today", False):
        return False
    if tile.get("consecutive_unwatered", 0) >= 1:
        return True
    spec = CROPS.get(tile.get("crop"))
    if spec is None:
        return False
    if spec.get("ongoing"):
        # Only on a settle day, and only if the fertilizer half is already paid.
        return (_is_production_day(tile, day, spec)
                and int(tile.get("fertilized_until_day", -1)) >= day)
    age = day - tile.get("planted_day", 0)
    window_start, window_end = ripening_window(spec)
    return window_start <= age <= window_end



def _planted_total(state):
    return sum(state.crop_count(c) for c in CROPS)


def _plant_budget(state):
    """Mutable per-turn tally of planted tiles and seeds on hand.

    The observation is a SNAPSHOT: it does not change while the 9 units of one
    turn are being scheduled. Reading tile/seed counts straight off `state`
    therefore lets every unit independently see the same "one slot left under
    the cap" and plant into it -- overshooting every cap by up to (actors-1)
    tiles per turn, and issuing PLANTs for seeds the bag no longer holds (the
    engine rejects those, so the action is simply burned).

    Threading this ledger through the turn makes the caps mean what they say.
    """
    per_crop = {c: state.crop_count(c) for c in CROPS}
    return {
        "total": sum(per_crop.values()),
        "per_crop": per_crop,
        "seeds": dict(state.seeds() or {}),
    }


def _commit_plant(budget, crop):
    """Record a PLANT committed earlier in this same turn."""
    budget["total"] += 1
    budget["per_crop"][crop] = budget["per_crop"].get(crop, 0) + 1
    budget["seeds"][crop] = budget["seeds"].get(crop, 0) - 1


def _crop_to_plant(state, plan, budget=None):
    """Next crop to plant on a free tile, by fixed priority (cheap/fast first).

    The caps are ceilings; with 9 actors filling a board the cheap crops soak up
    the early NW-only space and the high-value ones (STRAWBERRY/MELON/TOMATO)
    kick in as extra quadrants unlock. Only plants what seeds are actually on
    hand, so a partial morning seed-buy still makes progress.

    D5 (EXPERIMENT_HISTORY §16.2): ``plan["plant_priority"]`` was a dead field -- this
    loop always used the hardcoded ``_CROP_PLANT_PRIORITY``. We now honor it
    when the staged_cap2 bundle is active (the land-aware ordering is what makes
    the expanded board diversify into STRAWBERRY instead of being swallowed by
    MELON/WHEAT).

    SUPERSET DISCIPLINE (regression guard): staged_cap2 must be a *true
    superset* of cap1 -- when no extra land is actually intended (``buy_land_target
    <= 1``) the production path is byte-for-byte identical to cap1, including the
    proven 1-land ``_CROP_PLANT_PRIORITY`` ordering. Applying the reordered
    plant_priority at 1 land (which the earlier wiring did, because it keyed only
    on the flag) moved WHEAT down and regressed seed0 by ~20% even though no land
    was ever bought -- the very trap the constants.py note warns about. So the
    override fires ONLY when we intend 2+ extra quadrants. On 1 land the flag is
    a transparent no-op.
    """
    if budget is None:
        budget = _plant_budget(state)
    caps = plan.get("plant_caps", {})
    max_planted = plan.get("max_planted")
    if max_planted is not None and budget["total"] >= max_planted:
        return None     # crew is already at its watering limit
    priority = _CROP_PLANT_PRIORITY
    if plan.get("staged_cap2") and int(plan.get("buy_land_target", 1)) > 1:
        priority = plan.get("plant_priority") or priority
    for crop in priority:
        if crop not in CROPS:
            continue
        if (budget["per_crop"].get(crop, 0) < caps.get(crop, 0)
                and budget["seeds"].get(crop, 0) > 0):
            return crop
    return None


def _nearest(pos, candidates, claimed=None):
    """Closest candidate, skipping tiles another unit already took this turn.

    Without the `claimed` filter every hand independently picks the SAME
    nearest task, so 9 actors do 1 actor's work and the farm never keeps up
    with watering.
    """
    if claimed:
        candidates = [c for c in candidates if c not in claimed]
    if not candidates:
        return None
    return min(candidates, key=lambda c: abs(c[0] - pos[0]) + abs(c[1] - pos[1]))


def _under_planted_capacity(state, plan, budget=None):
    """True while any crop still has both headroom (caps) and seeds to plant.

    Drives the fill-vs-maintain split: while True the units walk out to free
    tiles and plant; once the farm is built they switch to tending. Without
    this the greedy nearest-task router sends every hand to fuss over the 2
    already-planted tiles and the farm never grows past them (the PERF-GAP
    deadlock: 8 hired hands, 2 tiles, reward ~1500).

    Reads the same intra-turn ledger as `_crop_to_plant`, so once this turn's
    plantings have used up the headroom the remaining units switch to tending
    instead of queueing behind a slot that is already spoken for.
    """
    if budget is None:
        budget = _plant_budget(state)
    caps = plan.get("plant_caps", {})
    max_planted = plan.get("max_planted")
    if max_planted is not None and budget["total"] >= max_planted:
        return False
    for c, cap in caps.items():
        if budget["per_crop"].get(c, 0) < cap and budget["seeds"].get(c, 0) > 0:
            return True
    return False


def _nearest_free(state, pos, claimed=None):
    """Nearest free, unlocked, non-shed-access tile (a plantable spot)."""
    cands = []
    for y in range(len(state.farm.get("tiles", []))):
        for x in range(len(state.farm["tiles"][y])):
            tile = state.farm["tiles"][y][x]
            if tile is None and state.is_unlocked(x, y) and not state.is_shed_access(x, y):
                cands.append((x, y))
    return _nearest(pos, cands, claimed)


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


def _nearest_shed_access(pos, state):
    return _nearest(pos, state.shed_access_tiles())


def _terminal_turns_left(state):
    # The final callable observation is hour 22; hour 23 is recorded DONE.
    return max(0, 23 - int(state.hour))


def _terminal_product_units(state, unit_idx):
    inv = state.farmer_inventory(unit_idx)
    return sum(max(0, int(inv.get(item, 0))) for item in inv if item in CROPS or item in (
        "EGG", "MILK", "WOOL", "FERTILIZER"
    ))


def _urgent_maintenance_exists(state, plan):
    """True when expansion should yield to already-owned assets this turn."""
    for row in state.farm.get("tiles", []) or []:
        if not isinstance(row, list):
            continue
        for tile in row:
            if _is_plant(tile):
                if _is_mature(tile, state.day):
                    return True
                if (_needs_water(tile, state.day)
                        and int(tile.get("consecutive_unwatered", 0) or 0) >= 1):
                    return True
    if plan.get("enable_animals"):
        for _x, _y, tile in state.animal_structures():
            if not tile.get("animal"):
                continue
            if tile.get("yield_units", 0) > 0:
                return True
            if (not tile.get("fed_today", False)
                    and int(tile.get("consecutive_unfed", 0) or 0) >= 1):
                return True
    return False


def _terminal_action(pos, state, plan, claimed, acted, unit_idx):
    """Finish only harvest -> shed -> sell chains that fit before DONE."""
    turns_left = _terminal_turns_left(state)
    if turns_left <= 0:
        return ["PASS"]
    carried = _terminal_product_units(state, unit_idx)
    if carried > 0:
        target = _nearest_shed_access(pos, state)
        distance = abs(pos[0] - target[0]) + abs(pos[1] - target[1])
        if distance + 2 > turns_left:  # move + DROP + next-observation SELL
            return ["PASS"]
        if state.is_shed_access(*pos):
            free = SHED_CAPACITY - sum(int(v) for v in state.shed().values())
            if free >= carried and pos not in acted:
                acted.add(pos)
                return ["DROP"]
            return ["PASS"]
        return _step_toward(pos, target)

    tile = state.tile(*pos)
    if pos not in acted and _is_plant(tile) and _is_mature(tile, state.day):
        target = _nearest_shed_access(pos, state)
        distance = abs(pos[0] - target[0]) + abs(pos[1] - target[1])
        if distance + 3 <= turns_left:  # HARVEST + route + DROP + SELL
            acted.add(pos)
            return ["HARVEST"]

    candidates = []
    for y, row in enumerate(state.farm.get("tiles", [])):
        for x, candidate in enumerate(row):
            target_pos = (x, y)
            if target_pos in claimed or not _is_plant(candidate) \
                    or not _is_mature(candidate, state.day):
                continue
            shed = _nearest_shed_access(target_pos, state)
            cost = (abs(pos[0] - x) + abs(pos[1] - y) + 1
                    + abs(x - shed[0]) + abs(y - shed[1]) + 2)
            if cost <= turns_left:
                candidates.append(target_pos)
    target = _nearest(pos, candidates)
    if target is not None:
        claimed.add(target)
        return _step_toward(pos, target)
    return ["PASS"]


def _nearest_task(pos, state, plan, claimed=None, under_cap=True, unit_idx=0,
                 behavior=None):
    urgent_animal = _nearest_animal_task(pos, state, plan, claimed=claimed,
                                         unit_idx=unit_idx, urgent_only=True)
    if urgent_animal is not None:
        return urgent_animal
    # Bucket order encodes what is most expensive to lose:
    #   dying   -- one dry day-end away from becoming a WEED (total loss)
    #   mature  -- yield banked + tile recycled, so it compounds
    #   thirsty -- in the yield window; each skipped water is -1 unit
    #   free    -- expansion
    dying, mature, thirsty, fertilize, free, weeds = [], [], [], [], [], []
    carrying_fert = state.farmer_inventory(unit_idx).get("FERTILIZER", 0) > 0
    for y in range(len(state.farm.get("tiles", []))):
        for x in range(len(state.farm["tiles"][y])):
            if not state.is_unlocked(x, y):
                continue
            tile = state.farm["tiles"][y][x]
            if _is_plant(tile):
                if _is_mature(tile, state.day):
                    mature.append((x, y))
                elif _needs_water(tile, state.day):
                    if tile.get("consecutive_unwatered", 0) >= 1:
                        dying.append((x, y))
                    else:
                        thirsty.append((x, y))
                elif carrying_fert and _needs_fertilizer(tile, state.day):
                    fertilize.append((x, y))
            elif _is_weed(tile) and not state.is_shed_access(x, y):
                weeds.append((x, y))
            elif tile is None and not state.is_shed_access(x, y):
                free.append((x, y))
    # Only walk to empty ground if we actually have seeds and headroom to use
    # it; otherwise a unit would park on a free tile doing nothing.
    if not under_cap:
        free = []
    # A settle day cannot be deferred: the bonus is decided tonight and the
    # window is gone tomorrow. So fertilize outranks expansion, but never
    # outranks a dying tile or a harvest that recycles the board.
    # P0 axis 3 (large_herd_rebalance): when the herd is large, the winner
    # reallocates labour from cash-crop expansion + fertilizer-selling toward
    # HARVEST (mature) and WHEAT upkeep (thirsty). Demote `free` (expansion)
    # and `fertilize` below `weeds` so a large herd prioritises harvest/water.
    _bucket_order = (dying, mature, thirsty, fertilize, free, weeds)
    if behavior and behavior.get("herd_rebalance"):
        _bucket_order = (dying, mature, thirsty, weeds, fertilize, free)
    for bucket in _bucket_order:
        candidate = _nearest(pos, bucket, claimed)
        if candidate is not None:
            return candidate
    atask = _nearest_animal_task(pos, state, plan, claimed=claimed,
                                 unit_idx=unit_idx)
    if atask is not None:
        return atask
    # Nothing else to do: go stock up on FERTILIZER for the next settle day.
    if (not carrying_fert and state.shed().get("FERTILIZER", 0) > 0
            and _fertilizer_demand(state) > 0):
        return _nearest(pos, state.shed_access_tiles(), claimed)
    return None


def _preferred_task_valid(task, state, plan, under_cap, unit_idx):
    """Reject a cached target whose board cell no longer matches its task."""
    target = task.get("target")
    if not isinstance(target, (tuple, list)) or len(target) != 2:
        return False
    x, y = target
    try:
        x, y = int(x), int(y)
        tile = state.tile(x, y)
    except (IndexError, TypeError, ValueError):
        return False
    kind = task.get("kind")
    if kind == "free":
        return (under_cap and tile is None and state.is_unlocked(x, y)
                and not state.is_shed_access(x, y))
    if kind == "weed":
        return (state.is_unlocked(x, y) and not state.is_shed_access(x, y)
                and _is_weed(tile))
    if kind == "harvest":
        return state.is_unlocked(x, y) and _is_plant(tile) \
            and _is_mature(tile, state.day)
    if kind == "water":
        return state.is_unlocked(x, y) and _is_plant(tile) \
            and _needs_water(tile, state.day)
    if kind == "fertilize":
        return (state.is_unlocked(x, y) and _is_plant(tile)
                and _needs_fertilizer(
            tile, state.day, state.farmer_inventory(unit_idx)
        ))
    if kind == "build":
        return (tile is None and state.is_unlocked(x, y)
                and not state.is_shed_access(x, y))
    return True


def _apply_mission_stick(units, ordered_tasks, assignment, prev_missions):
    """Keep last-turn targets when still valid; yield to a more urgent rank."""
    if not _strategy.is_enabled(_strategy.L_MISSION_STICK):
        return list(assignment)
    n = len(units)
    out = list(assignment)
    if not ordered_tasks or n == 0:
        return out
    index_of = {}
    for j, task in enumerate(ordered_tasks):
        target = task.get("target")
        if isinstance(target, (list, tuple)) and len(target) == 2:
            index_of.setdefault((int(target[0]), int(target[1]), task.get("kind")), j)
    for idx in range(n):
        prev = None
        if isinstance(prev_missions, (list, tuple)) and idx < len(prev_missions):
            prev = prev_missions[idx]
        if not isinstance(prev, dict):
            continue
        target = prev.get("target")
        if not isinstance(target, (list, tuple)) or len(target) != 2:
            continue
        key = (int(target[0]), int(target[1]), prev.get("kind"))
        stick_j = index_of.get(key)
        if stick_j is None:
            continue
        hung = out[idx]
        hung_rank = 10 ** 9 if hung is None else int(ordered_tasks[hung].get("rank", 9))
        stick_rank = int(ordered_tasks[stick_j].get("rank", 9))
        if hung is not None and hung_rank < stick_rank:
            continue
        holder = next((u for u in range(n) if out[u] == stick_j), None)
        if holder is not None and holder != idx:
            out[holder] = hung
        out[idx] = stick_j
    return out


def _record_missions(ordered_tasks, assignment):
    missions = []
    for idx in assignment:
        if idx is None or idx >= len(ordered_tasks):
            missions.append(None)
            continue
        task = ordered_tasks[idx]
        target = task.get("target")
        if isinstance(target, (list, tuple)) and len(target) == 2:
            missions.append({"target": (int(target[0]), int(target[1])),
                             "kind": task.get("kind"),
                             "rank": int(task.get("rank", 9))})
        else:
            missions.append(None)
    return missions


def _task_key(task):
    """Stable key for matching a task across turns: (x, y, kind).

    A unit assigned to water crop at (4,5) keeps that assignment as long as
    the (4,5,'water') task exists.  Once watered the task vanishes and the
    unit is released for greedy reassignment.
    """
    target = task.get("target")
    if not isinstance(target, (list, tuple)) or len(target) != 2:
        return None
    return (int(target[0]), int(target[1]), task.get("kind", ""))


def _maintain_assignment(units, ordered_tasks, assign_state, state,
                         mode, zone_params):
    """Cross-turn assignment maintenance -- the Q57 architecture refactor.

    Unlike mission_stick (which ran Hungarian every turn then post-hoc
    overrode), this does NOT re-run Hungarian each turn.  Hungarian runs
    once per day (or on quadrant growth); subsequent turns validate the
    cached assignment, release stale targets, greedily reassign freed
    units, and preempt for rank-0 (dying) tasks.

    Returns a list of task-index-or-None per unit, same shape as
    ``routing.assign``.
    """
    n = len(units)
    empty = [None] * n

    if n == 0 or not ordered_tasks:
        assign_state["assignment"] = list(empty)
        assign_state["day"] = state.day
        assign_state["quadrants"] = tuple(
            state.farm.get("unlocked_quadrants", ["NW"]))
        return empty

    current_quads = tuple(
        state.farm.get("unlocked_quadrants", ["NW"]))
    prev = assign_state.get("assignment")
    prev_day = assign_state.get("day", -1)
    prev_quads = assign_state.get("quadrants", ())

    # Full reassignment on: first call, day boundary, quadrant change,
    # or unit-count mismatch (hire/fire).
    if (prev is None
            or prev_day != state.day
            or prev_quads != current_quads
            or len(prev) != n):
        fresh = assign(units, ordered_tasks, mode, zone_params)
        assign_state["assignment"] = list(fresh)
        assign_state["day"] = state.day
        assign_state["quadrants"] = current_quads
        return fresh

    # --- Incremental maintenance ---

    # Build current task-key -> index map (first occurrence wins).
    task_index = {}
    for j, task in enumerate(ordered_tasks):
        key = _task_key(task)
        if key is not None and key not in task_index:
            task_index[key] = j

    assignment = list(prev)
    # Adjust length for hire/fire.
    while len(assignment) < n:
        assignment.append(None)
    assignment = assignment[:n]

    # 1) Validate: remap each unit's previous target to its current index,
    #    or release if the target task no longer exists.
    for idx in range(n):
        j = assignment[idx]
        if j is None or j >= len(ordered_tasks):
            assignment[idx] = None
            continue
        key = _task_key(ordered_tasks[j])
        if key is not None and key in task_index:
            assignment[idx] = task_index[key]
        else:
            assignment[idx] = None

    # 2) Greedily assign freed units to nearest available tasks.
    #    Score = rank * 10000 + Manhattan_distance  (rank-0 first, then near).
    taken = set(j for j in assignment if j is not None)
    available = set(range(len(ordered_tasks))) - taken
    for idx in range(n):
        if assignment[idx] is not None:
            continue
        if not available:
            break
        ux, uy = units[idx]
        best_j = None
        best_score = 10 ** 18
        for j in available:
            t = ordered_tasks[j]
            tgt = t.get("target")
            if not isinstance(tgt, (list, tuple)):
                continue
            dist = abs(ux - int(tgt[0])) + abs(uy - int(tgt[1]))
            score = int(t.get("rank", 9)) * 10000 + dist
            if score < best_score:
                best_score = score
                best_j = j
        if best_j is not None:
            assignment[idx] = best_j
            available.discard(best_j)

    # 3) Rank-0 preemption: if a dying task still has no unit, steal the
    #    nearest unit that is not already on a rank-0 task.
    taken = set(j for j in assignment if j is not None)
    for j, task in enumerate(ordered_tasks):
        if int(task.get("rank", 9)) != 0 or j in taken:
            continue
        tgt = task.get("target")
        if not isinstance(tgt, (list, tuple)):
            continue
        tx, ty = int(tgt[0]), int(tgt[1])
        best_idx = None
        best_dist = 10 ** 9
        for idx in range(n):
            cj = assignment[idx]
            if cj is not None and int(ordered_tasks[cj].get("rank", 9)) == 0:
                continue
            ux, uy = units[idx]
            dist = abs(ux - tx) + abs(uy - ty)
            if dist < best_dist:
                best_dist = dist
                best_idx = idx
        if best_idx is not None:
            old_j = assignment[best_idx]
            assignment[best_idx] = j
            taken.add(j)
            if old_j is not None:
                available.add(old_j)
                # Try to reassign the released task to a free unit.
                for idx2 in range(n):
                    if assignment[idx2] is not None:
                        continue
                    ux2, uy2 = units[idx2]
                    bj = None
                    bs = 10 ** 18
                    for jj in available:
                        t2 = ordered_tasks[jj]
                        tg2 = t2.get("target")
                        if not isinstance(tg2, (list, tuple)):
                            continue
                        d2 = abs(ux2 - int(tg2[0])) + abs(uy2 - int(tg2[1]))
                        s2 = int(t2.get("rank", 9)) * 10000 + d2
                        if s2 < bs:
                            bs = s2
                            bj = jj
                    if bj is not None:
                        assignment[idx2] = bj
                        available.discard(bj)
                    break

    assign_state["assignment"] = list(assignment)
    return assignment


def _task_index_map(ordered_tasks):
    task_index = {}
    for j, task in enumerate(ordered_tasks):
        key = _task_key(task)
        if key is not None and key not in task_index:
            task_index[key] = j
    return task_index


def _keys_from_assignment(ordered_tasks, assignment):
    keys = []
    for j in assignment:
        if j is None or j >= len(ordered_tasks):
            keys.append(None)
        else:
            keys.append(_task_key(ordered_tasks[j]))
    return keys


def _maintain_assignment_by_key(units, ordered_tasks, assign_state, state,
                                mode, zone_params):
    """Q58: same maintenance as Q57, but persist (x, y, kind) not list indices.

    The per-turn task list is rebuilt and sorted by seq. An old index is not
    the same job. Keys survive that shuffle; vanished keys release the unit.
    """
    n = len(units)
    empty = [None] * n
    current_quads = tuple(state.farm.get("unlocked_quadrants", ["NW"]))

    def _commit(assignment):
        assign_state["assignment"] = list(assignment)
        assign_state["task_keys"] = _keys_from_assignment(ordered_tasks, assignment)
        assign_state["day"] = state.day
        assign_state["quadrants"] = current_quads
        return assignment

    if n == 0 or not ordered_tasks:
        assign_state["task_keys"] = list(empty)
        return _commit(list(empty))

    prev_keys = assign_state.get("task_keys")
    prev_day = assign_state.get("day", -1)
    prev_quads = assign_state.get("quadrants", ())
    if (prev_keys is None
            or prev_day != state.day
            or prev_quads != current_quads
            or len(prev_keys) != n):
        fresh = assign(units, ordered_tasks, mode, zone_params)
        return _commit(list(fresh))

    task_index = _task_index_map(ordered_tasks)
    assignment = [None] * n
    taken = set()
    for idx, key in enumerate(prev_keys):
        if key is None or key not in task_index:
            continue
        j = task_index[key]
        if j in taken:
            continue
        assignment[idx] = j
        taken.add(j)

    available = set(range(len(ordered_tasks))) - taken
    for idx in range(n):
        if assignment[idx] is not None:
            continue
        if not available:
            break
        ux, uy = units[idx]
        best_j = None
        best_score = 10 ** 18
        for j in available:
            t = ordered_tasks[j]
            tgt = t.get("target")
            if not isinstance(tgt, (list, tuple)):
                continue
            dist = abs(ux - int(tgt[0])) + abs(uy - int(tgt[1]))
            score = int(t.get("rank", 9)) * 10000 + dist
            if score < best_score:
                best_score = score
                best_j = j
        if best_j is not None:
            assignment[idx] = best_j
            available.discard(best_j)

    taken = set(j for j in assignment if j is not None)
    for j, task in enumerate(ordered_tasks):
        if int(task.get("rank", 9)) != 0 or j in taken:
            continue
        tgt = task.get("target")
        if not isinstance(tgt, (list, tuple)):
            continue
        tx, ty = int(tgt[0]), int(tgt[1])
        best_idx = None
        best_dist = 10 ** 9
        for idx in range(n):
            cj = assignment[idx]
            if cj is not None and int(ordered_tasks[cj].get("rank", 9)) == 0:
                continue
            ux, uy = units[idx]
            dist = abs(ux - tx) + abs(uy - ty)
            if dist < best_dist:
                best_dist = dist
                best_idx = idx
        if best_idx is not None:
            old_j = assignment[best_idx]
            assignment[best_idx] = j
            taken.add(j)
            if old_j is not None:
                available.add(old_j)
            for idx2 in range(n):
                if assignment[idx2] is not None:
                    continue
                ux2, uy2 = units[idx2]
                bj = None
                bs = 10 ** 18
                for jj in available:
                    t2 = ordered_tasks[jj]
                    tg2 = t2.get("target")
                    if not isinstance(tg2, (list, tuple)):
                        continue
                    d2 = abs(ux2 - int(tg2[0])) + abs(uy2 - int(tg2[1]))
                    s2 = int(t2.get("rank", 9)) * 10000 + d2
                    if s2 < bs:
                        bs = s2
                        bj = jj
                if bj is not None:
                    assignment[idx2] = bj
                    available.discard(bj)
                break

    return _commit(assignment)


def _unit_action(pos, state, plan, claimed=None, budget=None, unit_idx=0,
                 preferred_task=None, acted=None, pickup_batch=1, behavior=None,
                 pickup_remaining=None):
    x, y = pos
    tile = state.tile(x, y)
    if claimed is None:
        claimed = set()
    if acted is None:
        acted = set()
    if budget is None:
        budget = _plant_budget(state)
    under_cap = _under_planted_capacity(state, plan, budget)
    if state.day >= 29:
        return _terminal_action(pos, state, plan, claimed, acted, unit_idx)
    can_act_here = pos not in acted
    # 1) Harvest mature crop in place (crop priority)
    if can_act_here and _is_plant(tile) and _is_mature(tile, state.day):
        acted.add(pos)
        claimed.add(pos)
        return ["HARVEST"]
    # 2) Water in place: death prevention OR yield-window accumulation.
    #    Outranks everything except harvesting -- an unwatered tile either dies
    #    or silently yields less, and both are worse than any move we could make.
    if can_act_here and _is_plant(tile) and _needs_water(tile, state.day):
        acted.add(pos)
        claimed.add(pos)
        return ["WATER"]
    # 2a) Fertilize in place on a settle day. Ranked BELOW water because water
    #     is half of the same pair and also prevents death, so if only one of
    #     the two fits today, water is the half that cannot be skipped.
    #     Both still fit in practice: a day is 24 turns, so the tile can be
    #     watered at one hour and fertilized at another.
    if (can_act_here and _is_plant(tile)
            and _needs_fertilizer(tile, state.day, state.farmer_inventory(unit_idx))):
        acted.add(pos)
        claimed.add(pos)
        return ["FERTILIZE"]
    # 2b) Standing on a WEED: clear it. A weeded tile is dead board space until
    #     someone digs it, and reclaiming one costs a single action.
    if can_act_here and _is_weed(tile) and state.is_unlocked(x, y) and not state.is_shed_access(x, y):
        acted.add(pos)
        claimed.add(pos)
        return ["DIG"]
    # 3) Free unlocked tile: build coop (animals) or plant.
    if can_act_here and tile is None and state.is_unlocked(x, y) and not state.is_shed_access(x, y):
        defer_expansion = (
            plan.get("deadline_sched")
            and _urgent_maintenance_exists(state, plan)
        )
        if plan.get("enable_animals") and not defer_expansion:
            # Expand the herd: build a new pasture whenever we are below the
            # day-indexed target and could still afford the animal. (Legacy code
            # built only when NO structures existed, so the herd froze at 5.)
            species = plan.get("animal_species", "GOOSE")
            target = int(plan.get("animal_target", 5))
            if (len(state.animal_structures()) < target
                    and state.money() >= ANIMAL_COST.get(species, 1 << 30)):
                struct = ANIMALS.get(species, "COOP")
                acted.add(pos)
                claimed.add(pos)
                return ["BUILD_" + struct]          # BUILD_COOP / BUILD_PASTURE
        # hour<=22 leaves a turn to water: a crop planted and left dry dies the
        # same night (consecutive_unwatered starts at 1).
        if (not defer_expansion) and under_cap and state.hour <= 22:
            crop = _crop_to_plant(state, plan, budget)
            # P0 axis 3 (large_herd_rebalance): when the herd is large, the
            # winner reallocates labour from STRAWBERRY/MELON cash-crop expansion
            # toward HARVEST + WHEAT upkeep + WATER. Defer those two expansion
            # crops ONLY when there is actual harvest/water work to redirect to,
            # so the farmer routes via _nearest_task instead of starving the
            # crop economy when nothing needs harvesting. Mild first-pass; the
            # search (Cursor P1) tunes the threshold. Guarded by the layer.
            if (behavior and behavior.get("herd_rebalance")
                    and crop in ("STRAWBERRY", "MELON")):
                has_harvest_work = False
                for _row in state.farm.get("tiles", []):
                    for _tile in _row:
                        if _is_plant(_tile) and (
                                _is_mature(_tile, state.day)
                                or _needs_water(_tile, state.day)):
                            has_harvest_work = True
                            break
                    if has_harvest_work:
                        break
                if has_harvest_work:
                    crop = None
            if crop is not None:
                acted.add(pos)
                claimed.add(pos)
                _commit_plant(budget, crop)
                return ["PLANT", crop]
    # 4) Animal in-place (LOWER priority than crops; protects 3500 baseline)
    a = (_animal_in_place(pos, state, plan, unit_idx=unit_idx,
                          pickup_batch=pickup_batch, behavior=behavior,
                          pickup_remaining=pickup_remaining)
         if can_act_here else None)
    if a is not None:
        acted.add(pos)
        claimed.add(pos)
        return a
    # 4b) Standing on the shed with settle-day tiles waiting: load FERTILIZER.
    #     Placed after the animal block so a hungry herd still gets its WHEAT
    #     first -- an unfed animal escapes, a missed fertilize only costs yield.
    if can_act_here and state.is_shed_access(x, y):
        want = _fertilizer_pickup(state, unit_idx, len(state.unit_positions()))
        if want > 0:
            acted.add(pos)
            return ["PICKUP", "FERTILIZER", want]
    # 5) Move to the most valuable open task. _nearest_task orders the board as
    #    dying > mature > thirsty > free > weed, so TENDING OUTRANKS EXPANSION.
    #    An earlier version jumped straight to the nearest free tile whenever we
    #    were under the planting caps -- and since the caps are large that was
    #    almost always. The crew then planted 2767 times, watered 665 and
    #    harvested 121: every crop died of thirst, turned to WEED, got dug up
    #    and replanted. Planting is worthless without the water to finish it.
    target = None
    if preferred_task is not None:
        candidate = preferred_task["target"]
        kind = preferred_task.get("kind")
        if (kind == "free" and plan.get("spatial_cluster")
                and preferred_task.get("crop") != _crop_to_plant(state, plan, budget)):
            # Tasks are extracted once per turn, while the shared planting
            # budget advances after each unit. Do not plant the next crop in
            # the previous crop's cluster when a cap boundary is crossed.
            candidate = None
        if (candidate is not None and candidate not in claimed
                and _preferred_task_valid(
                    preferred_task, state, plan, under_cap, unit_idx
                )):
            target = candidate
    if target is None:
        target = _nearest_task(pos, state, plan, claimed, under_cap, unit_idx,
                              behavior)
    if target is not None:
        claimed.add(target)
        return _step_toward(pos, target)
    return ["PASS"]




def _routing_tasks(state, plan, budget, behavior=None):
    """Extract live tasks with per-backpack compatibility constraints."""
    tasks = []
    units = state.unit_positions()
    all_units = set(range(len(units)))
    under_cap = _under_planted_capacity(state, plan, budget)
    seq = 0

    def add(target, rank, kind, compatible=None, bias=0):
        nonlocal seq
        compatible = all_units if compatible is None else set(compatible)
        if compatible:
            tasks.append({"target": target, "rank": rank, "kind": kind,
                          "bias": int(bias), "seq": seq,
                          "compatible": compatible})
            seq += 1

    free = []
    needs_fert_pickup = False
    fert_carriers = [i for i in all_units
                     if state.farmer_inventory(i).get("FERTILIZER", 0) > 0]
    for y, row in enumerate(state.farm.get("tiles", [])):
        for x, tile in enumerate(row):
            if not state.is_unlocked(x, y):
                continue
            pos = (x, y)
            if _is_plant(tile):
                if _is_mature(tile, state.day):
                    bias = 0
                    macro = plan.get("pressure_exec_macro_state")
                    if (isinstance(macro, dict) and macro.get("triggered")
                            and tile.get("crop") == macro.get("product")):
                        bias = -64
                    add(pos, 1, "harvest", bias=bias)
                elif _needs_water(tile, state.day):
                    rank = 0 if tile.get("consecutive_unwatered", 0) >= 1 else 2
                    add(pos, rank, "water")
                elif _needs_fertilizer(tile, state.day):
                    # The elif chain is load-bearing and self-sequencing here.
                    # On a settle day _needs_water is False until the tile is
                    # fertilized (water alone buys nothing on an ongoing tile),
                    # so this fires first; once a unit has fertilized, the
                    # water task appears on a later turn of the SAME day and
                    # the pair closes before the night settle.
                    if fert_carriers:
                        add(pos, 2, "fertilize", fert_carriers)
                    elif state.shed().get("FERTILIZER", 0) > 0:
                        needs_fert_pickup = True
            elif _is_weed(tile) and not state.is_shed_access(x, y):
                add(pos, 4, "weed")
            elif tile is None and not state.is_shed_access(x, y):
                free.append(pos)

    structures = state.animal_structures() if plan.get("enable_animals") else []
    needs_wheat = False
    needs_species = set()
    for x, y, tile in structures:
        pos = (x, y)
        animal = tile.get("animal")
        if animal is None:
            compatible = []
            for unit_index in all_units:
                inventory = state.farmer_inventory(unit_index)
                if any(ANIMALS.get(species) == tile.get("kind")
                       and inventory.get(species, 0) > 0 for species in ANIMALS):
                    compatible.append(unit_index)
            if compatible:
                add(pos, 1, "place", compatible)
            else:
                for species, structure in ANIMALS.items():
                    if structure == tile.get("kind") and state.shed().get(species, 0) > 0:
                        needs_species.add(species)
            continue
        if tile.get("yield_units", 0) > 0:
            add(pos, 0, "animal_harvest")
        elif not tile.get("fed_today", False):
            compatible = [index for index in all_units
                          if state.farmer_inventory(index).get("WHEAT", 0) > 0]
            if compatible:
                rank = 0 if int(tile.get("consecutive_unfed", 0)) >= 1 else 2
                add(pos, rank, "feed", compatible)
            elif state.shed().get("WHEAT", 0) > 0:
                needs_wheat = True
        elif not tile.get("cared_today", False):
            # P0 axis 1 (open_care): elevate CARE above bootstrap planting on the
            # opening days so the animal is tended like the winner does. Guarded
            # by the behavioral_search layer; rank 2 otherwise (unchanged).
            care_rank = 0 if ((behavior and behavior.get("open_care"))
                              or plan.get("route_animal_care")) else 2
            add(pos, care_rank, "care")
        elif tile.get("fertilizer_available", False):
            add(pos, 3, "fertilizer")

    add_crop_free = False
    if plan.get("enable_animals"):
        target = int(plan.get("animal_target", 5))
        if len(structures) < target and state.day >= 1:
            for pos in free:
                add(pos, 1, "build")
        else:
            # Preserve the production cap1 scheduler byte-for-byte. Animal
            # plans historically fall through to _nearest_task for crop fill;
            # only the staged spatial experiment needs explicit biased free
            # tasks in the Hungarian matrix.
            add_crop_free = under_cap and bool(plan.get("spatial_cluster"))
    else:
        add_crop_free = under_cap
    if add_crop_free:
        crop = _crop_to_plant(state, plan, budget)
        zones = (plan.get("plant_quadrants", {}).get(crop, [])
                 if plan.get("spatial_cluster") else [])
        existing = []
        if crop:
            for y, row in enumerate(state.farm.get("tiles", [])):
                for x, tile in enumerate(row):
                    if (_is_plant(tile) and tile.get("crop") == crop):
                        existing.append((x, y))
        for pos in free:
            bias = 0
            if zones:
                quad = state.quadrant_of(*pos)
                bias += 12 * (zones.index(quad) if quad in zones else len(zones))
                same_quad = [p for p in existing
                             if state.quadrant_of(*p) == quad]
                if same_quad:
                    bias += min(abs(pos[0] - x) + abs(pos[1] - y)
                                for x, y in same_quad)
                else:
                    bias += (pos[0] % 5) + (pos[1] % 5)
            add(pos, 3, "free", bias=bias)
            tasks[-1]["crop"] = crop

    shed_targets = state.shed_access_tiles()
    if needs_wheat:
        compatible = [index for index in all_units
                      if state.farmer_inventory(index).get("WHEAT", 0) <= 0]
        for pos in shed_targets:
            add(pos, 1, "pickup_wheat", compatible)
    if needs_fert_pickup:
        # Rank 2, same as the fertilize task it feeds: a settle day is a
        # use-it-or-lose-it event, but it must never outrank a dying tile.
        compatible = [index for index in all_units
                      if state.farmer_inventory(index).get("FERTILIZER", 0) <= 0]
        for pos in shed_targets:
            add(pos, 2, "pickup_fertilizer", compatible)
    for species in sorted(needs_species):
        compatible = [index for index in all_units
                      if state.farmer_inventory(index).get(species, 0) <= 0]
        for pos in shed_targets:
            add(pos, 1, "pickup_" + species.lower(), compatible)
    return _sort_tasks(tasks)


def _behavior_context(state):
    """P0: resolve the three graph-mined behavioral knobs for this turn.

    Returns a dict of pre-computed booleans so the per-unit hot path only does
    cheap dict lookups. Every key is False unless the ``behavioral_search`` layer
    is explicitly enabled via strategy.json / temporary_overrides -- so the
    production default (layer OFF) never enters any override branch and stays
    byte-identical to the pre-P0 agent. See EXPERIMENT_HISTORY §16.19 / P0 handoff.
    """
    p = _strategy.params(_strategy.L_BEHAVIORAL_SEARCH)
    on = _strategy.is_enabled(_strategy.L_BEHAVIORAL_SEARCH)
    day = int(state.day)
    herd = len(state.animal_structures())
    return {
        "on": on,
        "open_care": on and bool(p.get("open_care", False))
        and day <= int(p.get("open_care_day", 1)),
        "early_wheat": on and bool(p.get("early_wheat_procure", False))
        and day <= int(p.get("early_wheat_day", 3)),
        "herd_rebalance": on and bool(p.get("large_herd_rebalance", False))
        and herd >= int(p.get("large_herd_threshold", 12)),
        "herd": herd,
    }


def _sort_tasks(tasks):
    return sorted(tasks, key=lambda task: int(task.get("seq", 0)))


def _stick_bonus():
    try:
        return max(0, int(_strategy.params(_strategy.L_ASSIGNMENT_PREFER).get(
            "stick_bonus", 8)))
    except (TypeError, ValueError):
        return 8


def _assign_with_key_preference(units, ordered_tasks, assign_state, state,
                                mode, zone_params):
    """Q59: one Hungarian per turn; prefer last (x, y, kind) in the cost."""
    n = len(units)
    current_quads = tuple(state.farm.get("unlocked_quadrants", ["NW"]))
    prev_day = assign_state.get("day", -1)
    prev_keys = assign_state.get("task_keys")
    if prev_day != state.day or not isinstance(prev_keys, list) or len(prev_keys) != n:
        prev_keys = None
    bonus = _stick_bonus()

    def cost_fn(i, j):
        if mode == "zone" and zone_params is not None:
            base = zone_task_cost(
                i, units[i], ordered_tasks[j],
                zone_params["home_quadrants"], zone_params["quadrant_of"],
                zone_params["zone_penalty"], zone_params["shed_penalty"])
        else:
            base = task_cost(i, units[i], ordered_tasks[j])
        if prev_keys is None:
            return base
        key = _task_key(ordered_tasks[j])
        if key is not None and prev_keys[i] == key:
            return base - bonus
        return base

    assignment = hungarian_assignment(units, ordered_tasks, cost_fn=cost_fn)
    assign_state["task_keys"] = _keys_from_assignment(ordered_tasks, assignment)
    assign_state["assignment"] = list(assignment)
    assign_state["day"] = state.day
    assign_state["quadrants"] = current_quads
    return assignment


def build_turn_actions(state, plan, routing_mode=None, missions=None,
                       assign_state=None):
    """One action per unit (index 0 = farmer, 1+ = hands).

    `claimed` is threaded through so units pick DISTINCT targets: the router is
    greedy-nearest, and without it all 9 actors converge on the same tile every
    turn and the crew does one farmer's worth of work.

    ``assign_state``: Q59 ``assignment_prefer`` keeps per-turn Hungarian with
    a key-continuity cost bonus. Q58/Q57 skip-Hungarian paths stay archived OFF.
    """
    units = state.unit_positions()
    if not isinstance(plan, dict) or not plan:
        return [["PASS"] for _pos in units]
    claimed = set()
    acted = set()
    budget = _plant_budget(state)
    placed = max(1, _placed_animal_count(state))
    configured_pickup_batch = plan.get("feed_pickup_batch")
    pickup_batch = (int(configured_pickup_batch)
                    if configured_pickup_batch is not None else
                    max(1, (placed + max(1, len(units)) - 1) // max(1, len(units))))
    # P0: resolve behavioral-search knobs once per turn (cheap; all False unless
    # the behavioral_search layer is enabled).
    behavior = _behavior_context(state)
    mode = routing_mode or plan.get("routing_mode") or strategy_routing_mode()
    tasks = [] if mode == "legacy" else _routing_tasks(state, plan, budget, behavior)
    zone_params = None
    if mode == "zone":
        rp = route_zone_params()
        unlocked = state.farm.get("unlocked_quadrants", ["NW"])
        zone_params = {
            "home_quadrants": [unit_home_quadrant(i, unlocked)
                               for i in range(len(units))],
            "quadrant_of": state.quadrant_of,
            "zone_penalty": int(rp.get("zone_penalty", 6)),
            "shed_penalty": int(rp.get("shed_penalty", 4)),
        }
    ordered_tasks = _sort_tasks(tasks)
    if assign_state is not None and mode != "legacy":
        if _strategy.is_enabled(_strategy.L_ASSIGNMENT_PREFER):
            assignment = _assign_with_key_preference(
                units, ordered_tasks, assign_state, state, mode, zone_params)
        elif _strategy.is_enabled(_strategy.L_ASSIGNMENT_KEYS):
            assignment = _maintain_assignment_by_key(
                units, ordered_tasks, assign_state, state, mode, zone_params)
        elif _strategy.is_enabled(_strategy.L_ASSIGNMENT_CACHE):
            assignment = _maintain_assignment(
                units, ordered_tasks, assign_state, state, mode, zone_params)
        else:
            assignment = assign(units, ordered_tasks, mode, zone_params)
            assignment = _apply_mission_stick(
                units, ordered_tasks, assignment, missions)
    else:
        assignment = ([None] * len(units) if mode == "legacy"
                      else assign(units, ordered_tasks, mode, zone_params))
        assignment = _apply_mission_stick(units, ordered_tasks, assignment, missions)
    if isinstance(missions, list):
        missions[:] = _record_missions(ordered_tasks, assignment)
    pickup_remaining = ({"WHEAT": int(state.shed().get("WHEAT", 0) or 0)}
                        if plan.get("shared_pickup_budget") else None)
    actions = []
    for idx, pos in enumerate(units):
        action = _unit_action(
            pos, state, plan, claimed, budget, idx,
            ordered_tasks[assignment[idx]] if assignment[idx] is not None else None,
            acted, pickup_batch, behavior, pickup_remaining
        )
        if (pickup_remaining is not None and len(action) >= 3
                and action[:2] == ["PICKUP", "WHEAT"]):
            pickup_remaining["WHEAT"] = max(
                0, int(pickup_remaining.get("WHEAT", 0)) - int(action[2])
            )
        actions.append(action)
    return actions

def _animal_in_place(pos, state, plan, unit_idx=0, pickup_batch=1, behavior=None,
                     pickup_remaining=None):
    if not plan.get("enable_animals"):
        return None
    x, y = pos
    t = state.tile(x, y)
    inv = state.farmer_inventory(unit_idx)
    # An animal may occupy a shed-access tile. Service it before treating the
    # position as a generic depot, otherwise it can never be fed.
    if isinstance(t, dict) and t.get("kind") in ("COOP", "PASTURE"):
        if t.get("animal") is None:
            for species, structure in ANIMALS.items():
                if structure == t.get("kind") and state.animals_in_backpack(species, unit_idx) > 0:
                    return ["PLACE", species]
        elif t.get("yield_units", 0) > 0:
            return ["HARVEST"]
        elif not t.get("fed_today", False) and inv.get("WHEAT", 0) > 0:
            return ["FEED"]
        elif t.get("fed_today", False) and not t.get("cared_today", False):
            return ["CARE"]
        elif t.get("fed_today", False) and t.get("fertilizer_available", False):
            return ["COLLECT_FERTILIZER"]

    # On a shed-access tile, pull what the animal loop needs into the backpack.
    #    BUY_ANIMAL deposits the animal in private['shed']; FEED wants WHEAT from
    #    the backpack -- both must be PICKUP'd here before PLACE/FEED can fire.
    if state.is_shed_access(x, y):
        # Empty structures may still need an animal from the shed (non-book
        # fallback).  Pick a species whose structure matches an empty tile.
        for species in ("COW", "SHEEP", "GOOSE"):
            if inv.get(species, 0) == 0 and state.shed().get(species, 0) > 0:
                return ["PICKUP", species, 1]
        stock = (int(pickup_remaining.get("WHEAT", 0))
                 if pickup_remaining is not None
                 else int(state.shed().get("WHEAT", 0)))
        if inv.get("WHEAT", 0) == 0 and stock > 0:
            n = min(stock, max(1, int(pickup_batch)))
            return ["PICKUP", "WHEAT", n]
        return None
    # 1) On an animal structure tile: place / tend.
    if not (isinstance(t, dict) and t.get("kind") in ("COOP", "PASTURE")):
        return None
    # empty structure + animal in backpack -> PLACE
    if t.get("animal") is None:
        for species, structure in ANIMALS.items():
            if structure == t.get("kind") and state.animals_in_backpack(species, unit_idx) > 0:
                return ["PLACE", species]
        return None
    # occupied: harvest product, feed, care, collect fertilizer (priority order)
    if t.get("yield_units", 0) > 0:
        return ["HARVEST"]
    if not t.get("fed_today", False):
        if state.farmer_inventory(unit_idx).get("WHEAT", 0) > 0:
            return ["FEED"]
        return None  # no WHEAT in backpack -> movement layer routes to shed
    if not t.get("cared_today", False):
        return ["CARE"]
    if t.get("fertilizer_available", False):
        # P0 axis 2 (early_wheat_procure): on the opening days the winner buys
        # WHEAT product instead of only collecting fertilizer. Swap the
        # COLLECT_FERTILIZER action for BUY_PRODUCT WHEAT when the shed still has
        # room. Guarded by the behavioral_search layer; unchanged otherwise.
        if ((behavior and behavior.get("early_wheat"))
                or plan.get("early_wheat_topup")) and \
                state.shed().get("WHEAT", 0) > 0 and \
                sum(int(v) for v in state.shed().values()) < SHED_CAPACITY:
            return ["BUY_PRODUCT", "WHEAT", 1]
        return ["COLLECT_FERTILIZER"]
    return None


def _placed_animal_count(state):
    return sum(1 for (_x, _y, tile) in state.animal_structures()
               if tile.get("animal"))


def _animal_urgent(tile):
    return (tile.get("animal") and not tile.get("fed_today", False)
            and int(tile.get("consecutive_unfed", 0)) >= 1)


def _nearest_animal_task(pos, state, plan, claimed=None, unit_idx=0,
                         urgent_only=False):
    """Route the unit to build / place / tend the animal structure.

    Returns a target tile, or None if there is nothing animal-related to do this
    turn. Crop tasks always outrank this (see _nearest_task), so the 3500
    baseline is protected.
    """
    if not plan.get("enable_animals"):
        return None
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
    inv = state.farmer_inventory(unit_idx)
    actionable = []
    needs_wheat = False
    for sx, sy, st in structs:
        if claimed and (sx, sy) in claimed:
            continue
        if urgent_only and not _animal_urgent(st):
            continue
        if st.get("animal") is None:
            if urgent_only:
                continue
            for species, structure in ANIMALS.items():
                if structure == st.get("kind") and inv.get(species, 0) > 0:
                    actionable.append((sx, sy))
                    break
            continue
        if st.get("yield_units", 0) > 0:
            actionable.append((sx, sy))
        elif not st.get("fed_today", False):
            if inv.get("WHEAT", 0) > 0:
                actionable.append((sx, sy))
            elif state.shed().get("WHEAT", 0) > 0:
                needs_wheat = True
        elif not st.get("cared_today", False) or st.get("fertilizer_available", False):
            actionable.append((sx, sy))
    target = _nearest(pos, actionable, claimed)
    if target is not None:
        return target
    if needs_wheat:
        return _nearest(pos, state.shed_access_tiles(), claimed)
    return None
