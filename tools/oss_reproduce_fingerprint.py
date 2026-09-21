"""Cluster reproduced payloads by what they actually do, not by file hash.

Two independent levels, because the point is to catch payloads whose sha differs:
  actions  sha256 of the full issued action stream -> identical play in the same world
  effect   the pair of terminal cash values for both farms -> identical outcome, any play
Embedded data blobs (the baked tapes and tables) are hashed statically, since two
payloads sharing a blob are the same lineage even when their code differs.
"""
from __future__ import annotations

import argparse
import ast
import concurrent.futures as cf
import hashlib
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAYLOADS = ROOT / ".research/oss_reproduce_20260921/payloads"
OUT = ROOT / ".research/oss_reproduce_20260921"
REF = {"pipe16": ROOT / ".research/community_chassis_20260921/pipe16/main.py",
       "v53": ROOT / ".research/currentgen_matrix_pack/v53_main.py",
       "entry": ROOT / "main.py"}
SEEDS = [1650300, 1650301]


def load(path, name):
    """Import a payload, reproducing Kaggle's submission-root import context for multi-file packs."""
    import importlib.util
    target = Path(path)
    if not target.is_absolute():
        target = ROOT / path
    added = None
    if target.is_dir():
        sys.path.insert(0, str(target))
        added = str(target)
        target = target / "main.py"
    spec = importlib.util.spec_from_file_location(name, str(target))
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    try:
        spec.loader.exec_module(module)
    finally:
        if added is not None and added in sys.path:
            sys.path.remove(added)
    return module

def package_text(path: Path):
    """A payload is either one file or a submission directory; both need the same reading."""
    if not path.is_dir():
        return path.read_text(encoding="utf-8", errors="replace")
    return chr(10).join(child.read_text(encoding="utf-8", errors="replace")
                        for child in sorted(path.iterdir()) if child.suffix == ".py")


def blobs(path: Path):
    """Hash every string literal longer than 4 kB: baked tapes, route tables, weights."""
    try:
        tree = ast.parse(package_text(path))
    except SyntaxError:
        return []
    found = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str) and len(node.value) > 4096:
            found.append(hashlib.sha256(node.value.encode("utf-8")).hexdigest()[:12])
    return sorted(set(found))


def game(args):
    path, examiner, seed, seat = args
    names = [f"f{abs(seed)}_{seat}a", f"f{abs(seed)}_{seat}b"]
    from kaggle_environments import make
    try:
        ours = load(Path(path), names[0]).agent
        theirs = load(REF[examiner] if examiner in REF else PAYLOADS / f"{examiner}.py", names[1]).agent
        agents = [None, None]
        agents[seat] = ours
        agents[1 - seat] = theirs
        import contextlib, io
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            env = make("kaggriculture", configuration={"episodeSteps": 720, "seed": seed}, debug=False)
            env.run(agents)
        stream = [json.dumps(step[seat].get("action"), sort_keys=True) for step in env.steps]
        farms = env.steps[-1][0]["observation"]["farms"]
        return {"payload": Path(path).stem, "examiner": examiner, "seed": seed, "seat": seat,
                "stream_sha": hashlib.sha256("".join(stream).encode()).hexdigest()[:12],
                "steps_recorded": len(stream),
                "cash": [int(farms[0]["money"]), int(farms[1]["money"])]}
    except Exception as exc:
        return {"payload": Path(path).stem, "examiner": examiner, "seed": seed, "seat": seat,
                "error": repr(exc)[:200]}
    finally:
        for name in names:
            sys.modules.pop(name, None)


def classes_from(ledger):
    """Union-find two ways: same issued actions (identical play) and same cash pair (same effect)."""
    rows = [r for r in ledger["rows"] if "stream_sha" in r]
    play, effect = {}, {}
    for row in rows:
        play.setdefault(row["stream_sha"], set()).add(row["payload"])
        effect.setdefault(json.dumps([row["seed"], row["seat"], row["cash"]]), set()).add(row["payload"])
    def merge(buckets):
        groups = []
        for key, members in buckets.items():
            hit = [g for g in groups if g & members]
            joined = set().union(members, *[g for g in hit])
            groups = [g for g in groups if not g & members] + [joined]
        return [sorted(g) for g in groups if len(g) > 1]
    return merge(play), merge(effect)


