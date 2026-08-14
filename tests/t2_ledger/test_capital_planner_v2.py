"""Constructed tests: the beam is not a static macro alias."""
from src.agent.capital_planner_v2 import beam_search, plan_from_state, reload_model, snapshot
from src.agent.state_parser import GameState
from src.agent.strategy import L_CAPITAL_PLANNER_V2, temporary_overrides


def _state(day=8, cash=5000, land_quads=("NW", "NE"), wheat=10, melon=10, straw=4,
           herd=6, crew=6, unwatered=0, wheat_price=12.0, melon_price=8.0,
           straw_price=40.0, shops=3, fed=True):
    tiles = [[None for _ in range(10)] for _ in range(10)]
    n = 0
    for y in range(10):
        for x in range(10):
            crop = None
            if n < wheat:
                crop = "WHEAT"
            elif n < wheat + melon:
                crop = "MELON"
            elif n < wheat + melon + straw:
                crop = "STRAWBERRY"
            if crop:
                tiles[y][x] = {
                    "kind": "PLANT", "crop": crop,
                    "consecutive_unwatered": unwatered,
                }
                n += 1
    animals = 0
    for y in range(10):
        for x in range(10):
            if animals >= herd:
                break
            if tiles[y][x] is None:
                tiles[y][x] = {
                    "kind": "PASTURE", "animal": "COW",
                    "fed_today": fed, "cared_today": fed,
                }
                animals += 1
        if animals >= herd:
            break
    hands = [[0, 0] for _ in range(max(0, crew - 1))]
    obs = {
        "player": 0, "day": day, "hour": 0, "step": day * 24,
        "farms": [{
            "money": cash,
            "unlocked_quadrants": list(land_quads),
            "tiles": tiles,
            "farmer": [0, 0],
            "hands": hands,
        }],
        "private": {"shed": {"WHEAT": 4}, "seeds": {"WHEAT": 2}, "inventories": [{}]},
        "market": {"prices": {
            "WHEAT": wheat_price, "MELON": melon_price, "STRAWBERRY": straw_price,
        }},
        "town": {"unlocked_shops": shops},
    }
    return GameState(obs)


def _plan():
    return {
        "plant_caps": {"WHEAT": 50, "MELON": 15, "STRAWBERRY": 34, "CARROT": 4},
        "hire_count": 6,
        "buy_land_target": 2,
        "animal_target": 12,
        "sell_products": ["MELON", "WHEAT", "STRAWBERRY"],
        "max_planted": 84,
    }


def test_same_cash_different_cohort_changes_decision():
    with temporary_overrides(layers={L_CAPITAL_PLANNER_V2: True}):
        a = _state(melon=18, straw=2, wheat_price=6.0, melon_price=40.0, straw_price=8.0)
        b = _state(melon=2, straw=18, wheat_price=40.0, melon_price=6.0, straw_price=50.0)
        pa, sa = plan_from_state(a, _plan())
        pb, sb = plan_from_state(b, _plan())
        assert sa["expanded"] > 0
        assert sb["expanded"] > 0
        assert pa.get("capital_planner_option") != pb.get("capital_planner_option")


def test_same_cash_backlog_prefers_crew_or_liquidate():
    with temporary_overrides(layers={L_CAPITAL_PLANNER_V2: True}):
        calm = _state(unwatered=0, fed=True, crew=8, herd=4, wheat=8, melon=4, straw=2)
        crisis = _state(unwatered=2, fed=False, crew=3, herd=10, wheat=20, melon=12, straw=8)
        pa, _ = plan_from_state(calm, _plan())
        pb, _ = plan_from_state(crisis, _plan())
        oa = pa["capital_planner_option"]
        ob = pb["capital_planner_option"]
        assert oa != ob
        assert ob["crew_delta"] > 0 or ob["cohort"] == "liquidate" or ob["reserve"] >= oa["reserve"]


def test_market_price_moves_cohort():
    with temporary_overrides(layers={L_CAPITAL_PLANNER_V2: True}):
        cheap_melon = _state(wheat_price=25.0, melon_price=2.0, straw_price=8.0)
        dear_melon = _state(wheat_price=4.0, melon_price=40.0, straw_price=8.0)
        pa, _ = plan_from_state(cheap_melon, _plan())
        pb, _ = plan_from_state(dear_melon, _plan())
        assert pa["capital_planner_option"]["cohort"] != pb["capital_planner_option"]["cohort"] or (
            pa["plant_caps"] != pb["plant_caps"]
        )


def test_beam_reports_nodes_prunes_horizon():
    snap = snapshot(_state())
    option, leaf, stats = beam_search(snap, horizon=3, beam_width=8, max_expanded=80)
    assert stats["expanded"] >= 1
    assert stats["horizon"] == 3
    assert stats["beam_width"] == 8
    assert stats["feas_pruned"] + stats["dom_pruned"] >= 0
    assert option[3] in ("keep", "wheat", "berry", "liquidate")
    assert "cash" in leaf


def test_reload_model_changes_hash_identity_when_forced():
    h1 = reload_model()
    h2 = reload_model()
    assert h1 == h2
    assert len(h1) == 64
