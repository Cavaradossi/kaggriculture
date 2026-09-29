"""RESEARCH 4.43 governance step: append every band that docs/RESEARCH.md declared and the cache played, but no claim covers.

Reads the census this card's `seed_band_census.py` produces and appends entries to
`replay_catalog/references/seed-bands-consumed-pending.json`, which exists for exactly this purpose:
"bands that carry rows on disk but are NOT in seed_registry.json; registering them is the operator's action".

This writes the PENDING table only. It never touches `src/agent/experiments/prereg/seed_registry.json`,
because seed-band registration belongs to the operator. Idempotent: a band string already listed is skipped,
so re-running after another panel refreshes nothing but the truly new bands.
"""

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
CODE_ROOT = HERE.parents[4]
PENDING = CODE_ROOT / "replay_catalog/references/seed-bands-consumed-pending.json"
sys.path.insert(0, str(HERE))
from seed_band_census import claimed_seeds, declared_bands, seed_counts  # noqa: E402


def main():
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    seeds = seed_counts()
    claimed = claimed_seeds()
    doc = json.loads(PENDING.read_text(encoding="utf-8"))
    listed = {entry.get("band") for entry in doc["bands"]}
    added = []
    for (lo, hi), where in sorted(declared_bands().items()):
        band = "%d-%d" % (lo, hi)
        inside = [s for s in seeds if lo <= s <= hi]
        if not inside or band in listed:
            continue
        if all(s in claimed for s in inside):
            continue
        added.append({
            "band": band,
            "runs": "declared in docs/RESEARCH.md section(s) %s (line(s) %s) and the cache holds rows for it"
                    % (",".join(where["sections"]), ",".join(str(n) for n in where["lines"])),
            "games": sum(seeds[s] for s in inside),
            "seeds_with_rows": len(inside),
            "pairs": None,
            "note": "machine-derived at %s by seed_band_census/declared_bands: rows counted from the cache "
                    "file names, attribution read from the document rather than recalled" % now,
        })
    if not added:
        print("nothing to add: every declared band with rows is already listed or claimed")
        return 0
    doc["bands"].extend(added)
    doc["captured_at"] = now
    doc["verification_note"] = (doc.get("verification_note", "") +
                                " | %s: appended %d bands that docs/RESEARCH.md declared and the cache played "
                                "but no claim covered." % (now, len(added)))
    PENDING.write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    for entry in added:
        print("append %-22s games %5d  %s" % (
            entry["band"], entry["games"], entry["runs"][:72]))
    print("bands now listed: %d (was %d)" % (len(doc["bands"]), len(doc["bands"]) - len(added)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
