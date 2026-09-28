"""Paired win-rate gate: prove the candidate beats a baseline, excluding luck.

The frozen double gate (`run_replay_pool.py`) only reports mean/min absolute
reward over 6 episodes -- far too few games to separate a real improvement
from noise, and it optimizes the wrong objective (absolute reward, not win
rate). This tool upgrades that to a *paired* evaluation:

  - it tallies win / draw / loss per game (candidate balance vs opponent
    balance),
  - it reports a Wilson 95% confidence interval on the paired win rate, and
  - it can compare mean/min balance + win rate against a stored baseline
    (the last submission's run) with `--baseline-json`.

Modes
-----
  --mode pool      candidate vs every seat of the frozen replay pool (real
                   opponents; the controlled "field"). Default.
  --mode builtin   candidate vs a built-in opponent (pass|random|starter)
                   over --seeds.
  --mode file      candidate vs an arbitrary opponent AGENT FILE (e.g. the
                   champion's `main.py` from a git worktree) over --seeds.
                   Both seats run as *file-path* agents, exactly like the real
                   Kaggle tournament loader -- this is the rigorous
                   "stronger than my last submission" test.

In `--mode file` the candidate is ALSO executed as a file-path agent (not the
imported callable) so both seats use the identical Kaggle loader semantics.

Options
-------
  --opponent F            agent .py file for --mode file (required there).
  --seeds 0,1,...        seed list (default 0..11 for file, 0..7 for builtin).
  --baseline-json F      compare against a stored result json.
  --out-json F           write this run's result for use as a future baseline.
  --no-mirror            run candidate only as seat 0 (skip the mirrored seat).
  --allow-inconclusive   research-only escape hatch; an inconclusive candidate
                         still cannot replace the champion.

Verdict
-------
  STRICTLY_BETTER  win-rate Wilson CI low > 0.5 AND mean non-regressed
  WORSE             win-rate Wilson CI high < 0.5 (or mean regressed vs baseline)
  INCONCLUSIVE      otherwise; candidate may remain a challenger, but cannot
                     replace the champion or be treated as an upgrade

Strict submit-gate semantics are the default: anything except STRICTLY_BETTER
exits non-zero. Use --allow-inconclusive only for challenger research runs.
"""
import argparse
import json
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from kaggle_environments import make  # noqa: E402
from src.agent.contracts import RunMode, set_run_mode  # noqa: E402
from src.agent.policy import reset_sessions  # noqa: E402
from tests.fixtures.replay_opponents import load_pool, replay_agent  # noqa: E402
from tools.isolated_file_agent import IsolatedFileAgent  # noqa: E402
from tools.scripted_opponents import available_archetypes, make_scripted_opponent  # noqa: E402
from src.agent import strategy as _strategy  # noqa: E402

CLUSTER_RULE = "per_game_wdl_mean_by_seed"


def load_imported_candidate():
    """Import root production only when a builtin/pool/matrix path actually needs it."""
    from main import agent as imported_candidate
    return imported_candidate


def wilson_ci(k, n, z=1.96):
    """Wilson score interval for a binomial proportion k/n."""
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    denom = 1 + z * z / n
    center = (p + z * z / (2 * n)) / denom
    margin = (z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))) / denom
    return (max(0.0, center - margin), min(1.0, center + margin))


def mcnemar_exact_p(b, c):
    """Two-sided exact McNemar p: twice the binomial tail at k = max(b, c) under X ~ Bin(n, 1/2).

    This is the doubled-tail convention, not the "sum every outcome no more likely than the
    observed one" convention; the two differ slightly and the choice is stated so a reader does not
    try to reproduce the number with the other one.
    """
    n = b + c
    if n == 0:
        return None
    k = max(b, c)
    tail = sum(math.comb(n, i) for i in range(k, n + 1)) / 2 ** n
    return min(1.0, 2 * tail)


