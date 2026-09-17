from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.replay_io import iter_commands, load_episode

REQUIRED_EPISODES = [109930087, 109935614, 109935956, 109938194, 109938804]
SNAPSHOT_STEPS = {"day6": 144, "day9": 216}
ACTION_WINDOWS = {"day6_to_day9": (144, 216), "day9_to_day10": (216, 240)}
PRODUCTS = ("WHEAT", "CARROT", "TOMATO", "STRAWBERRY", "MELON", "EGG", "MILK", "WOOL", "FERTILIZER")


def _read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _commands_digest(actions: list[dict]) -> str:
    payload = json.dumps(actions, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _farm(obs: dict, seat: int) -> dict:
    farms = obs.get("farms") or []
    if seat >= len(farms):
        raise ValueError(f"seat {seat} missing farm")
    return farms[seat]


def _private(obs: dict) -> dict:
    return obs.get("private") or {}


def _inventory_totals(private: dict) -> dict:
    totals = Counter()
    for inv in private.get("inventories") or []:
        if isinstance(inv, dict):
            totals.update({k: int(v) for k, v in inv.items() if k in PRODUCTS and int(v)})
    return dict(sorted(totals.items()))


def _tile_counts(farm: dict) -> dict:
    crops = Counter()
    animals = Counter()
    structures = Counter()
    weeds = 0
    for row in farm.get("tiles") or []:
        for tile in row:
            if tile == "LOCKED":
                continue
            if tile is None:
                continue
            if not isinstance(tile, dict):
                continue
            kind = tile.get("kind")
            if kind == "PLANT":
                crops[tile.get("crop", "UNKNOWN")] += 1
            elif "animal" in tile:
                animals[tile.get("animal", "UNKNOWN")] += 1
                structures[kind or "UNKNOWN"] += 1
            elif kind in ("COOP", "PASTURE"):
                structures[kind] += 1
            elif kind == "WEED":
                weeds += 1
    return {
        "crops": dict(sorted(crops.items())),
        "animals": dict(sorted(animals.items())),
        "structures": dict(sorted(structures.items())),
        "weeds": weeds,
    }


def _positions(farm: dict) -> dict:
    return {
        "farmer": farm.get("farmer"),
        "hands": list(farm.get("hands") or []),
    }


def _market_orders(action: dict) -> list:
    if not isinstance(action, dict):
        return []
    return [list(order) for order in action.get("market") or [] if isinstance(order, list)]


def _unit_actions(action: dict) -> list:
    if not isinstance(action, dict):
        return []
    rows = []
    farmer = action.get("farmer")
    if isinstance(farmer, list):
        rows.append(["farmer", *farmer])
    for idx, command in enumerate(action.get("hands") or []):
        if isinstance(command, list):
            rows.append([f"hand{idx}", *command])
    return rows


def _state_vector(replay: dict, seat: int, step: int) -> dict:
    row = replay["steps"][step][seat]
    obs = row.get("observation") or {}
    farm = _farm(obs, seat)
    private = _private(obs)
    tile_counts = _tile_counts(farm)
    return {
        "step": step,
        "day": int(obs.get("day", step // 24) or 0),
        "hour": int(obs.get("hour", step % 24) or 0),
        "money": farm.get("money"),
        "quadrants": len(farm.get("unlocked_quadrants") or ["NW"]),
        "hands": len(farm.get("hands") or []),
        "hires_today": farm.get("hires_today"),
        "positions": _positions(farm),
        "shed": {k: int(v) for k, v in sorted((private.get("shed") or {}).items()) if k in PRODUCTS and int(v)},
        "carried_inventory": _inventory_totals(private),
        "seeds": {k: int(v) for k, v in sorted((private.get("seeds") or {}).items()) if k in PRODUCTS and int(v)},
        "crops": tile_counts["crops"],
        "animals": tile_counts["animals"],
        "structures": tile_counts["structures"],
        "weeds": tile_counts["weeds"],
        "market_order_count": len(_market_orders(row.get("action") or {})),
        "market_orders": _market_orders(row.get("action") or {}),
        "unit_actions": _unit_actions(row.get("action") or {}),
    }


def _action_window(replay: dict, seat: int, start: int, end: int) -> dict:
    actions = []
    verbs = Counter()
    market_verbs = Counter()
    for step in range(start, min(end, len(replay["steps"]))):
        action = replay["steps"][step][seat].get("action") or {}
        compact = {
            "step": step,
            "farmer": action.get("farmer"),
            "hands": action.get("hands") or [],
            "market": action.get("market") or [],
        }
        actions.append(compact)
        for command in iter_commands(action):
            if command:
                verbs[command[0]] += 1
                if command[0] in ("BUY_LAND", "HIRE", "BUY_SEED", "PLANT"):
                    market_verbs[command[0]] += 1
    return {
        "start": start,
        "end": end,
        "digest": _commands_digest(actions),
        "verb_counts": dict(sorted(verbs.items())),
        "expansion_relevant_counts": dict(sorted(market_verbs.items())),
    }


def _load_selection(selection_path: Path) -> tuple[dict, list[dict]]:
    manifest = _read_json(selection_path)
    chosen = []
    for team in manifest.get("leaderboard") or []:
        for episode in team.get("episodes") or []:
            chosen.append({"episode_id": int(episode["episode_id"]), "seat": int(episode["seat"])})
    ids = [row["episode_id"] for row in chosen]
    if ids != REQUIRED_EPISODES:
        raise SystemExit(f"selected episode set mismatch: {ids} != {REQUIRED_EPISODES}")
    return manifest, chosen


def run(selection: Path, raw_root: Path, output: Path) -> dict:
    manifest, chosen = _load_selection(selection)
    records = {int(row["episode_id"]): row for row in manifest["episodes"]}
    episodes = []
    missing_fields = []
    for row in chosen:
        episode_id = row["episode_id"]
        record = records.get(episode_id)
        if record is None:
            raise SystemExit(f"selection episode {episode_id} missing from manifest episodes")
        raw = raw_root / record["raw_path"]
        if not raw.exists():
            raise SystemExit(f"missing raw episode {episode_id}: {raw}")
        replay = load_episode(str(raw))
        seat = row["seat"]
        states = {name: _state_vector(replay, seat, step) for name, step in SNAPSHOT_STEPS.items()}
        windows = {name: _action_window(replay, seat, start, end) for name, (start, end) in ACTION_WINDOWS.items()}
        required_paths = [
            ("day6", "money"), ("day6", "shed"), ("day6", "positions"),
            ("day9", "money"), ("day9", "shed"), ("day9", "positions"),
        ]
        for snapshot, key in required_paths:
            if states[snapshot].get(key) in (None, {}, []):
                missing_fields.append({"episode_id": episode_id, "snapshot": snapshot, "field": key})
        episodes.append({
            "episode_id": episode_id,
            "seat": seat,
            "reward": replay.get("rewards", [None, None])[seat],
            "states": states,
            "action_windows": windows,
            "reconnect_dimensions_present": {
                "funds": all(states[s].get("money") is not None for s in states),
                "inventory": all("shed" in states[s] and "carried_inventory" in states[s] and "seeds" in states[s] for s in states),
                "positions": all(states[s].get("positions") for s in states),
                "workers": all(states[s].get("hands") is not None for s in states),
                "land_crops_animals": all("quadrants" in states[s] and "crops" in states[s] and "animals" in states[s] for s in states),
                "market_orders": all("market_orders" in states[s] for s in states),
                "parent_actions": all(windows[w].get("digest") for w in windows),
            },
        })
    exact_future_boundary = {
        "start_step": 144,
        "candidate_end_step": 216,
        "reconnect_check_step": 216,
        "parent_continuation": "steps 216..719 remain the parent tape/wrapper unless a future card explicitly defines a later reconnect point",
        "required_state_fields": [
            "money", "shed", "carried_inventory", "seeds", "positions", "hands",
            "quadrants", "crops", "animals", "structures", "market_orders",
            "day6_to_day9 parent action digest"
        ],
    }
    accepted = not missing_fields and all(
        all(ep["reconnect_dimensions_present"].values()) for ep in episodes
    )
    result = {
        "card_id": "CARD-EXPANSION-RECONNECT-CONTRACT",
        "selection": str(selection),
        "raw_root": str(raw_root),
        "episodes": episodes,
        "missing_fields": missing_fields,
        "exact_future_boundary": exact_future_boundary,
        "interface_accept": accepted,
        "decision": "DECIDED_ACCEPT_FOUNDATION_CONTRACT_ONLY" if accepted else "DECIDED_REJECT_NO_RECONNECT_INTERFACE",
        "next": "STOP_AND_REPORT_NO_PLAN_READY",
    }
    output.mkdir(parents=True, exist_ok=True)
    (output / "summary.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--selection", type=Path, default=ROOT / "replay_catalog" / "references" / "v46-recent5-phase-selection-2026-09-17T0608Z.json")
    parser.add_argument("--raw-root", type=Path, default=ROOT / "replay" / "submissions" / "56289850" / "episodes")
    parser.add_argument("--output", type=Path, default=ROOT / "src" / "agent" / "experiments" / "results" / "expansion_reconnect_contract")
    args = parser.parse_args()
    result = run(args.selection, args.raw_root, args.output)
    print(json.dumps({
        "episodes": len(result["episodes"]),
        "missing_fields": len(result["missing_fields"]),
        "interface_accept": result["interface_accept"],
        "decision": result["decision"],
        "summary": str(args.output / "summary.json"),
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
