"""Contract tests for the stage 1 fit and gate arithmetic.

No engine here: these pin how labels become paired gains, how cells become clusters, and where the
gate boundary sits, because a mis-aggregated cluster is exactly the mistake that reads a negative
as a pass.
"""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location(
    "tape_value_stage1", ROOT / "tools" / "tape_value_stage1.py")
stage1 = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(stage1)

KEYS = ["own_money", "inv_WHEAT", "shop_total"]


def label_rows(seed, seat, cash_by_arm):
    return [{"arm": arm, "seed": seed, "seat": seat, "cash": cash, "crash": ""}
            for arm, cash in cash_by_arm.items()]


def feature_rows(seed, seat, money):
    snapshot = {"own_money": money, "inv_WHEAT": 10.0, "shop_total": 2.0}
    return [{"seed": seed, "seat": seat, "features": {"69": snapshot, "143": dict(snapshot)}}]


def synthetic_dataset(count=24):
    """plan0 is better the richer we are at the fork, so a tree can find a real threshold."""
    labels, features = [], []
    for index in range(count):
        money = float(index)
        advantage = 4000.0 if money >= 12.0 else -3000.0
        for seat in (0, 1):
            labels.extend(label_rows(960048 + index, seat,
                                     {"base": 100000.0, "plan0": 100000.0 + advantage}))
            features.extend(feature_rows(960048 + index, seat, money))
    return labels, features


def test_gains_are_paired_inside_the_same_world():
    labels = label_rows(960048, 0, {"base": 100000.0, "plan0": 96000.0, "plan1": 104000.0})
    cells = stage1.build_cells(labels, feature_rows(960048, 0, 5.0), KEYS)
    assert len(cells) == 1
    assert cells[0]["gains"]["plan0"] == -4000.0
    assert cells[0]["gains"]["plan1"] == 4000.0
    assert cells[0]["gains"]["base"] == 0.0


def test_a_crashed_cell_or_a_missing_snapshot_stops_the_fit():
    labels = label_rows(960048, 0, {"base": 1.0}) + [
        {"arm": "plan0", "seed": 960048, "seat": 0, "cash": 0.0, "crash": "ZeroDivisionError"}]
    with pytest.raises(SystemExit, match="crashed"):
        stage1.build_cells(labels, feature_rows(960048, 0, 1.0), KEYS)
    broken = [{"seed": 960048, "seat": 0, "features": {"69": {"own_money": 1.0}}}]
    with pytest.raises(SystemExit, match="step 143"):
        stage1.build_cells(label_rows(960048, 0, {"base": 1.0}), broken, ["own_money"])


def test_both_seats_average_into_one_cluster_and_never_two():
    labels, features = synthetic_dataset(count=6)
    cells = stage1.build_cells(labels, features, KEYS)
    assert len(cells) == 12
    from tools.tape_value_forest import choose_arm, fit_forest
    fitted = fit_forest(cells, ["plan0"], KEYS, step="143", depth=3, rounds=40, min_leaf=2, seed=1)
    scored = stage1.paired_gain(cells, fitted, "143", margin=0.0)
    assert scored["clusters"] == 6, "six seeds must read as six clusters, not twelve cells"
    expected = {}
    for cell in cells:
        arm = choose_arm(fitted, cell["features"]["143"], margin=0.0, default_arm="base")
        expected.setdefault(str(cell["seed"]), []).append(cell["gains"][arm])
    assert {seed: round(sum(values) / len(values), 1)
            for seed, values in sorted(expected.items())} == scored["cluster_values"]
    assert 0.0 <= scored["trigger_rate"] <= 1.0


def test_the_forest_learns_the_threshold_and_the_gate_passes_on_it():
    labels, features = synthetic_dataset(count=24)
    cells = stage1.build_cells(labels, features, KEYS)
    fit_rows = [cell for cell in cells if cell["seed"] % 2 == 0]
    held = [cell for cell in cells if cell["seed"] % 2 == 1]
    from tools.tape_value_forest import fit_forest
    fitted = fit_forest(fit_rows, ["plan0"], KEYS, step="143", depth=3, rounds=80,
                        min_leaf=2, seed=1)
    scored = stage1.paired_gain(held, fitted, "143", margin=0.0)
    assert scored["mean_gain"] > 1500.0, scored
    assert stage1.gate_verdict(scored) is True


def test_the_gate_needs_the_mean_and_the_share_together():
    assert stage1.gate_verdict({"mean_gain": 1000.0, "positive_share": 0.25}) is True
    assert stage1.gate_verdict({"mean_gain": 999.9, "positive_share": 1.0}) is False
    assert stage1.gate_verdict({"mean_gain": 9000.0, "positive_share": 0.249}) is False


def zero_control(arms, keys):
    return {"keys": list(keys), "centre": [0.0] * len(keys), "spread": [1.0] * len(keys),
            "arms": {arm: {"coef": [0.0] * (len(keys) + 1), "alpha": 0.01} for arm in arms}}


def zero_model(arms, keys):
    return {"keys": list(keys), "arms": {arm: {"init": 0.0, "trees": []} for arm in arms}}


def test_the_error_column_scores_both_estimators_on_identical_targets():
    labels, features = synthetic_dataset(count=8)
    cells = stage1.build_cells(labels, features, KEYS)
    arms = sorted({arm for cell in cells for arm in cell["gains"] if arm != "base"})
    error = stage1.prediction_error(cells, zero_model(arms, KEYS), zero_control(arms, KEYS), "143")
    assert error["pairs"] == len(cells) * len(arms)
    # A table that always answers zero and a line that always answers zero tie the floor exactly,
    # which is what proves the floor column measures the same targets as the two estimators.
    assert error["primary"] == error["linear_control"] == error["predict_zero"]


def test_a_table_that_finds_the_pattern_beats_the_zero_floor():
    labels, features = synthetic_dataset(count=24)
    cells = stage1.build_cells(labels, features, KEYS)
    from tools.tape_value_forest import fit_forest
    fitted = fit_forest(cells, ["plan0"], KEYS, step="143", depth=3, rounds=80, min_leaf=2, seed=1)
    error = stage1.prediction_error(cells, fitted, zero_control(["plan0"], KEYS), "143")
    assert error["primary"] < error["predict_zero"], error
    assert error["linear_control"] == error["predict_zero"], "a zero line must sit on the floor"
