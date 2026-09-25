"""G1 census of CARD-TOP-TEAM-FARM-STRUCTURE-DIFF-20260925: where the product actually goes.

G0 found the melon difference is after planting (we hold more melon tiles than the top teams at
day 10 and none by day 15, while their day-10-19 melon sales are 14,105 coins against our 480),
so this reads a mass balance instead of proposing a rule: harvest events by crop, units issued in
SELL orders, what is still lying in the shed or in hands at the end, and the peak stock on hand.
The shed caps at 100 items and overflow is discarded, so a gap between harvested and sold is
only explainable by sale orders, discards, or product never harvested.

Run:  python tools/top_team_product_mass_balance.py
"""
from __future__ import annotations

import argparse, collections, datetime, glob, json, os, sys

os.environ.setdefault("PYTHONHASHSEED", "0")
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)

STORE = r"D:/project/kaggriculture/.research/competition-observer/objects"
RESULTS = os.path.join(ROOT, "src/agent/experiments/results/top_team_farm_structure_diff_20260925")
AUDIT = os.path.join(RESULTS, "transplanted_g0b_replay_audit.json")
OUT = os.path.join(RESULTS, "G1_product_mass_balance.json")
PAYLOADS = r"D:/project/kaggriculture/.research/oss_reproduce_20260921/payloads"
OUR_ENTRY = os.path.join(ROOT, "main.py")
OUR_SEEDS = list(range(6848, 6856))
EXAMINERS = {"2536d41ed5a0": os.path.join(PAYLOADS, "2536d41ed5a0.py"),
             "80b97ae30c0f": os.path.join(PAYLOADS, "80b97ae30c0f.py")}
PRODUCTS = ["WHEAT", "CARROT", "TOMATO", "STRAWBERRY", "MELON", "EGG", "MILK", "WOOL", "FERTILIZER"]
ANIMAL_PRODUCT = {"COW": "MILK", "SHEEP": "WOOL", "GOOSE": "EGG"}


def on_hand(obs, product):
    private = obs.get("private") or {}
    total = float((private.get("shed") or {}).get(product) or 0)
    for inv in (private.get("inventories") or []):
        total += float((inv or {}).get(product) or 0)
    return total


def harvest_events(obs, action):
    """Crop or animal product for every HARVEST verb issued this turn, by foot tile."""
    farm = obs["farms"][obs["player"]]
    positions = [farm["farmer"]] + list(farm.get("hands") or [])
    played = ([action["farmer"]] if isinstance(action.get("farmer"), list) and action.get("farmer") else []) \
        + [h for h in (action.get("hands") or []) if isinstance(h, list) and h]
    out = collections.Counter()
    for i, verb in enumerate(played):
        if verb[0] != "HARVEST" or i >= len(positions) or not positions[i]:
            continue
        x, y = positions[i]
        cell = farm["tiles"][y][x]
        if not isinstance(cell, dict):
            continue
        if cell.get("kind") == "PLANT" and cell.get("crop"):
            out[cell["crop"]] += 1
        elif cell.get("animal"):
            out[ANIMAL_PRODUCT.get(cell["animal"], "?")] += 1
    return out


def balance_from_steps(steps, seat):
    acc = {"harvest_events": collections.Counter(), "sold_issued": collections.Counter(),
           "leftover_end": collections.Counter(), "peak_on_hand": collections.Counter(),
           "first_day_of_sale": {}, "money": 0.0, "seasons": 1}
    last = None
    for t in range(len(steps) - 1):
        row, nxt = steps[t], steps[t + 1]
        if len(row) <= seat or len(nxt) <= seat:
            continue
        obs, act = row[seat].get("observation"), nxt[seat].get("action")
        if not isinstance(obs, dict) or "farms" not in obs or not isinstance(act, dict):
            continue
        obs = dict(obs)
        obs["player"] = seat
        last = obs
        for product, count in harvest_events(obs, act).items():
            acc["harvest_events"][product] += count
        for slot in (act.get("market") or []):
            if isinstance(slot, list) and len(slot) >= 3 and slot[0] == "SELL" and slot[1] in PRODUCTS:
                qty = slot[2] if isinstance(slot[2], (int, float)) else 0
                acc["sold_issued"][slot[1]] += float(qty)
                acc["first_day_of_sale"].setdefault(slot[1], obs.get("day"))
        for product in PRODUCTS:
            held = on_hand(obs, product)
            if held > acc["peak_on_hand"][product]:
                acc["peak_on_hand"][product] = held
    if last is not None:
        for product in PRODUCTS:
            acc["leftover_end"][product] = on_hand(last, product)
        acc["money"] = float(last["farms"][last["player"]]["money"])
    return acc


def merge(total, part):
    for key in ("harvest_events", "sold_issued", "leftover_end"):
        for product, value in part[key].items():
            total[key][product] += value
    for product, value in part["peak_on_hand"].items():
        total["peak_series"][product].append(value)
    total["seasons"] += part["seasons"]
    total["money"] += part["money"]
    for product, day in part["first_day_of_sale"].items():
        bucket = total["first_day_of_sale"].setdefault(product, [])
        if day is not None:
            bucket.append(day)


