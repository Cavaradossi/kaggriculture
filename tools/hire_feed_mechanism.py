#!/usr/bin/env python3
"""Public-L hire-hole audit plus episode 107615409 farmer-feed splice.

Oracle is cows present at step 48, not cash W/L. Offline only.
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

from tools.obs_codec import encode_observation  # noqa: E402
from tools.replay_agent import action_for_step  # noqa: E402
from tools.replay_io import load_episode  # noqa: E402

PREREG_PATH = (
    ROOT / "src" / "agent" / "experiments" / "prereg"
    / "own_0909_hire_feed_takeover.json"
)
DEFAULT_OUT = ROOT / "src" / "agent" / "experiments" / "results" / "own_0909_hire_feed"
EPISODE_DIR = ROOT / "replay" / "submissions" / "56146840" / "episodes"
DISCOVERY_ID = 107615409
SNAPSHOT_PATH = ROOT / "tests" / "fixtures" / "hire_feed" / "episode_107615409_step33.json"
CANDIDATE_PATH = (
    ROOT / "tests" / "fixtures" / "opponents" / "own-hire-feed-0909" / "main.py"
)
OUR_TEAM = "Hoo Woo"
SPLICE_THROUGH_STEP = 32
ORACLE_STEP = 48
DAY1_HIRE_STEPS = range(24, 48)
PEPPER_NOTE_ID = 107571638


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def write_json(path, document):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(document, indent=2, ensure_ascii=False) + "\n",
                    encoding="utf-8")


def load_wrapper(path):
    path = Path(path)
    namespace = {"__file__": str(path.resolve()), "__name__": "hire_feed_wrapper"}
    exec(compile(path.read_text(encoding="utf-8"), str(path), "exec"), namespace)
    return namespace


def team_names(replay):
    info = replay.get("info") or {}
    names = info.get("TeamNames")
    if isinstance(names, list) and len(names) >= 2:
        return [str(names[0]), str(names[1])]
    return ["", ""]


def our_seat_of(replay):
    names = team_names(replay)
    if OUR_TEAM in names:
        return names.index(OUR_TEAM)
    return 0


def rewards_of(replay):
    rewards = replay.get("rewards") or [0.0, 0.0]
    return [float(rewards[0] or 0.0), float(rewards[1] or 0.0)]


def is_loss(replay):
    seat = our_seat_of(replay)
    rewards = rewards_of(replay)
    return rewards[seat] < rewards[1 - seat]


def farm_at(obs, seat):
    farms = (obs or {}).get("farms") or []
    if not isinstance(farms, list) or not 0 <= seat < len(farms):
        return {}
    farm = farms[seat]
    return farm if isinstance(farm, dict) else {}


def cow_tiles(farm):
    rows = []
    for y, row in enumerate(farm.get("tiles") or []):
        for x, tile in enumerate(row or []):
            if isinstance(tile, dict) and tile.get("animal") == "COW":
                rows.append({
                    "xy": [int(x), int(y)],
                    "consecutive_unfed": tile.get("consecutive_unfed"),
                    "fed_today": tile.get("fed_today"),
                })
    return rows


def wheat_qty(container):
    if not isinstance(container, dict):
        return 0
    try:
        return max(0, int(container.get("WHEAT") or 0))
    except (TypeError, ValueError):
        return 0


def observation_at(steps, seat, step):
    if not 0 <= int(step) < len(steps):
        return {}
    row = steps[int(step)]
    if not isinstance(row, list) or not 0 <= seat < len(row):
        return {}
    item = row[seat]
    obs = item.get("observation") if isinstance(item, dict) else None
    return obs if isinstance(obs, dict) else {}


def audit_loaded_loss(path, replay):
    if not is_loss(replay):
        return None
    return audit_episode_replay(path, replay)


def audit_episode_replay(path, replay):
    steps = replay.get("steps") or []
    seat = our_seat_of(replay)
    names = team_names(replay)
    day1_hire_cash0 = False
    unfed_cows_day1 = False
    idle_with_wheat = False
    hire_steps = []
    idle_steps = []
    for step in DAY1_HIRE_STEPS:
        obs = observation_at(steps, seat, step)
        farm = farm_at(obs, seat)
        money = farm.get("money")
        action = action_for_step(steps, seat, step)
        market = action.get("market") if isinstance(action, dict) else []
        hire_n = sum(1 for order in (market or [])
                     if isinstance(order, list) and order and order[0] == "HIRE")
        cows = cow_tiles(farm)
        unfed = [cow for cow in cows
                 if int(cow.get("consecutive_unfed") or 0) >= 1
                 and not cow.get("fed_today")]
        if hire_n and (money == 0 or money == 0.0):
            day1_hire_cash0 = True
            hire_steps.append(int(step))
        if unfed:
            unfed_cows_day1 = True
        farmer = action.get("farmer") if isinstance(action, dict) else None
        op = farmer[0] if isinstance(farmer, list) and farmer else None
        private = obs.get("private") or {}
        shed_wheat = wheat_qty(private.get("shed") if isinstance(private, dict) else {})
        if (op == "PASS" and unfed and shed_wheat > 0
                and len(farm.get("hands") or []) == 0):
            idle_with_wheat = True
            idle_steps.append(int(step))
    trigger = day1_hire_cash0 and unfed_cows_day1 and idle_with_wheat
    return {
        "episode_id": int((replay.get("info") or {}).get("EpisodeId")),
        "path": str(path),
        "our_seat": seat,
        "teams": names,
        "opponent": names[1 - seat] if len(names) == 2 else None,
        "rewards": rewards_of(replay),
        "seed": (replay.get("info") or {}).get("seed"),
        "day1_hire_at_cash_0": day1_hire_cash0,
        "unfed_cows_day1": unfed_cows_day1,
        "farmer_idle_with_shed_wheat": idle_with_wheat,
        "hire_fail_unfed_cow_idle": trigger,
        "hire_obs_steps": hire_steps,
        "idle_obs_steps": idle_steps[:8],
    }


def audit_episode(path):
    return audit_episode_replay(path, load_episode(path))


def scan_public_losses(episode_dir=EPISODE_DIR):
    rows = []
    if not Path(episode_dir).is_dir():
        return rows
    for path in sorted(Path(episode_dir).glob("episode-*-replay.json")):
        try:
            replay = load_episode(path)
        except Exception:
            continue
        row = audit_loaded_loss(path, replay)
        if row is not None:
            rows.append(row)
            print("audited L %s opp=%s trigger=%s" % (
                row["episode_id"], row.get("opponent"),
                row.get("hire_fail_unfed_cow_idle")), flush=True)
    return rows


def freeze_snapshot(replay, dest=SNAPSHOT_PATH):
    steps = replay.get("steps") or []
    obs = copy.deepcopy(observation_at(steps, 0, 33))
    farm = farm_at(obs, 0)
    cows = [[cow["xy"][0], cow["xy"][1]] for cow in cow_tiles(farm)]
    document = {
        "episode_id": DISCOVERY_ID,
        "seed": (replay.get("info") or {}).get("seed"),
        "our_seat": 0,
        "catalog_snapshot": (
            "replay_catalog/submissions/56146840.json "
            "submission_snapshot.captured_at 2026-09-11T03:18:46Z"
        ),
        "coord_convention": "farm.farmer is [x,y]; tiles[y][x]",
        "cows_xy": cows,
        "expected_farmer_sequence": [
            ["PICKUP", "WHEAT"],
            ["FEED"],
            ["PICKUP", "WHEAT"],
            ["NORTH"],
            ["FEED"],
        ],
        "observation": obs,
    }
    write_json(dest, document)
    return document


def cows_at_step(env, seat, step_wanted=ORACLE_STEP):
    if not env.state:
        return []
    obs = encode_observation(env.state[seat].observation)
    if int(obs.get("step") or -1) != int(step_wanted):
        obs = encode_observation(env.state[0].observation)
    farm = farm_at(obs, seat)
    return cow_tiles(farm)


def attach_clock(obs, clock, player):
    obs = encode_observation(obs)
    obs["step"] = int(clock.get("step") or 0)
    if clock.get("day") is not None:
        obs["day"] = clock.get("day")
    if clock.get("hour") is not None:
        obs["hour"] = clock.get("hour")
    obs["player"] = int(player)
    return obs


def run_splice(replay, candidate_ns):
    from kaggle_environments import make

    seed = int((replay.get("info") or {}).get("seed"))
    our_seat = our_seat_of(replay)
    opp_seat = 1 - our_seat
    steps = replay.get("steps") or []
    captured = {}
    step33 = {}

    env = make("kaggriculture", configuration={"seed": seed})
    env.reset()
    farmer_cmds = []
    while not env.done:
        raw = [state.observation for state in env.state]
        clock = encode_observation(raw[0])
        step = int(clock.get("step") or 0)
        obs_by_seat = [attach_clock(raw[seat], clock, seat) for seat in (0, 1)]
        if step == 33:
            farm = farm_at(obs_by_seat[our_seat], our_seat)
            step33 = {
                "money": farm.get("money"),
                "hands": len(farm.get("hands") or []),
                "farmer": farm.get("farmer"),
                "cows": cow_tiles(farm),
            }
        if step == ORACLE_STEP:
            captured["ours"] = copy.deepcopy(obs_by_seat[our_seat])
        actions = []
        for seat in (0, 1):
            obs = obs_by_seat[seat]
            replay_seat = our_seat if seat == our_seat else opp_seat
            if seat == our_seat and step > SPLICE_THROUGH_STEP:
                actions.append(candidate_ns["agent"](obs, env.configuration))
            else:
                actions.append(action_for_step(steps, replay_seat, step))
        if step >= 33 and step <= 40:
            farmer_cmds.append({
                "step": step,
                "farmer": copy.deepcopy(actions[our_seat].get("farmer")),
            })
        env.step(actions)
        if step >= ORACLE_STEP and captured.get("ours"):
            break
    ours_obs = captured.get("ours") or attach_clock(
        env.state[our_seat].observation,
        encode_observation(env.state[0].observation),
        our_seat,
    )
    cows = cow_tiles(farm_at(ours_obs, our_seat))
    hole_ok = (
        step33.get("hands") == 0
        and len([
            cow for cow in (step33.get("cows") or [])
            if int(cow.get("consecutive_unfed") or 0) >= 1
            and not cow.get("fed_today")
        ]) >= 2
    )
    passed = bool(hole_ok and len(cows) >= 2)
    return {
        "seed": seed,
        "our_seat": our_seat,
        "splice_from_step": SPLICE_THROUGH_STEP + 1,
        "oracle_step": ORACLE_STEP,
        "step33_reconstruction": step33,
        "hire_hole_reproduced": hole_ok,
        "cows_at_48": cows,
        "cow_count_at_48": len(cows),
        "passed": passed,
        "farmer_cmds_33_40": farmer_cmds,
        "final_status": [getattr(state, "status", None) for state in env.state],
        "stopped_early": not env.done,
        "seat1_step_injected_from_seat0": True,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default=str(DEFAULT_OUT))
    parser.add_argument("--skip-audit", action="store_true")
    args = parser.parse_args()
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    discovery_path = EPISODE_DIR / ("episode-%d-replay.json" % DISCOVERY_ID)
    if not discovery_path.is_file():
        write_json(out_dir / "mechanism.json", {
            "status": "DECIDED_REJECT",
            "reason": "missing discovery replay %s" % discovery_path,
            "passed": False,
            "recorded_at": utc_now(),
        })
        raise SystemExit("missing discovery replay")

    replay = load_episode(discovery_path)
    snapshot = freeze_snapshot(replay)
    wrapper = load_wrapper(CANDIDATE_PATH)

    snapshot_obs = snapshot["observation"]
    base_action = wrapper["_base_agent"](snapshot_obs, None)
    snapshot_action = wrapper["agent"](snapshot_obs, None)
    trigger = wrapper["trigger_hire_feed"](snapshot_obs, base_action)

    splice = run_splice(replay, wrapper)

    audit_rows = []
    if not args.skip_audit:
        audit_rows = scan_public_losses()
    trigger_cases = [row for row in audit_rows if row.get("hire_fail_unfed_cow_idle")]
    pepper = [row for row in audit_rows if row.get("episode_id") == PEPPER_NOTE_ID]

    passed = bool(splice.get("passed"))
    document = {
        "card": "CARD-0909-HIRE-FEED-TAKEOVER",
        "recorded_at": utc_now(),
        "discovery_episode": DISCOVERY_ID,
        "replay_path": str(discovery_path).replace("\\", "/"),
        "snapshot_path": str(SNAPSHOT_PATH).replace("\\", "/"),
        "coord_convention": snapshot["coord_convention"],
        "cows_xy": snapshot["cows_xy"],
        "snapshot_trigger": bool(trigger),
        "snapshot_farmer": snapshot_action.get("farmer") if isinstance(snapshot_action, dict) else None,
        "expected_first_cmd": ["PICKUP", "WHEAT"],
        "mechanism": splice,
        "passed": passed,
        "status": "PASS" if passed else "DECIDED_REJECT",
        "public_audit": {
            "n_public_L": len(audit_rows),
            "hire_fail_unfed_cow_idle": len(trigger_cases),
            "trigger_episodes": [
                {
                    "episode_id": row["episode_id"],
                    "opponent": row.get("opponent"),
                    "rewards": row.get("rewards"),
                }
                for row in trigger_cases
            ],
            "benjamin_h_pepper": pepper[0] if pepper else None,
            "note": (
                "Benjamin H Pepper is recorded as an animal-peak gap, "
                "not this unique cash-0 hire-fail change."
            ),
        },
        "oracle": "both cows present at step 48; cash W/L is not the oracle",
    }
    write_json(out_dir / "mechanism.json", document)
    print(json.dumps({
        "passed": passed,
        "cows_at_48": splice.get("cow_count_at_48"),
        "snapshot_farmer": document["snapshot_farmer"],
        "n_public_L": len(audit_rows),
        "trigger_cases": len(trigger_cases),
    }, ensure_ascii=True))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
