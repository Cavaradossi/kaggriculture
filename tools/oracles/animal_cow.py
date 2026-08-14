import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

import src.agent.planner_day as planner

_orig = planner._staged_animal_targets


def _treatment(state, params):
    base = _orig(state, params) or {"COW": 1, "SHEEP": 4}
    total = sum(int(v or 0) for v in base.values())
    sheep = min(4, int(base.get("SHEEP", 0) or 0))
    return {"COW": max(0, total - sheep), "SHEEP": sheep}


planner._staged_animal_targets = _treatment

from src.agent.policy import agent  # noqa: E402,F401
