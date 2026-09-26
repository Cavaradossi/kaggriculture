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


def _tolerate_unencodable_output():
    """Never let one foreign character turn a completed read into a crash.

    Redirecting stdout to a file makes Python encode with the locale codec (GBK here), and a
    kernel listing carrying one such character raised UnicodeEncodeError after the CLI had
    already produced every row. A crashed read is indistinguishable from an empty one, which
    is how a slot decision gets made from nothing. Only the error handler changes: text that
    cannot be encoded degrades to a marker instead of disappearing.
    """
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            try:
                reconfigure(errors="replace")
            except (OSError, ValueError):
                pass


def main(argv=None):
    """Command-line passthrough, because this module is what the read-only rules name.

    Without it ``python tools/kaggle_cli.py competitions submissions ...`` imports the
    module, does nothing, and exits 0 with empty output. An empty read then looks exactly
    like "no submissions", which is how a stale slot decision gets made from a silent
    instrument. Arguments are forwarded verbatim; stdout, stderr and the exit code come
    from the real CLI.

    ``run_kaggle`` defaults to a 120 s timeout, which is right for a read and wrong for an
    upload: a 761 KiB ``competitions submit`` was killed mid-transfer by it. Pass
    ``--timeout=SECONDS`` (stripped here, never forwarded) to raise it.
    """
    args = list(sys.argv[1:] if argv is None else argv)
    _tolerate_unencodable_output()
    timeout = 900
    for arg in [a for a in args if a.startswith("--timeout")]:
        args.remove(arg)
        if not arg.startswith("--timeout="):
            sys.stderr.write("use --timeout=SECONDS (one token); got %s\n" % arg)
            return 2
        timeout = int(arg.split("=", 1)[1])
    if not args:
        print(__doc__.strip())
        print("usage: python tools/kaggle_cli.py [--timeout=SECONDS] <kaggle arguments...>")
        return 2
    proc = run_kaggle(*args, check=False, timeout=timeout)
    if proc.returncode == 0 and not (proc.stdout or "").strip() and not (proc.stderr or "").strip():
        sys.stderr.write(
            "kaggle CLI exited 0 without producing a single byte. A silent read is a "
            "failed read, not an empty answer; retry or query the CLI directly.\n")
        return 3
    if proc.stdout:
        print(proc.stdout, end="")
    if proc.stderr:
        sys.stderr.write(proc.stderr)
    return proc.returncode


if __name__ == "__main__":
    raise SystemExit(main())
