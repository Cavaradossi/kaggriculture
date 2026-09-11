#!/usr/bin/env python3
"""0909 own-schedule Stage 0: find flippable losses. Offline only.

Does not copy overlays, does not change production, does not promote.
"""
from __future__ import annotations

import argparse
import copy
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.isolated_file_agent import IsolatedFileAgent  # noqa: E402
from tools.king_shelf_arena import (  # noqa: E402
    file_ok,
    fingerprint_family,
    index_games,
)
from tools.opponent_shelf import load_catalog, resolve_path  # noqa: E402
from tools.own_schedule_leftover import (  # noqa: E402
    empty_last_day_stats,
    last_day_symptom,
    update_last_day_stats,
)
from tools.tape_ood import (  # noqa: E402
    ROUTE_STEP,
    _count_unit_noops,
    _obs_mapping,
    cash_wdl,
    classify_route,
    examiner_class,
)
from tools.winrate_gate import run_game  # noqa: E402

PREREG_PATH = (
    ROOT / "src" / "agent" / "experiments" / "prereg" / "own_0909_schedule.json"
)
SEED_REGISTRY = ROOT / "src" / "agent" / "experiments" / "prereg" / "seed_registry.json"
DEFAULT_OUT = ROOT / "src" / "agent" / "experiments" / "results" / "own_0909_schedule"
CANDIDATE_RELATIVE = "main.py"
STAGE1_CANDIDATE = (
    ROOT / "tests" / "fixtures" / "opponents" / "own-terminal-0909" / "main.py"
)
SEATS = (True, False)
SELF_IDS = ("oss-shop-router-0909",)
KING_SKIP = ("king-buy30", "king-buy30-sell25", "q32-buy32-hold5", "buy16-hold0")
TERMINAL_OVERLAY_IDS = (
    "oss-seven-turn-rescue",
    "oss-tetsutani-market-smart",
)


def load_prereg(path=None):
    return json.loads(Path(path or PREREG_PATH).read_text(encoding="utf-8"))


def seed_range(lo, hi):
    return list(range(int(lo), int(hi) + 1))


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def write_json(path, document):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(document, indent=2, ensure_ascii=False) + "\n",
                    encoding="utf-8")


def load_jsonl(path):
    path = Path(path)
    if not path.is_file():
        return []
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line:
            rows.append(json.loads(line))
    return rows


def append_jsonl(path, row):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(row, ensure_ascii=False) + "\n")
        handle.flush()
        os.fsync(handle.fileno())


def game_key(opponent_id, seed, candidate_first):
    return (opponent_id, int(seed), bool(candidate_first))


def catalog_by_id(catalog=None):
    catalog = catalog or load_catalog()
    return {row["agent_id"]: row for row in catalog.get("agents", [])}


def resolve_named(agent_id, catalog=None):
    row = catalog_by_id(catalog).get(agent_id)
    if not row:
        return None, "missing catalog row", None
    ok, detail, path = file_ok(row, ROOT)
    return row, detail, path


def write_heartbeat(out_dir, **fields):
    payload = {"pid": os.getpid(), "updated_at": utc_now()}
    payload.update(fields)
    write_json(Path(out_dir) / "heartbeat.json", payload)


def mark_screen_consumed(registry_path=SEED_REGISTRY):
    path = Path(registry_path)
    document = json.loads(path.read_text(encoding="utf-8"))
    block = "4604-4611"
    if block not in document.setdefault("do_not_reuse", []):
        document["do_not_reuse"].append(block)
    document.setdefault("consumed_allocations", {})["own_0909_schedule"] = {
        "card": "CARD-0909-OWN-SCHEDULE",
        "screen": {"lo": 4604, "hi": 4611},
        "wilson_reserved_unread": {"lo": 4612, "hi": 4803},
        "idle_shelf_reserved": {"lo": 4816, "hi": 4823},
        "status": "SCREEN_STARTED",
        "note": "Stage 0 screen consumes 4604-4611. Wilson 4612-4803 stay unread until a Stage 1 candidate exists.",
    }
    reserved = document.setdefault("reserved_future_blocks", {})
    reserved["own_0909_schedule"] = {
        "card": "CARD-0909-OWN-SCHEDULE",
        "branch": "exp/win/0909-own-schedule",
        "screen": {"lo": 4604, "hi": 4611},
        "wilson_reserved_unread": {"lo": 4612, "hi": 4803},
        "idle_shelf": {"lo": 4816, "hi": 4823},
        "status": "SCREEN_STARTED",
    }
    status = reserved.get("reservation_status", "")
    note = " 4604-4611 locked by CARD-0909-OWN-SCHEDULE Stage 0. 4612-4803 reserved unread until Stage 1. 4816-4823 idle shelf, not a promotion split."
    if "4604-4611" not in status:
        reserved["reservation_status"] = (status + note).strip()
    path.write_text(json.dumps(document, indent=2, ensure_ascii=False) + "\n",
                    encoding="utf-8")
    return document


