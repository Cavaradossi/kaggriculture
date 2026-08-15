from tools.top_tier_pressure_coverage import summarize_coverage


def test_pressure_coverage_separates_actionable_and_label_positive_rows():
    rows = [
        {
            "day": 9, "opponent_reachable": 30, "future_opponent_sell": 12,
            "self_executable_units": 6,
        },
        {
            "day": 10, "opponent_reachable": 30, "future_opponent_sell": 0,
            "self_executable_units": 0,
        },
        {
            "day": 11, "opponent_reachable": 0, "future_opponent_sell": 20,
            "self_executable_units": 4,
        },
        {
            "day": 12, "opponent_reachable": 99, "future_opponent_sell": 99,
            "self_executable_units": 99,
        },
    ]

    summary = summarize_coverage(
        rows, day_min=9, day_max=11, visible_threshold=24,
        sell_threshold=12, self_threshold=1,
    )

    assert summary["scoped_rows"] == 3
    assert summary["visible_pressure_rows"] == 2
    assert summary["label_positive_rows"] == 2
    assert summary["actionable_visible_rows"] == 1
    assert summary["visible_true_positive_rows"] == 1
    assert summary["missed_label_positive_rows"] == 1
    assert summary["false_visible_rows"] == 1
    assert summary["rates"]["precision_visible"] == 0.5
    assert summary["rates"]["recall_visible"] == 0.5
