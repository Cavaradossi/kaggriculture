"""Tape OOD strata: closed shop pairs, plan 0 is not unknown, examiners labeled."""
from pathlib import Path

from tools.tape_ood import (
    classify_route,
    classify_unit_outcome,
    closed_first_two_pairs,
    examiner_class,
    load_shop_plans,
)

ROOT = Path(__file__).resolve().parents[2]


def test_shop_plans_are_fifteen_named_yarn_pairs():
    plans = load_shop_plans(ROOT / "main.py")
    assert len(plans) == 15
    assert all("YARN_STORE" in pair for pair in plans)
    census = closed_first_two_pairs(plans)
    assert census["n_pairs"] == 64
    assert census["named_yarn"] == 15
    assert census["default_plan_0"] == 49
    assert census["shop_key_ood"] == 0


def test_plan_zero_is_in_support_not_ood():
    row = classify_route(["BAKERY", "PIZZA_SHOP"])
    assert row["route_kind"] == "default_plan_0"
    assert row["plan_id"] == 0
    assert row["in_support"] is True
    assert row["shop_key_ood"] is False


def test_named_yarn_pair_is_not_ood():
    row = classify_route(["YARN_STORE", "YARN_STORE"])
    assert row["route_kind"] == "named_yarn"
    assert row["plan_id"] == 12
    assert row["in_support"] is True
    assert row["shop_key_ood"] is False


def test_unknown_shop_name_is_the_only_shop_key_ood():
    row = classify_route(["BAKERY", "NOT_A_SHOP"])
    assert row["shop_key_ood"] is True
    assert row["in_support"] is False
    assert row["route_kind"] == "shop_key_ood"


def test_move_that_does_not_move_is_execution_ood():
    assert classify_unit_outcome("NORTH", [4, 4], [4, 3]) == "applied"
    assert classify_unit_outcome("NORTH", [4, 4], [4, 4]) == "execution_noop"
    assert classify_unit_outcome("PASS", [4, 4], [4, 4]) == "not_tile_move_signal"


def test_examiner_labels_do_not_treat_pass_as_eval01():
    assert examiner_class("pass") == "builtin_not_eval01"
    assert examiner_class("king-buy30") == "king_family_not_sufficient"
    assert examiner_class("tschinkel-router") == "independent_examiner"
