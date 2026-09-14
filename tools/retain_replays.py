"""Replay retention: Hot / Warm / Cold tiers (takeover addition: E1).

Implements the three-tier retention from docs/REPLAY_GOVERNANCE.md \u00a7\u5b58\u4e0e\u590d\u6838:

  * Hot  -- latest ``hot_n`` submissions (default 2) by id. Keep raw + catalog
            + lineage + incident episodes. No action.
  * Warm -- the next ``warm_n`` submissions by id. Keep catalog + representative
            / failure episodes + logs. No destructive action.
  * Cold -- everything older. Compress the raw episode files to free working
            disk. Runs ONLY with ``--apply``; by default this is a dry run that
            touches nothing.
  * Uncataloged raw -- always keep. A submission needs a catalog (possibly an
            explicitly partial ``--scope local`` one) before retention may
            classify it as Cold.
  * reference/ -- outside the submission tier rules; compressed only when
            ``--include-reference`` is passed explicitly.

SAFETY: ``--apply`` gzips each Cold episode ``.json`` into a
``.json.gz`` and removes the original inside the validated repo tree; it is
never performed unless ``--apply`` is given, and the tool refuses
to run against a path outside the repo's ``replay/`` tree unless ``--force`` is
passed. Every archive is read back byte-identical before the source is dropped.

Pure logic (``tier_for``, ``plan``) is importable and unit-tested without any
filesystem access.
"""
import argparse
import gzip
import json
import os
import shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _repo_root():
    return ROOT


def list_submission_ids(catalog_root):
    """Return sorted submission-id strings present in the catalog."""
    ids = []
    if not os.path.isdir(catalog_root):
        return ids
    for name in os.listdir(catalog_root):
        if name.endswith(".json"):
            ids.append(name[: -len(".json")])
    return sorted(ids, key=lambda s: int(s) if s.isdigit() else 0, reverse=True)


def tier_for(submission_id, ids, hot_n=2, warm_n=5):
    """Tier for one submission id given the descending-ordered id list."""
    try:
        rank = ids.index(submission_id)
    except ValueError:
        rank = len(ids)  # unknown id -> coldest
    if rank < hot_n:
        return "hot"
    if rank < hot_n + warm_n:
        return "warm"
    return "cold"


def plan(submissions_root, catalog_root, hot_n=2, warm_n=5):
    """Return a list of action dicts, one per submission raw directory found.

    Each dict: {"id", "tier", "raw_dir", "catalog_file", "action", "episodes"}.
    ``action`` is one of "keep" (hot/warm) or "compress" (cold, when --apply).
    """
    ids = list_submission_ids(catalog_root)
    actions = []
    seen = set()
    for sub in sorted(os.listdir(submissions_root)) if os.path.isdir(submissions_root) else []:
        raw_dir = os.path.join(submissions_root, sub)
        if not os.path.isdir(raw_dir) or sub in seen:
            continue
        seen.add(sub)
        catalog_file = os.path.join(catalog_root, sub + ".json")
        tier = tier_for(sub, ids, hot_n=hot_n, warm_n=warm_n)
        episodes_dir = os.path.join(raw_dir, "episodes")
        episodes = []
        if os.path.isdir(episodes_dir):
            episodes = [f for f in os.listdir(episodes_dir)
                        if f.endswith(".json") and not f.endswith(".json.gz")]
        # Fail closed: a raw directory absent from the catalog may be a current
        # latest-two submission that has not yet completed its first sync.  The
        # governance contract protects current observations, and raw must be
        # cataloged before it becomes eligible for Cold compression.
        uncataloged = not os.path.exists(catalog_file)
        action = "keep" if uncataloged or tier in ("hot", "warm") else "compress"
        actions.append({
            "id": sub,
            "tier": tier,
            "raw_dir": raw_dir,
            "catalog_file": catalog_file if not uncataloged else None,
            "action": action,
            "protection_reason": "uncataloged_raw" if uncataloged else None,
            "episodes": episodes,
        })
    # Submissions known only from the catalog (raw missing) still get a row so
    # the operator sees the full retention picture.
    for sid in ids:
        if sid in seen:
            continue
        actions.append({
            "id": sid,
            "tier": tier_for(sid, ids, hot_n=hot_n, warm_n=warm_n),
            "raw_dir": os.path.join(submissions_root, sid),
            "catalog_file": os.path.join(catalog_root, sid + ".json"),
            "action": "missing_raw",
            "episodes": [],
        })
    return actions


