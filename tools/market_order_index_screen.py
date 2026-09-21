"""Gates for card 36: order placement inside the ten-slot market list.

Compiles arms into a patched copy of the shipped entry at the truncation line (the same
patch discipline as card 23: refuse to patch if the anchor moved, keep a verbatim control
copy, cache every episode so a chunk can be interrupted and resumed).

  g0  identity arm must issue a byte-identical action stream to the control
  g2  census of how much room the channel has at all (multi-order turns per game)
  g3  16 fresh clusters, both examiners, mirrored seats, paired against the control
  g4  32 fresh clusters for the single best arm only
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
RESULTS = ROOT / "src/agent/experiments/results/market_order_index_compaction_20260921"
PACKAGES = RESULTS / "packages"
TRUNCATION = '        action["market"] = action["market"][:MAX_ORDERS]'
ARMS = ("identity", "delay_sell_1", "delay_sell_2", "advance_sell_1")
BANDS = {"g0": range(1650500, 1650504), "g2": range(1650504, 1650508),
         "g3": range(1650508, 1650524), "g4": range(1650524, 1650552)}
EXAMINERS = {"pipe16": ROOT / ".research/community_chassis_20260921/pipe16/main.py",
             "v53": ROOT / ".research/currentgen_matrix_pack/v53_main.py"}


def overlay_body():
    source = (ROOT / "tools/market_order_index_overlay.py").read_text(encoding="utf-8")
    return "\n".join(line for line in source.splitlines() if not line.startswith("from __future__"))


def build_package(arm, census=False):
    folder = PACKAGES / (f"{arm}_census" if census else arm)
    if folder.exists():
        shutil.rmtree(folder)
    folder.mkdir(parents=True)
    source = (ROOT / "main.py").read_text(encoding="utf-8")
    if source.count(TRUNCATION) != 1:
        raise SystemExit("the market truncation line moved; refusing to patch blind (G0 TOOLING stop)")
    injected = (overlay_body()
                + f"\n\n_INDEX_ARM = {arm!r}\n_INDEX_CENSUS = {{}} if {census!r} else None\n")
    patched = source.replace("class FarmView:", injected + "\n\nclass FarmView:", 1)
    patched = patched.replace(
        TRUNCATION,
        '        action["market"] = place_orders(action["market"], _INDEX_ARM, _INDEX_CENSUS)\n'
        + TRUNCATION)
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
    spec = importlib.util.spec_from_file_location(name, str(path / "main.py") if path.is_dir() else path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def episode(job):
    ours, examiner, seed, seat, capture_stream = job
    names = [f"c{seed}{seat}o", f"c{seed}{seat}e"]
    try:
        from kaggle_environments import make
        module = load(Path(ours), names[0])
        ours_agent = module.agent
        examiner_agent = load(EXAMINERS[examiner], names[1]).agent
        agents = [None, None]
        agents[seat] = ours_agent
        agents[1 - seat] = examiner_agent
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            env = make("kaggriculture", configuration={"episodeSteps": 720, "seed": seed}, debug=False)
            env.run(agents)
        farms = env.steps[-1][0]["observation"]["farms"]
        bad = [t for t, st in enumerate(env.steps) for s in st
               if isinstance(s, dict) and s.get("status") not in (None, "ACTIVE", "DONE")]
        census = getattr(module, "_INDEX_CENSUS", None) or {}
        row = {"ours": str(ours), "arm": Path(ours).name, "examiner": examiner, "seed": seed, "seat": seat,
               "cash": [int(farms[0]["money"]), int(farms[1]["money"])], "bad": bad,
               "census": {k: v for k, v in census.items() if k != "list_lengths"},
               "list_lengths": census.get("list_lengths", {})}
        if capture_stream:
            stream = "".join(json.dumps(step[seat].get("action"), sort_keys=True) for step in env.steps)
            row["stream_sha"] = hashlib.sha256(stream.encode()).hexdigest()[:12]
        return row
    except Exception as exc:
        return {"ours": str(ours), "arm": Path(ours).name, "examiner": examiner, "seed": seed,
                "seat": seat, "error": repr(exc)[:220]}
    finally:
        for name in names:
            sys.modules.pop(name, None)


def cache_path(stage, ours, examiner, seed, seat):
    return RESULTS / stage / f"{Path(ours).name}_{examiner}_{seed}_{seat}.json"


def run_stage(stage, arms, workers, seats=(0, 1), capture_stream=False):
    control = build_control()
    folders = {arm: build_package(arm, census=(stage == "g2")) for arm in arms}
    jobs = []
    for examiner in EXAMINERS:
        for seed in BANDS[stage]:
            for seat in seats:
                for name, folder in list(folders.items()) + [("control", control)]:
                    cached = cache_path(stage, folder, examiner, seed, seat)
                    if cached.exists():
                        continue
                    jobs.append((str(folder), examiner, seed, seat, capture_stream))
    if jobs:
        with cf.ProcessPoolExecutor(max_workers=workers) as pool:
            fresh = list(pool.map(episode, jobs))
        for row in fresh:
            if "cash" in row:
                target = cache_path(stage, Path(row["ours"]), row["examiner"], row["seed"], row["seat"])
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(json.dumps(row), encoding="utf-8")
    rows = [json.loads(path.read_text(encoding="utf-8"))
            for path in sorted((RESULTS / stage).glob("*.json"))]
    return control, folders, rows


def margin(row):
    return row["cash"][row["seat"]] - row["cash"][1 - row["seat"]]


def paired(rows, arm):
    """Cluster by (examiner, seed): the arm's game margin minus the control's on the same world."""
    control = {(r["examiner"], r["seed"], r["seat"]): margin(r) for r in rows
               if r["arm"] == "control" and not r.get("error")}
    clusters = {}
    for row in rows:
        if row["arm"] != arm or row.get("error"):
            continue
        key = (row["examiner"], row["seed"], row["seat"])
        if key not in control:
            continue
        clusters.setdefault((row["examiner"], row["seed"]), []).append(margin(row) - control[key])
    per_examiner = {}
    for examiner in EXAMINERS:
        means = [statistics.fmean(v) for (name, _), v in clusters.items() if name == examiner]
        per_examiner[examiner] = {"clusters": len(means),
                                  "mean_paired_gain": round(statistics.fmean(means)) if means else None,
                                  "positive": sum(1 for m in means if m > 0)}
    all_means = [statistics.fmean(v) for v in clusters.values()]
    return {"clusters": len(all_means), "mean_paired_gain": round(statistics.fmean(all_means)) if all_means else None,
            "positive": sum(1 for m in all_means if m > 0), "by_examiner": per_examiner}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=("g0", "g2", "g3", "g4"))
    ap.add_argument("--arm", default="")
    ap.add_argument("--workers", type=int, default=5)
    args = ap.parse_args()
    RESULTS.mkdir(parents=True, exist_ok=True)
    if args.stage == "g0":
        _, _, rows = run_stage("g0", ("identity",), args.workers, capture_stream=True)
        mismatched = [row for row in rows if row["arm"] == "identity"
                      and any(o["arm"] == "control" and o["examiner"] == row["examiner"]
                              and o["seed"] == row["seed"] and o["seat"] == row["seat"]
                              and o.get("stream_sha") != row.get("stream_sha") for o in rows)]
        verdict = {"games": len(rows), "identity_rows": sum(1 for r in rows if r["arm"] == "identity"),
                   "errors": sum(1 for r in rows if r.get("error")), "stream_mismatches": len(mismatched)}
        verdict["G0"] = "PASS" if rows and not mismatched and not verdict["errors"] else "FAIL"
        (RESULTS / "g0.json").write_text(json.dumps(verdict, indent=1), encoding="utf-8")
        print(json.dumps(verdict))
        return
    if args.stage == "g2":
        _, _, rows = run_stage("g2", ("identity",), args.workers, seats=(0,))
        played = [r for r in rows if not r.get("error")]
        turns = sum(r["census"].get("turns", 0) for r in played)
        lengths = {}
        for row in played:
            for key, value in row["list_lengths"].items():
                lengths[key] = lengths.get(key, 0) + value
        report = {"games": len(played), "census_turns": turns,
                  "multi_order_turns_per_game": round(sum(r["census"].get("multi_order_turns", 0)
                                                          for r in played) / max(1, len(played)), 2),
                  "duplicate_item_turns_per_game": round(sum(r["census"].get("duplicate_item_turns", 0)
                                                             for r in played) / max(1, len(played)), 2),
                  "reordered_turns_per_game": round(sum(r["census"].get("reordered", 0)
                                                        for r in played) / max(1, len(played)), 2),
                  "executed_list_length_histogram": lengths}
        (RESULTS / "g2_census.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
        print(json.dumps(report, indent=1))
        return
    arms = (args.arm.split(",") if args.arm else [a for a in ARMS if a != "identity"])
    _, _, rows = run_stage(args.stage, tuple(arms), args.workers)
    table = {f"{arm}": paired(rows, arm) for arm in arms}
    (RESULTS / f"{args.stage}_gain.json").write_text(json.dumps(
        {"captured_at": datetime.now(timezone.utc).isoformat(), "stage": args.stage,
         "source": " ".join(sys.argv), "kind": "paired placement screen", "results": table},
        indent=1), encoding="utf-8")
    print(json.dumps(table, indent=1))


if __name__ == "__main__":
    main()
