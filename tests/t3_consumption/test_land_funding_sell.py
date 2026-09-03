from src.agent.constants import MARKET_BASE
from src.agent.market_planner import build_market_orders
from src.agent.planner_day import decide
from src.agent.state_parser import GameState
from src.agent import strategy


def _state(day=7, hour=0, money=364, shed=None, quadrants=None):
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


def _plan(funding, buy_land_target=1, land_desired_target=None):
    if land_desired_target is None:
        land_desired_target = buy_land_target
    return {
        "plant_caps": {},
        "max_planted": 0,
        "sell_products": ["FERTILIZER", "WOOL", "WHEAT"],
        "buy_land": 1,
        "buy_land_target": buy_land_target,
        "land_desired_target": land_desired_target,
        "hire_count": 0,
        "enable_animals": True,
        "bootstrap_day0": False,
        "land_funding_sell": funding,
        "land_funding_products": ["WOOL"] if funding else [],
    }


def _orders(state, funding, buy_land_target=1, land_desired_target=None):
    return build_market_orders(
        state,
        _plan(funding, buy_land_target, land_desired_target),
        {"cash_reserve": 500, "shed_buffer": 10, "shed_warn_threshold": 90},
        None,
    )


def test_land_funding_sell_off_keeps_hour0_fertilizer_only():
    state = _state(shed={"FERTILIZER": 5, "WOOL": 9, "WHEAT": 26})
    verbs = [(row[0], row[1] if len(row) > 1 else None)
             for row in _orders(state, False, buy_land_target=0, land_desired_target=1)]
    assert ("SELL", "FERTILIZER") in verbs
    assert ("SELL", "WOOL") not in verbs
    assert ("BUY_LAND", None) not in verbs


def test_land_funding_sell_on_sells_wool_and_buys_land_when_target_is_cash_clamped():
    state = _state(shed={"FERTILIZER": 5, "WOOL": 9, "WHEAT": 26})
    orders = _orders(state, True, buy_land_target=0, land_desired_target=1)
    verbs = [(row[0], row[1] if len(row) > 1 else None) for row in orders]
    assert ("SELL", "WOOL") in verbs
    assert ("BUY_LAND", None) in verbs
    wool = [row for row in orders if row[0] == "SELL" and row[1] == "WOOL"][0]
    assert wool[2] == 9
    assert [row[0] for row in orders].index("SELL") < [row[0] for row in orders].index("BUY_LAND")


def test_land_funding_sell_skips_wool_when_cash_already_covers_land():
    state = _state(money=2219, shed={"FERTILIZER": 7, "WOOL": 5, "WHEAT": 13})
    verbs = [(row[0], row[1] if len(row) > 1 else None) for row in _orders(state, True)]
    assert ("BUY_LAND", None) in verbs
    assert ("SELL", "WOOL") not in verbs


def test_land_funding_sell_layer_off_is_planner_noop():
    state = _state(shed={"FERTILIZER": 5, "WOOL": 9})
    with strategy.temporary_overrides(layers={"land_funding_sell": False}):
        off_plan = decide(state)
    with strategy.temporary_overrides(layers={"land_funding_sell": True}):
        on_plan = decide(state)
    assert off_plan["land_funding_sell"] is False
    assert off_plan["land_funding_products"] == []
    assert on_plan["land_funding_sell"] is True
    assert on_plan["land_funding_products"] == ["WOOL"]
