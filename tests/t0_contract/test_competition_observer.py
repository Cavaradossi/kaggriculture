"""Observer storage safety and failure-path tests; no network or match execution."""
import json
import os
from pathlib import Path
import sys
import time

import pytest

from tools.observer_storage import (bounded_run, cache_lock, digest, prune, referenced_episodes,
                                    safe_path, write_json)
from tools.observe_competition import Observer, csv_records, replay_summary, resolve_interpreter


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


def listing_observer(pages, list_size=100, kernels=2):
    """An Observer whose cli() replays canned kernel-listing pages.

    `pages` maps (sort, page) to the refs that page returns. Everything else about the
    observer is the production code path.
    """
    observer = Observer.__new__(Observer)
    observer.calls = []

    def cli(args, stage=None):
        sent = [str(a) for a in args]
        observer.calls.append(sent)
        sort = sent[sent.index("--sort-by") + 1]
        page = int(sent[sent.index("--page") + 1])
        refs = pages.get((sort, page), [])
        return ("ref,title,author,lastRunTime,totalVotes\n"
                + "".join("%s,title,author,2026-09-28 00:00:00.0,1\n" % ref for ref in refs))

    observer.cli = cli
    observer.args = type("A", (), {"list_size": list_size, "kernels": kernels})()
    return observer


def test_kernel_listing_pages_each_sort_until_the_listing_runs_out():
    observer = listing_observer({("dateRun", 1): ["a/%d" % i for i in range(100)],
                                 ("dateRun", 2): ["a/extra"],
                                 ("hotness", 1): ["h/one"],
                                 ("dateCreated", 1): ["c/one"]}, list_size=100)
    rows, coverage = observer.kernel_listing()
    assert coverage["dateRun"] == {"pages": 2, "new_refs": 101, "unique_refs_total": 101,
                                  "page_size_effective": 100, "reached_end": True}
    assert coverage["hotness"]["pages"] == 1 and coverage["hotness"]["reached_end"] is True
    assert len(rows) == 103, "a ref seen by two sorts must count once"
    assert [call[call.index("--page") + 1] for call in observer.calls[:3]] == ["1", "2", "1"]


def test_kernel_listing_clamps_an_oversized_page_size_to_what_the_api_answers():
    """The API returns 100 rows whether asked for 100, 200 or 1000 (measured 2026-09-28).

    Without the clamp a `--page-size 200` run sees 100 < 200 on page one and calls that the end of
    a 608-ref listing: the truncation would be reported as a completed census.
    """
    pages = {}
    for page in (1, 2):
        pages[("dateRun", page)] = ["a/p%d_%d" % (page, i) for i in range(100)]
    pages[("dateRun", 3)] = ["a/tail"]
    observer = listing_observer(pages, list_size=200)
    _rows, coverage = observer.kernel_listing(sorts=("dateRun",))
    assert coverage["dateRun"]["page_size_effective"] == 100
    assert coverage["dateRun"]["pages"] == 3, "a 100-row page is not the end when 100 is the cap"
    assert "--page-size" in observer.calls[0]
    assert observer.calls[0][observer.calls[0].index("--page-size") + 1] == "100"


def test_kernel_listing_refuses_a_listing_that_never_reached_its_end():
    """608 kernels behind a page-size-40 first page is how a truncated read looked complete."""
    full = {("dateRun", page): ["a/r%d" % i for i in range(100)] for page in range(1, 6)}
    observer = listing_observer(full)
    with pytest.raises(ValueError, match="did not exhaust"):
        observer.kernel_listing(max_pages=5)


def test_kernel_listing_refuses_an_empty_pool_instead_of_reporting_no_arrivals():
    observer = listing_observer({})
    with pytest.raises(ValueError, match="came back empty"):
        observer.kernel_listing()


def test_kernels_lane_records_coverage_and_shows_the_download_cap_as_backlog(tmp_path):
    """The cap may stop downloads for this run, but it must not stop the listing being recorded.

    `downloaded` only moves when ingest really fetches, so the cap is armed here by starting the
    lane already at its limit.
    """
    observer = listing_observer({("dateRun", 1): ["a/one", "a/two"], ("hotness", 1): [],
                                 ("dateCreated", 1): []}, kernels=1)
    observer.summary = {"errors": []}
    observer.state = {"items": {}}
    observer.downloaded = {"kernel": 1}
    ingested = []
    observer.ingest = lambda *a, **k: ingested.append(a[1]) or {"files": []}
    observer.kernels()
    assert ingested == [], "the per-run cap must hold"
    assert observer.summary["kernel_backlog"] is True
    assert observer.summary["kernel_listing_coverage"]["dateRun"]["reached_end"] is True
    assert len(observer.summary["kernel_listing"]) == 2, "a capped run still saw the whole listing"


def test_a_linked_worktree_without_a_venv_falls_back_to_the_running_interpreter(tmp_path):
    """Measured 2026-09-29T06:19Z: an own-lane run from `kaggriculture-wt/landing-20260928` reported
    PARTIAL with `WinError 2` on every command because the default interpreter path is built from the
    workspace, and a linked worktree has no `.venv` (only the main checkout does). The run downloaded
    nothing and every later reading from it would have been silently empty.

    Fails if the fallback is removed, and fails if a caller-supplied `--python` is ignored.
    """
    running = Path(sys.executable)
    assert resolve_interpreter(None, tmp_path, running) == running.resolve()

    venv = tmp_path / ".venv" / "Scripts"
    venv.mkdir(parents=True)
    (venv / "python.exe").write_text("", encoding="utf-8")
    assert resolve_interpreter(None, tmp_path, running) == (venv / "python.exe").resolve()

    explicit = tmp_path / "other" / "python.exe"
    explicit.parent.mkdir(parents=True)
    explicit.write_text("", encoding="utf-8")
    assert resolve_interpreter(str(explicit), tmp_path, running) == explicit.resolve()
    assert resolve_interpreter(str(tmp_path / "nowhere.exe"), tmp_path, running) == (tmp_path / "nowhere.exe").resolve()
