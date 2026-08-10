"""T1 capability verification for CAP_TOWN_BOUNDARY (BLUEPRINT E4 gate).

These tests run the pinned kaggle_environments==1.32.6 and compare the live
town behavior against our absorption model. They cover TESTING.md TOWN-003/004/
005/007. The agent is NOT required; both players pass so only the town consumes.

1.32.6 changed the unlock draw from WITHOUT to WITH replacement
(kaggriculture.py:873-878)::

    if len(town["unlocked_shops"]) < MAX_SHOP_INSTANCES:
        town["unlocked_shops"].append(rng.choice(sorted(SHOPS)))

so `unlocked_shops` is a MULTISET capped at 8 instances, and the pre-1.32.6
claim "all 8 distinct shops are live by day 24" is now false for essentially
every seed (seed 0 finishes with 8 instances over 5 distinct shops). What is
still guaranteed is the instance COUNT and the cap -- those are what we assert.
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from kaggle_environments import make
from src.agent.constants import MAX_SHOP_INSTANCES, SHOPS
from src.agent.ledger.absorption import daily_absorption, unlocked_instance_count

ALL_SHOPS = ["PIZZA_SHOP", "BRUNCH_SPOT", "PET_CAFE", "BAKERY",
             "FARMERS_MARKET", "SMOOTHIE_SHOP", "ICE_CREAM_SHOP", "YARN_STORE"]

# Day 27 is the first unlock opportunity AFTER the 8-instance cap is reached on
# day 24, so scanning this far is what proves the cap actually binds.
SCAN_DAYS = 27


def _unlock_sequence(seed, days=SCAN_DAYS):
    env = make("kaggriculture", configuration={"seed": seed})
    seen = {}
    last_day = -1
    for _ in range(24 * (days + 1)):
        env.step([["PASS"], ["PASS"]])
        o = env.state[0].observation
        d = o["day"]
        if d != last_day:
            last_day = d
            seen[d] = list(o["town"].get("unlocked_shops", []))
    return seen


def test_unlock_sequence_seed0():
    # Pinned env 1.32.6 + seed 0 -> deterministic unlock order (lock as guard).
    # Note BAKERY x3 and YARN_STORE x2: that is the with-replacement draw, not a
    # transcription error. Under 1.32.4 this same seed produced 8 distinct shops.
    seen = _unlock_sequence(0)
    assert seen.get(0) == []
    assert seen.get(3) == ["YARN_STORE"]
    assert seen.get(6) == ["YARN_STORE", "BAKERY"]
    assert seen.get(9) == ["YARN_STORE", "BAKERY", "FARMERS_MARKET"]
    assert seen.get(12) == ["YARN_STORE", "BAKERY", "FARMERS_MARKET", "SMOOTHIE_SHOP"]
    assert seen.get(15) == ["YARN_STORE", "BAKERY", "FARMERS_MARKET", "SMOOTHIE_SHOP",
                            "PET_CAFE"]
    assert seen.get(18) == ["YARN_STORE", "BAKERY", "FARMERS_MARKET", "SMOOTHIE_SHOP",
                            "PET_CAFE", "BAKERY"]
    assert seen.get(21) == ["YARN_STORE", "BAKERY", "FARMERS_MARKET", "SMOOTHIE_SHOP",
                            "PET_CAFE", "BAKERY", "YARN_STORE"]
    assert seen.get(24) == ["YARN_STORE", "BAKERY", "FARMERS_MARKET", "SMOOTHIE_SHOP",
                            "PET_CAFE", "BAKERY", "YARN_STORE", "BAKERY"]


def test_unlock_cadence_every_3_days():
    # TOWN-004: exactly one new INSTANCE unlocks on days 3,6,9,12,15,18,21,24.
    seen = _unlock_sequence(0)
    for d in (3, 6, 9, 12, 15, 18, 21, 24):
        prev = seen.get(d - 3, [])
        assert len(seen.get(d, [])) == len(prev) + 1, f"day {d}: {seen.get(d)}"


def test_eight_instances_by_day24_and_cap_binds():
    """TOWN-004 (rewritten for 1.32.6). Replaces the old
    `set(day24) == set(ALL_SHOPS)` assertion, which is unsatisfiable now.

    What holds: exactly MAX_SHOP_INSTANCES instances by day 24, every instance is
    a real shop, and day 27 -- the next unlock opportunity -- adds nothing.
    """
    seen = _unlock_sequence(0)
    day24 = seen.get(24, [])
    assert len(day24) == MAX_SHOP_INSTANCES
    assert set(day24) <= set(ALL_SHOPS)
    assert set(ALL_SHOPS) == set(SHOPS)
    assert seen.get(27, []) == day24, "cap must bind: no 9th instance"


def test_unlock_is_with_replacement_not_a_permutation():
    """Mutation guard: if upstream ever reverts to without-replacement, the model
    comments and the mean-field scenario in ledger.core become wrong silently.
    Seed 0 draws a duplicate, so this is a direct behavioural probe."""
    day24 = _unlock_sequence(0).get(24, [])
    assert len(set(day24)) < len(day24), (
        "expected duplicate shop instances under with-replacement unlock; got %s"
        % day24)


def test_instance_count_model_matches_env():
    # The offline ramp helper must agree with the live env on every day.
    seen = _unlock_sequence(0)
    for d, shops in seen.items():
        assert len(shops) == unlocked_instance_count(d), (d, shops)


def test_reproducible_same_seed():
    # TOWN-007: same seed -> identical unlock sequence (incl. order).
    assert _unlock_sequence(0) == _unlock_sequence(0)


def test_player_swap_rng_is_order_sensitive_but_each_order_is_reproducible():
    # Weed spawning and shop draws share the same RNG. Different farm occupancy
    # changes how many draws are consumed before the shop draw, so swapping two
    # different policies need not preserve shops. What must hold is replayability
    # for each fixed player order.
    from main import agent
    from src.agent.contracts import RunMode, set_run_mode
    set_run_mode(RunMode.LOCAL_DEV)

    def final_shops(spec):
        env = make("kaggriculture", configuration={"seed": 0})
        env.run(spec)
        return sorted(env.state[0].observation["town"].get("unlocked_shops", []))

    left = final_shops([agent, "pass"])
    right = final_shops(["pass", agent])
    assert left == final_shops([agent, "pass"])
    assert right == final_shops(["pass", agent])
    assert left != right


def test_daily_absorption_matches_env():
    # Strongest check: with both players passing (only the town consumes), the
    # per-day market-inventory drop equals daily_absorption. Skip day 0 (env
    # startup boundary consumes the center once instead of twice).
    env = make("kaggriculture", configuration={"seed": 0})
    seen = {}
    inv = {}
    last_day = -1
    for _ in range(24 * 26):
        env.step([["PASS"], ["PASS"]])
        o = env.state[0].observation
        d = o["day"]
        if d != last_day:
            last_day = d
            seen[d] = list(o["town"].get("unlocked_shops", []))
            inv[d] = dict(o["market"]["inventory"])
    prods = ("WHEAT", "EGG", "CARROT", "MILK", "WOOL", "STRAWBERRY", "TOMATO", "MELON")
    for d in sorted(inv):
        if d == 0 or (d + 1) not in inv:
            continue
        for p in prods:
            drop = inv[d].get(p, 0) - inv[d + 1].get(p, 0)
            assert drop == daily_absorption(p, d, seen[d]), \
                f"day {d} {p}: env drop {drop} != model {daily_absorption(p, d, seen[d])}"
