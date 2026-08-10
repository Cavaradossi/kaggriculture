import json
import os

import src.agent.planner_day as planner
import src.agent.scheduler_turn as scheduler


ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RESULTS = os.path.join(ROOT, "src", "agent", "experiments", "results")


def _result(name):
    with open(os.path.join(RESULTS, name), encoding="utf-8") as handle:
        return json.load(handle)


def test_e4_result_closes_the_unified_animal_timeline_without_claiming_live_reward():
    report = _result("e4_l2b.json")
    assert report["status"] == "closed-unified-timeline-screening"
    assert report["winner"]["params"]["animals"] == {"COW": 1, "SHEEP": 4}
    assert "not a prediction of live reward" in report["interpretation"]


def test_e5_result_matches_production_land_cap():
    report = _result("e5_land.json")
    assert report["decision"]["status"] == "closed-reactive-paired-ab"
    assert report["decision"]["selected_cap"] == planner.ANIMAL_MAX_EXTRA_LAND == 1


def test_e6_result_matches_disabled_production_consumer():
    report = _result("e6_consumer_ab.json")
    assert report["decision"]["selected"] == "off"
    assert report["decision"]["production_enabled"] is planner.E6_ENABLED is False


def test_routing_results_retain_legacy_production_default():
    constrained = _result("routing_constraints_ab.json")
    hungarian = _result("routing_live_ab.json")
    assert constrained["decision"]["selected_within_ab"] == "legacy"
    assert constrained["decision"]["production_default"] == scheduler.ROUTING_MODE
    assert hungarian["decision"]["treatment_promoted"] is False
    assert hungarian["decision"]["production_default"] == scheduler.ROUTING_MODE == "legacy"
