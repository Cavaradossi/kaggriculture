"""Turn the landing audit into a retrieval index for evidence that never reached main.

`tools/decided_card_landing_audit.py` counts decided cards whose preregistration or results are not on
the integration branch. Counting is not enough for a successor working from a clone: they need the
command that gets the artefact back. This walks each unlanded row, finds a ref that actually holds the
path, and writes `git show <ref>:<path>` next to the verdict the card already contributed.

Why it matters: the verdicts themselves are readable in docs/RESEARCH.md and docs/CLOSED_AXES.md, so
the risk is not lost conclusions - it is (a) re-running a settled experiment because nobody can see the
numbers behind it, and (b) not being able to reproduce a claim that is cited with figures.

Usage:
    python tools/unlanded_evidence_index.py [--out replay_catalog/references/unlanded-evidence-index.json]
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools.decided_card_landing_audit import audit  # noqa: E402

DEFAULT_OUT = ROOT / "replay_catalog" / "references" / "unlanded-evidence-index.json"

UNLANDED = ("decided_missing", "decided_evidence_without_registration",
            "decided_registration_without_evidence")


def _holds(ref: str, path: str) -> bool:
    if not path:
        return False
    done = subprocess.run(["git", "-C", str(ROOT), "cat-file", "-e", "%s:%s" % (ref, path)],
                          capture_output=True)
    return done.returncode == 0


def _holder(refs: list[str], path: str) -> str:
    """Prefer a real branch over a remote-tracking ref with the same name."""
    ordered = sorted(refs, key=lambda r: (r.startswith("refs/remotes/"), r))
    for ref in ordered:
        if _holds(ref, path):
            return ref.replace("refs/heads/", "").replace("refs/remotes/", "origin/")
    return ""


def build(report: dict) -> list[dict]:
    rows = []
    for card in report["cards"]:
        if card["state"] not in UNLANDED:
            continue
        parts = []
        for label, path, landed in (("prereg", card.get("prereg", ""), card.get("prereg_landed")),
                                    ("results", card.get("results", ""), card.get("results_landed"))):
            if not path or landed:
                continue
            ref = _holder(card.get("carrying_branches", []), path)
            parts.append({"kind": label, "path": path, "ref": ref,
                          "retrieve": ("git show %s:%s" % (ref, path)) if ref else ""})
        rows.append({"card_id": card["card_id"], "status": card.get("status", ""),
                     "state": card["state"], "artefacts": parts})
    return rows


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--integration", default="main")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args()

    report = audit(ROOT, integration=args.integration, include="all")
    rows = build(report)
    payload = {
        "kind": "unlanded_evidence_retrieval_index",
        "captured_at": datetime.now(timezone.utc).isoformat(),
        "source": "python tools/unlanded_evidence_index.py --integration %s" % args.integration,
        "integration": args.integration,
        "counts": report["counts"],
        "rule": "Verdicts on these cards are already recorded in docs/RESEARCH.md and docs/CLOSED_AXES.md. "
                "What is not on %s is the preregistration and the per-arm artefacts. An empty artefacts "
                "list means the card is missing a registration record rather than a file; a row with an "
                "empty ref means no local or remote ref holds that path, so treat the artefact as gone and "
                "re-measure only if the verdict itself is in doubt." % args.integration,
        "cards": rows,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=1, ensure_ascii=False)
        handle.write("\n")
    unrecoverable = [r["card_id"] for r in rows
                     if r["artefacts"] and all(not a["ref"] for a in r["artefacts"])]
    print("unlanded cards indexed: %d of %d decided; %d of them have an artefact no ref holds"
          % (len(rows), report["decided_cards"], len(unrecoverable)))
    for card in unrecoverable:
        print("  no ref holds it:", card)
    print("wrote", args.out.relative_to(ROOT).as_posix())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
