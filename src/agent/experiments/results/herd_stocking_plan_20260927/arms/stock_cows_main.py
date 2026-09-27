"""Shop plans with small, observation-based repairs. Python standard library only.

The 13 complete action tapes live in actions.json. This file contains every rule:
choose a plan after two shops, delay weed-blocked work within the current day,
bring some planned sales forward one turn, and liquidate on the final turn.

Sell timing and shed projection follow aurax7's public Reactive Router:
https://www.kaggle.com/code/aurax7/kaggriculture-reactive-router
The shop-pair routes and worker-local, same-day queues were developed here.
"""

import copy
import json
from collections import deque
from pathlib import Path

TURNS_PER_DAY = 24
ROUTE_STEP = 144
FINAL_PLAN_STEP = 648
LAST_STEP = 718
SHED_CAPACITY = 100
MAX_ORDERS = 10
PRODUCTS = (
    "WHEAT", "CARROT", "TOMATO", "STRAWBERRY", "MELON",
    "EGG", "MILK", "WOOL", "FERTILIZER",
)
WEED_BLOCKED_WORK = {"PLANT", "BUILD_COOP", "BUILD_PASTURE"}
ANIMALS = {"GOOSE", "COW", "SHEEP"}

# Keys are the first two shops in their observed order; values index actions.json.
# All other pairs keep plan 0. Plan 1 is the previous yarn-market continuation.
# Plans 3..12 are the ten distinct continuations selected in the latest search.
SHOP_PLANS = {
    ("BAKERY", "YARN_STORE"): 3,
    ("BRUNCH_SPOT", "YARN_STORE"): 4,
    ("FARMERS_MARKET", "YARN_STORE"): 5,
    ("ICE_CREAM_SHOP", "YARN_STORE"): 6,
    ("PET_CAFE", "YARN_STORE"): 5,
    ("PIZZA_SHOP", "YARN_STORE"): 7,
    ("SMOOTHIE_SHOP", "YARN_STORE"): 8,
    ("YARN_STORE", "BAKERY"): 9,
    ("YARN_STORE", "BRUNCH_SPOT"): 9,
    ("YARN_STORE", "FARMERS_MARKET"): 1,
    ("YARN_STORE", "ICE_CREAM_SHOP"): 9,
    ("YARN_STORE", "PET_CAFE"): 10,
    ("YARN_STORE", "PIZZA_SHOP"): 6,
    ("YARN_STORE", "SMOOTHIE_SHOP"): 11,
    ("YARN_STORE", "YARN_STORE"): 12,
}


class FarmView:
    """Only the current own farm, private inventory, and public prices."""

    def __init__(self, observation):
        farm = observation["farms"][observation["player"]]
        private = observation["private"]
        self.money = int(farm["money"])
        self.tiles = farm["tiles"]
        self.positions = [farm["farmer"], *farm["hands"]]
        self.inventories = private["inventories"]
        self.shed = {item: max(0, int(qty)) for item, qty in private["shed"].items()}
        self.prices = observation["market"]["prices"]

    def inventory(self, worker):
        return self.inventories[worker] if worker < len(self.inventories) else {}

    def beside_shed(self, position):
        center = len(self.tiles) // 2
        return position[0] in (center - 1, center) and position[1] in (center - 1, center)


class DayState:
    """Per-player memory; queues expire at dawn and sales expire next turn."""

    def __init__(self):
        self.plan = 0
        self.last_step = -1
        self.day = -1
        self.queues = {}
        self.sale_due_step = -1
        self.advanced_sales = {}
        self.reserve_day = -1
        self.wheat_bought = 0
        self.cows_bought = 0


def repair_weeds(action, view, state, step):
    """Insert DIG without consuming the blocked action; shift only this worker."""
    day = step // TURNS_PER_DAY
    if day != state.day:
        state.day = day
        state.queues.clear()  # Unfinished work never spills into tomorrow.

    workers = [action.get("farmer") or ["PASS"], *(action.get("hands") or [])]
    for worker in range(min(len(workers), len(view.positions))):
        queue = state.queues.setdefault(worker, deque())
        queue.append(list(workers[worker]))
        x, y = view.positions[worker]
        tile = view.tiles[y][x]
        blocked = (queue[0][0] in WEED_BLOCKED_WORK
                   and isinstance(tile, dict) and tile.get("kind") == "WEED")
        workers[worker] = ["DIG"] if blocked else queue.popleft()
    action["farmer"], action["hands"] = workers[0], workers[1:]


