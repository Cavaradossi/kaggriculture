"""Meaningful regression tests for v9/3's resource-dependent compaction."""
import copy
import json
from pathlib import Path

import pytest

from tools import purchase_order_preservation as repair


@pytest.fixture(scope="module")
def parent_bytes():
    return repair.DEFAULT_PARENT.read_bytes()


@pytest.fixture(scope="module")
def candidate(parent_bytes):
    return repair.load_compactor(repair.build_source(parent_bytes))


def test_off_is_exact_source_and_drift_rejected(parent_bytes):
    assert repair.build_source(parent_bytes, False) == parent_bytes
    with pytest.raises(ValueError, match="input drift"):
        repair.build_source(parent_bytes + b"\n", False)


def test_official_entry_remains_ig_agent(parent_bytes):
    from kaggle_environments.agent import get_last_callable
    assert get_last_callable(repair.build_source(parent_bytes).decode()).__name__ == "ig_agent"


@pytest.mark.parametrize("barrier", [["BUY_PRODUCT", "WHEAT", 1], ["BUY_SEED", "WHEAT", 1],
                                    ["BUY_ANIMAL", "GOOSE", 1], ["BUY_LAND"], ["HIRE"]])
def test_sales_do_not_cross_resource_barriers(candidate, barrier):
    action = {"market": [["SELL", "WOOL", 1], barrier, ["SELL", "WOOL", 2]]}
    assert candidate({}, action) == action


def test_buy_occurrences_and_order_are_preserved(candidate):
    orders = [["BUY_SEED", "WHEAT", 1], ["BUY_PRODUCT", "WHEAT", 1], ["HIRE"],
              ["BUY_SEED", "WHEAT", 2], ["SELL", "WOOL", 1], ["BUY_PRODUCT", "WHEAT", 2]]
    assert candidate({}, {"market": orders})["market"] == orders


def test_barrier_free_sells_keep_parent_behavior_and_inputs_unchanged(candidate, parent_bytes):
    action = {"farmer": ["PASS"], "hands": [], "market":
              [["SELL", "WOOL", 1], [], ["SELL", "MILK", 2], ["SELL", "WOOL", 3]]}
    frozen = copy.deepcopy(action)
    old = repair.load_compactor(parent_bytes)({}, action)
    new = candidate({}, action)
    assert new == old
    assert action == frozen
    assert new["market"] == [["SELL", "WOOL", 4], [], ["SELL", "MILK", 2]]


def test_each_segment_merges_independently(candidate):
    action = {"market": [["SELL", "WOOL", 1], ["SELL", "WOOL", 2], ["HIRE"],
                         ["SELL", "WOOL", 3], ["SELL", "WOOL", 4]]}
    assert candidate({}, action)["market"] == [["SELL", "WOOL", 3], ["HIRE"], ["SELL", "WOOL", 7]]


@pytest.mark.parametrize("action", [None, [], {}, {"market": []}, {"market": [[]]}])
def test_empty_inputs_are_unchanged(candidate, action):
    assert candidate({}, action) == action


def test_pinned_engine_counterexamples_both_seats():
    report = repair.microcheck()
    assert report["verdict"] == "PASS"
    assert report["full_episodes"] == 0
    cases = {row["name"]: row for row in report["cases"] if row["seat"] == 0}
    assert cases["purchase_crosses_funding_sale"]["parent_engine"]["seeds"]["WHEAT"] == 1
    assert cases["purchase_crosses_funding_sale"]["candidate_engine"]["seeds"]["WHEAT"] == 2
    assert cases["sale_crosses_purchase"]["candidate_engine"]["cash"] == 125
    assert cases["sale_crosses_purchase"]["parent_engine"]["cash"] == 100
    assert cases["native_route_2_step_649"]["candidate_engine"]["cash"] == 13312
    assert cases["native_route_2_step_649"]["parent_engine"]["cash"] == 13215
    assert cases["purchase_crosses_shed_release"]["candidate_engine"]["shed"]["WHEAT"] == 2
    assert cases["purchase_crosses_shed_release"]["parent_engine"]["shed"]["WHEAT"] == 1


@pytest.fixture
def frozen_probe(monkeypatch, tmp_path):
    """A fake manifest exercises rejection before any process or game can start."""
    from tools import purchase_order_probe as probe
    import kaggle_environments.envs.kaggriculture.kaggriculture as engine
    monkeypatch.setattr(probe, "RESULT", tmp_path)
    known = {str(Path(probe.__file__)): "runner",
             str(probe.ROOT / "tools/purchase_order_preservation.py"): "builder",
             str(Path(engine.__file__)): "engine",
             str(probe.ROOT / "tools/isolated_file_agent.py"): "dependency",
             str(tmp_path / "candidate.py"): "payload"}
    manifest = {"runner_sha256": "runner", "builder_sha256": "builder",
                "engine_sha256": "engine", "dependencies": {"tools/isolated_file_agent.py": "dependency"},
                "paths": {"candidate": str(tmp_path / "candidate.py")},
                "hashes": {"candidate": "payload"}}
    (tmp_path / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    (tmp_path / "g0-report.json").write_text('{"pass":true}', encoding="utf-8")
    (tmp_path / "a-report.json").write_text('{"pass":true}', encoding="utf-8")
    monkeypatch.setattr(probe, "sha", lambda path: known[str(Path(path))])
    def forbidden_dispatch(*args, **kwargs):
        raise AssertionError("a drift/gate failure must be rejected before dispatch")
    monkeypatch.setattr(probe, "ProcessPoolExecutor", forbidden_dispatch)
    return probe, known, tmp_path


@pytest.mark.parametrize("changed, message", [
    ("runner", "runner drift"), ("builder", "builder drift"),
    ("engine", "engine drift"), ("dependency", "dependency drift"),
    ("payload", "input drift"),
])
def test_frozen_manifest_drift_rejected_before_dispatch(frozen_probe, changed, message):
    probe, known, _ = frozen_probe
    path = next(path for path, digest in known.items() if digest == changed)
    known[path] = "changed bytes"
    with pytest.raises(ValueError, match=message):
        probe.run("a", 1, 1)


@pytest.mark.parametrize("stage, failed_report, message", [
    ("a", "g0-report.json", "G0 failed"), ("b", "a-report.json", "A failed"),
])
def test_next_stage_requires_preceding_gate(frozen_probe, stage, failed_report, message):
    probe, _, directory = frozen_probe
    (directory / failed_report).write_text('{"pass":false}', encoding="utf-8")
    with pytest.raises(ValueError, match=message):
        probe.run(stage, 1, 1)
