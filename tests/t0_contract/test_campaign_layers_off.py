"""Campaign layers default OFF; holdout seal; metrics; no sklearn in src/agent."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import pytest

from src.agent import strategy as _strategy
from src.agent.campaign.capital import maybe_cash_reserve
from src.agent.campaign.tree import predict
from tools.campaign.metrics import cvar, oracle_screen_pass, seed_cluster_summary, wilson_ci
from tools.campaign.splits import seeds_for


def test_campaign_layers_default_off():
    assert _strategy.is_enabled(_strategy.L_CAMPAIGN_SCHEDULER) is False
    assert _strategy.is_enabled(_strategy.L_CAMPAIGN_CAPITAL) is False
    assert _strategy.is_enabled(_strategy.L_CAMPAIGN_MARKET) is False


def test_cash_reserve_hook_is_identity_when_off():
    plan = {"hire_count": 4, "plant_caps": {"WHEAT": 40}, "buy_land_target": 1}
    assert maybe_cash_reserve(plan, 0.0) == 0.0
    assert maybe_cash_reserve({"campaign_cash_reserve": 2000}, 0.0) == 0.0


def test_prereg_splits_are_disjoint():
    train, prereg = seeds_for("train")
    val, _ = seeds_for("validation")
    hold = prereg["seeds"]["holdout"]
    assert not (set(train) & set(val))
    assert not (set(train) & set(hold))
    assert not (set(val) & set(hold))
    assert 0 not in set(train) | set(val) | set(hold)
    assert len(train) == 48 and len(val) == 24 and len(hold) == 24


def test_holdout_sealed_before_phase4():
    with pytest.raises(RuntimeError, match="sealed"):
        seeds_for("holdout", phase=1, consume_holdout=True)


def test_metrics_wilson_and_cvar():
    low, high = wilson_ci(17, 24)
    assert low > 0.5
    assert cvar([-10, -4, 0, 1, 2, 3, 8, 9, 10, 12], 0.10) == -10.0
    games = [
        {"seed": 1, "candidate_reward": 90000, "opponent_reward": 80000, "status": "DONE"},
        {"seed": 1, "candidate_reward": 88000, "opponent_reward": 81000, "status": "DONE"},
        {"seed": 2, "candidate_reward": 70000, "opponent_reward": 90000, "status": "DONE"},
        {"seed": 2, "candidate_reward": 71000, "opponent_reward": 89000, "status": "DONE"},
    ]
    summary = seed_cluster_summary(games)
    assert summary["wins"] == 1 and summary["losses"] == 1
    ok, reasons = oracle_screen_pass(summary, {"paired_score_gt": 0.5, "mean_margin_gt": 0.0,
                                               "crashes": 0, "illegal": 0})
    assert ok is False and "paired_score" in reasons


def test_cart_predict_pure_python():
    tree = {"root": {"feat": "cash", "thr": 1000, "left": {"label": "delay_land"},
                     "right": {"label": "extra_crew"}}}
    assert predict(tree, {"cash": 10}) == "delay_land"
    assert predict(tree, {"cash": 5000}) == "extra_crew"


def test_src_agent_does_not_import_sklearn():
    agent_root = os.path.join(ROOT, "src", "agent")
    hits = []
    for dirpath, _, files in os.walk(agent_root):
        for name in files:
            if not name.endswith(".py"):
                continue
            path = os.path.join(dirpath, name)
            text = open(path, encoding="utf-8").read()
            if "import sklearn" in text or "from sklearn" in text:
                hits.append(path)
    assert hits == []