def projected_shed(action, view):
    """Estimate stock after this turn's nearby PICKUP, DROP and PLACE actions.

    Preserve worker and inventory order: limited shed capacity can make it matter.
    This is the qualified lightweight estimate, not a full game simulation.
    """
    stock = {item: view.shed.get(item, 0) for item in PRODUCTS}
    stock.update(view.shed)
    total = sum(stock.values())
    workers = [action.get("farmer") or ["PASS"], *(action.get("hands") or [])]
    for worker in range(min(len(workers), len(view.positions))):
        if not view.beside_shed(view.positions[worker]):
            continue
        work = workers[worker]
        operation = work[0] if work else "PASS"
        inventory = view.inventory(worker)
        if operation == "PICKUP" and len(work) >= 2 and work[1] in stock:
            quantity = max(0, int(work[2]) if len(work) >= 3 else 1)
            taken = min(stock[work[1]], quantity)
            stock[work[1]] -= taken
            total -= taken
        elif operation == "DROP":
            for item, held in inventory.items():
                added = min(max(0, int(held)), max(0, SHED_CAPACITY - total))
                if added > 0:
                    stock[item] = stock.get(item, 0) + added
                    total += added
        elif operation == "PLACE" and len(work) >= 2 and work[1] not in ANIMALS:
            item = work[1]
            quantity = max(0, int(work[2]) if len(work) >= 3 else 1)
            added = min(quantity, max(0, int(inventory.get(item, 0))),
                        max(0, SHED_CAPACITY - total))
            if added > 0:
                stock[item] = stock.get(item, 0) + added
                total += added
    return stock


def subtract_advanced_sales(action, state, step):
    """Remove quantities already requested one turn early, retaining order slots."""
    if state.sale_due_step == step:
        remaining = dict(state.advanced_sales)
        for order in action["market"]:
            if order and order[0] == "SELL" and len(order) >= 3:
                item = order[1]
                removed = min(max(0, int(order[2])), remaining.get(item, 0))
                if removed > 0:
                    order[2] = int(order[2]) - removed
                    remaining[item] -= removed
    state.advanced_sales = {}
    state.sale_due_step = -1


def advance_sales(action, view, state, tape, step):
    """Bring eligible sales from our next planned action forward by one turn."""
    next_step = step + 1
    if next_step > LAST_STEP or next_step % 72 == 0 or step % 4 == 0:
        return
    planned = {}
    for order in tape[next_step].get("market") or []:
        if order and order[0] == "SELL" and len(order) >= 3 and order[1] in PRODUCTS:
            item = order[1]
            planned[item] = planned.get(item, 0) + max(0, int(order[2]))
    already_selling = {order[1] for order in action["market"]
                       if order and order[0] == "SELL" and len(order) > 1}
    stock = projected_shed(action, view)
    for item in PRODUCTS:
        if item in ("WHEAT", "FERTILIZER") or item in already_selling:
            continue
        quantity = min(stock.get(item, 0), planned.get(item, 0))
        if quantity <= 0 or int(view.prices.get(item, 0)) < 2:
            continue
        if len(action["market"]) >= MAX_ORDERS:
            break
        action["market"].append(["SELL", item, quantity])
        state.advanced_sales[item] = quantity
    if state.advanced_sales:
        state.sale_due_step = next_step


def liquidate(view):
    """On the last turn, drop reachable inventory and sell the projected shed."""
    workers = [["DROP"] if view.beside_shed(pos) and view.inventory(worker) else ["PASS"]
               for worker, pos in enumerate(view.positions)]
    action = {"farmer": workers[0], "hands": workers[1:], "market": []}
    stock = projected_shed(action, view)
    action["market"] = [["SELL", item, stock[item]] for item in PRODUCTS if stock[item] > 0]
    action["market"].sort(key=lambda order: -int(view.prices.get(order[1], 0)) * order[2])
    return action


# ------------------------------------------------------------------ animal work
# An animal needs one FEED every day or the engine takes it after the second
# consecutive unfed day, one CARE for the yield bonus, and a HARVEST before its
# holding cap stops production. The tapes leave a measured share of unit-turns on
# PASS while animals owe that work, so the rules below spend only those turns.
# Hands and backpacks are cleared at dusk, so nothing here can move tomorrow.

