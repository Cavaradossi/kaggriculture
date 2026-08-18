#!/usr/bin/env python3
"""PRODUCTION-STATE-VALUE-ATLAS-001. Offline. Does not change production."""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import os
import pickle
import subprocess
import sys
import tarfile
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from tools.obs_codec import encode_observation, farm_money  # noqa: E402
from tools.value_atlas_common import (  # noqa: E402
    ENGINE_SHA, HORIZONS, OPTIONS, P3_COMMIT, PHASES, SAMPLE_DAYS, SEALED_SPLITS,
    SOURCES, SPLITS, Heartbeat, append_jsonl, job_key, load_jsonl, ndcg_at_k,
    phase_for_day, require_engine, seeds_for_split, spearman, split_for_seed,
    write_json,
)

RESULTS = os.path.join(ROOT, "src", "agent", "experiments", "results", "value_atlas")
BLOB_DIR = os.path.join(ROOT, "replay", "value_atlas")
P3_DIR = os.path.join(ROOT, "dist", "p3-55575319")
PREREG = os.path.join(
    ROOT, "src", "agent", "experiments", "prereg", "production_state_value_atlas.json",
)
REGISTRY = os.path.join(ROOT, "src", "agent", "experiments", "prereg", "seed_registry.json")


class HoldoutLocked(RuntimeError):
    """CARD-VALUE-02 must not read the sealed holdout split."""


def deadline_hit():
    raw = os.environ.get("VALUE_ATLAS_DEADLINE")
    if not raw:
        return False
    try:
        return time.time() > float(raw)
    except ValueError:
        return False


def _obs(env, seat):
    data = encode_observation(env.state[int(seat)].observation)
    data["player"] = int(seat)
    return data


def _farm_of(obs, seat=None):
    player = int(seat if seat is not None else (obs.get("player", 0) or 0))
    farms = obs.get("farms") or []
    return farms[player] if player < len(farms) and isinstance(farms[player], dict) else {}


def load_production_agent():
    from src.agent.policy import agent, reset_sessions
    return agent, reset_sessions


def ensure_p3_artifact():
    """Materialize the frozen P3 tree under gitignored dist/. Never writes strategy.json."""
    main_py = os.path.join(P3_DIR, "main.py")
    if os.path.isfile(main_py):
        return main_py
    os.makedirs(P3_DIR, exist_ok=True)
    fd, tar_path = tempfile.mkstemp(suffix=".tar", prefix="p3-archive-")
    os.close(fd)
    try:
        subprocess.check_call(
            ["git", "archive", "--format=tar", P3_COMMIT, "main.py", "src", "-o", tar_path],
            cwd=ROOT,
        )
        with tarfile.open(tar_path, "r") as tf:
            tf.extractall(P3_DIR)
    finally:
        try:
            os.remove(tar_path)
        except OSError:
            pass
    if not os.path.isfile(main_py):
        raise FileNotFoundError("P3 archive missing main.py at %s" % P3_DIR)
    return main_py


def load_p3_agent():
    from tools.winrate_gate import IsolatedFileAgent
    return IsolatedFileAgent(ensure_p3_artifact())


def wrap_option(base_fn, option):
    def agent(observation, configuration):
        raw = base_fn(observation, configuration)
        act = dict(raw) if isinstance(raw, dict) else {"farmer": ["PASS"], "hands": [], "market": []}
        if option == "continue":
            return act
        market = [list(o) for o in (act.get("market") or []) if isinstance(o, list)]
        obs = observation if isinstance(observation, dict) else {}
        private = obs.get("private") if isinstance(obs.get("private"), dict) else {}
        shed = dict(private.get("shed") or {})
        farm = _farm_of(obs)
        money = float(farm.get("money", 0) or 0)
        unlocked = list(farm.get("unlocked_quadrants") or ["NW"])
        if option == "sell_available":
            have = {o[1] for o in market if len(o) >= 2 and o[0] == "SELL"}
            for item, n in shed.items():
                n = int(n or 0)
                if n > 0 and item not in have:
                    market.append(["SELL", item, n])
        elif option == "withhold":
            market = [o for o in market if not o or o[0] != "SELL"]
        elif option == "buy_land":
            from src.agent.constants import LAND_ORDER, LAND_PRICES
            paid = [q for q in LAND_ORDER if q in unlocked]
            price = LAND_PRICES[len(paid)] if len(paid) < len(LAND_PRICES) else None
            if price is not None and money >= price and not any(o and o[0] == "BUY_LAND" for o in market):
                market.append(["BUY_LAND"])
        elif option == "hire":
            if not any(o and o[0] == "HIRE" for o in market):
                market.append(["HIRE"])
        act["market"] = market[:10]
        return act
    return agent


