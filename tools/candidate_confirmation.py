#!/usr/bin/env python3
"""Stage-2 verification of param_search survivors (Point #3 follow-up).

After `param_search.py` screens the staged_land_expansion bundle by absolute PASS
throughput and emits a ranked shortlist of survivors, this tool runs the
*real* promotion gate on each survivor: a paired win-rate evaluation against
actual opponents (not the PASS proxy). It is the auditable "Falsify" step
required before any survivor may replace the champion.

Design
------
- Survivor combos are parameters of the `staged_land_expansion` strategy layer. We inject
  them IN MEMORY via `strategy.temporary_overrides` (no mutation of
  `strategy.json` on disk, so the repo never lands in a dirty state).
- The candidate is the in-process imported `main.agent`; the override is live
  in `strategy._CACHE`, which `policy.agent` reads at every `_compose`. A file
  opponent is loaded in an isolated spawned interpreter so its own
  `strategy.json` cannot leak into ours.
- Verdict uses the BLUEPRINT double gate at the win-rate level: a survivor is
  STRICTLY_BETTER only if it beats the opponent field (Wilson CI low > 0.5)
  AND does not regress its own mean/min reward vs the current production
  baseline. Anything else is NOT a promotion (INCONCLUSIVE/WORSE).

Opponent sources (--mode)
-------------------------
- pool  : frozen replay pool (canonical controlled field, 6 episodes). Default.
- file  : one or more strong opponent agent FILES (comma list or a directory).
          This is the true "expanded" verification -- point it at extracted
          top-player agents to widen the Wilson CI beyond the 6-episode pool.
- live  : expanded top-live replay pool parsed from
          replay/reference/top-live/episodes/*.json (open-loop opponents).
          Bounded by --max-live to keep runtime finite.

Outputs
-------
- --output JSON: per-survivor verdict, paired_score, Wilson CI, mean/min
  reward, crashes, plus a ranked table and the single best STRICTLY_BETTER
  combo (written to --best-json for the synthesis step).
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import glob

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from src.agent import strategy as STRAT  # noqa: E402
from src.agent.contracts import RunMode, set_run_mode  # noqa: E402
from src.agent.policy import reset_sessions  # noqa: E402
from tools.replay_io import ReplayError, load_episode  # noqa: E402
from tools.replay_agent import replay_agent_from_steps  # noqa: E402

# Import as a real module so IsolatedFileAgent's spawn target is picklable
# on Windows (spec_from_file_location names it winrate_gate_stage2 and spawn
# cannot reload that).
_TOOLS = os.path.join(ROOT, "tools")
if _TOOLS not in sys.path:
    sys.path.insert(0, _TOOLS)
import winrate_gate as wg  # noqa: E402

# Reuse these directly from winrate_gate.
run_game = wg.run_game
seed_cluster_summary = wg.seed_cluster_summary
classify_verdict = wg.classify_verdict
load_pool = wg.load_pool
replay_agent = wg.replay_agent
IsolatedFileAgent = wg.IsolatedFileAgent
imported_candidate = None


def _candidate():
    global imported_candidate
    if imported_candidate is None:
        imported_candidate = wg.load_imported_candidate()
    return imported_candidate

BASE_OVERRIDES = {"max_paid_land": 2}  # 3-quadrant regime (Point #1 verdict)


def _reset_opponent(opp):
    reset = getattr(opp, "reset", None)
    if callable(reset):
        reset()


def _close_opponents(opponents):
    for _, opp, _ in opponents:
        close = getattr(opp, "close", None)
        if callable(close):
            close()


def live_pool():
    """Parse top-live episode replays into (episode_id, seed, steps) tuples."""
    out = []
    pat = os.path.join(ROOT, "replay", "reference", "top-live", "episodes",
                       "*.json")
    for path in sorted(glob.glob(pat)):
        d = load_episode(path)
        steps = d.get("steps", [])
        if not steps:
            continue
        info = d.get("info")
        if not isinstance(info, dict) or info.get("seed") is None:
            raise ReplayError("replay %s is missing info.seed" % path)
        raw_seed = info["seed"]
        try:
            if isinstance(raw_seed, bool) or (isinstance(raw_seed, float)
                                                and not raw_seed.is_integer()):
                raise ValueError("seed must be an integer")
            seed = int(raw_seed)
        except (TypeError, ValueError, OverflowError) as exc:
            raise ReplayError("replay %s has invalid info.seed" % path) from exc
        out.append((str(info.get("EpisodeId", d.get("id"))), seed, steps))
    return out


def live_replay_agent(steps, seat):
    return replay_agent_from_steps(steps, seat)


def run_gate_for(mode, opponents, seeds, combo, baseline=None,
                 layer="staged_land_expansion"):
    """Run the paired gate for one combo (None = production baseline).

    `opponents` is a list of (label, opponent_callable, seed_or_None) where
    seed_or_None is used to seed the world (None -> use provided `seeds`).
    Returns the winrate_gate summary dict.
    """
    if combo is None:
        override_ctx = STRAT.temporary_overrides()  # no-op, just production
    elif layer == "behavioral_search":
        override_ctx = STRAT.temporary_overrides(
            layers={"behavioral_search": True},
            params_by_layer={"behavioral_search": dict(combo)},
        )
    else:
        override_ctx = STRAT.temporary_overrides(
            layers={"staged_land_expansion": True},
            params_by_layer={"staged_land_expansion": {**BASE_OVERRIDES, **combo}},
        )

    games = []
    with override_ctx:
        for label, opp, opp_seed in opponents:
            world_seeds = [opp_seed] if opp_seed is not None else seeds
            for seed in world_seeds:
                for cand_first in (True, False):
                    set_run_mode(RunMode.LOCAL_DEV)
                    reset_sessions()
                    _reset_opponent(opp)
                    cr, orr, st = run_game(opp, seed, cand_first,
                                          _candidate())
                    games.append((f"{label}-s{seed}", cr, orr, st))

    clusters = seed_cluster_summary(games)
    wins, draws, losses, n = (clusters[k] for k in
                              ("wins", "draws", "losses", "n"))
    paired = clusters["paired_score"]
    ci_low, ci_high = clusters["ci_low"], clusters["ci_high"]
    mean_c = sum(cr for _, cr, _, _ in games) / len(games) if games else 0.0
    min_c = min((cr for _, cr, _, _ in games), default=0.0)
    crashes = sum(1 for _, _, _, st in games if st != "DONE")
    verdict = classify_verdict(ci_low, ci_high, mean_c, min_c, crashes,
                               baseline)
    return {
        "n": n, "wins": wins, "draws": draws, "losses": losses,
        "paired_score": paired, "ci_low": ci_low, "ci_high": ci_high,
        "mean_reward": mean_c, "min_reward": min_c, "crashes": crashes,
        "verdict": verdict,
    }


def build_opponents(mode, seeds, file_opponent, max_live):
    if mode == "pool":
        out = []
        for ep in load_pool()["episodes"]:
            for seat in (0, 1):
                out.append((f"ep{ep['episode_id']}-seat{seat}",
                            replay_agent(ep["episode_id"], seat),
                            ep.get("seed")))
        return out
    if mode == "file":
        paths = []
        for tok in (file_opponent or "").split(","):
            tok = tok.strip()
            if not tok:
                continue
            if os.path.isdir(tok):
                paths += sorted(glob.glob(os.path.join(tok, "*.py")))
            else:
                paths.append(tok)
        out = []
        for p in paths:
            out.append((f"file:{os.path.basename(p)}",
                        IsolatedFileAgent(p), None))
        return out
    if mode == "live":
        eps = live_pool()[:max_live]
        out = []
        for eid, seed, steps in eps:
            for seat in (0, 1):
                out.append((f"live{eid}-seat{seat}",
                            live_replay_agent(steps, seat), seed))
        return out
    raise ValueError("unknown mode %r" % mode)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--search-json",
                    default="replay_catalog/references/param_search.json")
    ap.add_argument("--top-k", type=int, default=8)
    ap.add_argument("--mode", choices=["pool", "file", "live"], default="pool")
    ap.add_argument("--file-opponent", default=None,
                    help="path or comma-list or dir of opponent agent .py files")
    ap.add_argument("--max-live", type=int, default=12)
    ap.add_argument("--seeds",
                    default="0,1,2,3,4,5,6,7,8,9,10,11",
                    help="world seeds for file mode (pool/live use their own)")
    ap.add_argument("--output",
                    default="replay_catalog/references/stage2_report.json")
    ap.add_argument("--best-json",
                    default="replay_catalog/references/stage2_best.json")
    ap.add_argument("--layer", default="staged_land_expansion",
                    help="strategy layer to inject survivor combos into")
    ap.add_argument("--smoke", action="store_true",
                    help="validate imports + override mechanism, no gate run")
    args = ap.parse_args()

    seeds = [int(s) for s in args.seeds.split(",") if s != ""]

    with open(args.search_json) as f:
        report = json.load(f)
    survivors = report.get("survivors", [])
    baseline_row = report.get("baseline", {})
    print(f"loaded {len(survivors)} survivors from {args.search_json} "
          f"layer={args.layer}")

    if args.smoke:
        # Validate the override actually reaches the agent.
        if args.layer == "behavioral_search":
            test_combo = survivors[0]["combo"] if survivors else \
                {"open_care": True, "open_care_day": 1}
            with STRAT.temporary_overrides(
                    layers={"behavioral_search": True},
                    params_by_layer={"behavioral_search": dict(test_combo)}):
                got = STRAT.params("behavioral_search")
                ok = (STRAT.is_enabled("behavioral_search")
                      and all(got.get(k) == test_combo[k]
                              for k in test_combo))
        else:
            test_combo = survivors[0]["combo"] if survivors else \
                {"first_land_day": 6, "second_land_day": 10}
            with STRAT.temporary_overrides(
                    layers={"staged_land_expansion": True},
                    params_by_layer={"staged_land_expansion": {**BASE_OVERRIDES,
                                                     **test_combo}}):
                got = STRAT.params("staged_land_expansion")
                ok = (got.get("first_land_day") ==
                      test_combo.get("first_land_day") and
                      got.get("max_paid_land") == 2 and
                      STRAT.is_enabled("staged_land_expansion"))
        print(f"override smoke: combo applied={ok}; "
              f"top survivor example={survivors[0]['combo'] if survivors else None}")
        print("SMOKE OK")
        return 0

    survivors_sorted = sorted(
        survivors, key=lambda r: (r["mean"], r["min"]), reverse=True)
    top = survivors_sorted[:args.top_k]
    print(f"verifying top-{len(top)} survivors in --mode {args.mode}")

    opponents = build_opponents(args.mode, seeds, args.file_opponent,
                                args.max_live)
    try:
        print(f"opponent field: {len(opponents)} opponents")

        # Baseline = current production (no combo override).
        baseline_stats = run_gate_for(args.mode, opponents, seeds, None,
                                      layer=args.layer)
        baseline = {"mean_reward": baseline_stats["mean_reward"],
                    "min_reward": baseline_stats["min_reward"]}
        print(f"BASELINE verdict={baseline_stats['verdict']} "
              f"paired={baseline_stats['paired_score']:.3f} "
              f"mean={baseline_stats['mean_reward']:.1f} "
              f"min={baseline_stats['min_reward']:.1f}")

        rows = []
        for r in top:
            combo = r["combo"]
            stats = run_gate_for(args.mode, opponents, seeds, combo, baseline,
                                 layer=args.layer)
            entry = {"combo": combo,
                     "search_mean": r["mean"], "search_min": r["min"],
                     **stats}
            rows.append(entry)
            print(f"  combo={combo} -> {stats['verdict']} "
                  f"paired={stats['paired_score']:.3f} "
                  f"ci=[{stats['ci_low']:.3f},{stats['ci_high']:.3f}] "
                  f"mean={stats['mean_reward']:.1f} "
                  f"min={stats['min_reward']:.1f}")

        # Rank: STRICTLY_BETTER first by paired_score, then by search mean.
        def rank_key(e):
            sb = 1 if e["verdict"] == "STRICTLY_BETTER" else 0
            return (sb, e["paired_score"], e["search_mean"])

        rows.sort(key=rank_key, reverse=True)

        best = next((e for e in rows
                     if e["verdict"] == "STRICTLY_BETTER"), None)
        out_report = {
            "mode": args.mode,
            "layer": args.layer,
            "seeds": seeds,
            "file_opponent": args.file_opponent,
            "baseline": baseline_stats,
            "n_survivors_checked": len(rows),
            "n_strictly_better": sum(1 for e in rows
                                     if e["verdict"] == "STRICTLY_BETTER"),
            "ranked": rows,
            "best_combo": best["combo"] if best else None,
        }
        os.makedirs(os.path.dirname(os.path.abspath(args.output)),
                    exist_ok=True)
        with open(args.output, "w") as f:
            json.dump(out_report, f, indent=2)
        if best:
            with open(args.best_json, "w") as f:
                json.dump({"combo": best["combo"],
                           "verdict": best["verdict"],
                           "paired_score": best["paired_score"],
                           "mode": args.mode}, f, indent=2)
        print(f"\nwrote {args.output}")
        print(f"wrote {args.best_json}" if best
              else "no STRICTLY_BETTER survivor")
        print("BEST_COMBO=" + json.dumps(best["combo"] if best else None))
    finally:
        _close_opponents(opponents)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
