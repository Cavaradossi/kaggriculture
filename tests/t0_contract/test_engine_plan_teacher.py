from tools.engine_plan_teacher import (
    EXPAND_LAND_ENGINE,
    FERT_WITHHOLD,
    PRODUCT_DUMP_PREF,
    PRODUCTION_CONTINUATION,
    apply_option,
    compile_plan_options,
)
from tools.explain_basin_edges import build_explain


def test_production_continuation_is_catalog_index_zero():
    names = [item["name"] for item in compile_plan_options()]
    assert names[0] == PRODUCTION_CONTINUATION
    assert names[0] == compile_plan_options()[0]["name"]
    assert PRODUCTION_CONTINUATION in names
    assert EXPAND_LAND_ENGINE in names


def test_explain_marks_clone_forbidden_and_allows_land_price():
    report = build_explain()
    by_id = {edge["id"]: edge for edge in report["edges"]}
    assert by_id["engine_first_land_price"]["status"] == "engine_derived"
    assert by_id["concentrated_sell_day_10_vs_13"]["status"] == "empirical_hypothesis"
    assert by_id["hands_zero_and_hire_counts"]["status"] == "metric_defect"
    assert "clone_tetsuya_actions" in report["synthesize_forbidden"]
    assert "engine_first_land_price" in report["synthesize_allowed_edge_ids"]
    assert by_id["concentrated_sell_day_10_vs_13"]["synthesize"] == "forbid_as_label"


def test_expand_land_injects_when_engine_cash_met(monkeypatch):
    class Dummy:
        day = 6
        farm = {"unlocked_quadrants": ["NW"]}

        def money(self):
            return 1500

        def shed(self):
            return {}

    monkeypatch.setattr(
        "src.agent.state_parser.GameState", lambda _obs: Dummy(),
    )
    action = {"farmer": ["PASS"], "hands": [], "market": [["HIRE"]]}
    out = apply_option(EXPAND_LAND_ENGINE, action, {})
    assert out["market"][0] == ["BUY_LAND"]


def test_withhold_strips_fertilizer_sell(monkeypatch):
    class Dummy:
        day = 10
        farm = {"unlocked_quadrants": ["NW", "NE"]}

        def money(self):
            return 2000

        def shed(self):
            return {"FERTILIZER": 40}

    monkeypatch.setattr(
        "src.agent.state_parser.GameState", lambda _obs: Dummy(),
    )
    action = {
        "farmer": ["PASS"],
        "hands": [],
        "market": [["SELL", "FERTILIZER", 40], ["SELL", "WHEAT", 5]],
    }
    out = apply_option(FERT_WITHHOLD, action, {})
    assert out["market"] == [["SELL", "WHEAT", 5]]
    raw = apply_option(PRODUCTION_CONTINUATION, action, {})
    assert raw is action


def test_product_dump_prepends_shed_sells(monkeypatch):
    class Dummy:
        day = 12
        farm = {"unlocked_quadrants": ["NW", "NE"]}

        def money(self):
            return 2000

        def shed(self):
            return {"WHEAT": 20, "WOOL": 8}

    monkeypatch.setattr(
        "src.agent.state_parser.GameState", lambda _obs: Dummy(),
    )
    action = {"farmer": ["PASS"], "hands": [], "market": [["HIRE"]]}
    out = apply_option(PRODUCT_DUMP_PREF, action, {})
    assert out["market"][0] == ["SELL", "WHEAT", 20]
    assert out["market"][1] == ["SELL", "WOOL", 8]
    assert out["market"][2] == ["HIRE"]