def snapshot_sessions():
    from src.agent import policy as pol
    return copy.deepcopy(getattr(pol, "_SESSIONS", {}))


def restore_sessions(saved):
    from src.agent import policy as pol
    pol._SESSIONS.clear()
    pol._SESSIONS.update(copy.deepcopy(saved))


def action_digest(act):
    return hashlib.sha256(json.dumps(act, sort_keys=True, default=str).encode()).hexdigest()


def cash_only_score(obs, seat):
    return float(_farm_of(obs, seat).get("money", 0) or 0)


def ledger_proxy_score(obs, seat):
    """Observable screening value. Uses public market + own private shed/tiles."""
    from src.agent.lib.prices import price_for
    from src.agent.constants import CROPS

    farm = _farm_of(obs, seat)
    cash = float(farm.get("money", 0) or 0)
    market = obs.get("market") if isinstance(obs.get("market"), dict) else {}
    inventory = market.get("inventory") if isinstance(market.get("inventory"), dict) else {}
    private = obs.get("private") if isinstance(obs.get("private"), dict) else {}
    shed = dict(private.get("shed") or {})
    total = cash
    for item, qty in shed.items():
        inv = inventory.get(item, 10000)
        if isinstance(inv, dict):
            inv = inv.get("quantity", inv.get("count", 10000))
        price = price_for(str(item), int(inv or 0))
        if price is not None:
            total += int(qty or 0) * float(price)
    tiles = farm.get("tiles") or []
    for row in tiles:
        for tile in row or []:
            if not isinstance(tile, dict):
                continue
            crop = tile.get("crop")
            if crop not in CROPS:
                continue
            inv = inventory.get(crop, 10000)
            if isinstance(inv, dict):
                inv = inv.get("quantity", inv.get("count", 10000))
            price = price_for(str(crop), int(inv or 0)) or 0
            spec = CROPS[crop]
            remaining = max(0, int(spec.get("max_yield", 0) or 0) * 0.35)
            total += remaining * float(price)
    return total


def _inv_price(obs, item):
    from src.agent.lib.prices import price_for
    market = obs.get("market") if isinstance(obs.get("market"), dict) else {}
    inventory = market.get("inventory") if isinstance(market.get("inventory"), dict) else {}
    inv = inventory.get(item, 10000)
    if isinstance(inv, dict):
        inv = inv.get("quantity", inv.get("count", 10000))
    return price_for(str(item), int(inv or 0))


# Frozen after inspecting terminal winners on seeds 13000-13015 only.
# Confirmation must use 13016-13031. Not a promotion evaluator.
PHASE_OPTION_PRIOR = {
    "early": {"hire": 4, "sell_available": 3, "continue": 2, "withhold": 1, "buy_land": 0},
    "mid": {"withhold": 4, "sell_available": 3, "continue": 2, "buy_land": 1, "hire": 0},
    "late": {"sell_available": 4, "withhold": 3, "continue": 2, "buy_land": 1, "hire": 0},
    "liquidation": {"continue": 4, "sell_available": 3, "withhold": 2, "buy_land": 1, "hire": 0},
}


