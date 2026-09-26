"""The read-only Kaggle relay must return what it actually printed.

Two measured failures of the same class: 2026-09-22 the module had no entry point, so an
invocation that looked like "no submissions" was really "nothing ran"; 2026-09-26
`kernels list --competition kaggriculture` printed a team title containing `Ø`, the Windows
default stream is GBK, and the relay died with UnicodeEncodeError *after* a successful query.
A discovery tool that crashes while echoing is worse than one that fails, because the caller
reads an empty file and concludes there is nothing new to intake.
"""
import io
import subprocess
import sys
import textwrap
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tools import kaggle_cli  # noqa: E402


def make_result(stdout="", stderr="", returncode=0):
    return subprocess.CompletedProcess(args=["kaggle"], returncode=returncode,
                                       stdout=stdout, stderr=stderr)


def install_gbk_console(monkeypatch):
    """Give the test a stdout that cannot encode non-ASCII, like the Windows console."""
    buffer = io.BytesIO()
    stream = io.TextIOWrapper(buffer, encoding="gbk", errors="strict", newline="")
    monkeypatch.setattr(sys, "stdout", stream)
    monkeypatch.setattr(sys, "stderr", stream)
    return buffer, stream


def test_the_relay_carries_a_title_the_console_cannot_encode(monkeypatch):
    buffer, stream = install_gbk_console(monkeypatch)
    monkeypatch.setattr(kaggle_cli, "run_kaggle",
                        lambda *a, **k: make_result(stdout="cavarad\xf8ssi/team-title\n"))
    assert kaggle_cli.main(["kernels", "list", "--competition", "kaggriculture"]) == 0
    stream.flush()
    assert buffer.getvalue().decode("utf-8") == "cavarad\xf8ssi/team-title\n"


def test_the_child_output_encoding_is_not_rewritten_by_the_relay(monkeypatch):
    """Every non-ASCII code point must survive, not just the one that broke first."""
    buffer, stream = install_gbk_console(monkeypatch)
    printed = textwrap.dedent("""\
        ref                              title
        -------------------------------- ------------------
        cavaradossi/one                  Cavarad\xf8ssi \U0001F3C6 winner
    """)
    monkeypatch.setattr(kaggle_cli, "run_kaggle", lambda *a, **k: make_result(stdout=printed))
    assert kaggle_cli.main(["kernels", "list"]) == 0
    stream.flush()
    assert "\U0001F3C6" in buffer.getvalue().decode("utf-8")


def test_the_child_exit_code_is_the_relay_exit_code(monkeypatch):
    buffer, stream = install_gbk_console(monkeypatch)
    monkeypatch.setattr(kaggle_cli, "run_kaggle",
                        lambda *a, **k: make_result(stdout="partial\n", stderr="boom\n",
                                                    returncode=3))
    assert kaggle_cli.main(["competitions", "submissions", "kaggriculture"]) == 3
    stream.flush()
    assert b"partial" in buffer.getvalue()


def test_timeout_is_forwarded_because_the_default_truncates_a_long_query(monkeypatch):
    """`kernels pull` and a big `submissions --csv` can exceed 120 s on a slow link."""
    install_gbk_console(monkeypatch)
    seen = {}

    def fake(*args, **kwargs):
        seen["args"] = args
        seen["timeout"] = kwargs.get("timeout")
        return make_result(stdout="ok\n")

    monkeypatch.setattr(kaggle_cli, "run_kaggle", fake)
    assert kaggle_cli.main(["--timeout=600", "kernels", "pull", "a/b"]) == 0
    assert seen["args"] == ("kernels", "pull", "a/b")
    assert seen["timeout"] == 600.0


def test_a_query_that_never_answers_is_reported_as_incomplete(monkeypatch):
    install_gbk_console(monkeypatch)

    def raise_timeout(*args, **kwargs):
        raise subprocess.TimeoutExpired(cmd=["kaggle"], timeout=kwargs.get("timeout", 120))

    monkeypatch.setattr(kaggle_cli, "run_kaggle", raise_timeout)
    assert kaggle_cli.main(["kernels", "list"]) == 124


def test_no_arguments_fails_loudly_rather_than_looking_empty(monkeypatch):
    install_gbk_console(monkeypatch)
    monkeypatch.setattr(kaggle_cli, "run_kaggle",
                        lambda *a, **k: pytest.fail("an empty invocation must not reach the CLI"))
    assert kaggle_cli.main([]) == 2


def test_a_missing_cli_is_distinct_from_a_query_with_no_rows(monkeypatch):
    install_gbk_console(monkeypatch)

    def missing():
        raise FileNotFoundError("kaggle CLI not found")

    monkeypatch.setattr(kaggle_cli, "kaggle_executable", missing)
    assert kaggle_cli.main(["kernels", "list"]) == 127
