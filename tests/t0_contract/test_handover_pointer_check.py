"""Known-answer tests for the handover pointer check.

The check's whole value is the four-way split, and a checker that reads every citation as fine looks
identical to one that found nothing. So each class is planted in a throwaway repository: a committed
file, an uncommitted file, a file that only exists on another ref, and a sentence that cites a path in
order to record that it does not exist.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from tools import handover_pointer_check as hpc  # noqa: E402


def run(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, check=True)


@pytest.fixture()
def repo(tmp_path, monkeypatch):
    work = tmp_path / "repo"
    (work / "tools").mkdir(parents=True)
    run(work, "init", "-q", "-b", "main")
    run(work, "config", "user.name", "seed")
    run(work, "config", "user.email", "seed@example.invalid")
    (work / "tools" / "committed.py").write_text("print('ok')\n", encoding="utf-8")
    (work / "tools" / "stray.py").write_text("print('not committed')\n", encoding="utf-8")
    (work / "docs").mkdir()
    doc = work / "docs" / "HANDOVER.md"
    doc.write_text(
        "committed tool: tools/committed.py\n"
        "uncommitted tool: tools/stray.py\n"
        "branch-only tool: tools/branch_only.py\n"
        "cancelled contract: tools/never_built.py 本轮结项，从未建立\n"
        "gone entirely: tools/silently_deleted.py\n",
        encoding="utf-8")
    run(work, "add", "tools/committed.py", "docs/HANDOVER.md")
    run(work, "commit", "-qm", "seed the entry document")
    run(work, "checkout", "-q", "-b", "exp/win/holds-it")
    (work / "tools" / "branch_only.py").write_text("print('only here')\n", encoding="utf-8")
    run(work, "add", "tools/branch_only.py")
    run(work, "commit", "-qm", "add a tool that never reaches main")
    run(work, "checkout", "-q", "main")
    monkeypatch.setattr(hpc, "ROOT", work)
    return work


def test_each_citation_lands_in_exactly_one_class(repo):
    report = hpc.check([repo / "docs" / "HANDOVER.md"], probes=False)
    assert [row.split()[0] for row in report["tracked_ok"]] == ["tools/committed.py"]
    assert [row.split()[0] for row in report["untracked"]] == ["tools/stray.py"]
    assert [row.split()[0] for row in report["off_main"]] == ["tools/branch_only.py"]
    assert [row.split()[0] for row in report["declared_absent"]] == ["tools/never_built.py"]
    assert [row.split()[0] for row in report["missing"]] == ["tools/silently_deleted.py"]


def test_the_off_main_row_names_a_ref_the_successor_can_show(repo):
    row = hpc.check([repo / "docs" / "HANDOVER.md"], probes=False)["off_main"][0]
    assert "exp/win/holds-it" in row, row


def test_a_clean_repository_reads_clean_rather_than_empty(repo):
    """The zero has to come from the fix, not from the checker measuring nothing."""
    doc = repo / "docs" / "HANDOVER.md"
    text = "".join(line + "\n" for line in (
        "committed tool: tools/committed.py",
        "cancelled contract: tools/never_built.py 本轮结项，从未建立"))
    doc.write_text(text, encoding="utf-8")
    report = hpc.check([doc], probes=False)
    assert report["missing"] == [] and report["untracked"] == []
    assert report["cited"] == 2, report
