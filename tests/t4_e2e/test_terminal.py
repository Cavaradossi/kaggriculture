from src.agent.market_planner import build_market_orders
from src.agent.scheduler_turn import build_turn_actions
from src.agent.state_parser import GameState


def _state(day=29, hour=22, shed=None, tile=None):
    tiles = [[None] * 10 for _ in range(10)]
    tiles[4][4] = tile
    obs = {
        "player": 0,
        "day": day,
        "hour": hour,
        "step": day * 24 + hour,
        "farms": [{"money": 1000, "tiles": tiles, "farmer": [4, 4],
                   "hands": [], "unlocked_quadrants": ["NW"]}],
        "private": {"shed": shed or {}, "seeds": {}, "inventories": [{}]},
        "market": {"prices": {p: 1 for p in (shed or {})},
                   "inventory": {}},
        "town": {"unlocked_shops": []},
    }
    return GameState(obs)


def _plan(products):
    return {"plant_caps": {}, "max_planted": 0, "sell_products": products,
            "buy_land": 0, "buy_land_target": 0, "hire_count": 0,
            "enable_animals": False, "bootstrap_day0": False}


def test_end001_final_day_does_not_create_unshippable_backpack_inventory():
    mature = {"kind": "PLANT", "crop": "WHEAT", "planted_day": 20,
              "watered_today": True, "consecutive_unwatered": 0,
              "yield_units": 4}
    assert build_turn_actions(_state(tile=mature), _plan([])) == [["PASS"]]


def test_end002_end003_liquidate_all_shed_products_even_at_price_floor():
    shed = {"WHEAT": 7, "CARROT": 3, "FERTILIZER": 5}
    state = _state(shed=shed)
    orders = build_market_orders(
        state, _plan(list(shed)),
        {"cash_reserve": 0, "shed_buffer": 10, "shed_warn_threshold": 90},
        None,
    )
    assert orders == [["SELL", "WHEAT", 7], ["SELL", "CARROT", 3],
                      ["SELL", "FERTILIZER", 5]]


def test_end006_day28_harvest_still_has_a_day_end_drop():
    mature = {"kind": "PLANT", "crop": "WHEAT", "planted_day": 24,
              "watered_today": True, "consecutive_unwatered": 0,
              "yield_units": 4}
    assert build_turn_actions(_state(day=28, hour=23, tile=mature),
                              _plan([])) == [["HARVEST"]]

