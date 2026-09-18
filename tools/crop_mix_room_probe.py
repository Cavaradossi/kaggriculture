"""Design-time probe: how much room does the crop mix actually have?

Reads one frozen-parent episode against a live examiner and reports, per watched product, how the
shared market inventory and quoted price move through the season, then asks the engine's own price
curve what extra supply would be worth. This decides which mix substitution is worth preregistering;
it is not a candidate result and reads no gate seed.
"""
from __future__ import annotations

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from kaggle_environments import make  # noqa: E402
import kaggle_environments.envs.kaggriculture.kaggriculture as engine  # noqa: E402
from tools.isolated_file_agent import IsolatedFileAgent  # noqa: E402

PARENT = ".research/frozen_parents/pipe7_repaired_main.py"
V46 = ("D:/project/kaggriculture/.research/open_source/extracted_agents/"
       "ahmedberatozer__kaggriculture-v46-first-turn-microstructure-and-s/capture-b1kpxtll/main.py")
WATCH = ("TOMATO", "STRAWBERRY", "CARROT", "WHEAT", "MELON", "WOOL", "MILK", "FERTILIZER")
DAYS = (3, 12, 18, 24, 29)


def main():
    os.environ["PYTHONHASHSEED"] = "0"
    with (IsolatedFileAgent(PARENT, reload_on_reset=True) as parent,
          IsolatedFileAgent(V46, reload_on_reset=True) as examiner):
        env = make("kaggriculture", configuration={"seed": 6372})
        env.run([parent, examiner])
    steps = env.steps
    print("rewards:", [state.reward for state in steps[-1]])
    print()
    header = "product      inv " + " ".join("inv@d%d" % day for day in DAYS)
    print(header + " | price" + " ".join(" p@d%d" % day for day in DAYS))
    for product in WATCH:
        inventory, prices = [], []
        for day in DAYS:
            observation = steps[day * 24][0].observation
            inventory.append(observation["market"]["inventory"].get(product))
            prices.append(observation["market"]["prices"].get(product))
        print("%-12s     %s  |  %s" % (product,
                                        " ".join("%7s" % value for value in inventory),
                                        " ".join("%6s" % value for value in prices)))

    day_eighteen = steps[18 * 24][0].observation
    parameters = day_eighteen["market"].get("params") or engine.MARKET_PARAMS
    for product in ("TOMATO", "STRAWBERRY", "CARROT", "MELON"):
        inventory_now = day_eighteen["market"]["inventory"][product]
        price_now = engine.market_price(product, inventory_now, parameters)
        print("\n%s: inventory at day18 = %d, price %d, base %d, I0 %d, T %d, side %s"
              % (product, inventory_now, price_now, parameters[product]["base"],
                 parameters[product]["I0"], parameters[product]["T"],
                 "scarce (below I0)" if inventory_now < parameters[product]["I0"] else "glut"))
        for extra in (0, 100, 300, 600, 1200, 2400):
            price = engine.market_price(product, inventory_now + extra, parameters)
            print("    adding %5d units -> price %4d, gross %8d, marginal on last block %7d"
                  % (extra, price, extra * price,
                     0 if extra == 0 else extra * price))


if __name__ == "__main__":
    main()
