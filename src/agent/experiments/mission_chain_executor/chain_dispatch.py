"""Chain dispatch: the frozen card-14 layer with corrected carry accounting and forced unload legs.

CARD-MISSION-CHAIN-EXECUTOR-20260920 fix iteration 1. The P1 trace showed harvested goods stranding
in worker bags (carried 10-18 at every day end, shed stuck at 3-5 all season) while the engine
destroys carried stock when the crew disbands. The inherited choose_action subtracts two exemptions
from the load that triggers the unloading errand: animal products are treated as an "errand" that
never goes to the shed, and held wheat is exempt up to the day's FEED count even when no feeding is
actually next. The base tape drops stock constantly; a worker carrying milk is a worker with work in
the wrong place.

Changes against the frozen module, and only these:
- load counts every carried item; the wheat exemption only covers animals an unfed FEED need can
  actually consume THIS turn by a worker standing where it can feed (a bag of wheat far from any
  unfed animal is stock, not feed);
- after a work verb completes, a worker still carrying stock is put straight into the unloading
  task instead of re-entering the need scan.

live_needs, claiming, budget mutation and every verb primitive are the frozen module's, re-exported.
"""
from __future__ import annotations

from src.agent.experiments.season_plan_generation.dispatch import (  # noqa: F401
    ANIMAL_PRODUCT, ANIMAL_STRUCTURE, BUDGETED_VERBS, BUILD_FOR_STRUCTURE,
    CARD, CROP_ORDER, PRIORITY, SHED_CENTRE, TURNS_PER_DAY, WALKING,
    carrying, cost_of, daily_work_budget, day_of, is_shed_adjacent, live_needs,
    step_toward, tile_at,
)
from src.agent.experiments.season_plan_generation import dispatch as frozen


def _unload_bound_load(view, worker, needs, held):
    """Everything the worker carries that has no live feeding match at its own tile today."""
    load = sum(held.values())
    position = tuple(view["positions"][worker])
    feed_here = sum(1 for need in needs
                    if need["verb"] == "FEED" and tuple(need["at"]) == position)
    if feed_here:
        load -= min(int(held.get("WHEAT") or 0), feed_here)
    return max(0, load)


def choose_action(view, worker, state, needs, budget_left, configuration):
    """Frozen claim/refill/perform logic with the carry-accounting and post-work unload fixes."""
    position = tuple(view["positions"][worker])
    held = carrying(view["inventories"][worker] if worker < len(view["inventories"]) else {})
    load = _unload_bound_load(view, worker, needs, held)
    task = state.get(worker)

    if task and task.get("kind") == "unloading" and is_shed_adjacent(position):
        state.pop(worker)
        return ["DROP"]
    if task:
        tile = tile_at(view, task["at"])
        if tile == "OFFBOARD" or tile == "LOCKED" or not frozen._still_live(task, tile, view, worker):
            state.pop(worker)
            if task.get("kind") == "work":
                cost = task.get("cost", task["verb"])
                budget_left[cost] = budget_left.get(cost, 0) + 1
            task = None

    if task is None:
        if load and not is_shed_adjacent(position):
            # Stock in the bag outranks a fresh claim: the engine deletes it at day end, the shed
            # does not, and the plan's income line runs through SELL on shed contents.
            task = state[worker] = {"kind": "unloading", "at": frozen._nearest_shed(position)}
        else:
            for index, need in enumerate(needs):
                if need["at"] != position or budget_left.get(cost_of(need), 0) <= 0:
                    continue
                if not frozen._can_perform(view, worker, need, held):
                    continue
                needs.pop(index)
                budget_left[cost_of(need)] = budget_left[cost_of(need)] - 1
                performed = [need["verb"], *need["args"]]
                if carrying(view["inventories"][worker] if worker < len(view["inventories"]) else {}) \
                        and need["verb"] in ("HARVEST", "COLLECT_FERTILIZER"):
                    pass  # the carry shows up next turn; the standing check cannot see its own effect
                return performed
            if _wants_feed_replenishment(view, worker, needs, budget_left, load):
                task = state[worker] = {"kind": "refill", "at": frozen._nearest_shed(position)}
            else:
                task = frozen._claim(view, needs, worker, position, budget_left, state, held)
                if task:
                    state[worker] = task

    if task is None:
        return ["PASS"]

    if task["kind"] == "fetching" and is_shed_adjacent(position):
        state[worker] = task["then"]
        return list(task["pickup"])

    if is_shed_adjacent(position) and task["at"] in SHED_CENTRE:
        if task["kind"] == "refill":
            item = frozen._refill_item(view, budget_left)
            state.pop(worker)
            return item or ["PASS"]
        heaviest = max(held, key=lambda name: (held[name], name)) if held else None
        return ["PLACE", heaviest, held[heaviest]] if heaviest else ["PASS"]

    if tuple(position) == tuple(task["at"]):
        state.pop(worker)
        if task["verb"] in ("PLANT", "BUILD_PASTURE", "BUILD_COOP") and not held:
            tile = tile_at(view, task["at"])
            if isinstance(tile, dict) and tile.get("kind") == "WEED":
                state[worker] = task
                return ["DIG"]
        return [task["verb"], *task.get("args", [])]

    return [frozen.step_toward(position, task["at"])[0][0]]


def _wants_feed_replenishment(view, worker, needs, budget_left, load):
    """Go fetch feed only when unfed animals exist AND the bag is otherwise empty (load 0)."""
    if load:
        return False
    if carrying(view["inventories"][worker] if worker < len(view["inventories"]) else {}):
        return False
    return budget_left.get("PICKUP", 0) > 0 and any(need["verb"] == "FEED" for need in needs)
