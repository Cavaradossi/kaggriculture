"""P10 Gate search over the CROP-MIX (strategy-decision granularity) axis.

This is the first search run under the *win-rate* Gate-B definition
(EXPERIMENT_HISTORY 16.19.19), not the absolute-reward 0.98 gate used by P4-P9.

Why a new gate at all?
  - COMPETITION_OVERVIEW.md:13: the real objective is WIN RATE vs a skill-rated
    opponent pool, "final ranking looks only at win/draw/loss, not the coin
    gap". Absolute reward is a proxy that has been driving P4-P9 to 0 survivors.
  - EXPERIMENT_HISTORY 16.1: the crop-mix axis (25W/15M/12C/8T/12S) already passed
    GATE-ISO-001 with 24/24 wins, Wilson lower 0.862 -- under a *win-rate*
    gate. P4-P9 searched the wrong objective.
  - strategy.json _note already concedes the real promotion bar is paired
    win rate vs an opponent library, not the frozen-pool absolute-reward gate.

Gate (Gate B, win-rate reconstruction):
  - candidate = current production policy (main.agent) with crop caps overridden
    via `temporary_overrides` on the `staged_land_expansion` layer.
  - opponent = unmodified production policy (main.py loaded in an isolated
    interpreter, so the override never leaks to the opponent seat).
  - paired win rate over seeds 0..23 (2 seats each -> 12 independent clusters).
  - VERDICT STRICTLY_BETTER (== survivor) iff Wilson ci_low > 0.5 AND mean
    reward does not regress vs the no-override baseline.

This tool is SELF-CONTAINED: it copies the pure helpers (wilson_ci,
classify_verdict, seed_cluster_summary) and IsolatedFileAgent from
winrate_gate.py so it can be compiled/audited on a machine without the
kaggle engine. Engine imports are lazy (inside run functions) so the module
imports cleanly even where kaggle_environments is absent.

Usage (Cursor / Windows, engine installed):
  .venv/Scripts/python.exe tools/crop_mix_search.py --workers 10
  -> writes replay_catalog/references/crop_mix_p10_search.json
  -> prints per-cell verdict; survivors = cells with STRICTLY_BETTER
"""

import argparse
import json
import math
import multiprocessing as mp
import os
import shutil
import sys
import tempfile
import time
import traceback
from contextlib import nullcontext

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

# ---------------------------------------------------------------------------
# Pure helpers (copied verbatim from tools/winrate_gate.py; no engine import).
# ---------------------------------------------------------------------------

def wilson_ci(k, n, z=1.96):
    """Wilson score interval for a binomial proportion k/n."""
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    denom = 1 + z * z / n
    center = (p + z * z / (2 * n)) / denom
    margin = (z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))) / denom
    return (max(0.0, center - margin), min(1.0, center + margin))


def classify_verdict(ci_low, ci_high, mean_reward, min_reward, crashes,
                     baseline=None):
    """STRICTLY_BETTER iff ci_low > 0.5 AND mean non-regressed.

    Remaining semantics mirror winrate_gate: WORSE if ci_high < 0.5 or mean
    regressed; otherwise INCONCLUSIVE (never an upgrade).
    """
    if crashes:
        return "WORSE (crash)"
    if baseline:
        bmean = baseline.get("mean_reward")
        bmin = baseline.get("min_reward")
        if bmean is not None and mean_reward < bmean:
            return "WORSE (mean regressed)"
        if bmin is not None and min_reward < bmin:
            return "WORSE (min regressed)"
    if ci_low > 0.5:
        return "STRICTLY_BETTER"
    if ci_high < 0.5:
        return "WORSE"
    return "INCONCLUSIVE"


def seed_cluster_summary(games):
    """Collapse mirrored seats into independent, seat-balanced seed outcomes."""
    margins = {}
    for seed, candidate_reward, opponent_reward, _status in games:
        margins.setdefault(seed, []).append(candidate_reward - opponent_reward)
    rows = []
    for seed in sorted(margins):
        margin = sum(margins[seed])
        outcome = 1.0 if margin > 0 else 0.5 if margin == 0 else 0.0
        rows.append({"cluster": seed, "games": len(margins[seed]),
                     "margin_sum": margin, "outcome": outcome})
    n = len(rows)
    wins = sum(row["outcome"] == 1.0 for row in rows)
    draws = sum(row["outcome"] == 0.5 for row in rows)
    losses = sum(row["outcome"] == 0.0 for row in rows)
    score = (wins + 0.5 * draws) / n if n else 0.0
    low, high = wilson_ci(wins + 0.5 * draws, n)
    return {"n": n, "wins": wins, "draws": draws, "losses": losses,
            "paired_score": score, "ci_low": low, "ci_high": high,
            "rows": rows}


