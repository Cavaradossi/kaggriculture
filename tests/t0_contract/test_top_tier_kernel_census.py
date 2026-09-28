"""Contract tests for the leaderboard to kernel census. Written before the census ran.

The census is selection evidence, not strength evidence, so these check the join and the
refusals rather than any number.
"""
from __future__ import annotations

import csv
import io
import zipfile

import pytest

from tools.top_tier_kernel_census import (
    already_held, author_of, exhaustive_listing, group_kernels_by_author,
    position_of_authors, rank_band_counts, read_leaderboard, rows_with_releases,
)

COLUMNS = ["Rank", "TeamId", "TeamName", "LastSubmissionDate", "Score",
           "SubmissionCount", "TeamMemberUserNames"]


def write_board(tmp_path, rows, name="board.csv"):
    handle = io.StringIO()
    writer = csv.writer(handle)
    writer.writerow(COLUMNS)
    for row in rows:
        writer.writerow(row)
    zip_path = tmp_path / "board.zip"
    with zipfile.ZipFile(zip_path, "w") as archive:
        archive.writestr(name, handle.getvalue())
    return zip_path


def test_a_board_that_parses_to_too_few_rows_is_called_a_parser_bug(tmp_path):
    # The real export carries thousands of teams. A small row count means the column names
    # or the filter are wrong, and the first version of this tool read only the top twenty
    # from a different command and would have written that as "the board is small".
    zip_path = write_board(tmp_path, [["1", "11", "Top", "2026-09-23", "3000.0", "2", "solo"]])
    with pytest.raises(ValueError, match="parser problem"):
        read_leaderboard(zip_path)


def test_the_export_columns_are_parsed_into_rows(tmp_path):
    rows = [[str(index + 1), str(100 + index), "Team%d" % index, "2026-09-23",
             "%.1f" % (3000 - index), "2", "user%d,other" % index]
            for index in range(600)]
    parsed = read_leaderboard(write_board(tmp_path, rows))
    assert len(parsed) == 600
    assert parsed[0]["TeamMemberUserNames"] == "user0,other"


def test_a_ref_splits_on_the_first_slash_only():
    assert author_of("aurax7/kaggriculture-shop-router-reactive-v7") == "aurax7"


def test_an_author_gets_the_best_row_among_the_teams_they_belong_to():
    board = [{"Rank": "30", "TeamId": "3", "TeamName": "Third", "Score": "2800.0",
              "TeamMemberUserNames": "Aurax7, Partner"},
             {"Rank": "9", "TeamId": "9", "TeamName": "Ninth", "Score": "3000.0",
              "TeamMemberUserNames": "partner"}]
    positions = position_of_authors(board, ["aurax7", "partner", "nobody"])
    assert positions["aurax7"]["best_rank"] == 30
    assert positions["partner"]["best_rank"] == 9
    assert positions["nobody"]["best_rank"] is None


def kernels(refs, sort="dateRun"):
    return {sort: [{"ref": ref, "title": ref.split("/")[-1], "lastRunTime": "x",
                    "totalVotes": "1"} for ref in refs]}


def test_the_same_kernel_listed_twice_by_different_sorts_counts_once():
    grouped = group_kernels_by_author({
        "dateRun": kernels(["a/one", "a/two"], sort="dateRun")["dateRun"],
        "voteCount": kernels(["a/one"], sort="voteCount")["voteCount"],
    })
    assert [entry["ref"] for entry in grouped["a"]] == ["a/one", "a/two"]


def test_only_teams_inside_the_cut_are_examined_and_members_are_matched():
    board = [{"Rank": "5", "TeamId": "5", "TeamName": "Five", "Score": "2900.0",
              "TeamMemberUserNames": "publisher, teammate", "LastSubmissionDate": "d",
              "SubmissionCount": "2"},
             {"Rank": "60", "TeamId": "60", "TeamName": "Sixty", "Score": "2700.0",
              "TeamMemberUserNames": "publisher", "LastSubmissionDate": "d",
              "SubmissionCount": "2"}]
    rows = rows_with_releases(board, group_kernels_by_author(kernels(["publisher/agent-v9"])),
                              top=50, known_tokens=["reactive"])
    assert [row["rank"] for row in rows] == [5]
    row = rows[0]
    assert row["kernel_count"] == 1
    assert row["published_kernels"][0]["matched_member"] == "publisher"
    assert row["published_kernels"][0]["already_held_by_name"] is False


def test_already_held_is_a_name_hint_and_not_the_hash_check():
    assert already_held("someone/shop-router-reactive-v7", "Shop Router Reactive V7",
                        ["router-reactive"]) is True
    assert already_held("someone/other-thing", "Other Thing", ["router-reactive"]) is False


def rows_for(page, page_size, total):
    """A synthetic listing: full pages until `total` rows have been served."""
    start = (page - 1) * page_size
    return [{"ref": "author%d/kernel%d" % (index % 7, index), "title": "t",
             "lastRunTime": "", "totalVotes": "0"}
            for index in range(start, min(start + page_size, total))]


