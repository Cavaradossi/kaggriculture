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


def test_submission_ledger_has_only_ledger_and_artifact_review_sections():
    text = (ROOT / "docs" / "SUBMISSIONS.md").read_text(encoding="utf-8")
    headings = re.findall(r"^## (.+)$", text, flags=re.MULTILINE)
    assert headings == [
        "1. 上传台账",
        "2. Artifact 复盘格式",
        "3. Artifact 复盘",
        "4. 维护规则",
    ]
    assert "PLAN_READY" not in text
    assert "预注册队列" not in text


def test_problem_map_contains_no_volatile_state():
    text = (ROOT / "docs" / "PROBLEM_MAP.md").read_text(encoding="utf-8")
    assert re.search(r"\b20\d{2}-\d{2}-\d{2}\b", text) is None
    assert re.search(r"\b5{2}\d{6}\b", text) is None
    assert "publicScore" not in text


def test_replay_governance_has_no_dated_snapshot_sections():
    text = (ROOT / "docs" / "REPLAY_GOVERNANCE.md").read_text(encoding="utf-8")
    assert re.search(r"^##+ 20\d{2}-\d{2}-\d{2}", text, flags=re.MULTILINE) is None