def planned_jobs(opponent_ids, seeds, catalog=None):
    catalog = catalog or load_catalog()
    jobs = []
    missing = []
    for agent_id in opponent_ids:
        row, detail, path = resolve_named(agent_id, catalog)
        if path is None or not Path(path).is_file():
            missing.append({"opponent_id": agent_id, "reason": detail})
            continue
        for seed in seeds:
            for candidate_first in SEATS:
                jobs.append({
                    "opponent_id": agent_id,
                    "opponent_path": str(path),
                    "license_status": row.get("license_status"),
                    "kind": row.get("kind"),
                    "seed": int(seed),
                    "candidate_first": bool(candidate_first),
                })
    return jobs, missing


def remaining_shelf_ids(screen_ids, catalog=None):
    catalog = catalog or load_catalog()
    skip = set(screen_ids) | set(SELF_IDS) | set(KING_SKIP)
    playable = []
    skipped = []
    for row in catalog.get("agents", []):
        agent_id = row.get("agent_id")
        if agent_id in skip:
            skipped.append({"agent_id": agent_id, "reason": "skip_screen_or_self"})
            continue
        family = fingerprint_family(row, catalog)
        if family in ("king-fingerprint", "tschinkel-fingerprint"):
            skipped.append({"agent_id": agent_id, "reason": family})
            continue
        ok, detail, path = file_ok(row, ROOT)
        if not ok:
            skipped.append({"agent_id": agent_id, "reason": detail})
            continue
        playable.append(agent_id)
    return playable, skipped


def _raw_observation(state):
    if isinstance(state, dict):
        return state.get("observation")
    return getattr(state, "observation", state)


def _state_obs(state):
    raw = _raw_observation(state)
    mapped = _obs_mapping(raw)
    if not isinstance(mapped, dict):
        mapped = {}
    else:
        mapped = dict(mapped)
    for key in ("player", "day", "hour", "step"):
        if mapped.get(key) is not None:
            continue
        if isinstance(raw, dict) and raw.get(key) is not None:
            mapped[key] = raw[key]
        elif hasattr(raw, key):
            mapped[key] = getattr(raw, key)
    return mapped


def _reward_status(state):
    if isinstance(state, dict):
        return float(state.get("reward") or 0.0), state.get("status")
    return float(getattr(state, "reward", 0.0) or 0.0), getattr(state, "status", None)


