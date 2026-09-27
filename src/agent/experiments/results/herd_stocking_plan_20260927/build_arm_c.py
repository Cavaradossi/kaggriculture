"""Build arm C (stocking) out of arm A+B by replacing the service loop with a job loop.

Kept as a script rather than an edit so the arm files stay byte-comparable: the only
difference between arms is what this writes, and the diff can be re-created at any time.
"""
import ast
import pathlib

HERE = pathlib.Path(__file__).resolve().parent
SOURCE = HERE / "candidate" / "feed_priority_main.py"
TARGET = HERE / "candidate" / "stock_cows_main.py"

CONSTANTS = """MAX_WALK = 8
WHEAT_PICKED_UP = 6"""

ARM_CONSTANTS = """MAX_WALK = 14
WHEAT_PICKED_UP = 6
WHEAT_FEED_VALUE = 40
STOCK_SPECIES = ("COW",)
ANIMAL_CARRY = 2
SHED_TRIPS_PER_TURN = 2
STOCK_BUY_UNTIL_DAY = 12
STOCK_TARGET_ANIMALS = 26
STOCK_MONEY_FLOOR = 500"""

STATE_FIELDS = """        self.reserve_day = -1
        self.wheat_bought = 0"""

ARM_STATE_FIELDS = """        self.reserve_day = -1
        self.wheat_bought = 0
        self.cows_bought = 0"""

HOOKS = """        subtract_advanced_sales(action, state, step)
        keep_wheat_for_the_herd(action, view, state, step)"""

ARM_HOOKS = """        subtract_advanced_sales(action, state, step)
        keep_market = copy.deepcopy(action)
        try:
            keep_wheat_for_the_herd(action, view, state, step)
            buy_stock_cows(action, view, state, step)
        except Exception:
            action = keep_market
            bump("market_overlay_raised")"""

GUARD = """        keep_original = copy.deepcopy(action)
        try:
            stock_herd(action, view, tape, step)
        except Exception:
            action = keep_original"""

ARM_GUARD = """        keep_original = copy.deepcopy(action)
        try:
            stock_herd(action, view, tape, step)
        except Exception:
            action = keep_original
            bump("service_overlay_raised")"""

