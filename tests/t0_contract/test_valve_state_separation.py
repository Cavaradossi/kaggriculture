"""Contract tests for the valve-off separation instrument (`tools/valve_state_separation.py`).

The instrument answered docs/RESEARCH.md §4.37 with "no day-20 feature separates valve-off
losses" and its numbers are cited in the ledger, but it had no test. These tests pin the three
things a wrong answer would hide behind:

* every feature must be written in the valve seat's own frame, so the two mirrored games of one
  seed average instead of cancelling;
* a cluster needs both seats, and a missing seat must refuse the cluster rather than price it from
  one game;
* the margin sign must follow which column the valve hash sits in, because the ladder table stores
  the pair in whichever order it was run.
"""
import json

import pytest

import tools.valve_state_separation as valve

BASES = {item: 100 for item in valve.PRODUCTS}


def observation(player, our_money, their_money, prices=None, inventory=None):
    farms = [{"money": 0, "animals": [], "unlocked_quadrants": []},
             {"money": 0, "animals": [], "unlocked_quadrants": []}]
    farms[player]["money"] = our_money
    farms[1 - player]["money"] = their_money
    farms[1 - player]["animals"] = ["cow"] * 3
    farms[1 - player]["unlocked_quadrants"] = ["N", "S"]
    return {"player": player,
            "market": {"prices": prices if prices is not None else dict(BASES),
                       "inventory": inventory if inventory is not None
                       else {item: 10 for item in valve.PRODUCTS}},
            "farms": farms}


def test_features_are_written_in_the_valve_seat_frame_on_both_seats():
    """Mirroring the seats must not flip the sign of a valve-relative feature."""
    seat_zero = valve.extract(observation(0, 5_000, 4_000), BASES)
    seat_one = valve.extract(observation(1, 5_000, 4_000), BASES)
    assert seat_zero["money_gap"] == pytest.approx(1_000.0)
    assert seat_one["money_gap"] == pytest.approx(1_000.0)
    assert seat_zero["our_money"] == seat_one["our_money"] == pytest.approx(5_000.0)
    assert seat_zero["opp_money"] == seat_one["opp_money"] == pytest.approx(4_000.0)
    assert (seat_zero["opp_animals"], seat_zero["opp_quads"]) == (3, 2)
    assert (seat_one["opp_animals"], seat_one["opp_quads"]) == (3, 2)


def test_a_price_exactly_at_base_counts_as_a_glut():
    """The rule counts `gap <= 0`, so equality is not a pass-through."""
    prices = {item: 120 for item in valve.PRODUCTS}
    prices["MILK"] = 100
    prices["WOOL"] = 99
    features = valve.extract(observation(0, 1, 1, prices=prices), BASES)
    assert features["glut_count"] == 2
    assert features["min_price_gap"] == pytest.approx(-1.0)
    assert features["mean_price_gap"] == pytest.approx((7 * 20 + 0 + (-1)) / 9)


def test_cluster_needs_both_seats_and_refuses_a_one_sided_seed(tmp_path, monkeypatch):
    monkeypatch.setattr(valve, "feature_dir", lambda: tmp_path)

    def write(seat, features):
        path = tmp_path / f"7__{seat}.json"
        path.write_text(json.dumps({"seed": 7, "seat": seat, "features": features}),
                        encoding="utf-8")

    write(0, {name: 1.0 for name in valve.FEATURE_NAMES})
    assert valve.cluster_feature(7) is None
    write(1, {name: 3.0 for name in valve.FEATURE_NAMES})
    averaged = valve.cluster_feature(7)
    assert averaged["money_gap"] == pytest.approx(2.0)
    assert set(averaged) == set(valve.FEATURE_NAMES)


def test_the_margin_sign_follows_which_column_the_valve_hash_sits_in(tmp_path):
    flipped = tmp_path / "edge.json"
    flipped.write_text(json.dumps({"table": [
        {"left": valve.RIGHT, "right": valve.LEFT,
         "cluster_margins": {"10": 400.0, "11": -250.0}},
        {"left": valve.LEFT, "right": valve.RIGHT,
         "cluster_margins": {"12": 100.0}},
        {"left": "aaaa", "right": "bbbb", "cluster_margins": {"13": 9_000.0}},
    ]}), encoding="utf-8")
    assert valve.load_labels(flipped) == {10: -400.0, 11: 250.0, 12: 100.0}


def test_a_document_without_the_valve_pair_refuses_instead_of_reading_empty(tmp_path):
    empty = tmp_path / "other.json"
    empty.write_text(json.dumps({"table": [
        {"left": "aaaa", "right": "bbbb", "cluster_margins": {"1": 10.0}}]}), encoding="utf-8")
    with pytest.raises(SystemExit):
        valve.load_labels(empty)


def test_balanced_accuracy_averages_both_classes_and_refuses_a_missing_one():
    assert valve.balanced_accuracy([True, True, False, False],
                                   [True, True, False, False]) == pytest.approx(1.0)
    # half the losses caught, half the wins wrongly flagged: 0.5 on both sides
    assert valve.balanced_accuracy([True, True, False, False],
                                   [True, False, True, False]) == pytest.approx(0.5)
    # a majority class alone must not read as a perfect score
    assert valve.balanced_accuracy([True] * 6, [True] * 6) is None
    assert valve.balanced_accuracy([False] * 6, [True] * 6) is None
