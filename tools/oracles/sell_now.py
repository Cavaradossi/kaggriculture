import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

import src.agent.market_planner as market_planner

market_planner.LIQUIDATE_FROM_DAY = 0
market_planner.SELL_CAP_PER_TURN = 100

from src.agent.policy import agent  # noqa: E402,F401
