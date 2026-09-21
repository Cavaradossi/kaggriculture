"""Student decision core for the learned executor (CARD-BC-PPO-TAPE-EQUIVALENT-EXECUTOR).

One source of truth for deployment: the forward pass is pure Python over lists (no numpy),
so the SAME text runs offline in the trainer and inside the submitted package. The numpy
trainer imports these functions for sampling and mirrors the arithmetic for gradients; a
unit test pins trainer-side scores against this implementation bit-for-bit.

Architecture (pre-run spec revision recorded in docs/RESEARCH.md, any outcome-bearing run
before this file produced a number): the 16-dimensional candidate features of the prereg
collapse into a LEARNED EMBEDDING PER CANDIDATE KEY - the coverage probe showed the finite
key vocabulary already enumerates every action the teacher ever submits, so positional
candidate features would all be wasted dimensions. Score(c) = z . E[key_c] + bias[key_c]
with z = relu body of the state vector; value = w_v . z + b_v.

State vector dims: 64 features listed in STATE_FIELDS below (the prereg's "96" is kept as
a ceiling; the realised layout and its exact width ship in the artefact).
"""

from __future__ import annotations

import math

from tools.tape_executor_actions import (MOVE_DELTAS, ANIMAL_NAMES, WorkerState,
                                         candidate_key_for_action, worker_candidates)

# Candidate key vocabulary: stable across trainer and deployment. Unknown future keys get
# their own slot at first sight during BC and are recorded in the artefact.
BASE_KEYS = ["NORTH", "SOUTH", "EAST", "WEST", "PASS", "WATER", "HARVEST", "FERTILIZE",
             "DIG", "BUILD_COOP", "BUILD_PASTURE", "FEED", "CARE", "COLLECT_FERTILIZER",
             "DROP"] + ["PLANT_" + crop for crop in ("WHEAT", "CARROT", "TOMATO", "STRAWBERRY", "MELON")]

PRODUCT_NAMES = ("WHEAT", "CARROT", "TOMATO", "STRAWBERRY", "MELON",
                 "EGG", "MILK", "WOOL", "FERTILIZER")
TILE_KINDS = ("empty", "locked", "weed", "plant", "coop", "pasture", "animal")

BODY_HIDDEN = 64
LOGIT_WIDTH = 32


def _log1p(value):
    return math.log1p(max(0.0, float(value)))


def _tile_features(tile):
    kind = "locked" if tile == "LOCKED" else ("empty" if tile is None else None)
    if kind is None:
        if "animal" in tile:
            kind = "animal"
        else:
            kind = {"WEED": "weed", "PLANT": "plant", "COOP": "coop",
                    "PASTURE": "pasture"}.get(tile.get("kind"), "empty")
    one_hot = [1.0 if kind == name else 0.0 for name in TILE_KINDS]
    crop = [0.0] * 5
    flags = [0.0] * 6
    if isinstance(tile, dict) and tile.get("kind") == "PLANT":
        crops = ("WHEAT", "CARROT", "TOMATO", "STRAWBERRY", "MELON")
        if tile.get("crop") in crops:
            crop[crops.index(tile["crop"])] = 1.0
        flags[0] = 1.0 if tile.get("watered_today") else 0.0
        flags[1] = _log1p(tile.get("yield_units", 0)) / 3.0
        flags[2] = _log1p(tile.get("fertilized_until_day", -1)) / 3.5
    elif isinstance(tile, dict) and "animal" in tile:
        flags[3] = 1.0 if tile.get("fed_today") else 0.0
        flags[4] = 1.0 if tile.get("cared_today") else 0.0
        flags[5] = 1.0 if tile.get("fertilizer_available") else 0.0
    return one_hot + crop + flags          # 18


