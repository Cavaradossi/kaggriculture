"""Dump the competition's full published-kernel population as one dated artifact.

The recruitment card's census asked for a single page per sort and reported a released-pool
ceiling over the 58 authors that surfaced; the competition actually lists 618 kernels by 252
authors. The paging lives in ``tools/top_tier_kernel_census.exhaustive_listing`` so the census
and this dump cannot drift apart, and a listing that will not exhaust raises instead of
reporting a ceiling over a quarter of the pool.
"""
import argparse
import datetime
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.top_tier_kernel_census import LISTING_SORTS, exhaustive_listing  # noqa: E402


def build_document(page_size, sorts, max_pages):
    listings, coverage = exhaustive_listing(page_size, sorts=sorts, max_pages=max_pages)
    merged = {}
    for rows in listings.values():
        for row in rows:
            merged.setdefault(row["ref"], row)
    return {
        "kind": "competition_kernel_listing_exhaustive",
        "captured_at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
        "source": ("tools.top_tier_kernel_census.exhaustive_listing(page_size=%d, sorts=%r)"
                   % (page_size, list(sorts))),
        "competition": "kaggriculture",
        "per_sort": coverage,
        "unique_kernel_count": len(merged),
        "unique_author_count": len({ref.split("/")[0] for ref in merged}),
        "kernels": sorted(merged.values(), key=lambda row: row["ref"]),
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True)
    parser.add_argument("--page-size", type=int, default=100)
    parser.add_argument("--sort", action="append", dest="sorts", default=list(LISTING_SORTS))
    parser.add_argument("--max-pages", type=int, default=40)
    args = parser.parse_args(argv)

    document = build_document(args.page_size, args.sorts, args.max_pages)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(document, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("kernels %d, authors %d, per-sort %s -> %s"
          % (document["unique_kernel_count"], document["unique_author_count"],
             document["per_sort"], out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
