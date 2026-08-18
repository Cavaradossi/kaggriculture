"""CARD-EVAL-01 prereg: frozen opponent matrix, disjoint seeds, prediction-failure stats."""
from __future__ import annotations

import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REGISTRY = ROOT / "src" / "agent" / "experiments" / "prereg" / "seed_registry.json"
PREREG = ROOT / "src" / "agent" / "experiments" / "prereg" / "eval_local_field_transfer.json"
OPP2 = ROOT / "src" / "agent" / "experiments" / "prereg" / "residual_supply_forecast_v2.json"
STRATEGY = ROOT / "src" / "agent" / "params" / "strategy.json"
E0_REGISTRY = ROOT / "src" / "agent" / "experiments" / "prereg" / "e0_seed_registry.json"
RESEARCH = ROOT / "docs" / "RESEARCH.md"


def _load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def _ranges_overlap(a, b):
    return a[0] <= b[1] and b[0] <= a[1]


def test_eval_hypothesis_and_matrix_are_frozen():
    prereg = _load(PREREG)
    assert prereg["card"] == "CARD-EVAL-01"
    assert prereg["status"] == "COMPLETED_TRANSFER_CONFIRMED"
    assert prereg["candidate"]["commit"].startswith("2c6ea81")
    matrix = prereg["opponent_matrix"]
    assert "production" in matrix["required"]
    assert matrix["required"]["incumbent"]["commit"].startswith("6ad08fe")
    assert matrix["optional_third"]["allowed"] is False
    assert prereg["cluster"]["mirror"] is True
    assert prereg["cluster"]["game_margin_not_own_cash"] is True
    stats = prereg["prediction_failure_stats"]
    assert stats["spearman_of_paired_margins"]["split"] == "validation"
    assert "publicScore" in prereg["forbidden_metrics_for_promotion"]
    assert prereg["gates"]["transfer_hypothesis_confirmed"]["any_of"]
    assert prereg["collapse_diagnostic"]["collapse_if_rate_lt"] == 0.10
    assert prereg["production_freeze"]["upload"] is False
    assert prereg["production_freeze"]["e6_consumer"] is False


def test_eval_seeds_disjoint_from_prior_campaigns():
    registry = _load(REGISTRY)
    prereg = _load(PREREG)
    eval_c = registry["campaigns"]["LOCAL-FIELD-TRANSFER-001"]
    others = []
    atlas = registry["campaigns"]["PRODUCTION-STATE-VALUE-ATLAS-001"]
    others.append((atlas["generator_development"]["lo"], atlas["holdout"]["hi"]))
    market = registry["campaigns"]["MARKET-BELLMAN-REPAIR-001"]
    others.append((market["snapshot_development"]["lo"], market["holdout"]["hi"]))
    others.append((market["engine_micros"]["lo"], market["engine_micros"]["hi"]))
    sched = registry["campaigns"]["SCHED-TASK-GRAPH-001"]
    others.append((sched["development"]["lo"], sched["unused"]["hi"]))
    opp = registry["campaigns"]["RESIDUAL-SUPPLY-FORECAST-001"]
    others.append((opp["generator_development"]["lo"], opp["holdout"]["hi"]))
    opp2 = registry["campaigns"]["RESIDUAL-SUPPLY-FORECAST-002"]
    others.append((opp2["generator_development"]["lo"], opp2["holdout"]["hi"]))
    blocks = []
    for name in ("generator_development", "validation", "holdout"):
        lo, hi = eval_c[name]["lo"], eval_c[name]["hi"]
        assert (lo, hi) == (prereg["seeds"][name]["lo"], prereg["seeds"][name]["hi"])
        blocks.append((lo, hi))
    assert prereg["seeds"]["holdout"]["unread_this_card"] is True
    assert eval_c["holdout"]["sealed"] is True
    for i, a in enumerate(blocks):
        for b in blocks[i + 1:]:
            assert not _ranges_overlap(a, b)
        for other in others:
            assert not _ranges_overlap(a, other)
    e0 = _load(E0_REGISTRY)
    assert e0["eval_local_field_holdout"]["lo"] == 13624
    assert e0["eval_local_field_holdout"]["sealed"] is True


def test_opp2_is_reserved_and_cannot_reuse_opp1_holdout():
    registry = _load(REGISTRY)
    opp2 = _load(OPP2)
    camp = registry["campaigns"]["RESIDUAL-SUPPLY-FORECAST-002"]
    assert camp["status"] == "DECIDED_REJECT"
    assert opp2["status"] == "DECIDED_REJECT"
    assert opp2["not_a_continuation_of"] == "CARD-OPP-01"
    assert opp2["context_locked"]["opp_01_holdout_stays_sealed"] is True
    assert opp2["context_locked"]["opp_01_holdout"] == {"lo": 13564, "hi": 13579}
    assert opp2["sources"]["production_self_play"] == "forbidden"
    assert opp2["activation_requires"]["eval_must_be_decided_first"] is True
    assert camp["holdout"]["lo"] == 13764
    assert camp["holdout"]["hi"] == 13779
    assert not _ranges_overlap((13700, 13779), (13500, 13579))
    e0 = _load(E0_REGISTRY)
    assert e0["opp_forecast_v2_holdout"]["lo"] == 13764
    assert e0["opp_forecast_holdout"]["lo"] == 13564


def test_production_untouched():
    data = json.loads(STRATEGY.read_text(encoding="utf-8"))
    assert data["layers"]["e6_consumer"] is False
    assert "overlay_lookup" not in STRATEGY.read_text(encoding="utf-8")


