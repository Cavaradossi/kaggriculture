from src.agent.lib.prices import sale_price_path
from src.agent.market_planner import _inventory_control_sell_n
from src.agent import strategy as _strategy


class _MktState:
    market = {"inventory": {"MELON": 10000}}
    day = 12


def test_sale_path_is_nonincreasing_for_melon():
    path = sale_price_path("MELON", 8, I0=10000)
    assert path is not None
    assert path[0] >= path[-1]


def test_inventory_control_off_is_noop():
    assert _strategy.is_enabled(_strategy.L_INVENTORY_CONTROL) is False
    assert _inventory_control_sell_n(_MktState(), "MELON", 8, False) == 8


def test_inventory_control_trims_when_on():
    with _strategy.temporary_overrides(
        layers={"inventory_control": True},
        params_by_layer={
            "inventory_control": {
                "min_marginal_frac": 0.995,
                "products": ["MELON"],
            }
        },
    ):
        kept = _inventory_control_sell_n(_MktState(), "MELON", 40, False)
    assert 0 < kept < 40
