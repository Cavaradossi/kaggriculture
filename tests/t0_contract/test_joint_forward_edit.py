"""The joint-edit diagnostic moves orders between rows, so the reader must never invent or lose one."""
import copy
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))

from tools.joint_forward_edit import joint_edit, land_row_and_funding  # noqa: E402


def tape(rows):
    return [{"market": row} for row in rows]


def orders_of(a_tape):
    return sorted([tuple(order) for row in a_tape for order in (row.get("market") or []) if order])


def test_the_funding_is_the_sells_ahead_of_the_plot_in_its_own_row():
    a_tape = tape([[], [["BUY_PRODUCT", "WHEAT", 2], ["SELL", "WOOL", 4], ["BUY_LAND"],
                        ["SELL", "MILK", 3]]])
    land_row, sells = land_row_and_funding(a_tape)
    assert land_row == 1
    assert sells == [["SELL", "WOOL", 4]]


def test_the_plot_and_its_funding_arrive_in_the_target_row_in_that_order():
    a_tape = tape([[], [["SELL", "WOOL", 4], ["BUY_PRODUCT", "WHEAT", 2], ["BUY_LAND"],
                        ["BUY_ANIMAL", "COW", 2]]])
    mutated, moved = joint_edit([a_tape], 0)
    assert moved[0]["moved"] is True
    assert mutated[0][0]["market"] == [["SELL", "WOOL", 4], ["BUY_LAND"]]
    assert mutated[0][1]["market"] == [["BUY_PRODUCT", "WHEAT", 2], ["BUY_ANIMAL", "COW", 2]]
    assert orders_of(mutated[0]) == orders_of(a_tape), "an order was invented or dropped"


def test_a_tape_whose_plot_is_already_early_enough_is_left_alone():
    a_tape = tape([[], [["SELL", "WOOL", 4], ["BUY_LAND"]]])
    mutated, moved = joint_edit([a_tape], 1)
    assert moved[0]["moved"] is False
    assert mutated == [a_tape]


def test_a_tape_with_no_earlier_sale_to_move_is_left_alone():
    a_tape = tape([[], [["BUY_LAND"]]])
    mutated, moved = joint_edit([a_tape], 0)
    assert moved[0]["moved"] is False
    assert mutated == [a_tape]


def test_every_shipped_tape_funds_its_first_plot_from_a_sale_in_the_same_row():
    tapes = json.loads((pathlib.Path(__file__).resolve().parents[2] / "actions.json")
                       .read_text(encoding="utf-8"))
    lands = {land_row_and_funding(tape)[0] for tape in tapes}
    assert lands == {150}, "the probe assumes one shared first plot row, so it must stop if that changes"
    for index, a_tape in enumerate(tapes):
        assert land_row_and_funding(a_tape)[1], "tape %d has no same-row funding to move" % index
    mutated, moved = joint_edit(copy.deepcopy(tapes), 149)
    assert all(entry["moved"] for entry in moved.values())
    for index, a_tape in enumerate(tapes):
        assert orders_of(mutated[index]) == orders_of(a_tape)
