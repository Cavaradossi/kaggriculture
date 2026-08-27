import copy
import json

import pytest

from tools.contextual_option_policy import (
    FEATURE_NAMES,
    OPTION_NAMES,
    PRODUCTION_CONTINUATION,
    extract_macro_state,
    fit_centroid_model,
    model_fingerprint,
    rank_options,
    validate_model,
)


def _observation():
    return {
        "player": 0,
        "day": 8,
        "hour": 4,
        "farms": [
            {
                "money": 3250,
                "hands": [[4, 3]],
                "unlocked_quadrants": ["NW", "NE"],
                "tiles": [[None] * 10 for _ in range(10)],
            },
            {
                "money": 2800,
                "hands": [],
                "unlocked_quadrants": ["NW"],
                "tiles": [[None] * 10 for _ in range(10)],
            },
        ],
        "private": {"shed": {"WHEAT": 4, "FERTILIZER": 3}},
        "market": {"inventory": {"WHEAT": 9900, "MELON": 10300, "FERTILIZER": 9500}},
        "town": {},
    }


def _model():
    features = {name: 0.0 for name in FEATURE_NAMES}
    rows = [
        {"split": "train", "label": PRODUCTION_CONTINUATION, "features": features},
        {"split": "train", "label": "expand_land_engine_min_cash", "features": dict(features, day=8.0, paid_land=1.0)},
    ]
    return fit_centroid_model(rows, options=(PRODUCTION_CONTINUATION, "expand_land_engine_min_cash"))


def test_extractor_is_deterministic_and_uses_only_allowed_state():
    first = extract_macro_state(_observation())
    second = extract_macro_state(copy.deepcopy(_observation()))
    assert first == second
    assert first.valid is True
    assert set(first.as_dict()) == set(FEATURE_NAMES)
    assert first.as_dict()["paid_land"] == 1
    assert first.as_dict()["crew"] == 2
    assert first.as_dict()["shed_used"] == 7


def test_extractor_does_not_read_opponent_private_inventory():
    obs = _observation()
    state = extract_macro_state(obs)
    obs["private"]["shed"]["MELON"] = 99
    changed = extract_macro_state(obs)
    assert state.as_dict()["opponent_crop_total"] == changed.as_dict()["opponent_crop_total"]
    assert state.as_dict()["shed_used"] != changed.as_dict()["shed_used"]


def test_invalid_observation_falls_back_to_production():
    state = extract_macro_state({"player": 0})
    result = rank_options(state, _model())
    assert result["selected"] == PRODUCTION_CONTINUATION
    assert result["used_fallback"] is True
    assert result["reason"] == "invalid_state"


def test_invalid_time_or_cash_is_not_silently_normalized():
    obs = _observation()
    obs["day"] = -1
    assert extract_macro_state(obs).valid is False
    obs = _observation()
    obs["farms"][0]["money"] = "not-a-number"
    assert extract_macro_state(obs).valid is False


def test_model_fingerprint_and_invalid_model_fail_closed():
    model = _model()
    assert validate_model(model) == (True, "ok")
    assert model["fingerprint"] == model_fingerprint(model)
    broken = copy.deepcopy(model)
    broken["centroids"]["expand_land_engine_min_cash"]["day"] = float("inf")
    assert validate_model(broken)[0] is False
    assert rank_options(extract_macro_state(_observation()), broken)["selected"] == PRODUCTION_CONTINUATION


def test_rank_is_deterministic_and_feasible_filter_keeps_production():
    model = _model()
    state = extract_macro_state(_observation())
    first = rank_options(state, model, feasible=["expand_land_engine_min_cash"])
    second = rank_options(state, model, feasible=["expand_land_engine_min_cash"])
    assert first == second
    assert first["selected"] in (PRODUCTION_CONTINUATION, "expand_land_engine_min_cash")
    assert PRODUCTION_CONTINUATION in first["scores"]


def test_fit_rejects_non_train_rows_and_unknown_labels():
    features = {name: 0.0 for name in FEATURE_NAMES}
    with pytest.raises(ValueError, match="train-only"):
        fit_centroid_model([{"label": PRODUCTION_CONTINUATION, "features": features}])
    with pytest.raises(ValueError, match="train-only"):
        fit_centroid_model([{"split": "validation", "label": PRODUCTION_CONTINUATION, "features": features}])
    with pytest.raises(ValueError, match="unknown teacher label"):
        fit_centroid_model([{"split": "train", "label": "future_action", "features": features}])
    with pytest.raises(ValueError, match="duplicate option"):
        fit_centroid_model([], options=(PRODUCTION_CONTINUATION, PRODUCTION_CONTINUATION))


def test_model_is_json_serializable_and_option_zero_is_production():
    model = _model()
    json.dumps(model, sort_keys=True)
    assert model["options"][0] == PRODUCTION_CONTINUATION
    assert model["options"] == list(OPTION_NAMES[:2])
