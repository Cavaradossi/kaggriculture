from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from collections import Counter
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.expansion_reconnect_contract import (
    SNAPSHOT_STEPS,
    _commands_digest,
    _inventory_totals,
    _market_orders,
    _positions,
    _private,
    _state_vector,
    _tile_counts,
    _unit_actions,
)
from tools.replay_io import iter_commands, load_episode

V46_SELECTED = [109930087, 109935614, 109935956, 109938194, 109938804]
TOP_LIVE_MANIFEST = ROOT / "replay_catalog" / "references" / "top-live-refresh-2026-09-17T0600Z.json"
V46_SELECTION_MANIFEST = ROOT / "replay_catalog" / "references" / "v46-recent5-phase-selection-2026-09-17T0608Z.json"

BASE_PRICE = {
    "WHEAT": 25,
    "CARROT": 35,
    "TOMATO": 60,
    "STRAWBERRY": 120,
    "MELON": 250,
    "EGG": 50,
    "MILK": 160,
    "WOOL": 200,
    "FERTILIZER": 100,
}

LAND_COSTS = [150, 200, 200, 200]  # quadrants 2,3,4 unlock price approx (engine pinned)
HIRE_COST = 100
BUILD_COSTS = {"COOP": 120, "PASTURE": 160}
ANIMAL_COSTS = {"CHICKEN": 60, "GOOSE": 80, "SHEEP": 220, "COW": 340}
PRODUCTS = tuple(BASE_PRICE.keys())


def _read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _select_top_live_5(manifest: dict) -> list[dict]:
    """Pick 5 distinct teams' latest episodes from top-live manifest."""
    chosen = []
    seen_teams: set[str] = set()
    for episode in manifest.get("episodes") or []:
        seats = episode.get("seats") or []
        for seat_info in seats:
            team = seat_info.get("team") or ""
            if not team or team in seen_teams:
                continue
            if team == "OnlyFarms":
                continue
            chosen.append({
                "episode_id": int(episode["episode_id"]),
                "seat": int(seat_info["seat"]),
                "team": team,
                "raw_path": episode["raw_path"],
                "submission_id": None,
            })
            seen_teams.add(team)
            if len(chosen) >= 5:
                break
        if len(chosen) >= 5:
            break
    return chosen


def _select_v46_5() -> list[dict]:
    manifest = _read_json(V46_SELECTION_MANIFEST)
    lookup = {int(ep["episode_id"]): ep for ep in manifest.get("episodes") or []}
    rows = []
    for entry in manifest.get("leaderboard") or []:
        for ep in (entry.get("episodes") or []):
            if not isinstance(ep, dict):
                continue
            epi = int(ep.get("episode_id") or 0)
            if epi not in V46_SELECTED:
                continue
            if epi not in lookup:
                continue
            rows.append({
                "episode_id": epi,
                "seat": int(ep["seat"]),
                "team": "OnlyFarms",
                "raw_path": lookup[epi]["raw_path"],
                "submission_id": 56289850,
            })
        break
    return rows


def _audit_catalog(name: str, manifest_path: Path, raw_root: Path) -> tuple[bool, str]:
    """Run the repository replay catalog audit against the resolved raw root."""
    cmd = [
        sys.executable,
        str(ROOT / "tools" / "replay_catalog.py"),
        "audit",
        str(manifest_path),
        "--raw-root",
        str(raw_root),
    ]
    completed = subprocess.run(
        cmd,
        cwd=str(ROOT),
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        check=False,
    )
    report = (completed.stdout or "").strip()
    ok = completed.returncode == 0 and report.startswith("REPLAY CATALOG OK:")
    if not ok:
        return False, f"{name} audit failed rc={completed.returncode}: {report[:450]}"
    return True, report


