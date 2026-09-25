"""G1 census of CARD-TOP-TEAM-FARM-STRUCTURE-DIFF-20260925: does our own path ever reach the crop?

The mass balance showed three production lines the field's top runs and we do not (tomato 33.8
harvests per season against 0.0, egg 59.4 against 23.6, carrot 53.6 against 30.8). Before any
threshold is registered, this reads our own parent's real episodes and asks the handle question:
were there steps where an unlocked empty tile and enough cash for that seed existed together,
i.e. the crop was plantable and simply was not planted -- or does the tape never leave that
opening, in which case the line cannot be added by a rule and dies here.

Run:  python tools/parent_crop_trigger_census.py
"""
from __future__ import annotations

import collections, datetime, json, os, sys

os.environ.setdefault("PYTHONHASHSEED", "0")
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)

from kaggle_environments import make                                            # noqa: E402

PAYLOADS = r"D:/project/kaggriculture/.research/oss_reproduce_20260921/payloads"
OUR_ENTRY = os.path.join(ROOT, "main.py")
OUR_SEEDS = list(range(6848, 6864))
EXAMINERS = {"2536d41ed5a0": os.path.join(PAYLOADS, "2536d41ed5a0.py"),
             "80b97ae30c0f": os.path.join(PAYLOADS, "80b97ae30c0f.py")}
