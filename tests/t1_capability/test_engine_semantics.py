"""Phase 0 miniature scenes: agent ledger ≡ pinned kaggriculture interpreter.

Each case drives the live 1.32.6 environment and checks money / shed / backpack
/ market inventory item-by-item against both the official helpers and
`simulate_market_turn`. A mismatch is a model bug, not a test to relax.

Covers TESTING.md MKT-009/010, CAP_BUY_USE_ORDER (unit vs market), TOWN-002,
and END-006 (day-28 drop vs day-29 no drop).
"""
import hashlib
from pathlib import Path

from kaggle_environments import make
from kaggle_environments.envs.kaggriculture import kaggriculture as official

from src.agent.capability import SOURCE_HASH
from src.agent.constants import PRODUCTS, STARTING_MONEY, TURNS_PER_DAY
from src.agent.ledger.timeline import simulate_market_turn
from src.agent.lib.prices import price_for

PASS = {"farmer": ["PASS"], "hands": [], "market": []}
EPISODE_STEPS = 720
LAST_ACTIONABLE_STEP = EPISODE_STEPS - 2  # interpreter sets DONE at step >= 718
DAY28_HOUR23 = 28 * TURNS_PER_DAY + 23  # 695; (step+1) % 24 == 0 → end of day


def _engine_hash():
    return hashlib.sha256(Path(official.__file__).read_bytes()).hexdigest()


def test_pinned_engine_hash_matches_capability_source():
    assert _engine_hash() == SOURCE_HASH


def _env(seed=0, **cfg):
    configuration = {"seed": seed, "weedSpawnChance": 0}
    configuration.update(cfg)
    return make("kaggriculture", configuration=configuration)


def _market(obs, item):
    return int(obs.market.inventory[item])


def _shed(env, pid, item):
    return int(env.state[pid].observation.private.shed.get(item, 0) or 0)


def _backpack(env, pid):
    inv = env.state[pid].observation.private.inventories[0]
    return {k: int(v) for k, v in dict(inv).items() if v}


def _money(env, pid):
    return float(env.state[0].observation.farms[pid]["money"])


def _set_step(env, step):
    """Interpreter reads observation.step; the framework counter is separate."""
    for s in env.state:
        s.observation.step = int(step)


def _inventory_map(obs):
    return {item: int(obs.market.inventory[item]) for item in PRODUCTS}


def _simulate(env, orders, step=0):
    players = []
    for pid in range(2):
        priv = env.state[pid].observation.private
        players.append({
            "cash": _money(env, pid),
            "shed": {k: int(v) for k, v in dict(priv.shed).items() if v},
        })
    return simulate_market_turn(
        players, _inventory_map(env.state[0].observation), orders, step=step,
        shops=list(env.state[0].observation.town.get("unlocked_shops", []) or []),
    )


def _assert_market_matches_ledger(env, simulated):
    for pid in range(2):
        assert _money(env, pid) == float(simulated["players"][pid]["cash"])
        for item in PRODUCTS:
            assert _shed(env, pid, item) == int(
                simulated["players"][pid]["shed"].get(item, 0) or 0
            )
    for item in PRODUCTS:
        assert _market(env.state[0].observation, item) == int(
            simulated["market_inventory"][item]
        )


