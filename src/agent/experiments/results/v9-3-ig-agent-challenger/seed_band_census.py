"""RESEARCH 4.43 band-registration census: which seeds does the cache actually hold, and does any claim cover them?

Why this exists: `docs/HANDOVER.md` and the card discipline say a band's status comes from walking the
cache, but nobody had measured how far the written claims are from that walk. `tools/check_seed_band_free.py`
answers "is this band free" for one band at a time; it never reports the reverse view, so a card could read
the registry, see a short list, and conclude the cache is mostly untouched.

Read-only: it counts file names in the ladder cache and intersects them with the band claims in
`src/agent/experiments/prereg/seed_registry.json` plus `replay_catalog/references/seed-bands-consumed-pending.json`.
It writes one JSON next to itself and registers nothing.
"""

import collections
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

CODE_ROOT = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(CODE_ROOT))
from tools import oss_ladder  # noqa: E402

BAND = re.compile(r"^\d{3,10}-\d{3,10}$")


def seed_counts():
    counts = collections.Counter()
    for path in oss_ladder.CACHE.glob("*.json"):
        parts = path.stem.split("__")
        if len(parts) < 3:
            continue
        try:
            counts[int(parts[2])] += 1
        except ValueError:
            continue
    return counts


def claimed_seeds():
    """Every seed inside a structured band claim; prose is ignored on purpose, as the checker does.

    Three shapes occur in these two files: a `{"lo": a, "hi": b}` object, a band string used as a dict
    KEY, and a band string used as the VALUE of a `band` field (that is how the pending table stores its
    rows). The last one was invisible to the first version of this census, which is why it reported only
    129 covered seeds; `docs/HANDOVER.md` also states that the band checker itself reads only registry
    copies, so the pending table has never been an enforceable claim, only a note for the operator.
    """
    claimed = set()

    def harvest(node):
        if isinstance(node, dict):
            lo, hi = node.get("lo"), node.get("hi")
            if isinstance(lo, int) and isinstance(hi, int) and hi >= lo:
                claimed.update(range(lo, hi + 1))
            value = node.get("band")
            if isinstance(value, str) and BAND.match(value.strip()):
                a, b = (int(x) for x in value.strip().split("-"))
                claimed.update(range(min(a, b), max(a, b) + 1))
            for key, item in node.items():
                if isinstance(key, str) and BAND.match(key):
                    a, b = (int(x) for x in key.split("-"))
                    claimed.update(range(min(a, b), max(a, b) + 1))
                harvest(item)
        elif isinstance(node, list):
            for item in node:
                if isinstance(item, str) and BAND.match(item.strip()):
                    a, b = (int(x) for x in item.strip().split("-"))
                    claimed.update(range(min(a, b), max(a, b) + 1))
                harvest(item)

    for path in (CODE_ROOT / "src/agent/experiments/prereg/seed_registry.json",
                 CODE_ROOT / "replay_catalog/references/seed-bands-consumed-pending.json"):
        if path.is_file():
            harvest(json.loads(path.read_text(encoding="utf-8")))
    return claimed


def contiguous(seeds_map):
    runs, cur = [], None
    for seed in sorted(seeds_map):
        if cur and seed == cur[1] + 1:
            cur[1] = seed
            cur[2] += seeds_map[seed]
        else:
            cur = [seed, seed, seeds_map[seed]]
            runs.append(cur)
    return runs


def declared_bands():
    """Band strings written in docs/RESEARCH.md, each attributed to the section that wrote it.

    Attribution comes from the document, not from memory: the section heading is the nearest `### 4.x`
    above the mention. A card that declares a band in its brief and then plays it is exactly the claim
    the registry should have; 38 of those had rows on disk and no claim at all when this was first run.
    """
    text = (CODE_ROOT / "docs/RESEARCH.md").read_text(encoding="utf-8").splitlines()
    section = "preamble"
    found = {}
    for number, line in enumerate(text, 1):
        if line.startswith("### "):
            section = line[4:].split(" ")[0].strip()
        for match in re.finditer(r"(?<![0-9-])(\d{3,10})-(\d{3,10})(?![0-9])", line):
            lo, hi = int(match.group(1)), int(match.group(2))
            if hi < lo:
                continue
            found.setdefault((lo, hi), {"sections": [], "lines": []})
            if section not in found[(lo, hi)]["sections"]:
                found[(lo, hi)]["sections"].append(section)
            if len(found[(lo, hi)]["lines"]) < 3:
                found[(lo, hi)]["lines"].append(number)
    return found


def main():
    seeds = seed_counts()
    claimed = claimed_seeds()
    unclaimed = {s: n for s, n in seeds.items() if s not in claimed}
    declaration_rows = []
    for (lo, hi), where in sorted(declared_bands().items()):
        inside = [s for s in seeds if lo <= s <= hi]
        if not inside:
            continue
        declaration_rows.append({
            "band": "%d-%d" % (lo, hi),
            "sections": where["sections"],
            "declared_on_lines": where["lines"],
            "seeds_with_rows": len(inside),
            "rows": sum(seeds[s] for s in inside),
            "unclaimed_seeds": sum(1 for s in inside if s not in claimed),
        })
    out = {
        "kind": "research-4.43-seed-band-consumption-census",
        "captured_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source": "python src/agent/experiments/results/v9-3-ig-agent-challenger/seed_band_census.py",
        "cache_root": str(oss_ladder.CACHE),
        "rows_in_cache": sum(seeds.values()),
        "seeds_in_cache": len(seeds),
        "seeds_covered_by_claims": len(claimed & set(seeds)),
        "unclaimed_seeds": len(unclaimed),
        "unclaimed_runs_of_8_plus_seeds": [
            {"band": "%d-%d" % (lo, hi), "seeds": hi - lo + 1, "rows": rows}
            for lo, hi, rows in sorted(contiguous(unclaimed)) if hi - lo + 1 >= 8],
        "declared_bands_with_rows_and_no_claim": [
            d for d in declaration_rows if d["unclaimed_seeds"]],
    }
    print("rows %s | seeds %s | covered by claims %s | UNCLAIMED %s" % (
        out["rows_in_cache"], out["seeds_in_cache"], out["seeds_covered_by_claims"],
        out["unclaimed_seeds"]))
    print("bands declared in docs/RESEARCH.md, played, and unclaimed: %d of %d declared-with-rows" % (
        len(out["declared_bands_with_rows_and_no_claim"]), len(declaration_rows)))
    for d in out["declared_bands_with_rows_and_no_claim"]:
        print("   %-22s rows %5d sections %s" % (d["band"], d["rows"], ",".join(d["sections"])))
    for run in out["unclaimed_runs_of_8_plus_seeds"]:
        print("   %-22s seeds %4d rows %5d" % (run["band"], run["seeds"], run["rows"]))
    target = Path(__file__).with_name("seed_band_census.json")
    target.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("wrote", target)


if __name__ == "__main__":
    main()
