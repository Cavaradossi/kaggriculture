"""CARD-MARKET-03 prereg and clean-branch production freeze contract."""
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
PREREG = ROOT / "src/agent/experiments/prereg/interval_belief_consumer.json"
REGISTRY = ROOT / "src/agent/experiments/prereg/seed_registry.json"
E0 = ROOT / "src/agent/experiments/prereg/e0_seed_registry.json"
STRATEGY = ROOT / "src/agent/params/strategy.json"
RESEARCH = ROOT / "docs/RESEARCH.md"


def _load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def _overlap(a, b):
    return a[0] <= b[1] and b[0] <= a[1]


def test_market03_is_deduplicated_production_candidate():
    prereg = _load(PREREG)
    assert prereg["card"] == "CARD-MARKET-03"
    assert prereg["class"] == "PRODUCTION_CANDIDATE"
    assert prereg["submission_capable"] is True
    assert prereg["candidate"]["default"] is False
    assert prereg["conservation"]["products_that_can_veto"] == ["WHEAT", "MELON"]
    assert prereg["gates"]["closed_loop"]["opponents_required"] == [
        "production", "incumbent", "p3",
    ]
    assert prereg["on_full_pass"]["run_submission_guard"] is True
    assert prereg["on_full_pass"]["require_new_canonical_package_sha256"] is True
    assert prereg["on_full_pass"]["require_new_behavior_fingerprint"] is True


def test_market03_seeds_are_disjoint_and_holdouts_sealed():
    registry = _load(REGISTRY)
    campaign = registry["campaigns"]["INTERVAL-BELIEF-CONSUMER-001"]
    current = (campaign["forecast_generator_development"]["lo"],
               campaign["closed_loop_holdout"]["hi"])
    for prior in registry["forbidden_prior_ranges"]:
        assert not _overlap(current, prior)
    assert campaign["forecast_holdout"]["sealed"] is True
    assert campaign["closed_loop_holdout"]["sealed"] is True
    e0 = _load(E0)
    assert e0["interval_belief_forecast_holdout"]["lo"] == 13864
    assert e0["interval_belief_closed_loop_holdout"]["lo"] == 13924


def test_production_untouched_until_pass():
    text = STRATEGY.read_text(encoding="utf-8")
    data = json.loads(text)
    assert data["layers"]["e6_consumer"] is False
    assert "overlay_lookup" not in text
    assert "interval_cvar_consumer" not in data["layers"]


def test_market03_is_the_only_plan_ready_card():
    text = RESEARCH.read_text(encoding="utf-8")
    card = text.split("### CARD-MARKET-03", 1)[1].split("### CARD-", 1)[0]
    assert "**状态**：`PLAN_READY`" in card
    assert "**class**：`PRODUCTION_CANDIDATE`" in card
    statuses = []
    for part in text.split("### CARD-")[1:]:
        statuses.extend(line for line in part.splitlines()[:8]
                        if line.startswith("- **状态**"))
    assert sum("`PLAN_READY`" in line and "不是" not in line
               for line in statuses) == 1
