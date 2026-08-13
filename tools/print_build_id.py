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

from src.agent.build_id import VERSION, _sha8_of_file, _tree_hash  # noqa: E402
try:
    sha = subprocess.check_output(["git", "rev-parse", "--short", "HEAD"],
                                  cwd=ROOT).decode().strip()
    dirty = subprocess.check_output(["git", "status", "--porcelain"],
                                    cwd=ROOT).decode().strip()
    vcs7 = sha + ("-dirty" if dirty else "")
except Exception:
    vcs7 = "t" + _tree_hash(os.path.join(ROOT, "src"), 7)
caps8 = _sha8_of_file(os.path.join(ROOT, "src", "agent", "params", "caps.json"))
ledger8 = _tree_hash(os.path.join(ROOT, "src", "agent", "ledger"), 8)
budget8 = _sha8_of_file(os.path.join(ROOT, "src", "agent", "params", "budget.json"))
strategy8 = _sha8_of_file(os.path.join(ROOT, "src", "agent", "params", "strategy.json"))
print(f"{VERSION}+{vcs7}.{caps8}.{ledger8}.{budget8}.{strategy8}")
