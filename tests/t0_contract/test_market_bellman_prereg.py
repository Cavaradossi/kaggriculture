"""CARD-MARKET-02 prereg: synthetic belief, WHEAT gate0, disjoint seeds, no production wire."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REGISTRY = ROOT / "src" / "agent" / "experiments" / "prereg" / "seed_registry.json"
PREREG = ROOT / "src" / "agent" / "experiments" / "prereg" / "market_bellman_repair.json"
STRATEGY = ROOT / "src" / "agent" / "params" / "strategy.json"
E0_REGISTRY = ROOT / "src" / "agent" / "experiments" / "prereg" / "e0_seed_registry.json"
RESEARCH = ROOT / "docs" / "RESEARCH.md"


def _load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def _ranges_overlap(a, b):
    return a[0] <= b[1] and b[0] <= a[1]


def test_opponent_is_synthetic_belief_not_learned_or_fixed():
    prereg = _load(PREREG)
    opp = prereg["opponent_transition"]
    assert opp["choice"] == "synthetic_belief"
    assert opp["learned_belief"] == "forbidden"
    assert opp["types"] == ["withhold", "persist", "dump"]
    assert opp["emission_wheat"] == {"withhold": 0, "persist": 1, "dump": 3}
    assert opp["belief_simplex_step"] == 0.2
    assert len(opp["transition"]) == 3
    assert abs(sum(opp["transition"][0]) - 1.0) < 1e-12
    assert prereg["product_boundary"]["gate0_enumerate"] == ["WHEAT"]
    assert prereg["product_boundary"]["multi_product_coupling"] == "gated_after_wheat_pass"
    assert prereg["operators"]["must_not_share_expected_continuation"] is True
    assert prereg["operators"]["cvar"]["alpha"] == 0.4
    assert "win_rate" in prereg["forbidden_metrics_for_promotion"]
    assert prereg["budget"]["full_horizon"] == 12
    assert prereg["budget"]["max_hours"] == 48


def test_market_seeds_are_registered_and_disjoint_from_value_atlas():
    registry = _load(REGISTRY)
    prereg = _load(PREREG)
    forbidden = [tuple(block) for block in registry["forbidden_prior_ranges"]]
    blocks = []
    for name in ("engine_micros", "snapshot_development", "unused_confirm", "holdout"):
        lo, hi = prereg["seeds"][name]["lo"], prereg["seeds"][name]["hi"]
        blocks.append((lo, hi))
    assert prereg["seeds"]["holdout"]["unread_this_card"] is True
    for i, a in enumerate(blocks):
        assert any(lo <= a[0] and a[1] <= hi for lo, hi in forbidden)
        for b in blocks[i + 1:]:
            assert not _ranges_overlap(a, b)
    e0 = _load(E0_REGISTRY)
    assert e0["market_bellman_reserved"] == {"lo": 13200, "hi": 13223}
    assert e0["market_bellman_micros"]["lo"] == 13400
    assert e0["sched_task_graph_reserved"] == {"lo": 13300, "hi": 13315}


def test_production_strategy_untouched_by_market_prereg():
    data = json.loads(STRATEGY.read_text(encoding="utf-8"))
    assert "overlay_lookup" not in STRATEGY.read_text(encoding="utf-8")
    assert data["layers"]["staged_cap2"] is True
    assert data["routing_mode"] == "hungarian"
    prereg = _load(PREREG)
    assert prereg["production_freeze"]["upload"] is False
    assert prereg["production_freeze"]["strategy_json"] == "unchanged"


def test_research_has_exactly_one_plan_ready_and_sched_stays_draft():
    text = RESEARCH.read_text(encoding="utf-8")
    assert "### CARD-MARKET-02" in text
    assert "### CARD-SCHED-02" in text
    market = text.split("### CARD-MARKET-02", 1)[1].split("### CARD-", 1)[0]
    sched = text.split("### CARD-SCHED-02", 1)[1].split("### CARD-", 1)[0]
    assert "`DECIDED_ACCEPT`" in market or "`PLAN_READY`" in market
    assert "`DRAFT`" in sched
    assert text.count("**状态**：`PLAN_READY`") == 1
    assert "合成信念" in market
    assert "task_cost" in sched
