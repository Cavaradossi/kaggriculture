from src.agent.constants import MARKET_BASE
from src.agent.market_planner import LIQUIDATE_FROM_DAY, build_market_orders
from src.agent.planner_day import decide
from src.agent.state_parser import GameState
from src.agent import strategy


def _state(day=9, hour=7, milk_inventory=10067, cows=2, shed=None):
    tiles = [[None] * 10 for _ in range(10)]
    for index in range(cows):
        tiles[0][index] = {
            "kind": "PASTURE",
            "animal": "COW",
            "yield_units": 0,
            "fed_today": False,
            "cared_today": False,
        }
    tiles[1][0] = {
        "kind": "PASTURE",
        "animal": "SHEEP",
        "yield_units": 0,
        "fed_today": False,
        "cared_today": False,
    }
    obs = {
        "player": 0,
        "day": day,
        "hour": hour,
        "step": day * 24 + hour,
        "farms": [{
            "money": 5000,
            "tiles": tiles,
            "farmer": [4, 4],
            "hands": [],
            "unlocked_quadrants": ["NW"],
        }],
        "private": {
            "shed": dict(shed or {"MILK": 8, "WOOL": 4}),
            "seeds": {},
            "inventories": [{}],
        },
        "market": {
            "prices": dict(MARKET_BASE),
            "inventory": {"MILK": milk_inventory},
        },
        "town": {"unlocked_shops": []},
    }
    return GameState(obs)


def _orders(state):
    plan = decide(state)
    return build_market_orders(
        state,
        plan,
        {"cash_reserve": 500, "shed_buffer": 10, "shed_warn_threshold": 90},
        None,
    )


def _sell_items(orders):
    return [row[1] for row in orders if row and row[0] == "SELL"]


def test_milk_inventory_hold_off_is_noop_on_glut():
    state = _state()
    with strategy.temporary_overrides(layers={"milk_inventory_hold": False, "dead_stock_sell": False}):
        plan = decide(state)
        orders = _orders(state)
    assert plan["milk_inventory_hold"] is False
    assert plan["milk_inventory_hold_triggered"] is False
    assert plan["animal_targets"]["COW"] > 2
    assert "MILK" in _sell_items(orders)


def test_milk_inventory_hold_on_fires_only_on_public_inventory():
    glut = _state(milk_inventory=10067, cows=2)
    below = _state(milk_inventory=10000, cows=2)
    with strategy.temporary_overrides(layers={"milk_inventory_hold": True, "dead_stock_sell": False}):
        glut_plan = decide(glut)
        below_plan = decide(below)
        glut_sells = _sell_items(_orders(glut))
        below_sells = _sell_items(_orders(below))
    assert glut_plan["milk_inventory_hold"] is True
    assert glut_plan["milk_inventory_hold_triggered"] is True
    assert glut_plan["animal_targets"]["COW"] == 2
    assert glut_plan["animal_targets"]["SHEEP"] == below_plan["animal_targets"]["SHEEP"]
    assert "MILK" not in glut_sells
    assert below_plan["milk_inventory_hold_triggered"] is False
    assert below_plan["animal_targets"]["COW"] > 2
    assert "MILK" in below_sells


def test_milk_inventory_hold_does_not_fire_before_min_day():
    state = _state(day=8, milk_inventory=10067, cows=2)
    with strategy.temporary_overrides(layers={"milk_inventory_hold": True, "dead_stock_sell": False}):
        plan = decide(state)
        sells = _sell_items(_orders(state))
    assert plan["milk_inventory_hold_triggered"] is False
    assert plan["animal_targets"]["COW"] > 2
    assert "MILK" in sells


def test_milk_inventory_hold_still_sells_milk_during_liquidation():
    state = _state(day=LIQUIDATE_FROM_DAY, milk_inventory=10067, cows=2)
    with strategy.temporary_overrides(layers={"milk_inventory_hold": True, "dead_stock_sell": False}):
        plan = decide(state)
        sells = _sell_items(_orders(state))
    assert plan["milk_inventory_hold_triggered"] is True
    assert "MILK" in sells
