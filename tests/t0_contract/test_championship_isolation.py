"""Teacher agent stays offline; policy does not import it."""
from pathlib import Path

import src.agent.policy as policy


def test_policy_does_not_import_teacher_or_day_stub():
    src = Path(policy.__file__).read_text(encoding="utf-8")
    assert "micro_teacher" not in src
    assert "day_policy_stub" not in src
    assert "championship_oracle" not in src


def test_teacher_agent_is_not_production():
    from tools.micro_teacher_agent import agent as teacher
    from src.agent.policy import agent as prod
    assert teacher is not prod
