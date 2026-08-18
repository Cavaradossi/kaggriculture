from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
AGENTS = ROOT / "AGENTS.md"
RESEARCH = ROOT / "docs" / "RESEARCH.md"
CHECKLIST = ROOT / "docs" / "SUBMIT_CHECKLIST.md"


def test_submission_campaign_is_multi_card_but_single_card_per_branch():
    agents = AGENTS.read_text(encoding="utf-8")
    research = RESEARCH.read_text(encoding="utf-8")
    assert "A submission campaign may execute multiple research cards" in agents
    assert "A decided card ends its experiment branch, not the campaign" in agents
    assert "一条 `exp/<os>/<topic>` 分支只能执行一张卡片" in research
    assert "submission campaign 不因此结束" in research


def test_campaign_has_two_tool_independent_normal_terminal_states():
    agents = AGENTS.read_text(encoding="utf-8")
    research = RESEARCH.read_text(encoding="utf-8")
    checklist = CHECKLIST.read_text(encoding="utf-8")
    for state in ("UPLOADED_WAITING_CONVERGENCE", "NO_QUALIFIED_CHALLENGER"):
        assert state in agents
        assert state in research
        assert state in checklist
    assert "These terminal-state rules are tool-independent" in agents
    assert "单张卡没有 survivor" in research
    assert "未明确给出上传授权的调用不构成 submission campaign" in research
