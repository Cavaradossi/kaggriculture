"""Record every coin the pinned engine itself moves during a game, tagged by seat and order.

Money in this environment changes in three functions only: ``_commit_unit`` (sell, buy product,
buy seed, buy animal), ``_do_hire`` and ``_do_buy_land``, and all three are reached only from
``_process_market``. Watching those three therefore gives a revenue-against-spending split that is
exact by construction, and ``cash_summary`` proves it on the recorded game: the coins logged for one
farm in one day must equal that farm's observed change in cash over the same day.

Replaying the order queues offline instead of watching the engine does not work, and the reason is
worth keeping on record. A turn's field verbs run before its market phase, so a sell can be filled
by produce harvested in the same turn, and a recording exposes the shed only before the field work.
Any queue replay that prices against that shed refuses sells the engine honoured, and on real
strategy play it drifts by thousands of coins on a sixth of all steps.

This is an offline measurement instrument. It reads the engine's private bookkeeping, so nothing
derived from it is a legal online input.
"""
from __future__ import annotations

import contextlib
from collections import defaultdict

import kaggle_environments.envs.kaggriculture.kaggriculture as engine

TURNS_PER_DAY = 24
SPEND_CLASSES = {"BUY_PRODUCT": "spend_product", "BUY_SEED": "spend_seed",
                 "BUY_ANIMAL": "spend_animal", "HIRE": "spend_hire", "BUY_LAND": "spend_land"}
PATCHED = ("_commit_unit", "_do_hire", "_do_buy_land", "_process_market")


@contextlib.contextmanager
def recording():
    """Yield a list that receives (step, seat, operation, item, coins, committed) tuples."""
    rows = []
    marker = {"step": 0}
    seats = {}
    originals = {name: getattr(engine, name) for name in PATCHED}

    def seat_of(farm):
        return seats.get(id(farm), -1)

    def commit_unit(op, item, price, farm, private, market, shed_capacity=100):
        before = farm["money"]
        committed = originals["_commit_unit"](op, item, price, farm, private, market, shed_capacity)
        rows.append((marker["step"], seat_of(farm), op, item, farm["money"] - before,
                     bool(committed)))
        return committed

    def do_hire(farm, private, board_size, mult=1):
        before = farm["money"]
        out = originals["_do_hire"](farm, private, board_size, mult)
        rows.append((marker["step"], seat_of(farm), "HIRE", None, farm["money"] - before,
                     farm["money"] != before))
        return out

    def do_buy_land(farm, board_size):
        before = farm["money"]
        out = originals["_do_buy_land"](farm, board_size)
        rows.append((marker["step"], seat_of(farm), "BUY_LAND", None, farm["money"] - before,
                     farm["money"] != before))
        return out

    def process_market(state, env):
        observation = state[0].observation
        # The framework labels the observation an agent is shown with its own row index, so the
        # market phase that produces the next row carries that label minus one. Rows are what the
        # cash trail and the day boundaries are indexed by.
        marker["step"] = int(observation.get("step") or 0) + 1
        farms = observation["farms"]
        seats.clear()
        for seat, farm in enumerate(farms):
            seats[id(farm)] = seat
        return originals["_process_market"](state, env)

    engine._commit_unit = commit_unit
    engine._do_hire = do_hire
    engine._do_buy_land = do_buy_land
    engine._process_market = process_market
    try:
        yield rows
    finally:
        for name in PATCHED:
            setattr(engine, name, originals[name])


def cash_summary(rows, steps):
    """Per-day revenue and spending for each seat, checked against the observed cash change.

    Revenue is also kept per product, because a gap in coins per unit sold means different things
    depending on whether one side sold the same goods at a better moment or simply sold other
    goods; only the first is reachable through the market channel alone.
    """
    def fresh():
        return {"sell_revenue": 0.0, "spend_total": 0.0, "units_sold": 0, "units_bought": 0,
                "orders_refused": 0, "revenue_by_item": {}, "units_by_item": {},
                "refused_by_item": {}}

    days = [defaultdict(fresh) for _ in range(2)]
    for step, seat, op, item, coins, committed in rows:
        if seat < 0:
            continue
        bucket = days[seat][step // TURNS_PER_DAY]
        if not committed:
            bucket["orders_refused"] += 1
            if op == "SELL":
                bucket["refused_by_item"][item] = bucket["refused_by_item"].get(item, 0) + 1
            continue
        if op == "SELL":
            bucket["sell_revenue"] += coins
            bucket["units_sold"] += 1
            bucket["revenue_by_item"][item] = bucket["revenue_by_item"].get(item, 0.0) + coins
            bucket["units_by_item"][item] = bucket["units_by_item"].get(item, 0) + 1
        else:
            bucket[SPEND_CLASSES[op]] = bucket.get(SPEND_CLASSES[op], 0.0) + coins
            bucket["spend_total"] += coins
            bucket["units_bought"] += 1
    checks = []
    for seat in range(2):
        for day, bucket in sorted(days[seat].items()):
            first = day * TURNS_PER_DAY
            last = min(first + TURNS_PER_DAY - 1, len(steps) - 1)
            if first >= len(steps):
                checks.append({"seat": seat, "day": day, "ok": False,
                               "reason": "day outside the recorded steps"})
                continue
            opening = float(steps[max(first - 1, 0)][seat]["observation"]["farms"][seat]["money"])
            closing = float(steps[last][seat]["observation"]["farms"][seat]["money"])
            flows = bucket["sell_revenue"] + bucket["spend_total"]
            checks.append({"seat": seat, "day": day, "observed": closing - opening,
                           "recorded": flows, "ok": abs(closing - opening - flows) < 0.51})
    return {"days": {str(seat): {str(day): bucket for day, bucket in sorted(seat_days.items())}
                     for seat, seat_days in enumerate(days)},
            "checks": {"daily_identity_ok": all(item["ok"] for item in checks),
                       "days_checked": len(checks),
                       "failed_days": [item for item in checks if not item["ok"]][:12],
                       "rows": len(rows),
                       "refused_orders": sum(bucket["orders_refused"]
                                             for seat_days in days for bucket in seat_days.values())}}
