"""Card 34: the pipe16 line plus one registered sell-reservation overlay delta.

Parent: pipe16 main.py sha256 827ddf2997fa442e80baadebc4cc91ffaeedec1ff333c1fa7d872b0f1d448181
(frozen public chassis; the re-base line). Census (08:08Z, .research/pipe16_overlay_census.json):
day-0 cash ~9 => purchase-side mutations infeasible by construction; open order slots 97.6%;
price>=1.3x base with shed>=8 windows exist ~2.1/game => exactly one triggerable delta.

Mutation P2 (our sale-reservation mechanism family, H5/CARD-MARKET-ORDER-POLICY-LAYER lineage):
once per (item, day), if shed stock >= 8 and price >= 1.3*base for STRAWBERRY (base 120) or
WOOL (base 200), append SELL item min(6, stock) before the chassis decides; never when the
ten-order cap would truncate chassis orders; unit slots untouched.
"""

import copy
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PARENT_PATH = ROOT / ".research/community_chassis_20260921/pipe16/main.py"
TURNS_PER_DAY = 24
MAX_ORDERS = 10
BASE_PRICE = {"STRAWBERRY": 120, "WOOL": 200}

_parent = None


def load_parent():
    global _parent
    if _parent is None:
        spec = importlib.util.spec_from_file_location("card34_parent", str(PARENT_PATH))
        module = importlib.util.module_from_spec(spec)
        sys.modules["card34_parent"] = module
        spec.loader.exec_module(module)
        _parent = module
    return _parent


class Overlay34:
    def __init__(self, mutation):
        self.mutation = mutation
        self.parent = load_parent()
        self.census = {"sell_adds": 0, "skips_order_cap": 0}
        self._last_step = {}
        self._done_today = set()

    def __call__(self, observation, configuration=None):
        step = int(observation["step"])
        player = int(observation["player"])
        last = self._last_step.get(player, -1)
        if step <= last:
            self._done_today.clear()
        self._last_step[player] = step
        action = copy.deepcopy(self.parent.agent(observation, configuration))
        if self.mutation != "P2":
            return action
        market = action.get("market") or []
        if len(market) >= MAX_ORDERS:
            self.census["skips_order_cap"] += 1
            action["market"] = market
            return action
        day = step // TURNS_PER_DAY
        private = observation["private"]
        prices = observation["market"]["prices"]
        for item, base in BASE_PRICE.items():
            if (item, day) in self._done_today:
                continue
            stock = int(private["shed"].get(item, 0))
            price = int(prices.get(item, 0))
            if stock >= 8 and price >= int(1.3 * base):
                market = market + [["SELL", item, min(6, stock)]]
                self._done_today.add((item, day))
                self.census["sell_adds"] += 1
                break
        action["market"] = market
        return action


def make_agent(mutation):
    return Overlay34(mutation)
