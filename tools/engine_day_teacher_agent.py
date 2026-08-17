"""Playable engine-step teacher. Starts from production actions.

Does not wrap L0. Does not import joint_day_teacher. bind_eval injects the
live kaggle env so day-boundary search can deepcopy and step.
"""
from __future__ import annotations

from tools.engine_day_teacher import (
    active_macros, choose_macro, in_search_window, production_action,
)
from tools.obs_codec import encode_observation


class EngineDayTeacher:
    def __init__(self):
        self.env = None
        self.seat = 0
        self.opp = None
        self.day_option = dict(active_macros()[0])
        self.option_day = -1

    def reset_episode(self):
        self.day_option = dict(active_macros()[0])
        self.option_day = -1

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
                self.day_option = choose_macro(self.env, self.seat, self.opp)
                self.option_day = day
        option = self.day_option or active_macros()[0]
        return production_action(obs, option)


def agent(observation, configuration):
    """Function form without env bind: production + inherit overlay (no search)."""
    return EngineDayTeacher()(observation, configuration)
