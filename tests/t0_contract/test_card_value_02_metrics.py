"""Pure metric helpers for CARD-VALUE-02. No engine."""
from tools.card_value_02_atlas import (
    ndcg_at_k, observable_terminal_score, phase_of, spearman,
)


def test_phase_strata():
    assert phase_of(3) == "early"
    assert phase_of(5) == "early"
    assert phase_of(8) == "mid"
    assert phase_of(14) == "mid"
    assert phase_of(18) == "late"
    assert phase_of(22) == "late"
    assert phase_of(25) == "liquidation"


def test_spearman_perfect_and_anti():
    xs = [1.0, 2.0, 3.0, 4.0]
    assert abs(spearman(xs, xs) - 1.0) < 1e-9
    assert abs(spearman(xs, list(reversed(xs))) + 1.0) < 1e-9
    assert spearman([1.0, 1.0], [3.0, 4.0]) == 0.0


def test_ndcg_perfect_top3():
    true_vals = [4.0, 3.0, 2.0, 1.0]
    pred = [4.0, 3.0, 2.0, 1.0]
    assert ndcg_at_k(true_vals, pred, 3) == 1.0


def test_observable_sell_ranks_above_withhold_when_shed_has_price():
    root = {
        "cash": 1000.0,
        "opp_cash": 800.0,
        "own_private": {"shed": {"WHEAT": 10}},
        "public_obs": {"market": {"products": {"WHEAT": {"price": 5.0}}}},
    }
    sell = observable_terminal_score(root, "sell_available")
    hold = observable_terminal_score(root, "withhold")
    cont = observable_terminal_score(root, "continue")
    assert sell > cont > hold