def option_evaluators(obs, seat):
    """Option-conditioned observable scores. cash_only is option-blind on purpose."""
    from src.agent.constants import LAND_ORDER, LAND_PRICES, hire_cost

    cash = cash_only_score(obs, seat)
    farm = _farm_of(obs, seat)
    private = obs.get("private") if isinstance(obs.get("private"), dict) else {}
    shed = dict(private.get("shed") or {})
    shed_value = 0.0
    for item, qty in shed.items():
        price = _inv_price(obs, item)
        if price is not None:
            shed_value += int(qty or 0) * float(price)
    crop_value = ledger_proxy_score(obs, seat) - cash - shed_value
    unlocked = list(farm.get("unlocked_quadrants") or ["NW"])
    paid = [q for q in LAND_ORDER if q in unlocked]
    land_price = LAND_PRICES[len(paid)] if len(paid) < len(LAND_PRICES) else None
    can_buy = land_price is not None and cash >= land_price
    day = int(obs.get("day", 0) or 0)
    phase = phase_for_day(day) or "mid"
    prior = PHASE_OPTION_PRIOR[phase]
    scores = {}
    for option in OPTIONS:
        if option == "withhold":
            proxy = cash + crop_value
        elif option == "sell_available":
            proxy = cash + shed_value + crop_value
        elif option == "buy_land" and can_buy:
            extra = 0.0
            wheat_p = _inv_price(obs, "WHEAT") or 0
            extra += 8 * 0.35 * 6 * float(wheat_p)
            proxy = cash - float(land_price) + shed_value + crop_value + extra
        elif option == "hire":
            proxy = cash - float(hire_cost(0)) + shed_value + crop_value
        else:
            proxy = cash + 0.5 * shed_value + crop_value
        scores[option] = {
            "cash_only": cash,
            "ledger_proxy": proxy,
            "phase_option_prior": float(prior.get(option, 0)),
        }
    return scores


def evaluators_for_obs(obs, seat):
    return {
        "cash_only": cash_only_score(obs, seat),
        "ledger_proxy": ledger_proxy_score(obs, seat),
    }


def assert_split_readable(split, unlock_holdout=False):
    if split in SEALED_SPLITS and not unlock_holdout:
        raise HoldoutLocked("holdout split %s is sealed for CARD-VALUE-02" % split)


def iter_state_jobs(sources, seeds, days=SAMPLE_DAYS, seat=0, limit=None):
    """Interleave sources per seed so a global limit cannot drop P3."""
    jobs = []
    for seed in seeds:
        if split_for_seed(seed) is None:
            continue
        for source in sources:
            for day in days:
                jobs.append((source, int(seed), int(day), int(seat)))
                if limit and len(jobs) >= int(limit):
                    return jobs
    return jobs


def generate_episode(source, seed, own_fn, opp_fn, days=SAMPLE_DAYS, extra_after=8):
    from kaggle_environments import make
    from src.agent.policy import reset_sessions

    reset_sessions()
    if hasattr(own_fn, "reset"):
        own_fn.reset()
    if hasattr(opp_fn, "reset") and opp_fn is not own_fn:
        opp_fn.reset()
    env = make("kaggriculture", configuration={"seed": int(seed)})
    wanted = set(int(d) for d in days)
    snapshots = []
    suffix = []
    extra = 0
    captured_all = False
    while True:
        day = int(getattr(env.state[0].observation, "day", 0) or 0)
        hour = int(getattr(env.state[0].observation, "hour", 0) or 0)
        if hour == 0 and day in wanted:
            rec = {
                "source": source,
                "seed": int(seed),
                "day": day,
                "hour": hour,
                "seat": 0,
                "split": split_for_seed(seed),
                "phase": phase_for_day(day),
                "obs": _obs(env, 0),
                "evaluators": evaluators_for_obs(_obs(env, 0), 0),
                "sessions": snapshot_sessions(),
                "blob": pickle.dumps(env, protocol=4),
                "engine": ENGINE_SHA,
            }
            snapshots.append(rec)
            wanted.discard(day)
            if not wanted:
                captured_all = True
        a0 = own_fn(_obs(env, 0), {})
        a1 = opp_fn(_obs(env, 1), {})
        suffix.append({"day": day, "hour": hour, "own": action_digest(a0), "opp": action_digest(a1)})
        env.step([a0, a1])
        if getattr(env, "done", False):
            break
        if captured_all:
            extra += 1
            if extra >= int(extra_after):
                break
    crash = any(str(s).upper() in ("ERROR", "INVALID", "TIMEOUT") for s in (
        env.state[0].status, env.state[1].status,
    ))
    return {
        "source": source,
        "seed": int(seed),
        "crash": crash,
        "snapshots": snapshots,
        "suffix": suffix,
        "terminal_margin": farm_money(env, 0) - farm_money(env, 1),
    }