# ---------------------------------------------------------------------------
# Isolated opponent agent (copied from winrate_gate.py; lazy engine import).
# ---------------------------------------------------------------------------

def _isolated_agent_worker(path, connection):
    try:
        for _k, _v in (
            ("OPENBLAS_NUM_THREADS", "1"),
            ("OMP_NUM_THREADS", "1"),
            ("MKL_NUM_THREADS", "1"),
            ("NUMEXPR_NUM_THREADS", "1"),
        ):
            os.environ.setdefault(_k, _v)
        root = os.path.dirname(os.path.abspath(path))
        os.chdir(root)
        for name in list(sys.modules):
            if name == "main" or name == "src" or name.startswith("src."):
                del sys.modules[name]
        sys.path[:] = [entry for entry in sys.path
                       if os.path.abspath(entry or os.curdir) != ROOT]
        sys.path.insert(0, root)
        namespace = {"__file__": path, "__name__": "__isolated_agent__"}
        with open(path, encoding="utf-8") as source:
            exec(compile(source.read(), path, "exec"), namespace)
        callables = [value for value in namespace.values() if callable(value)]
        if not callables:
            raise RuntimeError(f"no callable found in {path}")
        agent = callables[-1]
        connection.send(("ready", None))
        while True:
            message = connection.recv()
            if message is None:
                break
            observation, configuration = message
            connection.send(("action", agent(observation, configuration)))
    except BaseException:
        connection.send(("error", traceback.format_exc()))
    finally:
        connection.close()


class IsolatedFileAgent:
    def __init__(self, path):
        import traceback  # local import keeps module import engine-free
        context = mp.get_context("spawn")
        parent, child = context.Pipe()
        self._connection = parent
        self._process = context.Process(
            target=_isolated_agent_worker, args=(os.path.abspath(path), child),
            daemon=True,
        )
        self._process.start()
        kind, payload = self._connection.recv()
        if kind != "ready":
            self.close()
            raise RuntimeError(payload)

    def __call__(self, observation, configuration):
        from tools.obs_codec import encode_observation
        self._connection.send((encode_observation(observation), configuration))
        kind, payload = self._connection.recv()
        if kind == "error":
            raise RuntimeError(payload)
        return payload

    def close(self):
        if getattr(self, "_connection", None) is not None:
            try:
                self._connection.send(None)
            except (BrokenPipeError, EOFError, OSError):
                pass
            self._connection.close()
            self._connection = None
        if getattr(self, "_process", None) is not None:
            self._process.join(timeout=2)
            if self._process.is_alive():
                self._process.terminate()
                self._process.join(timeout=2)
            self._process = None

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()


# ---------------------------------------------------------------------------
# Grid definition: crop caps on the staged_land_expansion layer (already override-able).
# ---------------------------------------------------------------------------

def build_grid_p10():
    """Bounded crop-mix diagnostic grid.

    Three already-override-able caps (wheat_full_cap / melon_early_cap /
    strawberry_*_cap) are swept over three levels each, plus the all-default
    control. Strawberry pre/open/full are pinned to one value to keep the axis
    coherent across growth stages. CARROT/TOMATO stay at production (their caps
    are hardcoded in planner_day.py; a v2 grid can promote them once v1 shows
    a survivor under the win-rate gate).
    """
    wheat = [30, 40, 50]
    melon = [15, 20, 26]
    straw = [24, 34, 44]  # production = 34
    cells = []
    # default / control
    cells.append((None, "control_default"))
    for w in wheat:
        for m in melon:
            for s in straw:
                fam = "w%d_m%d_s%d" % (w, m, s)
                spec = {
                    "layers": {"staged_land_expansion": True},
                    "params_by_layer": {
                        "staged_land_expansion": {
                            "wheat_full_cap": w,
                            "melon_early_cap": m,
                            "strawberry_pre_cap": s,
                            "strawberry_open_cap": s,
                            "strawberry_full_cap": s,
                        }
                    },
                }
                cells.append((spec, fam))
    return cells