def new_total():
    return {"harvest_events": collections.Counter(), "sold_issued": collections.Counter(),
            "leftover_end": collections.Counter(), "peak_on_hand": collections.Counter(),
            "peak_series": collections.defaultdict(list),
            "first_day_of_sale": {}, "money": 0.0, "seasons": 0}


def shape(total):
    n = max(1, total["seasons"])
    def per(counter):
        return {p: round(counter.get(p, 0.0) / n, 1) for p in PRODUCTS}
    return {"seasons": total["seasons"],
            "harvest_events_per_season": per(total["harvest_events"]),
            "sold_units_issued_per_season": per(total["sold_issued"]),
            "leftover_in_shed_or_hands_at_end": per(total["leftover_end"]),
            "peak_on_hand_mean_per_season": {p: round(sum(v) / max(1, len(v)), 1)
                                             for p, v in total["peak_series"].items()},
            "peak_on_hand_max_seen": {p: round(max(v), 1) for p, v in total["peak_series"].items() if v},
            "median_first_sale_day": {p: (sorted(v)[len(v) // 2] if (v := total["first_day_of_sale"].get(p)) else None)
                                      for p in PRODUCTS},
            "mean_terminal_money": round(total["money"] / n, 1)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--skip-ours", action="store_true")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    with open(AUDIT, encoding="utf-8") as fh:
        audit = json.load(fh)
    wanted = {str(r["episode"]) for r in audit["rows"] if r.get("both_third_party")}
    paths = [p for p in sorted(glob.glob(os.path.join(STORE, "*", "episode-*-replay.json")))
             if os.path.basename(p).split("-")[1] in wanted]
    theirs, per_team = new_total(), {}
    for n, p in enumerate(paths):
        with open(p, encoding="utf-8") as fh:
            d = json.load(fh)
        teams = [str(t) for t in (d.get("info", {}).get("TeamNames") or [])]
        for seat, team in enumerate(teams):
            part = balance_from_steps(d["steps"], seat)
            merge(theirs, part)
            per_team.setdefault(team, new_total())
            merge(per_team[team], part)
        print("  read %d/%d" % (n + 1, len(paths)), file=sys.stderr, flush=True)
    ours = new_total()
    runs = []
    if not a.skip_ours:
        from kaggle_environments import make
        for seed in OUR_SEEDS:
            for name, payload in EXAMINERS.items():
                env = make("kaggriculture", {"episodeSteps": 720, "seed": seed})
                env.run([OUR_ENTRY, payload])
                merge(ours, balance_from_steps(env.steps, 0))
                runs.append({"seed": seed, "examiner": name,
                             "reward": env.state[0].get("reward"),
                             "statuses": [env.state[i].get("status") for i in (0, 1)]})
                print("  ours seed=%d %s reward=%s" % (seed, name, env.state[0].get("reward")),
                      file=sys.stderr, flush=True)
    t, o = shape(theirs), shape(ours) if not a.skip_ours else None
    leak = {p: round(t["harvest_events_per_season"][p] - t["sold_units_issued_per_season"][p], 1)
            for p in PRODUCTS}
    out = {"captured_at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
           "kind": "g1_product_mass_balance",
           "source": "python tools/top_team_product_mass_balance.py",
           "card_id": "CARD-TOP-TEAM-FARM-STRUCTURE-DIFF-20260925",
           "provenance": {"episodes_read": len(paths), "our_entry": OUR_ENTRY,
                          "our_seeds": [OUR_SEEDS[0], OUR_SEEDS[-1]], "examiners": sorted(EXAMINERS)},
           "definitions": {"peak_on_hand": "per-season maximum on-hand stock, reported as a mean over seasons and as the largest single-season value; the first draft of this tool summed the per-season peaks across 94 against 16 seasons, which inflated the comparison by 5.9x and is fixed here",
                           "harvest_events": "count of HARVEST verbs issued while standing on a plant or a producing animal",
                           "sold_units_issued": "quantity written into SELL orders (issued, not necessarily filled)",
                           "leftover_in_shed_or_hands_at_end": "on-hand count at the last observable step; unsold items score nothing",
                           "peak_on_hand": "largest simultaneous on-hand count seen in a season"},
           "caveats": ["harvest events are counted per command, not per unit yielded, so they measure how often a unit harvests, not how many units came off",
                       "sold units are issued quantities; the engine silently drops orders that cannot fill, and that verdict is only tagged in online replays (their side), not in our local runs",
                       "the shed holds 100 items and overflow is discarded, so harvested-minus-sold may be lost stock rather than held stock"],
           "theirs": t, "ours": o,
           "their_harvest_minus_sold_units": leak,
           "theirs_by_team": {team: shape(total) for team, total in sorted(per_team.items())[:12]},
           "our_runs": runs}
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1, ensure_ascii=False)
    print(json.dumps({"theirs": t, "ours": o}, indent=1, ensure_ascii=False))
    print("wrote", OUT)


if __name__ == "__main__":
    main()
