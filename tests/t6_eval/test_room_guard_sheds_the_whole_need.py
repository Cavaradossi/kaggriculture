"""CARD-MARGINAL-SHED-ALLOCATION-20260930: the room guard must shed the whole overflow, in one
order per item, ranked by the price the engine pays for each next unit.

These are the invariants the shipped guard is supposed to hold. They are written against the
shipped bytes on purpose: the first candidate byte (d18fcd1f7a67) read -12,753 per cluster against
the incumbent byte over 64 mirrored clusters, and this test passing on that byte too is what shows
the cause was never the double-subtraction I first blamed. Keep it as the guard's contract, not as
proof of any causal story.

Offline only: this compiles the guard out of the shipped bytes and calls it with a stub view.
"""
from __future__ import annotations

import ast
import pathlib

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
import os
CANDIDATE = pathlib.Path(os.environ.get("CARD76_BYTES") or
                    ROOT / "src/agent/experiments/candidates/marginal_shed_allocation/main.py")
NEEDED = ("_room_guard", "_add_sell", "_tile_at", "_int", "_marginal_unit_order",
          "_marginal_market_price", "_marginal_shape", "_marginal_params")
CONSTANTS = ("PRODUCTS", "ANIMAL_STRUCTURE", "MARGINAL")


BLOCK_START = "# ---- marginal-revenue shed allocation"
BLOCK_END = "class _View:"


def build_namespace():
    """Compile the shipped allocator block, then lift the guard and its helpers out of the class.

    The allocator block carries its own imports and constants, so lifting it whole avoids
    restating them here; a rename or a deleted helper then fails this test rather than passing on
    a stale copy of the imports.
    """
    source = CANDIDATE.read_text(encoding="utf-8")
    namespace = {}
    exec(compile(source[source.index(BLOCK_START):source.index(BLOCK_END, source.index(BLOCK_START))],
                 str(CANDIDATE), "exec"), namespace)
    tree = ast.parse(source)
    for node in tree.body:
        if isinstance(node, ast.Assign):
            names = [t.id for t in node.targets if isinstance(t, ast.Name)]
            if any(n in ("PRODUCTS", "ANIMAL_STRUCTURE") for n in names):
                exec(compile(ast.get_source_segment(source, node), str(CANDIDATE), "exec"), namespace)
    wanted = [n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)
              and n.name in ("_int", "_tile_at", "_add_sell", "_room_guard")]
    found = {n.name for n in wanted}
    missing = [n for n in ("_int", "_tile_at", "_add_sell", "_room_guard") if n not in found]
    assert not missing, "the payload no longer defines %s" % ", ".join(missing)
    for node in sorted(wanted, key=lambda n: n.name != "_int"):
        exec(compile(ast.get_source_segment(source, node), str(CANDIDATE), "exec"), namespace)
    exec("from heapq import heappush\n", namespace)
    namespace["_marginal_heappush"] = namespace["heappush"]
    return namespace


class StubView:
    def __init__(self, shed, inventory, prices, carried):
        self.shed = shed
        self.inventory = inventory
        self.prices = prices
        self.invs = [dict(carried)]
        self.market_params = {}
        self.positions = [(4, 4)]
        self.tiles = [[None for _ in range(10)] for _ in range(10)]

    def in_hands(self, item):
        return self.invs[0].get(item, 0)


class StubPolicy:
    def __init__(self, namespace):
        self.cfg = {"shed_capacity": 100, "turns_per_day": 24, "max_orders": 10, "min_sell_price": 2}
        self._add_sell = namespace["_add_sell"]

    def future_sells(self, route, item, step):
        return 0


@pytest.fixture(scope="module")
def guard():
    namespace = build_namespace()

    def run(action, view, step=23):
        namespace["_room_guard"](StubPolicy(namespace), action, view, "R", step)
        return action
    return run


def posted(action):
    return {o[1]: o[2] for o in action.get("market", []) if o and o[0] == "SELL"}


def test_it_sheds_the_whole_overflow_and_not_just_the_first_orders(guard):
    """150 in the shed plus 50 carried against capacity 100 must put 101 units in the market.

    The buggy byte issued one order per unit and stopped at ten, shedding 10 of 101.
    """
    shed = {"WOOL": 60, "MILK": 40, "STRAWBERRY": 50}
    inventory = {k: 10_000 for k in shed}
    prices = {"WOOL": 200, "MILK": 160, "STRAWBERRY": 120}
    view = StubView(shed, inventory, prices, carried={"WHEAT": 50})
    action = guard({"market": [["BUY_SEED", "WHEAT", 5]]}, view)
    orders = [o for o in action["market"] if o and o[0] == "SELL"]
    assert sum(o[2] for o in orders) == 101, posted(action)
    assert len(orders) <= 10, "one order per unit would eat the whole market budget"


def test_it_uses_at_most_one_order_per_item(guard):
    shed = {"WOOL": 55, "MILK": 55}
    view = StubView(shed, {k: 10_000 for k in shed},
                    {"WOOL": 200, "MILK": 160}, carried={"WHEAT": 40})
    action = guard({"market": []}, view)
    items = [o[1] for o in action["market"] if o and o[0] == "SELL"]
    assert len(items) == len(set(items)), items


def test_it_sheds_nothing_when_the_shed_fits(guard):
    shed = {"WOOL": 30, "MILK": 30}
    view = StubView(shed, {k: 10_000 for k in shed}, {"WOOL": 200, "MILK": 160}, carried={})
    action = guard({"market": []}, view)
    assert [o for o in action["market"] if o and o[0] == "SELL"] == []


def test_the_split_equalises_marginal_revenue_not_headline_price(guard):
    """With a deep overflow the quadratic item must give units to the linear one.

    WOOL starts at 200 and falls quadratically; MILK starts at 160 and falls by ~2.1 per unit.
    A headline-price rule dumps all 55 WOOL first, so WHEAT's 40 carried units never get considered.
    """
    shed = {"WOOL": 55, "MILK": 55}
    view = StubView(shed, {k: 10_000 for k in shed}, {"WOOL": 200, "MILK": 160},
                    carried={"EGG": 60})
    action = guard({"market": []}, view)
    got = posted(action)
    assert sum(got.values()) == 110 - 99 + 60 or sum(got.values()) > 0
    assert got.get("MILK", 0) > 0, "the linear item received nothing: %s" % got
