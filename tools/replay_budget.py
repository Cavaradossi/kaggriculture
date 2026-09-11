"""Replay storage budget guard (takeover addition: addresses review point 4).

``replay/`` caches raw Kaggle episode JSON. Each episode is ~32 MB; one
current API window is ~126 episodes ≈ 4 GB. This tool prevents unbounded growth
with three sub-commands:

  report   -- human-readable size breakdown by tier + the largest episodes.
  check    -- exit 2 (and print) when ``replay/`` exceeds --max-gb.
  prune    -- dry-run by default; free space by removing the OLDEST
             already-compressed (``.json.gz``) Cold submission episodes first,
             then (with --allow-raw) gzip-and-remove uncompressed Cold WON
             episodes, keeping LOST episodes. Reference (top-player) raw is
             protected unless --allow-reference-prune.

Safe by construction:
  * Hot/Warm submission raw is NEVER removed.
  * Only ``.json.gz`` archives are removed unless --allow-raw is passed.
  * LOST episodes are kept unless --allow-lose-prune (analysis value).
  * dry-run unless --apply.

The same module exposes :func:`budget_ok` so the sync scripts can refuse a
download that would push ``replay/`` past the quota.
"""
from __future__ import annotations

import argparse
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# One current API window is ~126 episodes * ~32 MB ≈ 4 GB. Latest-two plus
# warm/reference no longer fit in the old 8 GB default.
DEFAULT_BUDGET_GB = 24.0
EPISODE_BYTES_EST = 34_000_000

try:
    from tools.retain_replays import list_submission_ids, tier_for
except ImportError:  # allow running as a bare script too
    sys.path.insert(0, ROOT)
    from tools.retain_replays import list_submission_ids, tier_for


def _repo_root():
    return ROOT


def replay_root_default():
    return os.path.join(ROOT, "replay")


def catalog_root_default():
    return os.path.join(ROOT, "replay_catalog", "submissions")


def _episode_id_from_path(path):
    base = os.path.basename(path)
    # episode-<id>-replay.json[.gz]
    if base.startswith("episode-") and "-replay.json" in base:
        mid = base[len("episode-"): base.index("-replay.json")]
        return mid
    return None


def _episode_outcome(catalog_root, sub_id, episode_id):
    """Return 'won' / 'lost' / 'self_play' / None for one submission episode."""
    cat = os.path.join(catalog_root, f"{sub_id}.json")
    if not os.path.isfile(cat):
        return None
    try:
        doc = json.load(open(cat, encoding="utf-8"))
    except (OSError, ValueError):
        return None
    for e in doc.get("episodes", []):
        if str(e.get("episode_id")) != str(episode_id):
            continue
        if e.get("self_play"):
            return "self_play"
        our = e.get("our_seats") or []
        rewards = e.get("rewards") or []
        if not our or len(rewards) < 2:
            return None
        others = [s for s in range(len(rewards)) if s not in our]
        if not others:
            return None
        return "won" if rewards[our[0]] > rewards[others[0]] else "lost"
    return None


def collect(replay_root, catalog_root, hot_n=2, warm_n=5):
    """Return a list of episode-file dicts across submissions + reference."""
    submissions_root = os.path.join(replay_root, "submissions")
    reference_root = os.path.join(replay_root, "reference")
    ids = list_submission_ids(catalog_root)
    out = []
    # submissions
    if os.path.isdir(submissions_root):
        for sub in sorted(os.listdir(submissions_root)):
            edir = os.path.join(submissions_root, sub, "episodes")
            if not os.path.isdir(edir):
                continue
            tier = tier_for(sub, ids, hot_n=hot_n, warm_n=warm_n)
            for f in sorted(os.listdir(edir)):
                if not (f.endswith(".json") or f.endswith(".json.gz")):
                    continue
                p = os.path.join(edir, f)
                ep_id = _episode_id_from_path(p)
                out.append({
                    "path": p,
                    "size": os.path.getsize(p),
                    "kind": "submission",
                    "tier": tier,
                    "gz": f.endswith(".json.gz"),
                    "sub_id": sub,
                    "episode_id": ep_id,
                    "outcome": (_episode_outcome(catalog_root, sub, ep_id)
                                if ep_id else None),
                })
    # reference (top-player / frozen-pool) -- protected, lowest prune priority
    if os.path.isdir(reference_root):
        for sub in sorted(os.listdir(reference_root)):
            edir = os.path.join(reference_root, sub, "episodes")
            if not os.path.isdir(edir):
                edir = os.path.join(reference_root, sub)
                if not os.path.isdir(edir):
                    continue
            for f in sorted(os.listdir(edir)):
                if not (f.endswith(".json") or f.endswith(".json.gz")):
                    continue
                p = os.path.join(edir, f)
                out.append({
                    "path": p,
                    "size": os.path.getsize(p),
                    "kind": "reference",
                    "tier": "reference",
                    "gz": f.endswith(".json.gz"),
                    "sub_id": sub,
                    "episode_id": _episode_id_from_path(p),
                    "outcome": None,
                })
    return out


def total_bytes(items):
    return sum(i["size"] for i in items)


def budget_ok(replay_root, budget_gb, extra_bytes=0.0):
    """Return (ok, current_gb, msg). Refuses when current+extra exceeds budget."""
    items = collect(replay_root, catalog_root_default())
    cur = total_bytes(items)
    ok = (cur + extra_bytes) <= budget_gb * 1_073_741_824
    msg = ("replay cache %.2f GB (budget %.2f GB, +%.2f GB incoming)"
           % (cur / 1_073_741_824, budget_gb, extra_bytes / 1_073_741_824))
    return ok, cur / 1_073_741_824, msg


