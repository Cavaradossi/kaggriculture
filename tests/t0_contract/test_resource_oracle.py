"""Mechanism-equivalence + determinism tests for the offline resource oracle.

These satisfy RESEARCH 1.1 P2 prerequisite #1: before any production wiring,
the day-level resource DP must (a) be deterministic and (b) compile a day-indexed
schedule whose transitions preserve every engine invariant
(cash >= 0, 0 <= paid_land <= 3, shed_used <= 100) when replayed through the
FOUNDATION_PASS transition engine in tools/day_option_compiler.py. The oracle is
an OFFLINE tool; these tests never touch the online agent.
"""
import json

import pytest

from tools import resource_oracle as ro
from tools.day_option_compiler import (
    SHED_CAPACITY,
    apply_option,
    compile_options,
)


def _option(report, name):
    return next(item for item in report["options"] if item["name"] == name)


def test_policy_is_deterministic_and_feasible():
    p1 = ro.build_policy()
    p2 = ro.build_policy()
    assert json.dumps(p1, sort_keys=True) == json.dumps(p2, sort_keys=True)
    assert p1["status"] == "FOUNDATION_PASS"
    assert p1["value"]["feasible"] is True
    assert p1["value"]["terminal_balance"] > 0
    # The selected posture must respect engine bounds.
    assert 0 <= p1["posture"]["buy_land"] <= ro.MAX_PAID_LAND
    assert p1["posture"]["hands"] >= 0


def test_schedule_actions_stay_within_foundation_day_windows():
    policy = ro.build_policy()
    for entry in policy["schedule"]:
        day = entry["day"]
        action = entry["action"]
        if action == "expand_land":
            assert ro.EXPAND_WINDOW[0] <= day <= ro.EXPAND_WINDOW[1]
        elif action == "production_push":
            assert day <= ro.PRODUCE_DAYS[1]
        elif action == "liquidate":
            assert day >= ro.LIQUIDATE_DAYS[0]


def test_schedule_replayed_through_foundation_preserves_invariants():
    """Walk the oracle's day-indexed schedule through the FOUNDATION_PASS engine
    and assert no engine invariant is ever violated."""
    policy = ro.build_policy()
    buy_land = policy["posture"]["buy_land"]
    snap = {
        "day": 0,
        "cash": 20000.0,  # working capital to realize all planned expansions
        "paid_land": 0,
        "crew": 4,
        "herd": 0,
        "crop_units": {},
        "mature_reachable_24": {"MELON": 5},
        "shed_used": 0,
        "forecast_sell_24": {},
    }
    expansions = 0
    for entry in policy["schedule"]:
        day = entry["day"]
        action = entry["action"]
        if action == "maintain":
            continue
        snap = dict(snap, day=day)
        report = compile_options(snap)
        if action == "expand_land" and expansions < buy_land:
            opt = _option(report, "expand_land")
            if not opt["feasible"]:
                continue
            snap = apply_option(snap, opt)
            expansions += 1
        elif action == "production_push":
            opt = _option(report, "production_push")
            if not opt["feasible"]:
                continue
            snap = apply_option(snap, opt)
        elif action == "liquidate":
            opt = _option(report, "liquidate")
            if not opt["feasible"]:
                continue
            snap = apply_option(snap, opt)
        # Engine invariants must hold after every transition.
        assert snap["cash"] >= 0, "cash went negative on day %d" % day
        assert 0 <= snap["paid_land"] <= ro.MAX_PAID_LAND, \
            "paid_land out of bounds on day %d" % day
        assert snap["shed_used"] <= SHED_CAPACITY, \
            "shed overflow on day %d" % day
    assert expansions == buy_land, "not all planned expansions were realized"


def test_enumerate_and_select_is_reproducible():
    a = ro.enumerate_postures()
    b = ro.enumerate_postures()
    assert len(a) == len(b) > 0
    pa, ea = ro.select_best(a)
    pb, eb = ro.select_best(b)
    assert pa.buy_land == pb.buy_land
    assert pa.crops == pb.crops
    assert pa.hands == pb.hands
    assert ea["terminal_balance"] == eb["terminal_balance"]
