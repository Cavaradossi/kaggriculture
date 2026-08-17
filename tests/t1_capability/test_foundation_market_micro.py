"""Engine-pinned market micros for MARKET-GAME-DP-001."""
from tools.foundation_market_dp import run_micros


def test_market_micros_match_pinned_engine():
    rec = run_micros()
    failed = [f["name"] for f in rec["findings"] if not f["ok"]]
    assert rec["micro_pass"], failed
