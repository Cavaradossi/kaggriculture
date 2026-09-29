"""Tests for the newest-loss divergence probe.

Why this exists: the probe's first version compared each seat's market orders as an unordered multiset, so
a game where the two seats placed the same four orders in a different sequence read as "identical play".
One such game is on record: a 100-coin loss where five rows differ only in the ORDER of the sell orders,
and the first cash divergence is on one of them. Order is not cosmetic in this engine - the market block
fills in sequence and each fill refreshes the price - so a census that asks "when do the two seats part
ways" has to compare sequences.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

import new_loss_divergence as nld


def test_the_same_orders_in_a_different_sequence_are_a_divergence():
    # The real shape: [SELL FERTILIZER 9, SELL WOOL 11] versus the same two orders swapped.
    left = {"action": {"market": [["SELL", "FERTILIZER", 9], ["SELL", "WOOL", 11]]}}
    right = {"action": {"market": [["SELL", "WOOL", 11], ["SELL", "FERTILIZER", 9]]}}
    assert nld.orders(left) != nld.orders(right)
    assert nld.diff(nld.orders(right), nld.orders(left)), "the probe must report who ordered what first"


def test_identical_sequences_still_compare_equal():
    left = {"action": {"market": [["SELL", "WHEAT", 5], ["HIRE"]]}}
    right = {"action": {"market": [["SELL", "WHEAT", 5], ["HIRE"]]}}
    assert nld.orders(left) == nld.orders(right)
    assert nld.diff(nld.orders(right), nld.orders(left)) == []


def test_an_absent_market_block_is_not_confused_with_an_empty_one():
    assert nld.orders({"action": {"market": []}}) == nld.orders({"action": {}}) == ()
