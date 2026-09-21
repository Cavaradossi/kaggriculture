"""Price the terminal market-exit channel of recorded Kaggriculture endgames.

The last days of an episode are a sell schedule, not a fire sale. A shed unit never sold
is worth nothing at step 718; every unit sold pushes the shared price down; the town keeps
buying on its own clock; and a ``SELL`` that finds the shed short aborts the rest of that
turn's orders. The shipped entry ignores all of that in ``liquidate()``.

This module answers one question offline, without playing a game: holding the rest of the
world exactly as the recording shows it, what is the most cash the shed we actually held
could have become, and how much of that did the shipped policy realize? The difference
prices the channel, so a small number closes the lane before any engine band is spent.

Two bookkeeping rules make the number mean something. The recorded policy's own sales are
removed from the observed market inventory before the ceiling is computed, so the
counterfactual is never charged twice for the same supply; and the engine's rule that a
sale at the price floor adds no supply at all is kept, because that is exactly where
dumping stops hurting. ``tests/t0_contract/test_terminal_exit_solver.py`` checks the price,
floor, abort and town rules against real engine steps instead of against this file's own
reading of them.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.sell_price_calibration import load_engine_module  # noqa: E402

ENGINE, ENGINE_SOURCE = load_engine_module()

SELLABLE = list(ENGINE.PRODUCTS)
TOWN_CENTER_PRODUCTS = list(ENGINE.TOWN_CENTER_PRODUCTS)
SHOP_TICK = 4
CENTER_TICK = 24
FLOOR = ENGINE.PRICE_FLOOR
TABLE_PAD = 400


class PriceTable:
    """Quoting rules of the pinned engine, precomputed over an inventory range."""

    def __init__(self, item, lowest, highest):
        self.item = item
        self.lowest = lowest
        self.prices = [max(FLOOR, ENGINE.market_price(item, inventory))
                       for inventory in range(lowest, highest + 1)]
        self.cumulative = [0]
        for price in self.prices:
            self.cumulative.append(self.cumulative[-1] + price)
        # Prices fall as inventory rises, so the floor is crossed at most once.
        self.first_floor = self._first_at_floor()

    def _first_at_floor(self):
        for index, price in enumerate(self.prices):
            if price <= FLOOR:
                return index
        return len(self.prices)

    def _index(self, inventory):
        return min(max(inventory - self.lowest, 0), len(self.prices) - 1)

    def quote(self, inventory):
        return self.prices[self._index(inventory)]

    def supply_added(self, inventory, quantity):
        """How many of ``quantity`` sold units actually raise market supply."""
        start = self._index(inventory)
        room = max(0, self.first_floor - start)
        return min(quantity, room)

    def revenue(self, inventory, quantity):
        """Money from selling ``quantity`` units starting at ``inventory``."""
        if quantity <= 0:
            return 0
        start = self._index(inventory)
        above_floor = min(quantity, max(0, self.first_floor - start))
        earned = self.cumulative[start + above_floor] - self.cumulative[start]
        return earned + (quantity - above_floor) * FLOOR

    def purchase_cost(self, inventory, quantity):
        """Cost of buying ``quantity`` units from ``inventory``, quoted as the engine quotes.

        The engine prices a buy at the post-buy inventory, and a committed buy always
        decrements that inventory, so unit ``k`` of the order is quoted at
        ``inventory - 1 - k``. Buying then immediately selling the same units therefore
        nets exactly zero, which is what the round-trip test checks.
        """
        return sum(self.quote(inventory - 1 - step) for step in range(max(0, quantity)))


def town_consumption(step, shop_instances):
    """Units the town removes at the end of ``step``, per product, as the engine does.

    ``shop_instances`` is the observed ``town.unlocked_shops`` multiset: a shop drawn twice
    consumes twice, a single-product shop moves two units per tick, a mixed shop one each.
    """
    drawn = {}
    if step % SHOP_TICK == 0:
        for shop in shop_instances:
            products = ENGINE.SHOPS[shop]
            for product in products:
                drawn[product] = drawn.get(product, 0) + (2 if len(products) == 1 else 1)
    if step % CENTER_TICK == 0:
        for product in TOWN_CENTER_PRODUCTS:
            drawn[product] = drawn.get(product, 0) + 1
    return drawn


def recorded_sells_by_step(steps, seat, window_start, window_end):
    """Per-step ``SELL`` quantities the recording actually submitted for one seat."""
    orders = {}
    for step in range(window_start, min(window_end + 1, len(steps))):
        action = steps[step][seat].get("action") or {}
        per_item = {}
        for order in action.get("market") or []:
            if isinstance(order, (list, tuple)) and len(order) >= 3 and order[0] == "SELL":
                per_item[order[1]] = per_item.get(order[1], 0) + max(0, int(order[2]))
        orders[step] = per_item
    return orders


def inventory_basis(steps, seat, item, first_step, last_step, recorded, table):
    """Observed quote basis and the same path with our own footprint removed.

    The engine records, in state ``i``, the action decided from state ``i-1`` and the
    inventory that action landed on. So the price a unit committed at state ``i`` was
    quoted against is ``steps[i-1]``'s inventory, never ``steps[i]``'s. Reading the wrong
    side of that pair prices every sale one step late and is the trap this function exists
    to avoid; ``test_action_is_priced_against_the_observation_it_was_decided_from`` keeps
    it honest.

    ``observed`` is that quote basis per step. ``exogenous`` subtracts the units our own
    earlier sales added to supply, because the ceiling decides those units itself and must
    not pay for them twice.
    """
    observed, exogenous = [], []
    footprint = 0
    for step in range(first_step, min(last_step + 1, len(steps))):
        basis = int(steps[step - 1][seat]["observation"]["market"]["inventory"][item])
        observed.append((step, basis))
        exogenous.append((step, basis - footprint))
        ours = recorded.get(step, {}).get(item, 0)
        if ours:
            footprint += table.supply_added(basis, ours)
    return observed, exogenous


def epoch_starts(series):
    """Steps where the exogenous inventory changes, which is all the planner can exploit.

    Between two town ticks the exogenous inventory is flat, and selling the same units at
    the start of that stretch earns exactly as much as splitting them across it, because the
    only thing that moves the quote in between is our own supply.
    """
    marks = []
    previous = None
    for index, (step, inventory) in enumerate(series):
        if previous is None or inventory != previous:
            marks.append((index, inventory))
            previous = inventory
    return marks


def exit_ceiling(table, quantity, exogenous):
    """Most revenue obtainable from ``quantity`` units across the window.

    The ten-order-per-turn ceiling and the abort-on-empty-shed hazard are lifted and future
    town consumption is known exactly, which is what makes this a ceiling rather than a
    plan. Carryover stays exact: units sold early keep depressing later quotes.
    """
    if quantity <= 0 or not exogenous:
        return 0, []
    marks = epoch_starts(exogenous)
    unspent = -10 ** 18
    best = [unspent] * (quantity + 1)
    best[0] = 0
    chosen = [[0] * (quantity + 1) for _ in marks]
    for epoch, (_, inventory) in enumerate(marks):
        current = [unspent] * (quantity + 1)
        for already in range(quantity + 1):
            if best[already] == unspent:
                continue
            for extra in range(quantity - already + 1):
                value = best[already] + table.revenue(inventory + already, extra)
                target = already + extra
                if value > current[target]:
                    current[target] = value
                    chosen[epoch][target] = extra
        best = current
    remaining = quantity
    plan = [0] * len(marks)
    for epoch in range(len(marks) - 1, -1, -1):
        take = min(chosen[epoch][remaining], remaining)
        plan[epoch] = take
        remaining -= take
    return max(best), plan


def realized_revenue(table, observed, recorded, item):
    """What the shipped policy actually earned, on the quote basis it really faced."""
    return sum(table.revenue(inventory, recorded.get(step, {}).get(item, 0))
               for step, inventory in observed)


def analyse_replay(path, seat=0, window_start=624, window_end=718):
    """Ceiling, realized revenue and headroom for one recorded episode."""
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    steps = raw["steps"]
    opening = steps[window_start][seat]["observation"]
    shops = list((opening.get("town") or {}).get("unlocked_shops") or [])
    shed = {item: int(quantity) for item, quantity in
            ((opening.get("private") or {}).get("shed") or {}).items() if int(quantity or 0) > 0}
    recorded = recorded_sells_by_step(steps, seat, window_start, window_end)
    rows = {}
    ceiling_total = realized_total = 0
    for item, quantity in sorted(shed.items()):
        inventories = [int(steps[step - 1][seat]["observation"]["market"]["inventory"][item])
                       for step in range(window_start, min(window_end + 1, len(steps)))]
        lowest = min(inventories) - quantity - TABLE_PAD
        highest = max(inventories) + quantity + TABLE_PAD
        table = PriceTable(item, lowest, highest)
        observed, exogenous = inventory_basis(steps, seat, item, window_start, window_end,
                                              recorded, table)
        ceiling, plan = exit_ceiling(table, quantity, exogenous)
        realized = realized_revenue(table, observed, recorded, item)
        rows[item] = {
            "shed_units_at_window_start": quantity,
            "ceiling_revenue": ceiling,
            "recorded_policy_revenue": realized,
            "headroom": ceiling - realized,
            "ceiling_plan_by_epoch": plan,
        }
        ceiling_total += ceiling
        realized_total += realized
    return {
        "kind": "terminal_exit_ceiling_state",
        "captured_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "source": f"python tools/terminal_exit_solver.py --replay {path} --seat {seat}",
        "replay_path": str(path),
        "replay_sha256": hashlib.sha256(Path(path).read_bytes()).hexdigest(),
        "episode_id": raw.get("id"),
        "module_version": raw.get("module_version"),
        "seat": seat,
        "window_start_step": window_start,
        "window_end_step": window_end,
        "observed_shops": shops,
        "final_cash_own": steps[-1][seat]["observation"]["farms"][seat].get("money"),
        "final_cash_opponent": steps[-1][seat]["observation"]["farms"][1 - seat].get("money"),
        "action_price_basis": "steps[i-1] observation, because state i records the action decided from state i-1",
        "shed_units_at_window_start_total": sum(shed.values()),
        "per_item": rows,
        "ceiling_revenue_total": ceiling_total,
        "recorded_policy_revenue_total": realized_total,
        "terminal_exit_headroom": ceiling_total - realized_total,
        "ceiling_relaxes": ["ten orders per turn", "abort of the remaining orders on an empty shed",
                            "perfect foresight of town consumption and of the opponent's supply"],
        "not_claimed": ["that a deployable planner reaches this ceiling",
                        "any win rate, band result or upload authorization",
                        "that the headroom survives once the order-slot cap is back"],
    }


def summarise(states, funding_mean, funding_share_threshold, funding_share_count):
    """Stage-0 verdict from priced states, with the dispersion the next gate needs."""
    headroom = [state["terminal_exit_headroom"] for state in states]
    if not headroom:
        return {"states": 0, "verdict": "NO_STATES"}
    above = sum(1 for value in headroom if value >= funding_share_threshold)
    ordered = sorted(headroom)
    summary = {
        "kind": "terminal_exit_stage0_summary",
        "captured_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "states": len(headroom),
        "mean_headroom": round(statistics.fmean(headroom), 2),
        "median_headroom": round(statistics.median(headroom), 2),
        "standard_deviation_headroom": round(statistics.pstdev(headroom), 2) if len(headroom) > 1 else 0.0,
        "share_at_least_threshold": round(above / len(headroom), 4),
        "threshold_count_at_least": above,
        "min_headroom": ordered[0],
        "max_headroom": ordered[-1],
        "funding_line_mean": funding_mean,
        "funding_line_share": funding_share_threshold,
        "funding_line_share_count": funding_share_count,
        "clusters_for_paired_power_at_1000": None,
        "verdict": "NOT_READ_FROM_THIS_TABLE",
    }
    funded = summary["mean_headroom"] >= funding_mean and above >= funding_share_count
    summary["verdict"] = "S0_CEILING_FUNDS_BUILD" if funded else "S0_CEILING_BELOW_FLOOR"
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--replay", type=Path, help="one recorded episode")
    parser.add_argument("--replay-dir", type=Path, help="price every episode in a directory")
    parser.add_argument("--seat", type=int, default=0)
    parser.add_argument("--window-start", type=int, default=624)
    parser.add_argument("--window-end", type=int, default=718)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--funding-mean", type=int, default=300,
                        help="frozen in the preregistration; do not retune after reading")
    parser.add_argument("--funding-share", type=int, default=150)
    parser.add_argument("--funding-share-count", type=int, default=30,
                        help="at least 25 percent of 120 states")
    args = parser.parse_args()
    paths = [args.replay] if args.replay else sorted((args.replay_dir).glob("*.json")) \
        if args.replay_dir else []
    if not paths:
        parser.error("give --replay or --replay-dir")
    states = [analyse_replay(path, args.seat, args.window_start, args.window_end)
              for path in paths]
    report = {"states": states, "summary": summarise(
        states, args.funding_mean, args.funding_share, args.funding_share_count)}
    text = json.dumps(report, ensure_ascii=False, indent=2)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text + "\n", encoding="utf-8")
    print(json.dumps(report["summary"], ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
