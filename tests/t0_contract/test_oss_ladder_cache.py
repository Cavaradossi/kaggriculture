"""Cache-validity contract for the strength ladder.

The point of these cases is that a game may only be reused while BOTH contents are
unchanged. Before this contract, the anchor half of the cache key was a bare name, so
editing an anchor file in place silently kept reusing games played against the old bytes --
the same class of error as the repaired pipe payloads being mistaken for the original ones.
"""
import hashlib
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))


def load_module():
    import importlib.util
    spec = importlib.util.spec_from_file_location("oss_ladder", ROOT / "tools" / "oss_ladder.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def sha(text):
    return hashlib.sha256(text.encode()).hexdigest()


ANCHOR_STUBS = {
    ".research/pipe18/pipe18_main.py": "def agent(obs, conf): return 'PASS'",
    ".research/currentgen_matrix_pack/v53_main.py": "def agent(obs, conf): return 'WATER'",
    ".research/h5_vs_v45/v45_main.py": "def agent(obs, conf): return 'HARVEST'",
    ".research/community_chassis_20260921/pipe16/main.py": "def agent(obs, conf): return 'PASS'",
}


@pytest.fixture()
def staged_ladder(tmp_path, monkeypatch):
    """A ladder data root this test owns, because the real one is machine-local evidence.

    The retirement and exclusion lists decide what a panel means, so the contract has to prove the
    config drives them rather than that one checkout happens to carry an untracked file. The staging
    directory is created here too: an absent one now fails by name instead of reading as no arrivals.
    """
    (tmp_path / ".workbuddy").mkdir()
    (tmp_path / ".workbuddy/ladder_config.json").write_text(json.dumps({
        "anchors": {"pipe18": ".research/pipe18/pipe18_main.py",
                    "v53": ".research/currentgen_matrix_pack/v53_main.py",
                    "v45": ".research/h5_vs_v45/v45_main.py"},
        "retired": ["pipe16"],
        "excluded": {"a1b420143cf7": "not an agent: a stub that only hands out wins"},
        "legacy_anchor_baseline": {"pipe16": sha("earlier pipe16 bytes"),
                                   "v53": sha("earlier v53 bytes")},
    }), encoding="utf-8")
    for relative, source in ANCHOR_STUBS.items():
        anchor = tmp_path / relative
        anchor.parent.mkdir(parents=True, exist_ok=True)
        anchor.write_text(source, encoding="utf-8")
    payloads = tmp_path / ".research/oss_reproduce_20260921/payloads"
    payloads.mkdir(parents=True)
    arrival = "def agent(obs, conf): return 'PASS'"
    (payloads / f"{sha(arrival)[:12]}.py").write_text(arrival, encoding="utf-8")
    monkeypatch.setenv("KAG_OSS_LADDER_ROOT", str(tmp_path))
    return load_module()


@pytest.fixture()
def ladder(tmp_path, monkeypatch):
    module = load_module()
    anchor = tmp_path / "v53_main.py"
    anchor.write_text("anchor body v1", encoding="utf-8")
    monkeypatch.setattr(module, "CACHE", tmp_path)
    monkeypatch.setattr(module, "ANCHORS", {"v53": anchor})
    monkeypatch.setattr(module, "ANCHOR_BASELINE", {"v53": sha("anchor body v1")})
    return module, anchor, tmp_path


def test_anchor_matching_baseline_may_reuse_the_bare_name_cache(ladder):
    module, _anchor, cache = ladder
    legacy = cache / "deadbeef0000__v53__1650400__0.json"
    legacy.write_text("{}", encoding="utf-8")
    paths = module.cache_paths("deadbeef0000", "v53", 1650400, 0)
    assert [p.name for p in paths] == [
        "deadbeef0000__v53__1650400__0@20fe549dd457.json".replace("20fe549dd457", sha("anchor body v1")[:12]),
        "deadbeef0000__v53__1650400__0.json",
    ]
    assert paths[1] == legacy


def test_edited_anchor_refuses_the_stale_cache(ladder, monkeypatch):
    module, anchor, cache = ladder
    (cache / "deadbeef0000__v53__1650400__0.json").write_text("{}", encoding="utf-8")
    anchor.write_text("anchor body v2", encoding="utf-8")
    paths = module.cache_paths("deadbeef0000", "v53", 1650400, 0)
    assert len(paths) == 1
    assert paths[0].name.startswith("deadbeef0000__v53__1650400__0@")
    assert not paths[0].exists(), "a changed anchor must not resolve to an existing entry"


def test_payload_versus_payload_keeps_the_bare_name(ladder):
    """Stage b pairs have no anchor, so their key stays name-only."""
    module, _anchor, _cache = ladder
    assert [p.name for p in module.cache_paths("aaaa11112222", "bbbb33334444", 7, 1)] == [
        "aaaa11112222__bbbb33334444__7__1.json"
    ]


def test_missing_payload_staging_fails_by_name_instead_of_reading_as_no_arrivals(tmp_path, monkeypatch):
    """The opposite half of the fixture: an unprepared checkout must not look like an empty panel."""
    (tmp_path / ".workbuddy").mkdir()
    (tmp_path / ".workbuddy/ladder_config.json").write_text('{"anchors": {}, "retired": []}', encoding="utf-8")
    monkeypatch.setenv("KAG_OSS_LADDER_ROOT", str(tmp_path))
    module = load_module()
    with pytest.raises(FileNotFoundError, match="no staged payload directory"):
        module.staged_payloads()


def test_retired_anchor_is_excluded_from_new_runs_but_still_resolvable(staged_ladder):
    module = staged_ladder
    assert "pipe16" in module.RETIRED_ANCHORS
    assert "pipe16" not in module.ANCHORS
    assert "pipe16" in module.ALL_ANCHORS, "history must stay reachable after retirement"


def test_allpairs_refuses_unknown_names_instead_of_running_a_smaller_set(staged_ladder):
    """Regression: the request used to be filtered through the payload registry only, which
    silently dropped every anchor name. Each batch then played a third fewer comparisons than
    asked, with no error to notice."""
    module = staged_ladder

    class Args:
        only = "no-such-method-1234567890ab"
        right = ""
        seeds = 1
        seats = 2
        seat = 0
        workers = 1
        plan_only = True

    with pytest.raises(SystemExit) as excinfo:
        module.cmd_allpairs(Args())
    assert "unknown method names" in str(excinfo.value)


def test_allpairs_counts_anchors_as_selectable_methods(staged_ladder):
    module = staged_ladder

    class Args:
        only = "pipe18,v53,v45"
        right = ""
        seeds = 1
        seats = 1
        seat = 0
        workers = 1
        plan_only = True

    assert module.cmd_allpairs(Args()) is None  # resolves all three anchors, runs nothing


def test_allpairs_right_set_plays_only_across_the_two_sides(staged_ladder, capsys):
    """A candidate screen must not buy candidate-candidate pairs it never asked for."""
    module = staged_ladder

    class Args:
        only = "pipe18,v53"
        right = "v45"
        seeds = 1
        seats = 1
        seat = 0
        workers = 1
        plan_only = True

    module.cmd_allpairs(Args())
    line = [l for l in capsys.readouterr().out.splitlines() if l.startswith("methods=")][0]
    assert "pairs=2 games=2" in line, line