def write_snapshots(episode, blob_dir=BLOB_DIR):
    os.makedirs(blob_dir, exist_ok=True)
    rows = []
    for rec in episode["snapshots"]:
        blob_name = "%s_%s_d%s.pkl" % (rec["source"], rec["seed"], rec["day"])
        blob_path = os.path.join(blob_dir, blob_name)
        with open(blob_path, "wb") as fh:
            fh.write(rec["blob"])
        slim = {k: v for k, v in rec.items() if k not in ("blob", "sessions")}
        slim["blob_path"] = blob_path
        sess_path = blob_path + ".sessions.pkl"
        try:
            with open(sess_path, "wb") as fh:
                pickle.dump(rec.get("sessions") or {}, fh, protocol=4)
            slim["sessions_path"] = sess_path
        except Exception as exc:
            slim["sessions_path"] = None
            slim["sessions_error"] = str(exc)
        slim["key"] = job_key(rec["source"], rec["seed"], rec["day"], rec["seat"])
        rows.append(slim)
    return rows


def replay_from_blob(blob, own_fn, opp_fn, turns, sessions=None):
    env = pickle.loads(blob)
    if sessions:
        restore_sessions(sessions)
    hashes = []
    for _ in range(int(turns)):
        a0 = own_fn(_obs(env, 0), {})
        a1 = opp_fn(_obs(env, 1), {})
        hashes.append(action_digest(a0))
        env.step([a0, a1])
        if getattr(env, "done", False):
            break
    crash = any(str(s).upper() in ("ERROR", "INVALID", "TIMEOUT") for s in (
        env.state[0].status, env.state[1].status,
    ))
    return {
        "own_hashes": hashes,
        "crash": crash,
        "game_margin": farm_money(env, 0) - farm_money(env, 1),
        "own": farm_money(env, 0),
        "opp": farm_money(env, 1),
    }


def prove_fork(source, seed, steps_after=8, sample_day=3):
    """Live-session fork: pickle+sessions then unwrapped own policy matches original suffix."""
    require_engine()
    own_fn, reset_sessions = load_production_agent()
    opp_fn = own_fn
    p3 = None
    try:
        if source == "p3":
            p3 = load_p3_agent()
            own_fn = p3
        episode = generate_episode(
            source, seed, own_fn, opp_fn, days=(sample_day,), extra_after=steps_after,
        )
        if not episode["snapshots"]:
            return {"status": "NO_SNAPSHOT", "source": source, "seed": seed}
        snap = episode["snapshots"][0]
        start = None
        for i, row in enumerate(episode["suffix"]):
            if row["day"] == sample_day and row["hour"] == 0:
                start = i
                break
        expected = [row["own"] for row in episode["suffix"][start:start + steps_after]]
        # In-process production can restore _SESSIONS. Isolated P3 cannot; the
        # live subprocess has already consumed the suffix, so P3 fork proof
        # rebuilds from seed in a fresh IsolatedFileAgent (see --source p3).
        if source == "p3":
            p3.close()
            p3 = load_p3_agent()
            rebuilt = generate_episode(source, seed, p3, load_production_agent()[0], days=(sample_day,), extra_after=0)
            snap = rebuilt["snapshots"][0]
            own_fn = p3
        got = replay_from_blob(
            snap["blob"], own_fn, load_production_agent()[0], steps_after,
            sessions=None if source == "p3" else snap["sessions"],
        )
        match = got["own_hashes"] == expected[:len(got["own_hashes"])] and not got["crash"]
        return {
            "status": "OK" if match else "FORK_MISMATCH",
            "source": source,
            "seed": int(seed),
            "day": sample_day,
            "expected": expected,
            "got": got["own_hashes"],
            "crash": got["crash"] or episode["crash"],
            "engine": ENGINE_SHA,
        }
    finally:
        if p3 is not None:
            p3.close()
        reset_sessions()


