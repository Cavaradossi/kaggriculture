"""Differential and boundary tests for the versioned E4/E5 timeline ledger."""
from kaggle_environments import make

from src.agent.ledger.timeline import (
    SCHEMA_VERSION, day_indexed_ledger, route_bounds, simulate_market_turn,
)


PASS = {"farmer": ["PASS"], "hands": [], "market": []}


def _official_step(actions, sheds=None):
    env = make("kaggriculture", configuration={"seed": 0})
    for pid, shed in enumerate(sheds or []):
        env.state[pid].observation.private.shed.update(shed)
    env.step(actions)
    obs = env.state[0].observation
    return {
        "cash": [obs.farms[i].money for i in range(2)],
        "shed": [dict(env.state[i].observation.private.shed) for i in range(2)],
        "market": dict(obs.market.inventory),
    }


def test_market_turn_matches_official_buy_quotes_and_town_order():
    actions = [
        {"farmer": ["PASS"], "hands": [],
         "market": [["BUY_PRODUCT", "WHEAT", 2], ["HIRE"]]},
        PASS,
    ]
    official = _official_step(actions)
    simulated = simulate_market_turn(
        [{"cash": 3000, "shed": {}}, {"cash": 3000, "shed": {}}],
        None, [actions[0]["market"], actions[1]["market"]], step=0,
    )
    assert [p["cash"] for p in simulated["players"]] == official["cash"]
    assert [p["shed"].get("WHEAT", 0) for p in simulated["players"]] == [
        s["WHEAT"] for s in official["shed"]
    ]
    assert simulated["market_inventory"] == official["market"]


def test_two_players_receive_same_precommit_quote_per_unit():
    actions = [
        {"farmer": ["PASS"], "hands": [],
         "market": [["BUY_PRODUCT", "WHEAT", 2]]},
        {"farmer": ["PASS"], "hands": [],
         "market": [["BUY_PRODUCT", "WHEAT", 2]]},
    ]
    official = _official_step(actions)
    simulated = simulate_market_turn(
        [{"cash": 3000, "shed": {}}, {"cash": 3000, "shed": {}}],
        None, [a["market"] for a in actions], step=0,
    )
    assert [p["cash"] for p in simulated["players"]] == official["cash"]
    assert simulated["players"][0]["cash"] == simulated["players"][1]["cash"]
    assert simulated["market_inventory"] == official["market"]


def test_led003_two_player_sales_and_town_tick_match_official_state():
    actions = [
        {"farmer": ["PASS"], "hands": [], "market": [["SELL", "WHEAT", 2]]},
        {"farmer": ["PASS"], "hands": [], "market": [["SELL", "WHEAT", 1]]},
    ]
    initial_sheds = [{"WHEAT": 2}, {"WHEAT": 1}]
    official = _official_step(actions, sheds=initial_sheds)
    simulated = simulate_market_turn(
        [
            {"cash": 3000, "shed": initial_sheds[0]},
            {"cash": 3000, "shed": initial_sheds[1]},
        ],
        None, [a["market"] for a in actions], step=0,
    )

    assert [p["cash"] for p in simulated["players"]] == official["cash"]
    assert [p["shed"].get("WHEAT", 0) for p in simulated["players"]] == [
        s.get("WHEAT", 0) for s in official["shed"]
    ]
    assert simulated["market_inventory"] == official["market"]


def test_animal_bootstrap_market_prefix_matches_official_interpreter():
    market = [
        ["HIRE"], ["HIRE"], ["HIRE"], ["HIRE"],
        ["BUY_ANIMAL", "COW", 1], ["BUY_ANIMAL", "SHEEP", 4],
        ["BUY_SEED", "WHEAT", 5], ["BUY_SEED", "MELON", 5],
        ["BUY_PRODUCT", "WHEAT", 5],
    ]
    actions = [{"farmer": ["PASS"], "hands": [], "market": market}, PASS]
    official = _official_step(actions)
    simulated = simulate_market_turn(
        [{"cash": 3000, "shed": {}}, {"cash": 3000, "shed": {}}],
        None, [market, []], step=0,
    )
    assert [p["cash"] for p in simulated["players"]] == official["cash"]
    for item in ("COW", "SHEEP", "WHEAT"):
        assert simulated["players"][0]["shed"].get(item, 0) == official["shed"][0][item]
    assert simulated["market_inventory"] == official["market"]


def test_sell_then_buy_cash_prefix_and_shed_are_order_sensitive():
    player = {"cash": 0, "shed": {"FERTILIZER": 1}}
    good = simulate_market_turn(
        [player], None,
        [[["SELL", "FERTILIZER", 1], ["BUY_PRODUCT", "WHEAT", 1]]],
        step=1,
    )
    bad = simulate_market_turn(
        [player], None,
        [[["BUY_PRODUCT", "WHEAT", 1], ["SELL", "FERTILIZER", 1]]],
        step=1,
    )
    assert good["players"][0]["shed"].get("WHEAT", 0) == 1
    assert bad["players"][0]["shed"].get("WHEAT", 0) == 0
    assert good["failed_orders"] == []
    assert bad["failed_orders"] == [
        {"index": 0, "player": 0, "op": "BUY_PRODUCT", "item": "WHEAT"}
    ]
    assert good["players"][0]["cash"] < bad["players"][0]["cash"]


def test_sell_orders_do_not_authorize_buys_from_unconfirmed_cash():
    player = {"cash": 0, "shed": {"FERTILIZER": 1}}
    simulated = simulate_market_turn(
        [player], None,
        [[["SELL", "FERTILIZER", 1], ["BUY_PRODUCT", "WHEAT", 1]]],
        step=1,
    )
    assert simulated["players"][0]["shed"].get("WHEAT", 0) == 1


def test_day_ledger_reports_real_peak_and_overflow_at_capacity_boundaries():
    at_capacity = day_indexed_ledger(
        day_inbound={0: {"WHEAT": 100}}, season_days=1,
    )
    overflow = day_indexed_ledger(
        day_inbound={0: {"WHEAT": 101}}, season_days=1,
    )
    assert at_capacity["schema_version"] == SCHEMA_VERSION
    assert at_capacity["shed_peak"] == 100 and at_capacity["overflow"] == 0
    assert overflow["shed_peak"] == 100 and overflow["overflow"] == 1


def test_backpack_harvest_enters_shed_only_after_same_day_market_closes():
    sell_every_turn = {0: [[["SELL", "WHEAT", 10]] for _ in range(24)]}
    ledger = day_indexed_ledger(
        day_orders=sell_every_turn, day_inbound={0: {"WHEAT": 10}}, season_days=1,
    )
    assert ledger["terminal_cash"] == [3000]
    assert ledger["days"][0]["shed"] == [10]


def test_route_bounds_are_labelled_estimates_not_optimality_proofs():
    bounds = route_bounds(task_actions=100, active_units=5, route_efficiency=0.5)
    assert bounds["lower"] == 100
    assert bounds["nominal"] == 200
    assert bounds["parallel_nominal"] == 40
    assert bounds["exact"] is False
    assert bounds["status"] == "nominal-bound"
