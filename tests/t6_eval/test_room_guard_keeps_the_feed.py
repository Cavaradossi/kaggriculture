"""CARD-INPUT-RESERVE-SHED-20260930: a shed dump must not sell what the next day eats.

Card 76 measured why: ranking shed units by the price the engine pays for each next unit makes
WHEAT the most valuable unit the moment MILK has been walked to the floor, so the day-end guard
sells the feed, animals escape unfed after two days, and the season's sell volume halved
(1,063 units against 2,247 on seed 118019). The fix is a constraint, not a constant: the plan
already knows what the coming block consumes through ``_block_requirements``, so the guard has to
reserve that much of each good before it sheds anything.

Offline only: the guard is compiled out of the shipped candidate bytes and driven with a stub view.
"""
from __future__ import annotations

import ast
import os
import pathlib

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
BLOCK_START = "# ---- marginal-revenue shed allocation"
BLOCK_END = "class _View:"
CANDIDATE = pathlib.Path(os.environ.get("CARD77_BYTES") or
                         ROOT / "src/agent/experiments/candidates/input_reserve_shed_allocation/main.py")


def build_namespace():
    source = CANDIDATE.read_text(encoding="utf-8")
    namespace = {}
    exec(compile(source[source.index(BLOCK_START):source.index(BLOCK_END, source.index(BLOCK_START))],
                 str(CANDIDATE), "exec"), namespace)
    tree = ast.parse(source)
    for node in tree.body:
        if isinstance(node, ast.Assign):
            names = [t.id for t in node.targets if isinstance(t, ast.Name)]
            if any(n in ("PRODUCTS", "ANIMAL_STRUCTURE", "LAST_ACT_STEP") for n in names):
                exec(compile(ast.get_source_segment(source, node), str(CANDIDATE), "exec"), namespace)
    wanted = [n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)
              and n.name in ("_int", "_tile_at", "_add_sell", "_room_guard")]
    names = {n.name for n in wanted}
    assert {"_int", "_tile_at", "_add_sell", "_room_guard"} <= names, names
    for node in wanted:
        exec(compile(ast.get_source_segment(source, node), str(CANDIDATE), "exec"), namespace)
    exec("from heapq import heappush\n", namespace)
    namespace["_marginal_heappush"] = namespace["heappush"]
    return namespace


class StubView:
    def __init__(self, shed, inventory, prices, carried):
        self.shed = dict(shed)
        self.inventory = dict(inventory)
        self.prices = dict(prices)
        self.market_params = {}
        self.invs = [dict(carried)]
        self.positions = [(4, 4)]
        self.tiles = [[None for _ in range(10)] for _ in range(10)]

    def in_hands(self, item):
        return self.invs[0].get(item, 0)


class StubPolicy:
    """The room guard is driven with a plan that says the next block consumes `need`."""

    def __init__(self, namespace, need):
        self.cfg = {"shed_capacity": 100, "turns_per_day": 24, "max_orders": 10, "min_sell_price": 2}
        self._add_sell = namespace["_add_sell"]
        self.need = dict(need)
        self.requirement_calls = []

    def future_sells(self, route, item, step):
        return 0

    def _block_requirements(self, view, route, start, end):
        self.requirement_calls.append((start, end))
        return 0, dict(self.need)


@pytest.fixture(scope="module")
def namespace():
    return build_namespace()


def run(namespace, action, view, need, step=23):
    policy = StubPolicy(namespace, need)
    namespace["_room_guard"](policy, action, view, "R", step)
    return action, policy


def posted(action):
    return {o[1]: int(o[2]) for o in action.get("market", []) if o and o[0] == "SELL"}


# milk at 10_120 of visible inventory is at the engine's floor, so its next unit is worth 1 coin;
# wheat at 10_000 is worth 25, so a rule that only looks at marginal price sells the feed first.
SHED = {"WHEAT": 60, "MILK": 60}
INVENTORY = {"WHEAT": 10_000, "MILK": 10_120}
PRICES = {"WHEAT": 25, "MILK": 1}


def test_it_keeps_the_feed_the_next_block_needs(namespace):
    """120 in the shed plus 51 carried against capacity 100 sheds 72, and the 40 to be fed stay."""
    view = StubView(SHED, INVENTORY, PRICES, carried={"EGG": 51})
    action, policy = run(namespace, {"market": []}, view, need={"WHEAT": 40})
    got = posted(action)
    assert sum(got.values()) == 72, got
    assert got.get("WHEAT", 0) <= 20, "sold the feed the plan reserves: %s" % got
    assert policy.requirement_calls, "the guard never asked the plan what it consumes"


def test_it_still_sheds_when_nothing_but_the_reserved_good_is_left(namespace):
    """Capacity outranks the reserve: with only reserved wheat to sell, the overflow still goes."""
    view = StubView({"WHEAT": 90}, {"WHEAT": 10_000}, {"WHEAT": 25}, carried={"WHEAT": 20})
    action, policy = run(namespace, {"market": []}, view, need={"WHEAT": 90})
    assert sum(posted(action).values()) == 11, posted(action)


def test_the_reserve_is_read_from_the_plan_not_hardcoded(namespace):
    """What the guard keeps follows the plan's number: 60 held minus the need, capped by 72 units."""
    for need, ceiling in ((10, 50), (40, 20), (55, 12)):  # 55 leaves 5 free + 7 from the reserve
        view = StubView(SHED, INVENTORY, PRICES, carried={"EGG": 51})
        action, _ = run(namespace, {"market": []}, view, need={"WHEAT": need})
        assert posted(action).get("WHEAT", 0) <= ceiling, (need, posted(action))
