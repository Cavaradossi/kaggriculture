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
    count_cache_clusters,
    count_cache_rows,
    gate_decision,
    required_clusters,
)


def test_a_win_share_line_needs_clusters_from_the_binomial_not_the_coin_spread():
    from tools import pair_provenance_gate
    # 2 * se <= line with se = sqrt(p*(1-p)/n) at the worst case p=0.5  =>  n >= 0.25*(2/line)**2
    assert pair_provenance_gate.required_share_clusters(0.20) == 25
    assert pair_provenance_gate.required_share_clusters(0.10) == 100
    assert pair_provenance_gate.required_share_clusters(0.05) == 400
    with pytest.raises(ValueError, match="share"):
        pair_provenance_gate.required_share_clusters(None)


def test_a_declared_share_line_replaces_the_coin_arithmetic_and_says_which_one_decided():
    """A card whose declared statistic is cluster win share must be judged against a share line.

    Measured 2026-09-30: the incumbent-vs-pipe18 edge has a per-cluster coin spread of 36,181.2,
    so the +700 coin line asks for 10,687 clusters (21,374 games) and the gate refuses the only
    reading that can still settle which byte wins more often. Rule 3 allows a different statistic;
    the power check could not express one, which silently turned "换统计量" into an illegal job.
    """
    from tools import pair_provenance_gate
    allowed, reasons = pair_provenance_gate.gate_decision(
        cache_rows=0, research_mentions=0, planned_clusters=64,
        needed_clusters=10687, share_needed_clusters=25)
    assert allowed and reasons == []

    allowed, reasons = pair_provenance_gate.gate_decision(
        cache_rows=0, research_mentions=0, planned_clusters=16,
        needed_clusters=10687, share_needed_clusters=25)
    assert not allowed
    assert any("win share" in r for r in reasons)


def test_a_first_reading_is_declared_only_when_the_cache_has_never_seen_the_pair():
    """A textual mention is not a measurement, but the claim has to stay checkable.

    Measured 2026-09-30: section 4.122 names 118f1ca60b4d and 03165654e70b in one sentence to say
    they are *different objects that were never paired*, and the mentions heuristic read that as
    "this edge is already reported". With 0 rows in the cache the job is a first reading, and the
    tool's own docstring warns that refusing a legal job is how the gate ends up being skipped.
    """
    from tools import pair_provenance_gate
    allowed, reasons = pair_provenance_gate.gate_decision(
        cache_rows=0, research_mentions=1, planned_clusters=64, needed_clusters=0,
        share_needed_clusters=25, declared_first_reading=True)
    assert allowed, reasons

    allowed, reasons = pair_provenance_gate.gate_decision(
        cache_rows=16, research_mentions=0, planned_clusters=64, needed_clusters=0,
        share_needed_clusters=25, declared_first_reading=True)
    assert not allowed
    assert any("nothing to declare" in r for r in reasons)


def test_a_prose_list_naming_both_hashes_is_not_reported_as_the_edge_being_reported():
    """A census paragraph that lists ten hashes must not block a genuinely new edge between two of them.

    Measured 2026-09-30: the first real candidate found against v9-3 was blocked because a write-up
    named its hash in one bullet and a different opponent's hash in another, hundreds of characters
    apart. Section membership is not the same statement as "this pair was compared".
    """
    filler = "".join("- filler %02d reports its own edge with a long sentence about margins and " \
                     "clusters and seeds so the paragraph is realistically wide\n" % i for i in range(12))
    text = "### 4.1 census\n\n- `aaaabbbbcccc` beat the field\n\n%s\n- `ddddddddeeee` beat others\n" % filler
    assert len(filler) > 400
    assert count_research_mentions(text, ["aaaabbbbcccc", "ddddddddeeee"], sections=30) == 0


def test_a_comparison_sentence_naming_both_hashes_is_reported_as_the_edge():
    text = "### 4.1 edge\n\n`aaaabbbbcccc` 对 `ddddddddeeee` 是 +946/簇。\n"
    assert count_research_mentions(text, ["aaaabbbbcccc", "ddddddddeeee"], sections=30) == 1


def test_a_declared_band_replication_is_allowed():
    """Rule 3's other permitted repeat: a settled edge re-measured on a NEW seed band.

    Without this mode the sanctioned falsification of a band-specific reading is blocked by the tool
    that exists to enforce the rules, which pushes the honest path back to skipping the gate.
    """
    allowed, reasons = gate_decision(cache_rows=128, research_mentions=1, planned_clusters=64,
                                     needed_clusters=37, existing_clusters=64, band_replication=True)
    assert allowed, reasons


