"""Contract tests for CARD-HERD-STOCKING-PLAN-20260927.

The arms are loaded from their committed files because the point of these tests is the
rule, not the packaging: the overlay may only spend turns the shipped plan has finished
using, may never touch a market order it was not asked to reserve, and must keep the
daily wheat reservation to one decision a day bounded by the herd's next meal.
"""
import copy
import importlib.util
import json
import pathlib

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
ARMS = ROOT / "src" / "agent" / "experiments" / "results" / "herd_stocking_plan_20260927" / "arms"

PRODUCTS = ("WHEAT", "CARROT", "TOMATO", "STRAWBERRY", "MELON",
            "EGG", "MILK", "WOOL", "FERTILIZER")


def load_arm(name):
    path = ARMS / (name + ".py")
    spec = importlib.util.spec_from_file_location("herd_arm_" + name, str(path))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def coverage():
    return load_arm("coverage_main")


@pytest.fixture(scope="module")
def feeder():
    return load_arm("feed_priority_main")


def board(size=10):
    return [[None] * size for _ in range(size)]


def view(coverage, tiles, positions, shed=None, inventories=None, prices=None, money=20000):
    player = 0
    observation = {
        "step": 0, "day": 0, "hour": 0, "player": player,
        "farms": [{"tiles": tiles, "farmer": list(positions[0]),
                   "hands": [list(pos) for pos in positions[1:]],
                   "hires_today": len(positions) - 1, "money": money,
                   "unlocked_quadrants": ["NW", "NE", "SW", "SE"]}],
        "private": {"shed": dict(shed or {}), "seeds": {},
                    "inventories": [dict(inv) for inv in (inventories or [{"WHEAT": 0}])]},
        "market": {"prices": dict(prices or {})},
        "town": {"unlocked_shops": []},
        "remainingOverageTime": 0,
    }
    return coverage.FarmView(observation)


def action(farmer=("PASS",), hands=(), market=()):
    return {"farmer": list(farmer), "hands": [list(worker) for worker in hands],
            "market": [list(order) for order in market]}


def tape(day_rows):
    """A 719-row plan whose turn inside day 0 is `day_rows` per worker, PASS elsewhere."""
    rows = [{"farmer": ["PASS"], "hands": [], "market": []} for _ in range(719)]
    for step, (farmer, hands) in day_rows.items():
        rows[step] = {"farmer": list(farmer), "hands": [list(worker) for worker in hands],
                      "market": []}
    return rows


def animal(kind="COW", fed=False, cared=False, held=0):
    return {"kind": "PASTURE" if kind != "GOOSE" else "COOP", "animal": kind,
            "placed_day": 0, "yield_units": held, "consecutive_unfed": 0,
            "fed_today": fed, "cared_today": cared, "fertilizer_available": False,
            "pending_care_bonus": 0}


def test_animal_needs_offers_the_missing_order_only(coverage):
    tiles = board()
    tiles[1][1] = animal(fed=False)                      # owes a feed
    tiles[2][2] = animal(fed=True, cared=True, held=5)   # COW caps at 6: owes a harvest
    tiles[3][3] = animal(fed=True, cared=False, held=1)  # owes care
    tiles[4][4] = animal(fed=True, cared=True, held=0)   # nothing owed
    assert coverage.animal_needs(view(coverage, tiles, [(0, 0)])) == [
        ("FEED", (1, 1)), ("HARVEST", (2, 2)), ("CARE", (3, 3))]


def test_free_until_dusk_is_zero_while_the_plan_still_wants_the_worker(coverage):
    busy_later = tape({3: (["PASS"], []), 5: (["WATER"], [])})
    assert coverage.free_until_dusk(busy_later, 2, 0) == 0
    quiet = tape({3: (["PASS"], []), 23: (["PASS"], [])})
    assert coverage.free_until_dusk(quiet, 2, 0) == 21


def test_a_turn_the_plan_is_using_is_never_replaced(coverage):
    tiles = board()
    tiles[6][6] = animal()
    plan = tape({10: (["WATER"], [])})
    original = action(farmer=("WATER",))
    kept = copy.deepcopy(original)
    coverage.stock_herd(original, view(coverage, tiles, [(0, 0)], inventories=[{"WHEAT": 2}]), plan, 10)
    assert original == kept


def test_the_overlay_leaves_market_orders_alone(coverage):
    tiles = board()
    tiles[0][0] = animal()
    plan = tape({10: (["PASS"], [])})
    original = action(farmer=("PASS",), market=[["SELL", "MILK", 4]])
    worker = view(coverage, tiles, [(0, 0)], inventories=[{"WHEAT": 2}])
    coverage.stock_herd(original, view(coverage, tiles, [(0, 0)], inventories=[{"WHEAT": 2}]), plan, 10)
    assert original["market"] == [["SELL", "MILK", 4]]
    assert original["farmer"] == ["FEED"]


def test_a_target_the_worker_cannot_reach_today_is_left_alone(coverage):
    tiles = board()
    tiles[9][9] = animal()
    plan = tape({10: (["PASS"], [])})
    original = action(farmer=("PASS",))
    coverage.stock_herd(original, view(coverage, tiles, [(0, 0)], inventories=[{"WHEAT": 2}]), plan, 10)
    assert original["farmer"] == ["PASS"]


