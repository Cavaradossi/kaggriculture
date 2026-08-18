"""Engine micros for CARD-MARKET-02. Pin 1.32.6. DP must not run if these fail."""
from __future__ import annotations

from tools.market_bellman import run_micros
from tools.market_bellman_common import ENGINE_SHA


def test_engine_micros_match_pin():
    report = run_micros()
    assert report["engine_sha"] == ENGINE_SHA
    assert report["micro_pass"] is True, report["findings"]
    assert report["mismatch"] == 0
