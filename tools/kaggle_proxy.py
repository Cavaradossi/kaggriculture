"""Kaggle CLI with inherited process environment (user proxy).

Do not set NO_PROXY. tools.kaggle_cli.kaggle_env forces NO_PROXY=* and is
forbidden for status, replay sync, kernel pull, and submit on this machine.
"""
from __future__ import annotations

import os
import shutil
import subprocess

from tools.kaggle_cli import ROOT


def kaggle_executable():
    extra = os.environ.get("KAGGLE_EXECUTABLE", "").strip()
    candidates = [
        extra,
        os.path.join(ROOT, ".venv", "Scripts", "kaggle.exe"),
        os.path.join(ROOT, ".venv", "bin", "kaggle"),
        os.path.join(os.path.dirname(ROOT), ".venv", "Scripts", "kaggle.exe"),
        os.path.join(os.path.dirname(ROOT), "kaggriculture", ".venv", "Scripts", "kaggle.exe"),
        os.path.join(os.path.dirname(ROOT), "kaggriculture", ".venv", "bin", "kaggle"),
    ]
    for path in candidates:
        if path and os.path.isfile(path):
            return path
    found = shutil.which("kaggle")
    if not found:
        raise FileNotFoundError("kaggle CLI not found; install it in .venv or PATH")
    return found


def run_kaggle_proxy(*args, timeout=180, check=True):
    cmd = [kaggle_executable(), *map(str, args)]
    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    return subprocess.run(
        cmd,
        cwd=ROOT,
        text=True,
        encoding="utf-8",
        errors="replace",
        capture_output=True,
        env=env,
        timeout=timeout,
        check=check,
    )
