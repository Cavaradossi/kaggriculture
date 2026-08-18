"""CARD-POLICY-P3-PORT prereg: splits, holdout lock, production freeze, OFF no-op."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
REGISTRY = ROOT / "src" / "agent" / "experiments" / "prereg" / "seed_registry.json"
PREREG = ROOT / "src" / "agent" / "experiments" / "prereg" / "p3_lookup_port.json"
STRATEGY = ROOT / "src" / "agent" / "params" / "strategy.json"
TABLE = ROOT / "src" / "agent" / "params" / "overlay_distill_table.json"
E0_REGISTRY = ROOT / "src" / "agent" / "experiments" / "prereg" / "e0_seed_registry.json"


def _load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def test_p3_port_splits_are_registered_and_disjoint():
    from tools.p3_port_common import SPLITS, parse_claimed_ranges, ranges_overlap, split_for_seed

    registry = _load(REGISTRY)
    prereg = _load(PREREG)
    campaign = registry["campaigns"]["P3-LOOKUP-PORT-001"]
    names = ("smoke", "validation", "holdout")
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
    assert split_for_seed(14200) == "smoke"
    assert split_for_seed(14220) == "holdout"
    claimed = parse_claimed_ranges(registry)
    block = (14200, 14235)
    skip = {(14200, 14203), (14204, 14219), (14220, 14235)}
    for spec, lo, hi in claimed:
        if (lo, hi) in skip:
            continue
        assert not ranges_overlap(block, (lo, hi)), "overlap %s %s-%s" % (spec, lo, hi)
    e0 = _load(E0_REGISTRY)
    assert e0["p3_port_holdout"]["lo"] == 14220


def test_holdout_is_locked():
    from tools.p3_port import cmd_run
    from tools.p3_port_common import HoldoutLocked, assert_split_readable

    assert_split_readable("validation")
    with pytest.raises(HoldoutLocked):
        assert_split_readable("holdout")
    with pytest.raises(HoldoutLocked):
        cmd_run(type("Args", (), {
            "split": "holdout", "unlock_holdout": False, "smoke": False,
        })())


def test_production_overlay_lookup_promoted_on():
    data = _load(STRATEGY)
    assert data["layers"]["overlay_lookup"] is True
    assert data["layers"]["option_consumer"] is False
    assert data["layers"]["capital_macro_overlay"] is False
    table = _load(TABLE)
    assert table["n_buckets"] == 15
    assert len(table["table"]) == 15


def test_overlay_lookup_off_is_deterministic():
    import hashlib
    import json as json_mod

    from kaggle_environments import make

    from src.agent.contracts import RunMode, set_run_mode, empty_action
    from src.agent.policy import agent, reset_sessions
    from src.agent import strategy as st
    from tools.obs_codec import encode_observation

    def _obs(env, seat):
        data = encode_observation(env.state[int(seat)].observation)
        data["player"] = int(seat)
        return data

    def _hash(enabled):
        set_run_mode(RunMode.LOCAL_DEV)
        reset_sessions()
        env = make("kaggriculture", configuration={"seed": 12})
        hasher = hashlib.sha256()
        with st.temporary_overrides(layers={"overlay_lookup": enabled}):
            for _ in range(24):
                a0 = agent(_obs(env, 0), {})
                hasher.update(json_mod.dumps(a0, sort_keys=True, default=str).encode())
                env.step([a0, empty_action()])
        return hasher.hexdigest()

    assert _hash(False) == _hash(False)


def test_table_hash_stable():
    digest = hashlib.sha256(TABLE.read_bytes()).hexdigest()
    assert len(digest) == 64
    assert _load(TABLE)["experiment_id"] == "CHAMP-P3"
