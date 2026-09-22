"""Which action tape the shipped entry point is playing, recovered from what the agent can see.

The entry point is not a planner. It picks one of the 13 complete tapes by the ordered first two
shops it has observed, swaps to tape 2 near the end, and then repairs that row locally. So the
decision an atomic student is asked to imitate is mostly a position in a script, and the first
question is whether the published observation says which script and which position.

This module reproduces that selection from the observation alone. The step thresholds and the pair
table are read from the entry point at load time so the two cannot drift; the contract test checks
the same thing at test time, which is where the read is allowed to fail loudly.

Offline tooling: nothing in here is shipped.
"""
import importlib.util
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENTRY_POINT = os.path.join(ROOT, "main.py")
TAPE_FILE = os.path.join(ROOT, "actions.json")
PLAN_SLOTS = 14


def entry_point_rule():
    """The entry point's own plan table and step thresholds."""
    spec = importlib.util.spec_from_file_location("entry_tape_identity", ENTRY_POINT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def load_tapes():
    with open(TAPE_FILE, encoding="utf-8") as handle:
        return json.load(handle)


class TapeIdentity:
    """plan_index(unlocked_shops, step) plus the tape row behind that key.

    `Policy.act` only re-reads the shop pair at its route step, so the plan is fixed from then on.
    Reading the same pair at every later step gives the same answer because the first two entries of
    the unlocked-shop list never change once two shops exist; the equality is what the contract
    test pins, not an assumption left in prose.
    """

    def __init__(self, tapes=None, pair_to_plan=None, route_step=None, final_step=None):
        if pair_to_plan is None:
            entry = entry_point_rule()
            pair_to_plan = dict(entry.SHOP_PLANS)
            route_step, final_step = entry.ROUTE_STEP, entry.FINAL_PLAN_STEP
        self.pair_to_plan = pair_to_plan
        self.route_step = route_step
        self.final_step = final_step
        self.tapes = tapes if tapes is not None else load_tapes()

    def plan_index(self, unlocked_shops, step):
        if step >= self.final_step:
            return 2
        if step < self.route_step:
            return 0
        return self.pair_to_plan.get(tuple(list(unlocked_shops or [])[:2]), 0)

    def plan_slot(self, unlocked_shops, step):
        """One-hot index: 13 for the pre-route window, otherwise the tape being played."""
        return PLAN_SLOTS - 1 if step < self.route_step else self.plan_index(unlocked_shops, step)

    def units(self, plan, step):
        """The tape's own unit list for one turn: farmer first, then hands, before any repair."""
        if step >= len(self.tapes[plan]):
            return []
        row = self.tapes[plan][step]
        return [row.get("farmer") or ["PASS"]] + list(row.get("hands") or [])
