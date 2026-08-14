"""Opponents: IsolatedFileAgent worktrees plus sell-wrapper bots. No Pool."""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

WORKTREES = {
    "champion_6ad08fe": os.path.join(ROOT, ".wt_champion_6ad08fe", "main.py"),
    "lock_0443629": os.path.join(ROOT, ".wt_0443629", "main.py"),
    "fert_af14b0f": os.path.join(ROOT, ".wt_af14b0f", "main.py"),
    "joint_c224927": os.path.join(ROOT, ".wt_c224927", "main.py"),
    "head_file": os.path.join(ROOT, "main.py"),
}


def isolated(path):
    from tools.winrate_gate import IsolatedFileAgent
    return IsolatedFileAgent(path)


def sell_wrapper(base_agent, policy):
    """Wrap a callable agent; mutate only market orders (reactive/glut/withhold)."""

    def wrapped(obs, cfg):
        action = base_agent(obs, cfg)
        if not isinstance(action, dict):
            return action
        market = list(action.get("market") or [])
        if policy == "glut":
            market = [["SELL", "WHEAT"], ["SELL", "MELON"], ["SELL", "STRAWBERRY"]] + market
        elif policy == "withhold":
            market = [row for row in market
                      if not (isinstance(row, (list, tuple)) and row and row[0] == "SELL")]
        elif policy == "reactive":
            prices = {}
            try:
                prices = (obs.get("market") or {}).get("prices") or {}
            except Exception:
                prices = {}
            extra = []
            for item, px in prices.items():
                try:
                    if float(px) > 20:
                        extra.append(["SELL", item])
                except (TypeError, ValueError):
                    pass
            market = extra + market
        action = dict(action)
        action["market"] = market[:10]
        return action

    wrapped.close = getattr(base_agent, "close", lambda: None)
    return wrapped