def mcnemar_vs_baseline(candidate_rows, baseline_rows):
    """Pairwise McNemar on the shared-seed cluster outcomes, reported next to the Wilson interval.

    Both arms run the identical seed set in both seatings, so the test this design implies is
    McNemar on the discordant pairs; the Wilson interval treats clusters as independent draws and
    is what the repository has always decided on. This is deliberately a *report* -- the verdict
    and its thresholds are unchanged (docs/OPEN_SOURCE_COMPARISON.md records the same test in a
    third-party harness since 2026-09-27 and nobody implemented it here).

    Outcome per cluster is 1.0 win / 0.5 draw / 0.0 loss. A pair counts as discordant only when one
    arm won and the other lost; a pair where either arm drew is returned separately, not folded into
    the test, because "win versus draw" and "draw versus loss" are not the same amount of evidence.
    """
    cand = {int(row["cluster"]): float(row["outcome"]) for row in candidate_rows}
    base = {int(row["cluster"]): float(row["outcome"]) for row in baseline_rows}
    shared = sorted(set(cand) & set(base))
    b = sum(1 for seed in shared if cand[seed] == 1.0 and base[seed] == 0.0)
    c = sum(1 for seed in shared if cand[seed] == 0.0 and base[seed] == 1.0)
    draw_pairs = sum(1 for seed in shared if 0.5 in (cand[seed], base[seed]))
    p = mcnemar_exact_p(b, c)
    return {"shared_clusters": len(shared), "candidate_only_wins": b, "baseline_only_wins": c,
            "discordant_pairs": b + c, "pairs_with_a_draw": draw_pairs,
            "p_two_sided_exact": None if p is None else round(p, 6),
            "sign": "candidate" if b > c else "baseline" if c > b else "even",
            "note": ("reported only; the gate stays wilson_ci on clusters plus the margin rule. "
                     "A pair where either arm drew is excluded from the test, so b+c can be far "
                     "below the number of shared clusters")}


def cvar10(rewards):
    """Conditional Value at Risk at the 10% level: mean of the worst decile.

    More robust than a bare ``min`` against seat/matchup noise: a single
    unlucky seed no longer dominates the risk signal.  At least one sample
    is always included so small matrices remain defined.
    """
    if not rewards:
        return 0.0
    ordered = sorted(rewards)
    k = max(1, math.ceil(len(ordered) * 0.1))
    return sum(ordered[:k]) / k


def classify_verdict(ci_low, ci_high, mean_reward, min_reward, crashes,
                     baseline=None, gate_policy="legacy", cvar=None,
                     baseline_cvar=None):
    """Return the promotion verdict under the champion/challenger contract.

    A candidate is an upgrade only when the paired score is significantly over
    0.5 and both mean and lower-tail reward do not regress against the recorded
    champion.  INCONCLUSIVE is never an upgrade.

    ``gate_policy`` selects the risk model:

    ``"legacy"`` (default, backward-compatible)
        mean AND min absolute-reward regression are hard vetoes.  This is the
        original pool/file gate; it optimises absolute reward, not win rate.

    ``"winrate_primary"``
        the paired win-rate Wilson CI low > 0.5 is the sole hard gate (plus
        zero crashes).  CVaR10 regression beyond 15 % is reported as a warning
        but does NOT block promotion, because the competition scores by
        Bradley-Terry win rate, not absolute balance.
    """
    if crashes:
        return "WORSE (crash)"
    if gate_policy == "winrate_primary":
        if ci_low > 0.5:
            return "STRICTLY_BETTER"
        if ci_high < 0.5:
            return "WORSE"
        return "INCONCLUSIVE"
    # legacy policy: mean/min hard veto (original behaviour)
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


def _game_wdl(candidate_reward, opponent_reward):
    if candidate_reward > opponent_reward:
        return 1.0
    if candidate_reward == opponent_reward:
        return 0.5
    return 0.0