ANIMAL_SPEC = {
    "GOOSE": {"structure": "COOP", "max_held": 4, "cost": 300},
    "COW": {"structure": "PASTURE", "max_held": 6, "cost": 400},
    "SHEEP": {"structure": "PASTURE", "max_held": 6, "cost": 500},
}
ANIMAL_SPEC_COST = {name: spec["cost"] for name, spec in ANIMAL_SPEC.items()}
MOVES = {"EAST": (1, 0), "WEST": (-1, 0), "SOUTH": (0, 1), "NORTH": (0, -1)}
MAX_WALK = 14
WHEAT_PICKED_UP = 6
WHEAT_FEED_VALUE = 40
STOCK_SPECIES = ("COW",)
ANIMAL_CARRY = 2
SHED_TRIPS_PER_TURN = 2
STOCK_BUY_UNTIL_DAY = 12
STOCK_TARGET_ANIMALS = 26
STOCK_MONEY_FLOOR = 500
FEED_RESERVE_HOUR = 18
WHEAT_BOUGHT_PER_SEASON = 240
STOCK_REPORT = {}


def bump(name):
    STOCK_REPORT[name] = STOCK_REPORT.get(name, 0) + 1


def animal_needs(view):
    """(verb, position) for the standing animals that still owe work, best first."""
    unfed, capped, uncared = [], [], []
    for y, row in enumerate(view.tiles):
        for x, tile in enumerate(row):
            if not isinstance(tile, dict) or "animal" not in tile:
                continue
            position = (x, y)
            if not tile.get("fed_today"):
                unfed.append(("FEED", position))
            elif int(tile.get("yield_units", 0)) >= ANIMAL_SPEC[tile["animal"]]["max_held"] - 1:
                capped.append(("HARVEST", position))
            elif not tile.get("cared_today"):
                uncared.append(("CARE", position))
    return unfed + capped + uncared