def instrumented_game(candidate, opponent, seed, candidate_first):
    from kaggle_environments import make

    env = make("kaggriculture", configuration={"seed": int(seed)})
    agents = [candidate, opponent] if candidate_first else [opponent, candidate]
    own = 0 if candidate_first else 1
    env.reset()
    stats = empty_last_day_stats()
    shops_at_route = None
    route = None
    unit_noops = 0
    while not env.done:
        before_states = list(env.state)
        raw_obs = [_raw_observation(state) for state in before_states]
        before_obs = [_state_obs(state) for state in before_states]
        before_farms = [copy.deepcopy(obs["farms"][seat]) for seat, obs in enumerate(before_obs)]
        actions = []
        for seat, agent in enumerate(agents):
            try:
                actions.append(agent(raw_obs[seat], env.configuration))
            except TypeError:
                actions.append(agent(raw_obs[seat]))
        env.step(actions)
        after_obs = [_state_obs(state) for state in env.state]
        own_action = actions[own] if own < len(actions) else {}
        unit_noops += _count_unit_noops(
            own_action if isinstance(own_action, dict) else {},
            before_farms[own],
            after_obs[0]["farms"][own],
        )
        last_day_noops = _count_unit_noops(
            own_action if isinstance(own_action, dict) else {},
            before_farms[own],
            after_obs[0]["farms"][own],
        )
        update_last_day_stats(
            stats, before_obs[own], after_obs[own],
            own_action if isinstance(own_action, dict) else {},
            last_day_noops,
        )
        shops = list(after_obs[0].get("town", {}).get("unlocked_shops") or [])
        step = int(before_obs[0].get("step") or 0)
        if shops_at_route is None and step >= ROUTE_STEP and len(shops) >= 2:
            shops_at_route = shops
            route = classify_route(shops)
    rewards = [_reward_status(state)[0] for state in env.state]
    statuses = [_reward_status(state)[1] for state in env.state]
    shops_final = list(_state_obs(env.state[0]).get("town", {}).get("unlocked_shops") or [])
    if route is None:
        route = classify_route(shops_at_route or shops_final)
    our_reward = rewards[own]
    opp_reward = rewards[1 - own]
    wdl = cash_wdl(our_reward, opp_reward)
    stats["last_day_symptom"] = last_day_symptom(stats)
    return {
        "our_reward": our_reward,
        "opp_reward": opp_reward,
        "status": statuses[own],
        "opp_status": statuses[1 - own],
        "wdl": wdl,
        "shops_at_route": shops_at_route,
        "shops_final": shops_final,
        "route": route,
        "unit_execution_noops": unit_noops,
        "last_day": stats,
        "last_day_symptom": stats["last_day_symptom"],
    }


def run_fast_jobs(jobs, jsonl_path, candidate_path, out_dir):
    done = index_games(load_jsonl(jsonl_path))
    remaining = [
        job for job in jobs
        if game_key(job["opponent_id"], job["seed"], job["candidate_first"]) not in done
    ]
    print("fast checkpoint done=%d remaining=%d" % (len(done), len(remaining)))
    by_opponent = {}
    for job in remaining:
        by_opponent.setdefault(job["opponent_id"], []).append(job)
    for opponent_id, pair_jobs in by_opponent.items():
        opp_path = pair_jobs[0]["opponent_path"]
        print("fast opponent=%s games=%d" % (opponent_id, len(pair_jobs)))
        with IsolatedFileAgent(str(candidate_path)) as candidate, \
                IsolatedFileAgent(opp_path) as opp:
            for job in pair_jobs:
                write_heartbeat(
                    out_dir, phase="fast", opponent_id=opponent_id,
                    seed=job["seed"], candidate_first=job["candidate_first"])
                reset_failure = None
                for actor in (candidate, opp):
                    try:
                        actor.reset()
                    except BaseException as exc:
                        reset_failure = repr(exc)
                        break
                if reset_failure:
                    our_reward, opp_reward, status = 0.0, 0.0, "CRASH"
                    error = reset_failure
                else:
                    our_reward, opp_reward, status = run_game(
                        opp, job["seed"], job["candidate_first"], candidate)
                    error = None
                wdl = None if status == "CRASH" else cash_wdl(our_reward, opp_reward)
                row = {
                    "kind": "fast",
                    "opponent_id": opponent_id,
                    "examiner_class": examiner_class(opponent_id),
                    "license_status": pair_jobs[0].get("license_status"),
                    "seed": job["seed"],
                    "candidate_first": job["candidate_first"],
                    "our_reward": our_reward,
                    "opp_reward": opp_reward,
                    "status": status,
                    "wdl": wdl,
                }
                if error:
                    row["error"] = error
                append_jsonl(jsonl_path, row)
                print("%s seed=%s seat0=%s 0909=%.1f opp=%.1f %s %s" % (
                    opponent_id, job["seed"], job["candidate_first"],
                    our_reward, opp_reward, wdl, status))
    return load_jsonl(jsonl_path)


