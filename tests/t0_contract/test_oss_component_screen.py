"""Contract tests for the screen driver's statistics and shape checks.

CARD-OSS-COMPONENT-INTEGRATION-ONTO-LADDER-BASE-20260923. No engine episode here: these pin the
judgement rules the gate applies to engine rows.
"""

import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("oss_component_screen",
                                              ROOT / "tools/oss_component_screen.py")
screen = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = screen
spec.loader.exec_module(screen)


def game(seed, own, other, seat_done=True):
    return (seed, own, other, "DONE" if seat_done else "CRASH")


def test_two_seats_of_one_seed_average_into_one_cluster():
    games = [game(1, 6000, 5000), game(1, 8000, 5000), game(2, 9000, 8500), game(2, 8000, 8500)]
    cash = screen.cluster_cash(games)
    assert cash == {1: 2000.0, 2: 0.0}


def test_a_crashed_seat_empties_its_cluster_rather_than_halving_it():
    cash = screen.cluster_cash([game(1, 5000, 4000), game(1, 0, 0, seat_done=False)])
    assert cash == {1: None}
    deltas, seen = screen.paired_deltas(cash, {1: 300.0})
    assert deltas == [] and seen == [1]


def test_identity_control_reads_exactly_zero_and_a_half_cluster_shift_does_not():
    control = {1: 100.0, 2: 200.0}
    identical, seen = screen.paired_deltas(control, dict(control))
    assert screen.summarize(identical)["one_sided_95_lower_bound"] == 0.0
    shifted, _ = screen.paired_deltas(control, {1: 150.0, 2: 200.0})
    assert screen.summarize(shifted)["clusters_ahead_of_control"] == 1


def test_resolution_floor_shrinks_with_clusters_not_with_seats():
    deltas = [100.0, -20.0, 60.0, 10.0]
    four = screen.summarize(deltas)
    eight = screen.summarize(deltas + deltas)
    assert eight["resolution_floor_at_this_many_clusters"] < four["resolution_floor_at_this_many_clusters"]


def test_cluster_margin_needs_both_seats():
    rows = {("ex", "arm", 7, 0): {"margin": 100.0, "status": "DONE"},
            ("ex", "arm", 7, 1): {"margin": None, "status": "CRASH"},
            ("ex", "arm", 8, 0): {"margin": 100.0, "status": "DONE"},
            ("ex", "arm", 8, 1): {"margin": 200.0, "status": "DONE"}}
    assert screen.cluster_margin(rows, "ex", "arm", 7, [7, 8]) is None
    assert screen.cluster_margin(rows, "ex", "arm", 8, [7, 8]) == 150.0


def test_shape_check_catches_the_two_ways_an_action_goes_illegal():
    assert screen.action_shape_problems({"farmer": ["NORTH"], "hands": [], "market": []}) == []
    too_many = {"farmer": ["PASS"], "hands": [],
                "market": [["SELL", "WHEAT", 1]] * 11}
    assert any("cap is 10" in problem for problem in screen.action_shape_problems(too_many))
    bad_verb = {"farmer": ["TELEPORT"], "hands": [], "market": []}
    assert any("unknown worker verb" in problem for problem in screen.action_shape_problems(bad_verb))
    untyped_quantity = {"farmer": ["PASS"], "hands": [], "market": [["SELL", "WHEAT", "lots"]]}
    assert any("not a number" in problem
               for problem in screen.action_shape_problems(untyped_quantity))
    unknown_order = {"farmer": ["PASS"], "hands": [], "market": [["SHORT", "WHEAT", 3]]}
    assert any("unparseable" in problem for problem in screen.action_shape_problems(unknown_order))


def test_the_base_own_empty_and_zero_slots_are_legal_shapes():
    """The base emits ~100 empty order slots and a few `SELL WHEAT 0` a season: the engine keeps
    the later race slots intact for both, so neither may read as an illegal action."""
    legal = {"farmer": ["PASS"], "hands": [],
             "market": [[], ["BUY_LAND"], ["HIRE"], ["SELL", "WHEAT", 0],
                        ["BUY_PRODUCT", "WHEAT", 3]]}
    assert screen.action_shape_problems(legal) == []
