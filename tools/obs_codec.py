"""Serialize kaggle observations so IsolatedFileAgent keeps player/private."""


def encode_observation(obs):
    """Return a pickle-safe dict with `player` and `step` preserved.

    Struct.toDict() has dropped `player` and `step` in some harnesses, which
    made P1 agents default to farms[0] and left seat-1 cash near the opening.
    """
    player = None
    extras = {}
    if isinstance(obs, dict):
        data = dict(obs)
        player = data.get("player")
    else:
        player = getattr(obs, "player", None)
        to_dict = getattr(obs, "toDict", None)
        if callable(to_dict):
            raw = to_dict()
            data = dict(raw) if isinstance(raw, dict) else {}
        else:
            data = {}
        for key in (
            "player", "day", "hour", "step", "farms", "market", "town",
            "private", "remainingOverageTime",
        ):
            if key in data and data[key] is not None:
                continue
            if hasattr(obs, key):
                extras[key] = getattr(obs, key)
        data.update(extras)
    if player is None:
        player = data.get("player", 0)
    try:
        data["player"] = int(player)
    except (TypeError, ValueError):
        data["player"] = 0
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
