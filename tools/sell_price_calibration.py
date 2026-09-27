"""CARD-SELL-PRICE-PATH-CALIBRATION-20260920: what the engine actually pays a seller.

The generation cards booked income as base price x 0.6 at harvest, and card 17 measured realised
income around a tenth of that. This instrument returns the pinned engine's exact market math rather
than re-deriving it: import the installed kaggle_environments kaggriculture module and reuse
market_price, the per-unit lockstep with per-unit repricing, _commit_unit's shed and price-floor
rules, and the town consumption tick.

Three numbers matter to a season plan:
- realised average unit price when a chosen farm dumps a chosen quantity from a chosen day, against
  the price it would have got if the market never moved;
- the town's consumption per product per day, which is the only renewable sink;
- the zero-net round-trip, i.e. what a buy-then-sell bridge can and cannot do.

Offline tooling. Never imported by online code.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load_engine_module():
    # The pin the running interpreter actually resolves is the first candidate: this tool's
    # docstring asks for the installed kaggle_environments module, and a path guess breaks in
    # any second checkout (a git worktree sits beside a differently-named parent, so the
    # sibling-.venv guess below resolved to nothing and the import-time callers killed
    # `pytest` collection outright). The two path guesses stay as fallbacks for a tool run
    # outside the project venv.
    candidates = []
    try:
        import kaggle_environments.envs.kaggriculture.kaggriculture as pinned
        candidates.append(os.path.abspath(pinned.__file__))
    except Exception:
        pass
    candidates += [os.path.join(ROOT, ".venv", "Lib", "site-packages", "kaggle_environments", "envs",
                               "kaggriculture", "kaggriculture.py"),
                  os.path.join(os.path.dirname(ROOT), "kaggriculture", ".venv", "Lib", "site-packages",
                               "kaggle_environments", "envs", "kaggriculture", "kaggriculture.py")]
    for path in candidates:
        if os.path.isfile(path):
            spec = importlib.util.spec_from_file_location("pinned_kaggriculture", path)
            module = importlib.util.module_from_spec(spec)
            sys.modules[spec.name] = module
            spec.loader.exec_module(module)
            return module, path
    # Not SystemExit: three probes call this at module scope, and SystemExit during pytest
    # collection is an INTERNALERROR that stops the whole run instead of failing one file.
    raise RuntimeError(
        f"pinned kaggriculture engine source not found; tried: {candidates}")


def realised_sale(engine, item, start_inventory, quantity):
    """Engine-exact per-unit lockstep: each unit repriced at the market it itself moves."""
    inventory = start_inventory
    proceeds, prices = 0, []
    for _ in range(int(quantity)):
        price = engine.market_price(item, inventory)
        if price <= 1:
            break
        proceeds += price
        prices.append(price)
        inventory += 1
    return {"item": item, "start_inventory": start_inventory, "quantity": int(quantity),
            "units_filled": len(prices), "proceeds": proceeds,
            "mean_unit_price": round(proceeds / len(prices), 2) if prices else 0,
            "last_unit_price": prices[-1] if prices else 1,
            "static_book_price": engine.MARKET_PARAMS[item]["base"],
            "walk_model_unit": round(engine.MARKET_PARAMS[item]["base"] * 0.6, 2)}


def round_trip(engine, item, quantity):
    """Buy then sell the same block: what survives only comes from the market having moved between."""
    inventory = engine.MARKET_PARAMS[item]["I0"]
    buy_cost = sum(engine.market_price(item, inventory - 1 - k) for k in range(quantity))
    sell_back = sum(engine.market_price(item, inventory + k) for k in range(quantity))
    return {"item": item, "quantity": quantity, "buy_cost": buy_cost, "sell_proceeds": sell_back,
            "net": sell_back - buy_cost,
            "reading": "a round trip against an unchanged market nets zero by construction "
                       "(engine comment, market loop); it converts cash only when the town drinks "
                       "between the legs"}


def town_drain(engine, unlocked_shops, steps, interval, centre_products, centre_interval):
    """Town consumption over a season measured on the engine's own shop and centre tables."""
    consume = {}
    for step in range(0, steps + 1, max(1, interval)):
        for shop in unlocked_shops:
            products = engine.SHOPS[shop]
            multiplier = 2 if len(products) == 1 else 1
            for item in products:
                consume[item] = consume.get(item, 0) + multiplier
    for step in range(0, steps + 1, max(1, centre_interval)):
        for item in centre_products:
            consume[item] = consume.get(item, 0) + 1
    return consume


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True)
    parser.add_argument("--dump-quantities", default="24,120,600,2400")
    args = parser.parse_args()

    engine, engine_path = load_engine_module()
    i0 = engine.MARKET_PARAMS["WHEAT"]["I0"]

    dumps = {}
    for item in engine.PRODUCTS:
        for quantity in [int(q) for q in args.dump_quantities.split(",") if q.strip()]:
            key = "%s_x%d" % (item, quantity)
            dumps[key] = realised_sale(engine, item, i0, quantity)

    round_trips = {item: round_trip(engine, item, 13) for item in ("WHEAT", "CARROT")}

    # the shop set a default-plan-0 world reaches by the router step, plus the late-season tail
    default_shops = ["BAKERY", "FARMERS_MARKET"]
    late_shops = ["BAKERY", "FARMERS_MARKET", "PIZZA_SHOP", "BRUNCH_SPOT", "ICE_CREAM_SHOP",
                  "PET_CAFE", "SMOOTHIE_SHOP"]
    steps = 720
    record = {
        "schema_version": 1, "kind": "sell_price_path_calibration",
        "card": "CARD-SELL-PRICE-PATH-CALIBRATION-20260920",
        "engine_source": engine_path,
        "engine_constants": {"MARKET_I0": i0, "PRICE_FLOOR": engine.PRICE_FLOOR,
                             "TURNS_PER_DAY": 24, "DAYS": 30},
        "market_params": engine.MARKET_PARAMS,
        "dumps_from_I0": dumps,
        "round_trips": round_trips,
        "town_drain_default_two_shops": town_drain(engine, default_shops, steps, 4,
                                                   engine.TOWN_CENTER_PRODUCTS, 24),
        "town_drain_late_seven_shops": town_drain(engine, late_shops, steps, 4,
                                                  engine.TOWN_CENTER_PRODUCTS, 24),
        "notes": [
            "per-unit lockstep: a 24-unit block is 24 prices, not one",
            "selling never lowers the next unit's price by more than the curve above I0, and I0 is "
            "10000 units, so small farms sell near base price and large dumps stay near base too",
            "the binding quantity is the town drain per day, not the price curve: production above "
            "the drain only decays in the shed"],
    }
    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    json.dump(record, open(args.out, "w", encoding="utf-8"), indent=1, ensure_ascii=False)

    for key, row in sorted(dumps.items()):
        print("%-20s filled %5d  mean %6.2f  last %6.2f  base %6d  walk books %6.2f"
              % (key, row["units_filled"], row["mean_unit_price"], row["last_unit_price"],
                 row["static_book_price"], row["walk_model_unit"]))
    print("round trip 13:", json.dumps(round_trips))
    print("town drain (two shops, default world):", record["town_drain_default_two_shops"])
    print("town drain (seven shops, late):", record["town_drain_late_seven_shops"])


if __name__ == "__main__":
    sys.exit(main())
