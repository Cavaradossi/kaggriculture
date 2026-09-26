"""The plan identity the student is given must be the plan the entry point actually plays.

Two copies of one rule exist on purpose: main.py holds the authoritative table and this repository's
encoder holds a copy because the encoder is the module that would ship and cannot read a file at run
time. This test is where the duplication is paid for - if the entry point changes its route step, its
final-plan step or any shop pair, these assertions fail before a corpus is recorded against a stale
identity.
"""
import importlib.util
import json
import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from tools import atomic_policy  # noqa: E402
from tools.tape_identity import TapeIdentity, load_tapes  # noqa: E402


def entry_point():
    spec = importlib.util.spec_from_file_location("entry_tape_identity_test",
                                                 os.path.join(ROOT, "main.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_the_encoders_copy_of_the_rule_is_the_entry_points_rule():
    entry = entry_point()
    assert atomic_policy.TAPE_PAIR_PLANS == dict(entry.SHOP_PLANS)
    assert atomic_policy.TAPE_ROUTE_STEP == entry.ROUTE_STEP
    assert atomic_policy.TAPE_FINAL_PLAN_STEP == entry.FINAL_PLAN_STEP
    # The two constants count different things: the entry point names the last step index, this
    # module holds the number of tape rows, which is one more. Stated as a relation, a shift of
    # the entry point's final step moves this assertion instead of passing a stale literal.
    assert atomic_policy.LAST_STEP == entry.LAST_STEP + 1


def test_the_tape_file_is_what_the_entry_point_demands_of_it():
    tapes = load_tapes()
    assert len(tapes) == 13
    assert all(len(tape) == atomic_policy.LAST_STEP for tape in tapes)


@pytest.mark.parametrize("step,expected", [
    (0, 0), (143, 0),
    (144, 3), (300, 3),
    (647, 3), (648, 2), (718, 2),
])
def test_the_plan_follows_the_same_two_switches_the_entry_point_uses(step, expected):
    identity = TapeIdentity()
    shops = ["BAKERY", "YARN_STORE", "PET_CAFE"]
    assert identity.plan_index(shops, step) == expected


def test_an_unmapped_shop_pair_stays_on_the_default_tape():
    identity = TapeIdentity()
    assert identity.plan_index(["BRUNCH_SPOT", "SMOOTHIE_SHOP"], 200) == 0


def test_the_encoders_one_hot_slot_marks_the_pre_route_window_apart():
    for step in range(0, atomic_policy.TAPE_ROUTE_STEP):
        assert atomic_policy.tape_plan_slot({"step": step, "town": {"unlocked_shops": []}}) == 13
    at_route = {"step": atomic_policy.TAPE_ROUTE_STEP,
                "town": {"unlocked_shops": ["PET_CAFE", "YARN_STORE"]}}
    assert atomic_policy.tape_plan_slot(at_route) == 5
    after_final = {"step": atomic_policy.TAPE_FINAL_PLAN_STEP,
                   "town": {"unlocked_shops": ["PET_CAFE", "YARN_STORE"]}}
    assert atomic_policy.tape_plan_slot(after_final) == 2


def test_the_identity_of_a_bare_observation_is_the_default_tape():
    assert atomic_policy.tape_plan_slot({}) == 13
    assert atomic_policy.tape_plan_slot(None) == 13


def test_a_tape_row_reads_farmer_first_and_survives_the_last_step():
    identity = TapeIdentity()
    for plan in range(len(identity.tapes)):
        units = identity.units(plan, atomic_policy.LAST_STEP - 1)
        assert units and units[0][0] in atomic_policy.UNIT_VERBS
        assert identity.units(plan, atomic_policy.LAST_STEP) == []


def test_the_widened_encoder_still_fits_the_registered_parameter_cap():
    assert atomic_policy.PARAMETERS <= atomic_policy.PARAMETER_CAP
    assert atomic_policy.GLOBAL_WIDTH == 79
    assert atomic_policy.SLOT_WIDTH == 17


def table_row(plan_slot, step, verb_index, tape_verb="PASS"):
    """A corpus row with one live worker slot, shaped the way the recorder writes it."""
    return {"plan_slot": plan_slot, "step": step,
            "slot_vectors": [[0.0] * atomic_policy.SLOT_WIDTH],
            "unit_targets": [[verb_index, 0, 0]], "tape_verbs": [tape_verb]}


def test_a_table_asks_the_step_it_never_saw_of_the_same_tape_and_slot():
    from tools.tape_identity_ceiling import TableOne

    fitting = [table_row(5, 200, atomic_policy.UNIT_VERBS.index("WATER")),
               table_row(5, 201, atomic_policy.UNIT_VERBS.index("WATER"))]
    table = TableOne.fit(fitting, lambda row, slot: (
        row["plan_slot"], row["step"], slot))
    unseen_step = table_row(5, 480, atomic_policy.UNIT_VERBS.index("WATER"))
    assert table.predict(unseen_step, 0) == atomic_policy.UNIT_VERBS.index("WATER")


def test_the_slot_majority_fallback_counts_the_band_and_not_only_the_last_row():
    from tools.tape_identity_ceiling import TableOne

    plant, water = (atomic_policy.UNIT_VERBS.index(name) for name in ("PLANT", "WATER"))
    fitting = [table_row(5, 200, plant)] * 7 + [table_row(5, 201, water)]
    table = TableOne.fit(fitting, lambda row, slot: (
        row["plan_slot"], row["step"], slot))
    # A tape never fitted at all: neither the fine key nor the tape-and-slot key exists,
    # so only the band-wide majority for that worker slot can answer, and it must say PLANT.
    unseeable_tape = table_row(8, 300, plant)
    assert table.predict(unseeable_tape, 0) == plant
