"""Gate the citability of external evidence committed under replay_catalog/references/.

AGENTS.md rule 1 says an external observation under `replay_catalog/references/` must carry
`captured_at`, `source` and `kind`, and that evidence missing any of them must not be cited.
Until now nothing enforced it: `tools/audit_open_source.py` validates one file at a time and is only
ever pointed at OSS inventories, while `tools/replay_catalog.py audit` checks raw replay presence and
re-derives episode hashes but never looks at provenance fields. In practice the freshest top-tier pool
carried no `source` at all and was still cited, which is how a stale opponent pool leaks into a
decision.

This tool owns a single reviewed list, `replay_catalog/external-evidence.json`, whose rows declare a
file as external evidence and say whether it is citable. The gate cross-checks each row against the
actual JSON bytes, so the list cannot quietly drift into claiming provenance the file does not have.
Files classified as external but missing from the list are violations too, which is what stops a new
capture from landing uncited-but-citable. A file is classified external on either of two signals: its
name starts with a known external prefix, or the file itself carries the `captured_at` + `source` +
`kind` triple. The name-only rule was fail-open, because a capture could simply be named something the
prefix list does not mention.

Internal readouts (our own screens and diagnostics) are out of scope for this gate: rule 1 is about
external observations. Classifying a file as internal is now a claim a reviewer must make in the open,
either through an internal-band suffix (`-screen`, `-census`, `-train`, ...) or through a
`not_evidence_reason` on the row, which covers both a file that is not an observation at all and
an external capture that is not citable as evidence. The gate refuses an empty reason.

Run:  python tools/provenance_gate.py --check
      python tools/provenance_gate.py --seed   # rebuild the list from current bytes (review it)
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REFERENCES = ROOT / "replay_catalog" / "references"
LIST_PATH = ROOT / "replay_catalog" / "external-evidence.json"

REQUIRED_FIELDS = ("captured_at", "source", "kind")

# A file is external when it records something observed outside this repository: a Kaggle CLI or
# page reading, a pulled kernel, an opponent replay, or an authored claim by someone else.
EXTERNAL_PATTERN = re.compile(
    r"^(oss[-.]|insight-|leaderboard-|top-|top1|leaders-|stable-top50|onlyfarms-|submission[-5]"
    r"|submissions-|frozen-pool|own-submission|v53-weedlag|v46-recent5|v46-pipe7|live-gap"
    r"|top-tier|teacher-|opponent-|external-)",
    re.IGNORECASE,
)


INTERNAL_MARKER = re.compile(
    r"[-_](train|validation|val|holdout|screen|census|sweep|diagnostics?|review)$", re.IGNORECASE)


def classify_external(names, payloads=None):
    """Split tracked reference filenames into external evidence and everything else.

    A name matching an internal split or readout (`-train`, `-screen`, `-census`, ...) is not
    external evidence even when it starts with `top-` or `oss-`: those suffixes mark a band we
    allocated ourselves, and rule 1 governs observations taken from outside this repository.

    The name alone was fail-open. Captures whose file names do not start with a listed prefix
    (`live_slot_strength_panel_...`, `56575557-slot-pair-local-matrix-...`) were classified internal,
    so a new external observation could land with no declaration and no citation check, which is
    exactly how a stale opponent pool leaks into a decision. A file that carries the rule-1 triple
    itself is an external observation by definition, so that is the second signal.
    """
    stem = lambda n: n[:-5] if n.endswith(".json") else n

    def is_observation(name):
        if payloads is None:
            return not missing_fields(read_payload(REFERENCES / name))
        return not missing_fields(payloads.get(name))

    external = sorted(n for n in names
                      if (EXTERNAL_PATTERN.match(n) or is_observation(n))
                      and not INTERNAL_MARKER.search(stem(n)))
    return external, sorted(n for n in names if n not in external)


def read_payload(path):
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as exc:
        return {"__unreadable__": str(exc)}


def missing_fields(payload):
    """Which provenance fields are absent, treating a non-dict or empty value as missing."""
    if not isinstance(payload, dict):
        return list(REQUIRED_FIELDS)
    return [name for name in REQUIRED_FIELDS if not payload.get(name)]


def build_list():
    """Rebuild every row from the files as they are on disk right now.

    A reviewer's `not_evidence_reason` survives, refreshed against the current bytes: --seed is also
    the command run after adding a capture, and silently dropping that judgement would turn a stated
    decision back into an automatic `citable: true`.
    """
    kept = {}
    if LIST_PATH.is_file():
        for row in json.loads(LIST_PATH.read_text(encoding="utf-8-sig")).get("evidence", []):
            if row.get("not_evidence_reason"):
                kept[row["path"]] = row
    names = sorted(p.name for p in REFERENCES.glob("*.json"))
    external, _other = classify_external(names)
    rows = []
    for name in external:
        rel = "replay_catalog/references/%s" % name
        payload = read_payload(REFERENCES / name)
        gone = missing_fields(payload)
        if payload.get("__unreadable__"):
            gone = list(REQUIRED_FIELDS)
        if rel in kept:
            row = dict(kept[rel])
            row["citable"] = False
            rows.append(row)
            continue
        row = {
            "path": rel,
            "citable": not gone,
        }
        if gone:
            row["missing_fields"] = gone
            row["why_not_citable"] = (
                "captured_at/source/kind incomplete, so AGENTS.md rule 1 forbids citing it; "
                "keep as an archive anchor and re-capture before any use")
        else:
            row["captured_at"] = payload["captured_at"]
            row["kind"] = payload["kind"]
        rows.append(row)
    return {
        "schema_version": 1,
        "owner": "the research-state maintainer; same carrier as replay_catalog/references/",
        "responsibility": ("declares which tracked reference files are external evidence and whether "
                           "each may be cited"),
        "update_trigger": ("every commit that adds, replaces or repairs a file under "
                           "replay_catalog/references/"),
        "retire_when": ("every row is citable and the external classifier covers the whole directory, "
                        "or the catalog moves to per-file provenance headers"),
        "rule": ("citable=true requires captured_at + source + kind in the file itself; the gate "
                 "re-reads the bytes rather than trusting this row"),
        "evidence": rows,
    }


def check():
    """Return violations. Empty list means the citability claims match the files."""
    if not LIST_PATH.is_file():
        return ["%s is missing; run tools/provenance_gate.py --seed" % LIST_PATH.name]
    listed = json.loads(LIST_PATH.read_text(encoding="utf-8-sig"))
    rows = {row["path"]: row for row in listed.get("evidence", [])}
    problems = []

    names = sorted(p.name for p in REFERENCES.glob("*.json"))
    external, _ = classify_external(names)
    for name in external:
        rel = "replay_catalog/references/%s" % name
        if rel not in rows:
            problems.append("%s looks like external evidence but is not declared in %s"
                            % (rel, LIST_PATH.name))

    for rel, row in sorted(rows.items()):
        path = ROOT / rel
        if not path.is_file():
            problems.append("%s is declared in %s but no longer exists" % (rel, LIST_PATH.name))
            continue
        if "not_evidence_reason" in row:
            # A reviewer's claim that the file is not an observation at all (our own registry that
            # happens to use the same key names). The gate cannot verify that from bytes, so it
            # requires the reason to be stated and stops treating the file as citable evidence.
            if not str(row["not_evidence_reason"] or "").strip():
                problems.append("%s is declared not evidence but carries an empty not_evidence_reason"
                                % rel)
            continue
        gone = missing_fields(read_payload(path))
        if row.get("citable") and gone:
            problems.append("%s is declared citable but the file lacks %s" % (rel, ", ".join(gone)))
        if not row.get("citable"):
            missing_claims = [f for f in ("missing_fields", "why_not_citable") if not row.get(f)]
            if missing_claims:
                problems.append("%s is marked uncitable but its row lacks %s"
                                % (rel, ", ".join(missing_claims)))
            if not gone:
                problems.append("%s now satisfies captured_at/source/kind; cite it properly or drop "
                                "the row instead of leaving it declared uncitable" % rel)
    return problems


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed", action="store_true", help="write the list from current bytes")
    parser.add_argument("--check", action="store_true", help="exit 1 on any citability violation")
    parser.add_argument("--report", action="store_true", help="print citable / uncitable counts")
    args = parser.parse_args()

    if args.seed:
        listed = build_list()
        with LIST_PATH.open("w", encoding="utf-8") as handle:
            json.dump(listed, handle, indent=1, ensure_ascii=False)
            handle.write("\n")
        print("seeded %s rows into %s" % (len(listed["evidence"]), LIST_PATH.name))
        return 0

    listed = json.loads(LIST_PATH.read_text(encoding="utf-8-sig")) if LIST_PATH.is_file() else None
    if args.report and listed:
        citable = [r for r in listed["evidence"] if r.get("citable")]
        print("declared external evidence: %d rows, citable %d, uncitable %d"
              % (len(listed["evidence"]), len(citable), len(listed["evidence"]) - len(citable)))
        for row in listed["evidence"]:
            if row.get("citable"):
                continue
            # An uncitable row carries one of two shapes: it is missing the provenance fields, or a
            # reviewer wrote down why it is not evidence at all. `--report` used to read only the
            # first shape and raised KeyError on the six rows carrying `not_evidence_reason`.
            if row.get("missing_fields"):
                why = "missing=%s" % ",".join(row["missing_fields"])
            else:
                why = "reason=%s" % str(row.get("not_evidence_reason")
                                        or row.get("why_not_citable") or "(none stated)")
            print("  UNCITABLE %s  %s" % (row["path"], why))
        return 0

    problems = check()
    if problems:
        print("PROVENANCE GATE FAILED")
        for problem in problems:
            print("  -", problem)
        return 1
    print("PROVENANCE GATE OK: %d declared external rows, citability matches the files"
          % (0 if not listed else len(listed["evidence"])))
    return 0


if __name__ == "__main__":
    sys.exit(main())
