"""Tape-policy OOD strata. Offline only. Does not change production playback.

Three strata, kept separate:

1. Execution desync: a submitted unit action was a silent engine no-op.
2. Actual shop sequence: record ``unlocked_shops``, not the episode seed.
   First-two pairs are a closed 64-set. Unnamed pairs share plan 0 in-support.
3. Examiner pool: builtin/King-family labels are not EVAL-01 OOD.

Family fingerprints in ``oss-families.json`` remain identity matching.
Plan 0 is never classified as unknown and never authorizes PASS-on-unknown.
"""
from __future__ import annotations

import argparse
import ast
import copy
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.agent.constants import SHOPS  # noqa: E402

MOVE_OPS = {"NORTH", "SOUTH", "EAST", "WEST"}
TILE_MUTATING_OPS = {
    "PLANT", "WATER", "FERTILIZE", "HARVEST", "REMOVE_WEED",
    "BUILD_COOP", "BUILD_PASTURE",
}
DEFAULT_PLAN = 0
ROUTE_STEP = 144
BUILTIN_OPPONENTS = {"pass", "random", "starter"}
KING_FAMILY_PREFIXES = ("king", "buy16", "q32")


def load_shop_plans(main_path=None):
    path = Path(main_path or (ROOT / "main.py"))
    tree = ast.parse(path.read_text(encoding="utf-8"))
    for node in tree.body:
        if not isinstance(node, ast.Assign):
            continue
        for target in node.targets:
            if isinstance(target, ast.Name) and target.id == "SHOP_PLANS":
                plans = ast.literal_eval(node.value)
                return {tuple(key): int(value) for key, value in plans.items()}
    raise ValueError("SHOP_PLANS not found in %s" % path)


def first_two_shops(unlocked_shops):
    shops = [str(item) for item in list(unlocked_shops or []) if item]
    if len(shops) < 2:
        return None
    return (shops[0], shops[1])


def classify_route(unlocked_shops, shop_plans=None):
    plans = shop_plans if shop_plans is not None else load_shop_plans()
    pair = first_two_shops(unlocked_shops)
    if pair is None:
        return {
            "pair": None,
            "plan_id": DEFAULT_PLAN,
            "route_kind": "pre_route",
            "in_support": True,
            "shop_key_ood": False,
            "yarn_in_first_two": False,
        }
    unknown = [name for name in pair if name not in SHOPS]
    if unknown:
        return {
            "pair": pair,
            "plan_id": None,
            "route_kind": "shop_key_ood",
            "in_support": False,
            "shop_key_ood": True,
            "yarn_in_first_two": "YARN_STORE" in pair,
            "unknown_shops": unknown,
        }
    named = pair in plans
    plan_id = int(plans[pair]) if named else DEFAULT_PLAN
    return {
        "pair": pair,
        "plan_id": plan_id,
        "route_kind": "named_yarn" if named else "default_plan_0",
        "in_support": True,
        "shop_key_ood": False,
        "yarn_in_first_two": "YARN_STORE" in pair,
    }


def closed_first_two_pairs(shop_plans=None):
    plans = shop_plans if shop_plans is not None else load_shop_plans()
    names = tuple(sorted(SHOPS))
    rows = []
    for first in names:
        for second in names:
            shops = [first, second]
            row = classify_route(shops, plans)
            rows.append(row)
    named = [row for row in rows if row["route_kind"] == "named_yarn"]
    default = [row for row in rows if row["route_kind"] == "default_plan_0"]
    return {
        "n_pairs": len(rows),
        "named_yarn": len(named),
        "default_plan_0": len(default),
        "shop_key_ood": 0,
        "rows": rows,
    }


def classify_unit_outcome(op, before_pos, after_pos, before_tile=None, after_tile=None):
    """Compare one submitted unit op to the farm before/after the engine step."""
    if not op or op == "PASS" or op in ("DROP", "PICKUP", "PLACE"):
        return "not_tile_move_signal"
    if op in MOVE_OPS:
        if list(before_pos) != list(after_pos):
            return "applied"
        return "execution_noop"
    if op in TILE_MUTATING_OPS:
        if before_tile != after_tile:
            return "applied"
        return "execution_noop"
    return "not_tile_move_signal"


