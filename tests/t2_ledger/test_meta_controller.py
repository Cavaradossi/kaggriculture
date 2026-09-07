"""Unit tests for the L4 tournament meta-controller (takeover D-track)."""
import os
import sys

import pytest

pytestmark = pytest.mark.archive

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from src.agent.meta_controller import lead_lag_mode, adjust_plan  # noqa: E402
from src.agent.strategy import PARAM_DEFAULTS  # noqa: E402


def _enable(monkeypatch):
    import src.agent.meta_controller as mc
    monkeypatch.setattr(mc, "is_enabled", lambda layer: True)
    monkeypatch.setattr(mc, "strategy_params",
                        lambda layer: dict(PARAM_DEFAULTS["meta_control"]))
    return mc


def test_modes():
    assert lead_lag_mode(20000, 10000) == "safe"      # +0.5 lead
    assert lead_lag_mode(10000, 20000) == "risk"      # -0.33 lag
    assert lead_lag_mode(10000, 10000) == "neutral"  # even


def test_no_adjustment_when_flag_off():
    plan = {"buy_land_target": 2, "plant_caps": {"WHEAT": 91}}
    out, mode = adjust_plan(plan, 10000, 20000)
    assert out is plan
    assert mode == "neutral"


def test_risk_mode_pushes_one_extra_land(monkeypatch):
    mc = _enable(monkeypatch)
    plan = {"buy_land_target": 2, "buy_land": 0,
            "plant_caps": {"WHEAT": 91}}
    out, mode = mc.adjust_plan(plan, 10000, 20000)
    assert mode == "risk"
    assert out["buy_land_target"] == 3
    assert out["plant_caps"]["WHEAT"] == 91 + 25  # TILES_PER_QUADRANT


def test_safe_mode_keeps_plan(monkeypatch):
    mc = _enable(monkeypatch)
    plan = {"buy_land_target": 2, "plant_caps": {"WHEAT": 91}}
    out, mode = mc.adjust_plan(plan, 20000, 10000)
    assert mode == "safe"
    assert out["buy_land_target"] == 2
