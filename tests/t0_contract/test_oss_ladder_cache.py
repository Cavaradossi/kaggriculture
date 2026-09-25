"""Cache-validity contract for the strength ladder.

The point of these cases is that a game may only be reused while BOTH contents are
unchanged. Before this contract, the anchor half of the cache key was a bare name, so
editing an anchor file in place silently kept reusing games played against the old bytes --
the same class of error as the repaired pipe payloads being mistaken for the original ones.
"""
import hashlib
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


def test_retired_anchor_is_excluded_from_new_runs_but_still_resolvable():
    module = load_module()
    assert "pipe16" in module.RETIRED_ANCHORS
    assert "pipe16" not in module.ANCHORS
    assert "pipe16" in module.ALL_ANCHORS, "history must stay reachable after retirement"


def test_allpairs_refuses_unknown_names_instead_of_running_a_smaller_set():
    """Regression: the request used to be filtered through the payload registry only, which
    silently dropped every anchor name. Each batch then played a third fewer comparisons than
    asked, with no error to notice."""
    module = load_module()

    class Args:
        only = "no-such-method-1234567890ab"
        seeds = 1
        seats = 2
        seat = 0
        workers = 1
        plan_only = True

    with pytest.raises(SystemExit) as excinfo:
        module.cmd_allpairs(Args())
    assert "unknown method names" in str(excinfo.value)


def test_allpairs_counts_anchors_as_selectable_methods():
    module = load_module()

    class Args:
        only = "pipe18,v53,v45"
        seeds = 1
        seats = 1
        seat = 0
        workers = 1
        plan_only = True

    assert module.cmd_allpairs(Args()) is None  # resolves all three anchors, runs nothing