def _resolve_v46_raw_root(explicit: Path | None = None) -> Path:
    candidates = [
        explicit,
        ROOT / "replay" / "submissions" / "56289850" / "episodes",
        Path(r"D:\project\Kaggriculture") / "replay" / "submissions" / "56289850" / "episodes",
        Path(r"D:\project\kaggriculture") / "replay" / "submissions" / "56289850" / "episodes",
        Path(r"D:\project\Kaggriculture") / "replay" / "reference" / "submissions" / "56289850" / "episodes",
    ]
    for candidate in candidates:
        if candidate and candidate.exists():
            return candidate
    return candidates[1]


def _resolve_top_live_raw_root(explicit: Path | None = None) -> Path:
    candidates = [
        explicit,
        ROOT / "replay" / "top-live-2026-09-17" / "episodes",
        ROOT / "replay" / "reference" / "top-live" / "episodes",
        Path(r"D:\project\Kaggriculture") / "replay" / "top-live-2026-09-17" / "episodes",
        Path(r"D:\project\kaggriculture") / "replay" / "top-live-2026-09-17" / "episodes",
        Path(r"D:\project\Kaggriculture") / "replay" / "reference" / "top-live" / "episodes",
        Path(r"D:\project\kaggriculture") / "replay" / "reference" / "top-live" / "episodes",
    ]
    for candidate in candidates:
        if candidate and candidate.exists():
            return candidate
    return candidates[1]


def _extract_action_window(replay: dict, seat: int, start: int, end: int) -> dict:
    actions = []
    verbs = Counter()
    expansion_verbs = Counter()
    for step in range(start, min(end, len(replay["steps"]))):
        action = replay["steps"][step][seat].get("action") or {}
        compact = {
            "step": step,
            "farmer": action.get("farmer"),
            "hands": action.get("hands") or [],
            "market": action.get("market") or [],
        }
        actions.append(compact)
        for cmd in iter_commands(action):
            if not cmd:
                continue
            verbs[cmd[0]] += 1
            if cmd[0] in ("BUY_LAND", "HIRE", "BUY_SEED", "PLANT", "BUILD", "BUY_ANIMAL", "BUY_PRODUCT", "FERTILIZE", "WATER", "FEED", "CARE", "HARVEST", "SELL"):
                expansion_verbs[cmd[0]] += 1
    return {
        "start": start,
        "end": end,
        "digest": _commands_digest(actions),
        "verb_counts": dict(sorted(verbs.items())),
        "expansion_relevant_counts": dict(sorted(expansion_verbs.items())),
        "actions": actions,
    }


def _extract_v46_starts(v46_rows: list[dict], v46_raw_root: Path) -> tuple[list[dict], list[str]]:
    errors = []
    starts = []
    for row in v46_rows:
        raw = Path(str(v46_raw_root)) / row["raw_path"]
        if not raw.exists():
            raw = raw.with_suffix(raw.suffix + ".gz") if raw.suffix != ".gz" else raw
        if not raw.exists() and row["raw_path"].endswith(".json"):
            alt = Path(str(v46_raw_root)) / (row["raw_path"] + ".gz")
            if alt.exists():
                raw = alt
        if not raw.exists():
            errors.append(f"missing v46 raw {row['episode_id']}: {raw}")
            continue
        replay = load_episode(str(raw))
        seat = row["seat"]
        state144 = _state_vector(replay, seat, 144)
        state216 = _state_vector(replay, seat, 216)
        window = _extract_action_window(replay, seat, 144, 216)
        required = ["money", "shed", "positions", "hands", "quadrants", "crops", "animals", "structures"]
        missing = [k for k in required if state144.get(k) in (None, {}, [])]
        if missing:
            errors.append(f"v46 ep {row['episode_id']} day6 missing_fields={missing}")
        starts.append({
            "episode_id": row["episode_id"],
            "seat": seat,
            "team": row.get("team"),
            "state144": state144,
            "state216_control": state216,
            "control_window": window,
        })
    return starts, errors


