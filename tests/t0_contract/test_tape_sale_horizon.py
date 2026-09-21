"""Unit contract for the horizon overlay's bookkeeping (the season gate is G0 in the screen)."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

import tape_sale_horizon_overlay as overlay  # noqa: E402


class State:
    def __init__(self):
        self.sale_debts = {}


class View:
    prices = {"MELON": 200, "TOMATO": 60, "WHEAT": 25}


def run(tape, step, horizon, action=None, state=None):
    action = action or {"market": [], "farmer": ["PASS"], "hands": []}
    state = state or State()
    overlay._SALE_HORIZON = horizon
    overlay.LAST_STEP = 718
    overlay.MAX_ORDERS = 10
    overlay.PRODUCTS = ("WHEAT", "CARROT", "TOMATO", "STRAWBERRY", "MELON", "EGG", "MILK", "WOOL", "FERTILIZER")
    overlay.projected_shed = lambda action, view: {"MELON": 12}
    overlay.horizon_advance_sales(action, View(), state, tape, step)
    return action, state


def tape_at(**planned):
    """A full-length tape with SELLs at the given step indices, like the shipped 719-entry tapes."""
    tape = [{} for _ in range(719)]
    for index, orders in planned.items():
        tape[int(index)] = {"market": [list(order) for order in orders]}
    return tape


def test_debt_is_booked_at_the_turn_the_tape_planned():
    action, state = run(tape_at(**{"3": [["SELL", "MELON", 5]], "5": [["SELL", "MELON", 7]]}),
                        step=1, horizon=4)
    assert action["market"] == [["SELL", "MELON", 12]]
    assert state.sale_debts == {3: {"MELON": 5}, 5: {"MELON": 7}}


def test_subtraction_hits_only_the_due_turn_and_only_that_item():
    state = State()
    state.sale_debts = {9: {"MELON": 6}}
    action = {"market": [["SELL", "MELON", 10], ["SELL", "TOMATO", 4]], "farmer": ["PASS"], "hands": []}
    overlay.horizon_subtract_advanced_sales(action, state, 9)
    assert action["market"] == [["SELL", "MELON", 4], ["SELL", "TOMATO", 4]]
    assert state.sale_debts == {}
    later = {"market": [["SELL", "MELON", 3]]}
    overlay.horizon_subtract_advanced_sales(later, state, 10)
    assert later["market"] == [["SELL", "MELON", 3]]


def test_shipped_gates_still_apply():
    assert run(tape_at(**{"5": [["SELL", "MELON", 3]]}), step=4, horizon=4)[0]["market"] == [], \
        "the quarter-boundary abstain guard still fires"
    assert run(tape_at(**{"5": [["SELL", "WHEAT", 40]]}), step=1, horizon=4)[0]["market"] == [], \
        "wheat stays excluded from the pull-forward"
    already = {"market": [["SELL", "MELON", 2]], "farmer": ["PASS"], "hands": []}
    action, _ = run(tape_at(**{"5": [["SELL", "MELON", 3]]}), step=1, horizon=4, action=already)
    assert action["market"] == [["SELL", "MELON", 2]], "an item already selling is not pulled twice"


def test_census_hook_is_inert_by_default():
    run(tape_at(**{"5": [["SELL", "MELON", 3]]}), step=1, horizon=4)  # no census compiled in
