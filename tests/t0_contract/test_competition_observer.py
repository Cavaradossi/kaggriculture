"""Observer storage safety and failure-path tests; no network or match execution."""
import json
import os
from pathlib import Path
import sys
import time

import pytest

from tools.observer_storage import (bounded_run, cache_lock, digest, prune, referenced_episodes,
                                    safe_path, write_json)
from tools.observe_competition import Observer, csv_records, replay_summary


def cache_item(root, name, *, pinned=False):
    path = root / name
    path.write_bytes(b'replay')
    return {"kind": "replay", "episode_id": int(name), "downloaded_at_epoch": 0,
            "pinned": pinned, "files": [{"path": name, "sha256": digest(path)}]}


def test_cleanup_preserves_protected_and_dry_run(tmp_path):
    state = {"items": {name: cache_item(tmp_path, name) for name in ("100001", "100002", "100003")}}
    state["items"]["100003"]["pinned"] = True
    options = dict(protected={"100001"}, max_bytes=10**9, reserve_bytes=0, retention_days=7)
    plan = prune(tmp_path, state, **options)
    assert [row["key"] for row in plan] == ["100002"]
    assert (tmp_path / "100002").exists()
    prune(tmp_path, state, **options, apply=True)
    assert not (tmp_path / "100002").exists()
    assert (tmp_path / "100001").exists() and (tmp_path / "100003").exists()
    assert state["items"]["100002"]["evicted_at"]


def test_cleanup_refuses_drift_and_escape(tmp_path):
    item = cache_item(tmp_path, "100001")
    (tmp_path / "100001").write_bytes(b'changed')
    with pytest.raises(ValueError, match="drift"):
        prune(tmp_path, {"items": {"a": item}}, set(), 1, 0, 7, apply=True)
    with pytest.raises(ValueError, match="escapes"):
        safe_path(tmp_path, "../another-tree/data.json")
    assert (tmp_path / "100001").read_bytes() == b'changed'


def test_reference_scan_protects_episode_ids(tmp_path):
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "research.md").write_text('episode-108086932-replay.json', encoding="utf-8")
    (tmp_path / "replay_catalog").mkdir()
    write_json(tmp_path / "replay_catalog" / "evidence.json", {"episode_id": 107615409})
    assert referenced_episodes(tmp_path) == {"108086932", "107615409"}


def test_os_lock_rejects_overlap_and_releases(tmp_path):
    with cache_lock(tmp_path):
        with pytest.raises(OSError):
            with cache_lock(tmp_path):
                pytest.fail("second lock acquired")
    with cache_lock(tmp_path):
        pass


def test_csv_requires_header():
    assert csv_records('log\nref,title\na/b,one\n', 'ref') == [{"ref": "a/b", "title": "one"}]
    with pytest.raises(ValueError):
        csv_records('authentication failed', 'ref')
    assert csv_records('id,state\n123,COMPLETED\nUse "kaggle replay" for help\n', 'id') == [
        {"id": "123", "state": "COMPLETED"}]


def test_parser_rejects_partial_replay(tmp_path):
    path = tmp_path / "replay.json"
    write_json(path, {"info": {"EpisodeId": 1, "TeamNames": ["a", "b"]},
                      "steps": [[{}, {}]], "rewards": [1, 2], "statuses": ["DONE", "DONE"]})
    with pytest.raises(ValueError, match="complete"):
        replay_summary(path, 1)


def test_child_timeout_and_output_budget(tmp_path):
    # Sized to the child, not to bounded_run's 2 GiB default: that default is an
    # ambient requirement for the real downloader, and it refuses these two
    # throwaway children on any machine that happens to be busy.
    small_child = 128 * 1024 ** 2
    env = os.environ.copy()
    with pytest.raises(TimeoutError):
        bounded_run([sys.executable, '-c', 'import time; time.sleep(20)'], tmp_path,
                    tmp_path / 'timeout', env, timeout=0.1,
                    memory_bytes=small_child, reserve_bytes=0)
    with pytest.raises(RuntimeError, match="budget"):
        bounded_run([sys.executable, '-c', 'print("x" * 100000)'], tmp_path,
                    tmp_path / 'large', env, max_stage_bytes=1000,
                    memory_bytes=small_child, reserve_bytes=0)


@pytest.mark.skipif(os.name != 'nt', reason='Windows Job Object memory limit')
def test_child_memory_is_limited(tmp_path):
    with pytest.raises(RuntimeError, match="child failed"):
        bounded_run([sys.executable, '-c', 'a = bytearray(512 * 1024**2)'], tmp_path,
                    tmp_path / 'memory', os.environ.copy(), memory_bytes=128 * 1024**2, reserve_bytes=0)


def test_cached_and_evicted_items_are_not_downloaded_again(tmp_path):
    observer = Observer.__new__(Observer)
    observer.root = tmp_path
    item = cache_item(tmp_path, '100001')
    observer.state = {'items': {'episode:100001': item}}
    assert observer.ingest('episode:100001', 'replay', []) is item
    item['evicted_at'] = time.time()
    (tmp_path / '100001').unlink()
    assert observer.ingest('episode:100001', 'replay', []) is item


def test_recent_raw_can_be_pruned_under_pressure(tmp_path):
    item = cache_item(tmp_path, '100001')
    item['downloaded_at_epoch'] = time.time()
    state = {'items': {'episode:100001': item}}
    plan = prune(tmp_path, state, set(), max_bytes=1, reserve_bytes=0, retention_days=7)
    assert len(plan) == 1 and plan[0]['reason'] == 'space'
