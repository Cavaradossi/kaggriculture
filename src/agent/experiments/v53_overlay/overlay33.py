"""Card 33: V53 parent plus at most one registered order-addition overlay.

Parent: frozen V53 bytes (.research/currentgen_matrix_pack/v53_main.py, sha256
20fe549dd4573b9fd1dfb32a1782c205fa74f0edfdfd6cbe935079533e0a9d0e, third-party
public package used as in-slot promotion control per card 32 R1).
Overlay edits only the emitted action dict; market lists are appended, never
truncated (ten-order guard). Cash-window facts come from the 07:13Z stage-0
census (.research/v53_overlay_census.json): V53 holds >=2400 cash only during
steps 0-1 (3000 start, 25 by day 1) and leaves 97.5% of order slots open.

Mutations (registered in
src/agent/experiments/prereg/v53_overlay_delta_20260921.json):
  N1  - append one BUY_LAND at step 0 (front-load expansion into the opening
        capital before the package commits it elsewhere);
  N2  - from day 8, when STRAWBERRY held >= 12 and price >= 2 and no strawberry
        SELL is already emitted this turn, append SELL STRAWBERRY min(6, held)
        (card 31 M4 transferred to the resolved promotion-control parent).
"""

import copy
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PARENT_PATH = ROOT / ".research/currentgen_matrix_pack/v53_main.py"
TURNS_PER_DAY = 24
MAX_ORDERS = 10

_parent = None


def load_parent():
    global _parent
    if _parent is None:
        spec = importlib.util.spec_from_file_location("card33_parent", str(PARENT_PATH))
        module = importlib.util.module_from_spec(spec)
        sys.modules["card33_parent"] = module
        spec.loader.exec_module(module)
        _parent = module
    return _parent


class Overlay33:
    def __init__(self, mutation):
        self.mutation = mutation
        self.parent = load_parent()
        self.census = {"land_adds": 0, "sell_adds": 0, "skips_order_cap": 0}
        self._land_done = set()

    def __call__(self, observation, configuration=None):
        step = int(observation["step"])
        player = int(observation["player"])
        action = copy.deepcopy(self.parent.agent(observation, configuration))
        if self.mutation == "identity":
            return action
        market = action.get("market") or []
        if len(market) >= MAX_ORDERS:
            self.census["skips_order_cap"] += 1
            return action
        money = int(observation["farms"][player]["money"])
        if self.mutation == "N1" and step == 0 and money >= 2400 and player not in self._land_done:
            market = market + [["BUY_LAND"]]
            self._land_done.add(player)
            self.census["land_adds"] += 1
        elif self.mutation == "N2" and step // TURNS_PER_DAY >= 8:
            private = observation["private"]
            held = int(private["shed"].get("STRAWBERRY", 0)) + sum(
                int(inv.get("STRAWBERRY", 0)) for inv in private["inventories"])
            price = int(observation["market"]["prices"].get("STRAWBERRY", 0))
            already = any(order and order[0] == "SELL" and len(order) > 1
                          and order[1] == "STRAWBERRY" for order in market)
            if held >= 12 and price >= 2 and not already:
                market = market + [["SELL", "STRAWBERRY", min(6, held)]]
                self.census["sell_adds"] += 1
        action["market"] = market
        return action


def make_agent(mutation):
    return Overlay33(mutation)