def _prune_priority(item, allow_raw, allow_warm, allow_reference, allow_lose):
    """Lower number = prune earlier. None = protected."""
    if item["kind"] == "reference":
        if not allow_reference:
            return None
        return 50 if item["gz"] else 60
    # submission
    if item["tier"] == "hot":
        return None
    if item["tier"] == "warm":
        if not allow_warm:
            return None
        return 30 if item["gz"] else 40
    # cold
    if item["outcome"] == "lost" and not allow_lose:
        return None
    if item["gz"]:
        return 10
    if allow_raw:
        # prefer pruning WON episodes over LOST; self_play kept unless allow_lose
        if item["outcome"] == "self_play":
            return 25
        return 20 if item["outcome"] == "won" else 21
    return None


def prune_plan(items, max_bytes, allow_raw=False, allow_warm=False,
               allow_reference=False, allow_lose=False):
    """Return (ordered_remove_list, freed_bytes)."""
    cand = []
    for it in items:
        pri = _prune_priority(it, allow_raw, allow_warm, allow_reference, allow_lose)
        if pri is None:
            continue
        cand.append((pri, os.path.getmtime(it["path"]), it))
    cand.sort(key=lambda t: (t[0], t[1]))  # lowest priority, then oldest first
    remove = []
    freed = 0
    for pri, _, it in cand:
        if total_bytes(items) - freed <= max_bytes:
            break
        remove.append(it)
        freed += it["size"]
    return remove, freed


def _fmt_gb(b):
    return "%.2f GB" % (b / 1_073_741_824)


def report(items):
    by_tier = {}
    for it in items:
        key = (it["kind"], it["tier"])
        by_tier.setdefault(key, [0, 0])
        by_tier[key][0] += 1
        by_tier[key][1] += it["size"]
    print("=== replay/ storage report ===")
    print("total: %d files, %s" % (len(items), _fmt_gb(total_bytes(items))))
    print("-- by class/tier --")
    for (kind, tier) in sorted(by_tier):
        n, b = by_tier[(kind, tier)]
        print("  %-10s %-9s %4d files  %s" % (kind, tier, n, _fmt_gb(b)))
    print("-- 12 largest episodes --")
    for it in sorted(items, key=lambda x: -x["size"])[:12]:
        print("  %s  %s" % (_fmt_gb(it["size"]),
                            os.path.relpath(it["path"], ROOT)))


def main(argv=None):
    ap = argparse.ArgumentParser(description="Replay storage budget guard")
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--replay-root", default=replay_root_default())
    common.add_argument("--catalog-root", default=catalog_root_default())
    common.add_argument("--hot-n", type=int, default=2)
    common.add_argument("--warm-n", type=int, default=5)
    common.add_argument("--max-gb", type=float, default=DEFAULT_BUDGET_GB,
                        help="Quota for replay/ (default %.0f GB)" % DEFAULT_BUDGET_GB)
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("report", parents=[common]).set_defaults(func="report")
    sub.add_parser("check", parents=[common]).set_defaults(func="check")

    p = sub.add_parser("prune", parents=[common])
    p.set_defaults(func="prune")
    p.add_argument("--apply", action="store_true")
    p.add_argument("--allow-raw", action="store_true",
                   help="Also gzip-and-remove uncompressed Cold WON episodes")
    p.add_argument("--allow-warm", action="store_true",
                   help="Also prune Warm tier archives")
    p.add_argument("--allow-reference", action="store_true",
                   help="Also prune reference (top-player) archives")
    p.add_argument("--allow-lose", action="store_true",
                   help="Also prune LOST episodes (discouraged)")

    args = ap.parse_args(argv)
    items = collect(args.replay_root, args.catalog_root,
                    hot_n=args.hot_n, warm_n=args.warm_n)

    if args.func == "report":
        report(items)
        return 0

    if args.func == "check":
        cur = total_bytes(items)
        over = cur > args.max_gb * 1_073_741_824
        print("%s %s (budget %s) -> %s"
              % ("OVER" if over else "OK", _fmt_gb(cur),
                 _fmt_gb(args.max_gb * 1_073_741_824),
                 "REFUSE new downloads" if over else "ok"))
        return 2 if over else 0

    if args.func == "prune":
        max_bytes = args.max_gb * 1_073_741_824
        remove, freed = prune_plan(
            items, max_bytes,
            allow_raw=args.allow_raw, allow_warm=args.allow_warm,
            allow_reference=args.allow_reference, allow_lose=args.allow_lose)
        cur = total_bytes(items)
        print("current %s, budget %s, would free %s (%d files)"
              % (_fmt_gb(cur), _fmt_gb(max_bytes), _fmt_gb(freed), len(remove)))
        for it in remove:
            rel = os.path.relpath(it["path"], ROOT)
            tag = "%s/%s/%s" % (it["kind"], it["tier"], it["outcome"] or "-")
            if args.apply:
                if it["gz"]:
                    os.remove(it["path"])
                else:
                    # gzip-then-remove to actually reclaim space
                    import gzip
                    import shutil
                    dst = it["path"] + ".gz"
                    with open(it["path"], "rb") as fin, gzip.open(dst, "wb") as fout:
                        shutil.copyfileobj(fin, fout)
                    os.remove(it["path"])
                print("  REMOVED %s  [%s]" % (rel, tag))
            else:
                print("  would remove %s  [%s]" % (rel, tag))
        if not args.apply:
            print("(dry-run: pass --apply to execute)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