def test_p0_replay_action_aligns_before_after_observations():
    """One recorded action must explain the before→after delta item by item."""
    env = _env()
    obs = env.state[0].observation
    before = {
        "day": int(obs.day),
        "hour": int(obs.hour),
        "step": int(obs.step),
        "farmer": list(obs.farms[0]["farmer"]),
        "money": [_money(env, 0), _money(env, 1)],
        "shed_wheat": [_shed(env, 0, "WHEAT"), _shed(env, 1, "WHEAT")],
        "inventory": _inventory_map(obs),
        "backpack": [_backpack(env, 0), _backpack(env, 1)],
    }
    assert before["day"] == 0 and before["hour"] == 0 and before["step"] == 0
    assert before["farmer"] == [4, 4]  # NW shed-access spawn

    buy_price = official.market_price("WHEAT", before["inventory"]["WHEAT"] - 1)
    assert buy_price == price_for("WHEAT", before["inventory"]["WHEAT"] - 1)

    actions = [
        {"farmer": ["EAST"], "hands": [], "market": [["BUY_PRODUCT", "WHEAT", 1]]},
        PASS,
    ]
    simulated = _simulate(env, [actions[0]["market"], actions[1]["market"]], step=0)
    env.step(actions)
    after_obs = env.state[0].observation

    assert int(after_obs.day) == 0 and int(after_obs.hour) == 1
    assert list(after_obs.farms[0]["farmer"]) == [5, 4]
    assert list(after_obs.farms[1]["farmer"]) == before["farmer"]
    assert _money(env, 0) == before["money"][0] - buy_price
    assert _money(env, 1) == before["money"][1]
    assert _shed(env, 0, "WHEAT") == before["shed_wheat"][0] + 1
    assert _shed(env, 1, "WHEAT") == before["shed_wheat"][1]
    assert _backpack(env, 0) == {}
    # BUY decrements inventory, then town-center (step 0) removes 1 more.
    assert _market(after_obs, "WHEAT") == before["inventory"]["WHEAT"] - 2
    assert _market(after_obs, "FERTILIZER") == before["inventory"]["FERTILIZER"]
    for item in PRODUCTS:
        if item in ("WHEAT", "FERTILIZER"):
            continue
        assert _market(after_obs, item) == before["inventory"][item] - 1
    assert after_obs.market.prices["WHEAT"] == official.market_price(
        "WHEAT", _market(after_obs, "WHEAT")
    )
    _assert_market_matches_ledger(env, simulated)


def test_p0_mutual_sell_uses_same_precommit_quote_per_unit():
    env = _env()
    item = "STRAWBERRY"
    qty = 3
    for pid in range(2):
        env.state[pid].observation.private.shed[item] = qty
    i0 = _market(env.state[0].observation, item)
    lockstep_quotes = [official.market_price(item, i0 + 2 * k) for k in range(qty)]
    solo_quotes = [official.market_price(item, i0 + k) for k in range(qty)]
    merged_quotes = [official.market_price(item, i0 + k) for k in range(2 * qty)]
    assert lockstep_quotes != solo_quotes
    assert 2 * sum(lockstep_quotes) != sum(merged_quotes)
    expected_cash = STARTING_MONEY + sum(lockstep_quotes)

    orders = [[["SELL", item, qty]], [["SELL", item, qty]]]
    simulated = _simulate(env, orders, step=0)
    env.step([
        {"farmer": ["PASS"], "hands": [], "market": orders[0]},
        {"farmer": ["PASS"], "hands": [], "market": orders[1]},
    ])

    assert _money(env, 0) == _money(env, 1) == float(expected_cash)
    assert _shed(env, 0, item) == 0 and _shed(env, 1, item) == 0
    # 2 players × qty units added, then town-center −1.
    assert _market(env.state[0].observation, item) == i0 + 2 * qty - 1
    _assert_market_matches_ledger(env, simulated)


def test_p0_true_order_is_drop_pickup_then_sell_buy():
    """Unit actions run before `_process_market` (interpreter :922 then :928)."""
    env = _env()
    env.state[0].observation.private.inventories[0]["WHEAT"] = 2
    i0 = _market(env.state[0].observation, "WHEAT")
    drop_sell = [
        {"farmer": ["DROP"], "hands": [], "market": [["SELL", "WHEAT", 2]]},
        PASS,
    ]
    env.step(drop_sell)
    assert _backpack(env, 0) == {}
    assert _shed(env, 0, "WHEAT") == 0
    assert _money(env, 0) == float(
        STARTING_MONEY
        + official.market_price("WHEAT", i0)
        + official.market_price("WHEAT", i0 + 1)
    )

    env = _env()
    env.state[0].observation.private.shed["WHEAT"] = 2
    env.step([
        {"farmer": ["PICKUP", "WHEAT", 2], "hands": [], "market": [["SELL", "WHEAT", 2]]},
        PASS,
    ])
    assert _backpack(env, 0) == {"WHEAT": 2}
    assert _shed(env, 0, "WHEAT") == 0
    assert _money(env, 0) == float(STARTING_MONEY)

    env = _env()
    buy_price = official.market_price(
        "WHEAT", _market(env.state[0].observation, "WHEAT") - 1
    )
    env.step([
        {"farmer": ["PICKUP", "WHEAT", 1], "hands": [],
         "market": [["BUY_PRODUCT", "WHEAT", 1]]},
        PASS,
    ])
    assert _backpack(env, 0) == {}
    assert _shed(env, 0, "WHEAT") == 1
    assert _money(env, 0) == float(STARTING_MONEY) - buy_price


