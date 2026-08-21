from src.agent.constants import WORKING_CAPITAL
from tools.day_boundary_compiler import (
    NESTED_COMMIT_STEPS,
    NESTED_TAIL_DAYS,
    ONE_DAY_STEPS,
    PRODUCTION_CONTINUATION,
    SEARCH_DAYS,
    act_with_intent,
    choose_option,
    compile_day_options,
    option_names,
)
from tools.engine_plan_teacher import EXPAND_LAND_ENGINE, apply_option


def test_production_continuation_is_index_zero():
    names = option_names()
    assert names[0] == PRODUCTION_CONTINUATION
    assert compile_day_options()[0]["name"] == PRODUCTION_CONTINUATION
    assert compile_day_options()[0]["always"] is True
    assert "engine_min_land_dump" in names
    assert "dump_only" in names
    assert "engine_min_land_dump_d8" in names
    assert "engine_min_land_dump_d8_yarn14" in names
    assert "product_dump" in names
    assert "engine_min_land_dump_d8_yarn14_product" in names
    assert "thin_herd_land3_dump" in names
    assert 6 in SEARCH_DAYS
    assert 13 in SEARCH_DAYS
    assert 20 in SEARCH_DAYS
    assert 28 in SEARCH_DAYS
    assert 5 not in SEARCH_DAYS
    assert 29 not in SEARCH_DAYS
    assert ONE_DAY_STEPS == 24
    assert NESTED_COMMIT_STEPS == (48, 72)
    assert 9 in NESTED_TAIL_DAYS
    assert 16 in NESTED_TAIL_DAYS
    assert 17 not in NESTED_TAIL_DAYS


def test_choose_option_uses_multi_day_commit_when_one_ply_ties(monkeypatch):
    names = (
        PRODUCTION_CONTINUATION,
        "dump_only",
        "product_dump",
    )

    def fake_score(_seed, _prefix, option_name, _opp, _first, max_steps=None,
                   commit_steps=None, tail_name=None):
        del max_steps
        rec = {
            "option": option_name,
            "game_margin": -10.0,
            "crash": False,
            "candidate_reward": 0.0,
            "opponent_reward": 10.0,
        }
        if commit_steps is None:
            rec["game_margin"] = 0.0 if option_name == PRODUCTION_CONTINUATION else -5.0
        elif commit_steps == ONE_DAY_STEPS and tail_name == PRODUCTION_CONTINUATION:
            rec["game_margin"] = 0.0
            rec["commit_steps"] = commit_steps
            rec["tail"] = tail_name
        elif commit_steps == 48 and option_name == "dump_only":
            rec["game_margin"] = 2.0
            rec["commit_steps"] = commit_steps
            rec["tail"] = tail_name
        else:
            rec["game_margin"] = -1.0
            rec["commit_steps"] = commit_steps
            rec["tail"] = tail_name
        return rec

    monkeypatch.setattr(
        "tools.day_boundary_compiler.score_sticky_from_prefix", fake_score,
    )
    monkeypatch.setattr("tools.day_boundary_compiler.option_names", lambda: names)
    pick, ranked, one_day, multi_day, nested_tail, lock_steps = choose_option(
        0, [], lambda: None, True, names=names, day=9,
    )
    assert pick == "dump_only"
    assert lock_steps == 48
    assert ranked[0]["option"] == PRODUCTION_CONTINUATION
    assert one_day
    assert any(row.get("commit_steps") == 48 for row in multi_day)
    assert nested_tail == []


def test_choose_option_nested_tail_after_multi_day_fails(monkeypatch):
    names = (
        PRODUCTION_CONTINUATION,
        "dump_only",
        "product_dump",
    )

    def fake_score(_seed, _prefix, option_name, _opp, _first, max_steps=None,
                   commit_steps=None, tail_name=None):
        del max_steps
        rec = {"option": option_name, "game_margin": -8.0, "crash": False}
        if commit_steps is None:
            rec["game_margin"] = 0.0 if option_name == PRODUCTION_CONTINUATION else -4.0
        elif tail_name == "product_dump" and option_name == "dump_only":
            rec["game_margin"] = 3.0
            rec["commit_steps"] = commit_steps
            rec["tail"] = tail_name
        elif commit_steps is not None:
            rec["game_margin"] = 0.0
            rec["commit_steps"] = commit_steps
            rec["tail"] = tail_name
        return rec

    monkeypatch.setattr(
        "tools.day_boundary_compiler.score_sticky_from_prefix", fake_score,
    )
    monkeypatch.setattr("tools.day_boundary_compiler.option_names", lambda: names)
    pick, _ranked, _one_day, multi_day, nested_tail, lock_steps = choose_option(
        0, [], lambda: None, True, names=names, day=9,
    )
    assert pick == "dump_only"
    assert lock_steps == ONE_DAY_STEPS
    assert multi_day
    assert any(row.get("nested_tail") == "product_dump" for row in nested_tail)


def test_choose_option_skips_nested_tail_after_day_16(monkeypatch):
    names = (PRODUCTION_CONTINUATION, "dump_only")
    calls = []

    def fake_score(_seed, _prefix, option_name, _opp, _first, max_steps=None,
                   commit_steps=None, tail_name=None):
        calls.append((option_name, commit_steps, tail_name))
        rec = {"option": option_name, "game_margin": 0.0, "crash": False}
        if commit_steps is None and option_name != PRODUCTION_CONTINUATION:
            rec["game_margin"] = -1.0
        if commit_steps is not None:
            rec["commit_steps"] = commit_steps
            rec["tail"] = tail_name
        return rec

    monkeypatch.setattr(
        "tools.day_boundary_compiler.score_sticky_from_prefix", fake_score,
    )
    pick, _ranked, _one_day, multi_day, nested_tail, _lock = choose_option(
        0, [], lambda: None, True, names=names, day=21,
    )
    assert pick == PRODUCTION_CONTINUATION
    assert multi_day
    assert nested_tail == []
    assert all(tail != "dump_only" for _n, _c, tail in calls)


def test_engine_min_land_still_injects_buy_land(monkeypatch):
    class Dummy:
        day = 6
        farm = {"unlocked_quadrants": ["NW"]}

        def money(self):
            return 1500

        def shed(self):
            return {}

    monkeypatch.setattr("src.agent.state_parser.GameState", lambda _obs: Dummy())
    action = {"farmer": ["PASS"], "hands": [], "market": [["HIRE"]]}
    out = apply_option(EXPAND_LAND_ENGINE, action, {})
    assert out["market"][0] == ["BUY_LAND"]


def test_act_with_intent_forces_seat_one_when_obs_omits_player(monkeypatch):
    seen = []

    def fake_agent(obs, _cfg):
        seen.append(obs.get("player"))
        return {"farmer": ["PASS"], "hands": [], "market": []}

    monkeypatch.setattr("src.agent.policy.agent", fake_agent)
    act_with_intent({"player": 1, "step": 10, "day": 0, "hour": 10}, {}, {}, player=1)
    assert seen == [1]


def test_act_with_intent_restores_land_reserve(monkeypatch):
    import src.agent.planner_day as pd

    seen = []

    def fake_agent(_obs, _cfg):
        seen.append(pd.LAND_CASH_RESERVE)
        return {"farmer": ["PASS"], "hands": [], "market": []}

    monkeypatch.setattr("src.agent.policy.agent", fake_agent)
    before = pd.LAND_CASH_RESERVE
    out = act_with_intent({}, {}, {"engine_land_reserve": True})
    assert out["farmer"] == ["PASS"]
    assert pd.LAND_CASH_RESERVE == before
    assert seen == [-int(WORKING_CAPITAL)]
