"""CARD-OPP-01 prereg: next-day WHEAT net-sell, persistence control, disjoint seeds."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REGISTRY = ROOT / "src" / "agent" / "experiments" / "prereg" / "seed_registry.json"
PREREG = ROOT / "src" / "agent" / "experiments" / "prereg" / "residual_supply_forecast.json"
STRATEGY = ROOT / "src" / "agent" / "params" / "strategy.json"
E0_REGISTRY = ROOT / "src" / "agent" / "experiments" / "prereg" / "e0_seed_registry.json"
RESEARCH = ROOT / "docs" / "RESEARCH.md"


def _load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def _ranges_overlap(a, b):
    return a[0] <= b[1] and b[0] <= a[1]


def test_target_is_next_day_wheat_net_not_intent():
    prereg = _load(PREREG)
    assert prereg["target"]["product_gate0"] == "WHEAT"
    assert prereg["target"]["window"] == "1_game_day"
    assert "intent" in prereg["target"]["forbidden_targets"]
    assert prereg["forecasts"]["candidate"]["L"] == 3
    assert prereg["forecasts"]["candidate"]["model_family"].startswith("none")
    assert prereg["forecasts"]["quantiles_fit_split"] == "evaluator_train"
    assert prereg["context_locked"]["e6_consumer_stays_false"] is True
    assert prereg["context_locked"]["market_02_synthetic_types_are_not_this_hmm"] is True
    assert prereg["context_locked"]["do_not_continue_market_grid"] is True
    assert prereg["production_freeze"]["e6_consumer"] is False
    assert prereg["production_freeze"]["market_bellman_consumer"] is False
    assert "win_rate" in prereg["forbidden_metrics_for_promotion"]


def test_opp_seeds_disjoint_from_value_market_sched():
    registry = _load(REGISTRY)
    prereg = _load(PREREG)
    opp = registry["campaigns"]["RESIDUAL-SUPPLY-FORECAST-001"]
    others = []
    atlas = registry["campaigns"]["PRODUCTION-STATE-VALUE-ATLAS-001"]
    others.append((atlas["generator_development"]["lo"], atlas["holdout"]["hi"]))
    market = registry["campaigns"]["MARKET-BELLMAN-REPAIR-001"]
    others.append((market["snapshot_development"]["lo"], market["holdout"]["hi"]))
    others.append((market["engine_micros"]["lo"], market["engine_micros"]["hi"]))
    sched = registry["campaigns"]["SCHED-TASK-GRAPH-001"]
    others.append((sched["development"]["lo"], sched["unused"]["hi"]))
    eval_c = registry["campaigns"]["LOCAL-FIELD-TRANSFER-001"]
    others.append((eval_c["generator_development"]["lo"], eval_c["holdout"]["hi"]))
    opp2 = registry["campaigns"]["RESIDUAL-SUPPLY-FORECAST-002"]
    others.append((opp2["generator_development"]["lo"], opp2["holdout"]["hi"]))
    blocks = []
    for name in ("generator_development", "evaluator_train", "validation", "holdout"):
        lo, hi = opp[name]["lo"], opp[name]["hi"]
        assert (lo, hi) == (prereg["seeds"][name]["lo"], prereg["seeds"][name]["hi"])
        blocks.append((lo, hi))
    assert prereg["seeds"]["holdout"]["unread_this_card"] is True
    assert opp["holdout"]["sealed"] is True
    for i, a in enumerate(blocks):
        for b in blocks[i + 1:]:
            assert not _ranges_overlap(a, b)
        for other in others:
            assert not _ranges_overlap(a, other)
    e0 = _load(E0_REGISTRY)
    assert e0["opp_forecast_holdout"]["lo"] == 13564


def test_production_and_e6_untouched():
    data = json.loads(STRATEGY.read_text(encoding="utf-8"))
    assert data["layers"]["e6_consumer"] is False
    assert "overlay_lookup" not in STRATEGY.read_text(encoding="utf-8")
    prereg = _load(PREREG)
    assert prereg["production_freeze"]["upload"] is False


def test_holdout_is_locked_and_splits_match_common():
    from tools.opp_forecast_common import (
        HoldoutLocked, SPLITS, assert_split_readable, seeds_for_split, split_for_seed,
    )
    from tools.opp_forecast import cmd_score

    assert split_for_seed(13500) == "generator_development"
    assert split_for_seed(13516) == "evaluator_train"
    assert split_for_seed(13548) == "validation"
    assert split_for_seed(13564) == "holdout"
    assert seeds_for_split("holdout")[0] == 13564
    assert SPLITS["holdout"] == (13564, 13579)
    assert_split_readable("generator_development")
    try:
        assert_split_readable("holdout")
        raise AssertionError("holdout should be locked")
    except HoldoutLocked:
        pass
    try:
        cmd_score(type("Args", (), {
            "split": "holdout", "unlock_holdout": False, "rows": "missing.jsonl",
            "quantiles": "missing.json", "product": "WHEAT", "out": "",
        })())
        raise AssertionError("score holdout should lock")
    except HoldoutLocked:
        pass


def test_winkler_and_pinball_helpers():
    from tools.opp_forecast_common import pinball, winkler

    assert winkler(5, 0, 10, 0.2) == 10
    assert winkler(-1, 0, 10, 0.2) == 10 + 10
    assert abs(pinball(3, 1, 0.1) - 2 * 0.1) < 1e-12
    assert abs(pinball(1, 3, 0.1) - (-2) * (0.1 - 1)) < 1e-12


def test_research_opp_is_sole_plan_ready():
    text = RESEARCH.read_text(encoding="utf-8")
    opp = text.split("### CARD-OPP-01", 1)[1].split("### CARD-", 1)[0]
    market = text.split("### CARD-MARKET-02", 1)[1].split("### CARD-", 1)[0]
    sched = text.split("### CARD-SCHED-02", 1)[1].split("### CARD-", 1)[0]
    assert "`DECIDED_ACCEPT`" in opp or "`PLAN_READY`" in opp
    assert "`DECIDED_ACCEPT`" in market
    assert "`DRAFT`" in sched
    assert "synthetic" in opp.lower() or "合成" in opp
    assert "e6_consumer" in opp
