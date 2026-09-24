"""Known-answer tests for the decided-card landing audit.

The audit reports counts, and a broken audit that reads zero looks exactly like a clean repository that
really is clean. So every expectation here is a planted card with a known state, and the all-clean case
is the same repository with the missing card added back - not an empty repository.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from tools.decided_card_landing_audit import audit  # noqa: E402

PREREG = "src/agent/experiments/prereg"
RESULTS = "src/agent/experiments/results"


def run(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, check=True)


def seed_card(repo, card, status, prereg=False, results=False, branch=None):
    checkout = repo
    files = []
    if prereg:
        payload = {"kind": "research_card_preregistration", "card_id": "CARD-%s" % card.upper(),
                   "status": status, "branch": "exp/win/%s" % card}
        files.append((str(Path(PREREG) / ("%s.json" % card)), json.dumps(payload)))
    if results:
        files.append((str(Path(RESULTS) / card / "decision.json"),
                      json.dumps({"card": "CARD-%s" % card.upper(), "decision": status})))
    if branch:
        run(repo, "checkout", "-q", "-b", branch)
    for path, text in files:
        target = Path(repo) / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
    if files:
        run(repo, "add", "-A")
        run(repo, "commit", "-qm", "seed %s" % card)


def build_repo(tmp_path, complete=False):
    repo = tmp_path / "repo"
    repo.mkdir()
    run(repo, "init", "-q", "-b", "main")
    run(repo, "config", "user.name", "seed")
    run(repo, "config", "user.email", "seed@example.invalid")
    seed_card(repo, "landed", "DECIDED_LANDED_EXAMPLE", prereg=True, results=True)
    seed_card(repo, "partial", "DECIDED_PARTIAL_EXAMPLE", prereg=True)
    run(repo, "checkout", "-q", "main")
    seed_card(repo, "partial", "DECIDED_PARTIAL_EXAMPLE", prereg=False, results=True,
              branch="exp/win/partial")
    run(repo, "checkout", "-q", "-b", "exp/win/missing")
    seed_card(repo, "missing", "DECIDED_MISSING_EXAMPLE", prereg=True, results=True)
    run(repo, "checkout", "-q", "main")
    if complete:
        run(repo, "merge", "-q", "--no-ff", "-m", "land the missing card",
            "exp/win/missing")
    seed_card(repo, "open", "PLAN_READY", prereg=True, results=False, branch="exp/win/open")
    run(repo, "checkout", "-q", "main")
    return repo


def states(report):
    return {row["card_id"]: row["state"] for row in report["cards"]}


def test_planted_states_are_detected(tmp_path):
    report = audit(build_repo(tmp_path), integration="main")
    assert states(report) == {"CARD-LANDED": "decided_landed",
                              "CARD-PARTIAL": "decided_registration_without_evidence",
                              "CARD-MISSING": "decided_missing"}
    assert report["counts"] == {"decided_landed": 1, "decided_missing": 1,
                              "decided_registration_without_evidence": 1,
                              "decided_evidence_without_registration": 0}


def test_open_cards_are_not_reported_as_lost_work(tmp_path):
    report = audit(build_repo(tmp_path), integration="main")
    assert "CARD-OPEN" not in states(report)
    assert report["decided_cards"] == 3


def test_a_landed_repository_reads_clean(tmp_path):
    """The same repository with the missing card merged: the zero has to come from the fix, not the tool."""
    repo = build_repo(tmp_path)
    run(repo, "merge", "-q", "--no-ff", "-m", "land it", "exp/win/missing")
    report = audit(repo, integration="main")
    assert report["counts"]["decided_missing"] == 0
    assert states(report)["CARD-MISSING"] == "decided_landed"


def test_this_repository_does_not_read_as_empty():
    """The field guard against a silent zero.

    The first working version of the audit reported two cards for this repository because it only read
    `status` from the registration, while most cards write their verdict into decision.json instead. A
    clean-looking zero is the exact failure this tool exists to prevent, so the real repository is
    asserted to contain decided cards and at least one landed one.
    """
    report = audit(ROOT, integration="origin/main")
    assert report["decided_cards"] >= 10, report["counts"]
    assert report["counts"]["decided_landed"] >= 1, report["counts"]
    landed = {row["card_id"] for row in report["cards"] if row["state"] == "decided_landed"}
    assert "CARD-TOWN-DRAIN-PRICE-PATH-20260921" in landed, sorted(landed)[:8]
