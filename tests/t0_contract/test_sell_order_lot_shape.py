"""Contract tests for the G0 bound arithmetic of CARD-SELL-ORDER-LOT-SHAPE-20260923.

The bound is the whole of this card's stop rule, so these tests are about whether it can be trusted as
an upper bound rather than as an estimate: a displaced unit must be credited with the best price that
product actually fetched later in the game, never with more, and never with a negative amount.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.sell_order_lot_shape import CAPS, bound_from_blocks, blocks_from_rows, quote_envelope


def rows_of(entries):
    return [(step, seat, operation, item, coins, committed)
            for step, seat, operation, item, coins, committed in entries]


def bound(entries, seat=0):
    grouped = blocks_from_rows(rows_of(entries), seat)
    return bound_from_blocks(grouped, quote_envelope(rows_of(entries)))


def test_single_unit_blocks_cost_nothing_and_a_deeper_block_is_charged_against_its_first_unit():
    game = [(24, 0, "SELL", "WHEAT", 30, True),
            (25, 0, "SELL", "WHEAT", 30, True), (25, 0, "SELL", "WHEAT", 26, True),
            (25, 0, "SELL", "WHEAT", 22, True)]
    result = bound(game)
    assert abs(result["walk_loss"] - (0 + (30 - 26) + (30 - 22))) < 1e-9


def test_ceiling_credits_only_a_better_later_quote_and_never_goes_negative():
    better_later = [(24, 0, "SELL", "WOOL", 40, True), (24, 0, "SELL", "WOOL", 30, True),
                    (48, 0, "SELL", "WOOL", 90, True)]
    worse_later = [(24, 0, "SELL", "WOOL", 40, True), (24, 0, "SELL", "WOOL", 30, True),
                   (48, 0, "SELL", "WOOL", 5, True)]
    assert bound(better_later)["recovery_ceiling_at_cap"]["1"] == 60.0
    assert bound(worse_later)["recovery_ceiling_at_cap"]["1"] == 0.0


def test_the_envelope_reads_either_seat_because_price_is_a_shared_inventory_function():
    parent_only = [(24, 0, "SELL", "MILK", 50, True), (24, 0, "SELL", "MILK", 40, True),
                   (72, 0, "SELL", "MILK", 80, True)]
    with_opponent = parent_only + [(72, 1, "SELL", "MILK", 120, True)]
    assert bound(parent_only)["recovery_ceiling_at_cap"]["1"] == 40.0
    assert bound(with_opponent)["recovery_ceiling_at_cap"]["1"] == 80.0


def test_ceiling_is_monotone_in_the_cap_and_zero_once_no_block_is_deeper_than_it():
    game = [(24, 0, "SELL", "WHEAT", 30, True), (24, 0, "SELL", "WHEAT", 20, True),
            (24, 0, "SELL", "WHEAT", 10, True), (48, 0, "SELL", "WHEAT", 31, True)]
    ceilings = bound(game)["recovery_ceiling_at_cap"]
    values = [ ceilings[str(cap)] for cap in CAPS]
    assert values == sorted(values, reverse=True)
    assert ceilings[str(max(CAPS))] == 0.0


def test_refused_and_other_seat_rows_do_not_enter_the_parents_bound():
    game = [(24, 0, "SELL", "WHEAT", 30, True), (24, 0, "SELL", "WHEAT", 0, False),
            (24, 1, "SELL", "WHEAT", 30, True), (24, 1, "SELL", "WHEAT", 1, True)]
    result = bound(game)
    assert result["per_product"]["WHEAT"]["units"] == 1
    assert result["per_product"]["WHEAT"]["blocks"] == 1
    assert result["walk_loss"] == 0.0


def test_an_empty_game_is_a_zero_not_a_crash():
    assert bound([]) == {"walk_loss": 0.0,
                         "recovery_ceiling_at_cap": {str(cap): 0.0 for cap in CAPS},
                         "per_product": {}}
