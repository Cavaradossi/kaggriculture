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


def test_research_cards_declare_execution_and_submission_boundaries():
    bootstrap = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
    assert "exactly one research card" in bootstrap
    assert "After two consecutive decided" in bootstrap
    assert "Only a `PRODUCTION_CANDIDATE`" in bootstrap

    research = (ROOT / "docs" / "RESEARCH.md").read_text(encoding="utf-8")
    cards = re.split(r"^### CARD-", research, flags=re.MULTILINE)[1:]
    if not cards:
        assert "STOP_AND_REPORT" in research
        assert "没有创建研究卡" in research
    for card in cards:
        assert "**class**" in card
        assert "**submission_capable**" in card
        assert "**distance_to_upload**" in card


def test_submission_contract_is_timeless_and_fail_closed():
    bootstrap = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
    assert "directly from the latest fetched `origin/main`" in bootstrap
    assert "fail-closed submission guard" in bootstrap

    checklist = (ROOT / "docs" / "SUBMIT_CHECKLIST.md").read_text(encoding="utf-8")
    assert "- [x]" not in checklist.lower()
    assert re.search(r"\b20\d{2}-\d{2}-\d{2}\b", checklist) is None
    assert re.search(r"\b5{2}\d{6}\b", checklist) is None
    assert "tools/submission_guard.py" in checklist
    assert "mechanism_control" in checklist
    assert "promotion_control" in checklist
    assert "strongest recoverable package currently in latest-two" in checklist
