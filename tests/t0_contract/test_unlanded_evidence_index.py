"""Known-answer test for the unlanded-evidence retrieval index.

The index's only job is to turn "this card's artefacts are not on main" into a command that gets them
back. A version that silently emits empty retrieve strings would look identical to a clean repository,
so the planted rows below carry a real ref (this repository's own HEAD) and a ref that cannot hold
anything.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.unlanded_evidence_index import build  # noqa: E402


def _head():
    return subprocess.run(["git", "-C", str(ROOT), "rev-parse", "--abbrev-ref", "HEAD"],
                          capture_output=True, text=True, check=True).stdout.strip()


def test_a_reachable_artefact_gets_a_show_command():
    report = {"cards": [{"card_id": "CARD-PLANTED", "status": "DECIDED_EXAMPLE",
                         "state": "decided_missing", "prereg_landed": False, "results_landed": False,
                         "prereg": "AGENTS.md", "results": "docs/HANDOVER.md",
                         "carrying_branches": [_head()]}]}
    rows = build(report)
    assert len(rows) == 1
    artefacts = {a["kind"]: a for a in rows[0]["artefacts"]}
    assert set(artefacts) == {"prereg", "results"}
    assert artefacts["prereg"]["retrieve"] == "git show %s:AGENTS.md" % _head()


def test_landed_and_unrecorded_paths_are_not_asked_of_the_successor():
    report = {"cards": [{"card_id": "CARD-PARTIAL", "status": "DECIDED_EXAMPLE",
                         "state": "decided_missing", "prereg_landed": True, "results_landed": False,
                         "prereg": "src/agent/experiments/prereg/already_on_main.json",
                         "results": "", "carrying_branches": [_head()]}]}
    rows = build(report)
    assert [a["kind"] for a in rows[0]["artefacts"]] == []


def test_a_path_no_ref_holds_is_reported_without_a_command():
    report = {"cards": [{"card_id": "CARD-GONE", "status": "DECIDED_EXAMPLE",
                         "state": "decided_missing", "prereg_landed": False, "results_landed": False,
                         "prereg": "src/agent/experiments/prereg/no_such_card.json",
                         "results": "", "carrying_branches": ["refs/heads/main"]}]}
    rows = build(report)
    artefact = rows[0]["artefacts"][0]
    assert artefact["ref"] == "" and artefact["retrieve"] == ""