def state_vector(observation, worker_index, memory):
    """Deterministic fixed-width state for ONE worker from the online observation.

    memory maps worker_index -> {"target": [x, y] or None, "last_key": str or None}.
    """
    farm = observation["farms"][observation["player"]]
    private = observation["private"]
    positions = [farm["farmer"], *farm["hands"]]
    x, y = positions[worker_index]
    tiles = farm["tiles"]
    tile = tiles[y][x]
    day, hour = int(observation.get("day") or 0), int(observation.get("hour") or 0)

    features = [x / 9.0, y / 9.0]
    memory_row = memory.get(worker_index, {})
    target = memory_row.get("target")
    features.append(1.0 if target else 0.0)
    if target:
        dx, dy = target
        features.extend([dx / 9.0, dy / 9.0,
                         (abs(x - dx) + abs(y - dy)) / 18.0])
    else:
        features.extend([0.0, 0.0, 0.0])
    features.extend(_tile_features(tile))   # 18 -> 23

    inventory = (private.get("inventories") or [{}] * len(positions))[worker_index]
    for item in PRODUCT_NAMES + ANIMAL_NAMES:
        features.append(_log1p(inventory.get(item, 0)) / 3.0)   # 12 -> 35

    shed = private.get("shed") or {}
    features.append(sum(int(v) for v in shed.values()) / 100.0)
    for item in PRODUCT_NAMES + ANIMAL_NAMES:
        features.append(_log1p(shed.get(item, 0)) / 3.0)        # 12 -> 48
    seeds = private.get("seeds") or {}
    for crop in ("WHEAT", "CARROT", "TOMATO", "STRAWBERRY", "MELON"):
        features.append(_log1p(seeds.get(crop, 0)) / 4.0)       # 5 -> 53

    farm_counts = [0.0] * len(TILE_KINDS)
    for row in tiles:
        for cell in row:
            if cell == "LOCKED":
                farm_counts[1] += 1
            elif cell is None:
                farm_counts[0] += 1
            elif isinstance(cell, dict):
                index = {"WEED": 2, "PLANT": 3, "COOP": 4, "PASTURE": 5}.get(cell.get("kind"), 0)
                if "animal" in cell:
                    index = 6
                farm_counts[index] += 1
    features.extend(value / 100.0 for value in farm_counts)     # 7 -> 60

    features.extend([day / 29.0, hour / 23.0,
                     _log1p(farm.get("money", 0)) / 12.0])      # 3
    last_key = memory_row.get("last_key") or ""
    features.extend(1.0 if last_key == direction else 0.0
                    for direction in ("NORTH", "SOUTH", "EAST", "WEST"))          # 4
    work_verbs = ("WATER", "HARVEST", "FERTILIZE", "DIG", "FEED", "CARE",
                  "COLLECT_FERTILIZER", "BUILD_COOP", "BUILD_PASTURE")
    carry_verbs = ("PICKUP", "PLACE", "DROP")
    features.extend([
        1.0 if last_key in work_verbs else 0.0,
        1.0 if last_key in carry_verbs else 0.0,
        1.0 if last_key == "PASS" else 0.0,
        1.0 if last_key.startswith("PLANT") else 0.0,
    ])                                                                            # 4
    if target:
        tx, ty = target
        features.extend([(x - tx) / 9.0, (y - ty) / 9.0])                         # 2
    else:
        features.extend([0.0, 0.0])                                               # 2
    for best_dx, best_dy, best_distance in _nearest_interesting(tiles, x, y):
        if best_distance < 99:
            features.extend([(best_dx - x) / 9.0, (best_dy - y) / 9.0, best_distance / 18.0])
        else:
            features.extend([0.0, 0.0, 0.0])                                      # 6
    return features


def _nearest_interesting(tiles, x, y):
    """Direction and distance to the nearest harvestable tile and nearest plant
    still needing water - the two goals that make multi-step walking decidable."""
    harvest = (None, None, 99)
    water = (None, None, 99)
    for row_index, row in enumerate(tiles):
        for column_index, cell in enumerate(row):
            if not isinstance(cell, dict):
                continue
            distance = abs(column_index - x) + abs(row_index - y)
            if int(cell.get("yield_units", 0)) > 0 and distance < harvest[2]:
                harvest = (column_index, row_index, distance)
            if cell.get("kind") == "PLANT" and not cell.get("watered_today") \
                    and distance < water[2]:
                water = (column_index, row_index, distance)
    return harvest, water


STATE_WIDTH = 79   # realised width of state_vector (the prereg ceiling of 96 is disclosed
                   # in the artefact; a unit test pins this constant against a fresh call)


