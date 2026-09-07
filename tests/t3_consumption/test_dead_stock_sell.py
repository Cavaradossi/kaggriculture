from src.agent.constants import MARKET_BASE
from src.agent.market_planner import LIQUIDATE_FROM_DAY, MAX_MARKET_ORDERS, build_market_orders
from src.agent.state_parser import GameState
from src.agent import strategy


def _state(day=12, hour=7, shed=None, cows=0):
    tiles = [[None] * 10 for _ in range(10)]
    for index in range(cows):
        tiles[0][index] = {
            "kind": "PASTURE",
            "animal": "COW",
            "yield_units": 0,
            "fed_today": False,
            "cared_today": False,
        }
    return GameState({
        "player": 0,
        "day": day,
        "hour": hour,
        "step": day * 24 + hour,
        "farms": [{
            "money": 4000,
            "tiles": tiles,
            "farmer": [4, 4],
            "hands": [],
            "unlocked_quadrants": ["NW"],
        }],
        "private": {
            "shed": dict(shed or {"WOOL": 3, "CARROT": 5}),
            "seeds": {},
            "inventories": [{}],
        },
        "market": {
            "prices": dict(MARKET_BASE),
            "inventory": {},
        },
        "town": {"unlocked_shops": []},
    })


def _plan():
    return {
        "plant_caps": {},
        "max_planted": 0,
        "sell_products": ["WOOL"],
        "buy_land": 0,
        "buy_land_target": 0,
        "land_desired_target": 0,
        "hire_count": 0,
        "enable_animals": True,
        "bootstrap_day0": False,
        "intraday_buy_land": False,
    }


def _orders(state, enabled):
    with strategy.temporary_overrides(layers={"dead_stock_sell": enabled}):
        return build_market_orders(
            state,
            _plan(),
            {"cash_reserve": 500, "shed_buffer": 10, "shed_warn_threshold": 90},
            None,
        )


def _sell_map(orders):
    out = {}
    for row in orders:
        if row and row[0] == "SELL" and len(row) >= 3:
            out[row[1]] = out.get(row[1], 0) + int(row[2])
    return out


def test_dead_stock_sell_off_leaves_unscheduled_shed_goods():
    orders = _orders(_state(), False)
    sold = _sell_map(orders)
    assert sold.get("WOOL") == 3
    assert "CARROT" not in sold
    assert len(orders) < MAX_MARKET_ORDERS


def test_dead_stock_sell_on_uses_spare_slots():
    orders = _orders(_state(), True)
    sold = _sell_map(orders)
    assert sold.get("WOOL") == 3
    assert sold.get("CARROT") == 5
    assert len(orders) <= MAX_MARKET_ORDERS


def test_dead_stock_sell_does_not_sell_feed_reserve():
    state = _state(cows=1, shed={"WOOL": 1, "CARROT": 4, "WHEAT": 3})
    sold = _sell_map(_orders(state, True))
    assert sold.get("CARROT") == 4
    assert "WHEAT" not in sold


def test_dead_stock_sell_stays_off_during_liquidation():
    orders = _orders(_state(day=LIQUIDATE_FROM_DAY), True)
    sold = _sell_map(orders)
    assert sold.get("WOOL") == 3
    assert "CARROT" not in sold
