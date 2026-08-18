"""CARD-ECON-01 prereg contracts: splits, holdout lock, production freeze, fork."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
REGISTRY = ROOT / "src" / "agent" / "experiments" / "prereg" / "seed_registry.json"
PREREG = ROOT / "src" / "agent" / "experiments" / "prereg" / "capital_forward_equiv.json"
STRATEGY = ROOT / "src" / "agent" / "params" / "strategy.json"
E0_REGISTRY = ROOT / "src" / "agent" / "experiments" / "prereg" / "e0_seed_registry.json"


def _load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def test_econ_forward_splits_are_registered_and_disjoint():
    from tools.econ_forward_common import (
        SPLITS, parse_claimed_ranges, ranges_overlap, seeds_for_split, split_for_seed,
    )

    registry = _load(REGISTRY)
    prereg = _load(PREREG)
    campaign = registry["campaigns"]["CAPITAL-FORWARD-EQUIV-001"]
    names = ("generator_development", "validation", "holdout")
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
    assert split_for_seed(14000) == "generator_development"
    assert split_for_seed(14032) == "holdout"
    assert 14000 in seeds_for_split("generator_development")
    claimed = parse_claimed_ranges(registry)
    block = (14000, 14047)
    others = [
        (lo, hi) for spec, lo, hi in claimed
        if not (lo == 14000 and hi == 14047) and not (lo == 14000 and hi == 14015)
        and not (lo == 14016 and hi == 14031) and not (lo == 14032 and hi == 14047)
    ]
    for lo, hi in others:
        assert not ranges_overlap(block, (lo, hi)), "econ seeds overlap %s-%s" % (lo, hi)
    e0 = _load(E0_REGISTRY)
    assert e0["econ_forward_holdout"]["lo"] == 14032


def test_holdout_is_locked_without_explicit_unlock():
    from tools.econ_forward import cmd_run
    from tools.econ_forward_common import HoldoutLocked, assert_split_readable

    assert_split_readable("generator_development")
    with pytest.raises(HoldoutLocked):
        assert_split_readable("holdout")
    with pytest.raises(HoldoutLocked):
        cmd_run(type("Args", (), {
            "split": "holdout", "unlock_holdout": False, "smoke": True,
        })())


def test_production_strategy_is_unchanged_by_this_prereg():
    text = STRATEGY.read_text(encoding="utf-8")
    data = json.loads(text)
    assert "overlay_lookup" not in text
    assert data["layers"]["staged_cap2"] is True
    assert data["layers"]["capital_payback"] is False
    assert data["layers"]["day_cash_dp"] is False
    assert data["layers"]["option_consumer"] is False
    assert data["params"]["staged_cap2"]["wheat_full_cap"] == 50
    assert data["params"]["staged_cap2"]["max_paid_land"] == 2
    digest = hashlib.sha256(STRATEGY.read_bytes()).hexdigest()
    assert len(digest) == 64


def test_macros_do_not_enable_off_layers():
    prereg = _load(PREREG)
    assert prereg["must_not_write_strategy_json"] is True
    assert prereg["must_not_enable_off_layers"] is True
    assert prereg["class"] == "FOUNDATION"
    assert prereg["submission_capable"] is False
    for spec in prereg["macros"].values():
        assert "layers" not in spec


def test_fork_single_seed_production_continuation_matches_suffix():
    from tools.econ_forward import prove_fork

    pytest.importorskip("kaggle_environments")
    report = prove_fork(14000, steps_after=6, sample_day=0)
    assert report["status"] == "OK", report
