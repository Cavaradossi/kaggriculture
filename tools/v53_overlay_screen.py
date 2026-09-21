"""Card 33 screen: V53 overlay deltas (N1 land front-load, N2 sell fronting).

Stages s0/s1/s2 exactly as gated in
src/agent/experiments/prereg/v53_overlay_delta_20260921.json. Every job runs
candidate and identity control on the same (seed, seat, examiner); identity
finals are cached. File-based main guard for Windows spawn; pool size 6.
"""
import concurrent.futures as cf
import contextlib
import importlib.util
import io
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "src/agent/experiments/results/v53_overlay_delta_20260921"
OVERLAY = ROOT / "src/agent/experiments/v53_overlay/overlay33.py"
BARE_V53 = ".research/currentgen_matrix_pack/v53_main.py"
EXAMINERS = {
    "pipe16": ".research/community_chassis_20260921/pipe16/main.py",
    "v50": ".research/currentgen_matrix_pack/v50_main.py",
}
S0_SEEDS = list(range(1640300, 1640304))
S1_SEEDS = list(range(1640300, 1640316))
S2_SEEDS = list(range(1640400, 1640432))


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, str(ROOT / path))
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def one_game(agent_ours, examiner_agent, seed, our_seat):
    from kaggle_environments import make
    agents = [None, None]
    agents[our_seat] = agent_ours
    agents[1 - our_seat] = examiner_agent
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        env = make("kaggriculture", configuration={"episodeSteps": 720, "seed": seed}, debug=False)
        env.run(agents)
    farms = env.steps[-1][0]["observation"]["farms"]
    bad = [f"{t}:{s.get('status')}" for t, state in enumerate(env.steps) for s in state
           if isinstance(s, dict) and s.get("status") not in (None, "ACTIVE", "DONE")]
    return {"ours": int(farms[our_seat]["money"]), "theirs": int(farms[1 - our_seat]["money"]),
            "bad": bad[:5]}


def identity_cache_path(examiner, seed, seat):
    return RESULTS / f"ident_{examiner}_{seed}_{seat}.json"


def run_identity(examiner_mod_path, seed, seat):
    cache = identity_cache_path(Path(examiner_mod_path).stem if False else examiner_mod_path, seed, seat)
    named = RESULTS / f"ident_{examiner_mod_path.replace('/', '_')}_{seed}_{seat}.json"
    if named.exists():
        return json.loads(named.read_text(encoding="utf-8"))
    overlay = load(OVERLAY, "ov33")
    v53 = load(BARE_V53, "bare_v53")
    exam = load(examiner_mod_path, "exam")
    record = one_game(v53.agent, exam.agent, seed, seat)
    named.parent.mkdir(parents=True, exist_ok=True)
    named.write_text(json.dumps(record), encoding="utf-8")
    return record


def run_variant(mutation, examiner_mod_path, seed, seat):
    overlay = load(OVERLAY, "ov33v")
    exam = load(examiner_mod_path, "examv")
    agent = overlay.make_agent(mutation)
    record = one_game(agent, exam.agent, seed, seat)
    record["census"] = dict(agent.census)
    return record


def job(args):
    mutation, examiner_key, seed, seat = args
    path = EXAMINERS[examiner_key] if examiner_key != "pipe16_vs_bare" else EXAMINERS["pipe16"]
    errors = []
    try:
        variant = run_variant(mutation, path, seed, seat)
    except Exception as exc:
        variant, errors = None, errors + [f"variant:{exc!r}"]
    try:
        ident = run_identity(path, seed, seat)
    except Exception as exc:
        ident, errors = None, errors + [f"ident:{exc!r}"]
    out = {"job": list(args), "variant": variant, "identity": ident, "errors": errors}
    if variant and ident:
        out["paired_gain"] = (variant["ours"] - variant["theirs"]) - (ident["ours"] - ident["theirs"])
    return out


def judge(stage, rows):
    if stage == "s0":
        ok = all(r["variant"] and r["identity"] and r["variant"]["ours"] == r["identity"]["ours"]
                 and not r["errors"] for r in rows)
        print("S0", "PASS" if ok else "FAIL",
              [r["job"] for r in rows if not (r["variant"] and r["identity"]
                                              and r["variant"]["ours"] == r["identity"]["ours"])][:4])
        RESULTS.joinpath("s0.json").write_text(json.dumps({"instrument": "PASS" if ok else "FAIL"}),
                                               encoding="utf-8")
        return
    if stage == "s1":
        report = {}
        for mut in ("N1", "N2"):
            rows_m = [r for r in rows if r["job"][0] == mut]
            clean = [r for r in rows_m if r["variant"] and not r["errors"] and not r["variant"]["bad"]]
            live = [r for r in clean if sum(v for k, v in r["variant"]["census"].items()
                                            if k in ("land_adds", "sell_adds")) >= 1]
            report[mut] = {"games": len(rows_m), "clean": len(clean),
                           "live": sum(1 for r in live if True), "live_of_16": len(live),
                           "executable": len(clean) >= 14 and len(live) >= 8}
        (RESULTS / "s1_census.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
        print("S1", json.dumps(report))
        return
    summary = {}
    for mut in ("N1", "N2"):
        per = {}
        for exam in ("pipe16", "v50"):
            rows_m = [r for r in rows if r["job"][0] == mut and r["job"][1] == exam and "paired_gain" in r]
            clusters = {}
            for r in rows_m:
                clusters.setdefault(r["job"][2], []).append(r["paired_gain"])
            means = [sum(v) / len(v) for v in clusters.values()]
            per[exam] = {"clusters": len(means), "mean_gain": round(sum(means) / max(1, len(means))),
                         "positive": sum(1 for m in means if m > 0)}
        summary[mut] = per
    (RESULTS / "s2_gain.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
    print("S2", json.dumps(summary))


def main():
    stage = sys.argv[1]
    RESULTS.mkdir(parents=True, exist_ok=True)
    if stage == "s0":
        jobs = [("identity", "pipe16", seed, seat) for seed in S0_SEEDS for seat in (0, 1)]
    elif stage == "s1":
        jobs = [(mut, "pipe16", seed, seat) for mut in ("N1", "N2") for seed in S1_SEEDS for seat in (0, 1)]
    else:
        alive = json.loads((RESULTS / "s1_census.json").read_text(encoding="utf-8"))
        keep = [m for m, v in alive.items() if v["executable"]]
        jobs = [(mut, exam, seed, seat) for mut in keep for exam in ("pipe16", "v50")
                for seed in S2_SEEDS for seat in (0, 1)]
    rows = []
    with cf.ProcessPoolExecutor(max_workers=6) as pool:
        for row in pool.map(job, jobs):
            rows.append(row)
    judge(stage, rows)


if __name__ == "__main__":
    main()
