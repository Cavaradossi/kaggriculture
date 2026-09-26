"""The fastsim G2 screen reads its candidate edits from a directory that must
travel to each worker: the pool uses the spawn context, so a module global set
from argv in the parent is invisible to the children.
"""
import json
import multiprocessing
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import tools.fastsim_g2_screen as screen

TOOL = os.path.join(ROOT, "tools", "fastsim_g2_screen.py")


def test_default_work_dir_still_points_at_the_card_folder():
    assert "fastsim_rollout_search_20260921" in screen.DEFAULT_WORKDIR
    assert os.path.join("results", "fastsim_rollout_search_20260921") in screen.DEFAULT_WORKDIR


def test_missing_candidate_edits_refuses_before_any_game(tmp_path, monkeypatch):
    monkeypatch.setattr(sys, "argv", [TOOL, "--work-dir", str(tmp_path),
                                      "--band", "1200200", "1200200"])
    with pytest.raises(SystemExit) as caught:
        screen.main()
    message = str(caught.value)
    assert "no candidate edits in --work-dir" in message
    assert str(tmp_path) in message


def test_cli_run_with_an_unusable_work_dir_exits_nonzero(tmp_path):
    result = subprocess.run(
        [sys.executable, TOOL, "--work-dir", str(tmp_path)],
        cwd=ROOT, capture_output=True, text=True, timeout=180,
    )
    assert result.returncode != 0
    assert "no candidate edits in --work-dir" in result.stderr + result.stdout


def test_stream_reader_names_the_directory_it_was_given(tmp_path):
    empty = tmp_path / "other-card"
    empty.mkdir()
    with pytest.raises(FileNotFoundError) as caught:
        screen.streams_for(1200200, str(empty))
    assert os.path.normpath(caught.value.filename) == os.path.join(
        os.path.normpath(str(empty)), "candidate_train_0_edits.json")


def test_work_dir_travels_into_a_spawned_worker(tmp_path):
    """play() resolves the stream before its try-block, so an unusable directory
    surfaces as a raised FileNotFoundError rather than a recorded crash row."""
    empty = tmp_path / "remote-card"
    empty.mkdir()
    job = (1200200, 0, "cand", screen.EXAMINERS["tschinkel"], str(empty))
    with ProcessPoolExecutor(max_workers=1,
                             mp_context=multiprocessing.get_context("spawn")) as pool:
        future = pool.submit(screen.play, job)
        with pytest.raises(FileNotFoundError) as caught:
            future.result(timeout=300)
    assert os.path.normpath(caught.value.filename) == os.path.join(
        os.path.normpath(str(empty)), "candidate_train_0_edits.json")


def test_stream_cache_separates_two_directories_for_one_seed(tmp_path, monkeypatch):
    written = []
    def fake_write_candidate(base, edits, path):
        written.append(os.path.normpath(path))
        open(path, "w", encoding="utf-8").close()

    monkeypatch.setattr(screen.fs, "load_trace", lambda path: {"trace": os.path.normpath(path)})
    monkeypatch.setattr(screen.fs, "write_candidate", fake_write_candidate)
    monkeypatch.setattr(screen.fg, "stream_from_trace", lambda trace, seat: ["PASS"])
    directories = [os.path.normpath(str(tmp_path / name)) for name in ("first", "second")]
    for directory in directories + [directories[0]]:
        os.makedirs(directory, exist_ok=True)
        with open(os.path.join(directory, "candidate_train_0_edits.json"), "w",
                  encoding="utf-8") as handle:
            json.dump({"edits": [{"step": 1}]}, handle)
        screen.streams_for(1200200, directory)
    assert [os.path.dirname(path) for path in written] == directories[:2], (
        "the second directory must be built fresh and the first must still be cached")
