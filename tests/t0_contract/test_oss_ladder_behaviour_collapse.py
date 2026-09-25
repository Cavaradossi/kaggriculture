"""Guards for the five ladder defects found by the 2026-09-25 implementation review.

Each test below was written before the corresponding change to tools/oss_ladder.py and
fails without it. The defects are all cases where the instrument reported a number that was
true of the graph rather than of the agents, so the tests plant graphs where the right answer
is known by construction.
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))

import tools.oss_ladder as ladder


def game(left, right, seed, seat, cash_left, cash_right, bad=None):
    """One cached row. `left` is loaded at index `seat`, so cash is [seat0, seat1]."""
    cash = [cash_left, cash_right] if seat == 0 else [cash_right, cash_left]
    row = {"left": left, "right": right, "seed": seed, "seat": seat, "cash": cash}
    if bad is not None:
        row["bad"] = bad
    return row


def tie_games(a, b, seeds, games_per_seed=2):
    """Games between a and b that end at exactly equal cash, both seats."""
    rows = []
    for seed in seeds:
        for seat in (0, 1):
            rows.append(game(a, b, seed, seat, 1000, 1000))
    return rows


# -----------------------------------------------------------------------------------------------
# Defect C: nodes are keyed by content hash, so two byte-distinct copies of one behaviour are
# two players. Identity has to collapse on observed behaviour, not on bytes.

def test_two_nodes_that_never_score_differently_are_one_behaviour():
    rows = tie_games("a", "b", [1, 2, 3, 4])
    classes = ladder.behaviour_classes(rows, {"a": "a", "b": "b", "c": "c"})
    assert classes, "four exact ties must form a class"
    assert len(classes) == 1
    assert sorted(classes[0]) == ["a", "b"]


def test_a_class_needs_four_games_not_one():
    """One tie is a possible outcome; four exact ties across four seeds is not."""
    rows = tie_games("a", "b", [1]) + game_rows_a_wins()
    classes = ladder.behaviour_classes(rows, {"a": "a", "b": "b"})
    assert classes == [], "a single tied seed must not merge two behaviours"


def test_behaviour_classes_are_transitive():
    """a==b and b==c means one behaviour, even if a and c never met."""
    rows = tie_games("a", "b", [1, 2, 3, 4]) + tie_games("b", "c", [1, 2, 3, 4])
    classes = ladder.behaviour_classes(rows, {"a": "a", "b": "b", "c": "c"})
    assert len(classes) == 1 and sorted(classes[0]) == ["a", "b", "c"]


def test_a_node_that_wins_sometimes_is_never_collapsed():
    rows = tie_games("a", "b", [1, 2]) + [game("a", "b", 3, 0, 2000, 1000),
                                          game("a", "b", 3, 1, 1000, 2000),
                                          game("a", "b", 4, 0, 2000, 1000),
                                          game("a", "b", 4, 1, 1000, 2000)]
    classes = ladder.behaviour_classes(rows, {"a": "a", "b": "b"})
    assert classes == []


def game_rows_a_wins():
    return [game("a", "b", 2, 0, 2000, 1000)]


# -----------------------------------------------------------------------------------------------
# Defect D: the mirrored seat is counted as a second sample. Measured on the real cache, 6,607
# of 7,488 seat-paired seed groups give the identical margin, so the game count doubles a
# sample that did not grow.

def test_a_seed_whose_two_seats_agree_counts_as_one_independent_measurement():
    rows = [game("a", "b", 1, 0, 300, 100), game("a", "b", 1, 1, 100, 300)]
    stats = ladder.pair_stats(rows, "a", "b")
    assert stats["games"] == 2
    assert stats["independent_measurements"] == 1, \
        "the same margin seen from both seats is one measurement"


def test_a_seed_whose_two_seats_disagree_counts_as_two():
    rows = [game("a", "b", 1, 0, 500, 100), game("a", "b", 1, 1, 150, 300)]
    stats = ladder.pair_stats(rows, "a", "b")
    assert stats["games"] == 2
    assert stats["independent_measurements"] == 2


# -----------------------------------------------------------------------------------------------
# Defect B: the panel is read as a ranking, but nothing states what margin the panel can see.
# The cache carries two independent seed bands, so the floor is measured, not assumed.

def test_resolution_floor_comes_from_cross_band_sign_agreement():
    big = [game("a", "b", s, 0, 1000 + 40000, 1000) for s in (1, 2)]
    big += [game("a", "b", s, 0, 1000 + 40000, 1000) for s in (101, 102)]
    # a small margin that flips sign between the two bands
    small = [game("c", "d", s, 0, 1000 + 90, 1000) for s in (1, 2)]
    small += [game("c", "d", s, 0, 1000 - 90, 1000) for s in (101, 102)]
    floor = ladder.resolution_floor(big + small, seen_band={101, 102})
    assert floor["pairs_tested"] == 2
    assert floor["flipping_pairs"] == ["c/d"] or floor["flipping_pairs"] == [["c", "d"]], \
        f"the pair that flips sign must be named: {floor}"
    assert floor["floor_coins"] > 90, \
        f"a band that disagrees about the winner sets a floor above its own margin: {floor}"
    assert floor["agreement_at_floor"] == 1.0


def test_resolution_floor_reports_no_floor_when_one_band_is_empty():
    rows = [game("a", "b", 1, 0, 2000, 1000)]
    floor = ladder.resolution_floor(rows, seen_band=set())
    assert floor["pairs_tested"] == 0
    assert floor["floor_coins"] is None


# -----------------------------------------------------------------------------------------------
# Defect E: an agent that played 43 of 117 opponents is not comparable to one that played 117,
# and Bradley-Terry charges nothing for the games that were never played.

def test_coverage_flags_name_the_sparsely_measured_nodes():
    dense = ["a", "b", "c", "d", "e"]
    edges = [(dense[i], dense[j]) for i in range(5) for j in range(i + 1, 5)]
    edges.append(("arrival", "a"))
    health = ladder.graph_health(edges)
    flags = ladder.coverage_flags(health, minimum_share=0.25)
    assert [f["node"] for f in flags] == ["arrival"]
    assert flags[0]["opponents"] == 1 and flags[0]["possible"] == 5


# -----------------------------------------------------------------------------------------------
# Defect F: the report's default used to be "read every band in the cache", which silently
# mixes a consumed campaign band with the tool's historical one.

def test_the_report_refuses_a_band_that_is_not_named():
    try:
        ladder.select_seed_band("")
    except SystemExit as exc:
        assert "band" in str(exc).lower(), f"the refusal must say why: {exc}"
    else:
        raise AssertionError("an unnamed band must be a hard stop, not a default")


def test_a_named_band_range_selects_its_seeds():
    assert ladder.select_seed_band("6456-6458") == {6456, 6457, 6458}


def test_a_single_seed_can_be_named():
    assert ladder.select_seed_band("6456") == {6456}
