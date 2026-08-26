import pytest

from tools.contextual_option_dataset import assert_episode_disjoint, build_rows
from tools.contextual_option_policy import FEATURE_NAMES, PRODUCTION_CONTINUATION


def _obs():
    return {
        "player": 0,
        "day": 8,
        "hour": 0,
        "farms": [
            {"money": 3000, "hands": [], "unlocked_quadrants": ["NW"], "tiles": [[None] * 10 for _ in range(10)]},
            {"money": 3000, "hands": [], "unlocked_quadrants": ["NW"], "tiles": [[None] * 10 for _ in range(10)]},
        ],
        "private": {"shed": {}},
        "market": {"inventory": {}},
        "town": {},
    }


def test_build_rows_joins_current_state_to_engine_label_only():
    rows = build_rows(
        [{"episode_id": "e1", "day": 8, "split": "train", "observation": _obs()}],
        {"e1": {8: "expand_land_engine_min_cash"}},
        split="train",
    )
    assert rows[0]["label"] == "expand_land_engine_min_cash"
    assert rows[0]["label_provenance"] == "engine_counterfactual_teacher"
    assert rows[0]["behavior_clone"] is False
    assert set(rows[0]["features"]) == set(FEATURE_NAMES)


def test_build_rows_rejects_split_mismatch_or_missing_day():
    record = {"episode_id": "e1", "day": 8, "split": "validation", "observation": _obs()}
    with pytest.raises(ValueError, match="split mismatch"):
        build_rows([record], {"e1": {8: PRODUCTION_CONTINUATION}}, split="train")
    record["split"] = "train"
    with pytest.raises(ValueError, match="missing day"):
        build_rows([record], {"e1": {7: PRODUCTION_CONTINUATION}}, split="train")


def test_episode_disjoint_guard_rejects_cross_split_leakage():
    rows = [{"episode_id": "e1", "split": "train"}, {"episode_id": "e1", "split": "validation"}]
    with pytest.raises(ValueError, match="multiple splits"):
        assert_episode_disjoint(rows)

