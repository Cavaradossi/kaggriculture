"""CHAMP-P2B joint day-option teacher: coupled axes + margin objective."""
from pathlib import Path

from tools.joint_day_teacher import (
    AXES, choose, clamp_for_live_farm, empty_option, joint_catalog, rollout,
)
from tools.micro_teacher import hire_cost
from kaggle_environments.envs.kaggriculture import kaggriculture as kg


def _base(**overrides):
    state = {
        "day": 8,
        "cash": 4000,
        "paid_land": 0,
        "crew": 2,
        "hires_today": 0,
        "cows": 2,
        "sheep": 0,
        "wheat": 6,
        "strawberry": 2,
        "melon": 0,
        "shed": {"WHEAT": 8, "MELON": 10, "STRAWBERRY": 4},
        "opp_cash": 3500,
        "opp_near_sell": 0,
        "prices": {"MELON": 250, "STRAWBERRY": 120, "WHEAT": 25, "MILK": 160, "WOOL": 200},
    }
    state.update(overrides)
    return state


def test_every_option_has_all_joint_axes():
    for opt in joint_catalog():
        for axis in AXES:
            assert axis in opt, axis
        assert opt["sell"] in ("hold", "harvest_sell", "dump")


def test_hire_cost_still_matches_engine():
    assert hire_cost(0) == kg._hire_cost(0, kg.FARM_HAND_COST_MULT)
    assert hire_cost(3) == kg._hire_cost(3, kg.FARM_HAND_COST_MULT)


def test_land_without_crew_is_dominated_by_joint_crew_plant():
    state = _base(crew=0, wheat=0, strawberry=0, melon=0, cows=0, cash=5000)
    land_only = empty_option(land=1, hire=0, wheat=10, strawberry=6, sell="harvest_sell")
    joint = empty_option(land=0, hire=3, wheat=6, strawberry=2, sell="harvest_sell")
    a = rollout(state, land_only)
    b = rollout(state, joint)
    assert b["margin"] > a["margin"]
    assert a["wheat"] < b["wheat"] or a["paid_land"] > b["paid_land"]


def test_choose_uses_margin_not_own_cash_under_glut():
    state = _base(opp_near_sell=12, opp_cash=8000, shed={"MELON": 40, "WHEAT": 2})
    dump = empty_option(sell="dump")
    hold = empty_option(sell="hold", hire=1, wheat=4)
    dumped = rollout(state, dump)
    held = rollout(state, hold)
    assert dumped["cash"] >= held["cash"]
    picked = choose(state, catalog=[dump, hold])
    assert picked["winner"]["sell"] == "hold"
    assert held["margin"] >= dumped["margin"]


def test_board_catalog_covers_full_nw_and_paid_land():
    opts = joint_catalog()
    assert max(int(o["wheat"]) for o in opts) >= 25
    assert max(int(o["hire"]) for o in opts) >= 8
    assert any(int(o["land"]) == 1 and int(o["hire"]) >= 6 and int(o["wheat"]) >= 18 for o in opts)
    for o in opts:
        if int(o["strawberry"]) >= 8:
            assert int(o["wheat"]) >= 12, o
        if int(o["strawberry"]) >= 16:
            assert int(o["wheat"]) >= 20 and int(o["hire"]) >= 8, o
    assert any(int(o["strawberry"]) >= 16 and int(o["land"]) == 1 and int(o["hire"]) >= 8 for o in opts)


def test_clamp_blocks_second_land_until_nw_wheat_fill():
    raw = empty_option(land=1, hire=8, wheat=25, strawberry=20)
    blocked = clamp_for_live_farm(
        {"cash": 6000, "wheat": 8, "crew": 6, "cows": 0, "paid_land": 1, "shed": {"WHEAT": 4}},
        raw,
    )
    assert blocked["land"] == 0
    allowed = clamp_for_live_farm(
        {"cash": 6000, "wheat": 20, "crew": 6, "cows": 0, "paid_land": 1, "shed": {"WHEAT": 8}},
        raw,
    )
    assert allowed["land"] == 1
    capped = clamp_for_live_farm(
        {"cash": 8000, "wheat": 20, "crew": 8, "cows": 0, "paid_land": 2, "shed": {"WHEAT": 8}},
        raw,
    )
    assert capped["land"] == 0


def test_walk_carrying_berry_still_waters_first():
    from tools.joint_day_teacher_agent import _walk_action
    pos = (2, 2)
    tasks = {
        "water": [(0, 0)],
        "feed": [],
        "harvest": [(3, 3)],
        "weeds": [],
        "empty": [],
        "settle": [],
        "fert": [],
    }
    act, tgt = _walk_action(pos, {"STRAWBERRY": 2}, tasks, {}, set(), tile=None)
    assert tgt == (0, 0), (act, tgt)


def test_walk_carrying_berry_goes_to_shed_when_field_is_watered():
    from tools.joint_day_teacher_agent import _walk_action
    pos = (2, 2)
    tasks = {
        "water": [],
        "feed": [],
        "harvest": [],
        "weeds": [],
        "empty": [],
        "settle": [],
        "fert": [],
    }
    act, tgt = _walk_action(pos, {"STRAWBERRY": 2}, tasks, {}, set(), tile=None)
    assert act in (["EAST"], ["SOUTH"]), act


def test_walk_prefers_water_over_fertilizer_chase():
    from tools.joint_day_teacher_agent import _walk_action
    pos = (2, 2)
    tasks = {
        "water": [(0, 0)],
        "feed": [],
        "harvest": [],
        "weeds": [],
        "empty": [],
        "settle": [(4, 4)],
        "fert": [(1, 1)],
    }
    act, tgt = _walk_action(pos, {"FERTILIZER": 2}, tasks, {"FERTILIZER": 10}, set(), tile=None)
    assert tgt == (0, 0), (act, tgt)
    assert act != ["PASS"]


def test_clamp_sells_berries_once_the_patch_exists():
    opt = clamp_for_live_farm(
        {"cash": 4000, "wheat": 16, "crew": 6, "cows": 0, "strawberry": 8,
         "paid_land": 0, "shed": {"WHEAT": 8}, "opp_near_sell": 0},
        empty_option(hire=6, wheat=16, strawberry=8, sell="hold"),
    )
    assert opt["sell"] == "harvest_sell"


def test_rollout_buys_at_most_one_land_in_three_days():
    state = _base(paid_land=0, cash=8000, wheat=20, strawberry=0, melon=0, cows=0, crew=4)
    report = rollout(state, empty_option(land=1, hire=6, wheat=20, sell="hold"), days=3)
    assert report["paid_land"] == 1


def test_choose_picks_board_scale_when_grain_and_cash_exist():
    state = _base(day=10, cash=8000, wheat=12, strawberry=0, melon=0, crew=4, cows=0, paid_land=0,
                  shed={"WHEAT": 10})
    picked = choose(state)
    win = picked["winner"]
    assert int(win["wheat"]) >= 16 or int(win["land"]) == 1, win


def test_teacher_does_not_import_production_or_l0():
    src = Path("tools/joint_day_teacher.py").read_text(encoding="utf-8")
    agent = Path("tools/joint_day_teacher_agent.py").read_text(encoding="utf-8")
    blob = src + agent
    assert "planner_day" not in blob
    assert "src.agent.policy" not in blob
    assert "l0_starter" not in blob
    assert "staged_cap2" not in blob