def prove_distinct(source, seed, day, prefix_turns=24):
    require_engine()
    own_fn, reset_sessions = load_production_agent()
    opp_fn = own_fn
    p3 = None
    try:
        if source == "p3":
            p3 = load_p3_agent()
            own_fn = p3
        episode = generate_episode(source, seed, own_fn, opp_fn, days=(day,), extra_after=0)
        if not episode["snapshots"]:
            return {"status": "NO_SNAPSHOT", "collisions": [], "distinct": []}
        snap = episode["snapshots"][0]
        rows = {}
        for option in OPTIONS:
            wrapped = wrap_option(own_fn, option)
            replay = replay_from_blob(snap["blob"], wrapped, opp_fn, prefix_turns, sessions=snap["sessions"])
            rows[option] = {
                "action_hash": hashlib.sha256("".join(replay["own_hashes"]).encode()).hexdigest(),
                "crash": replay["crash"],
            }
        collisions = []
        names = list(rows)
        for i, a in enumerate(names):
            for b in names[i + 1:]:
                if rows[a]["action_hash"] == rows[b]["action_hash"]:
                    collisions.append([a, b])
        distinct = [n for n in names if n not in {x for pair in collisions for x in pair} or n == "continue"]
        # keep continue even if it collides; infeasible others are the collisions' non-unique set
        unique_hashes = {}
        for name, rec in rows.items():
            unique_hashes.setdefault(rec["action_hash"], []).append(name)
        distinct_names = [names[0] for names in unique_hashes.values()]
        return {
            "status": "OK" if len(distinct_names) >= 3 else "TOO_FEW_DISTINCT",
            "source": source,
            "seed": int(seed),
            "day": int(day),
            "rows": rows,
            "collisions": collisions,
            "distinct": distinct_names,
            "n_distinct": len(distinct_names),
        }
    finally:
        if p3 is not None:
            p3.close()
        reset_sessions()


def label_state(blob, sessions, own_fn, opp_fn, option, horizon):
    from src.agent.constants import TURNS_PER_DAY
    wrapped = wrap_option(own_fn, option)
    prefix = TURNS_PER_DAY if option != "continue" else 0
    env = pickle.loads(blob)
    if sessions:
        restore_sessions(sessions)
    turns = 720 if horizon == "terminal" else max(1, int(horizon) * TURNS_PER_DAY)
    from src.agent.policy import agent as production
    for i in range(turns):
        if option == "continue":
            fn = own_fn
        elif i < prefix:
            fn = wrapped
        else:
            fn = production
        a0 = fn(_obs(env, 0), {})
        a1 = opp_fn(_obs(env, 1), {})
        env.step([a0, a1])
        if getattr(env, "done", False):
            break
    crash = any(str(s).upper() in ("ERROR", "INVALID", "TIMEOUT") for s in (
        env.state[0].status, env.state[1].status,
    ))
    own = farm_money(env, 0)
    opp = farm_money(env, 1)
    return {"own": own, "opp": opp, "game_margin": own - opp, "crash": crash, "legal": not crash}


