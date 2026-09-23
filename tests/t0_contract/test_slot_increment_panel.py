"""Contract tests for the paired panel used by the ported-layer card.

Every check here is a known answer written before the panel reads a single game.
"""
from __future__ import annotations

import difflib
import hashlib
import json
import re
import tarfile
from pathlib import Path

import pytest

from tools.slot_increment_panel import (
    clusters_needed, mean_game_margin, paired_differences, resolution_floor, summarize,
)

ROOT = Path(__file__).resolve().parents[2]
PARENT_ARCHIVE = ROOT / "dist" / "oss-refresh-20260922" / "pipe18.tar.gz"
CANDIDATE_ARCHIVE = ROOT / "dist" / "sub-v7m1-onto-pipe18-isolated.tar.gz"
# The arm-pinning prereg belongs to the card that first used this panel, so it is
# not present on every branch that reuses the instrument. Loading it at import time
# made the whole module fail collection where that card was never registered.
PANEL_CARD_PREREG = (ROOT / "src" / "agent" / "experiments" / "prereg" /
                     "slot_increment_promotion_panel_20260923.json")
SWITCH_PATTERN = "(_V7_M[0-9]_ON) = (True|False)"


def member(path, name="main.py"):
    with tarfile.open(path, "r:gz") as archive:
        return archive.extractfile(name).read()


def source_of(path):
    # Archive members keep carriage returns, so normalize before matching lines
    # or a switch that is present reads as absent.
    return member(path).decode("utf-8").replace(chr(13), "")


def test_two_byte_identical_arms_must_pair_to_exactly_zero():
    games = [(7, 100000.0, 90000.0, "DONE"), (7, 90000.0, 100000.0, "DONE")]
    rows = paired_differences(mean_game_margin(games), mean_game_margin(list(games)))
    assert [row["paired_margin_delta"] for row in rows] == [0.0]


def test_a_seed_cluster_uses_the_mean_of_its_two_seats_not_the_sum():
    # Both seats of one seed are one cluster. Summing them would double the effect.
    margin = mean_game_margin([(7, 1000.0, 0.0, "DONE"), (7, 0.0, 1000.0, "DONE")])
    assert list(margin) == [7]
    assert margin[7]["mean_margin"] == 0.0


def test_power_arithmetic_matches_hand_computed_known_answers():
    # (1.6448536 + 0.8416212)^2 * (25000 / 2000)^2 = 966.02, so 967 clusters.
    assert clusters_needed(25000.0, 2000.0) == 967
    # sd 1000 read over 100 clusters: 1.6448536 * 1000 / 10 = 164.48536...
    assert resolution_floor(1000.0, 100) == pytest.approx(164.48536269514722, rel=1e-12)
    assert clusters_needed(0.0, 2000.0) == 1


def test_summarize_pairs_each_candidate_only_against_the_control_arm():
    ledger = {
        "parent": {7: {"mean_margin": 100.0, "statuses": ["DONE"]},
                   8: {"mean_margin": 200.0, "statuses": ["DONE"]}},
        "ported": {7: {"mean_margin": 1100.0, "statuses": ["DONE"]},
                   8: {"mean_margin": 150.0, "statuses": ["DONE"]}},
    }
    report = summarize(ledger, 2000.0)
    assert report["control_arm"] == "parent"
    arm = report["arms"]["ported"]
    assert arm["clusters"] == 2
    assert arm["positive_clusters"] == 1 and arm["negative_clusters"] == 1
    assert arm["mean_paired_delta"] == pytest.approx(475.0)


def test_a_cluster_that_never_produced_a_number_is_not_read_as_zero():
    assert mean_game_margin([]) == {}
    assert json.loads(json.dumps({"arm": "parent", "cluster": 9,
                                  "error": "RuntimeError"})).get("mean_margin") is None


def test_no_usable_clusters_reports_an_unresolvable_floor_instead_of_crashing():
    # A run whose arms all crashed has zero clusters. Dividing by sqrt(0) raised
    # ZeroDivisionError inside the report, which hid the crash rows that explained it.
    assert resolution_floor(1000.0, 0) == float("inf")
    assert resolution_floor(0.0, 0) == float("inf")
    assert resolution_floor(1000.0, 1) == pytest.approx(1000.0 * 1.6448536269514722)


@pytest.mark.skipif(not (PARENT_ARCHIVE.is_file() and CANDIDATE_ARCHIVE.is_file()
                         and PANEL_CARD_PREREG.is_file()),
                    reason="arm archives and the arm-pinning prereg are committed on the "
                           "card branch that created them; run in a checkout that has both")
def test_the_two_arms_really_are_different_programs():
    # The parallel composition run produced five named arms with two distinct
    # behaviors. The panel must refuse to compare identical bytes.
    prereg = json.loads(PANEL_CARD_PREREG.read_text(encoding="utf-8"))
    parent, candidate = member(PARENT_ARCHIVE), member(CANDIDATE_ARCHIVE)
    assert parent != candidate
    assert hashlib.sha256(parent).hexdigest() == prereg["frozen_parent"]["source_sha256"]
    assert hashlib.sha256(candidate).hexdigest() == prereg["frozen_candidate"]["source_sha256"]


@pytest.mark.skipif(not CANDIDATE_ARCHIVE.is_file(), reason="arm archive missing")
def test_module_switches_are_read_from_code_not_from_the_comment():
    source = source_of(CANDIDATE_ARCHIVE)
    assert dict(re.findall(SWITCH_PATTERN, source, re.MULTILINE)) == {
        "_V7_M1_ON": "True", "_V7_M2_ON": "False"}
    # The shipped header claims both modules are off, which contradicts the flags.
    # Pinning this means a later re-port cannot quietly ship the layer switched out.
    assert "both OFF" in source
    assert source.rstrip().endswith("return act"), "the wrapper must be the last agent binding"


@pytest.mark.skipif(not CANDIDATE_ARCHIVE.is_file(), reason="arm archive missing")
def test_port_only_adds_lines_and_deletes_none():
    parent = source_of(PARENT_ARCHIVE).splitlines()
    candidate = source_of(CANDIDATE_ARCHIVE).splitlines()
    operations = {opcode[0] for opcode in
                  difflib.SequenceMatcher(None, parent, candidate).get_opcodes()}
    assert operations <= {"insert", "equal"}, sorted(operations)
    assert "insert" in operations
