"""Playable one-day beam teacher. Offline. Does not split decide()."""
from __future__ import annotations

from tools.daily_beam import BEAM_MACROS, choose_day_option
from tools.engine_day_teacher import in_search_window, production_action
from tools.obs_codec import encode_observation


class DailyBeamTeacher:
    def __init__(self, depth=2, beam=4, score_kind="A"):
        self.env = None
        self.seat = 0
        self.opp = None
        self.depth = int(depth)
        self.beam = int(beam)
        self.score_kind = score_kind
        self.day_option = dict(BEAM_MACROS[0])
        self.option_day = -1
        self.last = None

    def reset_episode(self):
        self.day_option = dict(BEAM_MACROS[0])
        self.option_day = -1
        self.last = None

    def bind_eval(self, env, seat, opponent=None):
        self.env = env
        self.seat = int(seat)
        self.opp = opponent
        self.reset_episode()

    def __call__(self, observation, configuration):
        if isinstance(observation, dict):
            obs = dict(observation)
        else:
            obs = encode_observation(observation)
        try:
            obs["player"] = int(obs.get("player", self.seat))
        except (TypeError, ValueError):
            obs["player"] = int(self.seat)
        day = int(obs.get("day", 0) or 0)
        hour = int(obs.get("hour", 0) or 0)
        if self.env is not None and in_search_window(day, hour):
            if self.option_day != day:
                from tools.daily_beam import expand_beam, BEAM_MACROS as MACROS
                rec = expand_beam(
                    self.env, self.seat, self.opp,
                    depth=self.depth, beam=self.beam, score_kind=self.score_kind,
                )
                self.last = rec
                oid = ((rec.get("best") or {}).get("sequence") or ["prod"])[0]
                self.day_option = dict(MACROS[0])
                for option in MACROS:
                    if option["id"] == oid:
                        self.day_option = dict(option)
                        break
                self.option_day = day
        return production_action(obs, self.day_option or BEAM_MACROS[0])


def agent(observation, configuration):
    return DailyBeamTeacher()(observation, configuration)