def run_instrumented_losses(fast_rows, jobs_by_key, jsonl_path, candidate_path, out_dir):
    done = {
        game_key(row["opponent_id"], row["seed"], row["candidate_first"]): row
        for row in load_jsonl(jsonl_path)
        if row.get("status") == "DONE"
    }
    targets = [
        row for row in fast_rows
        if row.get("wdl") == "L" and row.get("status") == "DONE"
    ]
    print("instrument losses=%d" % len(targets))
    by_opponent = {}
    for row in targets:
        key = game_key(row["opponent_id"], row["seed"], row["candidate_first"])
        if key in done:
            continue
        job = jobs_by_key.get(key)
        if not job:
            continue
        by_opponent.setdefault(job["opponent_id"], []).append(job)
    for opponent_id, pair_jobs in by_opponent.items():
        opp_path = pair_jobs[0]["opponent_path"]
        for job in pair_jobs:
            write_heartbeat(
                out_dir, phase="instrument", opponent_id=opponent_id,
                seed=job["seed"], candidate_first=job["candidate_first"])
            try:
                with IsolatedFileAgent(str(candidate_path), action_timeout=120.0) as candidate, \
                        IsolatedFileAgent(opp_path, action_timeout=120.0) as opp:
                    result = instrumented_game(
                        candidate, opp, job["seed"], job["candidate_first"])
                    error = None
            except BaseException as exc:
                result = {
                    "our_reward": 0.0,
                    "opp_reward": 0.0,
                    "status": "CRASH",
                    "wdl": None,
                    "last_day_symptom": False,
                }
                error = repr(exc)
            row = {
                "kind": "instrumented",
                "opponent_id": opponent_id,
                "examiner_class": examiner_class(opponent_id),
                "license_status": pair_jobs[0].get("license_status"),
                "seed": job["seed"],
                "candidate_first": job["candidate_first"],
            }
            row.update(result)
            if error:
                row["error"] = error
            append_jsonl(jsonl_path, row)
            print("instrument %s seed=%s symptom=%s status=%s" % (
                opponent_id, job["seed"], row.get("last_day_symptom"),
                row.get("status")))
    return [row for row in load_jsonl(jsonl_path) if row.get("status") == "DONE"]


def stage0_decision(fast_rows, instrumented_rows, missing, shelf_note=None):
    if missing:
        return {
            "verdict": "BLOCKED",
            "reason": "named examiner missing or unloadable",
            "missing": missing,
            "continue_terminal": False,
            "continue_midgame": False,
            "run_shelf_remainder": False,
        }
    losses = [row for row in fast_rows if row.get("wdl") == "L"]
    instrument_by_key = {
        game_key(row["opponent_id"], row["seed"], row["candidate_first"]): row
        for row in instrumented_rows
    }
    losses_with_symptom = []
    for row in losses:
        extra = instrument_by_key.get(
            game_key(row["opponent_id"], row["seed"], row["candidate_first"]), {})
        if extra.get("last_day_symptom"):
            losses_with_symptom.append({
                "opponent_id": row["opponent_id"],
                "seed": row["seed"],
                "candidate_first": row["candidate_first"],
                "our_reward": row.get("our_reward"),
                "opp_reward": row.get("opp_reward"),
                "route": extra.get("route"),
                "last_day": extra.get("last_day"),
            })
    n_fast = len(fast_rows)
    n_loss = len(losses)
    overlay_losses = [
        row for row in losses if row.get("opponent_id") in TERMINAL_OVERLAY_IDS
    ]
    if losses_with_symptom or overlay_losses:
        return {
            "verdict": "CONTINUE_TERMINAL",
            "reason": (
                "at least one cash loss has a last-day leftover symptom"
                if losses_with_symptom
                else "cash losses against seven-turn or Market-Smart; last-day leftover not required"
            ),
            "continue_terminal": True,
            "continue_midgame": False,
            "run_shelf_remainder": False,
            "games": n_fast,
            "losses": n_loss,
            "losses_with_last_day_symptom": len(losses_with_symptom),
            "overlay_losses": len(overlay_losses),
            "examples": losses_with_symptom[:8] or [
                {
                    "opponent_id": row["opponent_id"],
                    "seed": row["seed"],
                    "our_reward": row.get("our_reward"),
                    "opp_reward": row.get("opp_reward"),
                }
                for row in overlay_losses[:8]
            ],
        }
    if n_loss:
        return {
            "verdict": "SKIP_TERMINAL_CONTINUE_MIDGAME",
            "reason": "cash losses exist but none show last-day leftover symptoms",
            "continue_terminal": False,
            "continue_midgame": True,
            "run_shelf_remainder": False,
            "games": n_fast,
            "losses": n_loss,
            "losses_with_last_day_symptom": 0,
            "loss_opponents": sorted({row["opponent_id"] for row in losses}),
        }
    return {
        "verdict": "SCREEN_SATURATED",
        "reason": "no cash losses on the named examiners",
        "continue_terminal": False,
        "continue_midgame": False,
        "run_shelf_remainder": True,
        "games": n_fast,
        "losses": 0,
        "shelf_note": shelf_note,
    }


