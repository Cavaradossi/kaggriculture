"""CARD-BC-PPO-ATOMIC-SIM-20260922: the deployable half of an atomic policy.

Two things live here and both are shipping-shaped. The feature builder reads only what an agent is
handed at its own turn - no hidden seed, no opponent private inventory, no future shop, no history -
and the forward pass is pure Python over lists with fixed weights, so the latency that gate S0
measures is the code the package would actually run. The trunk is computed once per turn and shared
by every worker slot, which is the only way a pure-Python decoder fits a one-millisecond turn.

Training tensors are built elsewhere: importing torch here would be a contract violation, and the
S0 test asserts torch stays out of this module's import graph.
"""
from __future__ import annotations

import math

PRODUCTS = ["WHEAT", "CARROT", "TOMATO", "STRAWBERRY", "MELON", "EGG", "MILK", "WOOL", "FERTILIZER"]
CROPS = ["WHEAT", "CARROT", "TOMATO", "STRAWBERRY", "MELON"]
ANIMALS = ["GOOSE", "COW", "SHEEP"]
ITEMS = CROPS + ["EGG", "MILK", "WOOL", "FERTILIZER", "GOOSE", "COW", "SHEEP"]
UNIT_VERBS = ["PASS", "NORTH", "SOUTH", "EAST", "WEST", "PICKUP", "DROP", "PLACE", "PLANT",
              "WATER", "HARVEST", "FERTILIZE", "DIG", "BUILD_COOP", "BUILD_PASTURE", "FEED",
              "COLLECT_FERTILIZER", "CARE"]
ORDER_VERBS = ["NONE", "HIRE", "BUY_LAND", "BUY_SEED", "BUY_PRODUCT", "BUY_ANIMAL", "SELL"]
UNIT_COUNT_BUCKETS = [1, 2, 4, 8]
ORDER_QUANTITY_BUCKETS = [1, 2, 5, 10, 20, 40]
# Which verbs actually consume the argument and count heads. The decoder uses this to skip dot
# products it would throw away; training still supervises every head it can label.
UNIT_ARGUMENT_VERBS = ("PICKUP", "DROP", "PLACE", "PLANT")
ORDER_ARGUMENT_VERBS = ("BUY_SEED", "BUY_PRODUCT", "BUY_ANIMAL", "SELL")
SHOPS = ["BAKERY", "BRUNCH_SPOT", "FARMERS_MARKET", "ICE_CREAM_SHOP", "PET_CAFE", "PIZZA_SHOP",
         "SMOOTHIE_SHOP", "YARN_STORE"]
UNIT_HEADS = {"unit_verb": len(UNIT_VERBS), "unit_argument": len(ITEMS),
              "unit_count": len(UNIT_COUNT_BUCKETS)}
# Order heads are stored as one wide matrix over all order slots, so their weight keys carry the
# "order_" prefix; the heads themselves are named by their short, slot-independent role.
ORDER_HEADS = {"verb": len(ORDER_VERBS), "item": len(ITEMS), "quantity": len(ORDER_QUANTITY_BUCKETS)}
# The engine caps market orders at ten per turn and puts no cap on hired hands: _do_hire is bounded
# only by a Fibonacci cost that resets daily, so the hand count is a decision, not a constant. Both
# numbers below are therefore ceilings observed in recorded teacher play, and the corpus tool
# reports how often the teacher reaches them.
ORDER_SLOTS = 10
# Trunk width is not a free choice: the registered budget caps the whole network at 4,096 parameters
# and the registered gate caps a turn at 1.0 ms, and with 13 worker slots and 10 order slots the
# arithmetic below leaves room for ten hidden units. Derived in amendment A1 of the preregistration
# CARD-BC-PPO-ATOMIC-SIM-20260922, which also fixes the slot counts to what the engine allows.
TRUNK = 10
SLOT_WIDTH = 8 + len(PRODUCTS)
GLOBAL_WIDTH = (3 + 5 + len(PRODUCTS) + len(CROPS) + 8 + len(PRODUCTS) * 2 + 1 + len(SHOPS) + 4
                + 14 + 4)
