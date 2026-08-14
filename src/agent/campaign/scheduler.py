"""Deadline-aware rolling match: mutate task rank/bias, do not import routing.

Layer 2: scheduler_turn (layer 4) applies Hungarian to the enriched task list.
"""
import os

from src.agent.campaign.features import features
from src.agent.campaign.tree import load_tree, predict
from src.agent.strategy import params as strategy_params, L_CAMPAIGN_SCHEDULER

_TREE = None
_TREE_LOADED = False


def reset_tree_cache():
    global _TREE, _TREE_LOADED
    _TREE = None
    _TREE_LOADED = False


def _tree():
    global _TREE, _TREE_LOADED
    if not _TREE_LOADED:
        _TREE_LOADED = True
        base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        _TREE = load_tree(os.path.join(base, "params", "campaign_trees", "scheduler.json"))
    return _TREE


def _slack(task, state):
    hour = int(getattr(state, "hour", 0) or 0)
    hours_left = max(1, 24 - hour)
    kind = task.get("kind") or ""
    target = task.get("target")
    tile = state.tile(*target) if target is not None else None
    if not isinstance(tile, dict):
        return 48
    if kind == "water":
        if int(tile.get("consecutive_unwatered", 0) or 0) >= 1:
            return hours_left
        return hours_left + 24
    if kind == "feed":
        if int(tile.get("consecutive_unfed", 0) or 0) >= 1:
            return hours_left
        return hours_left + 24
    if kind == "harvest":
        return hours_left + 8
    if kind == "care":
        return hours_left if not tile.get("cared_today", False) else 36
    if kind == "fertilize":
        return hours_left + 12
    return 48


def _mode(state):
    tree = _tree()
    if tree is None:
        return "oracle"
    return str(predict(tree, features(state)) or "oracle")


def enrich_tasks(state, tasks, n_units):
    """Return a new task list with deadline slack folded into rank and bias."""
    mode_name = _mode(state)
    if mode_name in ("myopic", "default") and _tree() is not None:
        return tasks
    cfg = strategy_params(L_CAMPAIGN_SCHEDULER)
    slack_weight = int(cfg.get("slack_weight", 4))
    hour = int(getattr(state, "hour", 0) or 0)
    hours_left = max(1, 24 - hour)
    boosted = [dict(task) for task in tasks]
    ranked = sorted(boosted, key=lambda t: (int(t.get("rank", 9)), _slack(t, state)))
    reserved = 0
    harvest_bias = mode_name == "harvest_bias"
    aggressive = mode_name in ("oracle", "aggressive_deadline")
    for task in ranked:
        slack = _slack(task, state)
        reserved += 1
        kind = task.get("kind")
        if slack <= 2 and int(task.get("rank", 9)) > 0:
            task["rank"] = 0
        elif aggressive and slack <= hours_left and reserved > max(1, n_units) * max(1, slack):
            task["rank"] = min(int(task.get("rank", 9)), 1)
        if harvest_bias and kind == "harvest":
            task["rank"] = min(int(task.get("rank", 9)), 1)
        task["bias"] = int(task.get("bias", 0)) + min(48, slack) * slack_weight
        if reserved > max(1, n_units) * 24:
            break
    return boosted