def cmd_generate(args):
    require_engine()
    assert_split_readable(args.split, args.unlock_holdout)
    sources = [args.source] if args.source != "both" else list(SOURCES)
    seeds = seeds_for_split(args.split)[: args.max_seeds]
    jobs = iter_state_jobs(sources, seeds, limit=args.limit)
    path = os.path.join(RESULTS, "%s_states.jsonl" % args.split)
    done_keys = {row.get("key") for row in load_jsonl(path)}
    beat = Heartbeat(os.path.join(RESULTS, "%s_generate_status.json" % args.split),
                     "PRODUCTION-STATE-VALUE-ATLAS-001", len(jobs), jsonl=path)
    own_prod, reset_sessions = load_production_agent()
    p3 = None
    written = 0
    pairs = []
    seen = set()
    for source, seed, _day, _seat in jobs:
        key = (source, int(seed))
        if key not in seen:
            seen.add(key)
            pairs.append(key)
    try:
        for i, (source, seed) in enumerate(pairs, 1):
            missing = [
                day for day in SAMPLE_DAYS
                if job_key(source, seed, day, 0) not in done_keys
            ]
            if args.limit:
                missing = missing[: max(0, int(args.limit) - written)]
            if not missing:
                beat.tick(i, last="%s|%s" % (source, seed), skipped=True)
                continue
            if source == "p3" and p3 is None:
                p3 = load_p3_agent()
            own_fn = p3 if source == "p3" else own_prod
            episode = generate_episode(
                source, seed, own_fn, own_prod, days=tuple(missing), extra_after=0,
            )
            for slim in write_snapshots(episode):
                if slim["key"] in done_keys:
                    continue
                if args.limit and written >= args.limit:
                    break
                append_jsonl(path, slim)
                done_keys.add(slim["key"])
                written += 1
            beat.tick(i, last="%s|%s" % (source, seed), written=written, crash=episode["crash"])
            if args.limit and written >= args.limit:
                break
            if deadline_hit():
                beat.tick(i, state="stop_time", written=written)
                break
    finally:
        if p3 is not None:
            p3.close()
        reset_sessions()
    beat.tick(len(jobs), state="stopped_prereg" if args.dry_run else "done", written=written)
    return 0


def cmd_prove_fork(args):
    report = prove_fork(args.source, args.seed, steps_after=args.steps, sample_day=args.day)
    write_json(os.path.join(RESULTS, "fork_%s_%s.json" % (args.source, args.seed)), report)
    print(json.dumps(report, indent=2))
    return 0 if report.get("status") == "OK" else 2


def cmd_prove_distinct(args):
    report = prove_distinct(args.source, args.seed, args.day)
    write_json(os.path.join(RESULTS, "distinct_%s_%s_d%s.json" % (args.source, args.seed, args.day)), report)
    print(json.dumps({k: report[k] for k in report if k != "rows"}, indent=2))
    return 0 if report.get("status") == "OK" else 2


