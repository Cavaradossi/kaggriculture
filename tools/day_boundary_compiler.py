#!/usr/bin/env python3
"""Day-boundary plan compiler scored by the official engine.

At selected day starts, remaining-horizon rollouts rank a frozen option set.
Index 0 is always production continuation. Options are production-intent
overrides scored by engine terminals, not TOP10 action clones and not a
P5 heuristic. When sticky remaining-horizon ranks continuation first, score
in order: one-day commit plus continuation tail; two- and three-day commits
plus continuation; then one-day commit plus a sticky nested tail. Nested
tails run only on NESTED_TAIL_DAYS so late continuation locks stay cheap.
"""
from __future__ import annotations

import argparse
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from src.agent.constants import WORKING_CAPITAL  # noqa: E402
from tools.engine_plan_teacher import (  # noqa: E402
    EXPAND_LAND_ENGINE,
    FERT_DUMP_PREF,
    PRODUCT_DUMP_PREF,
    PRODUCTION_CONTINUATION,
    apply_option,
)

SEARCH_DAYS = tuple(range(6, 29))
ONE_DAY_STEPS = 24
NESTED_COMMIT_STEPS = (48, 72)
NESTED_TAIL_DAYS = tuple(range(6, 17))
PASS_ACTION = {"farmer": ["PASS"], "hands": [], "market": []}


def compile_day_options():
    """Frozen discrete set. Production continuation is always index 0."""
    return [
        {
            "name": PRODUCTION_CONTINUATION,
            "always": True,
            "edge_ids": ["production_land_reserve_delay"],
            "description": "Unmodified production; required baseline.",
            "intent": {},
        },
        {
            "name": "wheat_cap_only",
            "always": False,
            "edge_ids": ["wheat_feed_reserve_gap"],
            "description": (
                "Clean WHEAT-only cap override (56) through the "
                "wheat_cap_override layer; no herd/land/melon/strawberry "
                "changes. Isolates the conditional wheat-surplus lever from "
                "the staged-cap2 bundle."
            ),
            "intent": {"wheat_cap_override": 56},
        },
        {
            "name": "dump_only",
            "always": False,
            "edge_ids": ["fertilizer_price_path"],
            "description": "Production continuation plus fertilizer dump; no land inject.",
            "intent": {"fert": FERT_DUMP_PREF},
        },
        {
            "name": "engine_min_land_dump",
            "always": False,
            "edge_ids": ["engine_first_land_price", "fertilizer_price_path"],
            "description": "Engine-min land plus fertilizer dump preference.",
            "intent": {
                "engine_land_reserve": True,
                "patch": EXPAND_LAND_ENGINE,
                "fert": FERT_DUMP_PREF,
                "staged": {
                    "first_land_day": 6,
                    "first_land_min_herd": 0,
                },
            },
        },
        {
            "name": "engine_min_land_dump_d8",
            "always": False,
            "edge_ids": ["land2_day_6_7_feasible", "engine_first_land_price"],
            "description": "Engine-min land, dump, second land day 8, no third land.",
            "intent": {
                "engine_land_reserve": True,
                "patch": EXPAND_LAND_ENGINE,
                "fert": FERT_DUMP_PREF,
                "staged": {
                    "first_land_day": 6,
                    "first_land_min_herd": 0,
                    "second_land_day": 8,
                    "second_land_min_herd": 0,
                    "max_paid_land": 2,
                },
            },
        },
        {
            "name": "engine_min_land_dump_d8_yarn14",
            "always": False,
            "edge_ids": ["engine_first_land_price"],
            "description": "Dump d8 land2 plus yarn_branch_animals=14.",
            "intent": {
                "engine_land_reserve": True,
                "patch": EXPAND_LAND_ENGINE,
                "fert": FERT_DUMP_PREF,
                "staged": {
                    "first_land_day": 6,
                    "first_land_min_herd": 0,
                    "second_land_day": 8,
                    "second_land_min_herd": 0,
                    "max_paid_land": 2,
                    "yarn_branch_animals": 14,
                },
            },
        },
        {
            "name": "product_dump",
            "always": False,
            "edge_ids": ["fertilizer_price_path"],
            "description": (
                "Sell shed WHEAT/MELON/STRAWBERRY/WOOL/MILK; terminal cash, "
                "not a TOP10 sell-day clone."
            ),
            "intent": {"product": PRODUCT_DUMP_PREF},
        },
        {
            "name": "engine_min_land_dump_d8_yarn14_product",
            "always": False,
            "edge_ids": ["engine_first_land_price"],
            "description": "Best d8+yarn14 lineage plus shed product dump.",
            "intent": {
                "engine_land_reserve": True,
                "patch": EXPAND_LAND_ENGINE,
                "fert": FERT_DUMP_PREF,
                "product": PRODUCT_DUMP_PREF,
                "staged": {
                    "first_land_day": 6,
                    "first_land_min_herd": 0,
                    "second_land_day": 8,
                    "second_land_min_herd": 0,
                    "max_paid_land": 2,
                    "yarn_branch_animals": 14,
                },
            },
        },
        {
            "name": "thin_herd_land3_dump",
            "always": False,
            "edge_ids": ["day6_tile_packing", "land2_day_6_7_feasible"],
            "description": (
                "Independent exploration: lower herd caps, earlier land, dump. "
                "Not a TOP10 behavior clone."
            ),
            "intent": {
                "engine_land_reserve": True,
                "patch": EXPAND_LAND_ENGINE,
                "fert": FERT_DUMP_PREF,
                "staged": {
                    "first_land_day": 6,
                    "second_land_day": 9,
                    "third_land_day": 11,
                    "first_land_min_herd": 4,
                    "second_land_min_herd": 8,
                    "third_land_min_herd": 10,
                    "max_paid_land": 3,
                    "third_land_requires_yarn": False,
                    "cow_branch_animals": 10,
                    "yarn_branch_animals": 10,
                    "wheat_full_cap": 60,
                    "melon_early_cap": 20,
                    "strawberry_full_cap": 40,
                },
            },
        },
    ]


