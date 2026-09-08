"""Paired gate for one in-repo strategy override.

The candidate wraps the production agent in ``strategy.temporary_overrides`` for
its own turns only.  The opponent stays on the current repository defaults.  This
is for OFF-path experiments where the code already exists behind a feature flag
or parameter and must be screened without editing ``strategy.json``.
"""
import argparse
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from kaggle_environments import make  # noqa: E402
from src.agent.policy import agent as BASE_AGENT  # noqa: E402
from src.agent import strategy as _strategy  # noqa: E402
from src.agent.contracts import RunMode, set_run_mode  # noqa: E402
from src.agent.policy import reset_sessions  # noqa: E402
from tools.winrate_gate import classify_verdict, seed_cluster_summary  # noqa: E402


def _load_spec(path):
    with open(path, encoding="utf-8") as f:
        from tools.legacy_config import translate_spec
        spec = translate_spec(json.load(f))
    if not isinstance(spec, dict):
        raise ValueError("override spec must be a JSON object")
    return spec


def _candidate(spec):
    def agent(observation, configuration):
        with _strategy.temporary_overrides(
            routing=spec.get("routing"),
            layers=spec.get("layers"),
            params_by_layer=spec.get("params_by_layer"),
        ):
            return BASE_AGENT(observation, configuration)

    return agent


def _run_game(seed, candidate_first, spec):
    set_run_mode(RunMode.LOCAL_DEV)
    reset_sessions()
    _strategy.reset_cache()
    candidate = _candidate(spec)
    agents = [candidate, BASE_AGENT] if candidate_first else [BASE_AGENT, candidate]
    env = make("kaggriculture", configuration={"seed": seed})
    env.run(agents)
    own = 0 if candidate_first else 1
    other = 1 - own
    return (
        seed,
        float(env.state[own].reward or 0.0),
        float(env.state[other].reward or 0.0),
        env.state[own].status,
    )


def evaluate(spec, seeds, mirror=True):
    games = []
    seats = (True, False) if mirror else (True,)
    for seed in seeds:
        for candidate_first in seats:
            games.append(_run_game(seed, candidate_first, spec))
    clusters = seed_cluster_summary(games)
    game_count = len(games)
    mean_reward = sum(row[1] for row in games) / game_count if game_count else 0.0
    min_reward = min((row[1] for row in games), default=0.0)
    crashes = sum(1 for row in games if row[3] != "DONE")
    verdict = classify_verdict(
        clusters["ci_low"], clusters["ci_high"], mean_reward, min_reward,
        crashes, baseline=None,
    )
    return {
        "verdict": verdict,
        "n": clusters["n"],
        "wins": clusters["wins"],
        "draws": clusters["draws"],
        "losses": clusters["losses"],
        "paired_score": clusters["paired_score"],
        "ci_low": clusters["ci_low"],
        "ci_high": clusters["ci_high"],
        "mean_reward": mean_reward,
        "min_reward": min_reward,
        "crashes": crashes,
        "game_count": game_count,
        "game_wins": sum(1 for row in games if row[1] > row[2]),
        "game_draws": sum(1 for row in games if row[1] == row[2]),
        "game_losses": sum(1 for row in games if row[1] < row[2]),
        "clusters": clusters["rows"],
        "games": [
            {
                "seed": row[0],
                "candidate_reward": row[1],
                "opponent_reward": row[2],
                "status": row[3],
            }
            for row in games
        ],
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--spec", required=True, help="JSON strategy override")
    parser.add_argument("--seeds", default="0,1,2,3,4,5,6,7")
    parser.add_argument("--out-json", required=True)
    parser.add_argument("--no-mirror", action="store_true")
    parser.add_argument("--allow-fail", action="store_true")
    args = parser.parse_args()

    spec = _load_spec(args.spec)
    seeds = [int(s) for s in args.seeds.split(",") if s != ""]
    result = evaluate(spec, seeds, mirror=not args.no_mirror)
    result.update({
        "spec_path": os.path.abspath(args.spec),
        "spec": spec,
        "seeds": seeds,
        "opponent": "current production defaults",
        "gate": "paired seed-cluster win rate vs current production",
    })

    os.makedirs(os.path.dirname(os.path.abspath(args.out_json)), exist_ok=True)
    with open(args.out_json, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2)

    print(
        "clusters={n} wins={wins} draws={draws} losses={losses} "
        "score={paired_score:.3f} Wilson95=[{ci_low:.3f},{ci_high:.3f}] "
        "mean={mean_reward:.1f} min={min_reward:.1f} crashes={crashes} "
        "VERDICT={verdict}".format(**result)
    )
    print("wrote %s" % args.out_json)
    if not args.allow_fail and result["verdict"] != "STRICTLY_BETTER":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