def test_a_replication_claim_on_an_unmeasured_edge_is_refused():
    allowed, reasons = gate_decision(cache_rows=0, research_mentions=0, planned_clusters=64,
                                     needed_clusters=37, band_replication=True)
    assert not allowed, reasons
    assert "nothing to replicate" in reasons[0]


def test_continuing_an_underpowered_reading_is_allowed():
    """Rule 3 bars a *third* reading of a settled edge, not the completion of an unresolved one.

    The gate had no way to express that distinction, so the only legal repeat was refused and the
    honest workaround was to skip the gate - which is how a gate dies.
    """
    allowed, reasons = gate_decision(cache_rows=48, research_mentions=2, planned_clusters=64,
                                     needed_clusters=24, existing_clusters=24,
                                     continue_underpowered=True)
    assert allowed, reasons


def test_a_reading_that_already_reaches_sixty_four_clusters_may_not_be_continued():
    allowed, reasons = gate_decision(cache_rows=128, research_mentions=2, planned_clusters=64,
                                     needed_clusters=24, existing_clusters=64,
                                     continue_underpowered=True)
    assert not allowed
    assert any("64" in r for r in reasons)


def test_continuing_does_not_excuse_an_underpowered_plan():
    allowed, reasons = gate_decision(cache_rows=48, research_mentions=2, planned_clusters=8,
                                     needed_clusters=24, existing_clusters=24,
                                     continue_underpowered=True)
    assert not allowed
    assert any("clusters" in r for r in reasons)


def test_recent_sections_are_chosen_by_their_number_not_by_position_in_the_file():
    """RESEARCH.md is not ascending: the newest cards sit above older ones, so a tail window misses
    exactly the sections the check exists to catch. 4.84 reported an edge and the gate read 0 mentions.
    """
    older = ["### 4.%d old" % n for n in range(1, 6)]
    text = "\n".join(["### 4.99 newest", "reports cafebabe0001 against deadbeef1234 here", ""]
                     + older)
    # the newest section is first in the file, so a position-based tail window never sees it
    assert count_research_mentions(text, ["cafebabe0001", "deadbeef1234"], sections=2) == 1
    assert count_research_mentions(text, ["cafebabe0001", "deadbeef1234"], sections=1) == 1
    assert count_research_mentions(text, ["nothinghere999"], sections=5) == 0


def test_count_cache_clusters_counts_seeds_not_files(tmp_path):
    for seed, seat in ((100, 0), (100, 1), (101, 0), (101, 1), (102, 1)):
        (tmp_path / f"a__b__{seed}__{seat}.json").write_text("{}", encoding="utf-8")
    (tmp_path / "a__c__100__0.json").write_text("{}", encoding="utf-8")
    assert count_cache_clusters(tmp_path, "a", "b") == 3
    assert count_cache_clusters(tmp_path, "b", "a") == 3, "file order must not change the count"
    assert count_cache_clusters(tmp_path, "a", "d") == 0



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


def test_a_registered_brief_is_not_counted_as_a_reported_edge():
    """Naming a pair in a brief must not block the measurement the brief registers.

    Rule 1(a) reads RESEARCH.md for prior reports, but a brief has to name its control and its
    objects, so once a brief is merged the gate would refuse the very edge it announced.
    """
    text = (
        "### 4.2 第9卡判定\n- `aaa` 对 `bbb` 的边是 +120.0／簇，判负。\n"
        "### 4.3 第10卡简报（跑局前登记）\n- 对照冻结为 `bbb`，队列含 `aaa`，带次 900-915。\n"
    )
    assert count_research_mentions(text, ["aaa", "bbb"], sections=30) == 2
    assert count_research_mentions(text, ["aaa", "bbb"], sections=30,
                                   preregistered_section="4.3") == 1


def test_a_section_that_reports_a_margin_is_never_treated_as_a_brief():
    """The exemption has to stay honest: a section carrying a measured per-cluster number is a report."""
    text = "### 4.3 第10卡简报\n- 对照 `bbb`，队列 `aaa`，实测 +120.0／簇。\n"
    assert count_research_mentions(text, ["aaa", "bbb"], sections=30,
                                   preregistered_section="4.3") == 1


def test_a_prior_measurement_still_blocks_when_a_brief_is_declared():
    """The document exemption must never override the cache, which is the real prior run."""
    allowed, reasons = gate_decision(cache_rows=32, research_mentions=1, planned_clusters=128,
                                     needed_clusters=8, preregistered_section="4.3")
    assert not allowed
    assert any("cache" in r for r in reasons)
