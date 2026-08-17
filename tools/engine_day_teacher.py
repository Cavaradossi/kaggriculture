"""Engine-step day-boundary teacher. Offline; not imported by policy.py.

Capital decisions are scored by deepcopy(env) + real kaggle `env.step`,
never by the rejected 3-day toy ledger. Live actions start from
production and apply a tiny market overlay.

Day-boundary clone search is for offline teachers only. Do not call this
from planner_day.decide.
"""
from __future__ import annotations

import copy
import json
import os
import pickle
from concurrent.futures import ProcessPoolExecutor

from src.agent.constants import MAX_MARKET_ORDERS, TURNS_PER_DAY
from tools.obs_codec import encode_observation, farm_money

SEARCH_DAY_LO = 8
SEARCH_DAY_HI = 14
FORWARD_DAYS = 2
FORWARD_TURNS = FORWARD_DAYS * TURNS_PER_DAY

MACROS = (
    {"id": "prod", "sell": "inherit", "land": "inherit"},
    {"id": "force_sell", "sell": "dump_shed", "land": "inherit"},
    {"id": "hold_cash", "sell": "strip", "land": "inherit"},
    {"id": "buy_land", "sell": "inherit", "land": "force"},
    {"id": "dump_and_land", "sell": "dump_shed", "land": "force"},
    {"id": "strip_and_land", "sell": "strip", "land": "force"},
)

_WHEAT_PUSH = {
    "wheat_full_cap": 60, "strawberry_full_cap": 28, "strawberry_open_cap": 28,
    "melon_early_cap": 10, "max_paid_land": 2,
}
_BERRY_PUSH = {
    "wheat_full_cap": 36, "strawberry_pre_cap": 48, "strawberry_open_cap": 48,
    "strawberry_full_cap": 48, "melon_early_cap": 8, "max_paid_land": 2,
}
_LAND3 = {"max_paid_land": 3}

WIDE_MACROS = (
    {"id": "prod", "sell": "inherit", "land": "inherit"},
    {"id": "force_sell", "sell": "dump_shed", "land": "inherit"},
    {"id": "hold_cash", "sell": "strip", "land": "inherit"},
    {"id": "buy_land", "sell": "inherit", "land": "force"},
    {"id": "force_hire", "hire": "force"},
    {"id": "dump_and_land", "sell": "dump_shed", "land": "force"},
    {"id": "strip_and_land", "sell": "strip", "land": "force"},
    {"id": "hire_and_land", "hire": "force", "land": "force"},
    {"id": "dump_and_hire", "sell": "dump_shed", "hire": "force"},
    {"id": "wheat_push", "caps": dict(_WHEAT_PUSH)},
    {"id": "berry_push", "caps": dict(_BERRY_PUSH)},
    {"id": "land3", "caps": dict(_LAND3)},
    {"id": "wheat_land", "caps": dict(_WHEAT_PUSH), "land": "force"},
    {"id": "berry_land", "caps": dict(_BERRY_PUSH), "land": "force"},
    {"id": "land3_hire", "caps": dict(_LAND3), "hire": "force"},
    {"id": "land3_dump", "caps": dict(_LAND3), "sell": "dump_shed"},
    {"id": "dump_hire_land", "sell": "dump_shed", "hire": "force", "land": "force"},
    {"id": "berry_hire_land", "caps": dict(_BERRY_PUSH), "hire": "force", "land": "force"},
    {"id": "force_cow", "animal": "COW"},
    {"id": "force_sheep", "animal": "SHEEP"},
    {"id": "cow_and_land", "animal": "COW", "land": "force"},
    {"id": "wheat_dump", "caps": dict(_WHEAT_PUSH), "sell": "dump_shed"},
    {"id": "berry_dump", "caps": dict(_BERRY_PUSH), "sell": "dump_shed"},
    {"id": "land3_wheat", "caps": {**_LAND3, **_WHEAT_PUSH, "max_paid_land": 3}},
)


def active_macros():
    if os.environ.get("CHAMP_WIDE") == "1":
        return WIDE_MACROS
    return MACROS


def search_day_bounds():
    lo = SEARCH_DAY_LO
    hi = SEARCH_DAY_HI
    try:
        lo = int(os.environ.get("CHAMP_SEARCH_DAY_LO", lo) or lo)
        hi = int(os.environ.get("CHAMP_SEARCH_DAY_HI", hi) or hi)
    except (TypeError, ValueError):
        pass
    return lo, hi


def forward_days():
    try:
        return max(1, int(os.environ.get("CHAMP_FORWARD_DAYS", FORWARD_DAYS) or FORWARD_DAYS))
    except (TypeError, ValueError):
        return FORWARD_DAYS

_PASS = {"farmer": ["PASS"], "hands": [], "market": []}
_SELLABLES = ("MELON", "STRAWBERRY", "MILK", "WOOL")
_EXEC = None
LAST_SEARCH = None


def pass_agent(_observation, _configuration):
    return dict(_PASS)


def obs_for(env, seat):
    data = encode_observation(env.state[int(seat)].observation)
    data["player"] = int(seat)
    return data


