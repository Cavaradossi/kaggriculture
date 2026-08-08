"""T1 capability verification for CAP_TOWN_BOUNDARY (BLUEPRINT E4 gate).

These tests run the pinned kaggle_environments==1.32.4 and compare the live
town behavior against our absorption model. They cover TESTING.md TOWN-003/004/
005/007. The agent is NOT required; both players pass so only the town consumes.
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from kaggle_environments import make
from src.agent.ledger.absorption import daily_absorption

ALL_SHOPS = ["PIZZA_SHOP", "BRUNCH_SPOT", "PET_CAFE", "BAKERY",
             "FARMERS_MARKET", "SMOOTHIE_SHOP", "ICE_CREAM_SHOP", "YARN_STORE"]


def _unlock_sequence(seed, days=26):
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
    # Pinned env 1.32.4 + seed 0 -> deterministic unlock order (lock as guard).
    seen = _unlock_sequence(0)
    assert seen.get(0) == []
    assert seen.get(3) == ["YARN_STORE"]
    assert seen.get(6) == ["YARN_STORE", "BAKERY"]
    assert seen.get(9) == ["YARN_STORE", "BAKERY", "FARMERS_MARKET"]
    assert seen.get(12) == ["YARN_STORE", "BAKERY", "FARMERS_MARKET", "PIZZA_SHOP"]
    assert seen.get(15) == ["YARN_STORE", "BAKERY", "FARMERS_MARKET", "PIZZA_SHOP", "PET_CAFE"]
    assert seen.get(18) == ["YARN_STORE", "BAKERY", "FARMERS_MARKET", "PIZZA_SHOP", "PET_CAFE", "BRUNCH_SPOT"]
    assert seen.get(21) == ["YARN_STORE", "BAKERY", "FARMERS_MARKET", "PIZZA_SHOP", "PET_CAFE", "BRUNCH_SPOT", "SMOOTHIE_SHOP"]
    assert seen.get(24) == ["YARN_STORE", "BAKERY", "FARMERS_MARKET", "PIZZA_SHOP", "PET_CAFE", "BRUNCH_SPOT", "SMOOTHIE_SHOP", "ICE_CREAM_SHOP"]


def test_unlock_cadence_every_3_days():
    # TOWN-004: exactly one new shop unlocks on days 3,6,9,12,15,18,21,24.
    seen = _unlock_sequence(0)
    for d in (3, 6, 9, 12, 15, 18, 21, 24):
        prev = seen.get(d - 3, [])
        assert len(seen.get(d, [])) == len(prev) + 1, f"day {d}: {seen.get(d)}"


def test_all_eight_shops_by_day24():
    # TOWN-004: the full fixed shop set is unlocked by day 24.
    seen = _unlock_sequence(0)
    assert set(seen.get(24, [])) == set(ALL_SHOPS)


def test_reproducible_same_seed():
    # TOWN-007: same seed -> identical unlock sequence (incl. order).
    assert _unlock_sequence(0) == _unlock_sequence(0)


def test_player_swap_invariant():
    # TOWN-007: town unlocks are global (seed-driven), invariant to player order.
    from main import agent
    from src.agent.contracts import RunMode, set_run_mode
    set_run_mode(RunMode.LOCAL_DEV)

    def final_shops(spec):
        env = make("kaggriculture", configuration={"seed": 0})
        env.run(spec)
        return set(env.state[0].observation["town"].get("unlocked_shops", []))

    assert final_shops([agent, "pass"]) == final_shops(["pass", agent])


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
