"""Closed-loop paired evaluator for campaign lanes."""
import json
import os
import sys
import time
import traceback

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from kaggle_environments import make

from src.agent.contracts import RunMode, set_run_mode
from src.agent.policy import reset_sessions
from tools.campaign.metrics import percentile, seed_cluster_summary
from tools.campaign.opponents import layer_agent, make_opponent
from tools.winrate_gate import IsolatedFileAgent

RESULTS = os.path.join(
    ROOT, "src", "agent", "experiments", "results", "windows_scaling_campaign"
)


def _timed(agent):
    latencies = []

    def wrapped(observation, configuration):
        t0 = time.perf_counter()
        try:
            action = agent(observation, configuration)
        finally:
            latencies.append((time.perf_counter() - t0) * 1000.0)
        return action

    wrapped.latencies = latencies
    return wrapped


def run_game(candidate, opponent, seed, candidate_first):
    set_run_mode(RunMode.LOCAL_DEV)
    reset_sessions()
    agents = [candidate, opponent] if candidate_first else [opponent, candidate]
    env = make("kaggriculture", configuration={"seed": seed})
    crash = None
    illegal = False
    try:
        env.run(agents)
    except Exception:
        crash = traceback.format_exc()
        return {
            "seed": seed,
            "candidate_first": candidate_first,
            "candidate_reward": 0.0,
            "opponent_reward": 0.0,
            "status": "CRASH",
            "crash": True,
            "illegal": True,
            "error": crash,
        }
    own = 0 if candidate_first else 1
    other = 1 - own
    status = str(getattr(env.state[own], "status", "") or "")
    illegal = status.upper() not in ("DONE", "")
    return {
        "seed": seed,
        "candidate_first": candidate_first,
        "candidate_reward": float(env.state[own].reward or 0.0),
        "opponent_reward": float(env.state[other].reward or 0.0),
        "status": status,
        "crash": False,
        "illegal": illegal,
        "error": None,
    }


def evaluate(candidate_layers, seeds, opponents, out_path, params_by_layer=None,
             disaster_threshold=40000, mirrors=True, budget=None):
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    candidate = _timed(layer_agent(candidate_layers, params_by_layer))
    games = []
    started = time.time()
    for opp_id in opponents:
        handle, isolated = make_opponent(opp_id)
        try:
            for seed in seeds:
                seats = (True, False) if mirrors else (True,)
                for candidate_first in seats:
                    if budget is not None and budget.exhausted():
                        break
                    row = run_game(candidate, handle, seed, candidate_first)
                    row["opponent"] = opp_id
                    games.append(row)
                    if budget is not None:
                        budget.add_game()
        finally:
            if isolated and isinstance(handle, IsolatedFileAgent):
                handle.close()
    lat = list(getattr(candidate, "latencies", []))
    summary = seed_cluster_summary(games, disaster_threshold=disaster_threshold)
    payload = {
        "candidate_layers": candidate_layers,
        "params_by_layer": params_by_layer or {},
        "opponents": list(opponents),
        "seeds": list(seeds),
        "summary": summary,
        "p50_ms": percentile(lat, 0.50),
        "p99_ms": percentile(lat, 0.99),
        "max_ms": max(lat) if lat else 0.0,
        "n_timed_calls": len(lat),
        "wall_s": time.time() - started,
        "games": games,
    }
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=2)
        fh.write("\n")
    return payload


class Budget:
    def __init__(self, max_games, max_wall_s, path=None):
        self.max_games = int(max_games)
        self.max_wall_s = float(max_wall_s)
        self.path = path
        self.started = time.time()
        self.games = 0
        if path and os.path.isfile(path):
            with open(path, encoding="utf-8") as fh:
                prev = json.load(fh)
            self.games = int(prev.get("games", 0))
            self.started -= float(prev.get("wall_s", 0.0))

    def add_game(self):
        self.games += 1
        self._flush()

    def exhausted(self):
        return self.games >= self.max_games or (time.time() - self.started) >= self.max_wall_s

    def snapshot(self):
        return {"games": self.games, "wall_s": time.time() - self.started,
                "max_games": self.max_games, "max_wall_s": self.max_wall_s}

    def _flush(self):
        if not self.path:
            return
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        with open(self.path, "w", encoding="utf-8") as fh:
            json.dump(self.snapshot(), fh, indent=2)
            fh.write("\n")
