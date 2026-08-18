"""CARD-OPP-02 prereg: incumbent seat-1 nets, disjoint seeds, holdout locks."""
from __future__ import annotations

import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REGISTRY = ROOT / "src" / "agent" / "experiments" / "prereg" / "seed_registry.json"
PREREG = ROOT / "src" / "agent" / "experiments" / "prereg" / "residual_supply_forecast_v2.json"
STRATEGY = ROOT / "src" / "agent" / "params" / "strategy.json"
E0_REGISTRY = ROOT / "src" / "agent" / "experiments" / "prereg" / "e0_seed_registry.json"
RESEARCH = ROOT / "docs" / "RESEARCH.md"


def _load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def _ranges_overlap(a, b):
    return a[0] <= b[1] and b[0] <= a[1]


def test_v2_prereg_gates_and_sources():
    prereg = _load(PREREG)
    assert prereg["card"] == "CARD-OPP-02"
    assert prereg["status"] == "DECIDED_REJECT"
    assert prereg["not_a_continuation_of"] == "CARD-OPP-01"
    assert prereg["sources"]["production_self_play"] == "forbidden"
    assert "6ad08fe" in prereg["sources"]["seat1"]
    assert prereg["gates"]["validation"]["interval_score_max_frac_of_persistence"] == 0.9
    assert prereg["gates"]["validation"]["coverage_min"] == 0.8
    assert prereg["gates"]["validation"]["width_max_frac_of_persistence"] == 1.25
    assert prereg["gates"]["validation"]["wheat_nonzero_day_rate_min"] == 0.10
    assert prereg["gates"]["before_validation"]["conservation_mismatch"] == 0
    assert prereg["production_freeze"]["e6_consumer"] is False
    assert prereg["context_locked"]["opp_01_holdout"] == {"lo": 13564, "hi": 13579}


def test_v2_seeds_disjoint_and_holdouts_sealed():
    from tools.opp_forecast_v2_common import (
        HoldoutLocked, SPLITS, assert_split_readable, seeds_for_split, split_for_seed,
    )
    from tools.opp_forecast_v2 import cmd_score

    registry = _load(REGISTRY)
    camp = registry["campaigns"]["RESIDUAL-SUPPLY-FORECAST-002"]
    assert split_for_seed(13700) == "generator_development"
    assert split_for_seed(13716) == "evaluator_train"
    assert split_for_seed(13748) == "validation"
    assert split_for_seed(13764) == "holdout"
    assert seeds_for_split("holdout")[0] == 13764
    assert SPLITS["holdout"] == (13764, 13779)
    assert_split_readable("validation")
    try:
        assert_split_readable("holdout")
        raise AssertionError("v2 holdout should lock")
    except HoldoutLocked:
        pass
    try:
        split_for_seed(13564)
        raise AssertionError("OPP-01 holdout should lock")
    except HoldoutLocked:
        pass
    try:
        split_for_seed(13624)
        raise AssertionError("EVAL holdout should lock")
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
    block = (camp["generator_development"]["lo"], camp["holdout"]["hi"])
    others = [
        (13000, 13159), (13200, 13223), (13300, 13315), (13400, 13407),
        (13500, 13579), (13600, 13639),
    ]
    for other in others:
        assert not _ranges_overlap(block, other)
    e0 = _load(E0_REGISTRY)
    assert e0["opp_forecast_v2_holdout"]["lo"] == 13764
    assert e0["opp_forecast_holdout"]["lo"] == 13564
    assert e0["eval_local_field_holdout"]["lo"] == 13624


def test_degenerate_rate_and_interval_gate_helpers():
    from tools.opp_forecast_v2_common import interval_gate_ok, load_prereg, nonzero_primary_rate

    rows = []
    for day in range(3, 26):
        stratum = "early" if day <= 7 else "mid" if day <= 16 else "late"
        rows.append({"product": "WHEAT", "ood": False, "stratum": stratum, "label_net": 2 if day % 2 else 0})
    stats = nonzero_primary_rate(rows, "WHEAT")
    assert stats["n"] == 23
    assert stats["rate"] > 0.10
    zeros = [dict(r, label_net=0) for r in rows]
    assert nonzero_primary_rate(zeros, "WHEAT")["rate"] == 0.0
    gates = load_prereg()["gates"]
    cand = {"interval_score": 9.0, "coverage": 0.85, "mean_width": 4.0}
    pers = {"interval_score": 10.0, "coverage": 0.80, "mean_width": 4.0}
    ok, reasons = interval_gate_ok(cand, pers, gates)
    assert ok and reasons == []
    bad, reasons = interval_gate_ok(
        {"interval_score": 11.0, "coverage": 0.4, "mean_width": 9.0}, pers, gates,
    )
    assert not bad
    assert "interval_score" in reasons


def test_incumbent_artifact_is_not_in_tree_production():
    from tools.eval_local_field import ensure_incumbent_artifact
    from tools.eval_local_field_common import PRODUCTION_MAIN

    inc = ensure_incumbent_artifact()
    assert os.path.isfile(inc)
    assert os.path.normcase(os.path.abspath(inc)) != os.path.normcase(os.path.abspath(str(PRODUCTION_MAIN)))


def test_production_untouched():
    data = json.loads(STRATEGY.read_text(encoding="utf-8"))
    assert data["layers"]["e6_consumer"] is False
    assert "overlay_lookup" not in STRATEGY.read_text(encoding="utf-8")
    prereg = _load(PREREG)
    assert prereg["production_freeze"]["upload"] is False


def test_research_opp2_decided_and_no_plan_ready():
    text = RESEARCH.read_text(encoding="utf-8")
    opp2 = text.split("### CARD-OPP-02", 1)[1].split("### CARD-", 1)[0]
    eval_c = text.split("### CARD-EVAL-01", 1)[1].split("### CARD-", 1)[0]
    market3 = text.split("### CARD-MARKET-03", 1)[1].split("### CARD-", 1)[0]
    assert "**状态**：`DECIDED_REJECT`" in opp2
    assert "`DECIDED_ACCEPT`" in eval_c
    assert "**状态**：`DECIDED_REJECT`" in market3
    ready = 0
    for part in text.split("### CARD-")[1:]:
        status_line = ""
        for line in part.splitlines()[:8]:
            if line.startswith("- **状态**"):
                status_line = line
                break
        if "`PLAN_READY`" in status_line and "不是" not in status_line:
            ready += 1
    assert ready == 0
