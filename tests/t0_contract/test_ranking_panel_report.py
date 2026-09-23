"""Known-answer tests for the ranking report, written before any panel row exists.

These check the arithmetic and the refusals only. No game is run here.
"""
from __future__ import annotations

import json

import pytest

from tools import ranking_panel_report
from tools.ranking_panel_report import (
    compare_pairs, load_ledgers, pair_score, pair_verdicts, paired_statistic,
    per_program, tracked_arms_from, versus_reference,
)


def row(cluster, margin, share, statuses=("DONE", "DONE")):
    return {"cluster": cluster, "mean_margin": margin, "cluster_score": share,
            "statuses": list(statuses)}


def ledger(**arms):
    # Each keyword already holds a mapping of cluster number to row.
    return {name: dict(rows) for name, rows in arms.items()}


def test_two_arms_with_the_same_cluster_scores_pair_to_exactly_zero():
    panel = ledger(
        first={1: row(1, 100.0, 1.0), 2: row(2, -50.0, 0.5)},
        second={1: row(1, 100.0, 1.0), 2: row(2, -50.0, 0.5)},
    )
    stat = paired_statistic(panel, "first", "second")
    assert stat["resolvable"] and stat["clusters"] == 2
    assert stat["mean_win_share_difference"] == 0.0
    assert stat["one_sided_95_percent_lower_bound_win_share"] == 0.0
    assert stat["mean_margin_difference"] == 0.0


def test_a_win_on_every_cluster_has_a_lower_bound_equal_to_the_gain():
    panel = ledger(
        winner={1: row(1, 10.0, 1.0), 2: row(2, 20.0, 1.0), 3: row(3, 30.0, 1.0)},
        loser={1: row(1, 10.0, 0.0), 2: row(2, 20.0, 0.0), 3: row(3, 30.0, 0.0)},
    )
    stat = paired_statistic(panel, "winner", "loser")
    assert stat["mean_win_share_difference"] == 1.0
    # Identical gain on every cluster means zero spread, so the bound equals the mean.
    assert stat["one_sided_95_percent_lower_bound_win_share"] == 1.0
    assert stat["clusters_needed_for_share_gain_of_one_tenth"] == 1


def test_a_cluster_missing_from_one_arm_is_dropped_from_the_pair_and_counted():
    panel = ledger(
        first={1: row(1, 1.0, 1.0), 2: row(2, 1.0, 1.0), 3: row(3, 1.0, 1.0)},
        second={1: row(1, 0.0, 0.0), 2: row(2, 0.0, 0.0)},
    )
    stat = paired_statistic(panel, "first", "second")
    assert stat["clusters"] == 2
    assert per_program(panel)["first"]["clusters"] == 3


def test_one_cluster_reports_unresolvable_instead_of_a_number():
    panel = ledger(first={1: row(1, 1.0, 1.0)}, second={1: row(1, 0.0, 0.0)})
    stat = paired_statistic(panel, "first", "second")
    assert stat["resolvable"] is False
    assert "one_sided_95_percent_lower_bound_win_share" not in stat


def test_pair_score_is_the_mean_of_its_members_on_each_shared_cluster():
    panel = ledger(
        strong={1: row(1, 1.0, 1.0), 2: row(2, 1.0, 1.0)},
        weak={1: row(1, -1.0, 0.0), 2: row(2, -1.0, 0.0)},
        alone={1: row(1, 0.5, 0.5)},
    )
    assert pair_score(panel, ["strong", "weak"]) == {1: 0.5, 2: 0.5}
    # A member missing a cluster drops that cluster from the pair statistic.
    assert pair_score(panel, ["strong", "alone"]) == {1: 0.75}


def test_compare_pairs_matches_a_hand_computed_one_sided_bound():
    panel = ledger(
        tracked_one={1: row(1, 0.0, 0.5), 2: row(2, 0.0, 0.5)},
        tracked_two={1: row(1, 0.0, 0.5), 2: row(2, 0.0, 0.5)},
        alt_one={1: row(1, 0.0, 0.6), 2: row(2, 0.0, 0.8)},
        alt_two={1: row(1, 0.0, 0.6), 2: row(2, 0.0, 0.8)},
    )
    verdict = compare_pairs(panel, ["tracked_one", "tracked_two"],
                            ["alt_one", "alt_two"])
    # Deltas 0.1 and 0.3: mean 0.2, sd 0.14142135, se 0.1,
    # lower bound 0.2 - 1.6448536 * 0.1 = 0.0355146.
    assert verdict["clusters"] == 2
    assert verdict["alternative_minus_tracked_mean_win_share"] == pytest.approx(0.2)
    assert verdict["one_sided_95_percent_lower_bound"] == pytest.approx(0.03551464, abs=1e-6)
    assert verdict["clusters_alternative_better"] == 2


def test_an_error_row_is_not_read_as_a_zero_cluster():
    panel = {"broken": {1: {"cluster": 1, "error": "RuntimeError"}},
             "sound": {1: row(1, 5.0, 1.0)}}
    assert per_program(panel)["broken"]["clusters"] == 0
    assert paired_statistic(panel, "sound", "broken")["resolvable"] is False


def write_ledger(path, rows):
    path.write_text("\n".join(json.dumps(row) for row in rows), encoding="utf-8")
    return path


