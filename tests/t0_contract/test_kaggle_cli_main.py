"""``python tools/kaggle_cli.py <args>`` has to relay the CLI, not exit 0 in silence.

Measured on 2026-09-22: invoking the module as a script with a full read-only query
returned exit code 0 and printed nothing, because ``kaggle_cli.py`` only defined helpers.
An empty result and an unusable command look identical to whoever reads the terminal, and
this module is the documented entry point for every Kaggle read in the repository.
"""
import subprocess
import sys

from tools import kaggle_cli
from tools.kaggle_cli import main


def recorded(monkeypatch, returncode=0, stdout="", stderr=""):
    calls = []

    def fake_run_kaggle(*args, **kwargs):
        calls.append((args, kwargs))
        return subprocess.CompletedProcess(list(args), returncode, stdout, stderr)

    monkeypatch.setattr(kaggle_cli, "run_kaggle", fake_run_kaggle)
    return calls


def test_query_arguments_reach_the_cli_unchanged(monkeypatch, capsys):
    calls = recorded(monkeypatch, stdout="ref,publicScore\n56470272,2348.7\n")
    assert main(["competitions", "submissions", "kaggriculture", "--csv"]) == 0
    assert calls[0][0] == ("competitions", "submissions", "kaggriculture", "--csv")
    assert calls[0][1]["check"] is False
    assert "56470272,2348.7" in capsys.readouterr().out


def test_stdout_and_stderr_are_both_relayed(monkeypatch, capsys):
    recorded(monkeypatch, returncode=3, stdout="partial csv\n", stderr="rate limited\n")
    assert main(["competitions", "submissions", "kaggriculture"]) == 3
    captured = capsys.readouterr()
    assert captured.out == "partial csv\n"
    assert captured.err == "rate limited\n"


def test_a_missing_cli_is_reported_rather_than_raising(monkeypatch, capsys):
    def missing(*args, **kwargs):
        raise FileNotFoundError("kaggle CLI not found; install it in .venv or PATH")

    monkeypatch.setattr(kaggle_cli, "run_kaggle", missing)
    assert main(["competitions", "submissions", "kaggriculture"]) == 127
    assert "not found" in capsys.readouterr().err


def test_bare_invocation_refuses_instead_of_looking_like_an_empty_answer(monkeypatch,
                                                                         capsys):
    calls = recorded(monkeypatch)
    assert main([]) == 2
    assert calls == []
    assert "usage:" in capsys.readouterr().err


def test_the_script_entry_point_actually_runs():
    """The hazard was at the script boundary, so the check is a real subprocess call."""
    result = subprocess.run(
        [sys.executable, "tools/kaggle_cli.py"], cwd=kaggle_cli.ROOT,
        capture_output=True, text=True,
    )
    assert result.returncode == 2
    assert "usage:" in result.stderr
