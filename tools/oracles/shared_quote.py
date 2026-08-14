"""Closed-loop wrapper: enable the E8 shared-quote sell rule. Last callable is agent."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)
sys.path.insert(0, HERE)

import src.agent.market_planner as market_planner
from shared_quote_policy import advise_quantity

_ORIG = market_planner._cohort_sell_cap


def _shared_quote_cap(state, item, quantity, opp_intervals, plan, liquidate):
    quantity = advise_quantity(
        state, item, quantity, opp_intervals=opp_intervals, liquidate=liquidate,
    )
    return _ORIG(state, item, quantity, opp_intervals, plan, liquidate)


market_planner._cohort_sell_cap = _shared_quote_cap

from src.agent.policy import agent  # noqa: E402,F401