OVERLAY = '''
def empty_structures(view, animal):
    """Tiles that are this animal's own structure with nothing standing on them."""
    structure = ANIMAL_SPEC[animal]["structure"]
    return [(x, y) for y, row in enumerate(view.tiles) for x, tile in enumerate(row)
            if isinstance(tile, dict) and tile.get("kind") == structure and "animal" not in tile]


def nearest(jobs, position):
    """Cheapest job by walking distance, jobs given as (payload, position)."""
    return min(jobs, key=lambda job: abs(job[1][0] - position[0]) + abs(job[1][1] - position[1]))


def shed_animals(view):
    return {name: int(view.shed.get(name, 0)) for name in ANIMAL_SPEC}


def standing_herd(view):
    return sum(1 for row in view.tiles for tile in row
               if isinstance(tile, dict) and "animal" in tile)


def shed_pickup(view, worker, shed, stall, owed, wheat):
    """What a worker standing at the shed takes out: an animal to place, else feed."""
    for animal in STOCK_SPECIES:
        if shed[animal] > 0 and stall[animal]:
            return ["PICKUP", animal, min(ANIMAL_CARRY, shed[animal])]
    if int(view.shed.get("WHEAT", 0)) > 0 and (wheat[worker] <= 0
                                               or any(job[0] == "FEED" for job in owed)):
        return ["PICKUP", "WHEAT", min(WHEAT_PICKED_UP, int(view.shed["WHEAT"]))]
    return None


def pick_job(view, worker, owed, taken, wheat, stall, shed, position):
    """The best job this worker can take right now, or None when it owes nothing.

    Value order: put down an animal already carried, because a carried animal produces
    nothing and every day it is not standing costs the milking days left in the season;
    then feed, because an unfed animal leaves after the second missed day; then fill a
    nearly full hold, which stops production at the cap; then care for a fed animal for
    tomorrow's bonus.
    """
    carrying = [(animal, int(view.inventory(worker).get(animal, 0))) for animal in STOCK_SPECIES
                if int(view.inventory(worker).get(animal, 0)) > 0]
    if carrying:
        bump("carries_animal")
        for animal, _ in carrying:
            if stall[animal]:
                places = [(animal, place) for place in stall[animal]]
                return ("PLACE:" + animal, nearest(places, position)[1])
        bump("place_blocked_no_empty_structure")
    feedable = [job for job in owed if job[0] == "FEED" and job[1] not in taken
                and wheat[worker] > 0]
    if feedable:
        return nearest(feedable, position)
    needs_wheat = wheat[worker] <= 0 and any(job[0] == "FEED" for job in owed)
    if needs_wheat or any(shed[animal] > 0 for animal in STOCK_SPECIES):
        return ("SHED", drop_at_shed(view, position))
    for verb in ("HARVEST", "CARE"):
        jobs = [job for job in owed if job[0] == verb and job[1] not in taken]
        if jobs:
            return nearest(jobs, position)
    return None


def stock_herd(action, view, tape, step):
    """Give every worker the plan has finished using a job the animals still owe.

    Only a worker with no planned work left today is re-tasked, and only when the turns
    still in the day cover the walk, so no planned verb is ever moved off its own tile.
    """
    workers = [action.get("farmer") or ["PASS"], *(action.get("hands") or [])]
    idle = [index for index, work in enumerate(workers)
            if index < len(view.positions) and (not work or work[0] == "PASS")]
    if not idle:
        bump("no_idle_worker")
        return
    board_size = len(view.tiles)
    owed = animal_needs(view)
    shed = shed_animals(view)
    stall = {animal: empty_structures(view, animal) for animal in ANIMAL_SPEC}
    turns_left = {}
    wheat = {worker: int(view.inventory(worker).get("WHEAT", 0)) for worker in idle}
    taken = set()
    shed_trips = 0
    for worker in idle:
        if worker not in turns_left:
            turns_left[worker] = free_until_dusk(tape, step, worker)
        turns = turns_left[worker]
        if turns <= 0:
            bump("held_for_plan")
            continue
        position = tuple(view.positions[worker])
        job = pick_job(view, worker, owed, taken, wheat, stall, shed, position)
        if job is None:
            bump("nothing_owed" if owed else "herd_is_full_or_empty")
            continue
        payload, target = job
        distance = abs(target[0] - position[0]) + abs(target[1] - position[1])
        if payload == "SHED":
            if shed_trips >= SHED_TRIPS_PER_TURN:
                bump("held_shed_busy")
                continue
            if view.beside_shed(position):
                order = shed_pickup(view, worker, shed, stall, owed, wheat)
                if order is None:
                    bump("shed_has_nothing_us")
                    continue
                workers[worker] = order
                shed_trips += 1
                if order[1] == "WHEAT":
                    wheat[worker] += order[2]
                    bump("picked_up_wheat")
                else:
                    shed[order[1]] -= order[2]
                    bump("picked_up_animal")
                continue
            if distance > MAX_WALK or turns <= distance:
                bump("held_back_budget")
                continue
            movers = walk_step(position, target, board_size)
            if movers:
                workers[worker] = movers
                shed_trips += 1
                bump("walked_to_shed")
            continue
        if distance == 0:
            if payload.startswith("PLACE:"):
                animal = payload.split(":", 1)[1]
                workers[worker] = ["PLACE", animal]
                stall[animal].remove(target)
                bump("placed_animal")
            else:
                workers[worker] = [payload]
                if payload == "FEED":
                    wheat[worker] -= 1
                bump(payload.lower())
            taken.add(target)
            continue
        if distance > MAX_WALK or turns <= distance:
            bump("held_back_budget")
            continue
        movers = walk_step(position, target, board_size)
        if not movers:
            bump("held_no_move")
            continue
        workers[worker] = movers
        taken.add(target)
        bump("walked_to_animal")
    action["farmer"], action["hands"] = workers[0], workers[1:]


def buy_stock_cows(action, view, state, step):
    """Buy the cows one at a time, and only while none is waiting to be placed.

    A cow yields from the eighth day after it is placed, so an early cow is worth every
    milked day left and a late one is not. Bought animals sit in the shared shed until a
    worker carries one out, and the shed's hundred places are the same places the day's
    produce passes through on its way to being sold: every season that has been run with
    more animals bought than placements made has lost ten times the value of the animals
    in the shed-overflow the engine deletes at dusk. So this buys a single cow, and only
    when the shed is holding none.
    """
    day = step // TURNS_PER_DAY
    if day > STOCK_BUY_UNTIL_DAY or state.cows_bought >= STOCK_TARGET_ANIMALS:
        return
    if sum(shed_animals(view).values()) > 0:
        bump("held_unplaced_in_shed")
        return
    wanted = STOCK_TARGET_ANIMALS - standing_herd(view)
    if wanted <= 0:
        return
    if int(view.prices.get("MILK", 0)) < 3 * WHEAT_FEED_VALUE:
        return
    if len(action["market"]) >= MAX_ORDERS:
        bump("held_no_market_room")
        return
    if view.money - STOCK_MONEY_FLOOR < ANIMAL_SPEC_COST["COW"]:
        bump("held_no_money")
        return
    action["market"].append(["BUY_ANIMAL", "COW", 1])
    state.cows_bought += 1
    bump("bought_cows")

'''

PRICE_TABLE = """ANIMAL_SPEC = {
    "GOOSE": {"structure": "COOP", "max_held": 4},
    "COW": {"structure": "PASTURE", "max_held": 6},
    "SHEEP": {"structure": "PASTURE", "max_held": 6},
}"""

ARM_PRICE_TABLE = """ANIMAL_SPEC = {
    "GOOSE": {"structure": "COOP", "max_held": 4, "cost": 300},
    "COW": {"structure": "PASTURE", "max_held": 6, "cost": 400},
    "SHEEP": {"structure": "PASTURE", "max_held": 6, "cost": 500},
}
ANIMAL_SPEC_COST = {name: spec["cost"] for name, spec in ANIMAL_SPEC.items()}"""


def main():
    text = SOURCE.read_text(encoding="utf-8")
    for old, new in ((CONSTANTS, ARM_CONSTANTS), (STATE_FIELDS, ARM_STATE_FIELDS),
                     (HOOKS, ARM_HOOKS), (GUARD, ARM_GUARD), (PRICE_TABLE, ARM_PRICE_TABLE)):
        assert old in text, old[:40]
        text = text.replace(old, new, 1)
    start = text.index("def stock_herd(")
    helpers = text.index("def herd_size_and_hunger(")
    end = text.index("class Policy:")
    text = text[:start] + OVERLAY.strip("\n") + "\n\n\n" + text[helpers:end] + text[end:]
    TARGET.write_text(text, encoding="utf-8")
    ast.parse(text)
    print("wrote %s: %d lines, PLACE branch %s, buy hook %s"
          % (TARGET.name, len(text.splitlines()),
             '"PLACE:"' in text, "buy_stock_cows(action, view, state, step)" in text))


if __name__ == "__main__":
    main()
