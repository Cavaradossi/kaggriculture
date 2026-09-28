"""RESEARCH 4.42: re-measure the pairs whose candidate side was played through the wrong entry.

The plan is machine-selected, not hand-picked: a payload whose last module-level callable is not `module.agent`
(audit), that has cached rows written before the fix at 2026-09-28T20:27:27Z (row mtime), and that shares at
least 8 seeds with one of the three decision controls. For each such pair this driver plays the SAME seeds
through the corrected entry into a scratch cache - the shared ladder cache is not written and no new seed band
is consumed - then reports, per pair, the paired per-cluster difference between the new margin and the old one.

A pair's old verdict is void only when that difference itself clears the standing gate (>500 coins per cluster
and >2 standard errors). Everything else stays as recorded.
"""
import datetime
import json
import multiprocessing
import statistics
import sys
from pathlib import Path

WORKTREE = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(WORKTREE))
SHARED = Path(r"D:\project\kaggriculture\.research\oss_reproduce_20260921\ladder")
SCRATCH = WORKTREE / ".scratch" / "entry_recheck_cache"
OUT = WORKTREE / "src/agent/experiments/results/entry-corrected-screen-recheck/recheck.json"
GATE_COINS = 500
FIX_EPOCH = datetime.datetime(2026, 9, 28, 20, 27, 27, tzinfo=datetime.timezone.utc).timestamp()


def setup():
    sys.path.insert(0, str(WORKTREE))
    from tools import oss_ladder
    oss_ladder.CACHE = SCRATCH
    return oss_ladder


def run(job):
    oss_ladder = setup()
    return oss_ladder.one(job)


def margins_from(cache, left, right, seeds):
    """Cluster margins (left minus right) read through the ladder's own seat rule."""
    from tools import oss_ladder
    rows = []
    for p in Path(cache).glob("*.json"):
        parts = p.stem.split("__")
        if len(parts) < 4 or not parts[2].isdigit():
            continue
        if int(parts[2]) not in seeds or {parts[0], parts[1]} != {left, right}:
            continue
        rows.append(json.loads(p.read_text(encoding="utf-8")))
    return oss_ladder.cluster_margins(rows, left, right)


def summarise(pair, old_cache, new_cache):
    candidate, control, seeds = pair["candidate"], pair["control"], set(pair["seeds"])
    old = margins_from(old_cache, candidate, control, seeds)
    new = margins_from(new_cache, candidate, control, seeds)
    shared = sorted(set(old) & set(new))
    if len(shared) < 2:
        return {"candidate": candidate, "entry_under_kaggle": pair["entry_under_kaggle"],
                "control": control, "clusters": len(shared), "verdict": "NOT_MEASURED"}
    delta = [new[s] - old[s] for s in shared]
    med = statistics.median(delta)
    se = statistics.stdev(delta) / len(delta) ** 0.5 if len(delta) > 1 else 0.0
    void = bool(se and abs(med) > GATE_COINS and abs(med) > 2 * se)
    return {"candidate": candidate, "entry_under_kaggle": pair["entry_under_kaggle"], "control": control,
            "clusters": len(shared),
            "old_entry_margin": round(statistics.median([old[s] for s in shared]), 1),
            "corrected_entry_margin": round(statistics.median([new[s] for s in shared]), 1),
            "paired_delta_median": round(med, 1), "paired_delta_se": round(se, 1),
            "paired_delta_in_standard_errors": round(abs(med) / se, 2) if se else None,
            "old_verdict_void_under_corrected_entry": void}


def prefix_seeds(cache, left, right):
    """Seeds of this pair whose rows predate the entry fix, so their candidate side ran `module.agent`."""
    out = set()
    for p in Path(cache).glob("*.json"):
        parts = p.stem.split("__")
        if len(parts) < 4 or not parts[2].isdigit():
            continue
        if {parts[0], parts[1]} != {left, right}:
            continue
        if p.stat().st_mtime < FIX_EPOCH:
            out.add(int(parts[2]))
    return sorted(out)


def main():
    plan = json.loads((WORKTREE / f"src/agent/experiments/results/entry-corrected-screen-recheck/recheck_plan.json").read_text(encoding="utf-8"))["sel"]
    # self-check first: replay 32 seeds of a pair already re-measured tonight and require identical rows
    check_seeds = list(range(15000, 15032))
    jobs = [("75fa1c89dde4", "20fe549dd457", s, seat) for s in check_seeds for seat in (0, 1)]
    SCRATCH.mkdir(parents=True, exist_ok=True)
    with multiprocessing.Pool(processes=12, initializer=setup) as pool:
        for _ in pool.imap_unordered(run, jobs, chunksize=2):
            pass
    reference = Path(r"D:\project\kaggriculture-wt\edge-additivity-check\.scratch\entry_fixed_cache")
    mismatches = []
    for name in SCRATCH.glob("*.json"):
        ref = reference / name.name
        if not ref.exists():
            continue
        a, b = json.loads(name.read_text(encoding="utf-8")), json.loads(ref.read_text(encoding="utf-8"))
        if a.get("cash") != b.get("cash"):
            mismatches.append((name.name, a.get("cash"), b.get("cash")))
    print("known-answer self-check: %d rows compared, %d mismatches" % (
        len(list(SCRATCH.glob("*.json"))), len(mismatches)), flush=True)
    if mismatches:
        print("DRIVER DOES NOT REPRODUCE THE CORRECTED RUN - stop, fix the driver", mismatches[:3])
        return 1
    jobs = []
    for pair in plan:
        pair["seeds"] = prefix_seeds(SHARED, pair["candidate"], pair["control"])
        jobs += [(pair["candidate"], pair["control"], s, seat) for s in pair["seeds"] for seat in (0, 1)]
    print("planned games: %d across %d pairs" % (len(jobs), len(plan)), flush=True)
    done = errors = 0
    with multiprocessing.Pool(processes=12, initializer=setup) as pool:
        for row in pool.imap_unordered(run, jobs, chunksize=2):
            done += 1
            errors += 1 if row.get("error") else 0
            if done % 100 == 0:
                print("  %d/%d, %d errors" % (done, len(jobs), errors), flush=True)
    results = [summarise(pair, SHARED, SCRATCH) for pair in plan]
    document = {"kind": "entry_corrected_screen_recheck",
                "measured_at_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
                "source": "python src/agent/experiments/results/entry-corrected-screen-recheck/entry_recheck.py",
                "games": done, "errors": errors,
                "gate_for_voiding": "paired |median| > %d coins and > 2 standard errors" % GATE_COINS,
                "pairs": results,
                "voided": [r["candidate"] for r in results if r.get("old_verdict_void_under_corrected_entry")]}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(document, indent=1, ensure_ascii=False), encoding="utf-8")
    for r in results:
        print(json.dumps(r, ensure_ascii=False))
    print("voided:", document["voided"] or "none")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