def _extract_top_live_windows(top_rows: list[dict], tl_raw_root: Path) -> tuple[list[dict], list[str]]:
    errors = []
    prefixes = []
    for row in top_rows:
        raw = Path(str(tl_raw_root)) / row["raw_path"]
        if not raw.exists() and row["raw_path"].endswith(".json"):
            alt = Path(str(tl_raw_root)) / (row["raw_path"] + ".gz")
            if alt.exists():
                raw = alt
        if not raw.exists():
            errors.append(f"missing top-live raw {row['episode_id']}: {raw}")
            continue
        replay = load_episode(str(raw))
        seat = row["seat"]
        win = _extract_action_window(replay, seat, 144, 216)
        if not win["digest"] or not win["verb_counts"]:
            errors.append(f"top ep {row['episode_id']} digest empty")
        prefixes.append({
            "episode_id": row["episode_id"],
            "seat": seat,
            "team": row.get("team"),
            "window": win,
        })
    return prefixes, errors


def _conservative_action_cost(cmd: list) -> tuple[int, str, dict]:
    """Return cost delta (+ means spent, - means earned), product tag, aux dict. Fail-closed on unknown."""
    verb = cmd[0]
    if verb == "HIRE":
        return HIRE_COST, "HIRE", {}
    if verb == "BUY_LAND":
        # engine expands quadrants 2..4 at 150/200/200 approx; fail-closed use max 200
        return 200, "BUY_LAND", {}
    if verb == "BUILD":
        struct = cmd[1] if len(cmd) > 1 else "UNKNOWN"
        return BUILD_COSTS.get(struct, 999999), "BUILD", {"struct": struct}
    if verb == "BUY_ANIMAL":
        animal = cmd[1] if len(cmd) > 1 else "UNKNOWN"
        return ANIMAL_COSTS.get(animal, 999999), "BUY_ANIMAL", {"animal": animal}
    if verb == "BUY_SEED":
        prod = cmd[1] if len(cmd) > 1 else "UNKNOWN"
        qty = int(cmd[2]) if len(cmd) > 2 else 0
        unit = BASE_PRICE.get(prod)
        if unit is None:
            return 999999, "BUY_SEED", {"prod": prod, "qty": qty}
        # seed cost ~ 1.5x base; fail-closed use 2x
        return qty * unit * 2, "BUY_SEED", {"prod": prod, "qty": qty}
    if verb == "BUY_PRODUCT":
        prod = cmd[1] if len(cmd) > 1 else "UNKNOWN"
        qty = int(cmd[2]) if len(cmd) > 2 else 0
        unit = BASE_PRICE.get(prod)
        if unit is None:
            return 999999, "BUY_PRODUCT", {"prod": prod, "qty": qty}
        return qty * unit * 3, "BUY_PRODUCT", {"prod": prod, "qty": qty}  # fail-closed town-shop buy @ 3x
    if verb in ("SELL",):
        prod = cmd[1] if len(cmd) > 1 else "UNKNOWN"
        qty = int(cmd[2]) if len(cmd) > 2 else 0
        unit = BASE_PRICE.get(prod)
        if unit is None:
            return -1, "SELL_UNKNOWN", {"prod": prod, "qty": qty}  # fail-closed: assume 1 coin to avoid infinite money
        return -qty * unit, "SELL", {"prod": prod, "qty": qty}  # fail-closed: use BASE floor (sell low)
    if verb in ("WATER", "FERTILIZE", "CARE", "FEED", "HARVEST", "COLLECT_FERTILIZER", "PICKUP", "DROP", "PLACE", "DIG", "SOUTH", "NORTH", "EAST", "WEST", "PASS"):
        return 0, verb, {}
    return 999999, f"UNKNOWN_{verb}", {"cmd": cmd}


