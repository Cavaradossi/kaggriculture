"""Contract tests for CARD-SEASON-PLAN-GENERATION-20260920 build tooling.

No engine episodes here: these check the compiler's shape, determinism and fail-closed rules, and
the three defect guards inherited with the dispatch transplant (claim-and-reserve budgets, the
husbandry chain, and deadline ordering beating a nearer idle task).
"""
import copy
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from src.agent.experiments.season_plan_generation import dispatch  # noqa: E402
from tools import season_plan_generator as generator  # noqa: E402

PLAN_FIELDS = ("plan_id", "family", "orders_by_step", "work_budget_by_day", "cash_walk", "feasible")


def test_manifest_shape_and_determinism(tmp_path):
    out = tmp_path / "manifest.json"
    subprocess.run([sys.executable, str(ROOT / "tools" / "season_plan_generator.py"),
                    "manifest", "--out", str(out)], check=True, capture_output=True)
    first = json.loads(out.read_text(encoding="utf-8"))
    subprocess.run([sys.executable, str(ROOT / "tools" / "season_plan_generator.py"),
                    "manifest", "--out", str(out)], check=True, capture_output=True)
    second = json.loads(out.read_text(encoding="utf-8"))
    assert first == second, "the same compile must produce byte-identical plans"
    assert len(first["plans"]) <= 8
    for plan in first["plans"]:
        for field in PLAN_FIELDS:
            assert field in plan, (plan.get("plan_id"), field)
        assert plan["cash_walk"]["worst_model_cash"] <= plan["cash_walk"]["final_model_cash"] \
            or plan["cash_walk"]["worst_on_day"] > 0
        for day_budget in plan["work_budget_by_day"].values():
            assert all(count >= 0 for count in day_budget.values())


def test_cash_feasibility_is_fail_closed(tmp_path):
    payload = json.loads((ROOT / "src" / "agent" / "experiments" / "results"
                          / "season_plan_generation_20260920"
                          / "candidate_plan_manifest.json").read_text(encoding="utf-8"))
    infeasible = [p for p in payload["plans"] if not p["feasible"]]
    for plan in infeasible:
        assert plan["cash_walk"]["worst_model_cash"] < 0


def test_base_prices_come_from_the_pinned_engine():
    prices = generator.product_base_prices()
    assert prices["WHEAT"] > 0 and prices["MELON"] > prices["CARROT"]


def one_need_view():
    return {"tiles": [[None, {"kind": "PLANT", "crop": "WHEAT", "planted_day": 0,
                              "watered_today": False, "yield_units": 0}, {"kind": "WEED"}],
                      [{"kind": "PASTURE", "animal": "COW", "fed_today": False,
                        "cared_today": False, "yield_units": 0, "fertilizer_available": 2},
                       "LOCKED", None],
                      [None, None, None]],
            "positions": [(0, 0), (2, 0)], "inventories": [{"WHEAT": 3}, {}],
            "shed": {"WHEAT": 40}, "seeds": {"WHEAT": 4}}


def test_reserve_then_refund_keeps_one_budget_per_task():
    view = one_need_view()
    needs = [{"verb": "WATER", "args": [], "at": (1, 0), "priority": 1},
             {"verb": "WATER", "args": [], "at": (0, 2), "priority": 1}]
    budget = {"WATER": 1}
    first = dispatch._claim(view, needs, 1, (2, 0), budget, {}, {})
    second = dispatch._claim(view, needs, 0, (0, 0), budget, {}, {})
    assert first is not None and second is None and budget["WATER"] == 0


def test_husbandry_chain_stocks_an_animal_from_the_shed():
    stocked = {"tiles": [[None] * 5 for _ in range(4)] + [[None] * 5],
               "positions": [(0, 0)], "inventories": [{}],
               "shed": {"COW": 1, "WHEAT": 4}, "seeds": {}}
    stocked["tiles"][3][3] = {"kind": "PASTURE"}
    needs = dispatch.live_needs(stocked, day=5, budget_left={"PLACE": 1, "BUILD_PASTURE": 1},
                                seeds={}, configuration={})
    assert [need["verb"] for need in needs] == ["PLACE"]
    state, budget = {}, {"PLACE": 1, "BUILD_PASTURE": 1}
    errand = dispatch.choose_action(stocked, 0, state, needs, budget, {})
    assert errand[0] in dispatch.WALKING and state[0]["kind"] == "fetching"
    stocked["positions"] = [(4, 4)]
    picked = dispatch.choose_action(stocked, 0, state, needs, budget, {})
    assert picked[0] == "PICKUP" and state[0]["verb"] == "PLACE" and budget["PLACE"] == 0


def test_a_deadline_task_beats_a_nearer_empty_tile_plant():
    view = {"tiles": [[None, {"kind": "PLANT", "crop": "WHEAT", "planted_day": 1,
                              "watered_today": False, "yield_units": 0}]],
            "positions": [(0, 0)], "inventories": [{"WHEAT": 1}], "shed": {}, "seeds": {"WHEAT": 5}}
    needs = dispatch.live_needs(view, day=2,
                                budget_left={"WATER": 1, "PLANT": 5, "FEED": 0, "CARE": 0,
                                             "HARVEST": 0, "COLLECT_FERTILIZER": 0, "PICKUP": 0},
                                seeds={"WHEAT": 5}, configuration={})
    assert needs[0]["verb"] == "WATER"


def test_dispatch_self_test_stays_green():
    assert dispatch.self_test() == 0