def option_names():
    return tuple(item["name"] for item in compile_day_options())


def _intent_by_name(name):
    for item in compile_day_options():
        if item["name"] == name:
            return item.get("intent") or {}
    raise ValueError("unknown day option %s" % name)


def _copy_action(action):
    if not isinstance(action, dict):
        return dict(PASS_ACTION)
    return {
        "farmer": list(action.get("farmer") or ["PASS"]),
        "hands": list(action.get("hands") or []),
        "market": [list(row) if isinstance(row, list) else row
                   for row in (action.get("market") or [])],
    }


def act_with_intent(observation, configuration, intent, player=None):
    from src.agent.contracts import RunMode, get_run_mode
    from src.agent import planner_day as pd
    from src.agent import strategy as st
    from src.agent.policy import agent as production_agent

    intent = intent or {}
    old_reserve = pd.LAND_CASH_RESERVE
    staged = intent.get("staged") or {}
    wheat_ovr = intent.get("wheat_cap_override")
    try:
        if intent.get("engine_land_reserve"):
            pd.LAND_CASH_RESERVE = -int(WORKING_CAPITAL)
        if staged and wheat_ovr is not None:
            with st.temporary_overrides(params_by_layer={"staged_cap2": staged}):
                with st.temporary_overrides(
                    layers={st.L_WHEAT_CAP_OVERRIDE: True},
                    params_by_layer={st.L_WHEAT_CAP_OVERRIDE: {"wheat_cap_override_value": int(wheat_ovr)}},
                ):
                    raw = production_agent(observation, configuration)
        elif staged:
            with st.temporary_overrides(params_by_layer={"staged_cap2": staged}):
                raw = production_agent(observation, configuration)
        elif wheat_ovr is not None:
            with st.temporary_overrides(
                layers={st.L_WHEAT_CAP_OVERRIDE: True},
                params_by_layer={st.L_WHEAT_CAP_OVERRIDE: {"wheat_cap_override_value": int(wheat_ovr)}},
            ):
                raw = production_agent(observation, configuration)
        else:
            raw = production_agent(observation, configuration)
    except Exception:
        if get_run_mode() == RunMode.ONLINE:
            raw = dict(PASS_ACTION)
        else:
            raise
    finally:
        pd.LAND_CASH_RESERVE = old_reserve
    try:
        patch = intent.get("patch")
        if patch:
            raw = apply_option(patch, raw, observation)
        fert = intent.get("fert")
        if fert:
            raw = apply_option(fert, raw, observation)
        product = intent.get("product")
        if product:
            raw = apply_option(product, raw, observation)
        return raw if isinstance(raw, dict) else dict(PASS_ACTION)
    except Exception:
        if get_run_mode() == RunMode.ONLINE:
            return raw if isinstance(raw, dict) else dict(PASS_ACTION)
        raise


