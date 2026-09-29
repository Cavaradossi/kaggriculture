"""Contract tests for run_episode's entry resolution.

The platform binds the LAST module-level callable whatever it is called; the shipped lineage we are
uploading resolves to `ig_agent`, so a checker hard-wired to the literal name `agent` cannot run the
documented release command against our own bytes. These tests hold both halves of that: a non-`agent`
name must be usable when declared, and a wrong *signature* must still be refused, because the signature
is the part that actually protects against 720 silent PASS turns.
"""
import pytest

from tools.run_episode import load_agent

AGENT_MODULE = "def helper(x):\n    return x\n\n\ndef ig_agent(observation, configuration):\n    return {}\n"
BAD_SIGNATURE = "def ig_agent(observation):\n    return {}\n"


def test_load_agent_accepts_a_declared_entry_name(tmp_path):
    path = tmp_path / "main.py"
    path.write_text(AGENT_MODULE, encoding="utf-8")
    target = load_agent(str(path), expect_entry="ig_agent")
    assert target.__name__ == "ig_agent", "the platform binds the last callable, whatever it is named"


def test_load_agent_still_refuses_a_wrong_signature(tmp_path):
    path = tmp_path / "main.py"
    path.write_text(BAD_SIGNATURE, encoding="utf-8")
    with pytest.raises(SystemExit, match="1 argument"):
        load_agent(str(path), expect_entry="ig_agent")


def test_load_agent_refuses_an_undeclared_name_as_before(tmp_path):
    path = tmp_path / "main.py"
    path.write_text(AGENT_MODULE, encoding="utf-8")
    with pytest.raises(SystemExit, match="SUB-001"):
        load_agent(str(path))


def test_builtin_opponents_pass_through_without_a_file(tmp_path):
    assert load_agent("pass") == "pass"
    assert load_agent("starter") == "starter"