def _project_state(start_state144: dict, prefix: dict) -> tuple[bool, dict, list[str]]:
    """Apply top-live prefix actions start_state144 (V46 day6) with fail-closed semantics.

    Returns: (ok_flag, projected_state216_or_empty, errors_list)
    """
    errors: list[str] = []
    s = deepcopy(start_state144)
    money = float(s.get("money") or 0.0)
    shed = Counter({k: int(v) for k, v in (s.get("shed") or {}).items() if k in PRODUCTS})
    carried = Counter({k: int(v) for k, v in (s.get("carried_inventory") or {}).items() if k in PRODUCTS})
    seeds = Counter({k: int(v) for k, v in (s.get("seeds") or {}).items() if k in PRODUCTS})
    quadrants = int(s.get("quadrants") or 1)
    hands = int(s.get("hands") or 0)
    crops = Counter({k: int(v) for k, v in (s.get("crops") or {}).items()})
    animals = Counter({k: int(v) for k, v in (s.get("animals") or {}).items()})
    structures = Counter({k: int(v) for k, v in (s.get("structures") or {}).items()})
    weeds = int(s.get("weeds") or 0)

    actions = prefix.get("window", {}).get("actions") or []
    for step_action in actions:
        compact = {
            "farmer": step_action.get("farmer"),
            "hands": step_action.get("hands") or [],
            "market": step_action.get("market") or [],
        }
        for cmd in iter_commands(compact):
            if not cmd:
                continue
            delta, verb, aux = _conservative_action_cost(cmd)
            money -= delta
            if money < 0:
                errors.append(f"negative_money after {verb} aux={aux} => money={money:.1f}")
                return False, {}, errors
            if verb == "SELL":
                prod = aux.get("prod", "")
                qty = int(aux.get("qty") or 0)
                available = shed[prod] + carried[prod]
                if available < qty:
                    errors.append(f"SELL short {prod} qty={qty} available={available}")
                    return False, {}, errors
                # take from shed first then carried (fail-closed assumption)
                from_shed = min(qty, shed[prod])
                shed[prod] -= from_shed
                carried[prod] -= (qty - from_shed)
            elif verb == "BUY_SEED":
                prod = aux.get("prod", "")
                qty = int(aux.get("qty") or 0)
                seeds[prod] += qty
            elif verb == "BUY_PRODUCT":
                prod = aux.get("prod", "")
                qty = int(aux.get("qty") or 0)
                shed[prod] += qty
            elif verb == "BUY_ANIMAL":
                animal = aux.get("animal", "")
                # capacity: COOP=CHICKEN/GOOSE; PASTURE=SHEEP/COW. Approx 2 animals per structure.
                coop_cap = 2 * int(structures.get("COOP") or 0)
                pasture_cap = 2 * int(structures.get("PASTURE") or 0)
                current_birds = int(animals.get("CHICKEN") or 0) + int(animals.get("GOOSE") or 0)
                current_large = int(animals.get("SHEEP") or 0) + int(animals.get("COW") or 0)
                if animal in ("CHICKEN", "GOOSE"):
                    if current_birds + 1 > coop_cap:
                        errors.append(f"BUY_ANIMAL {animal} exceeds COOP cap {coop_cap}")
                        return False, {}, errors
                elif animal in ("SHEEP", "COW"):
                    if current_large + 1 > pasture_cap:
                        errors.append(f"BUY_ANIMAL {animal} exceeds PASTURE cap {pasture_cap}")
                        return False, {}, errors
                else:
                    errors.append(f"BUY_ANIMAL unknown {animal}")
                    return False, {}, errors
                animals[animal] += 1
            elif verb == "BUILD":
                struct = aux.get("struct", "")
                if struct not in BUILD_COSTS:
                    errors.append(f"BUILD unknown {struct}")
                    return False, {}, errors
                structures[struct] += 1
            elif verb == "BUY_LAND":
                if quadrants + 1 > 4:
                    errors.append("BUY_LAND quadrants > 4")
                    return False, {}, errors
                quadrants += 1
            elif verb == "HIRE":
                if hands + 1 > 32:
                    errors.append("HIRE hands > 32")
                    return False, {}, errors
                hands += 1
            elif verb == "PLANT":
                prod = cmd[1] if len(cmd) > 1 else None
                if prod is None or prod not in BASE_PRICE:
                    errors.append(f"PLANT unknown prod {cmd}")
                    return False, {}, errors
                seed_req = 1
                if seeds[prod] < seed_req:
                    errors.append(f"PLANT short seeds {prod} have={seeds[prod]}")
                    return False, {}, errors
                seeds[prod] -= seed_req
                crops[prod] = crops.get(prod, 0) + 1
                if quadrants < 2 and sum(crops.values()) > 16:
                    errors.append("PLANT 1st quadrant overfull")
                    return False, {}, errors
            elif verb == "FERTILIZE":
                shed["FERTILIZER"] = max(0, shed["FERTILIZER"] - 1)
            elif verb == "WATER":
                pass
            elif verb == "HARVEST":
                prod = cmd[1] if len(cmd) > 1 else None
                if prod and prod in BASE_PRICE:
                    shed[prod] = shed.get(prod, 0) + 1
                    crops[prod] = max(0, crops.get(prod, 0) - 1)
            elif verb == "COLLECT_FERTILIZER":
                shed["FERTILIZER"] += 1
            elif verb in ("FEED", "CARE"):
                # FEED consumes some feedstock; we don't model but don't forbid
                pass
            elif verb == "DIG":
                weeds = max(0, weeds - 1)
                # assume tilling adds 1 tile capacity per DIG on average
                pass

    # end-of-window: construct projected 216 state compatible with _state_vector schema
    # use prefix's last step action to populate unit_actions/market_orders at step 216
    market_end = []
    unit_actions_end = []
    if prefix.get("window", {}).get("actions"):
        last = prefix["window"]["actions"][-1]
        market_end = _market_orders(last)
        unit_actions_end = _unit_actions(last)

    projected = {
        "step": 216,
        "day": 9,
        "hour": 0,
        "money": float(money),
        "quadrants": int(quadrants),
        "hands": int(hands),
        "hires_today": 0,
        "positions": s.get("positions") or {},  # fail-closed: reuse start positions
        "shed": {k: int(v) for k, v in sorted(shed.items()) if v},
        "carried_inventory": {k: int(v) for k, v in sorted(carried.items()) if v},
        "seeds": {k: int(v) for k, v in sorted(seeds.items()) if v},
        "crops": {k: int(v) for k, v in sorted(crops.items()) if v},
        "animals": {k: int(v) for k, v in sorted(animals.items()) if v},
        "structures": {k: int(v) for k, v in sorted(structures.items()) if v},
        "weeds": int(weeds),
        "market_order_count": len(market_end),
        "market_orders": market_end,
        "unit_actions": unit_actions_end,
    }

    required_fields = [
        "money", "shed", "carried_inventory", "seeds", "positions", "hands",
        "quadrants", "crops", "animals", "structures", "market_orders",
    ]
    missing = [k for k in required_fields if projected.get(k) in (None, {}, []) and k not in ("carried_inventory", "seeds")]
    if missing:
        errors.append(f"projected missing_fields={missing}")
        return False, {}, errors
    # non-negative sanity
    for k in ("money", "quadrants", "hands", "weeds"):
        if projected.get(k) is not None and projected[k] < 0:
            errors.append(f"projected negative {k}={projected[k]}")
            return False, {}, errors

    parent_ok = True
    if not errors and projected["money"] < 200:
        errors.append("projected end money < 200 reserve floor, continuation likely broken")
        parent_ok = False
    if not errors and sum(projected["animals"].values()) > 0 and (projected["structures"].get("COOP", 0) + projected["structures"].get("PASTURE", 0)) < 2:
        errors.append("projected animals with no/little shelter, continuation broken")
        parent_ok = False

    return parent_ok and not errors, projected, errors


