"""Join published kernels against the local payload store by CONTENT HASH.

`tools/top_tier_kernel_census.py` answers "do we already hold this kernel" from a name hint, and a
name hint is not identity here: staged payloads are named by their own sha256, so a kernel we have
held for days can be reported as absent. Measured 2026-09-28: the census printed six `false` hints
for aurax7 while five of its payloads had been in the store since 2026-09-24 13:55. This tool pulls
each notebook, extracts the agent file with the repository's own extractor, hashes the bytes, and
looks that hash up in the payload store. Every requested ref must come back with a verdict, or the
run fails closed instead of printing a smaller answer as if it were the whole one.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(os.environ.get("KAG_OSS_LADDER_ROOT") or Path(__file__).resolve().parents[1])
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tools.open_source_lineage_ingest import (  # noqa: E402
    extract_notebook,
    find_notebook,
    pull_source,
    sha256_file,
)

DEFAULT_STORE = ROOT / ".research/oss_reproduce_20260921/payloads"
VERDICTS = ("HELD_BY_HASH", "MISSING_LOADABLE_AGENT", "NO_LOADABLE_AGENT", "PULL_ERROR")


def store_index(store: Path) -> dict:
    """sha256 of every staged payload, mapped to the file that carries it."""
    index = {}
    if not store.is_dir():
        return index
    for path in sorted(store.glob("*.py")):
        index[hashlib.sha256(path.read_bytes()).hexdigest()] = path.name
    return index


def authors_from_census(census: dict, max_rank: int) -> list:
    """Publishing authors inside the rank window, best rank first."""
    entries = census["released_pool_ceiling"]["publishing_authors_inside_band"]
    picked = [e for e in entries if int(e["best_rank"]) <= max_rank]
    return sorted(picked, key=lambda e: int(e["best_rank"]))


def stage_agent(main_path: Path, sha: str, store: Path) -> dict:
    """Write an unheld agent into the payload store under its own hash and prove the name matches.

    The store is content-addressed, and 63 of 249 staged payloads have turned out to be named
    something other than their own bytes (docs/ROUTE.md section 1). Naming without checking would
    hand the ladder a label that lies, so the write verifies the stem against the file it wrote.
    """
    target = store / ("%s.py" % sha[:12])
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(main_path.read_bytes())
    written = hashlib.sha256(target.read_bytes()).hexdigest()
    if written != sha or target.stem != written[:12]:
        target.unlink(missing_ok=True)
        raise SystemExit("staged payload name does not match its bytes: %s" % ref_name(target))
    return {"staged_as": target.name, "staged_bytes": target.stat().st_size}


def ref_name(path: Path) -> str:
    return path.name


def judge(ref: str, pull_root: Path, index: dict, store: Path = None) -> dict:
    pull = pull_source(ref, pull_root)
    if pull["returncode"] != 0:
        return {"ref": ref, "verdict": "PULL_ERROR", "stderr_tail": pull["stderr"][:200]}
    notebook = find_notebook(pull["destination"])
    workdir = Path(tempfile.mkdtemp(prefix="join-", dir=pull_root))
    if notebook is None:
        # Script-type kernels (`kernelType: script`) come down as a single .py, not a notebook.
        # Measured 2026-09-28: five evelyn3976 refs were reported PULL_ERROR for exactly this reason
        # while `kernels pull` downloaded them without complaint.
        scripts = sorted(p for p in Path(pull["destination"]).glob("*.py"))
        if len(scripts) != 1:
            workdir.rmdir()
            return {"ref": ref, "verdict": "PULL_ERROR", "note": "no notebook and no single script"}
        agent = workdir / "main.py"
        agent.write_bytes(scripts[0].read_bytes())
        return verdict_for(ref, workdir, agent, index, extracted={"main.py": "script"}, store=store)
    extracted = extract_notebook(notebook, workdir)
    return verdict_for(ref, workdir, workdir / "main.py", index, extracted, store=store)


def verdict_for(ref: str, workdir: Path, main_path: Path, index: dict, extracted: dict,
                store: Path = None) -> dict:
    try:
        if "main.py" not in extracted or not main_path.is_file():
            return {"ref": ref, "verdict": "NO_LOADABLE_AGENT"}
        sha = sha256_file(main_path)
        sidecars = sorted(name for name in extracted if name != "main.py")
        row = {
            "ref": ref,
            "verdict": "HELD_BY_HASH" if sha in index else "MISSING_LOADABLE_AGENT",
            "main_sha256": sha,
            "main_bytes": main_path.stat().st_size,
            "staged_as": index.get(sha),
            "sidecar_files": sidecars,
        }
        if store is not None and row["verdict"] == "MISSING_LOADABLE_AGENT" and not sidecars:
            # staged_as means "a file with these bytes was already here"; staged_now is this run's own write.
            row["staged_now"] = stage_agent(main_path, sha, store)["staged_as"]
            index[sha] = row["staged_as"] or row["staged_now"]
        return row
    finally:
        for path in workdir.rglob("*"):
            if path.is_file():
                path.unlink()
        workdir.rmdir()


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--census", type=Path, required=True,
                    help="census JSON from tools/top_tier_kernel_census.py")
    ap.add_argument("--max-rank", type=int, default=500)
    ap.add_argument("--pull-root", type=Path, default=Path(".research/held_kernel_hash_join"))
    ap.add_argument("--store", type=Path, default=DEFAULT_STORE)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--limit", type=int, default=0, help="judge only the first N refs (dry run)")
    ap.add_argument("--stage-unheld", action="store_true",
                    help="write each self-contained unheld agent into the payload store; a package "
                         "with sidecars is never staged, because half a tape player is not the agent")
    args = ap.parse_args(argv)

    census_path = args.census if args.census.is_absolute() else ROOT / args.census
    pull_root = args.pull_root if args.pull_root.is_absolute() else ROOT / args.pull_root
    store = args.store if args.store.is_absolute() else ROOT / args.store
    out = args.out if args.out.is_absolute() else ROOT / args.out
    census = json.loads(census_path.read_text(encoding="utf-8"))
    for field in ("captured_at", "source", "kind"):
        if not census.get(field):
            raise SystemExit(f"census input is missing {field}; it is not citable evidence")

    refs = []
    for author in authors_from_census(census, args.max_rank):
        for ref in author["kernels"]:
            refs.append((int(author["best_rank"]), author["score"], author["team_name"], ref))
    refs.sort()
    if args.limit:
        refs = refs[:args.limit]

    index = store_index(store)
    rows, missing = [], []
    for rank, score, team, ref in refs:
        row = judge(ref, pull_root, index, store if args.stage_unheld else None)
        row.update(best_rank=rank, team_name=team, team_score=score)
        if row["verdict"] not in VERDICTS:
            raise SystemExit(f"no verdict for {ref}")
        rows.append(row)
        print(f"  rank {rank:>5}  {row['verdict']:22s} {ref}"
              + (f"  sha12={row['main_sha256'][:12]}" if row.get("main_sha256") else ""))
        if row["verdict"] in ("MISSING_LOADABLE_AGENT", "PULL_ERROR"):
            missing.append(row)

    counts = {v: sum(1 for r in rows if r["verdict"] == v) for v in VERDICTS}
    document = {
        "kind": "held_kernel_hash_join",
        "captured_at": datetime.now(timezone.utc).isoformat(),
        "source": "python tools/held_kernel_hash_join.py --census %s --max-rank %d --out %s"
                  % (census_path.name, args.max_rank, out),
        "census_captured_at": census["captured_at"],
        "engine_pin": "kaggle-environments==1.32.7",
        "note": ("Verdicts are byte identity against the live payload store, not a ranking. "
                 "A loadable agent here still has to clear the paired gate before it is a candidate. "
                 "This run judged %d of %d requested refs%s."
                 % (len(rows), len(refs), "" if not args.limit else " (limited)")),
        "max_rank": args.max_rank,
        "store_files_indexed": len(index),
        "summary": counts,
        "rows": rows,
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(document, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({"out": str(out), "summary": counts,
                      "loadable_not_held": len(missing),
                      "refs_judged": len(rows), "refs_requested": len(refs)}))
    # Fail closed twice over: an unfinished join must not read as "nothing is missing", and neither
    # must a join where some notebooks could not be pulled at all -- a ref we never fetched is not
    # evidence that we hold it.
    return 1 if len(rows) != len(refs) or counts["PULL_ERROR"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
