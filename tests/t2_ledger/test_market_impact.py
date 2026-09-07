"""Unit tests for the L2 market-impact layer (takeover D-track)."""
import os
import sys

import pytest

pytestmark = pytest.mark.archive

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from src.agent.market_impact import advise, projected_price_after_sell  # noqa: E402
from src.agent.strategy import PARAM_DEFAULTS  # noqa: E402


class _State:
    def __init__(self, inventory):
        self.market = {"inventory": inventory}


def _plan(products):
    return {"sell_products": products}


def _enable(monkeypatch):
    import src.agent.market_impact as mi
    monkeypatch.setattr(mi, "is_enabled", lambda layer: True)
    monkeypatch.setattr(mi, "strategy_params",
                        lambda layer: dict(PARAM_DEFAULTS["market_impact"]))
    return mi


def test_disabled_returns_empty():
    caps = advise(_State({}), _plan(["WHEAT", "MELON"]))
    assert caps == {}


def test_no_throttle_when_book_healthy(monkeypatch):
    mi = _enable(monkeypatch)
    # WHEAT I0 is 10000; inventory 4000 is below the 0.5*I0 throttle threshold.
    caps = mi.advise(_State({"WHEAT": 4000, "MELON": 4000}),
                     _plan(["WHEAT", "MELON"]))
    assert caps["WHEAT"] == 8
    assert caps["MELON"] == 8


def test_throttle_when_book_glutted(monkeypatch):
    mi = _enable(monkeypatch)
    # WHEAT inventory 8000 > 0.5*10000 -> glut cap (3). MELON I0 10000 too.
    caps = mi.advise(_State({"WHEAT": 8500, "MELON": 9000}),
                     _plan(["WHEAT", "MELON"]))
    assert caps["WHEAT"] == 3
    assert caps["MELON"] == 3


def test_liquidate_bypasses_throttle(monkeypatch):
    mi = _enable(monkeypatch)
    caps = mi.advise(_State({"WHEAT": 9500}), _plan(["WHEAT"]), liquidate=True)
    assert caps == {}


def test_projected_price_after_sell_monotone():
    p0 = projected_price_after_sell("WHEAT", 11000, 0)
    p1 = projected_price_after_sell("WHEAT", 11000, 50)
    assert p1 <= p0
