"""Unit tests for the L3 opponent-flow consumer (takeover D-track)."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from src.agent.capability import ENV_VERSION, SOURCE_HASH  # noqa: E402
from src.agent.consumption import LedgerValue, Provenance, Usage  # noqa: E402
from src.agent.opponent_flow_consumer import (  # noqa: E402
    wheat_net_buy, wheat_net_sell, apply_production, sell_hold_products,
)


def _lv(buy, sell):
    return LedgerValue(
        value={"Q_buy_opp": tuple(buy), "Q_sell_opp": tuple(sell)},
        provenance=Provenance.LEDGER, usage=Usage.SCORE,
        cap_id="CAP_OPP_FLOW_IDENTIFIABILITY",
        env_version=ENV_VERSION, source_hash=SOURCE_HASH,
    )


def _intervals(buy=(0, 0), sell=(0, 0)):
    return {"WHEAT": _lv(buy, sell)}


def _plan():
    return {"plant_caps": {"WHEAT": 41, "MELON": 26, "CARROT": 12}}


def test_signed_midpoints():
    iv = _intervals(buy=(50, 50), sell=(0, 0))
    assert wheat_net_buy(iv) == 50.0
    assert wheat_net_sell(iv) == -50.0
    iv2 = _intervals(buy=(0, 0), sell=(40, 40))
    assert wheat_net_sell(iv2) == 40.0


def test_no_shift_below_threshold_even_when_forced():
    plan = apply_production(_plan(), _intervals(buy=(5, 5)), force=True)
    assert plan["plant_caps"] == _plan()["plant_caps"]


def test_shift_on_strong_buy_pressure_forced():
    plan = apply_production(_plan(), _intervals(buy=(50, 50)), force=True)
    assert plan["plant_caps"]["WHEAT"] == 41 + 5
    assert plan["plant_caps"]["MELON"] == 26 - 5


def test_no_shift_when_flag_off_and_not_forced(monkeypatch):
    # Explicitly disable the layer; without force the plan is unchanged.
    import src.agent.opponent_flow_consumer as ec
    monkeypatch.setattr(ec, "strategy_is_enabled", lambda layer: False)
    plan = apply_production(_plan(), _intervals(buy=(50, 50)))
    assert plan["plant_caps"] == _plan()["plant_caps"]


def test_sell_hold_on_opponent_dump_forced():
    held = sell_hold_products(_intervals(buy=(0, 0), sell=(50, 50)), force=True)
    assert held == {"WHEAT"}


def test_no_sell_hold_when_flag_off(monkeypatch):
    # Explicitly disable the layer; without force nothing is held.
    import src.agent.opponent_flow_consumer as ec
    monkeypatch.setattr(ec, "strategy_is_enabled", lambda layer: False)
    held = sell_hold_products(_intervals(buy=(0, 0), sell=(50, 50)))
    assert held == set()


def test_flag_path_enables_consumer(monkeypatch):
    import src.agent.opponent_flow_consumer as ec
    monkeypatch.setattr(ec, "strategy_is_enabled", lambda layer: True)
    plan = apply_production(
        _plan(), _intervals(buy=(50, 50)),
        confidence={"WHEAT": 1.0},
    )
    assert plan["plant_caps"]["WHEAT"] == 41 + 5


def test_enabled_consumer_fails_closed_without_confidence(monkeypatch):
    import src.agent.opponent_flow_consumer as ec
    monkeypatch.setattr(ec, "strategy_is_enabled", lambda layer: True)
    plan = apply_production(_plan(), _intervals(buy=(50, 50)))
    assert plan["plant_caps"] == _plan()["plant_caps"]
