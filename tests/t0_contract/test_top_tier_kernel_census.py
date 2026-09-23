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
    already_held, author_of, group_kernels_by_author, position_of_authors,
    read_leaderboard, rows_with_releases,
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
