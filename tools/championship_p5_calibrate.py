#!/usr/bin/env python3
"""Terminal-value calibration on 1106-1109. Does not select beam width/depth."""
from __future__ import annotations

import argparse
import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from kaggle_environments import make  # noqa: E402
from src.agent.contracts import RunMode, set_run_mode  # noqa: E402
from src.agent.policy import reset_sessions  # noqa: E402
from tools.championship_oracle import write_summary  # noqa: E402
from tools.daily_beam import BEAM_MACROS, rollout_one_day, terminal_score  # noqa: E402
from tools.engine_day_teacher import obs_for, pass_agent  # noqa: E402
from tools.obs_codec import farm_money  # noqa: E402
from tools.reverify_survivor import _parse_seeds  # noqa: E402
from src.agent.policy import agent as prod  # noqa: E402

RESULTS = os.path.join(
    ROOT, "src", "agent", "experiments", "results", "championship",
)


def spearman(xs, ys):
    n = len(xs)
    if n < 2:
        return 0.0
    rx = {v: i for i, v in enumerate(sorted(range(n), key=lambda i: xs[i]))}
    ry = {v: i for i, v in enumerate(sorted(range(n), key=lambda i: ys[i]))}
    sx = [rx[i] for i in range(n)]
    sy = [ry[i] for i in range(n)]
    mx = sum(sx) / n
    my = sum(sy) / n
    num = sum((a - mx) * (b - my) for a, b in zip(sx, sy))
    denx = sum((a - mx) ** 2 for a in sx) ** 0.5
    deny = sum((b - my) ** 2 for b in sy) ** 0.5
    if denx == 0 or deny == 0:
        return 0.0
    return num / (denx * deny)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", default="1106-1109")
    ap.add_argument("--out", default=os.path.join(RESULTS, "phase5_calibration.json"))
    args = ap.parse_args()
    seeds = _parse_seeds(args.seeds)
    set_run_mode(RunMode.LOCAL_DEV)
    t0 = time.perf_counter()
    rows = []
    for seed in seeds:
        reset_sessions()
        env = make("kaggriculture", configuration={"seed": int(seed)})
        while int(getattr(env.state[0].observation, "day", 0) or 0) < 8:
            env.step([prod(obs_for(env, 0), {}), pass_agent(obs_for(env, 1), {})])
        true = []
        scores = {"A": [], "B": [], "C": []}
        for option in BEAM_MACROS:
            reset_sessions()
            clone = __import__("copy").deepcopy(env)
            rec = rollout_one_day(clone, 0, option, pass_agent)
            # Continue production vs pass to a later day for a noisy true margin proxy.
            for _ in range(24 * 4):
                if getattr(clone, "done", False):
                    break
                clone.step([prod(obs_for(clone, 0), {}), pass_agent(obs_for(clone, 1), {})])
            true_margin = farm_money(clone, 0) - farm_money(clone, 1)
            true.append(true_margin)
            for kind in scores:
                scores[kind].append(terminal_score(rec, kind))
        row = {"seed": int(seed), "true_margin": true, "scores": scores,
               "rho": {k: spearman(scores[k], true) for k in scores}}
        rows.append(row)
        print("cal s%d rho=%s" % (seed, row["rho"]), flush=True)
    mean_rho = {
        k: sum(r["rho"][k] for r in rows) / len(rows) for k in ("A", "B", "C")
    }
    best = max(mean_rho, key=mean_rho.get)
    payload = {
        "experiment_id": "CHAMP-P5",
        "note": "Calibration seeds only. Do not use to pick beam width/depth.",
        "mean_rho": mean_rho,
        "selected_terminal": best if mean_rho[best] > mean_rho["A"] else "A",
        "rows": rows,
        "elapsed_s": round(time.perf_counter() - t0, 3),
    }
    write_summary(args.out, payload)
    print("wrote %s selected=%s" % (args.out, payload["selected_terminal"]))
    return 0


if __name__ == "__main__":
    sys.exit(main() or 0)
