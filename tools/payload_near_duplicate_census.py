"""Find near-duplicate agent payloads before they are bought with games.

sha256 dedupe only catches byte-identical files. Measured 2026-09-30: the local notebook corpus yields
133 payloads whose bytes we do not hold, and at least one of them (`836cbfb63358`) is the already
measured `63dde9e4f73e` with one constant moved (`_CA_MARGIN = -22.0` vs `-15.0`). Rule 9 kills such a
change without a game, and a 64-cluster edge costs 128 games, so the line distance must be computed at
intake time rather than after the runs.

Distance is a multiset symmetric difference over lines: it ignores line endings (a CRLF-only change is
zero) and ignores order (a reordered file is zero). Reordered-but-same-content is a behaviour change
that this instrument will call "no distance"; the caller is expected to have already excluded exact
duplicates by sha256, and a zero distance here means "look at it by hand", never "ship it".
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import pathlib
import sys


KNOB_VARIANT_MAX_LINES = 2
NEAR_VARIANT_MAX_LINES = 8
MODERATE_MAX_LINES = 80


def read_lines(text: str) -> list[str]:
    """Split source into lines with Windows line endings normalised away."""
    return text.replace("\r\n", "\n").replace("\r", "\n").split("\n")


def line_distance(left: list[str], right: list[str]) -> int:
    """Lines present in one file but not the other, counted with multiplicity."""
    a, b = collections.Counter(left), collections.Counter(right)
    return sum((a - b).values()) + sum((b - a).values())


def classify(distance: int, bytes_equal: bool = False) -> str:
    """Label a line distance. Zero distance alone does not prove the bytes are the same.

    Measured 2026-09-30: a mined payload and a held one shared all 7,353 lines in the same order and
    the same last top-level callable, yet differed by 7,352 bytes because one was CRLF. Calling that
    "byte identical" would have hidden the exact line-ending split that has already produced two
    canonicals of one source in this repository.
    """
    if distance == 0:
        return "BYTE_IDENTICAL" if bytes_equal else "SAME_SOURCE_DIFFERENT_BYTES"
    if distance <= KNOB_VARIANT_MAX_LINES:
        return "KNOB_VARIANT"
    if distance <= NEAR_VARIANT_MAX_LINES:
        return "NEAR_VARIANT"
    if distance <= MODERATE_MAX_LINES:
        return "MODERATE"
    return "DISTINCT"


def nearest_held(lines: list[str], held: dict[str, list[str]]) -> tuple[str | None, int]:
    """The held payload closest to these lines, and how far. Ties resolve to the first name seen."""
    best: tuple[str | None, int] = (None, sys.maxsize)
    target = collections.Counter(lines)
    for name, other in held.items():
        if abs(len(other) - len(lines)) > max(60, (best[1] or 0)):
            continue
        rival = collections.Counter(other)
        distance = sum((target - rival).values()) + sum((rival - target).values())
        if distance < best[1]:
            best = (name, distance)
    return best


def digest(path: pathlib.Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_pool(directory: pathlib.Path) -> dict[str, list[str]]:
    return {p.name[:-3]: read_lines(p.read_text(encoding="utf-8", errors="replace"))
            for p in sorted(directory.glob("*.py"))}


def census(new_dir: pathlib.Path, held_dir: pathlib.Path, min_bytes: int) -> list[dict]:
    held = load_pool(held_dir)
    rows = []
    for path in sorted(new_dir.glob("*.py"), key=lambda p: -p.stat().st_size):
        if path.stat().st_size < min_bytes:
            continue
        lines = read_lines(path.read_text(encoding="utf-8", errors="replace"))
        name, distance = nearest_held(lines, held)
        same_bytes = name is not None and digest(path) == digest(held_dir / (name + ".py"))
        rows.append({"payload": path.name[:-3], "bytes": path.stat().st_size, "lines": len(lines),
                     "nearest_held": name, "line_distance": distance,
                     "class": classify(distance, bytes_equal=same_bytes)})
    return rows


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--new-dir", type=pathlib.Path, required=True)
    ap.add_argument("--held-dir", type=pathlib.Path, required=True)
    ap.add_argument("--min-bytes", type=int, default=100_000)
    ap.add_argument("--out", type=pathlib.Path, default=None)
    ap.add_argument("--show", type=int, default=20)
    args = ap.parse_args(argv)

    rows = census(args.new_dir, args.held_dir, args.min_bytes)
    counts = collections.Counter(r["class"] for r in rows)
    print("scanned %d whole payloads (>=%d B) against %d held" %
          (len(rows), args.min_bytes, len(list(args.held_dir.glob('*.py')))))
    for name, count in counts.most_common():
        print("   %-16s %d" % (name, count))
    print("\nclosest %d to something already held:" % args.show)
    for row in sorted(rows, key=lambda r: r["line_distance"])[:args.show]:
        print("   %-14s %7d lines  distance=%-6d %-14s nearest=%s" %
              (row["payload"], row["lines"], row["line_distance"], row["class"], row["nearest_held"]))
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps({"counts": dict(counts), "rows": rows}, indent=1), encoding="utf-8")
        print("\nwrote %s" % args.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