def _value_proxy(state: dict) -> float:
    money = float(state.get("money") or 0.0)
    shed = sum(BASE_PRICE.get(k, 0) * int(v) for k, v in (state.get("shed") or {}).items())
    carried = sum(BASE_PRICE.get(k, 0) * int(v) for k, v in (state.get("carried_inventory") or {}).items())
    seeds = sum(BASE_PRICE.get(k, 0) * int(v) for k, v in (state.get("seeds") or {}).items())
    return money + shed + carried + seeds


def run(output: Path, v46_raw_root: Path | None = None, tl_raw_root: Path | None = None) -> dict:
    v46_manifest_path = ROOT / "replay_catalog" / "submissions" / "56289850.json"
    tl_manifest_path = ROOT / "replay_catalog" / "references" / "top-live-refresh-2026-09-17T0600Z.json"
    v46_root = _resolve_v46_raw_root(v46_raw_root)
    tl_root = _resolve_top_live_raw_root(tl_raw_root)
    catalog_v46_ok, catalog_v46_report = _audit_catalog("v46", v46_manifest_path, v46_root)
    catalog_tl_ok, catalog_tl_report = _audit_catalog("top-live", tl_manifest_path, tl_root)
    v46_audit_pass = bool(catalog_v46_ok)
    tl_audit_pass = bool(catalog_tl_ok)

    tl_manifest = _read_json(TOP_LIVE_MANIFEST)
    top_rows = _select_top_live_5(tl_manifest)
    v46_rows = _select_v46_5()

    v46_starts, ext_v46_errs = _extract_v46_starts(v46_rows, v46_root)
    tl_prefixes, ext_tl_errs = _extract_top_live_windows(top_rows, tl_root)

    extraction_gate = (
        len(v46_starts) == 5
        and len(tl_prefixes) == 5
        and not ext_v46_errs
        and not ext_tl_errs
    )

    candidates = []
    reconnect_accept = 0
    delta_gate_pass = 0
    both_pass = 0
    for v in v46_starts:
        start_state144 = v["state144"]
        control_delta = _value_proxy(v["state216_control"]) - _value_proxy(start_state144)
        for t in tl_prefixes:
            proj_ok, proj_state, proj_errs = _project_state(start_state144, t)
            rec_ok = proj_ok and not proj_errs
            delta_over = None
            delta_pass = False
            if rec_ok:
                proj_delta = _value_proxy(proj_state) - _value_proxy(start_state144)
                delta_over = proj_delta - control_delta
                reconnect_accept += 1
                if delta_over is not None and delta_over >= 1000:
                    delta_gate_pass += 1
                    both_pass += 1
                    delta_pass = True
            candidates.append({
                "v46_episode_id": v["episode_id"],
                "top_episode_id": t["episode_id"],
                "top_team": t.get("team"),
                "reconnect_accept": bool(rec_ok),
                "reconnect_errors": proj_errs[:5],
                "v46_control_delta": round(control_delta, 2),
                "projected_delta": round(_value_proxy(proj_state) - _value_proxy(start_state144), 2) if rec_ok else None,
                "delta_over_control": round(delta_over, 2) if delta_over is not None else None,
                "delta_gate_pass": bool(delta_pass),
                "both_gates_pass": bool(rec_ok and delta_pass),
            })

    input_audit_pass = bool(v46_audit_pass and tl_audit_pass)
    decision_rule = input_audit_pass and extraction_gate and (both_pass >= 1)
    decision_label = "DIAGNOSTIC_ACCEPT" if decision_rule else "DIAGNOSTIC_REJECT"

    next_step = None
    if decision_rule:
        next_step = "REGISTER_NEXT_PRODUCTION_CANDIDATE_PLAN_READY"
    else:
        next_step = "STOP_AND_REPORT_PORTFOLIO_SHIFT_NO_LOCAL_EXPANSION_OPTION"

    summary = {
        "card_id": "CARD-EXPANSION-OPTION-EXTRACTION",
        "base_main_commit": "4c73e097c5e79ce80d273297dcfefb45fe4271c2",
        "captured_at": datetime.now(timezone.utc).isoformat(),
        "input_audit": {
            "v46_audit_pass": bool(v46_audit_pass),
            "top_live_audit_pass": bool(tl_audit_pass),
            "v46_report": catalog_v46_report[:500],
            "top_live_report": catalog_tl_report[:500],
            "v46_raw_root": str(v46_root),
            "top_live_raw_root": str(tl_root),
            "input_audit_gate_pass": bool(input_audit_pass),
        },
        "extraction": {
            "v46_day6_starts_n": len(v46_starts),
            "top_live_prefixes_n": len(tl_prefixes),
            "v46_extraction_errors": ext_v46_errs,
            "top_live_extraction_errors": ext_tl_errs,
            "extraction_gate_pass": bool(extraction_gate),
            "v46_episodes": [{"episode_id": r["episode_id"], "seat": r["seat"]} for r in v46_starts],
            "top_live_episodes": [{"episode_id": r["episode_id"], "seat": r["seat"], "team": r.get("team")} for r in tl_prefixes],
        },
        "candidates": {
            "total": len(candidates),
            "reconnect_accept_n": reconnect_accept,
            "delta_gate_pass_n": delta_gate_pass,
            "both_gates_pass_n": both_pass,
            "rows": candidates,
        },
        "decision": {
            "card_level_decision_rule_pass": bool(decision_rule),
            "label": decision_label,
            "next": next_step,
            "forbidden_conclusions": [
                "Do not upload.",
                "Do not modify production, main.py, actions.json, or strategy parameters.",
                "Do not run closed-loop games, do not consume fresh seeds, do not touch promotion control splits.",
                "Do not interpret delta_proxy_gate_pass as win rate gain, public score gain, or leaderboard movement.",
                "Do not use terminal rewards (final_money) to sort or gate candidates; rewards are context only.",
                "Do not claim the day6-to-day9 gap is 'explained' or 'closed' by this diagnostic; it only extracts a candidate option shape."
            ],
        },
    }

    output.mkdir(parents=True, exist_ok=True)
    (output / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    decision = {
        "card_id": "CARD-EXPANSION-OPTION-EXTRACTION",
        "class": "DIAGNOSTIC",
        "submission_capable": False,
        "prereg": "src/agent/experiments/prereg/expansion_option_extraction.json",
        "summary": str(output / "summary.json"),
        "input_audit_gate_pass": bool(input_audit_pass),
        "extraction_gate_pass": bool(extraction_gate),
        "candidate_count_total": len(candidates),
        "candidate_count_reconnect_accept": reconnect_accept,
        "candidate_count_delta_gate_pass": delta_gate_pass,
        "candidate_count_both_gates_pass": both_pass,
        "decision": decision_label,
        "next": next_step,
    }
    (output / "decision.json").write_text(json.dumps(decision, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return summary


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=ROOT / "src" / "agent" / "experiments" / "results" / "expansion_option_extraction")
    args = parser.parse_args()
    summary = run(args.output)
    d = summary["decision"]
    print(json.dumps({
        "input_audit_gate_pass": summary["input_audit"]["input_audit_gate_pass"],
        "extraction_gate_pass": summary["extraction"]["extraction_gate_pass"],
        "candidates_total": summary["candidates"]["total"],
        "reconnect_accept_n": summary["candidates"]["reconnect_accept_n"],
        "delta_gate_pass_n": summary["candidates"]["delta_gate_pass_n"],
        "both_gates_pass_n": summary["candidates"]["both_gates_pass_n"],
        "decision": d["label"],
        "next": d["next"],
        "summary_path": str(args.output / "summary.json"),
        "decision_path": str(args.output / "decision.json"),
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