# ---------------------------------------------------------------------------
# Single-cell evaluation (lazy engine import). Serial, one opponent process per
# cell, reused across seeds -- keeps override leakage impossible (opponent runs
# in an isolated interpreter) while staying simple to debug.
# ---------------------------------------------------------------------------

def evaluate_cell(spec, family, opponent_path, seeds, workers=None):
    """Run both seat orientations for each seed; return a verdict dict.

    `spec is None` => control cell (no override): production policy vs the same
    production policy, used as the mean/min baseline for the non-regression
    clause. The opponent is always the unmodified main.py (isolated interpreter),
    so an override applied to the candidate never touches the opponent seat.
    """
    # Engine + policy imports are lazy so this module compiles without the engine.
    from kaggle_environments import make
    from src.agent.policy import agent as imported_candidate
    from src.agent.contracts import RunMode, set_run_mode
    from src.agent.policy import reset_sessions
    from src.agent import strategy as _strategy

    games = []
    with IsolatedFileAgent(opponent_path) as opponent:
        for seed in seeds:
            for cand_first in (True, False):
                set_run_mode(RunMode.LOCAL_DEV)
                reset_sessions()
                # Override MUST wrap env.run: temporary_overrides only holds
                # strategy._CACHE inside the with-block, and the candidate
                # reads caps during act(), not during make().
                ctx = (
                    _strategy.temporary_overrides(
                        layers=spec["layers"],
                        params_by_layer=spec["params_by_layer"],
                    )
                    if spec is not None
                    else nullcontext()
                )
                with ctx:
                    env = make("kaggriculture", configuration={"seed": seed})
                    agents = ([imported_candidate, opponent] if cand_first
                              else [opponent, imported_candidate])
                    env.run(agents)
                    own = 0 if cand_first else 1
                    other = 1 - own
                    games.append((
                        seed,
                        float(env.state[own].reward or 0.0),
                        float(env.state[other].reward or 0.0),
                        env.state[own].status,
                    ))
    clusters = seed_cluster_summary(games)
    n = clusters["n"]
    wins, draws, losses = clusters["wins"], clusters["draws"], clusters["losses"]
    paired_score = clusters["paired_score"]
    ci_low, ci_high = clusters["ci_low"], clusters["ci_high"]
    game_n = len(games)
    mean_cand = sum(cr for _, cr, _, _ in games) / game_n if game_n else 0.0
    min_cand = min((cr for _, cr, _, _ in games), default=0.0)
    crashes = sum(1 for _, _, _, st in games if st != "DONE")
    return {
        "family": family,
        "spec": spec,
        "n_clusters": n, "wins": wins, "draws": draws, "losses": losses,
        "paired_score": round(paired_score, 4),
        "ci_low": round(ci_low, 4), "ci_high": round(ci_high, 4),
        "mean_reward": round(mean_cand, 1), "min_reward": round(min_cand, 1),
        "crashes": crashes,
        "n_zero_reward": sum(1 for _, cr, _, _ in games if cr == 0.0),
        "verdict": classify_verdict(ci_low, ci_high, mean_cand, min_cand,
                                    crashes, baseline=None),
    }


def _eval_job(item):
    spec, family, opponent_path, seeds = item
    return evaluate_cell(spec, family, opponent_path, seeds)


def _eval_job_entry(item, dest):
    """Non-daemon worker entry: IsolatedFileAgent cannot spawn under a Pool."""
    try:
        res = _eval_job(item)
        with open(dest, "w", encoding="utf-8") as fh:
            json.dump(res, fh)
    except BaseException:
        with open(dest + ".err", "w", encoding="utf-8") as fh:
            fh.write(traceback.format_exc())
        raise