def _compress_episodes(raw_dir, dry_run, log):
    """Gzip every episode .json under raw_dir/episodes into .json.gz."""
    episodes_dir = os.path.join(raw_dir, "episodes")
    if not os.path.isdir(episodes_dir):
        return 0
    n = 0
    for f in sorted(os.listdir(episodes_dir)):
        if not f.endswith(".json") or f.endswith(".json.gz"):
            continue
        src = os.path.join(episodes_dir, f)
        dst = src + ".gz"
        if dry_run:
            log("  [dry-run] would gzip %s -> %s" % (src, dst))
            n += 1
            continue
        with open(src, "rb") as fin:
            payload = fin.read()
        with gzip.open(dst, "wb", compresslevel=6) as fout:
            fout.write(payload)
        # Fail closed: never drop the source until the archive reads back byte-identical.
        with gzip.open(dst, "rb") as check:
            if check.read() != payload:
                os.remove(dst)
                raise RuntimeError("gzip round-trip mismatch; source kept: %s" % src)
        os.remove(src)
        log("  gzip %s" % dst)
        n += 1
    return n


def _compress_reference(reference_root, dry_run, log):
    """Gzip episode raw under every reference pool.

    Reference pools are external archives, not submissions, so they have no
    hot/warm/cold lifecycle: once a dated snapshot is frozen its raw is cold by
    definition. They used to sit outside retention entirely, which is why the
    largest single block of raw on disk was never compressed.
    """
    if not os.path.isdir(reference_root):
        return 0
    total = 0
    for name in sorted(os.listdir(reference_root)):
        pool = os.path.join(reference_root, name)
        if not os.path.isdir(pool):
            continue
        n = _compress_episodes(pool, dry_run=dry_run, log=log)
        if n:
            log("[reference] %s: %d episode(s) -> %s"
                % (name, n, "would compress" if dry_run else "compressed"))
        total += n
    return total


def main(argv=None):
    ap = argparse.ArgumentParser(description="Replay Hot/Warm/Cold retention")
    ap.add_argument("--replay-root", default=os.path.join(ROOT, "replay"))
    ap.add_argument("--catalog-root",
                    default=os.path.join(ROOT, "replay_catalog", "submissions"))
    ap.add_argument("--hot-n", type=int, default=2)
    ap.add_argument("--warm-n", type=int, default=5)
    ap.add_argument("--apply", action="store_true",
                    help="Actually compress Cold raw (default: dry-run)")
    ap.add_argument("--force", action="store_true",
                    help="Allow running outside the repo replay/ tree")
    ap.add_argument("--include-reference", action="store_true",
                    help="Also compress raw under every replay/reference/<pool>/episodes/")
    ap.add_argument("--reference-root", default=os.path.join(ROOT, "replay", "reference"),
                    help="Root holding reference pools (used with --include-reference)")
    args = ap.parse_args(argv)

    submissions_root = os.path.join(args.replay_root, "submissions")
    if not args.force:
        real = os.path.realpath(args.replay_root)
        repo = os.path.realpath(os.path.join(ROOT, "replay"))
        try:
            inside = os.path.commonpath([real, repo]) == repo
        except ValueError:
            inside = False
        if not inside:
            ap.error("refusing to run outside %s (use --force)" % repo)

    actions = plan(submissions_root, args.catalog_root,
                   hot_n=args.hot_n, warm_n=args.warm_n)
    summary = {"hot": 0, "warm": 0, "cold": 0, "missing_raw": 0}
    for a in actions:
        summary[a["action"] if a["action"] != "keep" else a["tier"]] = \
            summary.get(a["tier"], 0) + (0 if a["action"] == "keep" else 0)
        summary[a["tier"]] = summary.get(a["tier"], 0) + 1
        suffix = " (uncataloged raw protected)" if a.get("protection_reason") else ""
        print("[%s] %s  (%d episodes)  -> %s%s"
              % (a["tier"].upper(), a["id"], len(a["episodes"]), a["action"], suffix))
        if a["action"] == "compress":
            if args.apply:
                _compress_episodes(a["raw_dir"], dry_run=False, log=print)
            else:
                _compress_episodes(a["raw_dir"], dry_run=True, log=print)
    if args.include_reference:
        n = _compress_reference(args.reference_root, dry_run=not args.apply, log=print)
        summary["reference_episodes"] = n
    print("summary:", json.dumps(summary))
    if not args.apply:
        print("(dry-run: no files were modified; pass --apply to compress Cold raw)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
