"""Candidate entry: the card-14 PlanPolicy with the chain-dispatch choose_action swapped in.

CARD-MISSION-CHAIN-EXECUTOR-20260920. Identical to season_plan_generation/plan_entry.py in market
blocks, plan switching at FINAL_PLAN_STEP, pre-shell tape capture and parent overlays; the only
difference is that the day's worker decisions come from chain_dispatch (forced-unload carry policy)
instead of the frozen dispatcher.
"""
from __future__ import annotations

import copy
import json
from pathlib import Path

from src.agent.experiments.mission_chain_executor import chain_dispatch as dispatch
from src.agent.experiments.season_plan_generation.plan_entry import (
    _OrdersAsTape, _load_parent, load_plan)  # noqa: F401


class ChainPlanPolicy:
    """Macro plan market block plus chain-dispatched work, otherwise the parent's own safety shells."""

    def __init__(self, plan, base_actions_path=None):
        self.parent = _load_parent()
        self.orders_by_step = {int(step): [list(order) for order in orders]
                               for step, orders in plan["orders_by_step"].items()}
        self.budgets = {int(day): dict(counts) for day, counts in plan["work_budget_by_day"].items()}
        actions_path = (Path(base_actions_path) if base_actions_path
                        else Path(__file__).resolve().parent.parents[3] / "actions.json")
        self.final_tape = json.loads(actions_path.read_text(encoding="utf-8"))[2]
        self.players = {}

    def _view(self, observation):
        farm = observation["farms"][observation["player"]]
        private = observation["private"]
        return {"tiles": farm["tiles"],
                "positions": [farm["farmer"], *(farm["hands"] or [])],
                "inventories": private["inventories"],
                "shed": {item: max(0, int(qty)) for item, qty in private["shed"].items()},
                "seeds": {item: max(0, int(qty)) for item, qty in (private.get("seeds") or {}).items()},
                "prices": observation["market"]["prices"]}

    def act(self, observation):
        step, player = int(observation["step"]), int(observation["player"])
        memory = self.players.get(player)
        if memory is None or step <= memory["last_step"]:
            memory = self.players[player] = {"last_step": -1, "day": -1, "tasks": {}, "budget": {}}
        memory["last_step"] = step

        if step >= self.parent.FINAL_PLAN_STEP:
            block = self.final_tape[step]
            action = {"farmer": list(block.get("farmer") or ["PASS"]),
                      "hands": [list(worker) for worker in block.get("hands") or []],
                      "market": copy.deepcopy(block.get("market") or [])}
            tape_future = {s: self.final_tape[s] for s in range(step, len(self.final_tape))}
        else:
            day = dispatch.day_of(step)
            if day != memory["day"]:
                memory["day"] = day
                memory["tasks"] = {}
                memory["budget"] = dict(self.budgets.get(day, {}))

            view = self._view(observation)
            configuration = observation.get("configuration") or {}
            needs = dispatch.live_needs(view, day, memory["budget"], view["seeds"], configuration)
            workers = [dispatch.choose_action(view, worker, memory["tasks"], needs, memory["budget"],
                                              configuration)
                       for worker in range(len(view["positions"]))]
            action = {"farmer": workers[0] if workers else ["PASS"], "hands": workers[1:],
                      "market": copy.deepcopy(self.orders_by_step.get(step, []))}
            tape_future = _OrdersAsTape(self.orders_by_step)

        state = self._parent_state(player, step)
        self.last_raw = copy.deepcopy(action)
        self.parent.repair_weeds(action, self.parent.FarmView(observation), state, step)
        self.parent.subtract_advanced_sales(action, state, step)
        self.parent.advance_sales(action, self.parent.FarmView(observation), state,
                                  tape_future, step)
        action["market"] = action["market"][:self.parent.MAX_ORDERS]
        if step == self.parent.LAST_STEP:
            action = self.parent.liquidate(self.parent.FarmView(observation))
            self.last_raw = copy.deepcopy(action)
        return action

    def _parent_state(self, player, step):
        state = getattr(self, "_day_states", None)
        if state is None:
            state = self._day_states = {}
        current = state.get(player)
        if current is None or step <= current.last_step:
            current = state[player] = self.parent.DayState()
        return current