def snapshot_sessions():
    from src.agent import policy as pol
    return copy.deepcopy(pol._SESSIONS)


def restore_sessions(snap):
    from src.agent import policy as pol
    pol._SESSIONS.clear()
    if snap:
        pol._SESSIONS.update(copy.deepcopy(snap))


def overlay_market(action, option, observation):
    """Rewrite production market orders. Does not retune strategy.json caps."""
    raw = action if isinstance(action, dict) else {}
    market = []
    for order in raw.get("market") or []:
        if isinstance(order, list):
            market.append(list(order))
    sell = (option or {}).get("sell") or "inherit"
    if sell == "strip":
        market = [o for o in market if not o or o[0] != "SELL"]
    elif sell == "dump_shed":
        private = {}
        if isinstance(observation, dict):
            private = observation.get("private") or {}
        shed = dict(private.get("shed") or {})
        have = {o[1] for o in market if len(o) >= 2 and o[0] == "SELL"}
        for item in _SELLABLES:
            n = int(shed.get(item, 0) or 0)
            if n > 0 and item not in have and len(market) < MAX_MARKET_ORDERS:
                market.append(["SELL", item, n])
    if (option or {}).get("land") == "force":
        if not any(o and o[0] == "BUY_LAND" for o in market):
            if len(market) < MAX_MARKET_ORDERS:
                market.append(["BUY_LAND"])
    if (option or {}).get("hire") == "force":
        if not any(o and o[0] == "HIRE" for o in market):
            if len(market) < MAX_MARKET_ORDERS:
                market.append(["HIRE"])
    animal = (option or {}).get("animal")
    if animal in ("COW", "SHEEP"):
        have_an = any(
            o and o[0] == "BUY_ANIMAL" and len(o) > 1 and o[1] == animal
            for o in market
        )
        if not have_an and len(market) < MAX_MARKET_ORDERS:
            market.append(["BUY_ANIMAL", animal, 1])
    out = dict(raw)
    out["market"] = market[:MAX_MARKET_ORDERS]
    if "farmer" not in out:
        out["farmer"] = ["PASS"]
    if "hands" not in out:
        out["hands"] = []
    return out


def nested_opponent(opp_fn):
    if opp_fn is None:
        return pass_agent
    if type(opp_fn).__name__ == "IsolatedFileAgent":
        from src.agent.policy import agent as prod
        return prod
    return opp_fn


def opp_kind(opp_fn):
    """Workers cannot pickle IsolatedFileAgent; map to a named continuation."""
    if opp_fn is None:
        return "pass"
    if type(opp_fn).__name__ == "IsolatedFileAgent":
        return "prod"
    name = getattr(opp_fn, "__name__", "") or ""
    if name in ("pass_agent", "agent") and getattr(opp_fn, "__module__", "") == (
        "tools.engine_day_teacher"
    ):
        return "pass"
    if opp_fn is pass_agent:
        return "pass"
    return "prod"


def resolve_opp(kind):
    if kind == "pass":
        return pass_agent
    from src.agent.policy import agent as prod
    return prod


def farm_fingerprint(env, seat):
    seat = int(seat)
    farm = env.state[0].observation.farms[seat]
    plants = {"WHEAT": 0, "STRAWBERRY": 0, "MELON": 0}
    for row in farm.get("tiles") or []:
        for tile in row:
            if isinstance(tile, dict) and tile.get("kind") == "PLANT":
                crop = tile.get("crop")
                if crop in plants:
                    plants[crop] += 1
    paid = max(0, len(farm.get("unlocked_quadrants") or ["NW"]) - 1)
    return {
        "own": farm_money(env, seat),
        "opp": farm_money(env, 1 - seat),
        "paid_land": paid,
        "plants": plants,
        "day": int(getattr(env.state[0].observation, "day", 0) or 0),
        "hour": int(getattr(env.state[0].observation, "hour", 0) or 0),
    }


def features_from_obs(obs):
    """Online-safe buckets. No env clone."""
    if not isinstance(obs, dict):
        obs = {}
    seat = 0
    try:
        seat = int(obs.get("player", 0) or 0)
    except (TypeError, ValueError):
        seat = 0
    farms = obs.get("farms") or []
    farm = farms[seat] if seat < len(farms) and isinstance(farms[seat], dict) else {}
    paid = max(0, len(farm.get("unlocked_quadrants") or ["NW"]) - 1)
    private = obs.get("private") if isinstance(obs.get("private"), dict) else {}
    shed = private.get("shed") if isinstance(private.get("shed"), dict) else {}
    sellable = 0
    for item in _SELLABLES:
        try:
            sellable += int(shed.get(item, 0) or 0)
        except (TypeError, ValueError):
            pass
    try:
        cash = float(farm.get("money", 0) or 0)
    except (TypeError, ValueError):
        cash = 0.0
    day = int(obs.get("day", 0) or 0)
    return {
        "day": day,
        "paid_land": int(paid),
        "cash_bucket": int(cash) // 5000,
        "sellable_bucket": int(sellable) // 10,
    }


