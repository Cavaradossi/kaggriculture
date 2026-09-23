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
capture from landing uncited-but-citable.

Internal readouts (our own screens and diagnostics) are out of scope for this gate: rule 1 is about
external observations. Classifying a file as internal is a claim made in the list's `why` column, not
something this tool can verify from bytes.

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

# A filename prefix cannot anticipate how a capture gets named, so the bytes themselves get a
# vote: an outside observation usually records the command or URL it came from.
EXTERNAL_SOURCE = re.compile(
    r"kaggle|https?://|\bcurl\b|\bwget\b|git\s+clone|kernel", re.IGNORECASE)


def source_is_external(payload):
    """True when a file's own provenance fields record an observation taken outside this repo."""
    if not isinstance(payload, dict):
        return False
    return any(isinstance(payload.get(field), str) and EXTERNAL_SOURCE.search(payload[field])
               for field in ("source", "kind"))


def classify_external(names):
    """Split tracked reference filenames into external evidence and everything else.

    A name matching an internal split or readout (`-train`, `-screen`, `-census`, ...) is not
    external evidence even when it starts with `top-` or `oss-`: those suffixes mark a band we
    allocated ourselves, and rule 1 governs observations taken from outside this repository.

    Measured 2026-09-23: a prefix list alone also misses an outside observation that simply has no
    known prefix, which is how the Kaggle slot reads named `live-slot-state-*`, `episode-window-*`
    and `artifact-recoverability-*` sat outside this gate while being cited in docs/RESEARCH.md.
    Such a file is external when its own `source` or `kind` records the command or URL it came from.
    """
    stem = lambda n: n[:-5] if n.endswith(".json") else n

    def looks_external(name):
        if INTERNAL_MARKER.search(stem(name)):
            return False
        return bool(EXTERNAL_PATTERN.match(name)) or source_is_external(
            read_payload(REFERENCES / name))

    external = sorted(n for n in names if looks_external(n))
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
    """Rebuild every row from the files as they are on disk right now."""
    names = sorted(p.name for p in REFERENCES.glob("*.json"))
    external, _other = classify_external(names)
    rows = []
    for name in external:
        payload = read_payload(REFERENCES / name)
        gone = missing_fields(payload)
        if payload.get("__unreadable__"):
            gone = list(REQUIRED_FIELDS)
        row = {
            "path": "replay_catalog/references/%s" % name,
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
            if not row.get("citable"):
                print("  UNCITABLE %s  missing=%s" % (row["path"], ",".join(row["missing_fields"])))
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
