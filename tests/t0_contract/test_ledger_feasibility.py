"""Fail-open contract tests for the LEDGER-FEAS continuation filter."""
from copy import deepcopy

from src.agent.capability import ENV_VERSION, SOURCE_HASH
from src.agent.constants import PRODUCTS
from tools.ledger_feasibility import Feasibility, assess_sale_prefix, filter_options


def _snapshot(wheat=2):
    return {
        "engine_version": ENV_VERSION,
        "engine_source_hash": SOURCE_HASH,
        "players": [
            {"cash": 3000, "shed": {"WHEAT": wheat}, "seeds": {}, "hires": 0, "land": 0},
            {"cash": 3000, "shed": {"WHEAT": 2}, "seeds": {}, "hires": 0, "land": 0},
        ],
        "market_inventory": {product: 10000 for product in PRODUCTS},
        "step": 1,
        "shops": [],
    }


def test_exact_sell_is_feasible_and_reports_price_prefix_without_score():
    result = assess_sale_prefix(
        snapshot=_snapshot(), own_market_queue=[["SELL", "WHEAT", 2]],
        opponent_queue=[], seat=0,
    )
    assert result.status is Feasibility.FEASIBLE
    assert len(result.price_prefix) == 2
    assert "score" not in result.to_dict()
    assert "rank" not in result.to_dict()


def test_oversell_is_pruned_only_against_proven_equivalent_clamped_sale():
    kwargs = dict(snapshot=_snapshot(wheat=2), opponent_queue=[], seat=0)
    alone = assess_sale_prefix(own_market_queue=[["SELL", "WHEAT", 3]], **kwargs)
    duplicate = assess_sale_prefix(
        own_market_queue=[["SELL", "WHEAT", 3]],
        canonical_queue=[["SELL", "WHEAT", 2]], canonical_option="sell-2", **kwargs,
    )
    assert alone.status is Feasibility.UNKNOWN
    assert duplicate.status is Feasibility.PRUNED
    assert duplicate.canonical_option == "sell-2"


def test_missing_opponent_or_engine_mismatch_is_unknown():
    result = assess_sale_prefix(
        snapshot=_snapshot(), own_market_queue=[["SELL", "WHEAT", 1]],
        opponent_queue=None, seat=0,
    )
    assert result.status is Feasibility.UNKNOWN
    bad = _snapshot()
    bad["engine_source_hash"] = "wrong"
    result = assess_sale_prefix(
        snapshot=bad, own_market_queue=[["SELL", "WHEAT", 1]],
        opponent_queue=[], seat=0,
    )
    assert result.status is Feasibility.UNKNOWN


def test_same_turn_drop_ambiguity_and_unsupported_orders_fail_open():
    for queue in (
        [["DROP", "WHEAT", 1], ["SELL", "WHEAT", 1]],
        [["BUY_PRODUCT", "WHEAT", 1]],
        [["SELL", "WHEAT", True]],
    ):
        result = assess_sale_prefix(
            snapshot=_snapshot(), own_market_queue=queue,
            opponent_queue=[], seat=0,
        )
        assert result.status is Feasibility.UNKNOWN


def test_truncated_tail_can_be_pruned_only_when_executed_prefix_matches():
    prefix = [["SELL", "WHEAT", 1]] * 10
    result = assess_sale_prefix(
        snapshot=_snapshot(wheat=20), own_market_queue=prefix + [["SELL", "CARROT", 1]],
        canonical_queue=prefix, canonical_option="prefix", opponent_queue=[], seat=0,
    )
    assert result.status is Feasibility.PRUNED
    assert "SAME_EXECUTED_PREFIX" in result.reason_codes


def test_filter_forces_parent_retention_and_preserves_input_order():
    options = [
        {"id": "oversell", "market_queue": [["SELL", "WHEAT", 3]]},
        {"id": "parent", "market_queue": [["SELL", "WHEAT", 2]]},
        {"id": "hold", "market_queue": []},
    ]
    filtered = filter_options(
        snapshot=_snapshot(wheat=2), options=options, opponent_queue=[], seat=0,
        parent_option_id="parent",
    )
    assert [row["id"] for row in filtered["retained"]] == ["parent", "hold"]
    assert [row["id"] for row in filtered["pruned"]] == ["oversell"]
    assert filtered["assessments"]["oversell"]["canonical_option"] == "parent"


def test_any_ledger_exception_keeps_every_option(monkeypatch):
    import tools.ledger_feasibility as module

    def explode(*args, **kwargs):
        raise RuntimeError("oracle unavailable")

    monkeypatch.setattr(module, "simulate_market_turn", explode)
    options = [
        {"id": "child", "market_queue": [["SELL", "WHEAT", 1]]},
        {"id": "parent", "market_queue": []},
    ]
    filtered = filter_options(
        snapshot=deepcopy(_snapshot()), options=options, opponent_queue=[], seat=0,
        parent_option_id="parent",
    )
    assert [row["id"] for row in filtered["retained"]] == ["child", "parent"]
    assert filtered["pruned"] == []
    assert all(row["status"] == "unknown" for row in filtered["assessments"].values())


def test_missing_parent_or_duplicate_ids_keeps_every_option():
    for options, parent in (
        ([{"id": "child", "market_queue": []}], "missing"),
        ([{"id": "parent", "market_queue": []},
          {"id": "parent", "market_queue": [["SELL", "WHEAT", 1]]}], "parent"),
    ):
        filtered = filter_options(
            snapshot=_snapshot(), options=options, opponent_queue=[], seat=0,
            parent_option_id=parent,
        )
        assert filtered["retained"] == options
        assert filtered["pruned"] == []