def _median(vals):
    if not vals:
        return None
    ordered = sorted(vals)
    return ordered[len(ordered) // 2]


def cmd_score(args):
    assert_split_readable(args.split, args.unlock_holdout)
    path = os.path.join(RESULTS, "%s_labels.jsonl" % args.split)
    rows = load_jsonl(path)
    from collections import defaultdict
    strata = defaultdict(list)
    for rec in rows:
        if rec.get("split") != args.split:
            continue
        if getattr(args, "seed_lo", None) is not None and int(rec.get("seed", -1)) < int(args.seed_lo):
            continue
        if getattr(args, "seed_hi", None) is not None and int(rec.get("seed", -1)) > int(args.seed_hi):
            continue
        source = rec.get("source")
        phase = rec.get("phase") or phase_for_day(rec.get("day"))
        labels = rec.get("labels") or {}
        term = {}
        hz1 = {}
        for opt in OPTIONS:
            block = labels.get(opt) or {}
            if (block.get("terminal") or {}).get("game_margin") is None:
                continue
            term[opt] = block["terminal"]["game_margin"]
            if (block.get("1") or {}).get("game_margin") is not None:
                hz1[opt] = block["1"]["game_margin"]
        if len(term) < 3:
            continue
        values = list(term.values())
        tie = len(set(values)) <= 1
        obs = dict(rec.get("obs") or {})
        obs.setdefault("day", rec.get("day"))
        option_scores = option_evaluators(obs, rec.get("seat", 0))
        strata[(source, phase)].append({
            "term": term,
            "tie": tie,
            "option_scores": option_scores,
            "horizon_1": hz1,
            "options": [o for o in (rec.get("distinct_options") or list(OPTIONS)) if o in term],
        })

    out = {
        "split": args.split,
        "strata": {},
        "macro": {},
        "gate_note": "development/train scores cannot promote; pooled metrics cannot promote; holdout unread",
    }
    ledger_vals = []
    prior_vals = []
    prior_lifts = []
    for key, items in sorted(strata.items()):
        nontie = [it for it in items if not it["tie"]]
        no_effect = 0
        for it in items:
            cont = it["term"].get("continue")
            if cont is not None and all(it["term"][o] == cont for o in it["term"]):
                no_effect += 1
        layer = {
            "n": len(items),
            "n_nontie": len(nontie),
            "tie_rate": (1 - (len(nontie) / len(items))) if items else 0,
            "no_effect_rate": (no_effect / len(items)) if items else 0,
        }
        for ev in ("cash_only", "ledger_proxy", "phase_option_prior", "horizon_1"):
            xs = []
            regrets = []
            ndcgs = []
            for it in nontie:
                opts = [o for o in it["options"] if o in it["term"]]
                if len(opts) < 3:
                    continue
                if ev == "horizon_1":
                    if any(o not in it["horizon_1"] for o in opts):
                        continue
                    pred_map = it["horizon_1"]
                else:
                    pred_map = {o: it["option_scores"][o][ev] for o in opts}
                true = [it["term"][o] for o in opts]
                pred = [pred_map[o] for o in opts]
                xs.append(spearman(true, pred) if len(set(pred)) > 1 else 0.0)
                ranked_true = sorted(opts, key=lambda o: it["term"][o], reverse=True)
                ranked_pred = sorted(opts, key=lambda o: pred_map[o], reverse=True)
                best = it["term"][ranked_true[0]]
                regrets.append(best - it["term"][ranked_pred[0]])
                rel = [len(opts) - ranked_true.index(o) for o in ranked_pred]
                ndcgs.append(ndcg_at_k(rel, 3))
            layer[ev] = {
                "spearman": (sum(xs) / len(xs)) if xs else None,
                "ndcg_at_3": (sum(ndcgs) / len(ndcgs)) if ndcgs else None,
                "median_top1_regret": _median(regrets),
                "n_scored": len(xs),
            }
        cash = (layer.get("cash_only") or {}).get("spearman")
        led = (layer.get("ledger_proxy") or {}).get("spearman")
        prior = (layer.get("phase_option_prior") or {}).get("spearman")
        if led is not None:
            ledger_vals.append(led)
        if prior is not None:
            prior_vals.append(prior)
            if cash is not None:
                prior_lifts.append(prior - cash)
        out["strata"]["%s/%s" % key] = layer
    out["macro"]["ledger_proxy_spearman"] = (
        sum(ledger_vals) / len(ledger_vals) if ledger_vals else None
    )
    out["macro"]["phase_option_prior_spearman"] = (
        sum(prior_vals) / len(prior_vals) if prior_vals else None
    )
    out["macro"]["phase_option_prior_lift_vs_cash_only"] = (
        sum(prior_lifts) / len(prior_lifts) if prior_lifts else None
    )
    out["macro"]["ledger_proxy_status"] = "REJECTED_IMPLEMENTATION"
    out["macro"]["phase_option_prior_status"] = "UNREGISTERED_POSTHOC"
    out["macro"]["horizon_1_is_diagnostic_only"] = True
    out_name = "%s_score.json" % args.split
    if getattr(args, "seed_lo", None) is not None or getattr(args, "seed_hi", None) is not None:
        out_name = "%s_score_%s_%s.json" % (
            args.split, args.seed_lo or "min", args.seed_hi or "max",
        )
    write_json(os.path.join(RESULTS, out_name), out)
    print(json.dumps(out, indent=2))
    return 0


def cmd_label(args):
    require_engine()
    assert_split_readable(args.split, args.unlock_holdout)
    states = load_jsonl(os.path.join(RESULTS, "%s_states.jsonl" % args.split))
    path = os.path.join(RESULTS, "%s_labels.jsonl" % args.split)
    done = {row.get("key") for row in load_jsonl(path)}
    own_prod, reset_sessions = load_production_agent()
    p3 = None
    beat = Heartbeat(os.path.join(RESULTS, "%s_label_status.json" % args.split),
                     "PRODUCTION-STATE-VALUE-ATLAS-001", len(states) * len(OPTIONS), jsonl=path)
    n = 0
    try:
        for rec in states:
            source = rec.get("source")
            state_key = job_key(source, rec["seed"], rec["day"], rec.get("seat", 0))
            if state_key in done:
                continue
            blob_path = rec.get("blob_path")
            if not blob_path or not os.path.isfile(blob_path):
                continue
            with open(blob_path, "rb") as fh:
                blob = fh.read()
            sessions = None
            sess_path = rec.get("sessions_path")
            if sess_path and os.path.isfile(sess_path):
                with open(sess_path, "rb") as fh:
                    sessions = pickle.load(fh)
            if source == "p3" and p3 is None:
                p3 = load_p3_agent()
            own_fn = p3 if source == "p3" else own_prod
            labels = {}
            for option in OPTIONS:
                opt_key = job_key(source, rec["seed"], rec["day"], rec.get("seat", 0), option)
                if opt_key in done:
                    continue
                labels[option] = {}
                for hz in HORIZONS:
                    labels[option][str(hz)] = label_state(
                        blob, sessions, own_fn, own_prod, option, hz,
                    )
            out = dict(rec)
            out["labels"] = labels
            out["key"] = job_key(source, rec["seed"], rec["day"], rec.get("seat", 0))
            if out["key"] not in done:
                append_jsonl(path, out)
                done.add(out["key"])
            n += 1
            beat.tick(n, last=out["key"])
            if args.limit and n >= args.limit:
                break
            if deadline_hit():
                beat.tick(n, state="stop_time", last=out["key"])
                break
    finally:
        if p3 is not None:
            p3.close()
        reset_sessions()
    return 0


def build_parser():
    ap = argparse.ArgumentParser(description="CARD-VALUE-02 production-state value atlas")
    sub = ap.add_subparsers(dest="cmd", required=True)
    g = sub.add_parser("generate")
    g.add_argument("--source", choices=list(SOURCES) + ["both"], default="production")
    g.add_argument("--split", default="generator_development")
    g.add_argument("--limit", type=int, default=100)
    g.add_argument("--max-seeds", type=int, default=4)
    g.add_argument("--unlock-holdout", action="store_true")
    g.add_argument("--dry-run", action="store_true")
    g.set_defaults(func=cmd_generate)
    f = sub.add_parser("prove-fork")
    f.add_argument("--source", default="production")
    f.add_argument("--seed", type=int, default=13000)
    f.add_argument("--day", type=int, default=3)
    f.add_argument("--steps", type=int, default=8)
    f.set_defaults(func=cmd_prove_fork)
    d = sub.add_parser("prove-distinct")
    d.add_argument("--source", default="production")
    d.add_argument("--seed", type=int, default=13000)
    d.add_argument("--day", type=int, default=3)
    d.set_defaults(func=cmd_prove_distinct)
    lab = sub.add_parser("label")
    lab.add_argument("--split", default="generator_development")
    lab.add_argument("--limit", type=int, default=0)
    lab.add_argument("--unlock-holdout", action="store_true")
    lab.set_defaults(func=cmd_label)
    s = sub.add_parser("score")
    s.add_argument("--split", default="generator_development")
    s.add_argument("--unlock-holdout", action="store_true")
    s.add_argument("--seed-lo", type=int, default=None)
    s.add_argument("--seed-hi", type=int, default=None)
    s.set_defaults(func=cmd_score)
    return ap


def main(argv=None):
    args = build_parser().parse_args(argv)
    os.makedirs(RESULTS, exist_ok=True)
    return int(args.func(args) or 0)


if __name__ == "__main__":
    sys.exit(main())
