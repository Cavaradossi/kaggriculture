import os

from src.agent.capability import CAP_ID
from src.agent.market_planner import build_market_orders as build_market


from src.agent.consumption import (LedgerValue, Provenance, Usage,
                                    can_score, can_enter_param_grid, CapabilityProfile)

def test_cap002_score_only():
    v = LedgerValue(1.0, Provenance.LEDGER, Usage.SCORE)
    assert can_score(v) and not can_enter_param_grid(v)

def test_cap003_quota():
    v = LedgerValue(1.0, Provenance.LEDGER, Usage.QUOTA)
    assert can_score(v) and can_enter_param_grid(v)

def test_cap001_provisional():
    v = LedgerValue(1.0, Provenance.PROVISIONAL, Usage.QUOTA)
    assert not can_score(v) and not can_enter_param_grid(v)

def test_cap004_gated_unverified():
    v = LedgerValue(1.0, Provenance.GATED, Usage.QUOTA, cap_id="CAP_X")
    assert not can_enter_param_grid(v, CapabilityProfile())  # no verified cap -> reject


def test_profile_parses_capabilities():
    # CONS-001 regression: CapabilityProfile must read the nested "capabilities"
    # block. Otherwise is_consumable() returns False for every cap and the agent
    # silently stops buying seeds (the E1 false green).
    here = os.path.dirname(__file__)
    path = os.path.abspath(os.path.join(here, "..", "..", "src", "agent", "params", "caps.json"))
    prof = CapabilityProfile(path)
    assert prof.is_consumable(CAP_ID.BUY_USE_ORDER.value) is True
    assert prof.is_consumable(CAP_ID.HIRE_TIMING.value) is True
    assert prof.is_consumable("DOES_NOT_EXIST") is False


def _stub_state(seeds, money):
    class _S:
        def seeds(self):
            return seeds
        def money(self):
            return money
        def shed(self):
            return {}
    return _S()


def test_market_planner_respects_profile():
    # CONS-002 regression: when the seed-buy cap is not consumable, build() must
    # emit no BUY_SEED orders. A dead gate would emit them anyway.
    plan = {"bootstrap_day0": True, "sell_products": []}

    class _BlockedProfile:
        def is_consumable(self, cap_id):
            return False

    orders = build_market(_stub_state({"WHEAT": 0, "CARROT": 0}, 3000),
                          plan, {"cash_reserve": 0.0}, _BlockedProfile())
    assert all(o[0] != "BUY_SEED" for o in orders)