def stage1_decision(stage0_fast, stage1_fast):
    """Flip screen overlay losses, or reject last-day and continue midgame once."""
    crashes = [row for row in stage1_fast if row.get("status") != "DONE"]
    if crashes:
        return {
            "verdict": "BLOCKED",
            "reason": "Stage 1 candidate crashed",
            "continue_stage2": False,
            "continue_midgame": False,
            "flips": 0,
            "crashes": len(crashes),
        }
    control_losses = [
        row for row in stage0_fast
        if row.get("status") == "DONE"
        and row.get("wdl") == "L"
        and row.get("opponent_id") in TERMINAL_OVERLAY_IDS
    ]
    by_key = {
        game_key(row["opponent_id"], row["seed"], row["candidate_first"]): row
        for row in stage1_fast
        if row.get("status") == "DONE"
    }
    flips = []
    still_loss = 0
    extra_cash_still_loss = 0
    for row in control_losses:
        cand = by_key.get(game_key(
            row["opponent_id"], row["seed"], row["candidate_first"]))
        if cand is None:
            continue
        if cand.get("wdl") in ("W", "D"):
            flips.append({
                "opponent_id": row["opponent_id"],
                "seed": row["seed"],
                "candidate_first": row["candidate_first"],
                "control_wdl": "L",
                "candidate_wdl": cand.get("wdl"),
                "control_reward": row.get("our_reward"),
                "candidate_reward": cand.get("our_reward"),
                "opp_reward": cand.get("opp_reward"),
            })
        elif cand.get("wdl") == "L":
            still_loss += 1
            if (cand.get("our_reward") or 0) > (row.get("our_reward") or 0):
                extra_cash_still_loss += 1
    if flips:
        return {
            "verdict": "CONTINUE_STAGE2",
            "reason": "own last-day suffix flipped overlay losses on the Stage 0 screen",
            "continue_stage2": True,
            "continue_midgame": False,
            "flips": len(flips),
            "still_loss": still_loss,
            "extra_cash_still_loss": extra_cash_still_loss,
            "examples": flips[:8],
        }
    return {
        "verdict": "DECIDED_REJECT_TERMINAL",
        "reason": "own last-day suffix flipped no Stage 0 overlay loss; continue midgame once",
        "continue_stage2": False,
        "continue_midgame": True,
        "flips": 0,
        "still_loss": still_loss,
        "extra_cash_still_loss": extra_cash_still_loss,
        "note": "Guru-style extra cash on still-L is not a flip",
    }


def summarize_fast(rows):
    by_opp = {}
    for row in rows:
        bucket = by_opp.setdefault(row["opponent_id"], {"W": 0, "D": 0, "L": 0, "CRASH": 0, "n": 0})
        bucket["n"] += 1
        wdl = row.get("wdl")
        if wdl in ("W", "D", "L"):
            bucket[wdl] += 1
        if row.get("status") != "DONE":
            bucket["CRASH"] += 1
    return by_opp


