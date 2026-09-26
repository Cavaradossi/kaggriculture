"""Contract tests for the gate 2 arithmetic and its fail-closed edges.

No engine seasons here. What is pinned is the bookkeeping a funding claim rests on: clusters must be
seed-level averages of both seats, the interval must be the one the gate names, a half-filled cluster
must stop the read, and the candidate must be built at the margin the signal gate used.
"""
import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SPEC_O = importlib.util.spec_from_file_location(
    "tape_value_overlay", ROOT / "tools" / "tape_value_overlay.py")
overlay = importlib.util.module_from_spec(SPEC_O)
SPEC_O.loader.exec_module(overlay)
SPEC = importlib.util.spec_from_file_location(
    "tape_value_stage2", ROOT / "tools" / "tape_value_stage2.py")
stage2 = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(stage2)


def cells(seed, selector_cash, base_cash, fired=False, parent_plan=0, applied=0):
    """Both arms at both seats of one cluster, offset by the given amounts."""
    rows = []
    for arm, cash in (("selector", selector_cash), ("base", base_cash)):
        for seat in (0, 1):
            rows.append({"arm": arm, "seed": seed, "seat": seat, "cash": cash + seat,
                         "statuses": ["DONE", "DONE"], "crash": "", "seconds": 6.0,
                         "feature_parity": "exact", "applied_plan": applied if arm == "selector" else None,
                         "parent_plan": parent_plan if arm == "selector" else None,
                         "selector_answer": (applied if fired and arm == "selector" else None)})
    return rows


def test_a_pair_is_a_seed_average_of_both_seats_and_the_difference_is_the_pair():
    rows = {}
    for seed, (selector, base) in {960208: (102000.0, 100000.0), 960209: (98000.0, 100000.0),
                                   960210: (104000.0, 100000.0), 960211: (101000.0, 100000.0)}.items():
        for row in cells(seed, selector, base):
            rows[(row["arm"], row["seed"], row["seat"])] = row
    read = stage2.paired_read(rows)
    assert read["clusters"] == 4
    assert read["selector_cash_mean"] == 101250.5        # the second seat of each cell carries +1
    assert read["base_cash_mean"] == 100000.5
    assert read["mean_gain_per_cluster"] == 1250.0
    assert read["cluster_values"] == {"960208": 2000.0, "960209": -2000.0, "960210": 4000.0,
                                      "960211": 1000.0}
    assert read["positive_clusters"] == 3
    assert read["positive_share"] == 0.75


def test_the_interval_is_the_one_the_gate_reads():
    # Known answer: clusters 2000, -2000, 4000, 1000 give mean 1250, sd 2500, se 1250,
    # and a one-sided 95 percent bound of 1250 - 1.6449*1250 = -806.1.
    rows = {}
    for seed, (selector, base) in {960208: (102000.0, 100000.0), 960209: (98000.0, 100000.0),
                                   960210: (104000.0, 100000.0), 960211: (101000.0, 100000.0)}.items():
        for row in cells(seed, selector, base):
            rows[(row["arm"], row["seed"], row["seat"])] = row
    read = stage2.paired_read(rows)
    assert read["cluster_sd"] == 2500.0
    assert read["standard_error"] == 1250.0
    assert read["one_sided_95_lower_bound"] == -806.1


def test_a_half_filled_cluster_stops_the_read_instead_of_dropping_a_seed():
    rows = {}
    for row in cells(960208, 102000.0, 100000.0):
        rows[(row["arm"], row["seed"], row["seat"])] = row
    for row in cells(960209, 98000.0, 100000.0):
        if row["seat"] == 1 and row["arm"] == "base":
            continue
        rows[(row["arm"], row["seed"], row["seat"])] = row
    with pytest.raises(ValueError, match="missing a seat"):
        stage2.paired_read(rows)


def test_a_crashed_or_non_done_cell_is_refused():
    rows = {}
    for row in cells(960208, 102000.0, 100000.0):
        rows[(row["arm"], row["seed"], row["seat"])] = row
    broken = dict(rows[("selector", 960208, 0)], crash="TimeoutError: examiner")
    rows[("selector", 960208, 0)] = broken
    with pytest.raises(ValueError, match="crashed"):
        stage2.paired_read(rows)
    rows = {}
    for row in cells(960208, 102000.0, 100000.0):
        rows[(row["arm"], row["seed"], row["seat"])] = dict(row, statuses=["DONE", "TIMEOUT"])
    with pytest.raises(ValueError, match="non-DONE"):
        stage2.paired_read(rows)


def test_the_trigger_rate_counts_cells_where_the_plan_actually_changed():
    rows = {}
    for row in cells(960208, 102000.0, 100000.0, fired=True, parent_plan=3, applied=7):
        rows[(row["arm"], row["seed"], row["seat"])] = row
    for row in cells(960209, 101000.0, 100000.0, fired=False, parent_plan=3, applied=3):
        rows[(row["arm"], row["seed"], row["seat"])] = row
    read = stage2.paired_read(rows)
    assert read["cells_where_the_table_changed_the_plan"] == 2
    assert read["trigger_rate"] == 0.5


def test_the_deployed_margin_is_read_from_the_signal_gate_not_retyped(tmp_path):
    model = {"keys": ["own_money"], "default_arm": "base",
             "arms": {"base": {"init": 0.0, "trees": []}, "plan3": {"init": 1.0, "trees": []}}}
    (tmp_path / "model.json").write_text(json.dumps(model), encoding="utf-8")
    (tmp_path / "stage1.json").write_text(json.dumps({"hyper_parameters": {"margin": 12.5}}),
                                          encoding="utf-8")
    manifest = stage2.build_selector(tmp_path / "model.json", tmp_path / "stage1.json", tmp_path)
    assert manifest["margin"] == 12.5
    assert manifest["margin_source"] == "stage1.json hyper_parameters"
    assert manifest["files"] == ["LICENSE.txt", "actions.json", "main.py"]
    (tmp_path / "stage1.json").write_text(json.dumps({"hyper_parameters": {}}), encoding="utf-8")
    with pytest.raises(SystemExit, match="no 'margin'"):
        stage2.build_selector(tmp_path / "model.json", tmp_path / "stage1.json", tmp_path)


def test_seeds_outside_the_registered_band_are_refused_before_any_season_runs():
    with pytest.raises(SystemExit, match="outside the registered band"):
        stage2.main(["--stage", "run", "--seeds", "960200-960209", "--workers", "1"])


def test_the_band_constants_match_the_preregistration():
    assert list(stage2.STAGE2_BAND) == list(range(960208, 960272))
    assert stage2.STAGE2_BAND == overlay.STAGE2_BAND
    # The tools are loaded separately here so identity is not available; what is pinned instead is
    # that stage2 declares the band once, by reference, and never re-derives it from a literal.
    lines = [line for line in (Path(ROOT) / "tools" / "tape_value_stage2.py")
             .read_text(encoding="utf-8").splitlines() if line.startswith("STAGE2_BAND")]
    assert len(lines) == 1 and "overlay.STAGE2_BAND" in lines[0], lines
    assert len(stage2.STAGE2_BAND) == 64
    assert stage2.BAR == 2000.0
    assert stage2.ARMS == ("selector", "base")
