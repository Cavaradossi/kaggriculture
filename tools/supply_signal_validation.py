#!/usr/bin/env python3
"""Q56 Phase 1: deterministic micro-scenario validation of the corrected signals.

Validates, on synthetic inputs, that:
  (1) the pure 4-state classifier `_classify_opponent_supply_state` labels dump / withhold /
      price_falling / glut correctly under each designed condition and combo;
  (2) the BUG1 fix: `_record_daily_prices` samples ONE price point per game-day
      (not per turn) and resets across episodes, so `_daily_price_change_fraction` is real;
  (3) the BUG2 fix: `OpponentTracker.recent_net_sell` returns a RECENT window
      (not the season-cumulative `_acc`), both via direct injection and via a
      real `update()` day-bucket flush.

FOUNDATION_PASS (exit 0) is required before Q56 Phase 2 (offline distillation).
Run: ./.venv/bin/python tools/supply_signal_validation.py
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src.agent.planner_day import (_classify_opponent_supply_state, _record_daily_prices,
                                   _daily_price_change_fraction)
from src.agent.opponent_tracker import OpponentTracker

OPP_DUMP_THRESHOLD = 6.0
PRICE_FALL_FRAC = 0.05
INV_GLUT_FRAC = 1.5
I0 = 10000.0
CROP = "WHEAT"


def _classify(rns, slope, inv_ratio):
    return _classify_opponent_supply_state(rns, slope, inv_ratio, OPP_DUMP_THRESHOLD,
                               PRICE_FALL_FRAC, INV_GLUT_FRAC)


def test_classifier_scenarios():
    """dump / withhold / price_falling / glut under each designed condition."""
    cases = [
        # name, rns, slope, inv_ratio, expected
        ("DUMP",                 20.0, -0.10, 1.0,
         {"dump": True,  "withhold": False, "price_falling": True,  "glut": False}),
        ("WITHHOLD",            -5.0,  0.02, 1.0,
         {"dump": False, "withhold": True,  "price_falling": False, "glut": False}),
        ("PRICE_FALL_ONLY",       2.0, -0.10, 1.0,
         {"dump": False, "withhold": False, "price_falling": True,  "glut": False}),
        ("GLUT_ONLY",            0.0,  0.00, 2.0,
         {"dump": False, "withhold": True,  "price_falling": False, "glut": True}),
        ("BASELINE",             3.0,  0.00, 1.0,
         {"dump": False, "withhold": False, "price_falling": False, "glut": False}),
        ("DUMP_GLUT",           15.0, -0.20, 2.0,
         {"dump": True,  "withhold": False, "price_falling": True,  "glut": True}),
        ("WITHHOLD_PRICE_FALL", -3.0, -0.10, 1.0,
         {"dump": False, "withhold": True,  "price_falling": True,  "glut": False}),
    ]
    fails = []
    for name, rns, slope, invr, exp in cases:
        got = _classify(rns, slope, invr)
        if got != exp:
            fails.append((name, exp, got))
    return ("classifier_scenarios", not fails,
            {"n": len(cases), "fails": fails})


def test_price_history_day_sampled():
    """One price sample per game-day; slope real; episode reset clears."""
    import src.agent.planner_day as pd
    pd._DAILY_PRICE_HISTORY = {}
    pd._LAST_PRICE_SAMPLE_DAY = None
    # 3 game-days, 24 turns each (TURNS_PER_DAY); day constant within a day.
    for d in range(3):
        price = 100.0 - 10.0 * d
        for _ in range(24):
            _record_daily_prices([CROP], {CROP: price}, d)
    hist = pd._DAILY_PRICE_HISTORY[CROP]
    if len(hist) != 3:
        return ("price_history_day_sampled", False,
                {"expected_points": 3, "got": len(hist), "hist": hist})
    if hist != [(0, 100.0), (1, 90.0), (2, 80.0)]:
        return ("price_history_day_sampled", False, {"hist": hist})
    slope = _daily_price_change_fraction([CROP], 2)[CROP]
    if abs(slope - (-0.20)) > 1e-9:
        return ("price_history_day_sampled", False, {"slope": slope})
    # episode reset: day rolls back to 0 -> history cleared to one fresh point
    _record_daily_prices([CROP], {CROP: 100.0}, 0)
    if len(pd._DAILY_PRICE_HISTORY[CROP]) != 1 or pd._DAILY_PRICE_HISTORY[CROP][0] != (0, 100.0):
        return ("price_history_day_sampled", False,
                {"after_reset": pd._DAILY_PRICE_HISTORY[CROP]})
    return ("price_history_day_sampled", True, {"points": 3, "slope": slope})


def test_recent_net_sell_windowing():
    """Direct injection: window drops old days; current day is `_day_net`."""
    t = OpponentTracker()
    t._recent = {CROP: [(0, 100.0), (1, 0.0), (2, 0.0)]}
    t._day_net = {CROP: 0.0}  # current (in-progress) day net sell = 0
    r1 = t.recent_net_sell(CROP, 1)   # only current day -> 0
    r4 = t.recent_net_sell(CROP, 4)   # day0+day1+day2 + current -> 100
    ok = (abs(r1) < 1e-9) and (abs(r4 - 100.0) < 1e-9)
    return ("recent_net_sell_windowing", ok, {"w1": r1, "w4": r4})


def test_recent_net_sell_update_integration():
    """Real update(): day-bucket flush makes recent != cumulative _acc.

    Asserts the windowing FORMULA through the real update() path without
    assuming an exact opp_net magnitude (town_consume etc. are env-derived).
    """
    t = OpponentTracker()
    t._prev_inv = {CROP: I0}
    t._pending = ({}, set(), 0)  # own_net empty, no shops -> town_consume 0
    # day 0: opponent sells (market inventory rises)
    t.update({}, {"inventory": {CROP: I0 + 10}}, None, None, step=0)
    N0 = t._day_net[CROP]            # recorded day-0 net sell (current before flush)
    # day 1: market inventory returns to the post-day-0 level -> opp net ~0
    post_inv = t._prev_inv[CROP]
    t.update({}, {"inventory": {CROP: post_inv}}, None, None, step=24)
    N1 = t._day_net[CROP]            # recorded day-1 net sell (current day)
    recent_w1 = t.recent_net_sell(CROP, 1)
    recent_w2 = t.recent_net_sell(CROP, 2)
    acc = t._acc[CROP]["sell"]       # cumulative (must equal N0+N1)
    ok = (N0 > 0
          and abs(recent_w1 - N1) < 1e-9          # window=1 = current day only
          and abs(recent_w2 - (N0 + N1)) < 1e-9    # window=2 = day0 + current
          and abs(acc - (N0 + N1)) < 1e-9)         # cumulative == N0+N1
    return ("recent_net_sell_update_integration", ok,
            {"N0": N0, "N1": N1, "recent_w1": recent_w1,
             "recent_w2": recent_w2, "cumulative_acc": acc})


def main():
    tests = [test_classifier_scenarios, test_price_history_day_sampled,
             test_recent_net_sell_windowing, test_recent_net_sell_update_integration]
    results = []
    for fn in tests:
        name, ok, detail = fn()
        results.append((name, ok, detail))
        tag = "PASS" if ok else "FAIL"
        print("[%s] %s  %s" % (tag, name, detail if not ok else ""))
    passed = sum(1 for _, ok, _ in results if ok)
    total = len(results)
    print("=== Q56 Phase1 signal validation: %d/%d PASS ===" % (passed, total))
    if passed == total:
        print("FOUNDATION_PASS")
        return 0
    print("FOUNDATION_FAIL")
    return 1


if __name__ == "__main__":
    sys.exit(main())
