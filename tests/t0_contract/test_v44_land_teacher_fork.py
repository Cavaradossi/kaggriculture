from tools.run_v44_land_teacher_fork import (
    add_buy_land,
    first_buy_land_step,
    summarize,
)


def test_add_buy_land_appends_only_when_slot_available():
    action, changed = add_buy_land({"market": [["SELL", "WHEAT", 1]]})
    assert changed
    assert action["market"][-1] == ["BUY_LAND"]

    full, changed = add_buy_land({"market": [["SELL", "WHEAT", 1] for _ in range(10)]})
    assert not changed
    assert len(full["market"]) == 10

    existing, changed = add_buy_land({"market": [["BUY_LAND"]]})
    assert not changed
    assert existing["market"] == [["BUY_LAND"]]


def test_first_buy_land_step_reads_action_sequence():
    assert first_buy_land_step([{"market": []}, {"market": [["BUY_LAND"]]}]) == 1
    assert first_buy_land_step([{"market": []}]) is None


def test_summary_groups_by_offset_and_keeps_failures_visible():
    rows = [
        {"offset": 6, "outcome": 1.0, "delta": 5, "changed": True, "status": ["DONE", "DONE"]},
        {"offset": 6, "outcome": 0.5, "delta": 0, "changed": False, "status": ["DONE", "DONE"]},
        {"offset": 3, "outcome": 0.0, "delta": -7, "changed": True, "status": ["ERROR", "DONE"]},
    ]
    report = summarize(rows)
    assert report["6"]["wins"] == 1
    assert report["6"]["draws"] == 1
    assert report["6"]["changed_games"] == 1
    assert report["3"]["errors_or_failures"] == 1
