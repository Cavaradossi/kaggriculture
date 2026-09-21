"""Card 34 screen: pipe16 vs pipe16+P2 sale-reservation delta.

Gates and pass lines fixed by
src/agent/experiments/prereg/pipe16_overlay_delta_20260921.json.
Control = bare pipe16 (cached per seed/seat/examiner); candidate = Overlay34 P2;
S0 control = identity-wrapped pipe16 must equal bare pipe16 exactly.
"""
import concurrent.futures as cf
import contextlib
import gc
import importlib.util
import io
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "src/agent/experiments/results/pipe16_overlay_delta_20260921"
PIPE16 = ".research/community_chassis_20260921/pipe16/main.py"
OVERLAY = "src/agent/experiments/pipe16_overlay/overlay34.py"
EXAMINERS = {"v53": ".research/currentgen_matrix_pack/v53_main.py",
             "parent": "main.py"}
S0_SEEDS = list(range(1640700, 1640704))
S1_SEEDS = list(range(1640700, 1640716))
S2_SEEDS = list(range(1640732, 1640764))


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, str(ROOT / path))
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def drop(*names):
    """Each chassis is ~1 MB of bytecode; keeping it alive across jobs exhausts memory."""
    for name in names:
        sys.modules.pop(name, None)
    gc.collect()


def one_game(ours, theirs, seed, seat):
    from kaggle_environments import make
    agents = [None, None]
    agents[seat] = ours
    agents[1 - seat] = theirs
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        env = make("kaggriculture", configuration={"episodeSteps": 720, "seed": seed}, debug=False)
        env.run(agents)
    farms = env.steps[-1][0]["observation"]["farms"]
    bad = [f"{t}" for t, st in enumerate(env.steps) for s in st
           if isinstance(s, dict) and s.get("status") not in (None, "ACTIVE", "DONE")]
    return {"ours": int(farms[seat]["money"]), "theirs": int(farms[1 - seat]["money"]), "bad": bad[:5]}


def control_run(examiner_path, seed, seat):
    cache = RESULTS / f"ctl_{seed}_{seat}_{Path(examiner_path).stem}.json"
    if cache.exists():
        return json.loads(cache.read_text(encoding="utf-8"))
    pipe, exam = f"ctl_p_{seed}_{seat}", f"ctl_e_{seed}_{seat}"
    try:
        record = one_game(load(PIPE16, pipe).agent, load(examiner_path, exam).agent, seed, seat)
    finally:
        drop(pipe, exam)
    cache.parent.mkdir(parents=True, exist_ok=True)
    cache.write_text(json.dumps(record), encoding="utf-8")
    return record


def variant_run(mutation, examiner_path, seed, seat):
    cache = RESULTS / f"var_{mutation}_{seed}_{seat}_{Path(examiner_path).stem}.json"
    if cache.exists():
        return json.loads(cache.read_text(encoding="utf-8"))
    ov, exam = f"ov34_{mutation}_{seed}_{seat}", f"ex34_{seed}_{seat}"
    try:
        agent = load(OVERLAY, ov).make_agent(mutation)
        record = one_game(agent, load(examiner_path, exam).agent, seed, seat)
        record["census"] = dict(agent.census)
    finally:
        drop(ov, exam)
    cache.write_text(json.dumps(record), encoding="utf-8")
    return record


def job(args):
    mutation, examiner_key, seed, seat = args
    path = EXAMINERS[examiner_key]
    errors = []
    try:
        variant = variant_run(mutation, path, seed, seat)
    except Exception as exc:
        variant, errors = None, errors + [f"variant:{exc!r}"]
    try:
        control = control_run(path, seed, seat)
    except Exception as exc:
        control, errors = None, errors + [f"ctl:{exc!r}"]
    out = {"job": list(args), "variant": variant, "control": control, "errors": errors}
    if variant and control:
        out["paired_gain"] = (variant["ours"] - variant["theirs"]) - (control["ours"] - control["theirs"])
    return out


def main():
    stage = sys.argv[1]
    RESULTS.mkdir(parents=True, exist_ok=True)
    if stage == "s0":
        jobs = [("identity", "v53", seed, seat) for seed in S0_SEEDS for seat in (0, 1)]
    elif stage == "s1":
        jobs = [("P2", "v53", seed, seat) for seed in S1_SEEDS for seat in (0, 1)]
    else:
        jobs = [("P2", exam, seed, seat) for exam in EXAMINERS for seed in S2_SEEDS for seat in (0, 1)]
    with cf.ProcessPoolExecutor(max_workers=6) as pool:
        rows = list(pool.map(job, jobs))
    if stage == "s0":
        bad = [r for r in rows if r["errors"] or not r["variant"]
               or r["variant"]["ours"] != r["control"]["ours"]]
        print("S0", "PASS" if not bad else f"FAIL {bad[:2]}")
        (RESULTS / "s0.json").write_text(json.dumps({"instrument": "PASS" if not bad else "FAIL"}), encoding="utf-8")
    elif stage == "s1":
        clean = [r for r in rows if not r["errors"] and r["variant"] and not r["variant"]["bad"]]
        live = [r for r in clean if r["variant"]["census"]["sell_adds"] >= 1]
        report = {"games": len(rows), "clean": len(clean), "live_games": len(live),
                  "executable": len(clean) >= 30 and len(live) >= 8}
        (RESULTS / "s1_census.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
        print("S1", report)
    else:
        (RESULTS / "s2_rows.json").write_text(json.dumps(rows), encoding="utf-8")
        failed = [r["job"] for r in rows if r["errors"] or "paired_gain" not in r]
        summary = {"errors": failed[:8], "failed": len(failed)}
        for exam in EXAMINERS:
            rows_e = [r for r in rows if r["job"][1] == exam and "paired_gain" in r]
            clusters = {}
            for r in rows_e:
                clusters.setdefault(r["job"][2], []).append(r["paired_gain"])
            means = [sum(v) / len(v) for v in clusters.values()]
            summary[exam] = {"clusters": len(means), "mean_gain": round(sum(means) / max(1, len(means))),
                             "positive": sum(1 for m in means if m > 0)}
        complete = all(summary[e]["clusters"] == len(S2_SEEDS) for e in EXAMINERS) and not failed
        passed = complete and all(summary[e]["mean_gain"] > 0 and summary[e]["positive"] >= 24
                                  for e in EXAMINERS)
        summary["S2_complete"] = complete
        summary["S2_pass"] = passed
        (RESULTS / "s2_gain.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
        print("S2", json.dumps(summary))


if __name__ == "__main__":
    main()
