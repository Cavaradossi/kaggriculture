"""Differential ledger checks against the installed pinned interpreter."""

from kaggle_environments.envs.kaggriculture import kaggriculture as official

from src.agent.ledger.core import crop_cycle_days, crop_yield
from src.agent.lib.prices import price_for, price_path, sale_price_path


def test_all_market_price_curves_match_official_interpreter():
    for item, params in official.MARKET_PARAMS.items():
        i0, t = params["I0"], params["T"]
        for inventory in (i0 - 2 * t, i0 - t, i0 - 1, i0,
                          i0 + 1, i0 + t, i0 + 2 * t, i0 + 10 * t):
            assert price_for(item, inventory) == official.market_price(item, inventory)


def test_buy_and_sell_paths_move_inventory_in_opposite_directions():
    for item, params in official.MARKET_PARAMS.items():
        i0 = params["I0"]
        assert price_path(item, 32) == [
            official.market_price(item, i0 - k) for k in range(32)
        ]
        assert sale_price_path(item, 32) == [
            official.market_price(item, i0 + k) for k in range(32)
        ]
        assert price_path(item, 32)[-1] >= price_path(item, 32)[0]
        assert sale_price_path(item, 32)[-1] <= sale_price_path(item, 32)[0]


def _official_unfertilized_yield(crop):
    tile = official._new_plant(crop, day=0, turns_per_day=24)
    farm = {"farmer": [0, 0], "hands": [], "tiles": [[tile]]}
    private = {"inventories": [{}], "seeds": {}, "shed": {}}
    spec = official.CROPS[crop]
    start = (spec["max_yield_day"] + 1) // 2
    for day in range(start, spec["max_yield_day"] + 1):
        tile["watered_today"] = False
        official._apply_unit_action(farm, private, 0, ["WATER"], 1, day, 24, 100)
    return tile["yield_units"]


def test_crop_yield_and_cycle_match_official_interpreter():
    for crop in ("WHEAT", "CARROT", "MELON"):
        assert crop_yield(crop, fertilized=False) == _official_unfertilized_yield(crop)

    assert crop_yield("WHEAT", fertilized=False) == 4
    assert crop_yield("CARROT", fertilized=False) == 3
    assert crop_cycle_days("WHEAT") == 5
    assert crop_cycle_days("CARROT") == 4
    assert crop_cycle_days("MELON") == 11  # reaches cap at age 10, before max age 12