def test_walk_step_shortens_the_distance_and_stays_on_the_board(coverage):
    assert coverage.walk_step((0, 0), (0, 0), 10) is None
    assert coverage.walk_step((9, 0), (9, 4), 10) == ["SOUTH"]
    for x in range(10):
        for y in range(10):
            for target_x in range(10):
                for target_y in range(10):
                    before = abs(target_x - x) + abs(target_y - y)
                    step = coverage.walk_step((x, y), (target_x, target_y), 10)
                    if before == 0:
                        assert step is None
                        continue
                    assert step is not None, (x, y, target_x, target_y)
                    shift = coverage.MOVES[step[0]]
                    after = abs(target_x - (x + shift[0])) + abs(target_y - (y + shift[1]))
                    assert after < before, ((x, y), (target_x, target_y), step)
                    assert 0 <= x + shift[0] < 10 and 0 <= y + shift[1] < 10


def test_walk_step_turns_back_toward_the_target_not_toward_the_board_edge(coverage):
    """The fixed direction order used to walk a carried cow away from its pasture."""
    assert coverage.walk_step((5, 5), (2, 5), 10) == ["WEST"]
    assert coverage.walk_step((5, 5), (5, 2), 10) == ["NORTH"]
    assert coverage.walk_step((5, 5), (8, 5), 10) == ["EAST"]
    assert coverage.walk_step((5, 5), (5, 8), 10) == ["SOUTH"]
    assert coverage.walk_step((1, 1), (0, 9), 10) == ["SOUTH"]
    assert coverage.walk_step((1, 1), (9, 0), 10) == ["EAST"]


def test_pickup_of_wheat_happens_only_beside_the_shed(coverage):
    tiles = board()
    tiles[5][5] = animal()
    plan = tape({10: (["PASS"], [])})
    far = view(coverage, tiles, [(0, 0)], shed={"WHEAT": 9}, inventories=[{}])
    far_action = action(farmer=("PASS",))
    coverage.stock_herd(far_action, far, plan, 10)
    assert far_action["farmer"] != ["PICKUP", "WHEAT", 6]

    beside = view(coverage, tiles, [(4, 4)], shed={"WHEAT": 9}, inventories=[{}])
    beside_action = action(farmer=("PASS",))
    coverage.stock_herd(beside_action, beside, plan, 10)
    assert beside_action["farmer"] == ["PICKUP", "WHEAT", 6]


def test_reserve_keeps_one_meal_per_animal_out_of_the_wheat_sale(feeder):
    tiles = board()
    for x in range(6):
        tiles[x][1] = animal(fed=True)
    state = feeder.DayState()
    taken = view(feeder, tiles, [(0, 0)], shed={"WHEAT": 2},
                 inventories=[{"WHEAT": 0}], prices={"WHEAT": 10, "MILK": 200})
    orders = action(farmer=("PASS",), market=[["SELL", "WHEAT", 10]])
    feeder.keep_wheat_for_the_herd(orders, taken, state, 18)
    assert orders["market"][0] == ["SELL", "WHEAT", 6]


def test_reserve_decides_once_per_day_when_the_shed_is_short(feeder):
    tiles = board()
    tiles[1][1] = animal(fed=True)
    state = feeder.DayState()
    covered = view(feeder, tiles, [(0, 0)], shed={"WHEAT": 40}, prices={"WHEAT": 10, "MILK": 200})
    kept = action(farmer=("PASS",), market=[["SELL", "WHEAT", 12]])
    feeder.keep_wheat_for_the_herd(kept, covered, state, 18)
    assert kept["market"] == [["SELL", "WHEAT", 12]]

    state = feeder.DayState()
    short = view(feeder, tiles, [(0, 0)], shed={"WHEAT": 0}, prices={"WHEAT": 10, "MILK": 200})
    first = action(farmer=("PASS",), market=[["SELL", "WHEAT", 12]])
    feeder.keep_wheat_for_the_herd(first, short, state, 18)
    assert first["market"] == [["SELL", "WHEAT", 11]]
    again = action(farmer=("PASS",), market=[["SELL", "WHEAT", 12]])
    feeder.keep_wheat_for_the_herd(again, short, state, 18)
    assert again["market"] == [["SELL", "WHEAT", 12]]


def test_reserve_buys_only_while_milk_pays_for_wheat_and_within_the_season_cap(feeder):
    tiles = board()
    for x in range(6):
        tiles[x][1] = animal(fed=True)
    state = feeder.DayState()
    cheap = view(feeder, tiles, [(0, 0)], shed={}, prices={"WHEAT": 10, "MILK": 200}, money=9000)
    orders = action(farmer=("PASS",), market=[])
    feeder.keep_wheat_for_the_herd(orders, cheap, state, 18)
    assert orders["market"] == [["BUY_PRODUCT", "WHEAT", 6]]

    dear = view(feeder, tiles, [(0, 0)], shed={}, prices={"WHEAT": 10, "MILK": 12}, money=9000)
    state = feeder.DayState()
    orders = action(farmer=("PASS",), market=[])
    feeder.keep_wheat_for_the_herd(orders, dear, state, 18)
    assert orders["market"] == []

    spent = feeder.DayState()
    spent.wheat_bought = feeder.WHEAT_BOUGHT_PER_SEASON
    orders = action(farmer=("PASS",), market=[])
    feeder.keep_wheat_for_the_herd(orders, cheap, spent, 18)
    assert orders["market"] == []


def test_arms_ship_the_same_thirteen_tapes_and_the_same_entry_shape(coverage, feeder):
    for module in (coverage, feeder):
        tape_rows = json.loads((ROOT / "actions.json").read_text(encoding="utf-8"))
        assert len(tape_rows) == 13
        assert module.LAST_STEP == 718 and module.TURNS_PER_DAY == 24
        assert callable(module.agent)
        fallback = module.agent({"farms": [{"hands": [[0, 0]]}], "player": 0}, None)
        assert fallback == {"farmer": ["PASS"], "hands": [["PASS"]], "market": []}
