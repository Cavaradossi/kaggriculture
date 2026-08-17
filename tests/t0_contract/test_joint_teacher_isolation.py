"""Joint teacher stays off the production import graph."""
from pathlib import Path

import src.agent.policy as policy


def test_policy_does_not_import_joint_teacher():
    src = Path(policy.__file__).read_text(encoding="utf-8")
    assert "joint_day_teacher" not in src
    assert "overlay_distill" not in src


def test_joint_agent_is_not_l0_or_production():
    from tools.joint_day_teacher_agent import agent as joint
    from tools.micro_teacher_agent import agent as l0_wrap
    from src.agent.policy import agent as prod
    assert joint is not l0_wrap
    assert joint is not prod
