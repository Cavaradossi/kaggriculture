"""CARD-ECON-02 prereg: splits, holdout lock, production freeze, OFF no-op."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
REGISTRY = ROOT / "src" / "agent" / "experiments" / "prereg" / "seed_registry.json"
PREREG = ROOT / "src" / "agent" / "experiments" / "prereg" / "capital_macro_overlay.json"
STRATEGY = ROOT / "src" / "agent" / "params" / "strategy.json"
E0_REGISTRY = ROOT / "src" / "agent" / "experiments" / "prereg" / "e0_seed_registry.json"


def _load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def test_econ_overlay_splits_are_registered_and_disjoint():
    from tools.econ_overlay_common import SPLITS, parse_claimed_ranges, ranges_overlap, split_for_seed

    registry = _load(REGISTRY)
    prereg = _load(PREREG)
    campaign = registry["campaigns"]["CAPITAL-MACRO-OVERLAY-001"]
    names = ("smoke", "train", "validation", "holdout")
    blocks = []
    for name in names:
        lo, hi = campaign[name]["lo"], campaign[name]["hi"]
        assert (lo, hi) == tuple(prereg["seeds"][name][k] for k in ("lo", "hi"))
        assert SPLITS[name] == (lo, hi)
        blocks.append((lo, hi))
    for i, a in enumerate(blocks):
        for b in blocks[i + 1:]:
            assert not ranges_overlap(a, b)
    assert campaign["holdout"]["sealed"] is True
    assert split_for_seed(14100) == "smoke"
    assert split_for_seed(14128) == "holdout"
    claimed = parse_claimed_ranges(registry)
    block = (14100, 14143)
    skip = {(14100, 14103), (14104, 14111), (14112, 14127), (14128, 14143)}
    for spec, lo, hi in claimed:
        if (lo, hi) in skip:
            continue
        assert not ranges_overlap(block, (lo, hi)), "overlap %s %s-%s" % (spec, lo, hi)
    e0 = _load(E0_REGISTRY)
    assert e0["econ_overlay_holdout"]["lo"] == 14128


def test_holdout_is_locked():
    from tools.econ_overlay import cmd_run
    from tools.econ_overlay_common import HoldoutLocked, assert_split_readable

    assert_split_readable("train")
    with pytest.raises(HoldoutLocked):
        assert_split_readable("holdout")
    with pytest.raises(HoldoutLocked):
        cmd_run(type("Args", (), {
            "split": "holdout", "unlock_holdout": False, "smoke": False, "macro": "wheat_cap_plus_5",
        })())


def test_production_layer_stays_off():
    text = STRATEGY.read_text(encoding="utf-8")
    data = json.loads(text)
    assert "overlay_lookup" not in text
    assert data["layers"]["capital_macro_overlay"] is False
    assert data["layers"]["option_consumer"] is False
    assert data["params"]["capital_macro_overlay"]["macro"] == "none"
    assert data["params"]["staged_cap2"]["wheat_full_cap"] == 50
    assert data["params"]["staged_cap2"]["max_paid_land"] == 2


def test_overlay_off_is_noop_on_staged_params():
    from src.agent.planner_day import _apply_capital_macro_overlay
    from src.agent import strategy as st

    st.reset_for_test()
    base = dict(st.params(st.L_STAGED_CAP2))
    assert st.is_enabled(st.L_CAPITAL_MACRO_OVERLAY) is False
    assert _apply_capital_macro_overlay(base) is base or _apply_capital_macro_overlay(base) == base


def test_overlay_on_changes_only_frozen_keys():
    from src.agent.planner_day import _apply_capital_macro_overlay
    from src.agent import strategy as st

    st.reset_for_test()
    base = dict(st.params(st.L_STAGED_CAP2))
    with st.temporary_overrides(
        layers={st.L_CAPITAL_MACRO_OVERLAY: True},
        params_by_layer={st.L_CAPITAL_MACRO_OVERLAY: {"macro": "wheat_cap_plus_5"}},
    ):
        out = _apply_capital_macro_overlay(dict(base))
    assert out["wheat_full_cap"] == 55
    assert out["max_paid_land"] == base["max_paid_land"]
    assert out["expansion_hands"] == base["expansion_hands"]
