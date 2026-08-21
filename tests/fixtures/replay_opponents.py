"""Open-loop pressure opponents generated from public high-quality replays."""
import gzip
import json
import os


_POOL = None
_PATH = os.path.join(os.path.dirname(__file__), "frozen_replay_pool.json.gz")


def load_pool():
    global _POOL
    if _POOL is None:
        with gzip.open(_PATH, "rt", encoding="utf-8") as handle:
            _POOL = json.load(handle)
    return _POOL


def replay_agent(episode_id, seat):
    episode = next(e for e in load_pool()["episodes"]
                   if e["episode_id"] == int(episode_id))
    seat = int(seat)

    def agent(obs, _config):
        step = int(obs.get("step", 0))
        if 0 <= step < len(episode["actions"]):
            action = episode["actions"][step][seat]
            if isinstance(action, dict):
                return action
        return {"farmer": ["PASS"], "hands": [], "market": []}

    return agent
