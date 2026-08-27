from pathlib import Path

from tools import bootstrap_env


def test_current_environment_defaults_to_dot_venv():
    target = bootstrap_env.default_target(historical=False)
    assert target == bootstrap_env.ROOT / ".venv"
    commands = bootstrap_env.build_commands(target, historical=False)
    assert commands[1][-2:] == ["--no-deps", "kaggle-environments==1.32.7"]
    assert commands[2][-2:] == ["--expect", "current"]


def test_historical_environment_has_an_explicit_versioned_name():
    target = bootstrap_env.default_target(historical=True)
    assert target == bootstrap_env.ROOT / ".venv-kaggriculture-1.32.6"
    commands = bootstrap_env.build_commands(target, historical=True)
    assert commands[1][-2:] == ["--no-deps", "kaggle-environments==1.32.6"]
    assert commands[2][-2:] == ["--expect", "historical"]


def test_bootstrap_commands_use_the_requested_target(tmp_path):
    target = tmp_path / "custom-env"
    commands = bootstrap_env.build_commands(target, historical=False)
    expected_python = bootstrap_env.python_in(target)
    assert all(Path(command[0]) == expected_python for command in commands)
