import copy
import io
import json
import tarfile
from pathlib import Path

import pytest

from src.agent import budget, strategy
from src.agent.contracts import RunMode, get_run_mode, set_run_mode
from tools import boundary_scan, package, stage2_verify, winrate_gate
from tools.replay_agent import action_for_step
from tools.replay_io import ReplayError, episode_record


def test_replay_action_uses_next_row():
    steps = [
        [{"action": {"farmer": ["PASS"]}}, {}],
        [{"action": {"farmer": ["MOVE", "N"]}}, {}],
    ]
    assert action_for_step(steps, 0, 0)["farmer"] == ["MOVE", "N"]


@pytest.mark.parametrize("seed", [None, "not-an-int"])
def test_stage2_rejects_missing_or_invalid_info_seed(tmp_path, monkeypatch, seed):
    path = tmp_path / "episode.json"
    info = {"EpisodeId": 1, "TeamNames": ["a", "b"]}
    if seed is not None:
        info["seed"] = seed
    path.write_text(json.dumps({
        "info": info, "steps": [[{}, {}]],
        "rewards": [0, 0], "statuses": ["DONE", "DONE"],
    }))
    monkeypatch.setattr(stage2_verify.glob, "glob", lambda _pattern: [str(path)])
    with pytest.raises(ReplayError, match="info.seed"):
        stage2_verify.live_pool()


def test_throwing_agent_is_recorded_as_crash():
    def broken(_obs, _cfg):
        raise RuntimeError("boom")
    def passing(_obs, _cfg):
        return {"farmer": ["PASS"], "hands": [], "market": []}
    _cr, _orr, status = winrate_gate.run_game(passing, 0, True, broken)
    assert status == "CRASH"
    assert winrate_gate.classify_verdict(0.9, 1.0, 0, 0, 1) == "WORSE (crash)"


def test_strategy_rejects_string_bool_and_non_object_params():
    data = strategy.load(force=True)
    bad = copy.deepcopy(data)
    bad["layers"][strategy.L_OPENING_BOOK] = "false"
    assert "boolean" in strategy._validate(bad, "strategy.json")
    bad = copy.deepcopy(data)
    bad["params"] = []
    assert "object" in strategy._validate(bad, "strategy.json")


def test_strategy_json_overlapping_defaults_match_code_defaults():
    """The JSON file may omit values that intentionally use code defaults, but
    any value it supplies must be identical to the executable fallback.  This
    catches silent production/fallback drift when one side is edited alone.
    """
    path = Path(strategy.default_path())
    data = json.loads(path.read_text())
    assert set(data["layers"]) == set(strategy.ALL_LAYERS)
    for layer, defaults in strategy.PARAM_DEFAULTS.items():
        supplied = data.get("params", {}).get(layer, {})
        for key, expected in defaults.items():
            if key in supplied:
                assert supplied[key] == expected, (layer, key, supplied[key], expected)


@pytest.mark.parametrize("mutation", [
    lambda data: data["perf_budget_s"].update(step0=float("inf")),
    lambda data: data.update(animals="bad"),
])
def test_budget_rejects_nonfinite_and_bad_animals(mutation):
    data = copy.deepcopy(budget.DEFAULTS)
    mutation(data)
    assert budget._validate(data, "budget.json")


def test_sim_eval_budget_is_fail_fast(tmp_path):
    previous = get_run_mode()
    try:
        set_run_mode(RunMode.SIM_EVAL)
        with pytest.raises(ValueError):
            budget.load(str(tmp_path / "missing.json"), force=True)
    finally:
        set_run_mode(previous)


def test_sim_eval_strategy_is_fail_fast(tmp_path):
    previous = get_run_mode()
    try:
        set_run_mode(RunMode.SIM_EVAL)
        with pytest.raises(ValueError):
            strategy.load(str(tmp_path / "missing.json"), force=True)
    finally:
        set_run_mode(previous)


def test_replay_parser_wraps_bad_team_names_and_tiles(tmp_path):
    base = {
        "info": {"EpisodeId": 1, "TeamNames": ["only-one"]},
        "steps": [[{}, {}]], "rewards": [0, 0], "statuses": ["DONE", "DONE"],
    }
    path = tmp_path / "bad.json"
    path.write_text(json.dumps(base))
    with pytest.raises(ReplayError):
        episode_record(str(path), str(tmp_path))


def _tar(path, mode):
    with tarfile.open(path, "w:gz") as archive:
        info = tarfile.TarInfo("main.py")
        payload = b"pass\n"
        info.size = len(payload); info.mode = mode
        archive.addfile(info, io.BytesIO(payload))


def test_canonical_v3_hash_ignores_member_mode(tmp_path):
    one, two = tmp_path / "one.tar.gz", tmp_path / "two.tar.gz"
    _tar(one, 0o644); _tar(two, 0o755)
    assert package.canonical_content_sha256_v1(one) == package.canonical_content_sha256_v1(two)
    assert package.canonical_content_sha256_v2(one) != package.canonical_content_sha256_v2(two)
    assert package.canonical_content_sha256_v3(one) == package.canonical_content_sha256_v3(two)


def test_package_skips_empty_nonshipped_directories(tmp_path):
    root = tmp_path / "root"
    root.mkdir()
    (root / "main.py").write_text("pass\n")
    campaign = root / "src" / "agent" / "campaign"
    campaign.mkdir(parents=True)
    (campaign / "__pycache__").mkdir()
    (campaign / "__pycache__" / "junk.pyc").write_bytes(b"")
    archive = tmp_path / "out.tar.gz"
    package.build(str(archive), root=str(root))
    names = package.inspect(str(archive))["names"]
    assert not any("src/agent/campaign" in n for n in names)


def test_boundary_scan_checks_root_import_and_qualified_open(tmp_path):
    (tmp_path / "main.py").write_text("import subprocess\n")
    assert any("subprocess" in item for item in boundary_scan.check_submission_entrypoint(str(tmp_path)))
    tree = boundary_scan.ast.parse("import io\nio.open('x', 'w')\n")
    assert any("io.open" in item for item in boundary_scan.check_runtime(tree, "fixture.py"))


def test_pytest_default_and_release_markers_are_explicit():
    ini = Path("pytest.ini").read_text()
    assert 'addopts = -m "not release and not promotion and not research and not archive"' in ini
    for marker in ("release:", "promotion:", "research:", "archive:"):
        assert marker in ini
