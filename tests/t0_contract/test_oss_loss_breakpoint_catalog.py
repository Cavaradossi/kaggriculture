from tools.oss_loss_breakpoint_catalog import (
    cadence_match,
    classify_opponent,
    outcome_class,
    primary_label,
)


def test_cadence_match_13tape_hours():
    unlocks = [
        {"day": 0, "hour": 0, "total_quadrants": 1},
        {"day": 6, "hour": 7, "total_quadrants": 2},
        {"day": 11, "hour": 2, "total_quadrants": 3},
        {"day": 18, "hour": 2, "total_quadrants": 4},
    ]
    assert cadence_match(unlocks) is True


def test_crop_dusta_land3_day8_is_unknown():
    unlocks = [
        {"day": 0, "hour": 0, "total_quadrants": 1},
        {"day": 6, "hour": 9, "total_quadrants": 2},
        {"day": 8, "hour": 12, "total_quadrants": 3},
    ]
    assert classify_opponent(unlocks, {}, ["TOMATO", "WHEAT"]) == "unknown"
    assert cadence_match(unlocks) is False


def test_same_tape_cadence_without_tomato():
    unlocks = [
        {"day": 0, "hour": 0, "total_quadrants": 1},
        {"day": 6, "hour": 7, "total_quadrants": 2},
        {"day": 11, "hour": 2, "total_quadrants": 3},
    ]
    assert classify_opponent(unlocks, {}, ["WHEAT", "MELON"]) == "same-tape collision"


def test_outcome_classes():
    assert outcome_class(47413, 69183, 3) == "crater"
    assert outcome_class(125905, 134559, 3) == "close high score"
    assert outcome_class(111949, 113496, 4) == "close high score"
    assert outcome_class(55770, 60479, 3) == "close low score"


def test_primary_label_place_block_on_crater():
    row = {
        "opponent_identity": "unknown",
        "outcome_class": "crater",
        "our_max_quadrants": 3,
        "traces": {
            "place_animal_turns_after_288": 12,
            "full_order_slot_turns_after_288": 2,
        },
    }
    assert primary_label(row) == (
        "sale-window undersell or PLACE-animal blocked reservation"
    )