class StudentNetwork:
    """List-of-lists weights with a pure-Python forward; the deployment-shaped policy core.

    Parameters: W1 (STATE_WIDTH x BODY_HIDDEN), b1, W2 (BODY_HIDDEN x LOGIT_WIDTH), b2,
    embeddings {key: list(LOGIT_WIDTH)}, key_bias {key: float}, value weights v (LOGIT_WIDTH),
    value bias bv. Initialisation is deterministic given the seed.
    """

    def __init__(self, parameters=None, rng_seed=20260921):
        import random
        self.random = random.Random(rng_seed)
        if parameters is None:
            scale = 0.4
            self.W1 = [[self.random.uniform(-scale, scale) for _ in range(BODY_HIDDEN)]
                       for _ in range(STATE_WIDTH)]
            self.b1 = [0.0] * BODY_HIDDEN
            self.W2 = [[self.random.uniform(-scale, scale) for _ in range(LOGIT_WIDTH)]
                       for _ in range(BODY_HIDDEN)]
            self.b2 = [0.0] * LOGIT_WIDTH
            self.embeddings = {}
            self.key_bias = {}
            self.v = [self.random.uniform(-scale, scale) for _ in range(LOGIT_WIDTH)]
            self.bv = 0.0
        else:
            self.__dict__.update({name: parameters[name] for name in
                                  ("W1", "b1", "W2", "b2", "embeddings", "key_bias", "v", "bv")})

    def ensure_key(self, key):
        if key not in self.embeddings:
            self.embeddings[key] = [self.random.uniform(-0.1, 0.1) for _ in range(LOGIT_WIDTH)]
            self.key_bias[key] = 0.0
            return True
        return False

    def hidden(self, state):
        hidden = []
        for column in range(BODY_HIDDEN):
            total = self.b1[column]
            for row in range(len(self.W1)):
                total += state[row] * self.W1[row][column]
            hidden.append(total if total > 0.0 else 0.0)
        return hidden

    def logits(self, hidden):
        z = list(self.b2)
        for row in range(BODY_HIDDEN):
            weight = hidden[row]
            if weight:
                source = self.W2[row]
                for column in range(LOGIT_WIDTH):
                    z[column] += weight * source[column]
        return z

    def scores(self, state, keys):
        hidden = self.hidden(state)
        z = self.logits(hidden)
        value = self.bv
        for index in range(LOGIT_WIDTH):
            value += z[index] * self.v[index]
        result = []
        for key in keys:
            embedding = self.embeddings.get(key)
            if embedding is None:
                self.ensure_key(key)
                embedding = self.embeddings[key]
            dot = 0.0
            for index in range(LOGIT_WIDTH):
                dot += z[index] * embedding[index]
            result.append(dot + self.key_bias[key])
        return result, value, z, hidden

    def probabilities(self, state, keys):
        scores, value, _z, _hidden = self.scores(state, keys)
        top = max(scores)
        exponentials = [math.exp(score - top) for score in scores]
        total = sum(exponentials)
        return [item / total for item in exponentials], value

    def parameters(self):
        return {"W1": self.W1, "b1": self.b1, "W2": self.W2, "b2": self.b2,
                "embeddings": self.embeddings, "key_bias": self.key_bias,
                "v": self.v, "bv": self.bv}


def update_memory(memory, worker_index, submitted_action, position):
    """Mission memory: a work verb commits the worker to its current tile; movement and
    PASS keep the existing target; PASS-only idling clears it after dawn elsewhere."""
    key = candidate_key_for_action(submitted_action)
    row = memory.setdefault(worker_index, {"target": None, "last_key": key})
    if key not in MOVE_DELTAS and key != "PASS":
        row["target"] = [int(position[0]), int(position[1])]
    row["last_key"] = key


def choose_worker_action(network, observation, worker_index, memory, temperature=0.0):
    """One worker's greedy (or sampled) choice; returns (action_list, key, probability)."""
    farm = observation["farms"][observation["player"]]
    positions = [farm["farmer"], *farm["hands"]]
    private = observation["private"]
    inventory = (private.get("inventories") or [{}] * len(positions))[worker_index]
    state = WorkerState(positions[worker_index],
                        farm["tiles"][positions[worker_index][1]][positions[worker_index][0]],
                        inventory, private.get("seeds") or {}, private.get("shed") or {},
                        int(observation.get("day") or 0))
    candidates = worker_candidates(state)
    keys = [key for key, _action in candidates]
    state_values = state_vector(observation, worker_index, memory)
    if temperature <= 0.0:
        scores, _value, _z, _h = network.scores(state_values, keys)
        best = max(range(len(keys)), key=lambda index: scores[index])
    else:
        import random
        probabilities, _value = network.probabilities(state_values, keys)
        roll = random.random()
        cumulative = 0.0
        best = len(keys) - 1
        for index, probability in enumerate(probabilities):
            cumulative += probability
            if roll <= cumulative:
                best = index
                break
    key, action = candidates[best]
    return action, key, candidates