def emit(ledger):
    same_play, same_effect = classes_from(ledger)
    out = ROOT / "replay_catalog/references/oss-behaviour-dedupe-2026-09-21.json"
    out.write_text(json.dumps({
        "captured_at": datetime.now(timezone.utc).isoformat(),
        "source": "python tools/oss_reproduce_fingerprint.py --seats 1 --workers 5 (emit-only rerun)",
        "kind": "behavioural de-duplication of reproduced open-source agents",
        "method": "identical 720-step issued action stream in the same world (same seed, same opponent) "
                  "proves identical play; an identical terminal cash pair with a different stream proves "
                  "identical effect only. File sha256 is deliberately not used as the equivalence test.",
        "reference_rows": {"pipe16-self-play": "main 1b07211015e7", "our-git-entry": "main 2a3df26445af"},
        "identical_play_groups": same_play,
        "identical_effect_groups": same_effect,
        "shared_embedded_blobs": ledger["shared_blobs"],
        "embedded_blob_counts": {k: len(v) for k, v in ledger["embedded_blobs"].items()},
        "seeds": ledger["seeds"], "examiner": ledger["examiner"],
    }, indent=1), encoding="utf-8")
    representatives = sorted({min(group) for group in same_play})
    print(json.dumps({"identical_play_groups": len(same_play),
                      "identical_effect_groups": len(same_effect),
                      "written": str(out.relative_to(ROOT))}, indent=1))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seats", type=int, default=1)
    ap.add_argument("--workers", type=int, default=5)
    ap.add_argument("--out", default="fingerprint.json")
    ap.add_argument("--emit-only", action="store_true",
                    help="skip the engine and rebuild the reference file from stored rows")
    args = ap.parse_args()
    if args.emit_only:
        emit(json.loads((OUT / args.out).read_text(encoding="utf-8")))
        return
    files = sorted([p for p in PAYLOADS.iterdir() if p.suffix == ".py" or p.is_dir()])
    jobs = [(str(p), "pipe16", seed, seat) for p in files for seed in SEEDS
            for seat in range(args.seats)]
    for name, path in REF.items():
        # pipe16 against itself gives the reference stream for the pipe16 behaviour class:
        # a mirror-equivalent payload played against pipe16 lives in the same world.
        jobs.append((str(path), "pipe16", SEEDS[0], 0))
    with cf.ProcessPoolExecutor(max_workers=args.workers) as pool:
        rows = list(pool.map(game, jobs))
    groups = {}
    for row in rows:
        if "stream_sha" in row:
            groups.setdefault(row["stream_sha"], []).append(row["payload"])
    effects = {}
    for row in rows:
        if "cash" in row:
            effects.setdefault((row["seed"], row["seat"], json.dumps(row["cash"])), []).append(row["payload"])
    static = {p.stem: blobs(p) for p in files}
    shared = {}
    for name, found in static.items():
        for blob in found:
            shared.setdefault(blob, []).append(name)
    ledger = {"stage": "fingerprint", "captured_at": datetime.now(timezone.utc).isoformat(),
              "source": " ".join(sys.argv), "kind": "behavioural de-duplication of reproduced payloads",
              "engine": "pinned kaggle_environments kaggriculture, episodeSteps 720",
              "seeds": SEEDS, "examiner": "pipe16", "rows": rows,
              "embedded_blobs": static,
              "shared_blobs": {k: sorted(v) for k, v in sorted(shared.items()) if len(v) > 1},
              "action_stream_groups": {k: sorted(set(v)) for k, v in sorted(groups.items()) if len(set(v)) > 1},
              "effect_groups": {f"{s}/{q}/{c}": sorted(set(v)) for (s, q, c), v in sorted(effects.items())
                                if len(set(v)) > 1}}
    (OUT / args.out).write_text(json.dumps(ledger, indent=1), encoding="utf-8")
    print(json.dumps({"games": len(rows), "errors": sum(1 for r in rows if "error" in r),
                      "distinct_stream_groups": len(groups),
                      "multi_member_stream_groups": len(ledger["action_stream_groups"]),
                      "multi_member_effect_groups": len(ledger["effect_groups"])}, indent=1))


if __name__ == "__main__":
    main()