CROPS = ["WHEAT", "CARROT", "TOMATO", "STRAWBERRY", "MELON"]
def engine_tables():
    """Seed and animal prices read live from the pinned engine, never from a remembered table."""
    import importlib.util, kaggle_environments
    path = os.path.join(os.path.dirname(kaggle_environments.__file__),
                        "envs", "kaggriculture", "kaggriculture.py")
    spec = importlib.util.spec_from_file_location("kaggriculture_tables", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return ({crop: float(row["seed"]) for crop, row in module.CROPS.items()},
            {animal: float(row["cost"]) for animal, row in module.ANIMALS.items()})


SEED_PRICES, ANIMAL_COSTS = engine_tables()
OUT = os.path.join(ROOT, "src/agent/experiments/results/top_team_farm_structure_diff_20260925",
                   "G1_parent_crop_trigger_census.json")


def seed_price(crop):
    return SEED_PRICES[crop]


def census_episode(steps, seat):
    """Walk one episode's observations from our seat and count the openings the parent had."""
    acc = {"steps": 0, "open_tile_and_cash": collections.Counter(),
           "open_tile_steps": 0, "planted": collections.Counter(),
           "seed_orders": collections.Counter(), "harvests": collections.Counter(),
           "unwatered_pressure_max": 0, "hands_max": 0, "coop_orders": 0,
           "animals_placed": 0, "money_end": None, "tiles_unlocked_max": 0,
           "goose_fundable_steps": 0}
    for t in range(len(steps) - 1):
        row, nxt = steps[t], steps[t + 1]
        if len(row) <= seat or len(nxt) <= seat:
            continue
        obs, act = row[seat].get("observation"), nxt[seat].get("action")
        if not isinstance(obs, dict) or "farms" not in obs or not isinstance(act, dict):
            continue
        farm = obs["farms"][obs.get("player", seat)]
        private = obs.get("private") or {}
        acc["steps"] += 1
        empty = sum(1 for r in farm["tiles"] for c in r if c is None)
        acc["tiles_unlocked_max"] = max(acc["tiles_unlocked_max"],
                                        sum(1 for r in farm["tiles"] for c in r if c != "LOCKED"))
        if empty:
            acc["open_tile_steps"] += 1
        money = float(farm.get("money") or 0)
        for crop in CROPS:
            if empty and money >= seed_price(crop):
                acc["open_tile_and_cash"][crop] += 1
        for slot in (act.get("market") or []):
            if isinstance(slot, list) and slot:
                if slot[0] == "BUY_SEED" and len(slot) > 1:
                    acc["seed_orders"][str(slot[1])] += 1
                elif slot[0] == "BUY_ANIMAL":
                    acc["coop_orders"] += 1
        positions = [farm["farmer"]] + list(farm.get("hands") or [])
        played = ([act["farmer"]] if isinstance(act.get("farmer"), list) and act.get("farmer") else []) \
            + [h for h in (act.get("hands") or []) if isinstance(h, list) and h]
        unwatered = 0
        for y, r in enumerate(farm["tiles"]):
            for x, cell in enumerate(r):
                if isinstance(cell, dict) and cell.get("kind") == "PLANT" and not cell.get("watered_today"):
                    unwatered += 1
        acc["unwatered_pressure_max"] = max(acc["unwatered_pressure_max"], unwatered)
        acc["hands_max"] = max(acc["hands_max"], len(positions) - 1)
        if money >= ANIMAL_COSTS.get("GOOSE", 300.0):
            acc["goose_fundable_steps"] += 1
        for i, verb in enumerate(played):
            if i >= len(positions) or not positions[i]:
                continue
            x, y = positions[i]
            cell = farm["tiles"][y][x] if 0 <= x < 10 and 0 <= y < 10 else None
            if verb[0] == "PLANT":
                acc["planted"][str(verb[1]) if len(verb) > 1 else (cell or {}).get("crop", "?")] += 1
            elif verb[0] == "HARVEST" and isinstance(cell, dict):
                acc["harvests"][cell.get("crop") or ("ANIMAL" if cell.get("animal") else "?")] += 1
            elif verb[0] == "PLACE" and len(verb) > 1 and str(verb[1]) in ("GOOSE", "COW", "SHEEP"):
                acc["animals_placed"] += 1
        acc["money_end"] = money
    return acc


def main():
    goose_fundable = 0
    totals = {"seasons": 0, "open_tile_and_cash": collections.Counter(),
              "planted": collections.Counter(), "seed_orders": collections.Counter(),
              "harvests": collections.Counter(), "coop_orders": 0, "animals_placed": 0,
              "open_tile_steps": 0, "steps": 0, "unwatered_pressure_max": 0, "hands_max": 0,
              "goose_fundable_steps": 0}
    runs = []
    for seed in OUR_SEEDS:
        for name, payload in EXAMINERS.items():
            env = make("kaggriculture", {"episodeSteps": 720, "seed": seed})
            env.run([OUR_ENTRY, payload])
            part = census_episode(env.steps, 0)
            totals["seasons"] += 1
            totals["steps"] += part["steps"]
            totals["open_tile_steps"] += part["open_tile_steps"]
            totals["coop_orders"] += part["coop_orders"]
            totals["animals_placed"] += part["animals_placed"]
            totals["unwatered_pressure_max"] = max(totals["unwatered_pressure_max"],
                                                   part["unwatered_pressure_max"])
            totals["goose_fundable_steps"] += part["goose_fundable_steps"]
            totals["hands_max"] = max(totals["hands_max"], part["hands_max"])
            for key in ("open_tile_and_cash", "planted", "seed_orders", "harvests"):
                totals[key].update(part[key])
            if part["goose_fundable_steps"] > 0:
                goose_fundable += 1
            runs.append({"seed": seed, "examiner": name, "reward": env.state[0].get("reward"),
                         "statuses": [env.state[i].get("status") for i in (0, 1)],
                         "open_tile_and_cash": dict(part["open_tile_and_cash"]),
                         "planted": dict(part["planted"]), "seed_orders": dict(part["seed_orders"])})
            print("  seed=%s %s reward=%s openings=%s planted=%s seeds=%s"
                  % (seed, name, env.state[0].get("reward"), dict(part["open_tile_and_cash"]),
                     dict(part["planted"]), dict(part["seed_orders"])), flush=True)
    n = max(1, totals["seasons"])
    verdicts = {}
    for crop in CROPS:
        verdicts[crop] = {
            "open_tile_and_cash_steps_per_season": round(totals["open_tile_and_cash"][crop] / n, 1),
            "seed_orders_per_season": round(totals["seed_orders"][crop] / n, 2),
            "plant_verbs_per_season": round(totals["planted"][crop] / n, 2),
            "harvests_per_season": round(totals["harvests"][crop] / n, 2),
            "handle": ("REACHABLE_NOT_USED" if totals["open_tile_and_cash"][crop] / n >= 5.0
                       and totals["planted"][crop] == 0 else
                       "USED" if totals["planted"][crop] else "NO_OPENING")}
    verdicts["GOOSE"] = {"buy_orders_per_season": round(totals["coop_orders"] / n, 2),
                         "places_per_season": round(totals["animals_placed"] / n, 2),
                         "goose_cost": ANIMAL_COSTS.get("GOOSE"),
                         "seasons_with_money_for_a_goose_at_some_step": goose_fundable}
    out = {"captured_at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
           "kind": "g1_parent_crop_trigger_census",
           "source": "python tools/parent_crop_trigger_census.py",
           "card_id": "CARD-TOP-TEAM-FARM-STRUCTURE-DIFF-20260925",
           "provenance": {"our_entry": OUR_ENTRY, "seeds": [OUR_SEEDS[0], OUR_SEEDS[-1]],
                          "examiners": sorted(EXAMINERS), "episodes": totals["seasons"]},
           "definitions": {"open_tile_and_cash": "a step where our farm had at least one unlocked empty tile AND banked at least the seed price of that crop",
                            "handle REACHABLE_NOT_USED": "the opening existed 5+ steps per season yet the crop was never planted",
                            "handle NO_OPENING": "the parent's own path never left the opening, so a planting rule has nothing to fire on"},
           "caveats": ["seed and animal costs are read from the pinned engine at run time (%s); a first draft of this tool guessed four of the five seed prices wrong and was corrected before any reading was taken" % SEED_PRICES,
                       "an open tile with cash is not yet a free tile -- watering capacity and the harvest window decide whether a planting pays"],
           "totals_per_season": {"open_tile_steps": round(totals["open_tile_steps"] / n, 1),
                                 "steps": round(totals["steps"] / n, 1),
                                 "coop_buy_orders": round(totals["coop_orders"] / n, 2),
                                 "animal_places": round(totals["animals_placed"] / n, 2),
                                 "max_unwatered_plants_seen": totals["unwatered_pressure_max"],
                                 "max_hands_seen": totals["hands_max"]},
           "verdicts": verdicts, "runs": runs}
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1, ensure_ascii=False)
    print(json.dumps({"seasons": totals["seasons"], "verdicts": verdicts,
                      "totals": out["totals_per_season"]}, indent=1, ensure_ascii=False))
    print("wrote", OUT)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
