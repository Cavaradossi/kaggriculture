"""Frozen opponent matrix for the Windows scaling campaign."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from src.agent.constants import PRODUCTS
from src.agent.policy import agent as production_agent
from src.agent.state_parser import GameState
from src.agent import strategy as _strategy
from tools.winrate_gate import IsolatedFileAgent

CHAMPION_WORKTREE = os.path.join(ROOT, ".wt_champion_6ad08fe")
CHAMPION_MAIN = os.path.join(CHAMPION_WORKTREE, "main.py")
LIQUIDATE_FROM_DAY = 28


def ensure_champion_worktree():
    if os.path.isfile(CHAMPION_MAIN):
        return CHAMPION_MAIN
    raise FileNotFoundError(
        "champion worktree missing at %s; run git worktree add .wt_champion_6ad08fe 6ad08fe"
        % CHAMPION_WORKTREE
    )


def layer_agent(layers, params_by_layer=None):
    """In-process agent with per-call strategy overrides (safe vs same-process opponent)."""
    def agent(observation, configuration):
        with _strategy.temporary_overrides(
                layers=layers, params_by_layer=params_by_layer):
            return production_agent(observation, configuration)
    return agent


def production():
    return production_agent


def cap1_agent():
    return layer_agent({"staged_cap2": False})


def _rewrite_sells(action, observation, policy):
    state = GameState(observation)
    market = [list(order) for order in (action.get("market") or [])]
    kept = [order for order in market if not (order and order[0] == "SELL")]
    sells = []
    if policy == "glut":
        for item in PRODUCTS:
            qty = int(state.shed().get(item, 0) or 0)
            if qty > 0:
                sells.append(["SELL", item, qty])
    elif policy == "withhold":
        if int(state.day) >= LIQUIDATE_FROM_DAY:
            for item in PRODUCTS:
                qty = int(state.shed().get(item, 0) or 0)
                if qty > 0:
                    sells.append(["SELL", item, qty])
    elif policy == "reactive":
        for item in PRODUCTS:
            qty = int(state.shed().get(item, 0) or 0)
            if qty <= 0:
                continue
            ratio = float(state.price_ratio(item))
            if ratio >= 1.0:
                sells.append(["SELL", item, min(qty, 12)])
            elif ratio >= 0.9:
                sells.append(["SELL", item, min(qty, 6)])
    else:
        return action
    action = dict(action)
    action["market"] = (sells + kept)[:10]
    return action


def sell_bot(policy):
    def agent(observation, configuration):
        action = production_agent(observation, configuration)
        return _rewrite_sells(action, observation, policy)
    return agent


def make_opponent(opp_id):
    if opp_id == "champion_6ad08fe":
        path = ensure_champion_worktree()
        return IsolatedFileAgent(path), True
    if opp_id == "distilled_v1":
        return production(), False
    if opp_id == "cap1":
        return cap1_agent(), False
    if opp_id == "reactive_market_bot":
        return sell_bot("reactive"), False
    if opp_id == "glut_bot":
        return sell_bot("glut"), False
    if opp_id == "withhold_bot":
        return sell_bot("withhold"), False
    raise KeyError("unknown opponent %r" % opp_id)
