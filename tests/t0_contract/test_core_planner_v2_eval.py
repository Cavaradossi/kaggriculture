"""Eval harness tests: holdout seal, hash recording, no fake rungs."""
import json
import os

from tools.core_planner_v2.metrics import config_hash, file_sha256, load_prereg, wilson_ci


def test_prereg_is_disjoint_and_not_old_split():
    prereg = load_prereg()
    s = prereg["seeds"]
    sets = [set(s["train"]), set(s["tuning"]), set(s["validation"]), set(s["holdout"])]
    for i in range(4):
        for j in range(i + 1, 4):
            assert not (sets[i] & sets[j])
    assert prereg["rng_seed"] == 202608142
    assert 326 not in sets[0]  # old 20260814 train head


def test_config_hash_changes_when_layers_change():
    a = config_hash({"capital_planner_v2": True})
    b = config_hash({"capital_planner_v2": False})
    assert a != b


def test_file_sha_changes_when_bytes_change(tmp_path):
    p = tmp_path / "model.py"
    p.write_bytes(b"abc")
    h1 = file_sha256(str(p))
    p.write_bytes(b"abd")
    h2 = file_sha256(str(p))
    assert h1 != h2


def test_holdout_screen_refuses_without_validation_pass(tmp_path, monkeypatch):
    import tools.core_planner_v2.screen as sc
    monkeypatch.setattr(sc, "VAL_PASS", str(tmp_path / "missing.json"))
    try:
        sc.screen("capital", "holdout", ["champion_6ad08fe"], 1, seats_both=False)
        assert False, "should refuse"
    except SystemExit as exc:
        assert "sealed" in str(exc)
