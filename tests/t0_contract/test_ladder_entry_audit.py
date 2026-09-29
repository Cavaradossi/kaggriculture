"""Contract tests for tools/ladder_entry_audit.py.

The audit exists because a wrong entry rule silently invalidated a recorded edge, so what must be pinned is
the detection itself: a payload whose last callable is `agent` is clean, a payload that defines `agent` and
then a different callable is reported as differing, and a cache band that mixes pre-field rows with post-field
rows must be flagged rather than reported as clean.
"""
from __future__ import annotations

import json
from pathlib import Path

from tools import ladder_entry_audit as A

AGENT_LAST = """
def agent(observation, configuration=None):
    return {"farmer": ["PASS"], "hands": [], "market": []}
"""

TWO_CALLABLES = """
def agent(observation, configuration=None):
    return _inner(observation)


def _inner(observation):
    return {"farmer": ["PASS"], "hands": [], "market": []}


def other_entry(observation, configuration=None):
    return _inner(observation)
"""

def build(tmp_path: Path):
    (tmp_path / "aaa111111111.py").write_text(AGENT_LAST, encoding="utf-8")
    (tmp_path / "bbb222222222.py").write_text(TWO_CALLABLES, encoding="utf-8")


def test_audit_flags_only_payloads_whose_last_callable_is_not_agent(tmp_path: Path):
    build(tmp_path)
    rows = {r["payload"]: r for r in A.audit(str(tmp_path))}
    assert rows["aaa111111111"]["differs_from_agent"] is False
    assert rows["aaa111111111"]["positional_entry"] == "agent"
    assert rows["bbb222222222"]["differs_from_agent"] is True
    assert rows["bbb222222222"]["positional_entry"] == "other_entry"
    assert rows["bbb222222222"]["module_agent"] == "agent"


def test_stems_filter_limits_the_audit(tmp_path: Path):
    build(tmp_path)
    got = A.audit(str(tmp_path), stems={"aaa111111111"})
    assert [r["payload"] for r in got] == ["aaa111111111"]


def test_payloads_sharing_a_name_prefix_stay_distinguishable(tmp_path: Path):
    """Known answer for the 09-29 defect: four payloads staged on 09-26 all begin `arrivals2026`,
    and the audit keyed rows by `stem[:12]`, so four files became one indistinguishable key that no
    cache row could be joined back to. The key is the ladder's own handle - the full stem - and the
    content hash rides beside it so byte-identical copies are still visible."""
    (tmp_path / "arrivals20260926_alpha.py").write_text(AGENT_LAST, encoding="utf-8")
    (tmp_path / "arrivals20260926_beta.py").write_text(TWO_CALLABLES, encoding="utf-8")
    rows = {r["payload"]: r for r in A.audit(str(tmp_path))}
    assert set(rows) == {"arrivals20260926_alpha", "arrivals20260926_beta"}
    assert rows["arrivals20260926_alpha"]["differs_from_agent"] is False
    assert rows["arrivals20260926_beta"]["differs_from_agent"] is True
    assert len({r["content_sha12"] for r in rows.values()}) == 2
    copy = tmp_path / "arrivals20260926_gamma.py"
    copy.write_text((tmp_path / "arrivals20260926_alpha.py").read_text(encoding="utf-8"),
                    encoding="utf-8")
    again = {r["payload"]: r for r in A.audit(str(tmp_path))}
    assert (again["arrivals20260926_gamma"]["content_sha12"]
            == again["arrivals20260926_alpha"]["content_sha12"])


def write_row(cache, left, right, seed, seat, entry=None):
    row = {"left": left, "right": right, "seed": seed, "seat": seat, "cash": [1000, 900], "bad": []}
    if entry:
        row["entry"] = entry
    (cache / ("%s__%s__%d__%d.json" % (left, right, seed, seat))).write_text(
        json.dumps(row), encoding="utf-8")


def test_coverage_counts_pre_field_and_post_field_rows(tmp_path: Path):
    left, right = "aaa111111111", "bbb222222222"
    write_row(tmp_path, left, right, 10, 0)
    write_row(tmp_path, left, right, 10, 1)
    write_row(tmp_path, left, right, 11, 0, {left: "other_entry", right: "agent"})
    write_row(tmp_path, left, right, 11, 1, {left: "other_entry", right: "agent"})
    got = A.coverage(str(tmp_path), left, right, 0, 100)
    assert got["rows_without_entry_field"] == 2
    assert got["rows_with_entry_field"] == 2
    assert got["entry_names:agent,other_entry"] == 2


def test_main_reports_a_mixed_band(tmp_path: Path, capsys):
    left, right = "aaa111111111", "bbb222222222"
    write_row(tmp_path, left, right, 20, 0)
    write_row(tmp_path, left, right, 21, 0, {left: "agent", right: "agent"})
    out = tmp_path / "coverage.json"
    A.main(["coverage", "--cache", str(tmp_path), "--left", left, "--right", right,
            "--seed-band", "0-99", "--out", str(out)])
    document = json.loads(out.read_text(encoding="utf-8"))
    assert document["mixed_band"] is True
    assert document["counts"]["rows_without_entry_field"] == 1


def test_a_payload_that_cannot_be_executed_is_flagged_not_silently_equal(tmp_path: Path):
    """`get_last_callable` execs the source, so a missing import must become needs_human_review."""
    (tmp_path / "ccc333333333.py").write_text(
        "from kaggriculture.agents.scenario_agent import agent\n", encoding="utf-8")
    row = A.audit(str(tmp_path))[0]
    assert row["status"] == "needs_human_review"
    assert row["differs_from_agent"] is False, "an unresolved payload may not be reported as clean-equal"
    assert row["positional_error"], "the reason has to be recorded, not just the verdict"
