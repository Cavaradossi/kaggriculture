"""Contract tests for the only Kaggle entrypoint the read-only rules allow.

`tools/kaggle_cli.py` is what every slot and submission-limit reading goes through, so its
failure modes are decision failures: a passthrough that exits 0 without printing anything
reads as "no submissions", and a listing that dies on one unencodable character reads the
same way after the real CLI already produced every row.
"""
import io
import os
import sys
import types

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from tools import kaggle_cli  # noqa: E402


def _completed(stdout="", stderr="", returncode=0):
    return types.SimpleNamespace(stdout=stdout, stderr=stderr, returncode=returncode)


def test_passsthrough_forwards_arguments_and_strips_its_own_timeout(monkeypatch, capsys):
    calls = {}

    def fake_run_kaggle(*args, timeout=None, check=None):
        calls.update(args=args, timeout=timeout, check=check)
        return _completed("56506987,score\n", returncode=0)

    monkeypatch.setattr(kaggle_cli, "run_kaggle", fake_run_kaggle)
    code = kaggle_cli.main(["competitions", "submission-limits", "kaggriculture",
                            "--json", "--timeout=600"])
    printed = capsys.readouterr().out

    assert code == 0
    assert calls["args"] == ("competitions", "submission-limits", "kaggriculture", "--json")
    assert calls["timeout"] == 600
    assert calls["check"] is False
    assert printed.startswith("56506987")


def test_two_token_timeout_is_rejected_instead_of_defaulting(monkeypatch):
    monkeypatch.setattr(kaggle_cli, "run_kaggle",
                        lambda *a, **k: _completed("should not run\n"))
    assert kaggle_cli.main(["competitions", "submissions", "kaggriculture",
                            "--timeout", "600"]) == 2


def test_silent_zero_exit_read_is_reported_as_a_failure(monkeypatch):
    monkeypatch.setattr(kaggle_cli, "run_kaggle", lambda *a, **k: _completed(""))
    assert kaggle_cli.main(["competitions", "submissions", "kaggriculture"]) == 3


def test_unencodable_character_does_not_swallow_the_whole_listing(monkeypatch):
    """A GBK console used to raise here after every row had already been produced."""
    stream = io.TextIOWrapper(io.BytesIO(), encoding="ascii", newline="")
    monkeypatch.setattr(sys, "stdout", stream)
    monkeypatch.setattr(kaggle_cli, "run_kaggle",
                        lambda *a, **k: _completed("kernel ð title\nrows following\n"))

    code = kaggle_cli.main(["kernels", "list", "--competition", "kaggriculture"])
    stream.flush()
    written = stream.buffer.getvalue().decode("ascii")

    assert code == 0
    assert "rows following" in written


def test_child_exit_code_is_forwarded(monkeypatch):
    monkeypatch.setattr(kaggle_cli, "run_kaggle",
                        lambda *a, **k: _completed(stderr="boom\n", returncode=4))
    assert kaggle_cli.main(["competitions", "submissions", "kaggriculture"]) == 4