def _snapshot_policy():
    from src.agent import planner_day as pd
    from src.agent import policy as pol
    from src.agent import strategy as st

    return {
        "sessions": dict(pol._SESSIONS),
        "cache": st._CACHE,
        "reserve": pd.LAND_CASH_RESERVE,
    }


def _restore_policy(snap):
    from src.agent import planner_day as pd
    from src.agent import policy as pol
    from src.agent import strategy as st

    pol._SESSIONS.clear()
    pol._SESSIONS.update(snap["sessions"])
    st._CACHE = snap["cache"]
    pd.LAND_CASH_RESERVE = snap["reserve"]


def _reset_teacher_state():
    from src.agent.policy import reset_sessions

    reset_sessions()


def _obs_pair(env):
    return env.state[0].observation, env.state[1].observation


def _day_hour(obs):
    try:
        day = int(obs.get("day", 0) or 0)
    except (TypeError, ValueError):
        day = 0
    try:
        hour = int(obs.get("hour", 0) or 0)
    except (TypeError, ValueError):
        hour = 0
    return day, hour


def _replay_prefix(env, prefix):
    for actions in prefix:
        if env.done:
            break
        env.step([_copy_action(actions[0]), _copy_action(actions[1])])


def _pass_factory():
    def agent(_obs, _cfg):
        return dict(PASS_ACTION)

    return agent


def score_sticky_from_prefix(
    seed,
    prefix,
    option_name,
    opponent_factory,
    candidate_first,
    max_steps=None,
    commit_steps=None,
    tail_name=None,
):
    """Official-engine remaining-horizon score.

    Default is a sticky option to terminal. If commit_steps is set, play
    option_name for that many hours then tail_name (default continuation).
    """
    from kaggle_environments import make
    from tools.obs_codec import terminal_rewards

    intent = _intent_by_name(option_name)
    tail = _intent_by_name(tail_name or PRODUCTION_CONTINUATION)
    snap = _snapshot_policy()
    try:
        _reset_teacher_state()
        env = make("kaggriculture", configuration={"seed": int(seed)})
        env.reset()
        _replay_prefix(env, prefix)
        opp = opponent_factory()
        steps = 0
        while not env.done:
            if max_steps is not None and steps >= int(max_steps):
                break
            if commit_steps is not None and steps >= int(commit_steps):
                use = tail
            else:
                use = intent
            obs0, obs1 = _obs_pair(env)
            cfg = env.configuration
            if candidate_first:
                a0 = act_with_intent(obs0, cfg, use, player=0)
                a1 = opp(obs1, cfg)
            else:
                a0 = opp(obs0, cfg)
                a1 = act_with_intent(obs1, cfg, use, player=1)
            env.step([_copy_action(a0), _copy_action(a1)])
            steps += 1
        rewards = terminal_rewards(env)
        seat = 0 if candidate_first else 1
        status = str(env.state[seat].status)
        crash = status not in ("ACTIVE", "DONE", "INACTIVE")
        cand = float(rewards[seat])
        opp_r = float(rewards[1 - seat])
        rec = {
            "option": option_name,
            "candidate_reward": cand,
            "opponent_reward": opp_r,
            "game_margin": cand - opp_r,
            "crash": crash,
            "status_candidate": status,
            "scorer": "official_engine_terminal",
        }
        if commit_steps is not None:
            rec["commit_steps"] = int(commit_steps)
            rec["tail"] = tail_name or PRODUCTION_CONTINUATION
        return rec
    finally:
        _restore_policy(snap)


def _penalize_crash(rec):
    if rec.get("crash"):
        rec["game_margin"] = float("-inf")
    return rec


