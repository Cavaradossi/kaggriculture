"""Candidate entry point: a generated macro plan drives market orders and the day's work budget.

CARD-SEASON-PLAN-GENERATION-20260920. This is the worker-task-queue dispatch layer with the one
change that card's decision said was required: the market block and the per-day work budget come
from the generated plan itself, not from an inherited recording. The recording's market orders bought
the seeds, feed and daily crew its own choreography could employ, so keeping them unchanged made the
isolation unstable (that card's decision, 2026-09-19 13:56Z). Here orders, budget and crew scale
together by construction.

Everything safety-related is the parent's own code, imported rather than retyped: the weed repair,
the sale advancement pair, the order cap and the end-of-season liquidation.

Offline tooling: this module is used by tools/season_plan_record.py to self-record tapes and is never
imported by online code.
"""
from __future__ import annotations

import copy
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.agent.experiments.season_plan_generation import dispatch  # noqa: E402


def _load_parent():
    spec = importlib.util.spec_from_file_location("inherited_entry_point", ROOT / "main.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class PlanPolicy:
    """Plays one macro plan: dated market orders plus a per-day work budget, dispatched live.

    The shipped entry point's plan switching is reproduced exactly: from FINAL_PLAN_STEP the base
    plan 2 tape drives the turn, because a candidate replaces only the plan 0 entry. Recording
    without this would make the tape unreplayable through the real router at step 648.
    """

    def __init__(self, plan, base_actions_path=None):
        self.parent = _load_parent()
        self.orders_by_step = {int(step): [list(order) for order in orders]
                               for step, orders in plan["orders_by_step"].items()}
        self.budgets = {int(day): dict(counts) for day, counts in plan["work_budget_by_day"].items()}
        actions_path = Path(base_actions_path) if base_actions_path else ROOT / "actions.json"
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
        # A tape stores the pre-shell action stream: the entry point applies the weed queue and the
        # sale advancement at play time, and recording their output would apply them twice on replay.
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


class _OrdersAsTape:
    """Presents the plan's future market blocks in the shape the parent's sale advancer reads."""

    def __init__(self, orders_by_step):
        self.orders_by_step = orders_by_step

    def __getitem__(self, step):
        return {"market": self.orders_by_step.get(step, [])}


def load_plan(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))
