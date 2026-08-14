"""Pure decision tests for the E8 shared-quote sell/hold IF."""
from types import SimpleNamespace

from src.agent.constants import MARKET_BASE
from tools.oracles.shared_quote_policy import advise_quantity


def _state(item, price, inventory):
    return SimpleNamespace(
        market={"inventory": {item: inventory}, "prices": {item: price}},
        price_ratio=lambda name, _p=price, _i=item: (
            float(_p) / float(MARKET_BASE[_i]) if name == _i else 1.0
        ),
    )


def _opp(item, sell_lo, sell_hi, buy_lo=0, buy_hi=0):
    return {
        item: SimpleNamespace(value={
            "Q_buy_opp": (buy_lo, buy_hi),
            "Q_sell_opp": (sell_lo, sell_hi),
        }),
    }


def test_high_quote_keeps_champion_cadence():
    state = _state("WOOL", 200, 10000)
    assert advise_quantity(state, "WOOL", 16, liquidate=False) == 16


def test_mid_quote_batches_small_lots():
    state = _state("STRAWBERRY", 96, 10000)  # 0.80 of base 120
    assert advise_quantity(state, "STRAWBERRY", 16, liquidate=False) == 4


def test_soft_glut_withholds():
    state = _state("WOOL", 120, 10040)  # ratio 0.60, inventory I0+40
    assert advise_quantity(state, "WOOL", 16, liquidate=False) == 0


def test_opponent_dump_withholds_strawberry():
    state = _state("STRAWBERRY", 72, 10005)  # ratio 0.60, mild glut
    opp = _opp("STRAWBERRY", 8, 12)
    assert advise_quantity(state, "STRAWBERRY", 16, opp, liquidate=False) == 0


def test_floor_withholds_but_other_products_pass_through():
    state = _state("WOOL", 80, 10000)  # ratio 0.40
    assert advise_quantity(state, "WOOL", 16, liquidate=False) == 0
    assert advise_quantity(state, "MELON", 16, liquidate=False) == 16


def test_liquidation_is_a_noop():
    state = _state("WOOL", 80, 10100)
    assert advise_quantity(state, "WOOL", 16, liquidate=True) == 16


def test_teacher_only_features_are_not_consulted():
    # The IF has no seed / future-action arguments. Hidden fields on state
    # must not change the decision.
    state = _state("STRAWBERRY", 120, 10000)
    state.hidden_seed = 99
    state.future_opponent_actions = [["SELL", "WOOL", 50]]
    assert advise_quantity(state, "STRAWBERRY", 16, liquidate=False) == 16
