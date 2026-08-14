import json
import os

import src.agent.planner_day as planner
from src.agent.strategy import (L_E6_CONSUMER, L_SPATIAL_CLUSTER,
                                L_TERMINAL_CREW, is_enabled, routing_mode)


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
    assert report["decision"]["production_enabled"] is is_enabled(L_E6_CONSUMER) is False


def test_routing_production_default_promoted_to_hungarian():
    """The unified strategy config ships Hungarian after the promotion gate.

    The original A/B records (routing_constraints_ab.json, routing_live_ab.json)
    concluded "legacy" on an *older* codebase and are preserved verbatim as
    historical evidence -- they are intentionally NOT mutated. The promotion
    decision and its evidence live in routing_hungarian_promotion.json.
    """
    promotion = _result("routing_hungarian_promotion.json")
    assert routing_mode() == "hungarian"
    assert promotion["decision"]["treatment_promoted"] is True
    assert promotion["decision"]["production_default"] == "hungarian"
    assert promotion["decision"]["production_default"] == routing_mode()


def test_e7_market_response_killed_without_touching_production():
    report = _result("e7_market_response.json")
    assert report["decision"] == "kill_no_distill"
    assert report["distilled"] is None
    assert report["holdout_read"] is False
    assert report["production_defaults_unchanged"] is True
    assert is_enabled(L_E6_CONSUMER) is False


def test_e8_shared_quote_killed_without_touching_production():
    report = _result("e8_shared_quote.json")
    assert report["decision"] == "kill_no_distill"
    assert report["distilled"] is None
    assert report["holdout_read"] is False
    assert report["validation_read"] is False
    assert report["production_defaults_unchanged"] is True
    assert is_enabled(L_E6_CONSUMER) is False
    assert is_enabled(L_SPATIAL_CLUSTER) is False
    train = _result("e8_shared_quote_train.json")
    assert train["decision"] == "kill_no_distill"
    assert train["split"] == "train"


def test_e9_prod_mix_killed_after_validation_without_touching_production():
    report = _result("e9_prod_mix.json")
    assert report["decision"] == "kill_no_distill"
    assert report["distilled"] is None
    assert report["holdout_read"] is False
    assert report["validation_read"] is True
    assert report["production_defaults_unchanged"] is True
    with open(os.path.join(ROOT, "src", "agent", "params", "strategy.json"),
              encoding="utf-8") as handle:
        staged = json.load(handle)
    assert staged["params"]["staged_cap2"]["strawberry_full_cap"] == 34
    assert staged["params"]["staged_cap2"]["yarn_branch_animals"] == 18
    val = _result("e9_prod_mix_val.json")
    assert val["split"] == "validation"
    assert val["decision"] == "kill_no_distill"


def test_spatial_cluster_experiment_defaults_off():
    assert is_enabled(L_SPATIAL_CLUSTER) is False
    assert is_enabled(L_TERMINAL_CREW) is False
    report = _result("p1_spatial_terminal.json")
    assert report["production"] == {
        "spatial_cluster": False, "terminal_crew": False,
    }
    assert report["spatial_cluster"]["decision"] == "rejected"
    assert report["terminal_crew"]["promotion_decision"] == "rejected-inconclusive"


def test_routing_historical_ab_records_are_preserved():
    """The superseded legacy A/B evidence must remain intact (never falsified)."""
    constrained = _result("routing_constraints_ab.json")
    hungarian = _result("routing_live_ab.json")
    assert constrained["decision"]["selected_within_ab"] == "legacy"
    assert hungarian["decision"]["treatment_promoted"] is False
