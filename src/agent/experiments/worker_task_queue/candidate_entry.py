"""Candidate entry point: the parent's plan and safety shell, the dispatch layer's per-turn choices.

CARD-WORKER-TASK-QUEUE-20260919. Only one thing differs from the inherited entry point: where a
worker's verb for this turn comes from. The route choice, the market block, the sale advancement, the
shed projection, the weed substitution, the order cap, the end-of-season liquidation and the exception
fallback are the parent's own functions, imported rather than retyped, so a difference in cash can be
read as a difference in labour dispatch and nothing else.

Run it as an agent by giving tools/run_episode.py this file's directory: the Kaggle loader only needs a
module-level `agent(observation, configuration)`.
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

from src.agent.experiments.worker_task_queue import dispatch  # noqa: E402


def _load_parent():
    spec = importlib.util.spec_from_file_location("inherited_entry_point", ROOT / "main.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class QueuePolicy:
    """Plays the inherited tape's plan through live dispatch, inside the inherited safety shell."""

    def __init__(self, folder=ROOT):
        self.parent = _load_parent()
        self.tapes = json.loads((Path(folder) / "actions.json").read_text())
        if len(self.tapes) != 13 or any(len(tape) != self.parent.LAST_STEP + 1 for tape in self.tapes):
            raise ValueError("Expected 13 complete, 719-turn action tapes")
        self.budgets = [dispatch.daily_work_budget(tape) for tape in self.tapes]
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
            memory = self.players[player] = {"last_step": -1, "day": -1, "tasks": {}, "budget": {},
                                             "plan": 0}
        memory["last_step"] = step

        if step == self.parent.ROUTE_STEP:
            shops = observation["town"]["unlocked_shops"]
            memory["plan"] = self.parent.SHOP_PLANS.get(tuple(shops[:2]), 0)
        if step == self.parent.FINAL_PLAN_STEP:
            memory["plan"] = 2

        day = dispatch.day_of(step)
        if day != memory["day"]:
            memory["day"] = day
            memory["tasks"] = {}  # The tape's own plan restarts each day; so does our task memory.
            memory["budget"] = dict(self.budgets[memory["plan"]].get(day, {}))

        tape = self.tapes[memory["plan"]]
        view = self._view(observation)
        configuration = observation.get("configuration") or {}
        needs = dispatch.live_needs(view, day, memory["budget"], view["seeds"], configuration)
        workers = [dispatch.choose_action(view, worker, memory["tasks"], needs, memory["budget"],
                                          configuration)
                   for worker in range(len(view["positions"]))]
        action = {"farmer": workers[0] if workers else ["PASS"], "hands": workers[1:],
                  "market": copy.deepcopy(tape[step].get("market") or [])}

        state = self._parent_state(player, step)
        self.parent.repair_weeds(action, self.parent.FarmView(observation), state, step)
        self.parent.subtract_advanced_sales(action, state, step)
        self.parent.advance_sales(action, self.parent.FarmView(observation), state, tape, step)
        action["market"] = action["market"][:self.parent.MAX_ORDERS]
        if step == self.parent.LAST_STEP:
            return self.parent.liquidate(self.parent.FarmView(observation))
        return action

    def _parent_state(self, player, step):
        """The parent's own DayState, so its weed and sale memory stays in one place."""
        state = getattr(self, "_day_states", None)
        if state is None:
            state = self._day_states = {}
        current = state.get(player)
        if current is None or step <= current.last_step:
            current = state[player] = self.parent.DayState()
        return current


_POLICY = None


def agent(observation, configuration=None):
    global _POLICY
    try:
        if _POLICY is None:
            folder = Path(agent.__code__.co_filename).resolve().parent
            while not (folder / "actions.json").exists() and folder != folder.parent:
                folder = folder.parent
            _POLICY = QueuePolicy(folder)
        return _POLICY.act(observation)
    except Exception:
        return _load_parent()._online_pass_fallback(observation)
