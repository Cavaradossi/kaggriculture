"""CARD-MARGINAL-SHED-ALLOCATION-20260930: the shed allocator must equalise marginal revenue.

Reads the shipped candidate bytes rather than a repo module, so a passing test describes the
artifact that would actually go online. Offline only: no engine episode is run here.
"""
from __future__ import annotations

import ast
import math
import pathlib
import statistics

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
CANDIDATE = ROOT / "src" / "agent" / "experiments" / "candidates" / "marginal_shed_allocation" / "main.py"

WANTED = ("_marginal_market_price", "_marginal_shed_allocation")
BLOCK_START = "# ---- marginal-revenue shed allocation"
BLOCK_END = "class _View:"


def load_candidate_functions():
    """Compile the shipped allocator block out of the candidate bytes.

    The candidate is a 9k-line package whose import time is seconds, and the allocator is a
    contiguous top-level block, so the block is lifted by its own anchors and compiled on its own.
    That keeps this a unit test while still measuring the code that would actually go online: a
    rename, a deleted constant, or a stray dependency on a payload helper all fail here.
    """
    source = CANDIDATE.read_text(encoding="utf-8")
    start = source.index(BLOCK_START)
    end = source.index(BLOCK_END, start)
    segment = source[start:end]
    tree = ast.parse(source)
    helpers = {n.name: ast.get_source_segment(source, n) for n in tree.body
               if isinstance(n, ast.FunctionDef) and n.name == "_int"}
    assert helpers, "the payload no longer defines _int, which the allocator calls"
    namespace = {}
    exec("from heapq import heapify, heappop, heappush\n"
         "from math import sqrt, log\n", namespace)
    exec(helpers["_int"], namespace)
    exec(compile(segment, str(CANDIDATE), "exec"), namespace)
    missing = [name for name in WANTED if name not in namespace]
    assert not missing, "candidate bytes define none of %s" % ", ".join(missing)
    return namespace["_marginal_market_price"], namespace["_marginal_shed_allocation"]


def engine_market_price():
    from kaggle_environments.envs.kaggriculture.kaggriculture import market_price
    return market_price


def test_the_embedded_price_curve_is_the_pinned_engines():
    """Known-answer control: the allocator's copy of the curve must match the engine exactly."""
    price, _ = load_candidate_functions()
    engine = engine_market_price()
    items = ["WHEAT", "CARROT", "TOMATO", "STRAWBERRY", "MELON", "EGG", "MILK", "WOOL", "FERTILIZER"]
    inventories = list(range(9_000, 11_001, 137)) + [10_000, 10_001, 10_500, 12_000]
    bad = []
    for item in items:
        for inventory in inventories:
            mine, theirs = price(item, inventory), engine(item, inventory)
            if mine != theirs:
                bad.append((item, inventory, mine, theirs))
    assert not bad, "curve disagrees with the engine on %d cells, first %s" % (len(bad), bad[:5])


def test_it_moves_units_from_the_steep_item_to_the_flat_one():
    """Two items both at nominal market inventory, where headline price says dump one of them.

    WOOL starts dearer (200 against MILK's 160) and declines quadratically, so the 40th WOOL unit
    is worth far less than the 1st; MILK declines linearly and steeply. Ranking by current price
    dumps all 40 WOOL before touching MILK, which is not the cash-maximising split.
    """
    _, allocate = load_candidate_functions()
    avail = {"WOOL": 40, "MILK": 40}
    inventory = {"WOOL": 10_000, "MILK": 10_000}
    need = 60
    chosen = allocate(avail, inventory, need)
    assert sum(chosen.values()) == need
    price, _ = load_candidate_functions()

    def revenue(plan):
        total = 0
        for item, qty in plan.items():
            start = inventory[item]
            total += sum(price(item, start + 1 + j) for j in range(qty))
        return total

    headline_greedy = {"WOOL": 40, "MILK": 20}
    assert revenue(chosen) >= revenue(headline_greedy), (
        "marginal allocation %s earns less than headline-price greedy %s"
        % (chosen, headline_greedy))
    assert chosen["WOOL"] < 40, "the quadratic item was still dumped, so nothing was reallocated"
    assert chosen["MILK"] > 20, "the linear item received no units moved off the quadratic one"


def test_it_never_sheds_more_than_asked_for_or_than_available():
    _, allocate = load_candidate_functions()
    avail = {"WHEAT": 5, "MILK": 3, "EGG": 2}
    inventory = {"WHEAT": 10_100, "MILK": 9_900, "EGG": 10_050}
    for need in range(1, sum(avail.values()) + 1):
        chosen = allocate(avail, inventory, need)
        assert 0 <= sum(chosen.values()) <= min(need, sum(avail.values()))
        for item, qty in chosen.items():
            assert 0 <= qty <= avail[item]


def test_a_single_available_item_sheds_the_whole_need():
    _, allocate = load_candidate_functions()
    chosen = allocate({"MILK": 50}, {"MILK": 10_000}, 30)
    assert chosen == {"MILK": 30}


def test_it_sheds_nothing_when_there_is_nothing_to_shed():
    _, allocate = load_candidate_functions()
    assert allocate({}, {"MILK": 10_000}, 10) == {}
    assert allocate({"MILK": 4}, {"MILK": 10_000}, 0) == {}


def test_an_exhausted_item_is_dropped_from_the_plan():
    _, allocate = load_candidate_functions()
    chosen = allocate({"WOOL": 2, "MILK": 30}, {"WOOL": 10_000, "MILK": 10_000}, 25)
    assert sum(chosen.values()) == 25
    assert chosen["WOOL"] <= 2


def test_the_allocator_is_deterministic_and_cheap():
    """Runs on every day-end overflow turn inside actTimeout, so cost is a shipped property."""
    _, allocate = load_candidate_functions()
    avail = {item: 12 for item in ["WHEAT", "CARROT", "TOMATO", "STRAWBERRY", "MELON",
                                   "EGG", "MILK", "WOOL", "FERTILIZER"]}
    inventory = {item: 10_000 for item in avail}
    runs = [allocate(avail, inventory, 60) for _ in range(200)]
    assert all(r == runs[0] for r in runs)
    elapsed = statistics.mean(_time_call(allocate, avail, inventory, 60) for _ in range(20))
    assert elapsed < 5.0, "allocation took %.3f ms; the turn budget cannot carry that" % elapsed


def _time_call(allocate, avail, inventory, need):
    import time
    start = time.perf_counter()
    allocate(avail, inventory, need)
    return (time.perf_counter() - start) * 1000.0
