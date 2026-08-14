import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


def test_root_bootstrap_is_unique_and_bounded():
    bootstrap = ROOT / "AGENTS.md"
    assert bootstrap.is_file()
    assert not (ROOT / "docs" / "AGENTS.md").exists()
    assert len(bootstrap.read_text(encoding="utf-8").splitlines()) <= 200


def test_root_bootstrap_contains_no_volatile_identifiers():
    text = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
    assert re.search(r"\b20\d{2}-\d{2}-\d{2}\b", text) is None
    assert re.search(r"\b\d{8,}\b", text) is None


def test_submission_ledger_has_no_research_sections():
    text = (ROOT / "docs" / "SUBMISSIONS.md").read_text(encoding="utf-8")
    assert re.search(r"^##+ ", text, flags=re.MULTILINE) is None


def test_replay_governance_has_no_dated_snapshot_sections():
    text = (ROOT / "docs" / "REPLAY_GOVERNANCE.md").read_text(encoding="utf-8")
    assert re.search(r"^##+ 20\d{2}-\d{2}-\d{2}", text, flags=re.MULTILINE) is None
