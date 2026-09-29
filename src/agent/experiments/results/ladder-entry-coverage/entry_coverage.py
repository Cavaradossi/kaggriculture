"""RESEARCH 4.47: classify every cached ladder row by the callable it actually ran.

`tools/ladder_entry_audit.py audit` already knows, per payload, which callable the platform would run
(the last module-level callable) and what `module.agent` is - 88 of 366 payloads differ. This pass joins
that against the game cache and answers the question the slot decision depends on: were the edges we cite
read on the same behaviour the platform would ship?

Three classes per row: the row records an entry that agrees with the audit, it records one that disagrees,
or it predates the field and cannot be checked. Rows whose payload is not in the audit are reported as
unknown rather than counted as clean. No games are played here; the cache is read as it stands.
"""
import argparse
import ast
import collections
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
CODE_ROOT = HERE.parents[4]
sys.path.insert(0, str(CODE_ROOT))
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except (AttributeError, ValueError):
    pass

AUDIT = CODE_ROOT / "src/agent/experiments/results/ladder-entry-provenance/entry_audit.json"
CACHE = Path("D:/project/kaggriculture/.research/oss_reproduce_20260921/ladder")
ANCHORS = {
    "75fa1c89dde4": "in-slot valve-off",
    "80b97ae30c0f": "base, promotion control (uploaded 56506970)",
    "e9f4024bd018": "nb3 (uploaded 56632891)",
    "20fe549dd457": "in-slot v53 body (uploaded 56646184)",
    "36812d632b18": "challenger v9/3, never uploaded",
    "a46d3f67db60": "melon chassis variant",
    "d84bb60b0547": "melon as played in slot 56575557",
    "98df1455ad92": "population reference",
    "d6565929be52": "v15 market stack",
    "59c38bcb": "canonical of the melon+takeover family",
}


def load_audit():
    doc = json.loads(AUDIT.read_text(encoding="utf-8"))
    positional = {}
    for row in doc["rows"]:
        if row.get("status") == "ok" and row.get("positional_entry"):
            positional[row["payload"]] = row["positional_entry"]
    return doc, positional


def parse_row_name(stem):
    parts = stem.split("__")
    if len(parts) < 4 or not parts[2].isdigit():
        return None
    return parts[0], parts[1], int(parts[2]), parts[3]


def entry_map(row):
    value = row.get("entry")
    if isinstance(value, str):
        try:
            value = ast.literal_eval(value)
        except (SyntaxError, ValueError):
            return None
    return value if isinstance(value, dict) else None


def classify(row, positional):
    """agrees | disagrees | no_field | unknown_payload | error."""
    if row.get("error"):
        return "error_rows"
    entries = entry_map(row)
    if not entries:
        return "rows_without_entry_field"
    payloads = set(entries)
    known = {p for p in payloads if p in positional}
    if not known:
        return "payload_not_audited"
    if len(known) < len(payloads):
        return "payload_not_audited"
    if all(entries[p] == positional[p] for p in known):
        return "entry_agrees_with_positional"
    return "entry_differs_from_positional"