def choose_option(
    seed,
    prefix,
    opponent_factory,
    candidate_first,
    names=None,
    max_steps=None,
    day=None,
):
    names = tuple(names or option_names())
    if names[0] != PRODUCTION_CONTINUATION:
        raise ValueError("production continuation must remain index 0")
    ranked = []
    for name in names:
        rec = _penalize_crash(score_sticky_from_prefix(
            seed, prefix, name, opponent_factory, candidate_first,
            max_steps=max_steps,
        ))
        ranked.append(rec)
    best = max(ranked, key=lambda row: (row["game_margin"], -names.index(row["option"])))
    one_day = []
    multi_day = []
    nested_tail = []
    pick = best["option"]
    lock_steps = ONE_DAY_STEPS
    if pick != PRODUCTION_CONTINUATION:
        return pick, ranked, one_day, multi_day, nested_tail, lock_steps
    cont_margin = best["game_margin"]

    def _maybe_take(rec, steps):
        nonlocal cont_margin, pick, lock_steps
        if rec["game_margin"] > cont_margin:
            cont_margin = rec["game_margin"]
            pick = rec["option"]
            lock_steps = int(steps)

    for name in names[1:]:
        rec = _penalize_crash(score_sticky_from_prefix(
            seed, prefix, name, opponent_factory, candidate_first,
            max_steps=max_steps,
            commit_steps=ONE_DAY_STEPS,
            tail_name=PRODUCTION_CONTINUATION,
        ))
        one_day.append(rec)
        _maybe_take(rec, ONE_DAY_STEPS)
    if pick != PRODUCTION_CONTINUATION:
        return pick, ranked, one_day, multi_day, nested_tail, lock_steps
    for commit_steps in NESTED_COMMIT_STEPS:
        for name in names[1:]:
            rec = _penalize_crash(score_sticky_from_prefix(
                seed, prefix, name, opponent_factory, candidate_first,
                max_steps=max_steps,
                commit_steps=commit_steps,
                tail_name=PRODUCTION_CONTINUATION,
            ))
            rec["nested_kind"] = "multi_day_then_continuation"
            multi_day.append(rec)
            _maybe_take(rec, commit_steps)
        if pick != PRODUCTION_CONTINUATION:
            return pick, ranked, one_day, multi_day, nested_tail, lock_steps
    if day is not None and int(day) not in NESTED_TAIL_DAYS:
        return pick, ranked, one_day, multi_day, nested_tail, lock_steps
    for name in names[1:]:
        for tail in names[1:]:
            rec = _penalize_crash(score_sticky_from_prefix(
                seed, prefix, name, opponent_factory, candidate_first,
                max_steps=max_steps,
                commit_steps=ONE_DAY_STEPS,
                tail_name=tail,
            ))
            rec["option"] = name
            rec["nested_kind"] = "one_day_then_nested_tail"
            rec["nested_tail"] = tail
            nested_tail.append(rec)
            _maybe_take(rec, ONE_DAY_STEPS)
    return pick, ranked, one_day, multi_day, nested_tail, lock_steps


