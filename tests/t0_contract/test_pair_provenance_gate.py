"""Contract tests for the pre-flight card gate.

Two refusals this tool exists to make mechanical, both measured as waste rather than guessed:
- an edge that had already been played (3,078 games went to re-measuring edges an earlier card had
  already reported, because the author checked CLOSED_AXES and memory but not the ladder cache);
- a plan whose cluster count cannot resolve the funding line given the spread the engine actually
  shows (a real edge measured sd 3,872 per cluster while an inert-flag arm measured 43.6, so the
  required n is not a constant and must be computed from a named source).
"""
import pytest

from tools.pair_provenance_gate import (
    count_research_mentions,
    count_cache_rows,
    gate_decision,
    required_clusters,
)


def test_count_cache_rows_reads_both_file_orders(tmp_path):
    (tmp_path / "a__b__100__0.json").write_text("{}", encoding="utf-8")
    (tmp_path / "a__b__100__1.json").write_text("{}", encoding="utf-8")
    (tmp_path / "b__a__101__0.json").write_text("{}", encoding="utf-8")
    (tmp_path / "a__c__100__0.json").write_text("{}", encoding="utf-8")
    assert count_cache_rows(tmp_path, "a", "b") == 3
    assert count_cache_rows(tmp_path, "b", "a") == 3, "file order must not change the count"
    assert count_cache_rows(tmp_path, "a", "d") == 0


def test_count_research_mentions_only_reads_the_most_recent_sections():
    text = "\n".join([
        "### 4.10 old card", "mentions deadbeef1234 here", "",
        "### 4.11 recent card", "mentions deadbeef1234 and cafebabe0001", "",
        "### 4.12 recent card", "cafebabe0001 again",
    ])
    assert count_research_mentions(text, ["deadbeef1234"], sections=2) == 1
    assert count_research_mentions(text, ["deadbeef1234"], sections=3) == 2
    assert count_research_mentions(text, ["nothinghere999"], sections=3) == 0


def test_an_anchor_alone_is_not_an_already_reported_edge():
    """A famous incumbent named in its own sections must not close every screen against it.

    Measured 2026-09-30: `36812d632b18` is named 24 times in the recent sections, so the pair check
    reported "already reported" for nine bytes that had never been played or written about at all,
    and rule 28's required control edge could never be opened.
    """
    text = "\n".join([
        "### 4.11 recent card", "the incumbent 36812d632b18 beat three others here", "",
        "### 4.12 recent card", "newcomer aaaaaaaaaaaa is described, unpaired",
    ])
    assert count_research_mentions(text, ["aaaaaaaaaaaa", "36812d632b18"], sections=2) == 0


def test_only_a_section_naming_both_sides_counts_as_the_reported_edge():
    text = "\n".join([
        "### 4.12 recent card", "edge aaaaaaaaaaaa over 36812d632b18 measured +1338 per cluster", "",
        "### 4.13 recent card", "36812d632b18 again alone",
    ])
    assert count_research_mentions(text, ["aaaaaaaaaaaa", "36812d632b18"], sections=3) == 1


def test_required_clusters_follows_the_spread_and_the_line():
    # 2 * se <= line with se = sd / sqrt(n)  =>  n >= (2 * sd / line) ** 2
    assert required_clusters(sd=3872.0, funding_line=700.0) == 123  # ceil of (2*3872/700)**2 = 122.4
    assert required_clusters(sd=43.6, funding_line=700.0) == 1
    assert required_clusters(sd=1693.5, funding_line=700.0) == 24


def test_gate_decision_refuses_a_previously_played_edge():
    allowed, reasons = gate_decision(cache_rows=1026, research_mentions=0, planned_clusters=128,
                                     needed_clusters=122)
    assert not allowed
    assert any("cache" in r for r in reasons)

    allowed, reasons = gate_decision(cache_rows=0, research_mentions=4, planned_clusters=128,
                                     needed_clusters=122)
    assert not allowed
    assert any("RESEARCH" in r for r in reasons)

    allowed, reasons = gate_decision(cache_rows=0, research_mentions=0, planned_clusters=8,
                                     needed_clusters=122)
    assert not allowed
    assert any("clusters" in r for r in reasons)

    allowed, reasons = gate_decision(cache_rows=0, research_mentions=0, planned_clusters=128,
                                     needed_clusters=122)
    assert allowed and reasons == []


def test_missing_spread_is_refused_instead_of_defaulting():
    with pytest.raises(ValueError, match="sd"):
        required_clusters(sd=None, funding_line=700.0)
