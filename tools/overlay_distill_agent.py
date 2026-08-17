"""1s overlay lookup consumer. Search stays offline. No decide() split."""
from __future__ import annotations

import json
import os

from tools.engine_day_teacher import MACROS, features_from_obs, overlay_market
from tools.obs_codec import encode_observation

TABLE_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                          "overlay_distill_table.json")


def _load_table(path=TABLE_PATH):
    if not os.path.isfile(path):
        return {"table": {}, "default": "prod"}
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def _option_from_table(payload, feat):
    from tools.overlay_distill import lookup_option
    table = payload.get("table") if isinstance(payload, dict) else {}
    return lookup_option(table, feat)


class OverlayDistillAgent:
    def __init__(self, table_path=TABLE_PATH):
        self.payload = _load_table(table_path)
        self.day_option = dict(MACROS[0])
        self.option_day = -1

    def reset_episode(self):
        self.day_option = dict(MACROS[0])
        self.option_day = -1

    def bind_eval(self, env, seat, opponent=None):
        # Lookup only. Intentionally ignore env for search.
        self.reset_episode()

    def __call__(self, observation, configuration):
        from src.agent.policy import agent as prod
        if isinstance(observation, dict):
            obs = dict(observation)
        else:
            obs = encode_observation(observation)
        try:
            obs["player"] = int(obs.get("player", 0) or 0)
        except (TypeError, ValueError):
            obs["player"] = 0
        day = int(obs.get("day", 0) or 0)
        hour = int(obs.get("hour", 0) or 0)
        if hour == 0 and 8 <= day <= 14 and self.option_day != day:
            self.day_option = _option_from_table(self.payload, features_from_obs(obs))
            self.option_day = day
        option = self.day_option or MACROS[0]
        return overlay_market(prod(obs, {}), option, obs)


def agent(observation, configuration):
    return OverlayDistillAgent()(observation, configuration)
