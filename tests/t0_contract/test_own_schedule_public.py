"""Public-match summary helpers for uploaded 0909. Not a promotion gate."""
from tools.own_schedule_public import summarize_catalog, wdl_from_record, opponent_name
from tools.own_schedule_public_opponents import classify_seat, TAPE_LAND, TAPE_PEAK_PLANTS


def test_catalog_loss_is_cash_wdl_not_margin():
    document = {
        "episodes": [
            {
                "episode_id": 1,
                "self_play": False,
                "our_seat": 0,
                "teams": ["Hoo Woo", "SpaTaro"],
                "rewards": [100.0, 200.0],
            },
            {
                "episode_id": 2,
                "self_play": False,
                "our_seat": 1,
                "teams": ["Other", "Hoo Woo"],
                "rewards": [50.0, 80.0],
            },
            {
                "episode_id": 3,
                "self_play": True,
                "our_seat": None,
                "teams": ["Hoo Woo", "Hoo Woo"],
                "rewards": [1.0, 2.0],
            },
        ]
    }
    report = summarize_catalog(document)
    assert report["public_W"] == 1
    assert report["public_L"] == 1
    assert report["public_D"] == 0
    assert report["losses"][0]["opponent"] == "SpaTaro"
    assert wdl_from_record(document["episodes"][1]) == "W"
    assert opponent_name(document["episodes"][2]) == "self_play"


def test_same_land_and_peaks_is_tape_family_not_same_overlay():
    seat = {
        "land_unlocks": [
            {"day": 6, "hour": 7, "step_index": 151, "extra_land_count": 1},
            {"day": 11, "hour": 2, "step_index": 266, "extra_land_count": 2},
        ],
        "peak_plants": TAPE_PEAK_PLANTS,
        "peak_structures": 18,
        "operation_counts": {"BUY_SEED": 45, "HIRE": 278, "SELL": 225},
    }
    got = classify_seat(seat)
    assert tuple(tuple(item) for item in got["land"]) == TAPE_LAND
    assert got["family"] == "tape_family_likely"
    assert got["buy_seed"] == 45


def test_other_land_schedule_is_not_tape_family():
    seat = {
        "land_unlocks": [
            {"day": 5, "hour": 1, "step_index": 121, "extra_land_count": 1},
        ],
        "peak_plants": 40,
        "peak_structures": 10,
        "operation_counts": {},
    }
    assert classify_seat(seat)["family"] == "other_schedule"