def examiner_class(opponent_id):
    name = str(opponent_id or "")
    lowered = name.lower()
    if name in BUILTIN_OPPONENTS or lowered in BUILTIN_OPPONENTS:
        return "builtin_not_eval01"
    if any(lowered.startswith(prefix) or prefix in lowered for prefix in KING_FAMILY_PREFIXES):
        return "king_family_not_sufficient"
    if "tschinkel" in lowered or "shop-router" in lowered or "shop_router" in lowered:
        return "independent_examiner"
    return "named_file_examine_as_independent"


def cash_wdl(candidate_cash, opponent_cash):
    left = float(candidate_cash)
    right = float(opponent_cash)
    if left > right:
        return "W"
    if left < right:
        return "L"
    return "D"


def _obs_mapping(observation):
    if isinstance(observation, dict):
        return observation
    to_dict = getattr(observation, "toDict", None)
    if callable(to_dict):
        return to_dict()
    return dict(observation)


def _load_file_agent(path):
    path = os.path.abspath(path)
    namespace = {"__file__": path, "__name__": "__tape_ood_agent__"}
    with open(path, encoding="utf-8") as source:
        exec(compile(source.read(), path, "exec"), namespace)
    if "agent" not in namespace or not callable(namespace["agent"]):
        raise RuntimeError("no agent() in %s" % path)
    return namespace["agent"]


def _agent_spec(spec):
    if spec in BUILTIN_OPPONENTS:
        return spec
    return _load_file_agent(spec)


def _count_unit_noops(action, before_farm, after_farm):
    if not isinstance(action, dict) or not isinstance(before_farm, dict):
        return 0
    before_units = [before_farm.get("farmer"), *(before_farm.get("hands") or [])]
    after_units = [after_farm.get("farmer"), *(after_farm.get("hands") or [])]
    submitted = [action.get("farmer"), *(action.get("hands") or [])]
    n = 0
    tiles_before = before_farm.get("tiles") or []
    tiles_after = after_farm.get("tiles") or []
    for idx, command in enumerate(submitted):
        if not isinstance(command, (list, tuple)) or not command:
            continue
        op = command[0]
        if idx >= len(before_units) or idx >= len(after_units):
            continue
        bpos = before_units[idx]
        apos = after_units[idx]
        btile = after_tile = None
        if isinstance(bpos, (list, tuple)) and len(bpos) >= 2:
            x, y = int(bpos[0]), int(bpos[1])
            if 0 <= y < len(tiles_before) and 0 <= x < len(tiles_before[y]):
                btile = tiles_before[y][x]
            if 0 <= y < len(tiles_after) and 0 <= x < len(tiles_after[y]):
                after_tile = tiles_after[y][x]
        if classify_unit_outcome(op, bpos, apos, btile, after_tile) == "execution_noop":
            n += 1
    return n


def _state_observation(state):
    if isinstance(state, dict):
        return state.get("observation")
    return getattr(state, "observation", state)


def _act(agent, state, configuration, env):
    observation = _state_observation(state)
    if isinstance(agent, str):
        fn = env.agents[agent]
        try:
            return fn(observation, configuration)
        except TypeError:
            return fn(observation)
    mapped = _obs_mapping(observation)
    try:
        return agent(mapped, configuration)
    except TypeError:
        return agent(mapped)


