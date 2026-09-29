"""Fail closed on a seed band that any live branch already claims or that the cache already holds.

`seed_registry.json` at main is not the whole picture: reservations made on unmerged sibling
branches never reach it, and this repository runs many experiment worktrees at once. Measured
2026-09-25: registering a band after checking only the game cache and this branch's own
`do_not_reuse` list still collided with three cards whose blocks live only on other branches.

Structured reservations are read, not prose: every `{"lo": a, "hi": b}` object, every
`"a-b"` entry in `do_not_reuse`, and every key of a block dict that is itself a band string.
Free text ("0 rows anywhere in 6480-6700") is deliberately ignored, because quoting a
verification range in a note is not a claim on those seeds.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

REGISTRY = "src/agent/experiments/prereg/seed_registry.json"
PENDING_LIST = "replay_catalog/references/seed-bands-consumed-pending.json"
BAND = re.compile(r"^(\d{3,10})-(\d{3,10})$")


def run(*cmd: str) -> str:
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8").stdout


def harvest(node, who, out, path=""):
    """Collect (lo, hi, claimant, where) from a registry value."""
    if isinstance(node, dict):
        lo, hi = node.get("lo"), node.get("hi")
        if isinstance(lo, int) and isinstance(hi, int) and hi >= lo:
            out.append((lo, hi, who, path))
        for key, value in node.items():
            if isinstance(key, str) and BAND.match(key) and not isinstance(value, (int, float)):
                a, b = (int(x) for x in BAND.match(key).groups())
                out.append((a, b, who, f"{path}/{key}"))
            harvest(value, who, out, f"{path}/{key}" if path else str(key))
    elif isinstance(node, list):
        for i, value in enumerate(node):
            if isinstance(value, str) and BAND.match(value):
                a, b = (int(x) for x in BAND.match(value).groups())
                out.append((a, b, who, path or "list"))
            harvest(value, who, out, path)
    return out


def sources(include_refs: bool, include_worktrees: bool):
    if include_refs:
        for ref in run("git", "for-each-ref", "--format=%(refname:short)",
                       "refs/heads", "refs/remotes").split():
            text = subprocess.run(["git", "show", f"{ref}:{REGISTRY}"],
                                  capture_output=True, text=True, encoding="utf-8").stdout
            if text:
                yield ref, text
    if include_worktrees:
        for line in run("git", "worktree", "list", "--porcelain").splitlines():
            if not line.startswith("worktree "):
                continue
            root = Path(line[len("worktree "):])
            path = root / REGISTRY
            if path.exists():
                yield f"worktree:{root.name}", path.read_text(encoding="utf-8", errors="replace")


def cache_rows(lo: int, hi: int, root=None):
    """Count rows already played in the band, or None when no ladder cache is reachable.

    `root` is the checkout the caller asked to read, so `--root X` no longer means "registry from X,
    rows from wherever the environment happens to point".
    """
    import os

    base = Path(root) if root else Path(os.environ.get("KAG_OSS_LADDER_ROOT")
                                        or Path(__file__).resolve().parents[1])
    cache = base / ".research/oss_reproduce_20260921/ladder"
    if not cache.is_dir():
        return None
    hits = 0
    for path in cache.glob("*.json"):
        parts = path.stem.split("__")
        if len(parts) < 3:
            continue
        try:
            seed = int(parts[2])
        except ValueError:
            continue
        if lo <= seed <= hi:
            hits += 1
    return hits


def load_pending(path: Path):
    """Read the band strings out of the pending-consumption list, ignoring its prose.

    That file is a working store written by agents for the operator: it lists bands whose seeds have
    already produced games but that are not in `seed_registry.json` yet, because registering a band
    belongs to the operator. A probe that leaves no ladder rows is invisible to `cache_rows`, so this
    list is the only record those seeds were burned.
    """
    if not Path(path).exists():
        return []
    try:
        doc = json.loads(Path(path).read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return []
    bands = []
    for row in doc.get("bands", []):
        match = BAND.match(str(row.get("band", "")))
        if match:
            bands.append(tuple(int(x) for x in match.groups()))
    return bands


def band_verdict(foreign: int, own: int, strict: bool, played=None, pending_rows=0) -> str:
    """FREE only means no copy anywhere claimed it; a claim by this checkout is its own state.

    Reporting a band this checkout already reserved as plain FREE let a second card in the
    same worktree register an overlapping band, which is the collision this tool exists to stop.

    Measured 2026-09-28: `--strict` used to print the row count and then ignore it, so it reported
    FREE with exit 0 on a band holding 3,078 already-played rows, and the same on an unreachable
    cache ("unknown"). Under `--strict` a band is only free if nothing was played in it, so both of
    those now refuse. Without `--strict` the row count stays informational, as before.

    Measured again 2026-09-29, because that last sentence was the remaining hole: without `--strict`
    the tool printed `FREE | rows already in the ladder cache: 168` and exited 0 on seeds that had
    produced 168 games. Consumed seeds are an observation, not a policy the caller opts into, so
    `SEEDS_ALREADY_PLAYED` and `PENDING_CONSUMED` now refuse either way. `CACHE_UNREADABLE` stays
    `--strict`-only: a missing instrument is not evidence that the band was used.
    """
    if foreign:
        return "BLOCKED"
    if own:
        return "CLAIMED_HERE_ONLY"
    if played:
        return "SEEDS_ALREADY_PLAYED"
    if pending_rows:
        return "PENDING_CONSUMED"
    if strict and played is None:
        return "CACHE_UNREADABLE"
    return "FREE"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--band", action="append", required=True, help="LO-HI, repeatable")
    ap.add_argument("--no-refs", action="store_true", help="skip the 200+ branch refs")
    ap.add_argument("--no-worktrees", action="store_true", help="skip worktree working copies")
    ap.add_argument("--root", type=Path,
                    help="read this checkout's registry only, and count its claims as this checkout's")
    ap.add_argument("--strict", action="store_true",
                    help="exit 3 when the band is already claimed by this checkout, "
                         "for use before registering a new card's band")
    ap.add_argument("--max-span", type=int, default=600,
                    help="ignore reservations wider than this (default 600 seeds)")
    args = ap.parse_args(argv)

    branch = run("git", "rev-parse", "--abbrev-ref", "HEAD").strip()
    mine = {branch, "HEAD", Path(run("git", "rev-parse", "--show-toplevel").strip()).name}
    if args.root:
        mine.add(args.root.name)

    def is_here(owner: str) -> bool:
        return owner in mine or owner == f"origin/{branch}"

    claims: list[tuple[int, int, str, str]] = []
    parsed = 0
    if args.root:
        path = args.root / REGISTRY
        if not path.exists():
            print(f"FAIL-CLOSED: {path} does not exist")
            return 2
        found = [(f"worktree:{args.root.name}", path.read_text(encoding="utf-8"))]
    else:
        found = sources(not args.no_refs, not args.no_worktrees)
    for who, text in found:
        try:
            doc = json.loads(text)
        except json.JSONDecodeError:
            print(f"FAIL-CLOSED: {REGISTRY} is not valid JSON on {who}; "
                  f"an unreadable registry cannot certify a band as free")
            return 2
        parsed += 1
        harvest(doc, who, claims)
    claims = [c for c in claims if c[1] - c[0] <= args.max_span]
    pending = load_pending((args.root or Path(__file__).resolve().parents[1]) / PENDING_LIST)
    print(f"read {parsed} registry copies, {len(claims)} structured reservations; "
          f"{len(pending)} bands listed as consumed and awaiting operator registration; "
          f"this checkout is {sorted(mine)}")

    bad = 0
    own_only = 0
    for spec in args.band:
        match = BAND.match(spec)
        if not match:
            raise SystemExit(f"--band expects LO-HI, got {spec!r}")
        lo, hi = (int(x) for x in match.groups())
        overlapping = [c for c in claims if not (c[1] < lo or c[0] > hi)]
        groups: dict[tuple[int, int, str], list[str]] = {}
        for a, b, who, where in overlapping:
            owner = who[len("worktree:"):] if who.startswith("worktree:") else who
            owners = groups.setdefault((a, b, where), [])
            if owner not in owners:
                owners.append(owner)
        foreign = {k: v for k, v in groups.items() if not all(is_here(o) for o in v)}
        played = cache_rows(lo, hi, args.root)
        burned = [f"{a}-{b}" for (a, b) in pending if not (b < lo or a > hi)]
        verdict = band_verdict(len(foreign), len(groups) - len(foreign), args.strict, played,
                               pending_rows=len(burned))
        print(f"\nband {lo}-{hi}: {verdict} | rows already in the ladder cache: "
              f"{'unknown (set KAG_OSS_LADDER_ROOT)' if played is None else played}")
        for (a, b, where) in sorted(set(groups) - set(foreign)):
            print(f"  registered by this checkout: {a}-{b} at {where}")
        for (a, b, where), owners in sorted(foreign.items()):
            shown = ", ".join(owners[:3]) + (f" (+{len(owners) - 3} more copies)"
                                             if len(owners) > 3 else "")
            print(f"  {a}-{b} at {where}\n      claimed by: {shown}")
        for label in burned:
            print(f"  listed as consumed but not yet registered: {label}"
                  f" (operator action: add to {REGISTRY})")
        if verdict in ("BLOCKED", "CACHE_UNREADABLE", "SEEDS_ALREADY_PLAYED", "PENDING_CONSUMED"):
            bad += 1
        own_only += (not foreign) and bool(groups)
    if bad:
        return 1
    return 3 if (args.strict and own_only) else 0


if __name__ == "__main__":
    sys.exit(main())

