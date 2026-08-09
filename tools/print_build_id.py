"""Offline helper: print the real git-SHA BUILD_ID for SUBMISSIONS.md records.

Run with the project .venv active. NOT shipped in the submission (keeps the
ONLINE path free of subprocess per §4).
"""
import subprocess, os
from src.agent.build_id import _sha8_of_file, _tree_hash

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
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
print(f"0.1+{vcs7}.{caps8}.{ledger8}.{budget8}")