def probe_episode(candidate, opponent, seed, opponent_id, until_step=None):
    from kaggle_environments import make

    configuration = {"seed": int(seed)}
    if until_step is not None:
        configuration["episodeSteps"] = int(until_step) + 2
    env = make("kaggriculture", configuration=configuration)
    agents = [_agent_spec(candidate), _agent_spec(opponent)]
    env.reset()
    route = None
    shops_at_route = None
    unit_noops = 0
    submitted_turns = 0
    while not env.done:
        states = env.state
        obs0 = _obs_mapping(_state_observation(states[0]))
        step = int(obs0.get("step", 0))
        before = {
            0: copy.deepcopy(obs0["farms"][0]),
            1: copy.deepcopy(obs0["farms"][1]),
        }
        actions = [_act(agent, states[seat], env.configuration, env) for seat, agent in enumerate(agents)]
        env.step(actions)
        after_obs = _obs_mapping(_state_observation(env.state[0]))
        for seat, action in enumerate(actions):
            if not isinstance(action, dict):
                continue
            submitted_turns += 1
            unit_noops += _count_unit_noops(
                action, before[seat], after_obs["farms"][seat],
            )
        shops = list(after_obs.get("town", {}).get("unlocked_shops") or [])
        if shops_at_route is None and step >= ROUTE_STEP and len(shops) >= 2:
            shops_at_route = shops
            route = classify_route(shops)
        if until_step is not None and step >= int(until_step):
            break
    final = _obs_mapping(_state_observation(env.state[0]))
    rewards = []
    status = []
    for state in env.state:
        if isinstance(state, dict):
            rewards.append(float(state.get("reward") or 0.0))
            status.append(state.get("status"))
        else:
            rewards.append(float(state.reward or 0.0))
            status.append(state.status)
    shops_final = list(final.get("town", {}).get("unlocked_shops") or [])
    if route is None:
        route = classify_route(shops_at_route or shops_final)
    full = until_step is None
    return {
        "seed": int(seed),
        "opponent_id": opponent_id,
        "examiner_class": examiner_class(opponent_id),
        "status": status,
        "rewards": rewards,
        "wdl": cash_wdl(rewards[0], rewards[1]) if full else None,
        "shops_at_route": shops_at_route,
        "shops_final": shops_final,
        "route": route,
        "unit_execution_noops": unit_noops,
        "submitted_turns": submitted_turns,
        "truncated": not full,
    }


def summarize(games):
    strata = {}
    for game in games:
        kind = (game.get("route") or {}).get("route_kind") or "pre_route"
        bucket = strata.setdefault(kind, {"n": 0, "W": 0, "D": 0, "L": 0, "unit_execution_noops": 0})
        bucket["n"] += 1
        wdl = game.get("wdl")
        if wdl in ("W", "D", "L"):
            bucket[wdl] += 1
        bucket["unit_execution_noops"] += int(game.get("unit_execution_noops") or 0)
    return strata


def main(argv=None):
    parser = argparse.ArgumentParser(description="Tape OOD strata (offline, no production change)")
    parser.add_argument("--candidate", default=str(ROOT / "main.py"))
    parser.add_argument("--opponent", default="pass")
    parser.add_argument("--opponent-id", default="pass")
    parser.add_argument("--seeds", default="0")
    parser.add_argument("--until-step", type=int, default=None)
    parser.add_argument("--out", default="")
    args = parser.parse_args(argv)

    plans = load_shop_plans(args.candidate if args.candidate.endswith("main.py") else ROOT / "main.py")
    census = closed_first_two_pairs(plans)
    seeds = [int(part) for part in args.seeds.split(",") if part.strip() != ""]
    games = [
        probe_episode(args.candidate, args.opponent, seed, args.opponent_id, until_step=args.until_step)
        for seed in seeds
    ]
    report = {
        "kind": "tape_ood_strata",
        "captured_at": datetime.now(timezone.utc).isoformat(),
        "source": "python tools/tape_ood.py",
        "engine_pin": "kaggle-environments==1.32.7",
        "production_unchanged": True,
        "note": "default_plan_0 is in-support. Family catalog is identity, not OOD. vs-pass is not EVAL-01.",
        "closed_first_two": {
            "n_pairs": census["n_pairs"],
            "named_yarn": census["named_yarn"],
            "default_plan_0": census["default_plan_0"],
        },
        "games": games,
        "strata": summarize(games),
    }
    text = json.dumps(report, indent=2)
    if args.out:
        Path(args.out).write_text(text + "\n", encoding="utf-8")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