def seed_cluster_summary(games):
    """Collapse mirrored seats into independent, seat-balanced seed outcomes.

    Each game is scored first from cash: win=1, draw=0.5, loss=0. The cluster
    score for one seed (or cluster key) is the mean of those game outcomes, so
    one win and one loss is 0.5 rather than the sign of the summed margins.
    Wilson n is the number of clusters, not the number of seats. margin_sum and
    mean_margin are reported and must not decide paired_score.
    """
    groups = {}
    for seed, candidate_reward, opponent_reward, _status in games:
        groups.setdefault(seed, []).append(
            (candidate_reward - opponent_reward,
             _game_wdl(candidate_reward, opponent_reward))
        )
    rows = []
    for seed in sorted(groups):
        items = groups[seed]
        margin = sum(delta for delta, _wdl in items)
        outcome = sum(wdl for _delta, wdl in items) / len(items)
        rows.append({
            "cluster": seed,
            "games": len(items),
            "margin_sum": margin,
            "mean_margin": margin / len(items),
            "outcome": outcome,
        })
    n = len(rows)
    wins = sum(row["outcome"] == 1.0 for row in rows)
    draws = sum(row["outcome"] == 0.5 for row in rows)
    losses = sum(row["outcome"] == 0.0 for row in rows)
    score = sum(row["outcome"] for row in rows) / n if n else 0.0
    low, high = wilson_ci(score * n, n)
    return {"n": n, "wins": wins, "draws": draws, "losses": losses,
            "paired_score": score, "ci_low": low, "ci_high": high,
            "cluster_rule": CLUSTER_RULE, "rows": rows}


class _ObservedAgent:
    def __init__(self, fn):
        self.fn = fn
        self.failure = None

    def __call__(self, observation, configuration):
        try:
            return self.fn(observation, configuration)
        except BaseException as exc:
            self.failure = {
                "kind": "timeout" if isinstance(exc, TimeoutError) else "exception",
                "detail": repr(exc),
            }
            return {"farmer": ["PASS"], "hands": [], "market": []}


def run_game(opp, seed, candidate_first, candidate):
    set_run_mode(RunMode.LOCAL_DEV)
    reset_sessions()
    observed_candidate = _ObservedAgent(candidate)
    observed_opp = _ObservedAgent(opp)
    agents = ([observed_candidate, observed_opp] if candidate_first
              else [observed_opp, observed_candidate])
    try:
        env = make("kaggriculture", configuration={"seed": seed})
        env.run(agents)
    except BaseException as exc:
        return 0.0, 0.0, "CRASH"
    own = 0 if candidate_first else 1
    other = 1 - own
    failure = observed_candidate.failure or observed_opp.failure
    status = "CRASH" if failure else env.state[own].status
    return env.state[own].reward, env.state[other].reward, status


def run_file_game(opponent_path, candidate_path, seed, candidate_first):
    """Run file agents in separate interpreters to isolate same-name imports."""
    with IsolatedFileAgent(candidate_path) as candidate, \
            IsolatedFileAgent(opponent_path) as opponent:
        candidate.reset()
        opponent.reset()
        return run_game(opponent, seed, candidate_first, candidate)


