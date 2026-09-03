from src.agent.constants import MARKET_BASE
from src.agent.market_planner import HIRE_LAST_HOUR, build_market_orders
from src.agent.planner_day import decide
from src.agent.state_parser import GameState
from src.agent import strategy


def _state(day=7, hour=7, money=2219, shed=None, quadrants=None):
    tiles = [[None] * 10 for _ in range(10)]
    obs = {
        "player": 0,
        "day": day,
        "hour": hour,
        "step": day * 24 + hour,
        "farms": [{
            "money": money,
            "tiles": tiles,
            "farmer": [4, 4],
            "hands": [],
            "unlocked_quadrants": list(quadrants or ["NW"]),
        }],
        "private": {"shed": dict(shed or {}), "seeds": {}, "inventories": [{}]},
        "market": {
            "prices": dict(MARKET_BASE),
            "inventory": {},
        },
        "town": {"unlocked_shops": []},
    }
    return GameState(obs)


def _plan(enabled, buy_land_target=1, land_desired_target=None, hire_count=0):
    if land_desired_target is None:
        land_desired_target = buy_land_target
    return {
        "plant_caps": {},
        "max_planted": 0,
        "sell_products": ["FERTILIZER", "WOOL", "WHEAT"],
        "buy_land": 1,
        "buy_land_target": buy_land_target,
        "land_desired_target": land_desired_target,
        "hire_count": hire_count,
        "enable_animals": True,
        "bootstrap_day0": False,
        "intraday_buy_land": enabled,
    }


def _orders(state, enabled, buy_land_target=1, land_desired_target=None,
            hire_count=0):
    return build_market_orders(
        state,
        _plan(enabled, buy_land_target, land_desired_target, hire_count),
        {"cash_reserve": 500, "shed_buffer": 10, "shed_warn_threshold": 90},
        None,
    )


def _verbs(orders):
    return [(row[0], row[1] if len(row) > 1 else None) for row in orders]


def test_intraday_buy_land_off_keeps_hour7_without_land():
    state = _state(hour=7, money=2219, shed={"FERTILIZER": 5, "WOOL": 9})
    verbs = _verbs(_orders(state, False, buy_land_target=1, land_desired_target=1))
    assert ("BUY_LAND", None) not in verbs


def test_intraday_buy_land_on_buys_after_hire_packet_when_cash_covers():
    state = _state(hour=7, money=2219, shed={"FERTILIZER": 5, "WOOL": 9})
    orders = _orders(state, True, buy_land_target=1, land_desired_target=1)
    verbs = _verbs(orders)
    assert ("BUY_LAND", None) in verbs
    assert hour_is_after_hire_packet(state)


def hour_is_after_hire_packet(state):
    return int(state.hour) > HIRE_LAST_HOUR


def test_intraday_buy_land_skips_hire_packet_hours():
    state = _state(hour=3, money=2219, shed={"FERTILIZER": 5, "WOOL": 9})
    verbs = _verbs(_orders(
        state, True, buy_land_target=1, land_desired_target=1, hire_count=0,
    ))
    assert ("BUY_LAND", None) not in verbs


def test_intraday_buy_land_hour0_stays_fertilizer_only():
    state = _state(hour=0, money=364, shed={"FERTILIZER": 5, "WOOL": 9, "WHEAT": 26})
    verbs = _verbs(_orders(
        state, True, buy_land_target=0, land_desired_target=1,
    ))
    assert ("SELL", "FERTILIZER") in verbs
    assert ("SELL", "WOOL") not in verbs
    assert ("BUY_LAND", None) not in verbs


def test_intraday_buy_land_uses_projected_sales_when_target_is_clamped():
    state = _state(hour=7, money=364, shed={"FERTILIZER": 5, "WOOL": 9, "WHEAT": 26})
    orders = _orders(state, True, buy_land_target=0, land_desired_target=1)
    verbs = _verbs(orders)
    assert ("SELL", "WOOL") in verbs
    assert ("BUY_LAND", None) in verbs
    assert [row[0] for row in orders].index("SELL") < [row[0] for row in orders].index("BUY_LAND")


def test_intraday_buy_land_layer_off_is_planner_noop():
    state = _state(hour=7, money=364, shed={"FERTILIZER": 5, "WOOL": 9})
    with strategy.temporary_overrides(layers={"intraday_buy_land": False}):
        off_plan = decide(state)
        off_orders = _orders(state, False, buy_land_target=0, land_desired_target=1)
    with strategy.temporary_overrides(layers={"intraday_buy_land": True}):
        on_plan = decide(state)
    assert off_plan["intraday_buy_land"] is False
    assert on_plan["intraday_buy_land"] is True
    assert ("BUY_LAND", None) not in _verbs(off_orders)
