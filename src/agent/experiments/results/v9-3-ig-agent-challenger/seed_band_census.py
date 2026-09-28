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
import sys
from datetime import datetime, timezone
from pathlib import Path

CODE_ROOT = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(CODE_ROOT))
from tools import oss_ladder  # noqa: E402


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
    """Every seed inside a structured band claim; prose is ignored on purpose, as the checker does."""
    claimed = set()

    def harvest(node):
        if isinstance(node, dict):
            lo, hi = node.get("lo"), node.get("hi")
            if isinstance(lo, int) and isinstance(hi, int) and hi >= lo:
                claimed.update(range(lo, hi + 1))
            for key, value in node.items():
                if isinstance(key, str) and "-" in key and key.split("-")[0].isdigit():
                    try:
                        a, b = (int(x) for x in key.split("-")[:2])
                    except ValueError:
                        a = b = None
                    if a is not None and b is not None and b >= a:
                        claimed.update(range(a, b + 1))
                harvest(value)
        elif isinstance(node, list):
            for item in node:
                if isinstance(item, str) and "-" in item:
                    try:
                        a, b = (int(x) for x in item.split("-")[:2])
                        claimed.update(range(a, b + 1))
                    except ValueError:
                        pass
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


def main():
    seeds = seed_counts()
    claimed = claimed_seeds()
    unclaimed = {s: n for s, n in seeds.items() if s not in claimed}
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
    }
    print("rows %s | seeds %s | covered by claims %s | UNCLAIMED %s" % (
        out["rows_in_cache"], out["seeds_in_cache"], out["seeds_covered_by_claims"],
        out["unclaimed_seeds"]))
    for run in out["unclaimed_runs_of_8_plus_seeds"]:
        print("   %-22s seeds %4d rows %5d" % (run["band"], run["seeds"], run["rows"]))
    target = Path(__file__).with_name("seed_band_census.json")
    target.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("wrote", target)


if __name__ == "__main__":
    main()
