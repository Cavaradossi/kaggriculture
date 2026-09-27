from pathlib import Path

from tools import bootstrap_env, engine_contract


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


def test_the_engine_version_is_declared_in_one_place_and_the_pinned_file_agrees():
    """`requirements-engine.txt` is not an installer input, so a drift there is invisible at runtime.

    The installer takes the version from `tools/engine_contract.py`, which `tools/verify_engine.py`
    also checks against the engine source hash. The requirements file only documents the pin for
    humans and for `conftest.py`'s error message, so this test is what keeps the two the same.
    """
    pinned = (bootstrap_env.ROOT / "requirements-engine.txt").read_text(encoding="utf-8").split()
    assert pinned == ["kaggle-environments==%s" % engine_contract.PACKAGE_VERSION]
    assert bootstrap_env.CURRENT_VERSION == engine_contract.PACKAGE_VERSION
    assert bootstrap_env.HISTORICAL_VERSION == engine_contract.HISTORICAL_PACKAGE_VERSION
