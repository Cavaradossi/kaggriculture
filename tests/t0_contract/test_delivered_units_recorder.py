"""Contract tests for the delivered-unit recorder behind CARD-SOLD-UNIT-DOMINANCE-CENSUS gate G0.

The certificate only means something if the quantity is read from the engine's own commits, so these
tests pin what counts as a delivered unit and, more importantly, that the instrument reports a gap
when a coin goes missing rather than quietly reconciling less.
"""
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from tools import delivered_units_recorder as recorder  # noqa: E402

TOOL = os.path.join(ROOT, "tools", "delivered_units_recorder.py")
ACCEPTANCE = os.path.join(ROOT, "src", "agent", "experiments", "results",
                          "sold_unit_dominance_census_20260923", "g0_identity.json")

SELL_WOOL = (10, 0, "SELL", "WOOL", 240.0, True)


def test_only_committed_sells_count_as_delivered_units():
    rows = [SELL_WOOL,
            (11, 0, "SELL", "WOOL", 0.0, False),          # refused: the shed was empty
            (12, 0, "BUY_PRODUCT", "FERTILIZER", -60.0, True),  # bought in, not delivered out
            (13, 1, "SELL", "WHEAT", 25.0, True)]
    counts = recorder.delivered_counts(rows)
    assert counts == {"0": {"WOOL": {"units": 1, "revenue": 240.0}},
                      "1": {"WHEAT": {"units": 1, "revenue": 25.0}}}


def test_revenue_and_coin_totals_follow_the_rows_they_were_given():
    rows = [SELL_WOOL, (14, 0, "SELL", "WOOL", 180.0, True), (15, 0, "HIRE", None, -55.0, True)]
    wool = recorder.delivered_counts(rows)["0"]["WOOL"]
    assert (wool["units"], wool["revenue"]) == (2, 420.0)
    assert recorder.coin_delta_total(rows, 0) == 365.0


def test_a_coin_that_cannot_be_explained_shows_up_as_a_gap_not_as_reconciliation():
    """A recorder that sums less than the seat gained is a broken recorder, not a clean result."""
    steps = [{}, {}]
    steps[0] = [{"observation": {"farms": [{"money": 3000.0}]}}]
    steps[1] = [{"observation": {"farms": [{"money": 3240.0}]}}]
    rows = [SELL_WOOL]
    assert recorder.reconcile(rows, steps, 0)["gap"] == 0.0
    assert recorder.reconcile(rows[:-1], steps, 0)["gap"] == -240.0


def test_the_acceptance_record_itself_proves_the_instrument_fired():
    """Gate G0 read back: identical repeats, zero gaps everywhere, and real sales counted."""
    assert os.path.isfile(ACCEPTANCE), "gate G0 has not been recorded yet"
    with open(ACCEPTANCE, encoding="utf-8") as handle:
        report = json.load(handle)
    assert report["repeats_are_identical"] is True
    assert report["all_gaps_zero"] is True
    assert report["games"] >= 6
    assert sum(run["committed_sell_rows"] for run in report["runs"]) > 0
    assert all(run["statuses"] == ["DONE", "DONE"] for run in report["runs"])


def test_the_tool_refuses_to_run_without_an_opponent_or_an_output_path():
    for missing in ([], ["--opponent", "x"], ["--opponent", "x", "--seeds", "1"]):
        result = subprocess.run([sys.executable, TOOL] + missing, capture_output=True, text=True)
        assert result.returncode == 2, (missing, result.stderr[-200:])
