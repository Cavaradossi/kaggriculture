"""CHAMP-P5 one-day beam teacher. Offline only. Not imported by policy.py.

v1: beam prune, production child, crash/illegal/bankruptcy prune,
exact full-state + session fingerprint cache. No dominance pruning.
Forbidden in v1: MCTS, alpha-beta, learned bounds, approx transposition.
"""
from __future__ import annotations

import copy
import hashlib
import pickle
import time

from src.agent.constants import TURNS_PER_DAY
from tools.engine_day_teacher import (
    farm_fingerprint, obs_for, overlay_market, pass_agent, production_action,
    restore_sessions, snapshot_sessions,
)
from tools.obs_codec import encode_observation, farm_money

FEATURE_TAGS = {
    "day": "ONLINE_OBSERVABLE",
    "hour": "ONLINE_OBSERVABLE",
    "cash": "ONLINE_OBSERVABLE",
    "paid_land": "ONLINE_OBSERVABLE",
    "public_prices": "ONLINE_OBSERVABLE",
    "private_shed": "ONLINE_OBSERVABLE",
    "clone_env": "PRIVILEGED_TEACHER_ONLY",
    "opponent_private": "PRIVILEGED_TEACHER_ONLY",
    "beam_values": "PRIVILEGED_TEACHER_ONLY",
    "session_fingerprint": "PRIVILEGED_TEACHER_ONLY",
}

BEAM_MACROS = (
    {"id": "prod", "sell": "inherit", "land": "inherit"},
    {"id": "force_sell", "sell": "dump_shed", "land": "inherit"},
    {"id": "hold_cash", "sell": "strip", "land": "inherit"},
    {"id": "buy_land", "sell": "inherit", "land": "force"},
    {"id": "wheat_push", "caps": {
        "wheat_full_cap": 60, "strawberry_full_cap": 28, "strawberry_open_cap": 28,
        "melon_early_cap": 10, "max_paid_land": 2,
    }},
)

WHEAT_DUMP = {
    "id": "wheat_dump",
    "caps": {
        "wheat_full_cap": 60, "strawberry_full_cap": 28, "strawberry_open_cap": 28,
        "melon_early_cap": 10, "max_paid_land": 2,
    },
    "sell": "dump_shed",
}

_PASS = {"farmer": ["PASS"], "hands": [], "market": []}


def dominance_prune(_nodes):
    raise RuntimeError("CHAMP-P5 v1: dominance pruning is disabled")


def full_state_fingerprint(env, sessions):
    blob = pickle.dumps((env, sessions), protocol=4)
    return hashlib.sha256(blob).hexdigest(), blob


def rich_farm_view(env, seat):
    seat = int(seat)
    obs = encode_observation(env.state[int(seat)].observation)
    obs["player"] = seat
    farm = (obs.get("farms") or [{}])[seat] if obs.get("farms") else {}
    tiles = farm.get("tiles") or []
    crops = []
    animals = []
    water = 0
    for y, row in enumerate(tiles):
        for x, tile in enumerate(row or []):
            if not isinstance(tile, dict):
                continue
            kind = tile.get("kind")
            if kind == "PLANT":
                crops.append({
                    "crop": tile.get("crop"),
                    "age": tile.get("age"),
                    "watered": tile.get("watered"),
                    "xy": [x, y],
                })
                if tile.get("watered"):
                    water += 1
            elif kind in ("COW", "SHEEP", "GOOSE", "CHICKEN") or tile.get("animal"):
                animals.append({
                    "kind": tile.get("animal") or kind,
                    "fed": tile.get("fed_today"),
                    "xy": [x, y],
                })
    private = obs.get("private") if isinstance(obs.get("private"), dict) else {}
    return {
        "own": farm_money(env, seat),
        "opp": farm_money(env, 1 - seat),
        "day": int(obs.get("day", 0) or 0),
        "hour": int(obs.get("hour", 0) or 0),
        "paid_land": max(0, len(farm.get("unlocked_quadrants") or ["NW"]) - 1),
        "crew": 1 + len(farm.get("hands") or []),
        "crops": crops,
        "animals": animals,
        "watered_plants": water,
        "shed": dict(private.get("shed") or {}),
        "inventory": dict(private.get("inventory") or {}),
        "prices": dict((obs.get("market") or {}) if isinstance(obs.get("market"), dict) else {}),
        "status": [env.state[0].status, env.state[1].status],
    }


def _illegal_or_crash(env):
    return any(
        str(s).upper() in ("ERROR", "INVALID", "TIMEOUT")
        for s in (env.state[0].status, env.state[1].status)
    )


def _bankrupt(env, seat):
    return farm_money(env, int(seat)) < 0


def rollout_one_day(env, seat, option, opp_fn):
    """Mutates env by one engine day. Returns view + first action."""
    opp = opp_fn or pass_agent
    first = None
    for turn in range(TURNS_PER_DAY):
        acts = []
        for player in (0, 1):
            obs = obs_for(env, player)
            if player == int(seat):
                act = production_action(obs, option)
                if first is None:
                    first = copy.deepcopy(act)
                acts.append(act)
            else:
                acts.append(opp(obs, {}))
        env.step(acts)
        if getattr(env, "done", False) or _illegal_or_crash(env):
            break
    view = rich_farm_view(env, seat)
    view["first_action"] = first
    view["crash"] = _illegal_or_crash(env)
    view["bankrupt"] = _bankrupt(env, seat)
    view["option"] = dict(option)
    return view