def run_file_games(opponent_path, candidate_path, seeds, seats):
    """Run a file-mode gate while reusing isolated interpreters across games."""
    games = []
    with IsolatedFileAgent(candidate_path) as candidate, \
            IsolatedFileAgent(opponent_path) as opponent:
        for seed in seeds:
            for cand_first in seats:
                reset_failure = None
                for actor in (candidate, opponent):
                    try:
                        actor.reset()
                    except BaseException as exc:
                        reset_failure = repr(exc)
                        break
                if reset_failure:
                    cr, orr, st = 0.0, 0.0, "CRASH"
                else:
                    cr, orr, st = run_game(opponent, seed, cand_first, candidate)
                games.append((seed, cr, orr, st))
    return games


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["pool", "builtin", "file", "matrix"], default="file")
    ap.add_argument("--builtin", default="pass")
    ap.add_argument("--candidate", default=None,
                    help="agent .py file path for --mode file; defaults to repo main.py")
    ap.add_argument("--opponent", default=os.path.join(ROOT, "tests", "fixtures", "submissions", "king", "main.py"),
                    help="agent .py file path for --mode file")
    ap.add_argument("--seeds", default=None,
                    help="seed list, required for --mode file/matrix; see "
                         "tools/check_seed_band_free.py --strict before choosing one")
    ap.add_argument("--baseline-json", default=None)
    ap.add_argument("--out-json", default=None)
    ap.add_argument("--no-mirror", action="store_true")
    ap.add_argument("--require-better", action="store_true",
                    help="deprecated compatibility alias; strict is the default")
    ap.add_argument("--allow-inconclusive", action="store_true",
                    help="research mode: do not fail on INCONCLUSIVE")
    ap.add_argument("--gate-policy", choices=["legacy", "winrate_primary"],
                    default=None,
                    help="risk model for the verdict; default winrate_primary for "
                         "matrix mode, legacy otherwise")
    ap.add_argument("--spec", default=None,
                    help="strategy override JSON for --mode matrix candidate")
    ap.add_argument("--legacy", action="store_true", help="explicitly target legacy Hungarian overrides")
    ap.add_argument("--opponents", default="all",
                    help="comma list of scripted archetypes for --mode matrix")
    ap.add_argument("--compare-control", action="store_true",
                    help="--mode matrix: also run production control and compute delta")
    args = ap.parse_args()

    if args.spec and not args.legacy:
        ap.error("--spec changes legacy Hungarian only; pass --legacy explicitly")

    if args.mode == "file" and not args.opponent:
        ap.error("--mode file requires --opponent PATH")
    if args.mode == "file" and not args.allow_inconclusive and not args.out_json:
        ap.error("strict --mode file requires --out-json for auditable evidence")

    gate_policy = args.gate_policy or (
        "winrate_primary" if args.mode == "matrix" else "legacy"
    )

    if args.mode == "file":
        candidate = (os.path.abspath(args.candidate) if args.candidate
                     else os.path.join(ROOT, "main.py"))
    else:
        candidate = load_imported_candidate()
    seats = [True, False] if not args.no_mirror else [True]

    # --mode matrix: strategy override wrapper around the imported candidate.
    matrix_spec = None
    if args.mode == "matrix" and args.spec:
        with open(args.spec, encoding="utf-8") as f:
            from tools.legacy_config import translate_spec
            matrix_spec = translate_spec(json.load(f))

    def _matrix_candidate():
        from src.agent.policy import agent as legacy_candidate
        selected = legacy_candidate if args.legacy else load_imported_candidate()
        if not matrix_spec:
            return selected

        def agent(observation, configuration):
            with _strategy.temporary_overrides(
                routing=matrix_spec.get("routing"),
                layers=matrix_spec.get("layers"),
                params_by_layer=matrix_spec.get("params_by_layer"),
            ):
                return selected(observation, configuration)
        return agent

    matrix_candidate = _matrix_candidate()

    games = []  # (independent cluster key, cand_reward, opp_reward, status)
    if args.mode == "pool":
        for ep in load_pool()["episodes"]:
            for source_seat in (0, 1):
                opp = replay_agent(ep["episode_id"], source_seat)
                for cand_first in seats:
                    cr, orr, st = run_game(opp, ep["seed"], cand_first, candidate)
                    games.append((f"episode-{ep['episode_id']}-seat-{source_seat}",
                                  cr, orr, st))
    elif args.mode == "file":
        # No default seed band. The old one was 0..11, which sits inside
        # ``seed_registry.json`` ``do_not_reuse`` band ``0-45``, so every
        # gate run that relied on the default compared candidates on seeds
        # already spent by earlier campaigns -- and this is the gate that
        # decides adopt/kill.
        if not args.seeds:
            ap.error("--mode file needs an explicit --seeds band; check "
                     "python tools/check_seed_band_free.py --strict <band> first "
                     "(seed_registry.json do_not_reuse lists every consumed band)")
        seeds = [int(s) for s in args.seeds.split(",") if s != ""]
        if not seeds:
            ap.error("--seeds parsed to an empty list")
        # Only the candidate was abspath-ed, so a relative --opponent resolved
        # against the caller's cwd rather than the repository.
        games.extend(run_file_games(os.path.abspath(args.opponent), candidate,
                                    seeds, seats))
    elif args.mode == "matrix":
        opponents = (available_archetypes() if args.opponents == "all"
                     else tuple(t for t in args.opponents.split(",") if t))
        unknown = sorted(set(opponents) - set(available_archetypes()))
        if unknown:
            ap.error("unknown scripted opponents: %s" % ",".join(unknown))
        seeds = [int(s) for s in (args.seeds or "").split(",") if s != ""]
        if not seeds:
            ap.error("--mode matrix needs an explicit --seeds band (the old default "
                     "0..3 sits inside consumed band 0-45); check "
                     "python tools/check_seed_band_free.py --strict first")
        for opp_name in opponents:
            opp = make_scripted_opponent(opp_name)
            for seed in seeds:
                for cand_first in seats:
                    cr, orr, st = run_game(opp, seed, cand_first, matrix_candidate)
                    games.append(("%s-s%d" % (opp_name, seed), cr, orr, st))
    else:
        seeds = [int(s) for s in (args.seeds or
                "0,1,2,3,4,5,6,7").split(",") if s != ""]
        for seed in seeds:
            for cand_first in seats:
                cr, orr, st = run_game(args.builtin, seed, cand_first, candidate)
                games.append((seed, cr, orr, st))

    game_wins = sum(1 for _, cr, orr, _ in games if cr > orr)
    game_draws = sum(1 for _, cr, orr, _ in games if cr == orr)
    game_losses = sum(1 for _, cr, orr, _ in games if cr < orr)
    game_n = len(games)
    clusters = seed_cluster_summary(games)
    wins, draws, losses, n = (clusters[key] for key in
                              ("wins", "draws", "losses", "n"))
    paired_score = clusters["paired_score"]
    ci_low, ci_high = clusters["ci_low"], clusters["ci_high"]
    mean_cand = sum(cr for _, cr, _, _ in games) / game_n if game_n else 0.0
    min_cand = min((cr for _, cr, _, _ in games), default=0.0)
    crashes = sum(1 for _, _, _, st in games if st != "DONE")
    cvar_cand = cvar10([cr for _, cr, _, _ in games])

    # --compare-control (matrix mode): run production control on the same
    # opponents/seeds/seats so CVaR10 can be compared against the candidate.
    control_cvar = None
    control_games = None
    if args.compare_control and args.mode == "matrix":
        control_games = []
        opponents_ctrl = (available_archetypes() if args.opponents == "all"
                          else tuple(t for t in args.opponents.split(",") if t))
        seeds_ctrl = [int(s) for s in (args.seeds or "0,1,2,3").split(",") if s != ""]
        for opp_name in opponents_ctrl:
            opp = make_scripted_opponent(opp_name)
            for seed in seeds_ctrl:
                for cand_first in seats:
                    cr, orr, st = run_game(
                        opp, seed, cand_first, load_imported_candidate())
                    control_games.append(("%s-s%d" % (opp_name, seed), cr, orr, st))
        control_cvar = cvar10([cr for _, cr, _, _ in control_games])

    print("episode/seed,cand_reward,opp_reward,status")
    for seed, cr, orr, st in games:
        print(f"{seed},{cr},{orr},{st}")
    print("---")
    print(f"games={game_n} wins={game_wins} draws={game_draws} losses={game_losses}")
    print(f"independent_clusters={n} wins={wins} draws={draws} losses={losses}")
    print(f"seed_clustered_score(draw=0.5)={paired_score:.3f} "
          f"Wilson95%=[{ci_low:.3f},{ci_high:.3f}]")
    print(f"mean_cand={mean_cand:.1f} min_cand={min_cand:.1f} crashes={crashes}")
    print(f"cvar10_cand={cvar_cand:.1f}")
    if control_cvar is not None:
        cvar_ratio = (cvar_cand / control_cvar) if control_cvar > 0 else 1.0
        print(f"cvar10_control={control_cvar:.1f} ratio={cvar_ratio:.3f}")
        if control_cvar > 0 and cvar_cand < control_cvar * 0.85:
            print("[CVaR10 WARNING] candidate worst-decile regressed > 15% vs control")

    baseline = None

    if args.baseline_json:
        with open(args.baseline_json) as f:
            baseline = json.load(f)
        bmean = baseline.get("mean_reward")
        bmin = baseline.get("min_reward")
        bwr = baseline.get("paired_score", baseline.get("win_rate"))
        if bmean is not None:
            print(f"baseline mean={bmean:.1f} delta_mean={mean_cand - bmean:+.1f}")
        if bmin is not None:
            print(f"baseline min={bmin:.1f} delta_min={min_cand - bmin:+.1f}")
        if bwr is not None:
            print(f"baseline paired_score={bwr:.3f} delta={paired_score - bwr:+.3f}")

    mcnemar = None
    if baseline and baseline.get("clusters"):
        mcnemar = mcnemar_vs_baseline(clusters["rows"], baseline["clusters"])
        print("mcnemar (report only): shared=%d b=%d c=%d discordant=%d p=%s"
              % (mcnemar["shared_clusters"], mcnemar["candidate_only_wins"],
                 mcnemar["baseline_only_wins"], mcnemar["discordant_pairs"],
                 mcnemar["p_two_sided_exact"]))
    elif args.baseline_json:
        print("mcnemar (report only): baseline json carries no per-cluster rows, so the paired "
              "test cannot be computed; it is absent rather than zero")

    verdict = classify_verdict(ci_low, ci_high, mean_cand, min_cand,
                               crashes, baseline, gate_policy=gate_policy,
                               cvar=cvar_cand, baseline_cvar=control_cvar)

    print(f"VERDICT={verdict} gate_policy={gate_policy}")

    if args.out_json:
        with open(args.out_json, "w") as f:
            json.dump({
                "verdict": verdict,
                "gate_policy": gate_policy,
                "mode": args.mode,
                "candidate": os.path.abspath(candidate) if isinstance(candidate, str) else "imported",
                "opponent": (os.path.abspath(args.opponent)
                             if args.opponent else args.builtin if args.mode == "builtin"
                             else "frozen_replay_pool" if args.mode == "pool"
                             else "scripted_matrix" if args.mode == "matrix"
                             else "unknown"),
                "n": n, "wins": wins, "draws": draws, "losses": losses,
                "paired_score": paired_score, "win_rate": paired_score,
                "ci_low": ci_low, "ci_high": ci_high,
                "mean_reward": mean_cand, "min_reward": min_cand,
                "cvar10": cvar_cand,
                "control_cvar10": control_cvar,
                "crashes": crashes, "game_count": game_n,
                "game_wins": game_wins, "game_draws": game_draws,
                "game_losses": game_losses, "cluster_rule": CLUSTER_RULE,
                "mcnemar_vs_baseline": mcnemar,
                "clusters": clusters["rows"],
            }, f, indent=2)
        print(f"wrote {args.out_json}")

    # ``--allow-inconclusive`` relaxes exactly one verdict: "not resolved yet".
    # It used to exit 0 for *every* verdict, so a candidate measured WORSE -- or
    # one that crashed -- reported success, and because the same flag also waived
    # the --out-json requirement, that run left no evidence behind either.
    if args.allow_inconclusive and not verdict.startswith("INCONCLUSIVE"):
        print("GATE FAILED (%s): --allow-inconclusive only tolerates an "
              "INCONCLUSIVE verdict" % verdict, file=sys.stderr)
        sys.exit(1)
    sys.exit(1 if verdict != "STRICTLY_BETTER" else 0)


if __name__ == "__main__":
    main()
