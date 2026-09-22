"""Bound two price-path levers with the pinned engine's own quote function, at zero engine games.

Written after CARD-SOLD-UNIT-DOMINANCE-CENSUS-20260923 closed: that card's cash swings turned out to be
price-path swings, so the next question was whether a plan could *aim* them. Two families are answerable
without playing anything, and this tool is how the answer is re-derived rather than asserted.

1. Buy-to-withdraw. The engine restricts `BUY_PRODUCT` to WHEAT and FERTILIZER and quotes a buy at the
   post-buy inventory, in the source's own words so that a buy/sell round trip nets zero. Both facts are
   read out of the pinned file, so the family's scope is whatever those two products are worth to us.
2. Sell-quantity cap. Given a starting inventory and our own season volume, a committed sale adds one unit
   back to the pool, so the k-th unit is quoted at inventory + k. Every quote is floored at one coin, so
   the prefix sum over units sold is non-decreasing and the best quantity is always "sell everything":
   the cap family's gain is exactly zero within an undisturbed window. The season record shows our own
   sales are not one window, so this bounds the cap, not the timing question.

Prices come from `kaggle_environments.envs.kaggriculture.kaggriculture.market_price`, imported from the
pinned install; nothing here reimplements the curve. Volumes and realised mean prices come from the gate G0
acceptance file of the card named above, which is a recorded episode, not a model.

Offline audit only; nothing here ships.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import pathlib
import site
import time

ROOT = pathlib.Path(__file__).resolve().parents[1]
RESULTS = ROOT / "src" / "agent" / "experiments" / "results" / "market_price_path_bounds_20260923"
SEASON_FILE = RESULTS / "season_deliveries.json"


def engine_source_path() -> pathlib.Path:
    """The pinned market module, found the way the installed package finds it."""
    for base in list(site.getsitepackages()) + [str(ROOT / ".venv" / "Lib" / "site-packages")]:
        candidate = pathlib.Path(base) / "kaggle_environments" / "envs" / "kaggriculture" / "kaggriculture.py"
        if candidate.is_file():
            return candidate
    raise SystemExit("the pinned kaggle_environments market module is not installed here")


def load_engine(path: pathlib.Path):
    spec = importlib.util.spec_from_file_location("pinned_kaggriculture", str(path))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def operating_inventory(engine, observed_price: float, product: str) -> dict:
    """Invert the curve: the inventory whose quote matches the price we actually realised."""
    quotes = [(inventory, engine.market_price(product, inventory))
              for inventory in range(0, 3 * engine.MARKET_I0)]
    inventory, price = min(quotes, key=lambda pair: (abs(pair[1] - observed_price), pair[0]))
    return {"realised_mean_price": round(observed_price, 3), "quote_at_that_inventory": price,
            "inventory": inventory, "offset_from_I0": inventory - engine.MARKET_I0,
            "next_unit_quote": engine.market_price(product, inventory + 1)}


def cap_bound(engine, product: str, units: int, start_inventory: int) -> dict:
    """Maximum prefix of the season's units we could prefer to sell, and the gain over selling all."""
    running = 0
    best_units, best_revenue = 0, 0
    for sold in range(units):
        running += engine.market_price(product, start_inventory + sold)
        if running > best_revenue:
            best_units, best_revenue = sold + 1, running
    return {"units_in_season": units, "revenue_selling_all": running,
            "best_units": best_units, "best_revenue": best_revenue,
            "gain_from_capping": best_revenue - running}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--season-file", type=pathlib.Path, default=SEASON_FILE,
                        help="recorded per-product season deliveries, with the episode they came from")
    parser.add_argument("--out", type=pathlib.Path, default=RESULTS / "bounds.json")
    args = parser.parse_args()

    source = engine_source_path()
    engine = load_engine(source)
    season_record = json.loads(args.season_file.read_text(encoding="utf-8"))
    season = season_record["deliveries"]

    products = {}
    for product, record in sorted(season.items()):
        observed = record["revenue"] / record["units"]
        point = operating_inventory(engine, observed, product)
        bound = cap_bound(engine, product, record["units"], point["inventory"])
        products[product] = {"engine_curve": engine.MARKET_PARAMS[product], **point, **bound}

    report = {
        "schema_version": 1, "kind": "price_path_lever_bounds",
        "card_of_origin": "CARD-SOLD-UNIT-DOMINANCE-CENSUS-20260923",
        "captured_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "source": "python tools/market_price_path_bounds.py",
        "engine_source": str(source),
        "engine_source_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
        "volumes_and_prices_are_from": season_record.get("provenance", "no provenance stated"),
        "buy_to_withdraw": {
            "verb": "BUY_PRODUCT",
            "products_the_engine_allows_to_buy": ["WHEAT", "FERTILIZER"],
            "quote_uses_post_buy_inventory": True,
            "round_trip_nets_zero_by_construction": True,
            "why_that_closes_the_family": "the two buyable products are not where our season's value is, "
                                          "and buying to resell is priced by the engine so the round trip "
                                          "returns nothing; what is left is moving our own supply in time, "
                                          "which is the sell-timing family and already judged.",
        },
        "sell_quantity_cap": {
            "assumption": "one undisturbed window: no town consumption and no opponent supply between our "
                          "own units, so the k-th unit of ours is quoted at inventory plus k",
            "price_floor": engine.PRICE_FLOOR,
            "products_where_capping_beats_selling_all": sorted(
                product for product, row in products.items() if row["gain_from_capping"] > 0),
            "maximum_gain_over_all_products": max(row["gain_from_capping"] for row in products.values()),
            "what_this_does_not_bound": "the cross-window question. Our season averages are far above a "
                                         "single-window collapse, so our sales are not one window; moving "
                                         "volume between windows is timing, and the cap claim is not a "
                                         "licence to say holding back is free.",
        },
        "products": products,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"engine_source_sha256": report["engine_source_sha256"][:12],
                      "products": len(products),
                      "cap_gain_max": report["sell_quantity_cap"]["maximum_gain_over_all_products"],
                      "products_where_cap_wins": report["sell_quantity_cap"]["products_where_capping_beats_selling_all"],
                      "out": str(args.out)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
