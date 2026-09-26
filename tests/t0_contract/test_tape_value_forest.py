"""Contract tests for the value model that picks which continuation to follow.

The important property is not prediction quality, it is that the thing that runs online is the
same function that was fitted offline: the export parity test below is what makes the deliverable
claim "model exportable" a verified statement rather than an intention.
"""
import importlib.util
import math
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location(
    "tape_value_forest", ROOT / "tools" / "tape_value_forest.py")
forest = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(forest)

KEYS = ["own_money", "shop_total", "inv_WHEAT"]


def make_cells(count=40, arm="plan3"):
    """One arm is better when own_money is high, the other when it is low; base is always middling."""
    cells = []
    for index in range(count):
        money = float(index)
        cells.append({
            "seed": 960000 + index, "seat": 0,
            "features": {"69": {"own_money": money, "shop_total": money % 4,
                                "inv_WHEAT": 100.0 - money}},
            "gains": {arm: (money - 20.0) if money >= 20 else (20.0 - money) * 0.5,
                      "plan7": 10.0 - money * 0.4, "base": 0.0},
        })
    return cells


def test_folds_never_split_the_two_seats_of_one_seed():
    rows = [{"seed": 7, "seat": 0}, {"seed": 7, "seat": 1}, {"seed": 8, "seat": 0},
            {"seed": 8, "seat": 1}, {"seed": 9, "seat": 0}, {"seed": 10, "seat": 0}]
    folds = forest.folds_by_cluster(rows, folds=2)
    assert len(folds) == 2
    for fold in folds:
        by_seed = {}
        for row in fold:
            by_seed.setdefault(row["seed"], set()).add(row["seat"])
        assert all(seats == {0, 1} or len(seats) == 1 for seats in by_seed.values())
        seen = [seed for seed in by_seed if len(by_seed[seed]) == 1 and seed in (7, 8)]
        assert not seen, "seed %s was split across a fold boundary" % seen
    with pytest.raises(ValueError, match="clusters"):
        forest.folds_by_cluster(rows, folds=5)


def test_the_forest_finds_a_threshold_the_linear_fit_cannot():
    cells = make_cells()
    model = forest.fit_forest(cells, arms=["plan3", "plan7"], keys=KEYS,
                              depth=3, rounds=60, min_leaf=4, seed=11)
    high = {"own_money": 38.0, "shop_total": 2.0, "inv_WHEAT": 62.0}
    low = {"own_money": 2.0, "shop_total": 2.0, "inv_WHEAT": 98.0}
    assert forest.choose_arm(model, high, margin=0.0, default_arm="base") == "plan3"
    assert forest.choose_arm(model, low, margin=0.0, default_arm="base") == "plan7"


def test_the_margin_guard_keeps_the_parents_own_tape():
    cells = [{"seed": 1, "seat": 0, "features": {"69": {"own_money": 1.0, "shop_total": 0.0,
                                                        "inv_WHEAT": 1.0}},
              "gains": {"plan0": 5.0, "base": 0.0}}]
    model = forest.fit_forest(cells, arms=["plan0"], keys=KEYS, depth=2, rounds=10,
                              min_leaf=1, seed=3)
    assert forest.choose_arm(model, cells[0]["features"]["69"], margin=0.0,
                             default_arm="base") == "plan0"
    assert forest.choose_arm(model, cells[0]["features"]["69"], margin=6.0,
                             default_arm="base") == "base"


def test_the_compiled_table_decides_exactly_like_the_fitted_model():
    """Export parity: what ships is a literal decision table with the same answers."""
    cells = make_cells(count=60)
    model = forest.fit_forest(cells, arms=["plan3", "plan7"], keys=KEYS,
                              depth=3, rounds=60, min_leaf=4, seed=11)
    source = forest.compile_pure_python(model, keys=KEYS, margin=2.0, default_arm="base")
    assert "import" not in source and "numpy" not in source
    namespace = {}
    exec(compile(source, "compiled_selector", "exec"), namespace)
    disagreements = 0
    for cell in cells:
        features = cell["features"]["69"]
        if namespace["decide"](features) != forest.choose_arm(model, features, margin=2.0,
                                                             default_arm="base"):
            disagreements += 1
    assert disagreements == 0, "%d of %d rows decided differently after export" % (
        disagreements, len(cells))


def test_a_missing_feature_field_fails_closed_instead_of_imputing():
    cells = make_cells(count=6)
    model = forest.fit_forest(cells, arms=["plan3"], keys=KEYS, depth=2, rounds=5,
                             min_leaf=2, seed=1)
    with pytest.raises(KeyError, match="own_money"):
        forest.predict_gains(model, {"shop_total": 1.0, "inv_WHEAT": 1.0}, KEYS)


def test_a_flat_label_surface_selects_nothing():
    rows = [{"seed": 1 + index, "seat": 0,
             "features": {"69": {"own_money": float(index), "shop_total": 0.0,
                                 "inv_WHEAT": 0.0}},
             "gains": {"plan0": 0.0}} for index in range(12)]
    model = forest.fit_forest(rows, arms=["plan0"], keys=KEYS, depth=3, rounds=20,
                              min_leaf=2, seed=5)
    assert all(abs(forest.predict_gains(model, row["features"]["69"], KEYS)["plan0"]) < 1e-6
               for row in rows)
