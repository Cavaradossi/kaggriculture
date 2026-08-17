#!/usr/bin/env python3
"""Snapshot kaggle CLI JSON/CSV using UTF-8.

Windows PowerShell often prints CJK team names as mojibake. This helper
forces UTF-8 stdio and writes files the rest of the repo can read.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
COMPETITION = "kaggriculture"


def _kaggle_exe():
    scripts = os.path.join(ROOT, ".venv", "Scripts", "kaggle.exe")
    if os.path.isfile(scripts):
        return scripts
    return "kaggle"


def _run(args):
    env = dict(os.environ)
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    completed = subprocess.run(
        [_kaggle_exe(), *args],
        check=False,
        capture_output=True,
        env=env,
    )
    stdout = completed.stdout.decode("utf-8", errors="replace")
    stderr = completed.stderr.decode("utf-8", errors="replace")
    if completed.returncode != 0:
        raise SystemExit("kaggle %s failed (%s):\n%s"
                         % (" ".join(args), completed.returncode, stderr or stdout))
    return stdout


def main():
    out_dir = os.path.join(ROOT, "docs", "generated")
    os.makedirs(out_dir, exist_ok=True)
    limits = json.loads(_run(["competitions", "submission-limits", COMPETITION, "--json"]))
    submissions = _run(["competitions", "submissions", COMPETITION, "--csv"])
    leaderboard = _run(["competitions", "leaderboard", COMPETITION, "--show", "--csv"])
    limits_path = os.path.join(out_dir, "kaggle_limits.json")
    with open(limits_path, "w", encoding="utf-8") as fh:
        json.dump(limits, fh, ensure_ascii=False, indent=2)
    with open(os.path.join(out_dir, "kaggle_submissions.csv"), "w", encoding="utf-8") as fh:
        fh.write(submissions)
    with open(os.path.join(out_dir, "kaggle_leaderboard.csv"), "w", encoding="utf-8") as fh:
        fh.write(leaderboard)
    print("wrote UTF-8 snapshots under %s" % out_dir)
    print(json.dumps(limits, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
