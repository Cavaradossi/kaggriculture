import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

import src.agent.planner_day as planner

_orig = planner._staged_animal_targets


def _treatment(state, params):
    del state, params
    return {"COW": 1, "SHEEP": 4}


planner._staged_animal_targets = _treatment

from src.agent.policy import agent  # noqa: E402,F401
