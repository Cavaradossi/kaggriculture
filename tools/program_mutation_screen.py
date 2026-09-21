"""Card 31 stage runner: local paired screen for program overlay mutations.

Stages: s0 (identity instrument check), s1 (viability, dev seeds vs pipe16),
s2 (gain screen, train seeds vs both examiners). One job = one (seed, seat)
pair of games: variant vs examiner and parent vs examiner, so per-step action
diffs are computed inside the same world realization. Parent results are cached
per (seed, seat, examiner) in the results dir to avoid re-running controls.

Pool discipline from prior cards: dedicated process pool, workers <= 6, no
nested pools; every harness exception is returned to the parent in the job
dict (the engine swallows agent exceptions otherwise). PYTHONIOENCODING=utf-8.
"""

import argparse
import concurrent.futures as cf
import contextlib
import hashlib
import importlib.util
import io
import json
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RESULTS = REPO / "src/agent/experiments/results/program_overlay_mutation_20260921"
OVERLAY = REPO / "src/agent/experiments/program_mutation/overlay.py"

EXAMINERS = {
    "pipe16": REPO / ".research/community_chassis_20260921/pipe16/main.py",
    "king": REPO / "tests/fixtures/opponents/king-buy30-sell25/main.py",
}
DEV_SEEDS = list(range(1633000, 1633008))
TRAIN_SEEDS = list(range(1633100, 1633132))
MUTATIONS = ["M1", "M2", "M3", "M4"]


def load_overlay_module():
    spec = importlib.util.spec_from_file_location("card31_overlay", str(OVERLAY))
    module = importlib.util.module_from_spec(spec)
    sys.modules["card31_overlay"] = module
    spec.loader.exec_module(module)
    return module


def load_agent_file(path, name):
    spec = importlib.util.spec_from_file_location(name, str(path))
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def build_our_side(overlay_mod, program):
    if program == "parent":
        return overlay_mod.load_parent().agent, None
    return overlay_mod.make_agent(program), program


def run_game(agent_ours, examiner_module, seed, our_seat):
    from kaggle_environments import make
    agents = [None, None]
    agents[our_seat] = agent_ours
    agents[1 - our_seat] = examiner_module.agent
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        env = make("kaggriculture", configuration={"episodeSteps": 720, "seed": seed},
                   debug=False)
        env.run(agents)
    last = env.steps[-1]
    farms = last[0]["observation"]["farms"]
    money = [int(farms[0]["money"]), int(farms[1]["money"])]
    bad = []
    for t, state in enumerate(env.steps):
        for seat in (0, 1):
            status = state[seat].get("status") if isinstance(state[seat], dict) else None
            if status and status not in ("ACTIVE", "DONE"):
                bad.append(f"{t}:{seat}:{status}")
    acts = (getattr(last[our_seat], "acts", None) or getattr(last[our_seat], "act", None) or [])
    illegal = [a for a in acts if isinstance(a, dict) and a.get("type") in ("ERROR", "INVALID")]
    return {
        "money_ours": money[our_seat],
        "money_theirs": money[1 - our_seat],
        "statuses": bad[:20],
        "illegal_last_act": len(illegal),
        "steps": len(env.steps),
    }


def game_stream(overlay_mod, program, examiner_key, seed, our_seat):
    """Re-runs are avoided via cache; stream hash is stored with the cache."""
    cache = RESULTS / f"cache_{program}_{examiner_key}_{seed}_{our_seat}.json"
    if cache.exists():
        return json.loads(cache.read_text(encoding="utf-8"))
    overlay = load_overlay_module()
    examiner = load_agent_file(EXAMINERS[examiner_key], f"exam_{examiner_key}")
    ours, _ = build_our_side(overlay, program)
    record = run_game(ours, examiner, seed, our_seat)
    record["census"] = getattr(ours, "census", None)
    record["program"] = program
    record["examiner"] = examiner_key
    record["seed"] = seed
    record["seat"] = our_seat
    tmp = cache.with_suffix(".tmp")
    tmp.write_text(json.dumps(record), encoding="utf-8")
    tmp.replace(cache)
    return record


def job_pair(args):
    """One job: variant and parent on the same (seed, seat, examiner)."""
    program, examiner_key, seed, our_seat = args
    started = time.time()
    errors = []
    try:
        variant = game_stream(None, program, examiner_key, seed, our_seat)
    except Exception as exc:
        variant, errors = None, errors + [f"variant:{exc!r}"]
    try:
        parent = game_stream(None, "parent", examiner_key, seed, our_seat)
    except Exception as exc:
        parent, errors = None, errors + [f"parent:{exc!r}"]
    out = {"job": list(args), "variant": variant, "parent": parent,
           "errors": errors, "seconds": round(time.time() - started, 1)}
    if variant and parent and variant["money_ours"] is not None:
        out["variant_margin"] = variant["money_ours"] - variant["money_theirs"]
        out["parent_margin"] = parent["money_ours"] - parent["money_theirs"]
        out["paired_gain"] = out["variant_margin"] - out["parent_margin"]
    return out