def test_research_eval_is_sole_plan_ready():
    text = RESEARCH.read_text(encoding="utf-8")
    eval_c = text.split("### CARD-EVAL-01", 1)[1].split("### CARD-", 1)[0]
    opp2 = text.split("### CARD-OPP-02", 1)[1].split("### CARD-", 1)[0]
    market3 = text.split("### CARD-MARKET-03", 1)[1].split("### CARD-", 1)[0]
    sched = text.split("### CARD-SCHED-02", 1)[1].split("### CARD-", 1)[0]
    assert "`DECIDED_ACCEPT`" in eval_c
    assert "`DECIDED_REJECT`" in opp2.split("\n", 8)[0] or "**状态**：`DECIDED_REJECT`" in opp2
    assert "**状态**：`DECIDED_REJECT`" in market3
    assert "`DRAFT`" in sched
    assert "**不是**当前 `PLAN_READY`" in sched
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
    assert "13564" in text
    assert "13624" in eval_c


def test_holdout_and_splits_are_locked():
    from tools.eval_local_field_common import (
        HoldoutLocked, SPLITS, assert_split_readable, seeds_for_split, split_for_seed,
    )
    from tools.eval_local_field import cmd_score

    assert split_for_seed(13600) == "generator_development"
    assert split_for_seed(13608) == "validation"
    assert split_for_seed(13624) == "holdout"
    assert seeds_for_split("holdout")[0] == 13624
    assert SPLITS["holdout"] == (13624, 13639)
    assert_split_readable("generator_development")
    try:
        assert_split_readable("holdout")
        raise AssertionError("holdout should be locked")
    except HoldoutLocked:
        pass
    try:
        cmd_score(type("Args", (), {
            "split": "holdout", "unlock_holdout": False, "games": "missing.jsonl", "out": "",
        })())
        raise AssertionError("score holdout should lock")
    except HoldoutLocked:
        pass


def test_spearman_bootstrap_sign_and_wilson_on_synthetic_clusters():
    from tools.eval_local_field_common import (
        bootstrap_spearman, cluster_wilson, decide_transfer, matchup_verdict,
        sign_agreement, spearman,
    )

    xs = [float(i) for i in range(16)]
    ys = [float(i) for i in range(16)]
    assert spearman(xs, ys) == 1.0
    lo, hi = bootstrap_spearman(xs, ys, n_resamples=200, seed=13608)
    assert lo > 0.9 and hi <= 1.0
    anti = list(reversed(xs))
    assert spearman(xs, anti) == -1.0
    signs = sign_agreement([1000, 2000, -3000], [1500, 2500, -600], abs_filter=500)
    assert signs["n"] == 3 and signs["rate"] == 1.0
    weak = sign_agreement([1000, 2000, 3000, 4000, 5000, 6000, 7000, 8000],
                          [-1000, -2000, -3000, -4000, -5000, -6000, -7000, -8000])
    assert weak["n"] == 8 and weak["rate"] == 0.0
    prod_w = cluster_wilson([1000.0] * 16)
    inc_w = cluster_wilson([-1000.0] * 16)
    assert matchup_verdict(prod_w["ci_low"], prod_w["ci_high"], prod_w["mean_paired_margin"]) == "STRICTLY_BETTER"
    assert matchup_verdict(inc_w["ci_low"], inc_w["ci_high"], inc_w["mean_paired_margin"]) == "WORSE"
    clusters = [{"seed": 13608 + i, "x": 1000.0, "y": -1000.0} for i in range(16)]
    out = decide_transfer(clusters, prod_w, inc_w, weak)
    assert out["wilson_qualitative_disagreement"] is True
    assert out["hypothesis_verdict"] == "CONFIRMED"
    aligned = cluster_wilson([2000.0] * 16)
    good_sign = sign_agreement([2000.0] * 16, [1800.0] * 16)
    aligned_clusters = [{"seed": 13608 + i, "x": 2000.0 + i, "y": 1800.0 + i} for i in range(16)]
    rejected = decide_transfer(aligned_clusters, aligned, aligned, good_sign)
    assert rejected["hypothesis_verdict"] == "REJECTED"


def test_collapse_rate_formula_and_wheat_net():
    from tools.eval_local_field_common import nonzero_day_rate, wheat_net_from_action

    assert wheat_net_from_action({"market": [["SELL", "WHEAT", 4], ["BUY_PRODUCT", "WHEAT", 1]]}) == 3
    assert wheat_net_from_action({"market": [["SELL", "MELON", 9]]}) == 0
    rows = []
    for day in range(0, 26):
        rows.append({"role": "incumbent", "day": day, "net": 2 if day >= 3 else 0})
        rows.append({"role": "production", "day": day, "net": 0})
    inc = nonzero_day_rate(rows, "incumbent")
    prod = nonzero_day_rate(rows, "production")
    assert inc["n_days"] == 23 and inc["rate"] == 1.0
    assert prod["rate"] == 0.0
    assert prod["n_days"] == 23


def test_prepare_artifacts_does_not_write_strategy_json():
    import hashlib
    from tools.eval_local_field import ensure_incumbent_artifact, ensure_p3_artifact, prepare_artifacts
    from tools.eval_local_field_common import PRODUCTION_MAIN

    digest = hashlib.sha256(STRATEGY.read_bytes()).hexdigest()
    paths = prepare_artifacts()
    assert hashlib.sha256(STRATEGY.read_bytes()).hexdigest() == digest
    p3 = ensure_p3_artifact()
    inc = ensure_incumbent_artifact()
    assert os.path.isfile(p3) and os.path.isfile(inc)
    assert os.path.normcase(os.path.abspath(inc)) != os.path.normcase(os.path.abspath(str(PRODUCTION_MAIN)))
    assert "incumbent" in os.path.normcase(inc)
    assert "overlay_lookup" not in STRATEGY.read_text(encoding="utf-8")
    assert paths["production"].endswith("main.py")
