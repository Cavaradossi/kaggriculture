"""Windows-safe Kaggle CLI invocation.

Python on Windows reads the WinINET proxy even when HTTP_PROXY is unset.
A stale local proxy (commonly 127.0.0.1:7897) resets TLS to api.kaggle.com.
Child processes inherit that unless NO_PROXY=* is set.

This module is the single allowed place that sets NO_PROXY for Kaggle CLI child
processes.  Shell commands should not sprinkle ad-hoc NO_PROXY assignments:
call ``run_kaggle`` or pass ``kaggle_env()`` to subprocesses instead, so the
proxy workaround remains explicit and auditable.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def repository_roots():
    """Yield this checkout's root, then the main checkout when this is a linked worktree.

    Every ``.venv`` lives in the main checkout, so a worktree created by
    ``git worktree add`` has no interpreter of its own to find the CLI in.
    """
    yield ROOT
    try:
        common = subprocess.run(
            ["git", "rev-parse", "--path-format=absolute", "--git-common-dir"],
            cwd=ROOT, capture_output=True, text=True, timeout=30,
        ).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return
    if common:
        main_root = os.path.dirname(os.path.normpath(common))
        if os.path.abspath(main_root) != os.path.abspath(ROOT):
            yield main_root


def kaggle_executable():
    for root in repository_roots():
        for relative in (
            os.path.join(".venv", "Scripts", "kaggle.exe"),
            os.path.join(".venv", "bin", "kaggle"),
        ):
            path = os.path.join(root, relative)
            if os.path.isfile(path):
                return path
    found = shutil.which("kaggle")
    if not found:
        raise FileNotFoundError("kaggle CLI not found; install it in .venv or PATH")
    return found


def kaggle_env(base=None):
    env = os.environ.copy() if base is None else dict(base)
    env["NO_PROXY"] = "*"
    env["no_proxy"] = "*"
    # 2026-09-21: kaggle.exe crashes writing emoji (e.g. a team name 🏆) to a
    # GBK console and returns exit 1 after printing the full CSV; force UTF-8.
    env["PYTHONIOENCODING"] = "utf-8"
    return env


def run_kaggle(*args, timeout=120, check=True):
    cmd = [kaggle_executable(), *map(str, args)]
    return subprocess.run(
        cmd, cwd=ROOT, text=True, capture_output=True, encoding="utf-8", errors="replace",
        env=kaggle_env(), timeout=timeout, check=check,
    )


def _relay_streams():
    """Make our own stdout and stderr able to carry what the child printed.

    2026-09-21 forced UTF-8 on the child, and 2026-09-26 showed the relay itself was still the
    problem: `kernels list` prints team titles containing `Ø` and emoji, the Windows default stream
    is GBK, so the tool crashed with UnicodeEncodeError *after* a successful query and returned 1.
    A read-only query that dies while echoing is worse than one that fails, because the caller sees
    an empty file and reads it as "no new kernels".
    """
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            reconfigure(encoding="utf-8", errors="replace")


def main(argv=None):
    """Forward this script's arguments to the Kaggle CLI and relay what it printed.

    Measured 2026-09-22: ``python tools/kaggle_cli.py competitions submissions
    kaggriculture --csv`` exited 0 having printed nothing, because this module had no
    entry point. A read-only query that returns empty output is indistinguishable from
    a query that found nothing, so an unusable invocation must fail loudly instead.
    """
    raw = list(sys.argv[1:] if argv is None else argv)
    timeout = 120.0
    args = []
    for item in raw:
        if item.startswith("--timeout="):
            timeout = float(item.split("=", 1)[1])
        else:
            args.append(item)
    _relay_streams()
    if not args:
        print("usage: python tools/kaggle_cli.py [--timeout=SECONDS] <kaggle arguments...>",
              file=sys.stderr)
        return 2
    try:
        result = run_kaggle(*args, timeout=timeout, check=False)
    except FileNotFoundError as exc:
        print(f"kaggle_cli: {exc}", file=sys.stderr)
        return 127
    except subprocess.TimeoutExpired:
        print(f"kaggle_cli: no answer within {timeout}s; the query was not completed",
              file=sys.stderr)
        return 124
    sys.stdout.write(result.stdout)
    sys.stderr.write(result.stderr)
    return result.returncode


if __name__ == "__main__":
    raise SystemExit(main())
