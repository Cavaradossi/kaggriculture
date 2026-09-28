"""Contract tests for the competition kernel discovery listing.

`--discover` is how a later agent answers "is there new public code". Until 2026-09-28 it asked for
one page of 1000 rows, the API answered 100, and the tool had no test at all: the claim "the full
competition kernel listing" was printed over a tenth of the pool.
"""
from __future__ import annotations

import pytest

from tools.audit_open_source import EFFECTIVE_PAGE_SIZE, discover_sources


def test_discovery_pages_until_the_listing_actually_ends():
    def reader(page, page_size):
        if page < 3:
            return ["a/r%d_%d" % (page, index) for index in range(page_size)]
        return ["a/tail"]

    refs = discover_sources(page_reader=reader, page_size=100)
    assert len(refs) == 201
    assert len(set(refs)) == 201


def test_discovery_counts_a_ref_served_by_two_pages_once():
    refs = discover_sources(page_reader=lambda page, page_size: (
        ["shared/x", "page%d/y" % page] if page < 2 else ["shared/x"]), page_size=2)
    assert refs == ["shared/x", "page0/y"] or refs == ["shared/x", "page1/y"]
    assert refs.count("shared/x") == 1


def test_discovery_refuses_a_listing_that_never_reached_its_end():
    """A cap reached without exhaustion is not evidence of absence; it used to be reported as one."""
    with pytest.raises(RuntimeError, match="did not exhaust"):
        discover_sources(page_reader=lambda page, page_size: ["r"] * page_size,
                         page_size=10, max_pages=3)


def test_discovery_refuses_an_empty_listing_instead_of_reporting_no_arrivals():
    with pytest.raises(RuntimeError, match="came back empty"):
        discover_sources(page_reader=lambda page, page_size: [])


def test_an_oversized_page_request_is_clamped_to_the_measured_api_cap():
    """`--page-size 1000` returns 100 rows, so trusting the request would end the census at page 1."""
    asked = []

    def reader(page, page_size):
        asked.append(page_size)
        return ["r%d_%d" % (page, index) for index in range(100)] if page < 2 else ["tail"]

    refs = discover_sources(page_reader=reader, page_size=1000)
    assert set(asked) == {EFFECTIVE_PAGE_SIZE} == {100}
    assert len(refs) == 101, "100 rows on page one must not read as the whole listing"