def terminal_score(view, kind="A"):
    own = float(view.get("own") or 0.0)
    opp = float(view.get("opp") or 0.0)
    margin = own - opp
    if kind == "A":
        return margin
    shed = view.get("shed") or {}
    prices = view.get("prices") or {}
    liq = 0.0
    for item, n in shed.items():
        try:
            px = float((prices.get(item) or {}).get("sell") or prices.get(item) or 0)
        except (TypeError, ValueError, AttributeError):
            px = 0.0
        if not px:
            px = {"MELON": 8, "STRAWBERRY": 12, "MILK": 6, "WOOL": 10, "WHEAT": 2}.get(
                str(item), 0
            )
        liq += px * int(n or 0)
    if kind == "B":
        return margin + liq
    crops = view.get("crops") or []
    crop_val = 0.0
    for rec in crops:
        crop = rec.get("crop")
        crop_val += {"WHEAT": 10, "STRAWBERRY": 40, "MELON": 30, "CARROT": 8, "TOMATO": 12}.get(
            str(crop), 0
        )
    animals = view.get("animals") or []
    herd_val = 80 * len(animals)
    land_val = 1000 * int(view.get("paid_land") or 0)
    return margin + liq + crop_val + herd_val + land_val


def _clone_env(env):
    return copy.deepcopy(env)


def expand_beam(env, seat, opp_fn, *, depth=2, beam=4, score_kind="A",
                macros=BEAM_MACROS):
    """One-day edges, re-expand next day. Production child is always kept."""
    t0 = time.perf_counter()
    root_sessions = snapshot_sessions()
    cache = {}
    root_fp, _ = full_state_fingerprint(env, root_sessions)
    nodes = [{
        "env": _clone_env(env),
        "sessions": copy.deepcopy(root_sessions),
        "score": 0.0,
        "sequence": [],
        "first_action": None,
        "prod_path": True,
        "view": rich_farm_view(env, seat),
    }]
    stats = {"nodes": 0, "cache_hits": 0, "pruned": 0, "depth": int(depth),
             "beam": int(beam), "score_kind": score_kind}
    for _d in range(int(depth)):
        nxt = []
        for node in nodes:
            for option in macros:
                restore_sessions(node["sessions"])
                child_env = _clone_env(node["env"])
                fp, _blob = full_state_fingerprint(child_env, snapshot_sessions())
                cache_key = (fp, option.get("id"))
                if cache_key in cache:
                    stored = cache[cache_key]
                    rec = dict(stored)
                    rec["_env"] = copy.deepcopy(stored["_env"])
                    rec["_sessions"] = copy.deepcopy(stored["_sessions"])
                    stats["cache_hits"] += 1
                else:
                    rec = rollout_one_day(child_env, seat, option, opp_fn)
                    rec["_env"] = child_env
                    rec["_sessions"] = snapshot_sessions()
                    cache[cache_key] = rec
                    stats["nodes"] += 1
                if rec.get("crash") or rec.get("bankrupt"):
                    stats["pruned"] += 1
                    continue
                child = {
                    "env": rec["_env"],
                    "sessions": rec["_sessions"],
                    "score": float(terminal_score(rec, score_kind)),
                    "sequence": list(node["sequence"]) + [option.get("id")],
                    "first_action": node["first_action"] or rec.get("first_action"),
                    "prod_path": bool(node["prod_path"] and option.get("id") == "prod"),
                    "view": rec,
                }
                nxt.append(child)
        if not nxt:
            break
        prod_keep = [n for n in nxt if n.get("prod_path") or (
            n.get("sequence") and n["sequence"][-1] == "prod"
        )]
        nxt.sort(key=lambda n: n["score"], reverse=True)
        kept = nxt[: max(1, int(beam))]
        for extra in prod_keep:
            if extra not in kept:
                kept.append(extra)
                break
        nodes = kept
    nodes.sort(key=lambda n: n["score"], reverse=True)
    best = nodes[0] if nodes else None
    prod = None
    for node in nodes:
        if node.get("prod_path") or node.get("sequence") == ["prod"] * len(node.get("sequence") or []):
            prod = node
            break
    restore_sessions(root_sessions)
    stats["wall_s"] = round(time.perf_counter() - t0, 4)
    stats["root_fp"] = root_fp
    return {
        "best": None if best is None else {
            "score": best["score"],
            "sequence": best["sequence"],
            "first_action": best["first_action"],
            "view": {k: v for k, v in (best.get("view") or {}).items()
                     if k not in ("_env", "_sessions", "first_action", "crops", "animals")},
        },
        "production_child": None if prod is None else {
            "score": prod["score"],
            "sequence": prod["sequence"],
        },
        "n_kept": len(nodes),
        "stats": stats,
        "macros": [m["id"] for m in macros],
    }


def choose_day_option(env, seat, opp_fn, **kwargs):
    rec = expand_beam(env, seat, opp_fn, depth=1, beam=max(2, kwargs.get("beam", 4)),
                      score_kind=kwargs.get("score_kind", "A"))
    seq = (rec.get("best") or {}).get("sequence") or ["prod"]
    oid = seq[0] if seq else "prod"
    for option in BEAM_MACROS:
        if option["id"] == oid:
            return dict(option), rec
    return dict(BEAM_MACROS[0]), rec
