"""Production-mix overrides for E9 (not a production layer).

Patches ``strategy.params(L_STAGED_CAP2)`` so planner_day reads the experiment
caps. Sell path is untouched. Opponent intervals are not consumed.
"""
from src.agent.strategy import L_STAGED_CAP2
import src.agent.strategy as strategy

CHAMPION_STRAWBERRY_CAP = 34
CHAMPION_YARN_BRANCH = 18
STRAW_MORE = 40
STRAW_LESS = 26
WOOL_MORE = 22
WOOL_LESS = 14


def strawberry_caps(cap):
    cap = int(cap)
    return {
        "strawberry_pre_cap": cap,
        "strawberry_open_cap": cap,
        "strawberry_full_cap": cap,
    }


def yarn_branch(total_animals):
    return {"yarn_branch_animals": int(total_animals)}


def patch_staged(**overrides):
    orig = strategy.params

    def params(layer, path=None):
        data = orig(layer, path)
        if layer == L_STAGED_CAP2 and overrides:
            data = dict(data)
            data.update(overrides)
        return data

    strategy.params = params
    return overrides