def bucket_key(feat):
    return "%s|%s|%s|%s" % (
        int(feat.get("day", 0) or 0),
        int(feat.get("paid_land", 0) or 0),
        int(feat.get("cash_bucket", 0) or 0),
        int(feat.get("sellable_bucket", 0) or 0),
    )


def production_action(obs, option):
    """Production agent plus in-memory overlays. Does not write strategy.json."""
    from src.agent.policy import agent as prod
    from src.agent.strategy import temporary_overrides
    caps = (option or {}).get("caps")
    if caps:
        with temporary_overrides(params_by_layer={"staged_cap2": dict(caps)}):
            raw = prod(obs, {})
    else:
        raw = prod(obs, {})
    return overlay_market(raw, option, obs)


def rollout_option(env, seat, option, opp_fn, days=FORWARD_DAYS):
    """Advance `env` with production+overlay vs opp_fn. Mutates env."""
    opp = nested_opponent(opp_fn)
    turns = max(1, int(days) * TURNS_PER_DAY)
    for _ in range(turns):
        acts = []
        for player in (0, 1):
            obs = obs_for(env, player)
            if player == int(seat):
                acts.append(production_action(obs, option))
            else:
                acts.append(opp(obs, {}))
        env.step(acts)
        if getattr(env, "done", False):
            break
    fp = farm_fingerprint(env, seat)
    fp["margin"] = float(fp["own"]) - float(fp["opp"])
    fp["option"] = dict(option)
    return fp


def _rollout_job(payload):
    env = pickle.loads(payload["env_blob"])
    restore_sessions(payload["sessions"])
    option = payload["option"]
    opp = resolve_opp(payload["opp_kind"])
    rec = rollout_option(env, payload["seat"], option, opp, days=payload["days"])
    rec["option_id"] = option.get("id")
    return rec


def _use_pool():
    if os.environ.get("CHAMP_SERIAL") == "1":
        return False
    if os.environ.get("PYTEST_CURRENT_TEST"):
        return False
    try:
        return int(os.environ.get("CHAMP_MACRO_WORKERS", "4") or "4") > 1
    except (TypeError, ValueError):
        return False


def _max_workers():
    try:
        n = int(os.environ.get("CHAMP_MACRO_WORKERS", "4") or "4")
    except (TypeError, ValueError):
        n = 4
    cpu = os.cpu_count() or 1
    return max(1, min(n, cpu, len(MACROS)))


def _executor():
    global _EXEC
    if _EXEC is None:
        _EXEC = ProcessPoolExecutor(max_workers=_max_workers())
    return _EXEC


def shutdown_macro_pool():
    global _EXEC
    if _EXEC is not None:
        _EXEC.shutdown(wait=True)
        _EXEC = None


def _append_label(rec):
    path = os.environ.get("CHAMP_OVERLAY_LABELS") or ""
    if not path:
        return
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec, sort_keys=True) + "\n")
        fh.flush()
        try:
            os.fsync(fh.fileno())
        except OSError:
            pass


def choose_macro(env, seat, opp_fn, days=None):
    """Pick the overlay with the best cloned game-margin. Not own-cash."""
    global LAST_SEARCH
    if days is None:
        days = forward_days()
    macros = active_macros()
    snap = snapshot_sessions()
    env_blob = pickle.dumps(env, protocol=pickle.HIGHEST_PROTOCOL)
    kind = opp_kind(opp_fn)
    jobs = []
    for option in macros:
        jobs.append({
            "env_blob": env_blob,
            "sessions": snap,
            "option": dict(option),
            "opp_kind": kind,
            "seat": int(seat),
            "days": int(days),
        })
    if _use_pool():
        recs = list(_executor().map(_rollout_job, jobs))
    else:
        recs = []
        for job in jobs:
            restore_sessions(snap)
            recs.append(_rollout_job(job))
    restore_sessions(snap)
    best = dict(macros[0])
    best_key = None
    for rec in recs:
        option = rec.get("option") or macros[0]
        key = (float(rec.get("margin") or 0.0), 1 if option.get("id") == "prod" else 0)
        if best_key is None or key > best_key:
            best_key = key
            best = dict(option)
    obs = obs_for(env, seat)
    feat = features_from_obs(obs)
    try:
        seed = int(getattr(env.configuration, "seed", 0) or 0)
    except (TypeError, ValueError):
        seed = 0
    LAST_SEARCH = {
        "seed": seed,
        "seat": int(seat),
        "features": feat,
        "bucket": bucket_key(feat),
        "option_id": best.get("id"),
        "option": dict(best),
        "margins": {
            str((r.get("option") or {}).get("id")): float(r.get("margin") or 0.0)
            for r in recs
        },
        "parallel": _use_pool(),
        "workers": _max_workers() if _use_pool() else 1,
        "n_macros": len(macros),
        "forward_days": int(days),
    }
    _append_label(LAST_SEARCH)
    return best


def in_search_window(day, hour):
    lo, hi = search_day_bounds()
    return int(hour) == 0 and lo <= int(day) <= hi