def test_a_duplicated_cluster_in_a_ledger_is_refused(tmp_path):
    rows = [{"arm": "a", "cluster": 7, "examiner": "main.py", "mean_margin": 1.0,
             "cluster_score": 1.0, "statuses": ["DONE"]}] * 2
    ledger_file = write_ledger(tmp_path / "ledger.jsonl", rows)
    with pytest.raises(ValueError, match="twice"):
        load_ledgers(["king=%s" % ledger_file])


def test_two_examiners_whose_rows_all_say_main_py_stay_separate(tmp_path):
    # The panel labels an examiner with the file name it was handed, and every arm
    # loads from main.py, so merging on that field would collapse three examiners
    # into one and turn 960 games into 320 rows of nonsense.
    first = write_ledger(tmp_path / "one.jsonl", [
        {"arm": "a", "cluster": 1, "examiner": "main.py", "mean_margin": 10.0,
         "cluster_score": 1.0, "statuses": ["DONE"]}])
    second = write_ledger(tmp_path / "two.jsonl", [
        {"arm": "a", "cluster": 1, "examiner": "main.py", "mean_margin": -40.0,
         "cluster_score": 0.0, "statuses": ["DONE"]}])
    panel = load_ledgers(["one=%s" % first, "two=%s" % second])
    assert sorted(panel) == ["one", "two"]
    assert panel["one"]["a"][1]["mean_margin"] == 10.0
    assert panel["two"]["a"][1]["mean_margin"] == -40.0


def test_a_ledger_without_a_label_is_refused(tmp_path):
    with pytest.raises(ValueError, match="LABEL=PATH"):
        load_ledgers([str(tmp_path / "missing_label.jsonl")])


PROGRAMS = [
    {"submission_id": "101", "artifact_id": "ART-A", "in_tracked_pair": True},
    {"submission_id": "102", "artifact_id": "ART-B", "in_tracked_pair": False},
    {"submission_id": "103", "artifact_id": "ART-C", "in_tracked_pair": True},
]


def test_the_tracked_pair_is_derived_from_the_registration():
    assert tracked_arms_from({"a": "101", "b": "102", "c": "103"}, PROGRAMS) == ["a", "c"]


def test_an_arm_that_the_registration_does_not_declare_is_refused():
    with pytest.raises(ValueError, match="not declared"):
        tracked_arms_from({"a": "101", "b": "999"}, PROGRAMS)


def test_arms_that_do_not_reproduce_the_registered_pair_are_refused():
    # Silently returning an empty tracked pair is what made the first run of this
    # report print "no pair wins" when nothing had actually been compared.
    with pytest.raises(ValueError, match="do not reproduce"):
        tracked_arms_from({"a": "101", "b": "102"}, PROGRAMS)


def test_a_pair_verdict_records_the_examiners_it_could_not_evaluate():
    panel = {"reactive_one": ledger(
        a={1: row(1, 0.0, 0.4), 2: row(2, 0.0, 0.4)},
        b={1: row(1, 0.0, 0.9), 2: row(2, 0.0, 0.9)},
        c={1: row(1, 0.0, 0.5), 2: row(2, 0.0, 0.5)})}
    verdicts = pair_verdicts(panel, ["a", "b", "c"], ["a", "c"],
                             ["reactive_one", "reactive_two"])
    entry = verdicts["a+b"]
    assert entry["skipped_examiners"] == ["reactive_two"]
    assert entry["beats_tracked_pair_on_all"] is False
    assert "reactive_one" in entry["on_reactive_examiners"]


def test_a_pair_clearly_above_the_tracked_pair_on_both_examiners_is_caught():
    panel = {}
    for examiner, alternative_share in (("reactive_one", 1.0), ("reactive_two", 1.0)):
        panel[examiner] = ledger(
            a={1: row(1, 0.0, 0.4), 2: row(2, 0.0, 0.4), 3: row(3, 0.0, 0.4)},
            b={1: row(1, 0.0, 1.0), 2: row(2, 0.0, 1.0), 3: row(3, 0.0, 1.0)},
            c={1: row(1, 0.0, 0.4), 2: row(2, 0.0, 0.4), 3: row(3, 0.0, 0.4)})
    verdicts = pair_verdicts(panel, ["a", "b", "c"], ["a", "c"],
                             ["reactive_one", "reactive_two"])
    assert verdicts["a+b"]["beats_tracked_pair_on_all"] is True


def test_versus_reference_compares_every_other_arm_against_one_reference():
    panel = ledger(parent={1: row(1, 0.0, 0.5), 2: row(2, 0.0, 0.5)},
                   challenger={1: row(1, 0.0, 1.0), 2: row(2, 0.0, 1.0)})
    compared = versus_reference(panel, "parent")
    assert list(compared) == ["challenger"]
    assert compared["challenger"]["mean_win_share_difference"] == 0.5
    assert compared["challenger"]["clusters"] == 2


def test_a_reference_that_is_not_in_the_ledger_is_an_error_not_an_empty_result():
    panel = ledger(only={1: row(1, 0.0, 1.0)})
    with pytest.raises(ValueError, match="not in this ledger"):
        versus_reference(panel, "absent")


def test_the_command_line_arguments_do_not_collide():
    # A duplicated option string kills the tool at parser construction, which is after
    # every unit test above still passes. Building the parser is the cheapest guard.
    with pytest.raises(SystemExit) as exit_info:
        ranking_panel_report.main(["--help"])
    assert exit_info.value.code == 0