def test_pages_are_read_until_one_comes_back_short():
    calls = []

    def reader(sort, page, page_size):
        calls.append((sort, page))
        return rows_for(page, page_size, total=250)

    listings, coverage = exhaustive_listing(100, sorts=("dateRun",), page_reader=reader)
    assert [page for _, page in calls] == [1, 2, 3]
    assert coverage["dateRun"] == {"pages": 3, "rows": 250, "reached_end": True}
    assert len(listings["dateRun"]) == 250


def test_a_listing_that_never_ends_is_refused_rather_than_reported_as_a_ceiling():
    def reader(sort, page, page_size):
        return rows_for(page, page_size, total=10 ** 9)

    with pytest.raises(ValueError, match="did not exhaust"):
        exhaustive_listing(100, sorts=("dateRun",), page_reader=reader, max_pages=5)


def test_a_row_served_twice_by_overlapping_pages_counts_once():
    def reader(sort, page, page_size):
        return [{"ref": "author/shared-kernel", "title": "t"},
                {"ref": "author/kernel-%d" % page, "title": "t"}] if page < 3 else [
                    {"ref": "author/shared-kernel", "title": "t"}]

    listings, coverage = exhaustive_listing(2, sorts=("dateRun",), page_reader=reader)
    refs = [row["ref"] for row in listings["dateRun"]]
    assert len(refs) == len(set(refs)) == coverage["dateRun"]["rows"]


def test_an_author_sits_in_exactly_one_placement_band():
    bands = rank_band_counts({"a": {"best_rank": 12}, "b": {"best_rank": 120},
                              "c": {"best_rank": 260}, "d": {"best_rank": 900},
                              "e": {"best_rank": 4100}, "f": {"best_rank": None}})
    assert bands == {"1-50": 1, "51-250": 1, "251-500": 1, "501-1000": 1, "1001+": 1,
                     "unplaced": 1}


def test_the_census_document_carries_the_triple_the_provenance_gate_demands(tmp_path, monkeypatch):
    """A census nobody may cite is not evidence, so the document itself is under test.

    AGENTS.md rule 1 wants `captured_at` + `source` + `kind` in the file. The version transplanted
    from exp/win/released-band-500-recruitment wrote two component sources and no `source`, so the
    gate read the file as external evidence missing a field and every number in it became uncitable.
    """
    import json
    import sys

    from tools import top_tier_kernel_census as census_tool

    rows = [[str(index), str(10000000 + index), "Team %d" % index, "2026-09-28 00:00:00",
             "%.1f" % (3000.0 - index / 10.0), "2", "solo"] for index in range(1, 601)]
    rows[599][0] = "600"
    rows[599][1] = "16658365"
    rows[599][2] = "OnlyFarms"
    rows[599][6] = "hoowoo"
    zip_path = write_board(tmp_path, rows)
    monkeypatch.setattr(census_tool, "exhaustive_listing", lambda page_size: (
        {"dateRun": [{"ref": "solo/kaggriculture-agent", "title": "the agent",
                      "lastRunTime": "2026-09-28 00:00:00.0", "totalVotes": "1"}]},
        {"dateRun": {"pages": 1, "rows": 1, "reached_end": True}}))
    census_out = tmp_path / "census.json"
    argv = [sys.argv[0], "--leaderboard-zip", str(zip_path),
            "--snapshot-out", str(tmp_path / "snapshot.json"),
            "--census-out", str(census_out), "--top", "50", "--band", "600"]
    monkeypatch.setattr(sys, "argv", argv)
    assert census_tool.main(argv[1:]) == 0
    document = json.loads(census_out.read_text(encoding="utf-8"))
    for field in ("captured_at", "source", "kind"):
        assert document.get(field), "the gate refuses a document missing " + field
    assert "top_tier_kernel_census.py" in document["source"]
    assert document["source"].split()[:2] == ["python", "tools/top_tier_kernel_census.py"], \
        "the recorded command must be the spelling a reader can actually re-run"
    assert document["source"].split()[2] == "--leaderboard-zip"
    snapshot = json.loads((tmp_path / "snapshot.json").read_text(encoding="utf-8"))
    assert all(snapshot.get(field) for field in ("captured_at", "source", "kind"))


def test_an_oversized_page_size_is_clamped_before_it_can_fake_the_end():
    """Ask for 200, get 100: the API does that on every page (measured 2026-09-28).

    Unguarded, `len(batch) < page_size` is true on page one and the census declares a 608-ref
    listing exhausted after reading 200 of it.
    """
    seen_sizes = []

    def reader(sort, page, page_size):
        seen_sizes.append(page_size)
        if page < 3:
            return [{"ref": "%s/p%d_r%d" % (sort, page, index)} for index in range(100)]
        return [{"ref": "%s/tail" % sort}]

    listings, coverage = exhaustive_listing(200, sorts=("dateRun",), page_reader=reader)
    assert set(seen_sizes) == {100}, "the clamp must reach the reader, not just the report"
    assert coverage["dateRun"] == {"pages": 3, "rows": 201, "reached_end": True}
    assert len(listings["dateRun"]) == 201