def band_of(seed):
    """Seed bands were allocated in blocks; label the ones the cited edges use."""
    for lo, hi, label in ((17800, 18312, "17800-18312 (4.43 four edges)"),
                          (9700, 9715, "9700-9715 (4.41/4.42)"),
                          (9800, 9999, "9800+ (4.42 rescreen)"),
                          (8300, 8315, "8300-8315 (card 60)"),
                          (9100, 9115, "9100-9115 (card 60 held)"),
                          (6400, 6463, "6400s (card 48/50 era)"),
                          (1650400, 1650415, "1650400-15 (legacy panel)")):
        if lo <= seed <= hi:
            return label
    return "other"


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--cache", type=Path, default=CACHE)
    ap.add_argument("--anchors-only", action="store_true",
                    help="restrict to pairs where both payloads are in ANCHORS")
    ap.add_argument("--out", type=Path, default=HERE / "entry_coverage.json")
    args = ap.parse_args()

    audit_doc, positional = load_audit()
    differing = {row["payload"] for row in audit_doc["differing_from_module_agent"]}
    overall = collections.Counter()
    by_band = collections.defaultdict(collections.Counter)
    anchor_pairs = collections.defaultdict(collections.Counter)
    mismatch_examples = collections.defaultdict(int)
    unaudited_payloads = collections.Counter()
    exposed_pairs = collections.Counter()
    scanned = 0
    exposed = 0
    for path in sorted(args.cache.glob("*.json")):
        parsed = parse_row_name(path.stem)
        if not parsed:
            continue
        left, right, seed, seat = parsed
        if args.anchors_only and not (left in ANCHORS and right in ANCHORS):
            continue
        scanned += 1
        row = json.loads(path.read_text(encoding="utf-8"))
        kind = classify(row, positional)
        overall[kind] += 1
        by_band[band_of(seed)][kind] += 1
        if kind == "payload_not_audited":
            unaudited_payloads["%s|%s" % (left, right)] += 1
        if kind == "rows_without_entry_field" and (left in differing or right in differing):
            exposed += 1
            exposed_pairs["%s|%s" % (left, right)] += 1
        if left in ANCHORS and right in ANCHORS:
            anchor_pairs["%s vs %s" % (left, right)][kind] += 1
        if kind == "entry_differs_from_positional":
            entries = entry_map(row) or {}
            mismatch_examples["%s|%s -> %s" % (left, right,
                                               ",".join("%s=%s" % (k[:12], v) for k, v in sorted(entries.items())))] += 1

    checked = overall["entry_agrees_with_positional"] + overall["entry_differs_from_positional"]
    out = {
        "kind": "research-4.47-ladder-entry-coverage",
        "captured_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source": "python src/agent/experiments/results/ladder-entry-coverage/entry_coverage.py%s"
                  % (" --anchors-only" if args.anchors_only else ""),
        "cache": str(args.cache),
        "rows_scanned": scanned,
        "audit_reference": {"path": str(AUDIT.relative_to(CODE_ROOT)).replace("\\", "/"),
                            "captured_at": audit_doc["captured_at"],
                            "payloads_checked": audit_doc["payloads_checked"],
                            "payloads_with_positional_entry": len(positional)},
        "overall": dict(overall),
        "payloads_differing_per_audit": len(differing),
        "unverifiable_rows_touching_a_differing_payload": exposed,
        "share_of_unverifiable_rows_exposed": (round(exposed / max(1, overall["rows_without_entry_field"]), 4)),
        "exposed_pair_top20": dict(sorted(exposed_pairs.items(), key=lambda kv: -kv[1])[:20]),
        "pairs_with_unaudited_payload": dict(sorted(unaudited_payloads.items(), key=lambda kv: -kv[1])[:20]),
        "share_of_checkable_rows_that_disagree": (
            round(overall["entry_differs_from_positional"] / checked, 4) if checked else None),
        "by_seed_band": {band: dict(counts) for band, counts in sorted(by_band.items())},
        "anchor_pairs": {pair: dict(counts) for pair, counts in sorted(anchor_pairs.items())},
        "disagreement_examples": dict(sorted(mismatch_examples.items(),
                                             key=lambda kv: -kv[1])[:20]),
        "note": "rows_without_entry_field predate commit 0ac2369 (the ladder started recording the callable "
                "it ran there); they are not evidence of a wrong measurement, they are unverifiable, and "
                "mixing them with post-fix rows inside one comparison is the defect recorded in "
                "docs/MODELING.md. payload_not_audited means the audit sweep has no entry for that hash.",
    }
    args.out.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("rows scanned %d" % scanned)
    for key, value in out["overall"].items():
        print("  %-32s %7d  %5.1f%%" % (key, value, 100.0 * value / max(1, scanned)))
    print("of checkable rows, disagreeing: %s" % out["share_of_checkable_rows_that_disagree"])
    print("unverifiable rows whose pair contains a payload known to differ: %d of %d (%s)" % (
        exposed, overall["rows_without_entry_field"], out["share_of_unverifiable_rows_exposed"]))
    print("\nband                                  agrees  differs  no_field  not_audited")
    for band, counts in sorted(out["by_seed_band"].items(), key=lambda kv: -sum(kv[1].values())):
        print("%-36s %7d %8d %9d %11d" % (
            band, counts.get("entry_agrees_with_positional", 0),
            counts.get("entry_differs_from_positional", 0),
            counts.get("rows_without_entry_field", 0), counts.get("payload_not_audited", 0)))
    print("\nwrote", args.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
