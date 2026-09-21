"""Card 32: current-generation pairwise matrix (V53 / V50 / pipe16 / parent).

Protocol, seeds and decision rules R1-R4 are fixed by
src/agent/experiments/prereg/currentgen_pairwise_matrix_20260921.json.
"""
import concurrent.futures as cf
import contextlib
import importlib.util
import io
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PACKS = {
    "v53": ".research/currentgen_matrix_pack/v53_main.py",
    "v50": ".research/currentgen_matrix_pack/v50_main.py",
    "pipe16": ".research/community_chassis_20260921/pipe16/main.py",
    "parent": "main.py",
}
SEEDS = list(range(1640100, 1640116))
OUT = ROOT / "src/agent/experiments/results/currentgen_pairwise_matrix_20260921"


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, str(ROOT / path))
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def game(job):
    left, right, seed = job
    try:
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            from kaggle_environments import make
            agents = [load(PACKS[left], f"{left}_{seed}").agent,
                      load(PACKS[right], f"{right}_{seed}").agent]
            env = make("kaggriculture", configuration={"episodeSteps": 720, "seed": seed},
                       debug=False)
            env.run(agents)
            farms = env.steps[-1][0]["observation"]["farms"]
            bad = [f"{t}:{s['status']}" for t, state in enumerate(env.steps) for s in state
                   if isinstance(s, dict) and s.get("status") not in (None, "ACTIVE", "DONE")]
            return {"left": left, "right": right, "seed": seed,
                    "left_money": int(farms[0]["money"]), "right_money": int(farms[1]["money"]),
                    "bad": bad[:5]}
    except Exception as exc:
        return {"left": left, "right": right, "seed": seed, "error": repr(exc)[:200]}


def main():
    jobs = []
    names = list(PACKS)
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            for seed in SEEDS:
                jobs.append((names[i], names[j], seed))
                jobs.append((names[j], names[i], seed))  # mirrored seat placement
    rows = []
    with cf.ProcessPoolExecutor(max_workers=6) as pool:
        for row in pool.map(game, jobs):
            rows.append(row)
    problems = [r for r in rows if "error" in r or r.get("bad")]
    pairs = {}
    for r in rows:
        if r in problems:
            continue
        key = "|".join(sorted((r["left"], r["right"])))
        perspective = 1 if r["left"] == key.split("|")[0] else -1
        margin = perspective * (r["left_money"] - r["right_money"])
        pairs.setdefault(key, {}).setdefault(r["seed"], []).append(margin)
    summary = {}
    for key, clusters in pairs.items():
        first, second = key.split("|")
        wins = draws = losses = 0
        margins = []
        for seed, ms in clusters.items():
            mean = sum(ms) / len(ms)
            margins.append(mean)
            if mean > 0:
                wins += 1
            elif mean == 0:
                draws += 1
            else:
                losses += 1
        summary[key] = {"first_pack": first, "second_pack": second, "clusters": len(clusters),
                        f"{first}_wins": wins, "draws": draws, f"{second}_wins": losses,
                        "mean_margin_first_minus_second": round(sum(margins) / len(margins))}
    verdict = {"problems": problems[:6], "problem_count": len(problems),
               "tooling_stop_R3": len(problems) > 2, "matrix": summary}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "matrix.json").write_text(json.dumps({"rows": rows, "verdict": verdict}, indent=1))
    print(json.dumps(verdict, indent=1))


if __name__ == "__main__":
    main()
