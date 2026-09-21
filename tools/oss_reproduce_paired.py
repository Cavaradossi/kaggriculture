"""Paired screen and per-turn cost probe for reproduced community payloads.

Modes:
  paired  payload vs pipe16 over fresh seed clusters x both seats; reports the
          seed-clustered mean margin. pipe16 against itself is exactly 0 by the
          engine's seat symmetry, so no control batch is needed.
  cost    per agent() call latency of one payload inside the pinned engine.

Reads .research/oss_reproduce_20260921/payloads only; writes its own results file.
"""
from __future__ import annotations

import argparse
import json
import statistics
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAYLOADS = ROOT / ".research/oss_reproduce_20260921/payloads"
OUT = ROOT / ".research/oss_reproduce_20260921"
PIPE16 = ROOT / ".research/community_chassis_20260921/pipe16/main.py"
V53 = ROOT / ".research/currentgen_matrix_pack/v53_main.py"
SEEDS = list(range(1650100, 1650116))


def play(ours, theirs, seed, seat):
    from kaggle_environments import make
    agents = [None, None]
    agents[seat] = ours
    agents[1 - seat] = theirs
    with __import__("contextlib").redirect_stdout(__import__("io").StringIO()), \
            __import__("contextlib").redirect_stderr(__import__("io").StringIO()):
        env = make("kaggriculture", configuration={"episodeSteps": 720, "seed": seed}, debug=False)
        env.run(agents)
    farms = env.steps[-1][0]["observation"]["farms"]
    bad = [t for t, st in enumerate(env.steps) for s in st
           if isinstance(s, dict) and s.get("status") not in (None, "ACTIVE", "DONE")]
    return int(farms[seat]["money"]), int(farms[1 - seat]["money"]), bad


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

def worker(args):
    payload, seed, seat, examiner = args
    names = [f"p_{seed}_{seat}", f"q_{seed}_{seat}"]
    try:
        ours = load(PAYLOADS / f"{payload}.py", names[0]).agent
        theirs = load(examiner, names[1]).agent
        money, opposing, bad = play(ours, theirs, seed, seat)
        return {"payload": payload, "seed": seed, "seat": seat, "margin": money - opposing, "bad": bad}
    except Exception as exc:
        return {"payload": payload, "seed": seed, "seat": seat, "error": repr(exc)[:200]}
    finally:
        for name in names:
            sys.modules.pop(name, None)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=("paired", "cost"))
    ap.add_argument("payloads", nargs="*")
    ap.add_argument("--workers", type=int, default=5)
    ap.add_argument("--out", default="paired.json")
    ap.add_argument("--examiner", default=str(PIPE16))
    args = ap.parse_args()
    if not args.payloads:
        sys.exit("give payload shas")
    if args.mode == "cost":
        payload = args.payloads[0]
        from kaggle_environments import make
        probe = load(PAYLOADS / f"{payload}.py", "cost_agent").agent
        obs = []
        def harvest(observation, configuration=None):
            obs.append(observation)
            return {"farmer": ["PASS"], "hands": [], "market": []}
        env = make("kaggriculture", configuration={"episodeSteps": 720, "seed": 1650200}, debug=False)
        env.run([harvest, load(PIPE16, "cost_ref").agent])
        calls = []
        for step, observation in enumerate(obs[:719]):
            start = time.perf_counter()
            try:
                probe(observation, env.configuration)
            except TypeError:
                probe(observation)
            calls.append((time.perf_counter() - start) * 1e3)
        calls.sort()
        report = {"payload": payload, "calls": len(calls), "observations_available": len(obs),
                  "p50_ms": round(calls[len(calls)//2], 1), "p95_ms": round(calls[int(len(calls)*.95)], 1),
                  "max_ms": round(calls[-1], 1), "total_s": round(sum(calls)/1e3, 1)}
        (OUT / f"cost_{payload}.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
        print(json.dumps(report))
        return
    examiner = {"v53": str(V53), "pipe16": str(PIPE16)}.get(args.examiner, args.examiner)
    jobs = [(p, seed, seat, examiner) for p in args.payloads for seed in SEEDS[:8] for seat in (0, 1)]
    import concurrent.futures as cf
    with cf.ProcessPoolExecutor(max_workers=args.workers) as pool:
        rows = list(pool.map(worker, jobs))
    summary = {}
    for payload in args.payloads:
        rows_p = [r for r in rows if r["payload"] == payload and "margin" in r]
        clusters = {}
        for r in rows_p:
            clusters.setdefault(r["seed"], []).append(r["margin"])
        means = [sum(v) / len(v) for v in clusters.values()]
        summary[payload] = {"clusters": len(means), "mean_margin": round(statistics.fmean(means)),
                            "positive": sum(1 for m in means if m > 0),
                            "errors": [r for r in rows if r["payload"] == payload and "error" in r][:2],
                            "illegal_games": sum(1 for r in rows_p if r["bad"])}
    ledger = {"captured_at": datetime.now(timezone.utc).isoformat(),
              "source": " ".join(sys.argv), "kind": "paired reproduction screen",
              "examiner": args.examiner, "seeds": "1650100-1650107",
              "results": summary}
    (OUT / args.out).write_text(json.dumps(ledger, indent=1), encoding="utf-8")
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
