"""The pin resolver must accept a checkout conversion and refuse an edit.

A byte pin recorded from a Windows working copy can differ from the committed bytes by line endings
alone. The resolver below exists so such a pin still binds the source to its registration without
becoming a rubber stamp, so the case that matters most is the mutation: content that really changed
has to raise. Each case overwrites the working copy explicitly, so the result never depends on how
Git on this machine was configured to convert line endings at checkout.
"""
import hashlib
import subprocess
from pathlib import Path

import pytest

from tools import pinned_source_identity as pins

LF = b"print(1)\n"
LOCAL = b"different local bytes\n"


def init_repo(tmp_path):
    def git(*args):
        return subprocess.run(["git", *args], cwd=tmp_path, capture_output=True, check=True)

    git("init", "-q")
    git("config", "user.email", "test@example.com")
    git("config", "user.name", "test")
    git("config", "core.autocrlf", "false")
    return git


def commit_file(tmp_path, git, relative, content):
    path = tmp_path / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content)
    git("add", relative)
    git("commit", "-qm", "register " + relative)
    return path


def sha(value):
    return hashlib.sha256(value).hexdigest()


def resolve(relative, pin, path):
    path.write_bytes(LOCAL)
    return pins.match_raw_pin(relative, pin, worktree_path=path, start=path.parent)


def test_a_pin_taken_from_the_committed_bytes_is_recognised(tmp_path):
    git = init_repo(tmp_path)
    source = commit_file(tmp_path, git, "src/agent.py", LF)
    assert resolve("src/agent.py", sha(LF), source) == pins.KIND_COMMIT


def test_a_pin_taken_from_a_crlf_working_copy_is_recognised(tmp_path):
    git = init_repo(tmp_path)
    source = commit_file(tmp_path, git, "src/agent.py", LF)
    assert resolve("src/agent.py", sha(LF.replace(b"\n", b"\r\n")), source) == pins.KIND_COMMIT_CRLF


def test_a_pin_that_matches_only_the_local_working_copy_is_reported_as_such(tmp_path):
    git = init_repo(tmp_path)
    source = commit_file(tmp_path, git, "src/agent.py", LF)
    source.write_bytes(LOCAL)
    assert pins.match_raw_pin("src/agent.py", sha(LOCAL), worktree_path=source,
                              start=tmp_path) == pins.KIND_WORKTREE


def test_an_edited_source_fails_even_when_its_old_pin_is_still_a_committed_form(tmp_path):
    git = init_repo(tmp_path)
    commit_file(tmp_path, git, "src/agent.py", LF)
    edited = commit_file(tmp_path, git, "src/agent.py", b"print(2)\n")
    with pytest.raises(ValueError, match="does not match any recoverable form"):
        resolve("src/agent.py", sha(LF), edited)


def test_a_pin_resolved_against_a_different_path_is_refused(tmp_path):
    git = init_repo(tmp_path)
    source = commit_file(tmp_path, git, "src/agent.py", LF)
    with pytest.raises(ValueError, match="is not the registered path"):
        pins.match_raw_pin("src/missing.py", sha(LF), worktree_path=source, start=tmp_path)
    with pytest.raises(ValueError, match="does not match any recoverable form"):
        pins.match_raw_pin("src/missing.py", sha(LF), start=tmp_path)


def test_a_linked_worktree_reads_its_own_history_not_the_callers_default_checkout(tmp_path):
    git = init_repo(tmp_path)
    commit_file(tmp_path, git, "src/agent.py", LF)
    linked = tmp_path.parent / "linked-worktree"
    git("worktree", "add", "-q", "-b", "side", str(linked))
    assert pins.committed_bytes("src/agent.py", start=linked) == LF
    assert pins.repository_root(linked) == linked


def test_a_file_path_works_as_well_as_a_directory_when_locating_the_repository(tmp_path):
    git = init_repo(tmp_path)
    source = commit_file(tmp_path, git, "src/agent.py", LF)
    assert pins.repository_root(source) == tmp_path
    source.write_bytes(LOCAL)
    assert pins.match_raw_pin("src/agent.py", sha(LF), worktree_path=source) == pins.KIND_COMMIT
