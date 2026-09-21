"""Replay a recorded seat's market phase and check every turn's cash against the recording.

The terminal-exit ceiling is only meaningful if the revenue it is compared against is exact.
A recording shows what was *requested*, and the engine both aborts the rest of a turn's
orders on the first unit it cannot commit and prices each unit against the inventory our own
earlier units already moved. So this module replays the market phase of each step with the
installed engine's own rules and asserts, step by step, that the cash it predicts equals the
cash the recording shows. A turn that fails the check is reported, not smoothed over.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in __import__("sys").path:
    __import__("sys").path.insert(0, str(ROOT))

from tools.terminal_exit_solver import ENGINE, FLOOR, SELLABLE  # noqa: E402
ENGINE_SOURCE = Path(ENGINE.__file__)
LAND_PRICES = list(ENGINE.LAND_PRICES)
SEED_PRICES = {crop: spec["seed"] for crop, spec in ENGINE.CROPS.items()}
ANIMAL_PRICES = {animal: spec["cost"] for animal, spec in ENGINE.ANIMALS.items()}
SHED_CAPACITY = int(getattr(ENGINE, "SHED_CAPACITY", 100))
HIRE_MULT = int(getattr(ENGINE, "FARM_HAND_COST_MULT", 1))


def initial_money_state(observation, seat):
    """The cash, shed, hire count and land count a step's orders start from."""
    farm = observation["farms"][seat]
    shed = {item: int(quantity or 0) for item, quantity in
            ((observation.get("private") or {}).get("shed") or {}).items()}
    return {
        "money": float(farm["money"]),
        "shed": shed,
        "hires_today": int(farm.get("hires_today") or 0),
        "quadrants": len(farm.get("unlocked_quadrants") or ["NW"]),
    }


def commit_order(operation, item, quantity, state, inventory_at_start):
    """Apply one engine order unit by unit, exactly as ``_process_market`` would for us.

    Returns the units actually committed. The engine quotes a sell at the pre-commit
    inventory and a buy at the post-buy inventory, and stops the whole turn at the first
    unit that cannot be committed.
    """
    committed = 0
    inventory = inventory_at_start
    if operation == "SELL":
        for _ in range(quantity):
            if state["shed"].get(item, 0) <= 0:
                return committed, False
            quote = max(FLOOR, ENGINE.market_price(item, inventory))
            state["money"] += quote
            state["shed"][item] -= 1
            if quote > FLOOR:
                inventory += 1
            committed += 1
        return committed, True
    if operation == "BUY_PRODUCT" and item in ("WHEAT", "FERTILIZER"):
        for _ in range(quantity):
            quote = max(FLOOR, ENGINE.market_price(item, inventory - 1))
            if state["money"] < quote or sum(state["shed"].values()) >= SHED_CAPACITY:
                return committed, False
            state["money"] -= quote
            state["shed"][item] = state["shed"].get(item, 0) + 1
            inventory -= 1
            committed += 1
        return committed, True
    if operation == "BUY_SEED" and item in SEED_PRICES:
        price = SEED_PRICES[item]
        while committed < quantity and state["money"] >= price:
            state["money"] -= price
            committed += 1
        return committed, committed == quantity
    if operation == "BUY_ANIMAL" and item in ANIMAL_PRICES:
        price = ANIMAL_PRICES[item]
        while committed < quantity and state["money"] >= price \
                and sum(state["shed"].values()) < SHED_CAPACITY:
            state["money"] -= price
            state["shed"][item] = state["shed"].get(item, 0) + 1
            committed += 1
        return committed, committed == quantity
    if operation == "HIRE":
        cost = HIRE_MULT * _fib(state["hires_today"])
        if state["money"] < cost:
            return 0, False
        state["money"] -= cost
        state["hires_today"] += 1
        return 1, True
    if operation == "BUY_LAND":
        index = state["quadrants"] - 1
        if index >= len(LAND_PRICES) or state["money"] < LAND_PRICES[index]:
            return 0, False
        state["money"] -= LAND_PRICES[index]
        state["quadrants"] += 1
        return 1, True
    return 0, True


def _fib(index):
    a, b = 1, 1
    for _ in range(index):
        a, b = b, a + b
    return b


def replay_window(steps, seat, window_start, last_step):
    """Predict every step's cash from the previous step's state and the recorded orders."""
    sells = {item: 0 for item in SELLABLE}
    buys = {}
    costs = {"buy_product": 0.0, "seed": 0.0, "animal": 0.0, "hire": 0.0, "land": 0.0}
    revenue = 0.0
    mismatches = []
    for step in range(window_start, min(last_step + 1, len(steps))):
        basis = steps[step - 1][seat]["observation"]
        state = initial_money_state(basis, seat)
        inventory = basis["market"]["inventory"]
        action = (steps[step][seat].get("action") or {}).get("market") or []
        halted = False
        for order in action:
            if halted or not order:
                continue
            money_before_order = state["money"]
            operation = order[0]
            item = order[1] if len(order) > 1 else None
            quantity = max(0, int(order[2])) if len(order) > 2 else 1
            start_inventory = int(inventory.get(item, ENGINE.MARKET_PARAMS.get(
                item, {"I0": 10000})["I0"]))
            done, ok = commit_order(operation, item, quantity, state, start_inventory)
            if operation == "SELL":
                sells[item] = sells.get(item, 0) + done
                revenue += state["money"] - money_before_order
            elif done:
                buys[(operation, item)] = buys.get((operation, item), 0) + done
            if not ok:
                halted = True
        actual = float(steps[step][seat]["observation"]["farms"][seat]["money"])
        if abs(state["money"] - actual) > 0.5:
            mismatches.append({"step": step, "predicted": state["money"], "actual": actual,
                               "difference": round(state["money"] - actual, 2)})
    return {"sell_units_committed": sells, "buy_units_committed": {f"{op}:{item}": count
            for (op, item), count in sorted(buys.items())}, "cash_revenue": revenue,
            "cash_mismatch_steps": mismatches}


def analyse(path, window_start=624, last_step=718, seats=(0, 1)):
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    steps = raw["steps"]
    per_seat = {}
    for seat in seats:
        replay = replay_window(steps, seat, window_start, last_step)
        opening = steps[window_start - 1][seat]["observation"]
        closing = steps[min(last_step, len(steps) - 1)][seat]["observation"]
        replay["money_opening"] = opening["farms"][seat]["money"]
        replay["money_closing"] = closing["farms"][seat]["money"]
        replay["money_delta"] = closing["farms"][seat]["money"] - opening["farms"][seat]["money"]
        per_seat[str(seat)] = replay
    return {
        "kind": "terminal_exit_market_replay",
        "captured_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "source": f"python tools/terminal_exit_replay.py --replay {path}",
        "episode_id": raw.get("id"),
        "module_version": raw.get("module_version"),
        "replay_sha256": hashlib.sha256(Path(path).read_bytes()).hexdigest(),
        "engine_source_sha256": hashlib.sha256(ENGINE_SOURCE.read_bytes()).hexdigest(),
        "window_start_step": window_start,
        "last_step": last_step,
        "seats": per_seat,
    }


def main():
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--replay", type=Path, required=True)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    report = analyse(args.replay)
    text = json.dumps(report, ensure_ascii=False, indent=2)
    if args.out:
        args.out.write_text(text + "\n", encoding="utf-8")
    print(text[:1500])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