# The entry point plays one of 13 recorded action tapes, chosen by the ordered first two shops and
# swapped near the end. Those thresholds are its constants, copied rather than imported because this
# module is the one that would ship; tests/t0_contract/test_tape_identity.py pins them against main.py.
PLAN_SLOTS = 14
TAPE_ROUTE_STEP = 144
TAPE_FINAL_PLAN_STEP = 648
LAST_STEP = 719
TAPE_PAIR_PLANS = {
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
BOARD = 10
MAX_WORKERS = 13
PARAMETER_CAP = 4096
PARAMETERS = (GLOBAL_WIDTH * TRUNK + TRUNK + SLOT_WIDTH * TRUNK
              + sum(size * TRUNK + size for size in UNIT_HEADS.values())
              + ORDER_SLOTS * sum(size * TRUNK + size for size in ORDER_HEADS.values()))
MACS_PER_TURN = (GLOBAL_WIDTH * TRUNK + MAX_WORKERS * (SLOT_WIDTH * TRUNK
                 + TRUNK * sum(UNIT_HEADS.values())) + TRUNK * ORDER_SLOTS
                 * sum(ORDER_HEADS.values()))
LATENCY_LIMIT_SECONDS = 0.001
EPISODE_LIMIT_SECONDS = 6.0


def argmax(values):
    best, index = values[0], 0
    for position, value in enumerate(values[1:], 1):
        if value > best:
            best, index = value, position
    return index


def _number(value):
    if value is None or isinstance(value, bool):
        return 0.0
    if isinstance(value, (int, float)):
        return float(value)
    return 0.0


def _tile_kind(tile):
    if not isinstance(tile, dict):
        return 0.0
    if tile.get("locked"):
        return 1.0
    if tile.get("weed"):
        return 2.0
    structure = tile.get("structure")
    if structure == "coop":
        return 3.0
    if structure == "pasture":
        return 4.0
    if tile.get("crop"):
        return 5.0
    return 0.0


def tape_plan_slot(observation):
    """Which of the 13 recorded tapes the entry point would be playing, or 13 before its route step.

    The published town list is in unlock order, so the ordered pair is exactly what the entry point
    keys its own choice on. A student over the observation can therefore see the script identity
    without seeing the script.
    """
    observation = observation if isinstance(observation, dict) else {}
    step = int(_number(observation.get("step")))
    shops = ((observation.get("town") or {}).get("unlocked_shops")) or []
    if step >= TAPE_FINAL_PLAN_STEP:
        return 2
    if step < TAPE_ROUTE_STEP:
        return PLAN_SLOTS - 1
    return TAPE_PAIR_PLANS.get(tuple(shops[:2]), 0)


def _farm_view(farm, private=None):
    farm = farm if isinstance(farm, dict) else {}
    private = private if isinstance(private, dict) else {}
    tiles = farm.get("tiles") or []
    counts = [0] * 6
    structures = 0
    for row in tiles:
        for tile in row or []:
            kind = int(_tile_kind(tile))
            counts[kind] += 1
            if isinstance(tile, dict) and tile.get("structure"):
                structures += 1
    shed = private.get("shed") or farm.get("shed") or {}
    hands = farm.get("hands") or []
    positions = [farm.get("farmer") or [0, 0]] + [hand or [0, 0] for hand in hands]
    return {
        "cash": _number(farm.get("money")),
        "shed_units": [_number(shed.get(name)) for name in PRODUCTS],
        "shed_total": sum(_number(shed.get(name)) for name in PRODUCTS),
        "seeds": [_number((private.get("seeds") or farm.get("seeds") or {}).get(name))
                  for name in CROPS],
        "worker_count": max(1, len(positions)),
        "animals": len(farm.get("animals") or []),
        "structures": structures,
        "counts": counts,
        "positions": positions,
        "inventories": private.get("inventories") or [],
        "tiles": tiles,
    }


def global_features(observation, mine, theirs):
    """Shared part of the state: public fields only, fixed order, no history."""
    observation = observation if isinstance(observation, dict) else {}
    market = observation.get("market") or {}
    inventory = market.get("inventory") or {}
    prices = market.get("prices") or {}
    shops = (observation.get("town") or {}).get("unlocked_shops") or []
    counts = mine["counts"]
    farmer = mine["positions"][0]
    features = [
        _number(observation.get("step")) / 719.0,
        _number(observation.get("day")) / 29.0,
        _number(observation.get("hour")) / 23.0,
        mine["cash"] / 3000.0,
        mine["shed_total"] / 100.0,
        mine["worker_count"] / float(MAX_WORKERS),
        mine["animals"] / float(MAX_WORKERS),
        mine["structures"] / 4.0,
        counts[5] / 16.0, counts[1] / 16.0, counts[2] / 16.0, counts[0] / 16.0,
        counts[3] / 16.0, counts[4] / 16.0,
        (farmer[0] if farmer else 0) / float(BOARD - 1),
        (farmer[1] if farmer else 0) / float(BOARD - 1),
    ]
    features += [value / 100.0 for value in mine["shed_units"]]
    features += [value / 50.0 for value in mine["seeds"]]
    features += [prices.get(name, 0) / 300.0 for name in PRODUCTS]
    features += [(inventory.get(name, 0) - 10000) / 1000.0 for name in PRODUCTS]
    features += [len(shops) / 8.0]
    features += [float(shops.count(name)) for name in SHOPS]
    features += [theirs["cash"] / 3000.0, theirs["shed_total"] / 100.0,
                 theirs["worker_count"] / float(MAX_WORKERS), theirs["animals"] / float(MAX_WORKERS)]
    plan = tape_plan_slot(observation)
    features += [1.0 if plan == index else 0.0 for index in range(PLAN_SLOTS)]
    phase = _number(observation.get("step")) / float(LAST_STEP)
    hour_angle = 2.0 * math.pi * _number(observation.get("hour")) / 24.0
    features += [math.sin(math.pi * phase), math.cos(math.pi * phase),
                 math.sin(hour_angle), math.cos(hour_angle)]
    if len(features) != GLOBAL_WIDTH:
        raise AssertionError("feature width drifted: %d built, %d declared" % (
            len(features), GLOBAL_WIDTH))
    return features


def slot_features(mine, slot):
    """What one worker sees from where it stands, which is the only thing that separates slots."""
    positions = mine["positions"]
    if slot >= len(positions):
        return [0.0] * SLOT_WIDTH
    position = positions[slot] or [0, 0]
    x, y = int(position[0]), int(position[1])
    tile = {}
    if 0 <= y < len(mine["tiles"]) and 0 <= x < len(mine["tiles"][y] or []):
        tile = (mine["tiles"][y] or [])[x] or {}
    carried = sum(_number(value) for value in (mine["inventories"][slot] or {}).values()) \
        if slot < len(mine["inventories"]) else 0.0
    pack = (mine["inventories"][slot] or {}) if slot < len(mine["inventories"]) else {}
    return [slot / float(MAX_WORKERS), x / float(BOARD - 1), y / float(BOARD - 1),
            carried / 8.0, _tile_kind(tile) / 5.0,
            1.0 if isinstance(tile, dict) and tile.get("watered") else 0.0,
            _number(tile.get("growth")) / 4.0 if isinstance(tile, dict) else 0.0,
            1.0 if isinstance(tile, dict) and tile.get("fertilized") else 0.0,
            ] + [min(1.0, _number(pack.get(name)) / 8.0) for name in PRODUCTS]


def turn_state(observation):
    """Own and rival farm views plus the shared feature vector, computed once per turn.

    Own shed, seeds and per-worker packs live in the agent's private block; the rival farm only
    exposes what the engine publishes, which is exactly the information boundary a deployed policy
    has to live inside.
    """
    observation = observation if isinstance(observation, dict) else {}
    seats = observation.get("farms") or [{}, {}]
    seat = int(observation.get("player") or 0)
    mine = _farm_view(seats[seat] if seat < len(seats) else {}, observation.get("private"))
    theirs = _farm_view(seats[1 - seat] if 1 - seat < len(seats) else {})
    return mine, theirs, global_features(observation, mine, theirs)


def _linear_slice(rows, biases, values, first_row, count):
    """`count` outputs of a row-major weight matrix, starting at `first_row`.

    Row selection rather than slicing matters on the shipped path: a market slot whose verb is HIRE
    has no use for its item and quantity logits, and skipping those rows is how ten order slots fit
    inside a one-millisecond turn.
    """
    width = len(values)
    out = []
    for row in range(first_row, first_row + count):
        total = biases[row]
        base = row * width
        for column in range(width):
            total += rows[base + column] * values[column]
        out.append(total)
    return out


def _linear(rows, biases, values):
    return _linear_slice(rows, biases, values, 0, len(biases))


def forward_features(base, slot_vectors, weights, gate=False):
    """The same pass over already-built features, which is what training and export are checked on.

    Kept separate from forward_turn so a cloned weight vector can be replayed against a recorded
    corpus row by row without re-running an episode.
    """
    trunk = _linear(weights["trunk_w"], weights["trunk_b"], base)
    trunk = [value if value > 0.0 else 0.0 for value in trunk]
    unit_scores = []
    for features in slot_vectors:
        projection = _linear(weights["slot_w"], [0.0] * TRUNK, features)
        activated = [trunk[column] + projection[column] for column in range(TRUNK)]
        verb = _linear(weights["unit_verb_w"], weights["unit_verb_b"], activated)
        argument_size = len(ITEMS)
        count_size = len(UNIT_COUNT_BUCKETS)
        if gate and UNIT_VERBS[argmax(verb)] not in UNIT_ARGUMENT_VERBS:
            argument = [0.0] * argument_size
            count = [0.0] * count_size
        else:
            argument = _linear(weights["unit_argument_w"], weights["unit_argument_b"], activated)
            count = _linear(weights["unit_count_w"], weights["unit_count_b"], activated)
        unit_scores.append({"unit_verb": verb, "unit_argument": argument, "unit_count": count})
    order_verb = _linear(weights["order_verb_w"], weights["order_verb_b"], trunk)
    item = [0.0] * len(ITEMS) * ORDER_SLOTS
    quantity = [0.0] * len(ORDER_QUANTITY_BUCKETS) * ORDER_SLOTS
    for slot in range(ORDER_SLOTS):
        start = slot * len(ORDER_VERBS)
        chosen = ORDER_VERBS[argmax(order_verb[start:start + len(ORDER_VERBS)])]
        if gate and chosen not in ORDER_ARGUMENT_VERBS:
            continue
        item[slot * len(ITEMS):(slot + 1) * len(ITEMS)] = _linear_slice(
            weights["order_item_w"], weights["order_item_b"], trunk,
            slot * len(ITEMS), len(ITEMS))
        quantity[slot * len(ORDER_QUANTITY_BUCKETS):
                 (slot + 1) * len(ORDER_QUANTITY_BUCKETS)] = _linear_slice(
            weights["order_quantity_w"], weights["order_quantity_b"], trunk,
            slot * len(ORDER_QUANTITY_BUCKETS), len(ORDER_QUANTITY_BUCKETS))
    return unit_scores, {"verb": order_verb, "item": item, "quantity": quantity}


def forward_turn(observation, weights, gate=False):
    """All of a turn's logits from one trunk pass. Returns (per-slot unit scores, order scores).

    `gate=True` is the shipped decoder: it computes only the heads the chosen verbs consume.
    `gate=False` computes every head, which is the reference the training export is checked against
    and the cost an unpruned network would pay.
    """
    mine, _, base = turn_state(observation)
    slots = max(1, min(mine["worker_count"], MAX_WORKERS))
    return forward_features(base, [slot_features(mine, slot) for slot in range(slots)],
                            weights, gate)


def decode_unit(scores):
    verb = UNIT_VERBS[argmax(scores["unit_verb"])]
    if verb in UNIT_ARGUMENT_VERBS:
        return [verb, ITEMS[argmax(scores["unit_argument"])],
               UNIT_COUNT_BUCKETS[argmax(scores["unit_count"])]]
    return [verb]


def decode_orders(scores):
    orders = []
    for slot in range(ORDER_SLOTS):
        verb_start = slot * len(ORDER_VERBS)
        verb = ORDER_VERBS[argmax(scores["verb"][verb_start:verb_start + len(ORDER_VERBS)])]
        if verb == "NONE":
            continue
        if verb in ("HIRE", "BUY_LAND"):
            orders.append([verb])
            continue
        item_start = slot * len(ITEMS)
        quantity_start = slot * len(ORDER_QUANTITY_BUCKETS)
        item = ITEMS[argmax(scores["item"][item_start:item_start + len(ITEMS)])]
        quantity = ORDER_QUANTITY_BUCKETS[argmax(
            scores["quantity"][quantity_start:quantity_start + len(ORDER_QUANTITY_BUCKETS)])]
        orders.append([verb, item, quantity])
    return orders


def act(observation, weights):
    """Engine-shaped action for one turn, and the entry point a cloned policy would ship behind."""
    unit_scores, order_scores = forward_turn(observation, weights, gate=True)
    units = [decode_unit(scores) for scores in unit_scores]
    return {"farmer": units[0], "hands": units[1:], "market": decode_orders(order_scores)}


def random_weights(seed):
    """Deterministic initialisation so the latency probe measures the real call path."""
    import random

    rng = random.Random(seed)
    scale = 1.0 / math.sqrt(GLOBAL_WIDTH)

    def block(rows, columns, factor=1.0):
        return [rng.gauss(0.0, scale * factor) for _ in range(rows * columns)]

    weights = {"trunk_w": block(GLOBAL_WIDTH, TRUNK), "trunk_b": [0.0] * TRUNK,
               "slot_w": block(TRUNK, SLOT_WIDTH)}
    for head, size in UNIT_HEADS.items():
        weights[head + "_w"] = block(size, TRUNK, 0.5)
        weights[head + "_b"] = [0.0] * size
    for head, size in ORDER_HEADS.items():
        weights["order_" + head + "_w"] = block(size * ORDER_SLOTS, TRUNK, 0.5)
        weights["order_" + head + "_b"] = [0.0] * (size * ORDER_SLOTS)
    return weights


def shape_report():
    return {"global_width": GLOBAL_WIDTH, "slot_width": SLOT_WIDTH, "trunk": TRUNK,
            "order_slots": ORDER_SLOTS, "parameters": PARAMETERS, "cap": PARAMETER_CAP,
            "fits_parameter_cap": PARAMETERS <= PARAMETER_CAP,
            "estimated_multiply_adds_per_turn": MACS_PER_TURN,
            "latency_limit_seconds": LATENCY_LIMIT_SECONDS,
            "episode_limit_seconds": EPISODE_LIMIT_SECONDS}
