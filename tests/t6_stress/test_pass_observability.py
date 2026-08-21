import pytest

from src.agent.contracts import RunMode, set_run_mode
from src.agent import policy


class _State:
    parse_valid = True
    player = 0
    day = 0
    hour = 0
    step = 0
    remaining_overage = 1.0


def test_online_exception_pass_is_distinct_and_bounded(monkeypatch):
    policy.reset_sessions()
    set_run_mode(RunMode.ONLINE)
    monkeypatch.setattr(policy, "GameState", lambda _obs: _State())
    monkeypatch.setattr(policy, "_compose", lambda *_args: (_ for _ in ()).throw(RuntimeError("secret")))
    assert policy.agent({}, {}) == {"farmer": ["PASS"], "hands": [], "market": []}
    diag = policy.session_diagnostics()[0]
    assert diag["pass_counts"]["exception_pass"] == 1
    assert diag["pass_first_step"]["exception_pass"] == 0
    assert diag["last_exception"] == "RuntimeError"


def test_local_exception_is_recorded_then_raised(monkeypatch):
    policy.reset_sessions()
    set_run_mode(RunMode.LOCAL_DEV)
    monkeypatch.setattr(policy, "GameState", lambda _obs: _State())
    monkeypatch.setattr(policy, "_compose", lambda *_args: (_ for _ in ()).throw(ValueError("visible")))
    with pytest.raises(ValueError, match="visible"):
        policy.agent({}, {})
    assert policy.session_diagnostics()[0]["pass_counts"]["exception_pass"] == 1
