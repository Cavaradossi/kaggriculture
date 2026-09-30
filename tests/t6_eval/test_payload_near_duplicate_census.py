"""Contract tests for finding near-duplicate payloads before they enter the pool.

Why this instrument exists (measured 2026-09-30): the local notebook corpus yields 157 distinct agent
byte-objects and 133 of them are not in our payload pool by sha256. Hash-level dedupe calls all 133
"new", but at least two of them are the same object under a different byte:

  `836cbfb63358.py` versus the already-measured `63dde9e4f73e.py` differ in exactly one line,
  `_CA_MARGIN = -22.0` against `_CA_MARGIN = -15.0` - one constant, so rule 9 kills it before a game.

Buying a full 64-cluster edge for a knob variant costs 128 games and is forbidden anyway, so the
distance has to be computed at intake time. The distance deliberately ignores line ORDER (a multiset
symmetric difference): a reordered file is a small distance, which is the conservative direction here
- this instrument decides what to look at, and a reordered-but-identical-content file is caught by the
sha256 check the caller does first.
"""
from tools.payload_near_duplicate_census import (
    classify,
    line_distance,
    read_lines,
    nearest_held,
)


A = "def agent(obs):\n    x = 1\n    return x\n"
B = "def agent(obs):\n    x = 2\n    return x\n"
C = "def agent(obs):\n    x = 1\n    return x\n    # trailing note\n"


def test_identical_text_is_zero_lines_apart():
    assert line_distance(read_lines(A), read_lines(A)) == 0


def test_one_changed_constant_is_two_lines_apart():
    """A single reassigned literal removes one line and adds one."""
    assert line_distance(read_lines(A), read_lines(B)) == 2


def test_line_endings_do_not_count_as_a_difference():
    crlf = A.replace("\n", "\r\n")
    assert line_distance(read_lines(crlf), read_lines(A)) == 0


def test_reordering_is_not_counted_as_new_content():
    reordered = "    return x\n    x = 1\ndef agent(obs):\n"
    assert line_distance(read_lines(reordered), read_lines(A)) == 0


def test_one_inserted_line_is_one_apart():
    assert line_distance(read_lines(A), read_lines(C)) == 1


def test_a_single_line_change_classifies_as_a_knob_variant():
    assert classify(2) == "KNOB_VARIANT"


def test_an_identical_payload_classifies_as_a_duplicate():
    assert classify(0, bytes_equal=True) == "BYTE_IDENTICAL"


def test_an_eight_line_change_is_still_near_and_ninety_is_distinct():
    assert classify(8) == "NEAR_VARIANT"
    assert classify(9) == "MODERATE"
    assert classify(81) == "DISTINCT"


def test_nearest_held_reports_the_closest_file_and_its_distance():
    held = {"aaa": read_lines(A), "bbb": read_lines("x\ny\nz\n")}
    name, distance = nearest_held(read_lines(B), held)
    assert (name, distance) == ("aaa", 2)


def test_the_measured_pair_from_the_corpus_is_flagged_as_a_knob_variant():
    """The real object this was written for: 10,137 lines with one constant moved."""
    left = A + "_CA_MARGIN = -15.0\n"
    right = A + "_CA_MARGIN = -22.0\n"
    assert classify(line_distance(read_lines(left), read_lines(right))) == "KNOB_VARIANT"


def test_equal_lines_with_different_bytes_are_not_called_byte_identical():
    """The real case measured 2026-09-30: a held payload is the CRLF form of a mined one.

    `corpus_unpack_20260930/1816efad1aec.py` (1,047,778 B) and `payloads/701c0157cb5f.py`
    (1,055,130 B) carry the same 7,353 lines in the same order and the same last top-level
    callable, and differ by exactly one byte per line ending. Calling that "byte identical" is a
    false statement about the artefact, and this repository has already been bitten twice by
    CRLF-versus-LF producing two different canonicals of one source.
    """
    source = ["def agent(obs):", "    return 1", ""]
    lf = chr(10)
    crlf = chr(13) + lf
    distance = line_distance(read_lines(lf.join(source)), read_lines(crlf.join(source)))
    assert classify(distance) == "SAME_SOURCE_DIFFERENT_BYTES"


def test_truly_identical_bytes_keep_the_byte_identical_label():
    assert classify(0, bytes_equal=True) == "BYTE_IDENTICAL"
