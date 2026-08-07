from src.agent.safety_layer import sanitize, fallback
from src.agent.state_parser import GameState

def _stub_state():
    # minimal fake state so sanitize normalizes hands count
    class S:
        def unit_positions(self): return [(0,0)]
        def shed(self): return {"WHEAT": 5}
    return S()

def test_idempotent():
    a = {"farmer": ["PLANT", "WHEAT"], "hands": [["NORTH"]], "market": [["SELL","WHEAT",3], ["BAD"]]}
    s = sanitize(a, _stub_state())
    assert sanitize(s, _stub_state()) == s          # INV: idempotent
    assert s["market"][0] == ["SELL","WHEAT",3]     # valid kept, invalid dropped
    assert len(s["market"]) <= 10

def test_fallback_schema():
    assert fallback() == {"farmer":["PASS"],"hands":[],"market":[]}
