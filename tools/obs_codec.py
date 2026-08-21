"""Serialize kaggle observations so IsolatedFileAgent keeps player/private."""
from copy import deepcopy


def encode_observation(obs):
    """Return a pickle-safe dict with `player` and `step` preserved.

    Struct is a dict subclass. ``dict(obs)`` aliases the live observation, so
    writing ``step`` back used to mutate env state and desync GameState.
    P1 Structs often omit ``step``; GameState then treats missing step as 0
    and marks day/hour mismatch, which returns empty_action.
    """
    player = None
    if isinstance(obs, dict):
        data = deepcopy({key: obs[key] for key in list(obs)})
        player = data.get("player")
    else:
        player = getattr(obs, "player", None)
        to_dict = getattr(obs, "toDict", None)
        if callable(to_dict):
            raw = to_dict()
            data = deepcopy({key: raw[key] for key in list(raw)}) if isinstance(raw, dict) else {}
        else:
            data = {}
            for key in (
                "player", "day", "hour", "step", "farms", "market", "town",
                "private", "remainingOverageTime",
            ):
                if hasattr(obs, key):
                    data[key] = deepcopy(getattr(obs, key))
    if player is None:
        player = data.get("player", getattr(obs, "player", 0))
    try:
        data["player"] = int(player)
    except (TypeError, ValueError):
        data["player"] = 0
    if data.get("step") is None:
        try:
            data["step"] = int(data.get("day") or 0) * 24 + int(data.get("hour") or 0)
        except (TypeError, ValueError):
            data["step"] = 0
    return data


def farm_money(env, player):
    """Read public farm cash. Shared farms live on every state's observation."""
    obs = env.state[0].observation
    farms = getattr(obs, "farms", None)
    if farms is None and isinstance(obs, dict):
        farms = obs.get("farms")
    farm = farms[int(player)]
    try:
        return float(farm["money"])
    except Exception:
        try:
            return float(farm.get("money", 0.0) or 0.0)
        except Exception:
            return float(getattr(farm, "money", 0.0) or 0.0)


def terminal_rewards(env):
    out = []
    for i, st in enumerate(env.state):
        reward = float(st.reward or 0.0)
        money = farm_money(env, i)
        if st.status == "DONE" and reward <= 0 and money > 0:
            reward = money
        out.append(reward)
    return out
