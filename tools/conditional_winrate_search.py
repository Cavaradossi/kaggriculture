"""P11b — Win-rate re-test of the P8/P9 CONDITIONAL-strategy candidates.

Context (EXPERIMENT_HISTORY 16.19.19, 16.19.21):
  P4-P9 searched under the ABSOLUTE-REWARD 0.98 gate and scored 0 survivors.
  The competition objective is WIN RATE (COMPETITION_OVERVIEW.md:13), not coin
  gap. P10 switched to a win-rate Gate-B and found crop-mix survivors. BUT the
  win-rate gate was only ever applied to the crop-mix axis (unconditional caps).
  The P8 (conditional care routing) and P9 (joint strategic option) candidates —
  which the charter (16.19.4.3:889, 16.19.7:943) explicitly names as the
  intended distillation product ("compact IF rules", not another scalar set) — were
  NEVER re-tested under the correct (win-rate) gate. They showed large held-out
  gains (e.g. P8 uncared_herd d=9 herd OFF: held +6939 mean / +22170 min) but were
  killed by the absolute-reward gate on fragile seeds.

This tool re-runs those exact candidate configs under the SAME win-rate gate P10
used, to see whether they are STRICTLY_BETTER vs the (now distilled) champion. If
any passes, that compact conditional IF rule IS the charter's real distillation
artifact — far more aligned with "distill a strong strategy into compact params"
than the 2-cap unconditional tweak.

Infra: copied verbatim from tools/crop_mix_search.py (win-rate Gate-B), only the
grid (candidate specs) and the override call differ. Candidate = production policy
(main.agent) + temporary_overrides(**spec); opponent = unmodified production
main.py in an isolated interpreter (override never leaks). Paired win rate over
seeds 0..23, both seats. VERDICT STRICTLY_BETTER iff Wilson ci_low > 0.5 AND mean
non-regression vs the no-override control.

NOTE on current strategy.json: the candidate/opponent both read the on-disk
strategy.json (already distilled to w50_m15_s34 = wheat 50 / melon 15). So both
sides share those caps; the ONLY difference is the conditional override on the
candidate. This isolates the conditional behavior cleanly (is the IF rule better
than current production?). The control cell = both sides = current production.

Usage (any host with kaggle_environments==1.32.6 installed):
  .venv/bin/python tools/conditional_winrate_search.py --workers 10
  -> writes replay_catalog/references/conditional_p8p9_winrate.json
  -> prints per-candidate verdict; STRICTLY_BETTER = charter distillation candidate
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
# Pure helpers (copied verbatim from tools/crop_mix_search.py; no engine import).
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
# Isolated opponent agent (copied verbatim from crop_mix_search.py).
# ---------------------------------------------------------------------------

def _isolated_agent_worker(path, connection):
    try:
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
        self._connection.send((observation, configuration))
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
# Grid: the P8/P9 conditional candidates that the absolute-reward gate killed.
# Each spec is the FULL kwargs dict for strategy.temporary_overrides(**spec).
# ---------------------------------------------------------------------------

def _p8_cand(mode, day, herd_min, lhr, lht=None, lhf=None):
    """planner_behavior (conditional care routing) override spec."""
    pb = {
        "route_animal_care": True,
        "route_animal_care_mode": mode,
        "route_animal_care_day": day,
        "route_animal_care_herd_min": herd_min,
        "large_herd_redirect": lhr,
        "early_wheat_priority": False,  # fixed = production default (P8 design)
    }
    if lhr:
        pb["large_herd_threshold"] = lht
        pb["large_herd_crop_factor"] = lhf
    return {"layers": {"planner_behavior": True},
            "params_by_layer": {"planner_behavior": pb}}


def _p9_cand(zp, sp, staged_extra=None, zone_default=False):
    """route_zone activation + staged_land_expansion override spec (P9 joint option)."""
    rz = {"zone_penalty": 6, "shed_penalty": 4} if zone_default else {
        "zone_penalty": zp, "shed_penalty": sp}
    staged = dict(staged_extra or {})
    return {
        "routing": "zone",
        "layers": {"staged_land_expansion": True, "route_zone": True},
        "params_by_layer": {"route_zone": rz, "staged_land_expansion": staged},
    }


def build_grid():
    """The conditional candidates worth re-testing under the win-rate gate.

    Sourced from EXPERIMENT_HISTORY 16.19.16 (P8 table) and 16.19.18 (P9 table) — the
    rows with the largest held-out gains / highest ci_low under the (wrong)
    absolute-reward gate. If any is STRICTLY_BETTER here, it is the charter's
    intended compact-IF-rule distillation artifact.
    """
    cells = []
    # ---- P8: conditional care routing (planner_behavior) ----
    # uncared_herd d=9 herd OFF  -> held +6939 / +22170 (P8 best)
    cells.append((_p8_cand("uncared_herd", 9, 8, False), "p8_uncared_herd_d9_herdoff"))
    # uncared_herd d=9 h12/0.3   -> held +2847 / +8510
    cells.append((_p8_cand("uncared_herd", 9, 8, True, 12, 0.3), "p8_uncared_herd_d9_h12_03"))
    # uncared_herd d=9 h12/0.5   -> held +3542 / -3027
    cells.append((_p8_cand("uncared_herd", 9, 8, True, 12, 0.5), "p8_uncared_herd_d9_h12_05"))
    # uncared d=9 herd OFF       -> held -5248 / +4004 (P7-day reference behavior)
    cells.append((_p8_cand("uncared", 9, 8, False), "p8_uncared_d9"))
    # ---- P9: joint strategic option (route_zone + staged_land_expansion) ----
    # zp=8 sp=6  -> held +2162 / +5122 (P9 best)
    cells.append((_p9_cand(8, 6), "p9_zp8_sp6"))
    # zp=8 sp=2  -> held +1496 / +5122
    cells.append((_p9_cand(8, 2), "p9_zp8_sp2"))
    # zp=4 sp=6  -> held -3472 / -28755
    cells.append((_p9_cand(4, 6), "p9_zp4_sp6"))
    # crew 14    -> expansion_hands=14 on zone-default routing
    cells.append((_p9_cand(6, 4, {"expansion_hands": 14}, zone_default=True), "p9_crew14"))
    # land d=10  -> second_land_day=10 on zone-default routing
    cells.append((_p9_cand(6, 4, {"second_land_day": 10}, zone_default=True), "p9_land10"))
    # joint      -> zp4/4 + hands12 + land10
    cells.append((_p9_cand(4, 4, {"expansion_hands": 12, "second_land_day": 10}), "p9_joint"))
    return cells


# ---------------------------------------------------------------------------
# Single-cell evaluation (lazy engine import). One opponent process per cell.
# ---------------------------------------------------------------------------

def evaluate_cell(spec, family, opponent_path, seeds, workers=None):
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
                ctx = (
                    _strategy.temporary_overrides(**spec)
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
    tmp = tempfile.mkdtemp(prefix="conditional_p8p9_")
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
                print("  %d/%d %-26s ci_low=%.3f score=%.3f mean=%.0f min=%.0f "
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
    ap.add_argument("--output", default="replay_catalog/references/conditional_p8p9_winrate.json")
    args = ap.parse_args()

    opponent_path = args.opponent or os.path.join(ROOT, "main.py")
    seeds = [int(s) for s in args.seeds.split(",") if s != ""]
    # control first: no override = current production vs current production
    cells = [(None, "control_default")] + build_grid()
    jobs = [(spec, fam, opponent_path, seeds) for spec, fam in cells]
    workers = max(1, min(args.workers, len(jobs)))
    print("grid=conditional-p8p9 cells=%d seeds=%s workers=%d opponent=%s"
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
        print("%-26s ci_low=%.3f score=%.3f mean=%.0f verdict=%s"
              % (res["family"], res["ci_low"], res["paired_score"],
                 res["mean_reward"], verdict), flush=True)

    survivors = [r for r in ranked if r["verdict"] == "STRICTLY_BETTER"]
    out = {
        "grid": "conditional-p8p9 (win-rate Gate-B re-test)",
        "gate": ("paired win rate vs champion (seeds 0..23, 2 seats) "
                 "Wilson ci_low > 0.5 AND mean non-regression vs control. "
                 "This re-tests P8/P9 conditional candidates under the CORRECT "
                 "(win-rate) gate per EXPERIMENT_HISTORY 16.19.19."),
        "n_cells": len(cells),
        "n_survivors": len(survivors),
        "workers": workers,
        "seconds": round(dt, 2),
        "opponent": os.path.abspath(opponent_path),
        "baseline": baseline,
        "ranked": ranked,
        "survivors": survivors,
        "note": ("0 survivors => the conditional candidates also fail the win-rate "
                 "gate (fragile-seed regression caps win-rate <0.5); do NOT promote, "
                 "do NOT edit strategy.json, do NOT submit. "
                 ">=1 survivor => that compact conditional IF rule IS the charter "
                 "distillation artifact; synthesize it into the planner_behavior / "
                 "route_zone default params (three-layer controller per MODELING 3.83)."),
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
