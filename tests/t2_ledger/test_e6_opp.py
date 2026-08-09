import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from src.agent.opponent_tracker import OpponentTracker, _PRIOR_WIDTH
from src.agent.ledger.core import score_candidate
from src.agent.consumption import LedgerValue, Provenance, Usage

class _C:
    def __init__(self, p): self.params = p

def test_tracker_emits_wheat_fert_intervals():
    tr = OpponentTracker()
    iv = tr.update({"money": 2800})
    assert "WHEAT" in iv and "FERTILIZER" in iv
    assert set(iv["WHEAT"].keys()) == {"buy", "sell"}

def test_tracker_floor_rule_narrows():
    # At price floor the balance equation (BLUEPRINT §5) bounds net flow and the
    # tracker must NARROW the interval, not just widen. Exercised with a saturated
    # market so price_for returns the floor. A plain money drop alone (no floor,
    # no tile signal) does NOT validly narrow gross buy/sell -- that needs the
    # tile-delta signal (calibration TODO).
    tr = OpponentTracker()
    tr.update({"money": 3000}, market={"WHEAT": 10**9})
    tr.update({"money": 2000}, market={"WHEAT": 10**9})   # spent 1000
    assert tr.intervals["WHEAT"]["buy"][1] <= _PRIOR_WIDTH["WHEAT"]
    assert tr.intervals["WHEAT"]["sell"][1] <= _PRIOR_WIDTH["WHEAT"]

def test_led008_shared_path_uses_opp_intervals():
    c = _C({"crops": {"WHEAT": 16}, "seed_cost": 320, "wheat_buy": 0, "fert_buy": 0})
    base = score_candidate(c)["shared_procurement_cost_path"]
    opp = {"WHEAT": LedgerValue({"Q_buy_opp": (0, 50), "Q_sell_opp": (0, 0)},
                                Provenance.LEDGER, Usage.SCORE,
                                cap_id="CAP_OPP_FLOW_IDENTIFIABILITY")}
    with_opp = score_candidate(c, opp_intervals=opp)["shared_procurement_cost_path"]
    assert "WHEAT" in with_opp and with_opp["WHEAT"] != base.get("WHEAT", [])