def _run_cells(jobs, workers):
    if workers <= 1:
        return [_eval_job(job) for job in jobs]
    ctx = mp.get_context("spawn")
    tmp = tempfile.mkdtemp(prefix="crop_mix_p10_")
    results = [None] * len(jobs)
    next_i = 0
    active = []
    done = 0
    try:
        while next_i < len(jobs) or active:
            while next_i < len(jobs) and len(active) < workers:
                dest = os.path.join(tmp, "%d.json" % next_i)
                proc = ctx.Process(
                    target=_eval_job_entry,
                    args=(jobs[next_i], dest),
                    daemon=False,
                )
                proc.start()
                active.append((proc, next_i, dest))
                next_i += 1
            time.sleep(0.5)
            still = []
            for proc, i, dest in active:
                if proc.is_alive():
                    still.append((proc, i, dest))
                    continue
                proc.join()
                err = dest + ".err"
                if proc.exitcode != 0:
                    msg = ""
                    if os.path.exists(err):
                        msg = open(err, encoding="utf-8").read()
                    raise SystemExit(
                        "cell %d failed exit=%s\n%s" % (i, proc.exitcode, msg))
                with open(dest, encoding="utf-8") as fh:
                    results[i] = json.load(fh)
                done += 1
                res = results[i]
                print("  %d/%d %-16s ci_low=%.3f score=%.3f mean=%.0f min=%.0f "
                      "crashes=%s"
                      % (done, len(jobs), res["family"], res["ci_low"],
                         res["paired_score"], res["mean_reward"],
                         res["min_reward"], res["crashes"]),
                      flush=True)
            active = still
        return results
    finally:
        for proc, _, _ in active:
            if proc.is_alive():
                proc.terminate()
                proc.join(timeout=2)
        shutil.rmtree(tmp, ignore_errors=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=10)
    ap.add_argument("--seeds", default="0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23")
    ap.add_argument("--opponent", default=None,
                    help="champion main.py path; default = ROOT/main.py")
    ap.add_argument("--output", default="replay_catalog/references/crop_mix_p10_search.json")
    args = ap.parse_args()

    opponent_path = args.opponent or os.path.join(ROOT, "main.py")
    seeds = [int(s) for s in args.seeds.split(",") if s != ""]
    cells = build_grid_p10()
    jobs = [(spec, fam, opponent_path, seeds) for spec, fam in cells]
    workers = max(1, min(args.workers, len(jobs)))
    print("grid=p10 cells=%d seeds=%s workers=%d opponent=%s"
          % (len(jobs), seeds, workers, opponent_path), flush=True)

    t0 = time.time()
    raw = _run_cells(jobs, workers)
    dt = time.time() - t0

    baseline = next(r for r in raw if r["family"] == "control_default")
    ranked = []
    for res in raw:
        if res["family"] == "control_default":
            ranked.append(res)
            continue
        verdict = classify_verdict(
            res["ci_low"], res["ci_high"], res["mean_reward"], res["min_reward"],
            res["crashes"], baseline=baseline)
        res["verdict"] = verdict
        ranked.append(res)
        print("%-16s ci_low=%.3f score=%.3f mean=%.0f verdict=%s"
              % (res["family"], res["ci_low"], res["paired_score"],
                 res["mean_reward"], verdict), flush=True)

    survivors = [r for r in ranked if r["verdict"] == "STRICTLY_BETTER"]
    out = {
        "grid": "p10",
        "gate": ("paired win rate vs champion (seeds 0..23, 2 seats) "
                 "Wilson ci_low > 0.5 AND mean non-regression vs control. "
                 "This is the win-rate Gate-B reconstruction per EXPERIMENT_HISTORY 16.19.19."),
        "n_cells": len(cells),
        "n_survivors": len(survivors),
        "workers": workers,
        "seconds": round(dt, 2),
        "opponent": os.path.abspath(opponent_path),
        "baseline": baseline,
        "ranked": ranked,
        "survivors": survivors,
        "note": ("0 survivors => crop-mix axis also exhausted under win-rate "
                 "gate; do NOT promote, do NOT edit strategy.json, do NOT submit. "
                 ">=1 survivor => that crop-cap combination is the distillation "
                 "artifact; report it for P11 distillation into default params."),
    }
    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)
    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)
    print("---")
    print("survivors=%d / %d" % (len(survivors), len(cells)))
    print("wrote %s" % args.output)


if __name__ == "__main__":
    mp.freeze_support()
    main()
