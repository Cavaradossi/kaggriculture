"""CARD-VALUE-02 prereg contracts: splits, holdout lock, production freeze, fork."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
REGISTRY = ROOT / "src" / "agent" / "experiments" / "prereg" / "seed_registry.json"
PREREG = ROOT / "src" / "agent" / "experiments" / "prereg" / "production_state_value_atlas.json"
STRATEGY = ROOT / "src" / "agent" / "params" / "strategy.json"
E0_REGISTRY = ROOT / "src" / "agent" / "experiments" / "prereg" / "e0_seed_registry.json"


def _load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def test_value_atlas_splits_are_registered_and_disjoint():
    from tools.value_atlas_common import SPLITS, parse_claimed_ranges, ranges_overlap, seeds_for_split, split_for_seed

    registry = _load(REGISTRY)
    prereg = _load(PREREG)
    campaign = registry["campaigns"]["PRODUCTION-STATE-VALUE-ATLAS-001"]
    names = ("generator_development", "evaluator_train", "validation", "holdout")
    blocks = []
    for name in names:
        lo, hi = campaign[name]["lo"], campaign[name]["hi"]
        assert (lo, hi) == tuple(prereg["seeds"][name][k] for k in ("lo", "hi"))
        assert SPLITS[name] == (lo, hi)
        blocks.append((name, lo, hi))
    for i, (a, lo_a, hi_a) in enumerate(blocks):
        for b, lo_b, hi_b in blocks[i + 1:]:
            assert not ranges_overlap((lo_a, hi_a), (lo_b, hi_b)), "%s overlaps %s" % (a, b)
    assert campaign["holdout"]["sealed"] is True
    assert prereg["seeds"]["holdout"]["unread_this_card"] is True
    assert split_for_seed(13000) == "generator_development"
    assert split_for_seed(13128) == "holdout"
    assert 13000 in seeds_for_split("generator_development")
    claimed = parse_claimed_ranges(registry)
    atlas = (13000, 13159)
    historical = [
        spec for spec in registry["historical_do_not_reuse"]
        if ranges_overlap(tuple(int(x) for x in spec.split("-")), atlas)
    ]
    assert historical == []
    e0 = _load(E0_REGISTRY)
    assert e0["value_atlas_holdout"]["lo"] == 13128


def test_holdout_is_locked_without_explicit_unlock():
    from tools.value_atlas import HoldoutLocked, assert_split_readable, cmd_score

    assert_split_readable("generator_development")
    with pytest.raises(HoldoutLocked):
        assert_split_readable("holdout")
    with pytest.raises(HoldoutLocked):
        cmd_score(type("Args", (), {"split": "holdout", "unlock_holdout": False})())
    assert_split_readable("holdout", unlock_holdout=True)


def test_production_strategy_is_unchanged_by_this_prereg():
    text = STRATEGY.read_text(encoding="utf-8")
    data = json.loads(text)
    assert "overlay_lookup" not in text
    assert data["layers"]["staged_cap2"] is True
    assert data["layers"]["terminal_sweep"] is True
    assert data["layers"]["opening_book"] is False
    digest = hashlib.sha256(STRATEGY.read_bytes()).hexdigest()
    assert len(digest) == 64


def test_option_wrap_does_not_import_write_strategy():
    from tools.value_atlas import wrap_option

    calls = []

    def base(obs, cfg):
        calls.append("base")
        return {"farmer": ["PASS"], "hands": [], "market": [["SELL", "WHEAT", 2]]}

    obs = {
        "player": 0,
        "farms": [{"money": 5000, "unlocked_quadrants": ["NW"]}],
        "private": {"shed": {"WHEAT": 4}},
        "market": {"inventory": {"WHEAT": 10000}},
    }
    withheld = wrap_option(base, "withhold")(obs, {})
    sold = wrap_option(base, "sell_available")(obs, {})
    hired = wrap_option(base, "hire")(obs, {})
    land = wrap_option(base, "buy_land")(obs, {})
    assert all(o[0] != "SELL" for o in withheld["market"])
    assert ["SELL", "WHEAT", 4] in sold["market"] or ["SELL", "WHEAT", 2] in sold["market"]
    assert any(o and o[0] == "HIRE" for o in hired["market"])
    assert any(o and o[0] == "BUY_LAND" for o in land["market"])
    digest = hashlib.sha256(STRATEGY.read_bytes()).hexdigest()
    wrap_option(base, "continue")(obs, {})
    assert hashlib.sha256(STRATEGY.read_bytes()).hexdigest() == digest
    assert STRATEGY.read_text(encoding="utf-8").count("overlay_lookup") == 0


def test_option_ledger_proxy_is_option_conditioned():
    from tools.value_atlas import option_evaluators

    obs = {
        "player": 0,
        "farms": [{"money": 5000, "unlocked_quadrants": ["NW"]}],
        "private": {"shed": {"WHEAT": 10}},
        "market": {"inventory": {"WHEAT": 9600}},
    }
    scores = option_evaluators(obs, 0)
    led = {k: v["ledger_proxy"] for k, v in scores.items()}
    cash = {k: v["cash_only"] for k, v in scores.items()}
    assert len(set(cash.values())) == 1
    assert led["sell_available"] > led["withhold"]
    assert led["buy_land"] != led["continue"]
    obs["day"] = 8
    mid = option_evaluators(obs, 0)
    assert mid["withhold"]["phase_option_prior"] > mid["hire"]["phase_option_prior"]


def test_state_jobs_interleave_sources():
    from tools.value_atlas import iter_state_jobs

    jobs = iter_state_jobs(["production", "p3"], [13000], limit=16)
    sources = [j[0] for j in jobs]
    assert sources.count("production") == 8
    assert sources.count("p3") == 8
    assert sources[0] == "production"
    assert "p3" in sources[:9]


def test_engine_pin_matches_prereg():
    from tools.value_atlas_common import ENGINE_SHA

    prereg = _load(PREREG)
    assert prereg["engine"]["kaggriculture_py_sha256"] == ENGINE_SHA


def test_fork_single_seed_production_continuation_matches_suffix():
    from tools.value_atlas import prove_fork
    from tools.value_atlas_common import require_engine

    require_engine()
    report = prove_fork("production", 13000, steps_after=6, sample_day=0)
    assert report["status"] == "OK", report
    assert report["crash"] is False
    assert len(report["got"]) == len(report["expected"])
    assert report["got"] == report["expected"]
