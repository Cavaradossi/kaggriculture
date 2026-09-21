"""Gates for card 37: how far ahead into our own tape the sell pull-forward should look.

Compiles the horizon overlay into a patched copy of the shipped entry (same discipline as
card 23 and 36: refuse to patch if an anchor moved, keep a verbatim control, cache every
episode so a chunk can be interrupted and resumed).

  g0  L=1 must issue a byte-identical action stream to the shipped control
  g1  room and ceiling census - no arm is scored until this says the window can pay
  g2  16 fresh clusters, both examiners, mirrored seats
  g3  32 fresh clusters for the best horizon only
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import contextlib
import hashlib
import io
import json
import shutil
import statistics
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "src/agent/experiments/results/tape_sale_horizon_20260921"
PACKAGES = RESULTS / "packages"
CLASS_ANCHOR = "class Policy:"
BANDS = {"g0": range(1650600, 1650604), "g1": range(1650604, 1650612),
         "g2": range(1650612, 1650628), "g3": range(1650628, 1650660)}
EXAMINERS = {"pipe16": ROOT / ".research/community_chassis_20260921/pipe16/main.py",
             "v53": ROOT / ".research/currentgen_matrix_pack/v53_main.py"}
CEILING_LINE = 2000.0


def overlay_body():
    source = (ROOT / "tools/tape_sale_horizon_overlay.py").read_text(encoding="utf-8")
    return "\n".join(line for line in source.splitlines() if not line.startswith("from __future__"))


def build_package(horizon, census=False):
    folder = PACKAGES / (f"L{horizon}" + ("_census" if census else ""))
    if folder.exists():
        shutil.rmtree(folder)
    folder.mkdir(parents=True)
    source = (ROOT / "main.py").read_text(encoding="utf-8")
    if source.count(CLASS_ANCHOR) != 1:
        raise SystemExit("the Policy anchor moved; refusing to patch blind (G0 TOOLING stop)")
    injected = (overlay_body() + f"\n\n_SALE_HORIZON = {int(horizon)}\n"
                + "_HORIZON_CENSUS = [] if " + repr(bool(census)) + " else None\n"
                + "advance_sales = horizon_advance_sales\n"
                + "subtract_advanced_sales = horizon_subtract_advanced_sales\n")
    patched = source.replace(CLASS_ANCHOR, injected + "\n\n" + CLASS_ANCHOR, 1)
    if census:
        patched = patched.replace('        advance_sales(action, view, state, tape, step)',
                                  '        _HORIZON_CENSUS is not None and _HORIZON_CENSUS.append('
                                  '{"step": step, "prices": dict(view.prices)})\n'
                                  '        advance_sales(action, view, state, tape, step)', 1)
    (folder / "main.py").write_text(patched, encoding="utf-8")
    shutil.copyfile(ROOT / "actions.json", folder / "actions.json")
    return folder


def build_control():
    folder = PACKAGES / "control"
    if folder.exists():
        shutil.rmtree(folder)
    folder.mkdir(parents=True)
    shutil.copyfile(ROOT / "main.py", folder / "main.py")
    shutil.copyfile(ROOT / "actions.json", folder / "actions.json")
    return folder


def load(path, name):
    import importlib.util
    target = Path(path)
    target = target / "main.py" if target.is_dir() else target
    spec = importlib.util.spec_from_file_location(name, str(target))
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def episode(job):
    folder, examiner, seed, seat, capture = job
    names = [f"h{seed}{seat}o", f"h{seed}{seat}e"]
    try:
        from kaggle_environments import make
        module = load(folder, names[0])
        agents = [None, None]
        agents[seat] = module.agent
        agents[1 - seat] = load(EXAMINERS[examiner], names[1]).agent
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            env = make("kaggriculture", configuration={"episodeSteps": 720, "seed": seed}, debug=False)
            env.run(agents)
        farms = env.steps[-1][0]["observation"]["farms"]
        bad = [t for t, st in enumerate(env.steps) for s in st
               if isinstance(s, dict) and s.get("status") not in (None, "ACTIVE", "DONE")]
        row = {"folder": str(folder), "arm": Path(folder).name, "examiner": examiner, "seed": seed,
               "seat": seat, "cash": [int(farms[0]["money"]), int(farms[1]["money"])], "bad": bad}
        if capture:
            stream = "".join(json.dumps(step[seat].get("action"), sort_keys=True) for step in env.steps)
            row["stream_sha"] = hashlib.sha256(stream.encode()).hexdigest()[:12]
            row["census"] = getattr(module, "_HORIZON_CENSUS", [])
        return row
    except Exception as exc:
        return {"folder": str(folder), "arm": Path(folder).name, "examiner": examiner, "seed": seed,
                "seat": seat, "error": repr(exc)[:220]}
    finally:
        for name in names:
            sys.modules.pop(name, None)


def cached(stage, folder, examiner, seed, seat):
    return RESULTS / stage / f"{Path(folder).name}_{examiner}_{seed}_{seat}.json"


def run_stage(stage, folders, workers, capture=False, seats=(0, 1)):
    jobs = []
    for examiner in EXAMINERS:
        for seed in BANDS[stage]:
            for seat in seats:
                for name, folder in folders.items():
                    if not cached(stage, folder, examiner, seed, seat).exists():
                        jobs.append((str(folder), examiner, seed, seat, capture))
    if jobs:
        with cf.ProcessPoolExecutor(max_workers=workers) as pool:
            for row in pool.map(episode, jobs):
                # Persist failures too: an error row that never reaches disk makes a stage look empty.
                target = cached(stage, row["folder"], row["examiner"], row["seed"], row["seat"])
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(json.dumps(row), encoding="utf-8")
    return [json.loads(path.read_text(encoding="utf-8"))
            for path in sorted((RESULTS / stage).glob("*.json"))]


def margin(row):
    return row["cash"][row["seat"]] - row["cash"][1 - row["seat"]]


def paired(rows, arm):
    base = {(r["examiner"], r["seed"], r["seat"]): margin(r) for r in rows
            if r["arm"] == "control" and not r.get("error")}
    clusters = {}
    for row in rows:
        if row["arm"] != arm or row.get("error"):
            continue
        key = (row["examiner"], row["seed"], row["seat"])
        if key in base:
            clusters.setdefault((row["examiner"], row["seed"]), []).append(margin(row) - base[key])
    means = [statistics.fmean(v) for v in clusters.values()]
    sd = statistics.stdev(means) if len(means) > 1 else 0.0
    per_examiner = {}
    for examiner in EXAMINERS:
        subset = [statistics.fmean(v) for (name, _), v in clusters.items() if name == examiner]
        per_examiner[examiner] = {"clusters": len(subset),
                                  "mean": round(statistics.fmean(subset)) if subset else None,
                                  "positive": sum(1 for m in subset if m > 0)}
    return {"clusters": len(means), "mean_paired_gain": round(statistics.fmean(means)) if means else None,
            "standard_error": round(sd / max(1, len(means)) ** 0.5, 1),
            "one_sided_95_lower_bound": round(statistics.fmean(means) - 1.6449 * sd / max(1, len(means)) ** 0.5) if means else None,
            "positive": sum(1 for m in means if m > 0), "by_examiner": per_examiner}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=("g0", "g1", "g2", "g3"))
    ap.add_argument("--arms", default="4,24,40")
    ap.add_argument("--best", default="")
    ap.add_argument("--workers", type=int, default=5)
    args = ap.parse_args()
    RESULTS.mkdir(parents=True, exist_ok=True)
    control = build_control()
    if args.stage == "g0":
        rows = run_stage("g0", {"control": control, "L1": build_package(1)}, args.workers, capture=True)
        by_key = {(r["arm"], r["examiner"], r["seed"], r["seat"]): r.get("stream_sha") for r in rows}
        mismatch = sum(1 for r in rows if r["arm"] == "L1"
                       and by_key.get(("control", r["examiner"], r["seed"], r["seat"])) != r.get("stream_sha"))
        verdict = {"games": len(rows), "errors": sum(1 for r in rows if r.get("error")),
                   "identity_comparisons": sum(1 for r in rows if r["arm"] == "L1"),
                   "stream_mismatches": mismatch,
                   "G0": "PASS" if rows and not mismatch and not verdict_errors(rows) else "FAIL"}
        (RESULTS / "g0.json").write_text(json.dumps(verdict, indent=1), encoding="utf-8")
        print(json.dumps(verdict))
        return
    if args.stage == "g1":
        rows = run_stage("g1", {"control": control, "L40_census": build_package(40, census=True)},
                         args.workers, capture=True, seats=(0,))
        games = [r for r in rows if r["arm"] == "L40_census" and not r.get("error")]
        room, ceiling, expectation, beyond_one = [], [], [], 0
        for row in games:
            prices = {rec["step"]: rec.get("prices", {}) for rec in row["census"] if "prices" in rec}
            pulls = [rec for rec in row["census"] if rec.get("kind") == "pull"]
            extra, gain, bound = 0, 0.0, 0.0
            for pull in pulls:
                late = [(due, taken) for due, taken in pull["dues"] if due > pull["step"] + 1]
                if not late:
                    continue
                extra += 1
                for due, taken in late:
                    then = (prices.get(due) or {}).get(pull["item"])
                    if then is None:
                        continue
                    delta = pull["price_now"] - then
                    bound += abs(delta) * taken
                    gain += delta * taken
            room.append(extra)
            ceiling.append(bound)
            expectation.append(gain)
            beyond_one += sum(1 for pull in pulls if any(d > s + 1 for d, s in pull["dues"]))
        report = {"games": len(games),
                  "extra_window_pulls_per_game": round(statistics.fmean(room), 2) if room else 0,
                  "ceiling_abs_dollars_per_game": round(statistics.fmean(ceiling)) if ceiling else 0,
                  "signed_price_move_per_game": round(statistics.fmean(expectation)) if expectation else 0,
                  "census_turns_total": beyond_one,
                  "ceiling_line_per_game": CEILING_LINE,
                  "G1": ("PASS - a longer window can pay"
                         if ceiling and statistics.fmean(ceiling) >= CEILING_LINE
                         else "FAIL - DECIDED_SALE_HORIZON_NO_ROOM"),
                  "note": "the ceiling is the most generous reading available without playing arms: every "
                          "pull the longer window enables, valued at the absolute price gap between now "
                          "and the turn the tape had planned. If even that bound is under the funding "
                          "line, no horizon can reach it and the card closes without scoring an arm."}
        (RESULTS / "g1_room.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
        print(json.dumps(report, indent=1))
        return
    arms = [a for a in (args.best.split(",") if args.best else args.arms.split(","))]
    folders = {"control": control}
    folders.update({f"L{arm}": build_package(int(arm)) for arm in arms})
    rows = run_stage(args.stage, folders, args.workers)
    table = {f"L{arm}": paired(rows, f"L{arm}") for arm in arms}
    (RESULTS / f"{args.stage}_gain.json").write_text(json.dumps(
        {"captured_at": datetime.now(timezone.utc).isoformat(), "stage": args.stage,
         "source": " ".join(sys.argv), "kind": "paired horizon screen", "results": table},
        indent=1), encoding="utf-8")
    print(json.dumps(table, indent=1))


def verdict_errors(rows):
    return sum(1 for r in rows if r.get("error"))


if __name__ == "__main__":
    main()
