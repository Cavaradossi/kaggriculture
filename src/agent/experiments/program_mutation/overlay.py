"""Card 31: the frozen parent program plus exactly one named overlay mutation.

Parent is root main.py (shop-router-0909 plan player plus its four reactive
overlays), sha256 118f1ca6 pinned in
src/agent/experiments/prereg/program_overlay_mutation_20260921.json.
The wrapper edits only the emitted action using the live observation: market
orders are appended (never when the ten-order cap would truncate a parent
order), and hand slots the parent left idle may be repurposed. Schema notes
from the 2026-09-21 probe: farm tiles are a farm-local grid where owned cells
are dicts (empty space is None); crop fields are flat on the tile dict; unit
verbs act on the tile the worker stands on.

M1's idle-worker productive opening is conceptually credited to the public
idle-worker family (V54/pipe16); this implementation, its gates, and any
measured increment are ours.
"""

import copy
import importlib.util
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[4]
TURNS_PER_DAY = 24
MAX_ORDERS = 10
WHEAT_MATURE_DAYS = 2  # wheat harvestable two days after planting day

_parent_module = None


def load_parent():
    global _parent_module
    if _parent_module is None:
        spec = importlib.util.spec_from_file_location("card31_parent_entry", str(REPO / "main.py"))
        module = importlib.util.module_from_spec(spec)
        sys.modules["card31_parent_entry"] = module
        spec.loader.exec_module(module)
        _parent_module = module
    return _parent_module


def owned_plants(farm):
    """(x, y, tile) for owned tiles planted with a crop."""
    out = []
    for y, row in enumerate(farm["tiles"]):
        for x, tile in enumerate(row or []):
            if isinstance(tile, dict) and tile.get("kind") == "PLANT":
                out.append((x, y, tile))
    return out


def tile_count(farm):
    return sum(1 for row in farm["tiles"] if row for t in row if isinstance(t, dict))


class OverlayAgent:
    def __init__(self, mutation):
        self.mutation = mutation
        self.parent = load_parent()
        self.census = {"hand_edits": 0, "seed_buys": 0, "land_buys": 0, "hires": 0,
                       "sell_adds": 0, "skips_order_cap": 0}
        self._last = {}
        self._land_paid = {}
        self._hired = {}

    def __call__(self, observation, configuration=None):
        step = int(observation["step"])
        player = int(observation["player"])
        if step <= self._last.get(player, -1):
            self._reset(player)
        self._last[player] = step
        action = copy.deepcopy(self.parent.agent(observation, configuration))
        if self.mutation == "identity":
            return action
        handler = {"M1": self._m1, "M2": self._m2, "M3": self._m3, "M4": self._m4}[self.mutation]
        return handler(action, observation, player, step)

    def _reset(self, player):
        self.census["episodes"] = self.census.get("episodes", 0) + 1
        self._land_paid[player] = 0
        self._hired[player] = 0

    def _bump(self, key, amount=1):
        self.census[key] = self.census.get(key, 0) + amount

    def _money(self, observation, player):
        return int(observation["farms"][player]["money"])

    def _held(self, observation, item):
        private = observation["private"]
        total = int(private["shed"].get(item, 0))
        for inv in private["inventories"]:
            total += int(inv.get(item, 0))
        for seedbag in private.get("seeds", []) or []:
            total += 0  # seeds are not sellable product; counted nowhere
        return total

    def _can_add_order(self, action):
        if len(action.get("market") or []) >= MAX_ORDERS:
            self._bump("skips_order_cap")
            return False
        return True

    # ---- M1: idle hands walk to the nearest planted tile needing water or
    # harvest and service it; days 0-2 only; never touches non-idle slots.
    def _m1(self, action, observation, player, step):
        day = step // TURNS_PER_DAY
        if day > 2:
            return action
        farm = observation["farms"][player]
        positions = [farm["farmer"], *farm["hands"]]
        plants = owned_plants(farm)
        if not plants:
            return action
        hands = list(action.get("hands") or [])
        for worker in range(1, len(positions)):
            work = hands[worker - 1] if worker - 1 < len(hands) else None
            if work and work[0] != "PASS":
                continue  # parent-scheduled work is never overwritten
            x, y = positions[worker]
            target = self._m1_service(action, hands, worker, x, y, plants, day)
            if target is None:
                target = self._m1_walk(action, hands, worker, x, y, plants)
        action["hands"] = hands
        return action

    def _m1_service(self, action, hands, worker, x, y, plants, day):
        for px, py, tile in plants:
            if (px, py) != (x, y):
                continue
            if tile.get("crop") == "WHEAT" and day - int(tile.get("planted_day", 0)) >= WHEAT_MATURE_DAYS:
                hands[worker - 1] = ["HARVEST"]
                self._bump("hand_edits")
                return True
            if not tile.get("watered_today", False):
                hands[worker - 1] = ["WATER"]
                self._bump("hand_edits")
                return True
            return None
        return None

    def _m1_walk(self, action, hands, worker, x, y, plants):
        best = None
        for px, py, tile in plants:
            if (tile.get("crop") == "WHEAT" and (int(tile.get("planted_day", 0)))) is None:
                continue
            needs = (not tile.get("watered_today", False))
            if needs:
                dist = abs(px - x) + abs(py - y)
                if best is None or dist < best[0]:
                    best = (dist, px, py)
        if best is None:
            return False
        _, px, py = best
        if px > x:
            move = "EAST"
        elif px < x:
            move = "WEST"
        elif py > y:
            move = "SOUTH"
        elif py < y:
            move = "NORTH"
        else:
            return False
        hands[worker - 1] = [move]
        self._bump("hand_edits")
        return True

    # ---- M2: buy expansion land early while cash is uncommitted (at most once,
    # before the parent's establishment spending finishes)
    def _m2(self, action, observation, player, step):
        day = step // TURNS_PER_DAY
        if day >= 4 or self._land_paid.get(player, 0) >= 1:
            return action
        if self._money(observation, player) < 2400:
            return action
        farm = observation["farms"][player]
        if tile_count(farm) >= 8:  # already expanded at least once
            return action
        if not self._can_add_order(action):
            return action
        action["market"].append(["BUY_LAND"])
        self._land_paid[player] = 1
        self._bump("land_buys")
        return action

    # ---- M3: one extra hand on day 1 to widen establishment capacity
    def _m3(self, action, observation, player, step):
        day = step // TURNS_PER_DAY
        if day != 1 or self._hired.get(player, 0) >= 1:
            return action
        if self._money(observation, player) < 1600:
            return action
        if not self._can_add_order(action):
            return action
        action["market"].append(["HIRE"])
        self._hired[player] = 1
        self._bump("hires")
        return action

    # ---- M4: advance mid-season strawberry realisation from day 8
    def _m4(self, action, observation, player, step):
        day = step // TURNS_PER_DAY
        if day < 8:
            return action
        held = self._held(observation, "STRAWBERRY")
        if held < 12:
            return action
        price = int(observation["market"]["prices"].get("STRAWBERRY", 0))
        if price < 2:
            return action
        already = any(order and order[0] == "SELL" and len(order) > 1
                      and order[1] == "STRAWBERRY" for order in action.get("market") or [])
        if already or not self._can_add_order(action):
            return action
        action["market"].append(["SELL", "STRAWBERRY", min(6, held)])
        self._bump("sell_adds")
        return action


def make_agent(mutation):
    return OverlayAgent(mutation)