def cmd_stage0(args):
    prereg = load_prereg()
    catalog = load_catalog()
    screen_ids = list(prereg["stage0"]["examiners"])
    seeds = seed_range(prereg["splits"]["screen"]["lo"], prereg["splits"]["screen"]["hi"])
    out_dir = Path(args.out) if args.out else DEFAULT_OUT
    out_dir.mkdir(parents=True, exist_ok=True)
    candidate_path = ROOT / CANDIDATE_RELATIVE
    jobs, missing = planned_jobs(screen_ids, seeds, catalog)
    write_json(out_dir / "stage0_plan.json", {
        "status": "RUNNING",
        "captured_at": utc_now(),
        "card": prereg["card"],
        "candidate": str(candidate_path),
        "seeds": seeds,
        "examiners": screen_ids,
        "planned_games": len(jobs),
        "missing": missing,
    })
    if not args.skip_seed_consume:
        mark_screen_consumed()
    if missing and not args.allow_missing:
        decision = stage0_decision([], [], missing)
        write_json(out_dir / "stage0_decision.json", decision)
        write_json(out_dir / "stage0.json", {
            "captured_at": utc_now(),
            "decision": decision,
        })
        print(json.dumps(decision, indent=2, ensure_ascii=False))
        return 1
    fast_path = out_dir / "stage0_fast.jsonl"
    inst_path = out_dir / "stage0_instrumented.jsonl"
    fast_rows = run_fast_jobs(jobs, fast_path, candidate_path, out_dir)
    jobs_by_key = {
        game_key(job["opponent_id"], job["seed"], job["candidate_first"]): job
        for job in jobs
    }
    inst_rows = run_instrumented_losses(
        fast_rows, jobs_by_key, inst_path, candidate_path, out_dir)
    decision = stage0_decision(fast_rows, inst_rows, missing)
    if decision.get("run_shelf_remainder") and not args.skip_shelf:
        rest_ids, skipped = remaining_shelf_ids(screen_ids, catalog)
        rest_jobs, rest_missing = planned_jobs(rest_ids, seeds, catalog)
        print("shelf remainder opponents=%d games=%d skipped=%d" % (
            len(rest_ids), len(rest_jobs), len(skipped)))
        shelf_rows = run_fast_jobs(
            rest_jobs, out_dir / "stage0_shelf_fast.jsonl", candidate_path, out_dir)
        rest_keys = {
            game_key(job["opponent_id"], job["seed"], job["candidate_first"]): job
            for job in rest_jobs
        }
        shelf_inst = run_instrumented_losses(
            shelf_rows, rest_keys, out_dir / "stage0_shelf_instrumented.jsonl",
            candidate_path, out_dir)
        combined_fast = fast_rows + shelf_rows
        combined_inst = inst_rows + shelf_inst
        decision = stage0_decision(
            combined_fast, combined_inst, missing + rest_missing,
            shelf_note={"playable": rest_ids, "skipped": skipped})
        if decision["verdict"] == "SCREEN_SATURATED":
            decision = {
                "verdict": "DECIDED_REJECT",
                "reason": "production 0909 had no cash losses on named examiners or remaining loadable shelf rows for 4604-4611",
                "continue_terminal": False,
                "continue_midgame": False,
                "run_shelf_remainder": False,
                "games": len(combined_fast),
                "losses": 0,
                "note": "Idle shelf ranking may still run on 4816-4823; it cannot promote.",
            }
        fast_rows = combined_fast
        inst_rows = combined_inst
    summary = {
        "captured_at": utc_now(),
        "source": "python tools/own_schedule_panel.py stage0",
        "engine_pin": "kaggle-environments==1.32.7",
        "production_unchanged": True,
        "by_opponent": summarize_fast(fast_rows),
        "instrumented_losses": len(inst_rows),
        "decision": decision,
    }
    write_json(out_dir / "stage0.json", summary)
    write_json(out_dir / "stage0_decision.json", decision)
    write_heartbeat(out_dir, phase="stage0_done", verdict=decision["verdict"])
    print(json.dumps({
        "verdict": decision["verdict"],
        "by_opponent": summary["by_opponent"],
        "out": str(out_dir / "stage0_decision.json"),
    }, indent=2, ensure_ascii=False))
    return 0 if decision["verdict"] != "BLOCKED" else 1