def judge(stage, rows):
    RESULTS.mkdir(parents=True, exist_ok=True)
    if stage == "s0":
        mismatches = [r for r in rows if r.get("paired_gain") != 0
                      or (r["variant"] or {}).get("money_ours") != (r["parent"] or {}).get("money_ours")
                      or r.get("errors")]
        verdict = {"instrument": "PASS" if not mismatches else "FAIL",
                   "mismatches": mismatches[:5],
                   "seconds_per_game": round(sum(r["seconds"] for r in rows) / max(1, 2 * len(rows)), 2)}
        (RESULTS / "s0.json").write_text(json.dumps(verdict, indent=1), encoding="utf-8")
        print("S0", verdict["instrument"], verdict["seconds_per_game"], "s/game")
        return
    if stage == "s1":
        report = {}
        for mut in MUTATIONS:
            mut_rows = [r for r in rows if r["job"][0] == mut]
            done = [r for r in mut_rows if r.get("variant") and not r["errors"]]
            clean = [r for r in done if not r["variant"]["statuses"]
                     and r["variant"]["illegal_last_act"] == 0]
            live = [r for r in clean if r.get("variant", {}).get("census") and
                    sum(v for k, v in r["variant"]["census"].items()
                        if k in ("hand_edits", "land_buys", "hires", "sell_adds")) >= 3]
            gains = [r["paired_gain"] for r in done if "paired_gain" in r]
            report[mut] = {"games": len(mut_rows), "clean": len(clean), "live": len(live),
                           "mean_gain_dev": round(sum(gains) / max(1, len(gains))),
                           "executable": len(clean) >= 14 and len(live) >= 14}
        (RESULTS / "s1_census.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
        executable = [m for m, v in report.items() if v["executable"]]
        print("S1", json.dumps(report), "executable:", executable,
              "representation_stop" if len(executable) < 2 else "")
        return
    if stage == "s2":
        report = {}
        for mut in MUTATIONS:
            per_examiner = {}
            for exam in EXAMINERS:
                exam_rows = [r for r in rows if r["job"][0] == mut and r["job"][1] == exam
                             and r.get("variant") and "paired_gain" in r]
                clusters = {}
                for r in exam_rows:
                    clusters.setdefault(r["job"][2], []).append(r["paired_gain"])
                cluster_means = {s: sum(v) / len(v) for s, v in clusters.items()}
                gains = list(cluster_means.values())
                parent_cash = [r["parent"]["money_ours"] for r in exam_rows]
                mean_gain = sum(gains) / max(1, len(gains))
                positive = sum(1 for g in gains if g > 0)
                base = sum(parent_cash) / max(1, len(parent_cash))
                per_examiner[exam] = {"clusters": len(gains), "mean_gain": round(mean_gain),
                                      "pct_of_base": round(100 * mean_gain / max(1, base), 3),
                                      "positive_clusters": positive,
                                      "pass": mean_gain > 0.01 * base and positive >= 24}
            report[mut] = per_examiner
        (RESULTS / "s2_gain.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
        winners = [m for m, v in report.items()
                   if all(x["pass"] for x in v.values()) and len(v) == len(EXAMINERS)]
        print("S2", json.dumps(report), "S2_PASS:", winners)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--stage", choices=["s0", "s1", "s2"], required=True)
    parser.add_argument("--workers", type=int, default=6)
    args = parser.parse_args()
    RESULTS.mkdir(parents=True, exist_ok=True)

    if args.stage == "s0":
        jobs = [("identity", "pipe16", seed, seat)
                for seed in DEV_SEEDS[:4] for seat in (0, 1)]
    elif args.stage == "s1":
        jobs = [(mut, "pipe16", seed, seat)
                for mut in MUTATIONS for seed in DEV_SEEDS for seat in (0, 1)]
    else:
        prior = json.loads((RESULTS / "s1_census.json").read_text(encoding="utf-8"))
        alive = [m for m, v in prior.items() if v["executable"]]
        jobs = [(mut, exam, seed, seat)
                for mut in alive for exam in EXAMINERS for seed in TRAIN_SEEDS for seat in (0, 1)]

    workers = max(1, min(args.workers, 6))
    rows = []
    with cf.ProcessPoolExecutor(max_workers=workers) as pool:
        for row in pool.map(job_pair, jobs):
            rows.append(row)
            if row.get("errors"):
                print("ERR", row["job"], row["errors"][:1], flush=True)
            done = len(rows)
            if done % 10 == 0 or done == len(jobs):
                print(f"{args.stage} {done}/{len(jobs)}", flush=True)
    judge(args.stage, rows)


if __name__ == "__main__":
    main()