def test_p0_price_floor_sell_does_not_increase_market_inventory():
    env = _env()
    item = "STRAWBERRY"
    lo, hi = 10000, 10**7
    while lo < hi:
        mid = (lo + hi) // 2
        if official.market_price(item, mid) > 1:
            lo = mid + 1
        else:
            hi = mid
    floor_inv = lo
    assert official.market_price(item, floor_inv) == 1
    assert official.market_price(item, floor_inv - 1) > 1

    env.state[0].observation.market.inventory[item] = floor_inv
    env.state[0].observation.private.shed[item] = 2
    before = _inventory_map(env.state[0].observation)
    orders = [[["SELL", item, 2]], []]
    simulated = _simulate(env, orders, step=0)
    env.step([
        {"farmer": ["PASS"], "hands": [], "market": orders[0]},
        PASS,
    ])

    assert _money(env, 0) == float(STARTING_MONEY + 2)
    assert _shed(env, 0, item) == 0
    # Floor sells add 0; town-center still removes 1 of STRAWBERRY at step 0.
    assert _market(env.state[0].observation, item) == before[item] - 1
    _assert_market_matches_ledger(env, simulated)


def test_p0_town_eod_and_day29_liquidation_order():
    env = _env()
    before = _inventory_map(env.state[0].observation)
    env.step([PASS, PASS])
    # Market is a no-op; town-center then removes 1 of every non-fertilizer.
    for item in PRODUCTS:
        if item == "FERTILIZER":
            assert _market(env.state[0].observation, item) == before[item]
        else:
            assert _market(env.state[0].observation, item) == before[item] - 1

    # Day-20 center is still 1 unit (1.32.6 deleted the demand ramp).
    env = _env()
    _set_step(env, 20 * TURNS_PER_DAY)
    before = _inventory_map(env.state[0].observation)
    env.step([PASS, PASS])
    assert _market(env.state[0].observation, "WHEAT") == before["WHEAT"] - 1
    assert _market(env.state[0].observation, "FERTILIZER") == before["FERTILIZER"]

    # Day 28 hour 23 still runs `_end_of_day` and dumps backpacks into the shed.
    env = _env()
    _set_step(env, DAY28_HOUR23)
    env.state[0].observation.private.inventories[0]["WHEAT"] = 7
    env.step([PASS, PASS])
    assert int(env.state[0].observation.day) == 29
    assert int(env.state[0].observation.hour) == 0
    assert _shed(env, 0, "WHEAT") == 7
    assert _backpack(env, 0) == {}
    assert list(env.state[0].observation.farms[0]["farmer"]) == [4, 4]
    assert env.state[0].observation.farms[0]["hands"] == []

    # Last actionable step is 718 (day 29 hour 22). No further end-of-day drop;
    # leftover backpack is stranded, and the episode is DONE.
    env = _env()
    _set_step(env, LAST_ACTIONABLE_STEP)
    assert LAST_ACTIONABLE_STEP // TURNS_PER_DAY == 29
    assert LAST_ACTIONABLE_STEP % TURNS_PER_DAY == 22
    env.state[0].observation.private.inventories[0]["WHEAT"] = 7
    env.state[0].observation.private.shed["WHEAT"] = 4
    env.step([
        {"farmer": ["PASS"], "hands": [], "market": [["SELL", "WHEAT", 4]]},
        PASS,
    ])
    assert env.state[0].status == "DONE"
    assert env.done
    assert int(env.state[0].observation.day) == 29
    assert int(env.state[0].observation.hour) == 23
    assert _backpack(env, 0) == {"WHEAT": 7}
    assert _shed(env, 0, "WHEAT") == 0
    assert _money(env, 0) > STARTING_MONEY
