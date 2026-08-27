from src.agent.constants import WORKING_CAPITAL
from tools.day_boundary_compiler import (
    ONE_DAY_STEPS,
    PRODUCTION_CONTINUATION,
    SEARCH_DAYS,
    act_with_intent,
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