def cmd_stage1(args):
    prereg = load_prereg()
    catalog = load_catalog()
    seeds = seed_range(prereg["splits"]["screen"]["lo"],
                       prereg["splits"]["screen"]["hi"])
    out_dir = Path(args.out) if args.out else DEFAULT_OUT
    out_dir.mkdir(parents=True, exist_ok=True)
    candidate_path = Path(args.candidate) if args.candidate else STAGE1_CANDIDATE
    prefix = "stage1_%s" % args.tag if args.tag else "stage1"
    jobs, missing = planned_jobs(list(TERMINAL_OVERLAY_IDS), seeds, catalog)
    write_json(out_dir / ("%s_plan.json" % prefix), {
        "status": "RUNNING",
        "captured_at": utc_now(),
        "card": prereg["card"],
        "candidate": str(candidate_path),
        "generator": "own_terminal_harvest_haul_liquidate",
        "suffix": "greedy HARVEST/haul from 696, projected-shed SELL 712-717",
        "seeds": seeds,
        "examiners": list(TERMINAL_OVERLAY_IDS),
        "planned_games": len(jobs),
        "missing": missing,
        "production_unchanged": True,
        "tag": args.tag or "",
    })
    if missing:
        decision = {
            "verdict": "BLOCKED",
            "reason": "Stage 1 examiner unloadable",
            "missing": missing,
        }
        write_json(out_dir / "stage1_decision.json", decision)
        print(json.dumps(decision, indent=2, ensure_ascii=False))
        return 1
    rows = run_fast_jobs(
        jobs, out_dir / ("%s_fast.jsonl" % prefix), candidate_path, out_dir)
    stage0_fast = load_jsonl(out_dir / "stage0_fast.jsonl")
    decision = stage1_decision(stage0_fast, rows)
    summary = {
        "captured_at": utc_now(),
        "source": "python tools/own_schedule_panel.py stage1",
        "engine_pin": "kaggle-environments==1.32.7",
        "production_unchanged": True,
        "candidate": str(candidate_path),
        "tag": args.tag or "",
        "by_opponent": summarize_fast(rows),
        "decision": decision,
    }
    write_json(out_dir / ("%s.json" % prefix), summary)
    write_json(out_dir / ("%s_decision.json" % prefix), decision)
    if prefix != "stage1":
        write_json(out_dir / "stage1_decision.json", decision)
    write_heartbeat(out_dir, phase="stage1_done", verdict=decision["verdict"],
                    tag=args.tag or "")
    print(json.dumps({
        "verdict": decision["verdict"],
        "by_opponent": summary["by_opponent"],
        "flips": decision.get("flips"),
        "out": str(out_dir / "stage1_decision.json"),
    }, indent=2, ensure_ascii=False))
    return 0 if decision["verdict"] != "BLOCKED" else 1


def cmd_idle_shelf(args):
    prereg = load_prereg()
    catalog = load_catalog()
    seeds = seed_range(prereg["splits"]["idle_shelf"]["lo"],
                       prereg["splits"]["idle_shelf"]["hi"])
    out_dir = Path(args.out) if args.out else DEFAULT_OUT
    screen_ids = list(prereg["stage0"]["examiners"])
    rest_ids, skipped = remaining_shelf_ids([], catalog)
    if args.named_only:
        rest_ids = [item for item in rest_ids if item not in screen_ids]
    jobs, missing = planned_jobs(rest_ids, seeds, catalog)
    write_json(out_dir / "idle_shelf_plan.json", {
        "status": "RUNNING",
        "captured_at": utc_now(),
        "note": "Idle ranking. Absolute W/D/L. Cannot promote.",
        "seeds": seeds,
        "opponents": rest_ids,
        "skipped": skipped,
        "missing": missing,
        "planned_games": len(jobs),
    })
    rows = run_fast_jobs(
        jobs, out_dir / "idle_shelf_fast.jsonl", ROOT / CANDIDATE_RELATIVE, out_dir)
    summary = {
        "captured_at": utc_now(),
        "by_opponent": summarize_fast(rows),
        "skipped": skipped,
        "promotion": False,
    }
    write_json(out_dir / "idle_shelf.json", summary)
    print(json.dumps(summary["by_opponent"], indent=2, ensure_ascii=False))
    return 0


def build_parser():
    parser = argparse.ArgumentParser(
        description="0909 own-schedule panel (Stage 0/1 + idle shelf)")
    sub = parser.add_subparsers(dest="cmd", required=True)
    stage0 = sub.add_parser("stage0")
    stage0.add_argument("--out", default=None)
    stage0.add_argument("--skip-seed-consume", action="store_true")
    stage0.add_argument("--skip-shelf", action="store_true")
    stage0.add_argument("--allow-missing", action="store_true")
    stage0.set_defaults(func=cmd_stage0)
    stage1 = sub.add_parser("stage1")
    stage1.add_argument("--out", default=None)
    stage1.add_argument("--candidate", default=None)
    stage1.add_argument("--tag", default="",
                       help="Result file prefix, e.g. harvest -> stage1_harvest_*.json")
    stage1.set_defaults(func=cmd_stage1)
    idle = sub.add_parser("idle-shelf")
    idle.add_argument("--out", default=None)
    idle.add_argument("--named-only", action="store_true")
    idle.set_defaults(func=cmd_idle_shelf)
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
