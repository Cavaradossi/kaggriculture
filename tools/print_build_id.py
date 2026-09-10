"""Offline helper: print the real git-SHA BUILD_ID for SUBMISSIONS.md records.

Run with the project .venv active. NOT shipped in the submission (keeps the
ONLINE path free of subprocess per §4).
"""
import os
import subprocess
import sys

# SUBMIT_CHECKLIST item 1 runs this as `python tools/print_build_id.py`, which puts
# tools/ on sys.path -- not the repo root -- so `src` would not resolve.
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import hashlib
try:
    sha = subprocess.check_output(["git", "rev-parse", "--short", "HEAD"],
                                  cwd=ROOT).decode().strip()
    dirty = subprocess.check_output(["git", "status", "--porcelain"],
                                    cwd=ROOT).decode().strip()
    vcs7 = sha + ("-dirty" if dirty else "")
except Exception:
    vcs7 = "unknown"
with open(os.path.join(ROOT, "main.py"), "rb") as source:
    source_hash = hashlib.sha256(source.read()).hexdigest()
print(f"oss0909+{vcs7}.sha256:{source_hash}")
