"""Strength ladder over the reproduced agents, after behavioural de-duplication.

Stage a: every behaviour-distinct representative plays the two public anchors
(pipe16 and V53) over mirrored seats on registered seed clusters.
Stage b: the upper tier plays each other once per seed cluster, both seats.
Ranking uses match outcomes through a Bradley-Terry fit, because single-examiner
cash margins were shown not to compose across opponents; margins are reported
next to the win counts, not instead of them.
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import contextlib
import io
import json
import math
import statistics
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / ".research/oss_reproduce_20260921"
PAYLOADS = BASE / "payloads"
CACHE = BASE / "ladder"
DEDUPE = ROOT / "replay_catalog/references/oss-behaviour-dedupe-2026-09-21.json"
ANCHORS = {"pipe16": ROOT / ".research/community_chassis_20260921/pipe16/main.py",
           "v53": ROOT / ".research/currentgen_matrix_pack/v53_main.py"}
SEEDS = list(range(1650400, 1650416))


def resolve(name):
    if name in ANCHORS:
        return str(ANCHORS[name])
    candidate = PAYLOADS / name
    return str(candidate if candidate.is_dir() else PAYLOADS / f"{name}.py")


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

def one(job):
    left, right, seed, seat = job
    key = CACHE / f"{left}__{right}__{seed}__{seat}.json"
    if key.exists():
        return json.loads(key.read_text(encoding="utf-8"))
    names = [f"L{seed}{seat}", f"R{seed}{seat}"]
    from kaggle_environments import make
    try:
        agents = [None, None]
        agents[seat] = load(resolve(left), names[0]).agent
        agents[1 - seat] = load(resolve(right), names[1]).agent
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            env = make("kaggriculture", configuration={"episodeSteps": 720, "seed": seed}, debug=False)
            env.run(agents)
        farms = env.steps[-1][0]["observation"]["farms"]
        bad = [t for t, st in enumerate(env.steps) for s in st
               if isinstance(s, dict) and s.get("status") not in (None, "ACTIVE", "DONE")]
        row = {"left": left, "right": right, "seed": seed, "seat": seat,
               "cash": [int(farms[0]["money"]), int(farms[1]["money"])], "bad": bad}
    except Exception as exc:
        row = {"left": left, "right": right, "seed": seed, "seat": seat, "error": repr(exc)[:200]}
    finally:
        for name in names:
            sys.modules.pop(name, None)
    # Persist failures as well: an error row that never reaches disk makes a pair look
    # like it was never played, which is how a whole tier ended up with no data.
    CACHE.mkdir(parents=True, exist_ok=True)
    if "cash" in row or row.get("error"):
        key.write_text(json.dumps(row), encoding="utf-8")
    return row


def pair_stats(rows, left, right):
    """Cluster by seed over mirrored seats; margin is always left minus right."""
    clusters = {}
    for r in rows:
        if r.get("error") or "cash" not in r:
            continue
        if {r["left"], r["right"]} != {left, right}:
            continue
        cash = r["cash"]
        same_side = (r["seat"] == 0) == (r["left"] == left)
        ours, theirs = (cash[0], cash[1]) if same_side else (cash[1], cash[0])
        clusters.setdefault(r["seed"], []).append(ours - theirs)
    means = [sum(v) / len(v) for v in clusters.values()]
    wins = sum(1 for m in means if m > 0)
    return {"clusters": len(means), "mean_margin": round(statistics.fmean(means)) if means else None,
            "positive": wins, "games": sum(len(v) for v in clusters.values()),
            "illegal": sum(1 for r in rows if r.get("bad"))}


def bradley_terry(pairs):
    """MM fit; each pair is ((left, right), left_wins, right_wins)."""
    players = sorted({name for pair in pairs for name in pair[0]})
    skill = dict.fromkeys(players, 1.0)
    for _ in range(500):
        won = dict.fromkeys(players, 0.0)
        denom = dict.fromkeys(players, 0.0)
        for (left, right), left_wins, right_wins in pairs:
            total = left_wins + right_wins
            if not total:
                continue
            won[left] += left_wins
            won[right] += right_wins
            share = total / (skill[left] + skill[right])
            denom[left] += share
            denom[right] += share
        updated = {player: (skill[player] if not denom[player] else won[player] / denom[player])
                   for player in players}
        scale = sum(updated.values()) / len(updated)
        skill = {player: value / scale for player, value in updated.items()}
    return skill


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=("a", "b", "report"))
    ap.add_argument("--seeds", type=int, default=8)
    ap.add_argument("--workers", type=int, default=5)
    ap.add_argument("--tier", default="", help="comma list for stage b")
    ap.add_argument("--reps", default="", help="comma list of representatives to run (chunked launches)")
    args = ap.parse_args()
    dedupe = json.loads(DEDUPE.read_text(encoding="utf-8"))
    same_play = dedupe["identical_play_groups"]
    all_payloads = sorted(p.stem for p in PAYLOADS.iterdir() if p.suffix == ".py" or p.is_dir())
    collapsed = {member for group in same_play for member in group}
    representatives = []
    for group in same_play:
        representatives.append("pipe16" if "pipe16" in group or "main" in group else group[0])
    representatives += [p for p in all_payloads if p not in collapsed]
    representatives = sorted(set(representatives))
    if args.reps:
        wanted = set(args.reps.split(","))
        representatives = [r for r in representatives if r in wanted]
    print(f"representatives ({len(representatives)}): " + ",".join(representatives), flush=True)
    if args.seeds == 0:
        return
    seeds = SEEDS[:args.seeds]
    if args.stage == "a":
        jobs = [(rep, anchor, seed, seat) for rep in representatives if rep not in ANCHORS
                for anchor in ANCHORS for seed in seeds for seat in (0, 1)]
        with cf.ProcessPoolExecutor(max_workers=args.workers) as pool:
            rows = list(pool.map(one, jobs))
        print(json.dumps({"games": len(jobs), "cached": sum(1 for r in rows if "cash" in r),
                          "errors": sum(1 for r in rows if r.get("error")),
                          "illegal": sum(1 for r in rows if r.get("bad"))}))
        return
    if args.stage == "b":
        tier = (args.tier.split(",") if args.tier else representatives[:10])
        jobs = [(a, b, seed, seat) for i, a in enumerate(tier) for b in tier[i + 1:]
                for seed in seeds for seat in (0, 1)]
        with cf.ProcessPoolExecutor(max_workers=args.workers) as pool:
            rows = list(pool.map(one, jobs))
        print(json.dumps({"games": len(jobs), "cached": sum(1 for r in rows if "cash" in r),
                          "errors": sum(1 for r in rows if r.get("error")),
                          "illegal": sum(1 for r in rows if r.get("bad"))}))
        return
    rows = [json.loads(p.read_text(encoding="utf-8")) for p in CACHE.glob("*.json")]
    pairs, seen = [], set()
    for row in rows:
        key = frozenset((row["left"], row["right"]))
        if key in seen:
            continue
        seen.add(key)
        left, right = sorted(key)
        forward = pair_stats(rows, left, right)
        backward = pair_stats(rows, right, left)
        if forward["games"]:
            pairs.append(((left, right), forward["positive"], backward["positive"]))
    skills = bradley_terry(pairs)
    ladder = {"captured_at": datetime.now(timezone.utc).isoformat(),
              "source": "python tools/oss_ladder.py a / b / report",
              "kind": "pairwise strength ladder over reproduced agents",
              "seeds": seeds, "pairs": [
                  {"vs": list(p[0]), "mean_margin_left_minus_right": pair_stats(rows, *p[0])["mean_margin"],
                   "clusters": pair_stats(rows, *p[0])["clusters"],
                   "positive": p[1], "games": pair_stats(rows, *p[0])["games"]} for p in pairs],
              "bradley_terry": dict(sorted(skills.items(), key=lambda kv: -kv[1])),
              "caveat": "Margins do not compose across opponents in this game (measured: two V45-line packs "
                        "at +12.8k over pipe16 sit at -3.1k/-5.6k against V53). Bradley-Terry is fitted on "
                        "match outcomes only; the pair list is the evidence, the skill column is a summary."}
    out = ROOT / "replay_catalog/references/oss-ladder-2026-09-21.json"
    out.write_text(json.dumps(ladder, indent=1), encoding="utf-8")
    print(json.dumps({"pairs": len(pairs), "players": len(skills),
                      "top": list(ladder["bradley_terry"].items())[:10]}, indent=1))


if __name__ == "__main__":
    main()
