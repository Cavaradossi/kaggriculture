"""Refuse to distill unless a championship oracle recorded a true gap.

Labels would be counterfactual day-option winners, never replay actions.
"""
from __future__ import annotations

import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESULT_CANDIDATES = [
    os.path.join(ROOT, "src", "agent", "experiments", "results", "championship",
                 "phase2k_oracle.json"),
    os.path.join(ROOT, "src", "agent", "experiments", "results", "championship",
                 "phase2j_oracle.json"),
    os.path.join(ROOT, "src", "agent", "experiments", "results", "championship",
                 "phase2i_oracle.json"),
    os.path.join(ROOT, "src", "agent", "experiments", "results", "championship",
                 "phase2h_oracle.json"),
    os.path.join(ROOT, "src", "agent", "experiments", "results", "championship",
                 "phase2g_oracle.json"),
    os.path.join(ROOT, "src", "agent", "experiments", "results", "championship",
                 "phase2f_oracle.json"),
    os.path.join(ROOT, "src", "agent", "experiments", "results", "championship",
                 "phase2e_oracle.json"),
    os.path.join(ROOT, "src", "agent", "experiments", "results", "championship",
                 "phase2d_oracle.json"),
    os.path.join(ROOT, "src", "agent", "experiments", "results", "championship",
                 "phase2c_oracle.json"),
    os.path.join(ROOT, "src", "agent", "experiments", "results", "championship",
                 "phase2b_oracle.json"),
    os.path.join(ROOT, "src", "agent", "experiments", "results", "championship",
                 "phase2_oracle.json"),
]


def distill_allowed(record):
    if not isinstance(record, dict):
        return False
    if record.get("oracle_gap") is True and record.get("verdict") == "STRICTLY_BETTER":
        return True
    return False


def load_oracle(path=None):
    if path:
        paths = [path]
    else:
        paths = list(RESULT_CANDIDATES)
    for candidate in paths:
        if candidate and os.path.isfile(candidate):
            with open(candidate, encoding="utf-8") as fh:
                rec = json.load(fh)
            rec["_path"] = candidate
            if distill_allowed(rec) or path or candidate.endswith("phase2k_oracle.json"):
                return rec
    return None


def main():
    rec = load_oracle()
    allowed = distill_allowed(rec)
    out = {
        "experiment_id": "CHAMP-P3",
        "distill_allowed": allowed,
        "oracle_path": rec.get("_path") if rec else None,
        "reason": (
            "oracle_gap and STRICTLY_BETTER"
            if allowed
            else "no proven oracle gap; refuse distill (do not imitate a failed planner)"
        ),
    }
    dest = os.path.join(
        ROOT, "src", "agent", "experiments", "results", "championship",
        "phase3_distill.json",
    )
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    with open(dest, "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=2)
        fh.write("\n")
    print(json.dumps(out, indent=2))
    if not allowed:
        sys.exit(2)
    sys.exit(0)


if __name__ == "__main__":
    main()
