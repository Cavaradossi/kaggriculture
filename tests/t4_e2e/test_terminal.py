from src.agent.market_planner import build_market_orders
from src.agent.planner_day import decide
from src.agent.scheduler_turn import build_turn_actions
from src.agent.state_parser import GameState
from src.agent.constants import MAX_MARKET_ORDERS
from src.agent import strategy


def _state(day=29, hour=22, shed=None, tile=None, farmer=(4, 4), inventory=None):
    tiles = [[None] * 10 for _ in range(10)]
    tiles[farmer[1]][farmer[0]] = tile
    obs = {
        "player": 0,
        "day": day,
        "hour": hour,
        "step": day * 24 + hour,
        "farms": [{"money": 1000, "tiles": tiles, "farmer": list(farmer),
                   "hands": [], "unlocked_quadrants": ["NW"]}],
        "private": {"shed": shed or {}, "seeds": {},
                    "inventories": [inventory or {}]},
        "market": {"prices": {p: 1 for p in (shed or {})},
                   "inventory": {}},
        "town": {"unlocked_shops": []},
    }
    return GameState(obs)


def _plan(products):
    return {"plant_caps": {}, "max_planted": 0, "sell_products": products,
            "buy_land": 0, "buy_land_target": 0, "hire_count": 0,
            "enable_animals": False, "bootstrap_day0": False}


def test_end001_final_day_harvests_when_round_trip_can_finish():
    mature = {"kind": "PLANT", "crop": "WHEAT", "planted_day": 20,
              "watered_today": True, "consecutive_unwatered": 0,
              "yield_units": 4}
    assert build_turn_actions(_state(hour=18, tile=mature), _plan([])) == [["HARVEST"]]


def test_end001_final_day_routes_backpack_to_shed_and_drops_it():
    state = _state(hour=20, farmer=(3, 4), inventory={"WHEAT": 4})
    assert build_turn_actions(state, _plan(["WHEAT"])) == [["EAST"]]
    state = _state(hour=21, farmer=(4, 4), inventory={"WHEAT": 4})
    assert build_turn_actions(state, _plan(["WHEAT"])) == [["DROP"]]


def test_end001_final_day_skips_harvest_when_round_trip_cannot_finish():
    mature = {"kind": "PLANT", "crop": "WHEAT", "planted_day": 20,
              "watered_today": True, "consecutive_unwatered": 0,
              "yield_units": 4}
    assert build_turn_actions(_state(hour=22, tile=mature), _plan([])) == [["PASS"]]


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


def test_end002_terminal_liquidation_keeps_top_10_sale_values():
    products = [f"ITEM{i}" for i in range(MAX_MARKET_ORDERS + 1)]
    shed = {item: 1 for item in products}
    prices = {item: i + 1 for i, item in enumerate(products)}
    state = _state(shed=shed)
    state.market["prices"] = prices

    orders = build_market_orders(
        state, _plan(products),
        {"cash_reserve": 0, "shed_buffer": 0, "shed_warn_threshold": 100},
        None,
    )

    sold = [order[1] for order in orders]
    assert len(orders) == MAX_MARKET_ORDERS
    assert all(order[0] == "SELL" and order[2] == 1 for order in orders)
    assert sold == list(reversed(products[1:]))
    assert products[0] not in sold


def test_end006_day28_harvest_still_has_a_day_end_drop():
    mature = {"kind": "PLANT", "crop": "WHEAT", "planted_day": 24,
              "watered_today": True, "consecutive_unwatered": 0,
              "yield_units": 4}
    assert build_turn_actions(_state(day=28, hour=23, tile=mature),
                              _plan([])) == [["HARVEST"]]


def test_terminal_sweep_is_default_off_and_hires_from_visible_work_only():
    state = _state(day=29, hour=0)
    for x in range(4):
        state.farm["tiles"][0][x] = {
            "kind": "PLANT", "crop": "WHEAT", "planted_day": 24,
            "watered_today": True, "consecutive_unwatered": 0,
            "yield_units": 4,
        }

    with strategy.temporary_overrides(layers={"terminal_sweep": False}):
        default_plan = decide(state)
    with strategy.temporary_overrides(layers={"terminal_sweep": True}):
        sweep_plan = decide(state)

    assert default_plan["hire_count"] == 0
    assert sweep_plan["hire_count"] == 2

    shed_only = _state(day=29, hour=0, shed={"WHEAT": 20})
    with strategy.temporary_overrides(layers={"terminal_sweep": True}):
        shed_plan = decide(shed_only)
    assert shed_plan["hire_count"] == 0
