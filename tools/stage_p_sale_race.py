"""Stage P same-turn sale-race mechanism reproduction.

This tool builds a research-only V43 derivative that implements a small,
state-function sale-race guard. It does not modify production files and writes
generated candidates only under gitignored research storage.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from kaggle_environments import make  # noqa: E402

SOURCE_V43 = ROOT / (
    ".research/open_source/extracted_agents/"
    "ahmedberatozer__kaggriculture-v43-recovering-lost-harvests/"
    "capture-o62mymwp/main.py"
)
EXPECTED_V43_SHA256 = "919fc1d61050cd96f799979e49177ae3ac7bce98ec9835724238bea73f4a08ed"

SALE_RACE_WRAPPER = r'''

# Stage P sale-race mechanism reproduction.
_SALE_RACE_PARENT = agent
_SALE_RACE_CLONE_HORIZON = 8
_SALE_RACE_ESCALATED_HORIZON = 24
_SALE_RACE_ITEMS = ("CARROT", "TOMATO", "STRAWBERRY", "MELON", "EGG", "MILK", "WOOL")
_SALE_RACE_SHOP_ITEMS = {
    "BAKERY": ("EGG", "WHEAT"),
    "PIZZA_SHOP": ("MILK", "TOMATO", "WHEAT"),
    "BRUNCH_SPOT": ("EGG", "WHEAT", "STRAWBERRY"),
    "YARN_STORE": ("WOOL",),
    "ICE_CREAM_SHOP": ("STRAWBERRY", "MILK", "WHEAT"),
    "PET_CAFE": ("CARROT",),
    "SMOOTHIE_SHOP": ("STRAWBERRY", "MILK"),
    "FARMERS_MARKET": ("WHEAT", "CARROT", "TOMATO", "STRAWBERRY"),
}
_SALE_RACE_STATE = {}
_SALE_RACE_REPORT = {
    "sale_race_clone_turns": 0,
    "sale_race_horizon_turns": 0,
    "sale_race_lost_turns": 0,
    "sale_race_escalations": 0,
    "sale_race_errors": 0,
}
_SALE_RACE_ORIGINAL_RESERVE = _r36_reserve


def _sale_race_positions_match(farms, player):
    own = farms[player]
    rival = farms[1 - player]
    return bool(own["hands"]) and own["hands"] == rival["hands"] and own["farmer"] == rival["farmer"]


def _sale_race_clone_like(observation, state):
    player = int(observation["player"])
    if observation["farms"][player]["hands"]:
        state["position_history"].append(_sale_race_positions_match(observation["farms"], player))
        if len(state["position_history"]) > 6:
            state["position_history"].pop(0)
    return (
        len(state["position_history"]) >= 4
        and sum(state["position_history"]) >= 4
        and _r37_similarity(observation) >= 0.95
    )


def _sale_race_town_consumption(step, shops):
    consumed = {}
    if step % 4 == 0:
        for shop in shops:
            items = _SALE_RACE_SHOP_ITEMS.get(shop, ())
            for item in items:
                consumed[item] = consumed.get(item, 0) + (2 if len(items) == 1 else 1)
    if step % 24 == 0:
        for item in _SALE_RACE_ITEMS:
            consumed[item] = consumed.get(item, 0) + 1
    return consumed


def _sale_race_was_lost(observation, state):
    previous = state.get("previous")
    previous_action = state.get("previous_action")
    if previous is None or previous_action is None:
        return False
    step = int(observation["step"])
    if step != previous["step"] + 1 or step % 24 == 0:
        return False

    shed = observation["private"]["shed"]
    current_market_inventory = observation["market"]["inventory"]
    previous_inventory = previous["market_inventory"]
    prices = previous["prices"]
    town_consumed = _sale_race_town_consumption(step - 1, previous["shops"])
    own_sold_items = {
        order[1]
        for order in previous_action.get("market", [])
        if len(order) >= 3 and order[0] == "SELL" and order[1] in _SALE_RACE_ITEMS
    }
    for item in _SALE_RACE_ITEMS:
        held_now = int(shed.get(item, 0))
        held_before = int(previous["view"].shed.get(item, 0))
        if held_now <= held_before or item in own_sold_items or prices.get(item, 0) <= 1:
            continue
        rival_sale_units = (
            int(current_market_inventory[item])
            - int(previous_inventory[item])
            + town_consumed.get(item, 0)
        )
        if rival_sale_units > 0:
            return True
    return False


def _sale_race_snapshot(observation):
    market = observation["market"]
    return {
        "step": int(observation["step"]),
        "market_inventory": dict(market["inventory"]),
        "prices": dict(market["prices"]),
        "shops": list(observation["town"].get("unlocked_shops", [])),
        "view": FarmView(observation),
    }


def _r36_reserve(observation, action):
    player = int(observation["player"])
    horizon = _SALE_RACE_STATE.get(player, {}).get("horizon", 0)
    if horizon > _R37_HORIZONS.get(player, 2):
        saved = _R37_HORIZONS.get(player)
        _R37_HORIZONS[player] = horizon
        try:
            return _SALE_RACE_ORIGINAL_RESERVE(observation, action)
        finally:
            if saved is None:
                _R37_HORIZONS.pop(player, None)
            else:
                _R37_HORIZONS[player] = saved
    return _SALE_RACE_ORIGINAL_RESERVE(observation, action)


def agent(observation, configuration=None):
    state = None
    try:
        player = int(observation["player"])
        step = int(observation["step"])
        state = _SALE_RACE_STATE.get(player)
        if state is None or step <= state["step"]:
            state = _SALE_RACE_STATE[player] = {
                "step": -1,
                "position_history": [],
                "horizon": 0,
                "level": _SALE_RACE_CLONE_HORIZON,
                "previous": None,
                "previous_action": None,
            }
        if step == 0:
            _SALE_RACE_REPORT.update(
                sale_race_clone_turns=0,
                sale_race_horizon_turns=0,
                sale_race_lost_turns=0,
                sale_race_escalations=0,
                sale_race_errors=0,
            )
        state["step"] = step
        state["horizon"] = 0
        standard = configuration is None or all(
            configuration.get(key, value) == value
            for key, value in (
                ("boardSize", 10),
                ("turnsPerDay", 24),
                ("shedCapacity", 100),
                ("maxMarketOrdersPerTurn", 10),
            )
        )
        if standard and 216 <= step < 696 and _sale_race_clone_like(observation, state):
            _SALE_RACE_REPORT["sale_race_clone_turns"] += 1
            if state["level"] < _SALE_RACE_ESCALATED_HORIZON and _sale_race_was_lost(observation, state):
                _SALE_RACE_REPORT["sale_race_lost_turns"] += 1
                state["level"] = _SALE_RACE_ESCALATED_HORIZON
                _SALE_RACE_REPORT["sale_race_escalations"] += 1
            state["horizon"] = state["level"]
            _SALE_RACE_REPORT["sale_race_horizon_turns"] += 1
    except Exception:
        _SALE_RACE_REPORT["sale_race_errors"] += 1

    snapshot = None
    try:
        if state is not None and 215 <= int(observation["step"]) < 696:
            snapshot = _sale_race_snapshot(observation)
    except Exception:
        _SALE_RACE_REPORT["sale_race_errors"] += 1

    action = _SALE_RACE_PARENT(observation, configuration)
    try:
        if state is not None:
            state["previous"] = snapshot
            state["previous_action"] = action if snapshot is not None else None
    except Exception:
        _SALE_RACE_REPORT["sale_race_errors"] += 1
    _SALE_RACE_REPORT.update(getattr(_SALE_RACE_PARENT, "telemetry", {}))
    return action


agent.telemetry = _SALE_RACE_REPORT
agent = globals().pop("agent")
'''


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build_stage_p_source(parent_source: str) -> str:
    required = [
        "def _r36_reserve(",
        "def _r37_similarity(",
        "_R37_HORIZONS = {}",
    ]
    missing = [marker for marker in required if marker not in parent_source]
    if not ("class FarmView:" in parent_source or "class FarmView(" in parent_source):
        missing.append("class FarmView")
    if missing:
        raise ValueError("source is missing required sale-race anchors: " + ", ".join(missing))
    if "_SALE_RACE_PARENT" in parent_source:
        raise ValueError("source already contains the Stage P sale-race wrapper")
    return parent_source.rstrip() + SALE_RACE_WRAPPER + "\n"


def build_variants(out_dir: Path) -> dict:
    actual = sha256(SOURCE_V43)
    if actual != EXPECTED_V43_SHA256:
        raise RuntimeError(f"V43 source hash mismatch: expected {EXPECTED_V43_SHA256}, got {actual}")
    out_dir.mkdir(parents=True, exist_ok=True)
    parent_source = SOURCE_V43.read_text(encoding="utf-8")
    outputs = {
        "v43_source_locked": parent_source,
        "stage_p_sale_race": build_stage_p_source(parent_source),
    }
    manifest = {
        "schema_version": 1,
        "kind": "stage_p_sale_race_generated_sources",
        "source": str(SOURCE_V43.relative_to(ROOT)).replace("\\", "/"),
        "source_sha256": actual,
        "variants": {},
    }
    for name, source in outputs.items():
        path = out_dir / f"{name}.py"
        path.write_text(source, encoding="utf-8", newline="\n")
        manifest["variants"][name] = {
            "path": str(path.resolve().relative_to(ROOT)).replace("\\", "/"),
            "sha256": sha256(path),
        }
    (out_dir / "manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    return manifest


def load_agent(path: Path) -> tuple[object, dict]:
    namespace = {"__file__": str(path), "__name__": f"stage_p_agent_{path.stem}"}
    exec(compile(path.read_text(encoding="utf-8"), str(path), "exec"), namespace)
    return namespace["agent"], namespace


def action_changes(first_actions: list, second_actions: list) -> list[int]:
    count = min(len(first_actions), len(second_actions))
    return [index for index in range(count) if first_actions[index] != second_actions[index]]


def run_pair(candidate_path: Path, control_path: Path, opponent_path: Path, seed: int, candidate_first: bool) -> dict:
    def run_arm(arm_path: Path) -> dict:
        arm, _arm_namespace = load_agent(arm_path)
        opponent, _opponent_namespace = load_agent(opponent_path)
        arm_actions = []

        def call_arm(observation, configuration):
            action = arm(observation, configuration)
            arm_actions.append(copy.deepcopy(action))
            return action

        agents = [call_arm, opponent] if candidate_first else [opponent, call_arm]
        env = make("kaggriculture", configuration={"seed": seed})
        env.run(agents)
        own = 0 if candidate_first else 1
        other = 1 - own
        return {
            "actions": arm_actions,
            "reward": float(env.state[own].reward or 0.0),
            "opponent_reward": float(env.state[other].reward or 0.0),
            "status": env.state[own].status,
            "opponent_status": env.state[other].status,
            "telemetry": dict(getattr(arm, "telemetry", {})),
        }

    candidate = run_arm(candidate_path)
    control = run_arm(control_path)
    changed_steps = action_changes(candidate["actions"], control["actions"])
    return {
        "seed": seed,
        "candidate_first": candidate_first,
        "candidate_reward": candidate["reward"],
        "control_reward": control["reward"],
        "opponent_reward_against_candidate": candidate["opponent_reward"],
        "opponent_reward_against_control": control["opponent_reward"],
        "candidate_status": candidate["status"],
        "control_status": control["status"],
        "candidate_telemetry": candidate["telemetry"],
        "control_telemetry": control["telemetry"],
        "changed_steps": changed_steps,
        "late_changed_steps": [step for step in changed_steps if step >= 216],
    }


def run_matrix(candidate_path: Path, control_path: Path, opponent_path: Path, seeds: list[int]) -> dict:
    rows = []
    for seed in seeds:
        for candidate_first in (True, False):
            rows.append(run_pair(candidate_path, control_path, opponent_path, seed, candidate_first))
    candidate_wins = sum(row["candidate_reward"] > row["control_reward"] for row in rows)
    candidate_draws = sum(row["candidate_reward"] == row["control_reward"] for row in rows)
    candidate_losses = sum(row["candidate_reward"] < row["control_reward"] for row in rows)
    return {
        "schema_version": 1,
        "kind": "stage_p_sale_race_matrix",
        "candidate": str(candidate_path),
        "control": str(control_path),
        "opponent": str(opponent_path),
        "seeds": seeds,
        "rows": rows,
        "candidate_wins": candidate_wins,
        "candidate_draws": candidate_draws,
        "candidate_losses": candidate_losses,
        "changed_games": sum(bool(row["changed_steps"]) for row in rows),
        "late_changed_games": sum(bool(row["late_changed_steps"]) for row in rows),
        "sale_race_escalations": sum(
            row["candidate_telemetry"].get("sale_race_escalations", 0) for row in rows
        ),
        "crashes": sum(
            row["candidate_status"] != "DONE" or row["control_status"] != "DONE" for row in rows
        ),
    }


def parse_seeds(text: str) -> list[int]:
    seeds = [int(item) for item in text.split(",") if item]
    if len(set(seeds)) != len(seeds):
        raise ValueError("seeds must be unique")
    return seeds


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    build = sub.add_parser("build", help="write source-locked V43 and Stage P candidate files")
    build.add_argument("--out-dir", type=Path, required=True)

    run = sub.add_parser("run", help="compare Stage P candidate against the source-locked control")
    run.add_argument("--candidate", type=Path, required=True)
    run.add_argument("--control", type=Path, required=True)
    run.add_argument("--opponent", type=Path, required=True)
    run.add_argument("--seeds", required=True)
    run.add_argument("--out-json", type=Path, required=True)

    args = parser.parse_args()
    if args.command == "build":
        out_dir = args.out_dir if args.out_dir.is_absolute() else ROOT / args.out_dir
        print(json.dumps(build_variants(out_dir), indent=2, sort_keys=True))
        return 0

    result = run_matrix(
        args.candidate if args.candidate.is_absolute() else ROOT / args.candidate,
        args.control if args.control.is_absolute() else ROOT / args.control,
        args.opponent if args.opponent.is_absolute() else ROOT / args.opponent,
        parse_seeds(args.seeds),
    )
    out_json = args.out_json if args.out_json.is_absolute() else ROOT / args.out_json
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({
        "changed_games": result["changed_games"],
        "late_changed_games": result["late_changed_games"],
        "sale_race_escalations": result["sale_race_escalations"],
        "candidate_wins": result["candidate_wins"],
        "candidate_draws": result["candidate_draws"],
        "candidate_losses": result["candidate_losses"],
        "crashes": result["crashes"],
    }, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
