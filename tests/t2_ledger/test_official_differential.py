"""Differential ledger checks against the installed pinned interpreter."""

from kaggle_environments.envs.kaggriculture import kaggriculture as official

from src.agent.ledger.core import _candidate_schedule, crop_cycle_days, crop_yield
from tools.engine_contract import PACKAGE_VERSION, SOURCE_SHA256, verify_installed_engine
from src.agent.lib.prices import price_for, price_path, sale_price_path


def test_installed_engine_matches_current_repository_contract():
    identity = verify_installed_engine()
    assert identity == {
        "package_version": PACKAGE_VERSION,
        "source_sha256": SOURCE_SHA256,
    }


def test_1327_hinge_price_anchors():
    anchors = {
        "CARROT": (70, 385),
        "TOMATO": (84, 300),
        "EGG": (70, 250),
    }
    for item, (at_t, at_2t) in anchors.items():
        params = official.MARKET_PARAMS[item]
        i0, t = params["I0"], params["T"]
        assert price_for(item, i0 - t) == at_t
        assert price_for(item, i0 - 2 * t) == at_2t


def test_excess_supply_price_anchors_remain_unchanged_from_1326():
    anchors = {
        "WHEAT": (20, 19), "CARROT": (10, 1), "TOMATO": (24, 9),
        "STRAWBERRY": (1, 1), "MELON": (1, 1), "EGG": (40, 39),
        "MILK": (1, 1), "WOOL": (1, 1), "FERTILIZER": (60, 20),
    }
    for item, (at_t, at_2t) in anchors.items():
        params = official.MARKET_PARAMS[item]
        i0, t = params["I0"], params["T"]
        assert price_for(item, i0 + t) == at_t
        assert price_for(item, i0 + 2 * t) == at_2t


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
            official.market_price(item, i0 - k) for k in range(1, 33)
        ]
        assert sale_price_path(item, 32) == [
            official.market_price(item, i0 + k) for k in range(32)
        ]
        assert price_path(item, 32)[-1] >= price_path(item, 32)[0]
        assert sale_price_path(item, 32)[-1] <= sale_price_path(item, 32)[0]


def test_led002_marginal_paths_cover_empty_single_small_and_floor_cases():
    for item, params in official.MARKET_PARAMS.items():
        i0 = params["I0"]
        assert price_path(item, 0) == []
        assert sale_price_path(item, 0) == []
        assert price_path(item, 1) == [official.market_price(item, i0 - 1)]
        assert sale_price_path(item, 1) == [official.market_price(item, i0)]

    q = 80  # crosses the shallow STRAWBERRY sell-side floor.
    path = sale_price_path("STRAWBERRY", q)
    assert path == [
        official.market_price("STRAWBERRY", official.MARKET_PARAMS["STRAWBERRY"]["I0"] + k)
        for k in range(q)
    ]
    assert min(path) == 1
    assert sum(path) != official.MARKET_PARAMS["STRAWBERRY"]["base"] * q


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


def test_replant_schedule_uses_same_day_harvest_then_plant_cadence():
    """Lifecycle length and repeated-cohort start interval are not synonyms."""
    schedule = _candidate_schedule({"WHEAT": 1, "CARROT": 1}, fert_buy=0)
    wheat_days = [day for day, goods in schedule["inbound"].items()
                  if goods.get("WHEAT")]
    carrot_days = [day for day, goods in schedule["inbound"].items()
                   if goods.get("CARROT")]
    assert wheat_days[:3] == [4, 8, 12]
    assert carrot_days[:3] == [3, 6, 9]

    tile = official._new_plant("WHEAT", day=0, turns_per_day=24)
    farm = {"farmer": [0, 0], "hands": [], "tiles": [[tile]]}
    private = {"inventories": [{}], "seeds": {"WHEAT": 1}, "shed": {}}
    for day in (2, 3, 4):
        official._apply_unit_action(farm, private, 0, ["WATER"], 1, day, 24, 100)
    official._apply_unit_action(farm, private, 0, ["HARVEST"], 1, 4, 24, 100)
    official._apply_unit_action(farm, private, 0, ["PLANT", "WHEAT"], 1, 4, 24, 100)
    assert farm["tiles"][0][0]["planted_day"] == 4
