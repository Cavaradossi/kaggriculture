"""Check the coin recorder against the engine it watches.

Two things have to hold before any attribution reads these numbers: the coins logged for a farm in
a day must equal that farm's observed cash change over the same day, and the patch must leave the
engine as it found it, because other tests in the same process import the same module.
"""
from __future__ import annotations

import sys
from pathlib import Path

from kaggle_environments import make

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.market_cash_recorder import recording, cash_summary  # noqa: E402

STEPS = 120


def _over_ordering_agent(observation):
    """Issue more market orders than can be honoured, so refusals as well as commits are recorded."""
    seat = observation["player"]
    inventory = observation["market"]["inventory"]
    shed = (observation.get("private") or {}).get("shed") or {}
    orders = [["BUY_SEED", "WHEAT", 3], ["BUY_PRODUCT", "WHEAT", 2], ["BUY_ANIMAL", "GOOSE", 1],
              ["HIRE"], ["BUY_LAND"]]
    for item in sorted(shed):
        if shed.get(item) and item in inventory:
            orders += [["SELL", item, 2], ["SELL", item, 2], ["SELL", item, 500]]
    return {"farmer": ["PASS"], "hands": [["PASS"] for _ in
                                         observation["farms"][seat]["hands"]], "market": orders}


def _play():
    env = make("kaggriculture", configuration={"seed": 2026, "episodeSteps": STEPS})
    with recording() as rows:
        env.run([_over_ordering_agent, "starter"])
    steps = [[{"observation": state.observation, "action": state.action} for state in step]
             for step in env.steps]
    return rows, steps


def test_recorded_coins_equal_the_observed_cash_change_every_day():
    rows, steps = _play()
    report = cash_summary(rows, steps)
    checks = report["checks"]
    assert checks["rows"] > 200, checks
    assert checks["daily_identity_ok"] is True, checks["failed_days"]
    assert checks["days_checked"] >= 4, checks
    for seat in ("0", "1"):
        days = report["days"][seat]
        revenue = sum(bucket["sell_revenue"] for bucket in days.values())
        spending = sum(bucket["spend_total"] for bucket in days.values())
        assert revenue > 0 and spending < 0
        for bucket in days.values():
            assert abs(sum(bucket["revenue_by_item"].values()) - bucket["sell_revenue"]) < 0.51
            assert sum(bucket["units_by_item"].values()) == bucket["units_sold"]
            assert sum(bucket["refused_by_item"].values()) <= bucket["orders_refused"]
    assert any(bucket["revenue_by_item"] for bucket in report["days"]["0"].values())
    assert checks["refused_orders"] > 0, "the script must produce at least one refused order"


def test_the_patch_is_removed_when_the_context_exits():
    import kaggle_environments.envs.kaggriculture.kaggriculture as engine
    before = {name: getattr(engine, name) for name in
              ("_commit_unit", "_do_hire", "_do_buy_land", "_process_market")}
    _play()
    after = {name: getattr(engine, name) for name in before}
    assert after == before