def free_until_dusk(tape, step, worker):
    """Whether the plan needs this worker again before the day ends.

    A hand is cleared at dusk together with its backpack, so a worker with nothing
    left to do today can be re-tasked without moving any planned work. A worker that
    the plan still wants later is left alone: its next tile verb only works in place.
    """
    day_end = min((step // TURNS_PER_DAY + 1) * TURNS_PER_DAY - 1, LAST_STEP)
    turns = 0
    for index in range(step + 1, day_end + 1):
        row = tape[index]
        if worker == 0:
            work = row.get("farmer")
        else:
            hands = row.get("hands") or []
            work = hands[worker - 1] if worker - 1 < len(hands) else None
        if work and work[0] != "PASS":
            return 0
        turns += 1
    return turns


def walk_step(position, target, board_size):
    """One on-board step that shortens the manhattan distance, or None when already there."""
    dx, dy = target[0] - position[0], target[1] - position[1]
    if not (dx or dy):
        return None
    along_x = "EAST" if dx > 0 else "WEST"
    along_y = "SOUTH" if dy > 0 else "NORTH"
    # Walk the axis we are furthest from first, so one blocked step still makes progress.
    ordered = ((along_x, along_y) if abs(dx) >= abs(dy) else (along_y, along_x))
    for name in ordered:
        if (dx == 0 and name in ("EAST", "WEST")) or (dy == 0 and name in ("SOUTH", "NORTH")):
            continue
        shift = MOVES[name]
        nx, ny = position[0] + shift[0], position[1] + shift[1]
        if 0 <= nx < board_size and 0 <= ny < board_size:
            return [name]
    return None


def drop_at_shed(view, position):
    """The nearest shed access tile, where PICKUP and DROP are legal."""
    center = len(view.tiles) // 2
    access = ((center - 1, center - 1), (center, center - 1),
              (center - 1, center), (center, center))
    return min(access, key=lambda tile: abs(tile[0] - position[0]) + abs(tile[1] - position[1]))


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


def herd_size_and_hunger(view):
    """Standing animals, and how many of them have not eaten today."""
    standing = hungry = 0
    for row in view.tiles:
        for tile in row:
            if isinstance(tile, dict) and "animal" in tile:
                standing += 1
                if not tile.get("fed_today"):
                    hungry += 1
    return standing, hungry


def wheat_in_reach(view):
    held = sum(int(inventory.get("WHEAT", 0)) for inventory in view.inventories)
    return int(view.shed.get("WHEAT", 0)) + held


def keep_wheat_for_the_herd(action, view, state, step):
    """Treat wheat as feed before it is a sale, once a day, for tomorrow's herd.

    One wheat feeds one animal for a day, a fed animal returns a unit of milk, egg or
    wool at several times the wheat price, and an animal that misses two consecutive
    days leaves the farm. The herd eats out of the shed next morning, so the decision
    is taken late in the day: keep one meal per standing animal short of what the shed
    and the backpacks already hold, and buy the rest only while wheat is cheap against
    milk. A season cap keeps this from turning into a wheat hoarding strategy.
    """
    day = step // TURNS_PER_DAY
    if step % TURNS_PER_DAY != FEED_RESERVE_HOUR:
        return
    if state.reserve_day == day:
        return
    state.reserve_day = day
    standing, _ = herd_size_and_hunger(view)
    if standing <= 0:
        return
    short = standing - wheat_in_reach(view)
    if short <= 0:
        bump("shed_already_covers_herd")
        return
    for order in action["market"]:
        if short <= 0:
            break
        if order and order[0] == "SELL" and len(order) > 2 and order[1] == "WHEAT":
            held = min(int(order[2]), short)
            order[2] = int(order[2]) - held
            short -= held
            bump("held_back_wheat_sale")
    price = int(view.prices.get("WHEAT", 0))
    milk = int(view.prices.get("MILK", 0))
    room = WHEAT_BOUGHT_PER_SEASON - state.wheat_bought
    if short > 0 and room > 0 and price > 0 and milk >= 3 * price:
        affordable = max(0, int(view.money * 0.1) // max(1, price))
        quantity = min(short, room, affordable)
        if quantity > 0:
            action["market"].append(["BUY_PRODUCT", "WHEAT", quantity])
            state.wheat_bought += quantity
            bump("bought_wheat_feed")


class Policy:
    def __init__(self, folder):
        self.tapes = json.loads((Path(folder) / "actions.json").read_text())
        if len(self.tapes) != 13 or any(len(tape) != LAST_STEP + 1 for tape in self.tapes):
            raise ValueError("Expected 13 complete, 719-turn action tapes")
        self.players = {}

    def act(self, observation):
        step, player = int(observation["step"]), int(observation["player"])
        state = self.players.get(player)
        if state is None or step <= state.last_step:
            state = self.players[player] = DayState()
        state.last_step = step

        if step == ROUTE_STEP:
            shops = observation["town"]["unlocked_shops"]
            state.plan = SHOP_PLANS.get(tuple(shops[:2]), 0)
        if step == FINAL_PLAN_STEP:
            state.plan = 2

        view = FarmView(observation)
        tape = self.tapes[state.plan]
        action = copy.deepcopy(tape[step])
        repair_weeds(action, view, state, step)
        keep_original = copy.deepcopy(action)
        try:
            stock_herd(action, view, tape, step)
        except Exception:
            action = keep_original
            bump("service_overlay_raised")
        subtract_advanced_sales(action, state, step)
        keep_market = copy.deepcopy(action)
        try:
            keep_wheat_for_the_herd(action, view, state, step)
            buy_stock_cows(action, view, state, step)
        except Exception:
            action = keep_market
            bump("market_overlay_raised")
        advance_sales(action, view, state, tape, step)
        action["market"] = action["market"][:MAX_ORDERS]
        return liquidate(view) if step == LAST_STEP else action


_POLICY = None


def _online_pass_fallback(observation):
    nh = 0
    try:
        if isinstance(observation, dict):
            farms = observation.get("farms") or []
            raw = observation.get("player", 0)
            try:
                player = int(raw or 0)
            except (TypeError, ValueError):
                player = 0
            if isinstance(farms, (list, tuple)) and 0 <= player < len(farms):
                farm = farms[player]
                if isinstance(farm, dict):
                    hands = farm.get("hands") or []
                    if isinstance(hands, (list, tuple)):
                        nh = len(hands)
    except Exception:
        nh = 0
    return {"farmer": ["PASS"], "hands": [["PASS"] for _ in range(nh)], "market": []}


def agent(observation, configuration=None):
    global _POLICY
    try:
        if _POLICY is None:
            # Kaggle's source loader omits __file__, but retains the code filename.
            folder = Path(agent.__code__.co_filename).resolve().parent
            _POLICY = Policy(folder)
        return _POLICY.act(observation)
    except Exception:
        return _online_pass_fallback(observation)