def play_compiled_episode(
    seed,
    opponent_factory,
    candidate_first=True,
    search_days=SEARCH_DAYS,
    names=None,
    max_steps=None,
    cf_max_steps=None,
    log=None,
):
    """Play one episode; replan at search-day hour 0 with engine CFs."""
    from kaggle_environments import make
    from src.agent.contracts import RunMode, set_run_mode
    from src.agent.policy import reset_sessions
    from tools.obs_codec import terminal_rewards

    names = tuple(names or option_names())
    set_run_mode(RunMode.LOCAL_DEV)
    reset_sessions()
    env = make("kaggriculture", configuration={"seed": int(seed)})
    env.reset()
    opp = opponent_factory()
    prefix = []
    chosen = {}
    search_log = []
    steps = 0
    while not env.done:
        if max_steps is not None and steps >= int(max_steps):
            break
        obs0, obs1 = _obs_pair(env)
        teacher_obs = obs0 if candidate_first else obs1
        day, hour = _day_hour(teacher_obs)
        if hour == 0 and day in search_days and day not in chosen:
            pick, ranked, one_day, multi_day, nested_tail, lock_steps = choose_option(
                seed, prefix, opponent_factory, candidate_first,
                names=names, max_steps=cf_max_steps, day=day,
            )
            lock_days = max(1, int(lock_steps) // ONE_DAY_STEPS)
            for offset in range(lock_days):
                chosen[day + offset] = pick
            if nested_tail and pick != PRODUCTION_CONTINUATION:
                cf_mode = "one_day_then_nested_tail"
            elif multi_day and pick != PRODUCTION_CONTINUATION:
                cf_mode = "multi_day_then_continuation"
            elif one_day and pick != PRODUCTION_CONTINUATION:
                cf_mode = "one_day_then_continuation"
            else:
                cf_mode = "sticky_remaining"
            search_log.append({
                "day": day,
                "chosen": pick,
                "lock_days": lock_days,
                "cf_mode": cf_mode,
                "ranked": [
                    {
                        "option": row["option"],
                        "game_margin": row["game_margin"],
                        "crash": row["crash"],
                    }
                    for row in ranked
                ],
                "one_day_then_continuation": [
                    {
                        "option": row["option"],
                        "game_margin": row["game_margin"],
                        "crash": row["crash"],
                    }
                    for row in one_day
                ],
                "multi_day_then_continuation": [
                    {
                        "option": row["option"],
                        "commit_steps": row.get("commit_steps"),
                        "game_margin": row["game_margin"],
                        "crash": row["crash"],
                    }
                    for row in multi_day
                ],
                "one_day_then_nested_tail": [
                    {
                        "option": row["option"],
                        "tail": row.get("nested_tail") or row.get("tail"),
                        "game_margin": row["game_margin"],
                        "crash": row["crash"],
                    }
                    for row in nested_tail
                ],
            })
            if log:
                log("day %s chose %s mode %s lock %s" % (day, pick, cf_mode, lock_days))
        sticky_day = max([d for d in chosen if d <= day], default=None)
        option = chosen.get(sticky_day, PRODUCTION_CONTINUATION)
        intent = _intent_by_name(option)
        cfg = env.configuration
        if candidate_first:
            a0 = act_with_intent(obs0, cfg, intent, player=0)
            a1 = opp(obs1, cfg)
        else:
            a0 = opp(obs0, cfg)
            a1 = act_with_intent(obs1, cfg, intent, player=1)
        actions = [_copy_action(a0), _copy_action(a1)]
        env.step(actions)
        prefix.append(actions)
        steps += 1
    rewards = terminal_rewards(env)
    seat = 0 if candidate_first else 1
    status = str(env.state[seat].status)
    cand = float(rewards[seat])
    opp_r = float(rewards[1 - seat])
    return {
        "kind": "day_boundary_compiler_episode",
        "seed": int(seed),
        "candidate_first": bool(candidate_first),
        "option_names": list(names),
        "search_days": list(search_days),
        "nested_commit_steps": list(NESTED_COMMIT_STEPS),
        "nested_tail_days": list(NESTED_TAIL_DAYS),
        "chosen_by_day": {str(k): v for k, v in chosen.items()},
        "search_log": search_log,
        "candidate_reward": cand,
        "opponent_reward": opp_r,
        "game_margin": cand - opp_r,
        "win": cand - opp_r > 0,
        "crash": status not in ("ACTIVE", "DONE", "INACTIVE"),
        "status_candidate": status,
        "scorer": "official_engine_terminal",
        "not_live_tetsuya": True,
        "not_behavior_clone": True,
        "p5_terminal_forbidden": True,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--catalog-out")
    ap.add_argument("--score-pass", action="store_true")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--out-json")
    args = ap.parse_args()
    catalog = {
        "kind": "day_boundary_compiler_catalog",
        "production_continuation_index": 0,
        "search_days": list(SEARCH_DAYS),
        "nested_commit_steps": list(NESTED_COMMIT_STEPS),
        "nested_tail_days": list(NESTED_TAIL_DAYS),
        "options": compile_day_options(),
        "not_behavior_clone": True,
        "p5_terminal_forbidden": True,
    }
    if args.catalog_out:
        os.makedirs(os.path.dirname(os.path.abspath(args.catalog_out)), exist_ok=True)
        with open(args.catalog_out, "w", encoding="utf-8") as fh:
            json.dump(catalog, fh, indent=2, ensure_ascii=False)
            fh.write("\n")
        print("catalog", args.catalog_out)
    if args.score_pass:
        rec = play_compiled_episode(
            args.seed, _pass_factory, candidate_first=True,
            log=lambda msg: print(msg, flush=True),
        )
        print(json.dumps({
            k: rec[k] for k in (
                "seed", "candidate_reward", "game_margin", "win", "crash",
                "chosen_by_day",
            )
        }, ensure_ascii=False))
        if args.out_json:
            os.makedirs(os.path.dirname(os.path.abspath(args.out_json)), exist_ok=True)
            with open(args.out_json, "w", encoding="utf-8") as fh:
                json.dump(rec, fh, indent=2, ensure_ascii=False)
                fh.write("\n")
        return 1 if rec.get("crash") else 0
    if not args.catalog_out:
        print(json.dumps(catalog, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
