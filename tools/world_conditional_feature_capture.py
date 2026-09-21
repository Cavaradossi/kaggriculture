"""Capture pre-fork observation features for CARD-WORLD-CONDITIONAL-VALUE-REGRESSION.

Runs the frozen production router against the same frozen examiner that produced
the existing counterfactual labels, and records the preregistered observation
vector at the shared-prefix cut points. It produces NO new outcome label: the
outcomes already exist in the ceiling card's grids, so this consumes no fresh
independent seed sample.

Run with PYTHONHASHSEED=0 set in the environment.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

PRODUCTS = ("WHEAT", "CARROT", "TOMATO", "STRAWBERRY", "MELON",
            "EGG", "MILK", "WOOL", "FERTILIZER")
ANIMALS = ("GOOSE", "COW", "SHEEP")
CROPS = ("WHEAT", "CARROT", "TOMATO", "STRAWBERRY", "MELON")
SHOPS = ("BAKERY", "BRUNCH_SPOT", "FARMERS_MARKET", "ICE_CREAM_SHOP", "PET_CAFE",
         "PIZZA_SHOP", "SMOOTHIE_SHOP", "YARN_STORE")
CAPTURE_STEPS = (69, 143)
DEFAULT_ASSET_ROOT = Path(r"D:\project\Kaggriculture")


def sha256(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, str(path))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def tile_stats(farm):
    """Counts of planted crops, animals, structures, weeds and empty tiles."""
    out = {"crops": {c: 0 for c in CROPS}, "animals": {a: 0 for a in ANIMALS},
           "structures": 0, "weeds": 0, "empty": 0, "other": 0, "yield_units": 0}
    for row in (farm.get("tiles") or []):
        if not isinstance(row, (list, tuple)):
            continue
        for t in row:
            if not isinstance(t, dict):
                out["other"] += 1
                continue
            kind = t.get("kind")
            if kind == "WEED":
                out["weeds"] += 1
                continue
            if kind == "PLANT":
                crop = t.get("crop")
                nm = crop.get("name") if isinstance(crop, dict) else (crop if isinstance(crop, str) else None)
                if nm in out["crops"]:
                    out["crops"][nm] += 1
                else:
                    out["other"] += 1
                try:
                    out["yield_units"] += int(t.get("yield_units") or 0)
                except (TypeError, ValueError):
                    pass
                continue
            if kind in ("COOP", "PASTURE"):
                out["structures"] += 1
                an = t.get("animal")
                nm = an.get("name") if isinstance(an, dict) else (an if isinstance(an, str) else None)
                if nm in out["animals"]:
                    out["animals"][nm] += 1
                continue
            if kind is None or kind == "" or kind == "EMPTY":
                out["empty"] += 1
                continue
            out["other"] += 1
    return out


def extract(observation, step):
    me = int(observation.get("player", 0))
    opp = 1 - me
    farms = observation.get("farms") or []
    own = farms[me] if len(farms) > me else {}
    other = farms[opp] if len(farms) > opp else {}
    market = observation.get("market") or {}
    town = observation.get("town") or {}
    prices = market.get("prices") or {}
    inv = market.get("inventory") or {}
    unlocked = town.get("unlocked_shops") or []

    own_s, opp_s = tile_stats(own), tile_stats(other)
    rec = {
        "step": step,
        "day": observation.get("day"),
        "hour": observation.get("hour"),
        "own_money": own.get("money"),
        "opp_money": other.get("money"),
        "own_hands": len(own.get("hands") or []),
        "opp_hands": len(other.get("hands") or []),
        "own_quadrants": len(own.get("unlocked_quadrants") or []),
        "opp_quadrants": len(other.get("unlocked_quadrants") or []),
        "own_empty": own_s["empty"],
        "own_weeds": own_s["weeds"],
        "opp_empty": opp_s["empty"],
        "opp_weeds": opp_s["weeds"],
        "own_structures": own_s["structures"],
        "opp_structures": opp_s["structures"],
        "own_yield_units": own_s["yield_units"],
        "opp_yield_units": opp_s["yield_units"],
    }
    for p in PRODUCTS:
        rec[f"price_{p}"] = prices.get(p)
        rec[f"inv_{p}"] = inv.get(p)
    for c in CROPS:
        rec[f"own_crop_{c}"] = own_s["crops"][c]
        rec[f"opp_crop_{c}"] = opp_s["crops"][c]
    for a in ANIMALS:
        rec[f"own_animal_{a}"] = own_s["animals"][a]
        rec[f"opp_animal_{a}"] = opp_s["animals"][a]
    for s in SHOPS:
        rec[f"shop_{s}"] = sum(1 for u in unlocked if u == s)
    rec["shop_total"] = len(unlocked)
    rec["ordered_first_two"] = [unlocked[0], unlocked[1]] if len(unlocked) >= 2 else list(unlocked)
    return rec


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--seeds", default="960000-960047")
    ap.add_argument("--examiner", default=str(DEFAULT_ASSET_ROOT.parent /
                                              "Kaggriculture.continuation-ceiling" /
                                              "tests" / "fixtures" / "submissions" / "tschinkel" / "main.py"))
    ap.add_argument("--asset-root", default=str(DEFAULT_ASSET_ROOT))
    ap.add_argument("--out-dir", default=str(ROOT / "src" / "agent" / "experiments" /
                                            "results" / "world_conditional_value_regression_20260920"))
    args = ap.parse_args()

    lo, hi = args.seeds.split("-")
    seeds = list(range(int(lo), int(hi) + 1))

    prod_path = ROOT / "main.py"
    examiner = Path(args.examiner)
    if not examiner.is_file():
        print(json.dumps({"error": "examiner missing", "path": str(examiner)}, indent=2))
        return 1

    prod = load_module("wcvr_production", prod_path)
    opp_mod = load_module("wcvr_examiner", examiner)
    parent_agent = prod.agent
    opp_agent = opp_mod.agent

    records = []
    ctx = {"seed": None, "seat": None}

    def recording_agent(observation, configuration=None):
        try:
            step = int(observation.get("step", -1))
            if step in CAPTURE_STEPS:
                rec = extract(observation, step)
                rec["seed"] = ctx["seed"]
                rec["seat"] = int(observation.get("player", 0))
                records.append(rec)
        except Exception:
            pass
        return parent_agent(observation, configuration)

    from kaggle_environments import make

    games = []
    for seed in seeds:
        for seat in (0, 1):
            ctx.update({"seed": seed, "seat": seat})
            agents = [recording_agent, opp_agent] if seat == 0 else [opp_agent, recording_agent]
            env = make("kaggriculture", configuration={"seed": seed})
            env.run(agents)
            st = env.state
            games.append({
                "seed": seed,
                "seat": seat,
                "status": [str(getattr(s, "status", None)) for s in st],
                "reward": [float(getattr(s, "reward", 0.0) or 0.0) for s in st],
            })

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    result = {
        "card_id": "CARD-WORLD-CONDITIONAL-VALUE-REGRESSION-20260920",
        "stage": "stage0_feature_capture",
        "production_main_sha256": sha256(prod_path),
        "production_actions_sha256": sha256(ROOT / "actions.json"),
        "examiner_path": str(examiner),
        "examiner_sha256": sha256(examiner),
        "pythonhashseed": os.environ.get("PYTHONHASHSEED"),
        "capture_steps": list(CAPTURE_STEPS),
        "seeds": seeds,
        "games": games,
        "features": records,
    }
    (out_dir / "features.json").write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({
        "games": len(games),
        "feature_rows": len(records),
        "crashes": sum(1 for g in games if any(s != "DONE" for s in g["status"])),
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
