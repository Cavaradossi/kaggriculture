"""Guards on the pair statistics the ladder report is built from.

Both defects these cover shipped silently and were only found by re-reading the numbers a
second time, so they are asserted rather than re-checked by hand.
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))

import tools.oss_ladder as ladder


def game(left, right, seed, seat, cash, bad=None):
    row = {"left": left, "right": right, "seed": seed, "seat": seat, "cash": cash}
    if bad is not None:
        row["bad"] = bad
    return row


def test_illegal_rows_are_counted_but_not_used_as_outcomes():
    """A crashed agent's cash is frozen, so its final number measures the crash, not the play.

    Measured 2026-09-24: one payload crashed part-way through 55 games; before this guard those
    rows entered the margins and handed its opponents large wins.
    """
    rows = [
        game("a", "b", 1, 0, [100, 50]),
        game("a", "b", 1, 1, [50, 100]),
        game("a", "b", 2, 0, [10, 999], bad=[600]),
        game("a", "b", 2, 1, [10, 999], bad=[600]),
    ]
    default = ladder.pair_stats(rows, "a", "b")
    assert default["illegal"] == 2
    assert default["clusters"] == 1, "the all-crashed seed must not contribute a cluster"
    assert default["mean_margin"] == 50

    opted_in = ladder.pair_stats(rows, "a", "b", include_illegal=True)
    assert opted_in["clusters"] == 2, "the opt-in flag must reproduce the old behaviour"


def test_a_pair_that_crashed_in_every_game_reports_no_games():
    """So the report can list it as dropped instead of attributing a fabricated margin."""
    rows = [game("a", "b", 1, 0, [1, 2], bad=[5]), game("a", "b", 1, 1, [2, 1], bad=[5])]
    stats = ladder.pair_stats(rows, "a", "b")
    assert stats["games"] == 0
    assert stats["illegal"] == 2


def test_seats_are_read_from_the_right_index():
    """`left` is loaded into index `seat`, so its cash is cash[seat] and not always cash[0].

    Reading cash[0] for both seats makes the two seats cancel exactly, which reads as
    'every pair is a tie' and is how a whole review round was misled.
    """
    rows = [game("a", "b", 1, 0, [300, 100]), game("a", "b", 1, 1, [100, 300])]
    stats = ladder.pair_stats(rows, "a", "b")
    assert stats["mean_margin"] == 200, "both seats favour a by 200"
    assert stats["positive"] == 1 and stats["negative"] == 0


def test_excluded_non_agents_are_a_named_list_in_the_config():
    """Exclusion is reviewable data, not a size heuristic: the heuristic is what let the stub in."""
    assert isinstance(ladder.EXCLUDED_NODES, dict)
    assert all(len(k) == 12 for k in ladder.EXCLUDED_NODES), "keys are sha256[:12]"
    assert all(isinstance(v, str) and len(v) > 20 for v in ladder.EXCLUDED_NODES.values()), \
        "every exclusion carries its reason"


def test_cluster_margins_agrees_with_pair_stats_and_exposes_the_cluster_count():
    """The one canonical seat rule.

    Card drivers that re-implemented this dropped comparisons whose control margin was missing and
    once lost 416 played games from a report, printing "no side effect" for a measurement that was
    never taken. pair_stats publishes counts; cluster_margins publishes the per-seed values a
    median needs, and the two must never disagree about what a cluster is worth.
    """
    rows = [
        game("a", "b", 1, 0, [100, 50]),
        game("a", "b", 1, 1, [50, 90]),          # mirrored seat: same game, roles swapped
        game("b", "a", 2, 0, [40, 80]),          # sides given in the opposite order
        game("a", "b", 3, 0, [10, 999], bad=[600]),
        game("a", "b", 3, 1, [10, 999], bad=[600]),
    ]
    margins = ladder.cluster_margins(rows, "a", "b")
    # seed 1: seat 0 gives 100-50=+50, the mirrored seat 1 row gives 90-50=+40 -> mean 45.
    # seed 2 arrives with the sides swapped in the file, and must still read as +40 for a.
    assert margins == {1: 45.0, 2: 40.0}, "each seed is one cluster, averaged over its seats"
    stats = ladder.pair_stats(rows, "a", "b")
    assert stats["clusters"] == len(margins) == 2
    assert stats["mean_margin"] == round(sum(margins.values()) / len(margins))
    assert ladder.cluster_margins(rows, "z", "y") == {}, "an unplayed pair must be empty, not zero"
