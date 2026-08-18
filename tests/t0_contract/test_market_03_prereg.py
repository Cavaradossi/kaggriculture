"""CARD-MARKET-03 prereg: PRODUCTION_CANDIDATE, three controls, scoped conservation."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PREREG = ROOT / "src" / "agent" / "experiments" / "prereg" / "interval_belief_consumer.json"
REGISTRY = ROOT / "src" / "agent" / "experiments" / "prereg" / "seed_registry.json"
E0 = ROOT / "src" / "agent" / "experiments" / "prereg" / "e0_seed_registry.json"
STRATEGY = ROOT / "src" / "agent" / "params" / "strategy.json"
RESEARCH = ROOT / "docs" / "RESEARCH.md"


def _load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def _ranges_overlap(a, b):
    return a[0] <= b[1] and b[0] <= a[1]


def test_market03_is_production_candidate():
    prereg = _load(PREREG)
    assert prereg["card"] == "CARD-MARKET-03"
    assert prereg["class"] == "PRODUCTION_CANDIDATE"
    assert prereg["submission_capable"] is True
    assert prereg["candidate"]["default"] is False
    assert prereg["candidate"]["does_not_reuse"] == "e6_consumer"
    assert prereg["conservation"]["products_that_can_veto"] == ["WHEAT", "MELON"]
    assert prereg["gates"]["closed_loop"]["opponents_required"] == [
        "production", "incumbent", "p3",
    ]
    assert prereg["on_full_pass"]["upload"] is True
    assert prereg["on_full_pass"]["no_market_04"] is True
    assert "13800" in json.dumps(prereg["seeds"])
    assert prereg["production_freeze_until_pass"]["e6_consumer"] is False


def test_market03_seeds_disjoint_from_prior_holdouts():
    camp = _load(REGISTRY)["campaigns"]["INTERVAL-BELIEF-CONSUMER-001"]
    block = (camp["forecast_generator_development"]["lo"], camp["closed_loop_holdout"]["hi"])
    others = [
        (13000, 13159), (13200, 13223), (13300, 13315), (13400, 13407),
        (13500, 13579), (13600, 13639), (13700, 13779),
    ]
    for other in others:
        assert not _ranges_overlap(block, other)
    e0 = _load(E0)
    assert e0["interval_belief_forecast_holdout"]["lo"] == 13864
    assert e0["interval_belief_closed_loop_holdout"]["lo"] == 13924
    assert e0["opp_forecast_v2_holdout"]["sealed"] is True
    assert e0["eval_local_field_holdout"]["lo"] == 13624


def test_production_untouched_until_pass():
    data = json.loads(STRATEGY.read_text(encoding="utf-8"))
    assert data["layers"]["e6_consumer"] is False
    assert "overlay_lookup" not in STRATEGY.read_text(encoding="utf-8")
    assert "interval_cvar_consumer" not in data["layers"]


def test_research_market03_is_sole_plan_ready():
    text = RESEARCH.read_text(encoding="utf-8")
    m3 = text.split("### CARD-MARKET-03", 1)[1].split("### CARD-", 1)[0]
    assert "**状态**：`PLAN_READY`" in m3
    assert "**class**：`PRODUCTION_CANDIDATE`" in m3
    ready = 0
    for part in text.split("### CARD-")[1:]:
        status_line = ""
        for line in part.splitlines()[:8]:
            if line.startswith("- **状态**"):
                status_line = line
                break
        if "`PLAN_READY`" in status_line and "不是" not in status_line:
            ready += 1
    assert ready == 1
