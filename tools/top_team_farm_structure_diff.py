"""G0 of CARD-TOP-TEAM-FARM-STRUCTURE-DIFF-20260925: what stands on their farm that does not stand on ours.

Both farms are public per-step state, so a stronger team's realised geometry can be read straight
out of a replay -- this was impossible before the mirror defect was scoped on 2026-09-25. The
sampled quantities are joined to the order-volume gaps published by
CARD-TOP-TEAM-ORDER-SCHEDULE-GAP-20260925, because a structural difference only matters if it
moves money: the registered continuation test is theirs >= 2x ours AND the matching product's
sale-volume gap >= +2,000 coins per season.

Run:  python tools/top_team_farm_structure_diff.py
"""
from __future__ import annotations

import argparse, collections, datetime, glob, json, os, sys

os.environ.setdefault("PYTHONHASHSEED", "0")
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)

STORE = r"D:/project/kaggriculture/.research/competition-observer/objects"
RESULTS = os.path.join(ROOT, "src/agent/experiments/results/top_team_farm_structure_diff_20260925")
AUDIT = os.path.join(RESULTS, "transplanted_g0b_replay_audit.json")
ORDERS = os.path.join(RESULTS, "transplanted_order_schedule_diff.json")
OUT = os.path.join(RESULTS, "G0_farm_structure_diff.json")
PAYLOADS = r"D:/project/kaggriculture/.research/oss_reproduce_20260921/payloads"
OUR_ENTRY = os.path.join(ROOT, "main.py")
OUR_SEEDS = list(range(6848, 6864))
EXAMINERS = {"2536d41ed5a0": os.path.join(PAYLOADS, "2536d41ed5a0.py"),
             "80b97ae30c0f": os.path.join(PAYLOADS, "80b97ae30c0f.py")}
SAMPLE_DAYS = [5, 10, 15, 20, 25, 29]
CROPS = ["WHEAT", "CARROT", "TOMATO", "STRAWBERRY", "MELON"]
ANIMAL_PRODUCT = {"COW": "MILK", "SHEEP": "WOOL", "GOOSE": "EGG"}


def sample_farm(farm):
    """One farm at one moment -> the shared quantity row."""
    out = collections.Counter()
    for row in farm["tiles"]:
        for cell in row:
            if cell is None:
                out["tiles_empty"] += 1
            elif cell == "LOCKED":
                out["tiles_locked"] += 1
            elif cell.get("kind") == "WEED":
                out["tiles_weed"] += 1
            elif cell.get("kind") == "PLANT":
                crop = cell.get("crop") or "?"
                out["plants"] += 1
                out["plant_" + crop] += 1
                out["yield_" + crop] += float(cell.get("yield_units") or 0)
                if cell.get("watered_today"):
                    out["watered_" + crop] += 1
                    out["plants_watered"] += 1
            elif cell.get("kind") in ("COOP", "PASTURE"):
                out["structures"] += 1
                animal = cell.get("animal")
                if animal:
                    out["animal_" + animal] += 1
                    out["yield_" + ANIMAL_PRODUCT.get(animal, animal)] += float(cell.get("yield_units") or 0)
                else:
                    out["structures_empty"] += 1
    out["hands"] = len(farm.get("hands") or [])
    out["quadrants"] = len(farm.get("unlocked_quadrants") or [])
    out["money"] = float(farm.get("money") or 0)
    return out


def harvest_samples(steps, seat):
    """First row of each sample day for one seat -> {day: quantity row}."""
    seen = {}
    for row in steps:
        if len(row) <= seat:
            continue
        obs = row[seat].get("observation")
        if not isinstance(obs, dict) or "farms" not in obs:
            continue
        day = obs.get("day")
        if day in SAMPLE_DAYS and day not in seen:
            seen[day] = sample_farm(obs["farms"][obs.get("player", seat)])
    return seen


def accumulate(acc, per_day):
    for day, row in per_day.items():
        for key, value in row.items():
            acc[day][key + "__sum"] += float(value)
        acc[day]["farms"] += 1


def mean_table(acc):
    out = {}
    for day in SAMPLE_DAYS:
        n = max(1, acc[day]["farms"])
        out["day%d" % day] = {k.replace("__sum", ""): round(v / n, 2)
                              for k, v in acc[day].items() if k.endswith("__sum")}
        out["day%d" % day]["farms_sampled"] = acc[day]["farms"]
    return out


def their_side():
    with open(AUDIT, encoding="utf-8") as fh:
        audit = json.load(fh)
    wanted = {str(r["episode"]) for r in audit["rows"] if r.get("both_third_party")}
    paths = [p for p in sorted(glob.glob(os.path.join(STORE, "*", "episode-*-replay.json")))
             if os.path.basename(p).split("-")[1] in wanted]
    acc, per_team, seen = new_day_acc(), {}, 0
    for n, p in enumerate(paths):
        with open(p, encoding="utf-8") as fh:
            d = json.load(fh)
        teams = [str(t) for t in (d.get("info", {}).get("TeamNames") or [])]
        for seat, team in enumerate(teams):
            per_day = harvest_samples(d["steps"], seat)
            accumulate(acc, per_day)
            team_acc = per_team.setdefault(team, new_day_acc())
            accumulate(team_acc, per_day)
            seen += 1
        print("  read %d/%d %s" % (n + 1, len(paths), "|".join(teams)), file=sys.stderr, flush=True)
    team_tables = {t: mean_table(a) for t, a in per_team.items()}
    return acc, team_tables, seen, len(paths)


def new_day_acc():
    """One accumulator per sample day; days are pre-created so lookups never miss."""
    return {day: collections.defaultdict(float) for day in SAMPLE_DAYS}


def our_side():
    from kaggle_environments import make
    acc, runs = new_day_acc(), []
    for seed in OUR_SEEDS:
        for name, payload in EXAMINERS.items():
            env = make("kaggriculture", {"episodeSteps": 720, "seed": seed})
            env.run([OUR_ENTRY, payload])
            accumulate(acc, harvest_samples(env.steps, 0))
            runs.append({"seed": seed, "examiner": name, "reward": env.state[0].get("reward"),
                         "statuses": [env.state[i].get("status") for i in (0, 1)]})
            print("  ours seed=%d %s reward=%s" % (seed, name, env.state[0].get("reward")),
                  file=sys.stderr, flush=True)
    return acc, runs


def product_of(quantity):
    if quantity.startswith("plant_"):
        return quantity[len("plant_"):]
    if quantity.startswith("animal_"):
        return ANIMAL_PRODUCT.get(quantity[len("animal_"):])
    return None


def sale_gap(orders, product, day):
    """+coins/season gap for SELL product in the band containing `day`, from the published table."""
    band = "day%d" % (min(2, day // 10) * 10)
    for row in orders.get("gap_table", []):
        if row["class"] == "SELL:%s:%s" % (product, band):
            return row["gap"], row
    return 0.0, None


def build_diff(theirs, ours, orders):
    rows = []
    for day in SAMPLE_DAYS:
        key = "day%d" % day
        t, o = theirs[key], ours[key]
        for quantity in sorted(set(t) | set(o)):
            if quantity in ("farms_sampled", "money", "quadrants"):
                continue
            tv, ov = float(t.get(quantity, 0.0)), float(o.get(quantity, 0.0))
            if tv <= 0 and ov <= 0:
                continue
            product = product_of(quantity)
            gap, order_row = (sale_gap(orders, product, day) if product else (0.0, None))
            ratio = round(tv / ov, 2) if ov > 0 else (None if tv == 0 else float("inf"))
            rows.append({"day": day, "quantity": quantity, "theirs_per_farm": round(tv, 2),
                         "ours_per_farm": round(ov, 2), "ratio_theirs_over_ours": ratio,
                         "product": product,
                         "sale_volume_gap_coins_per_season": round(gap, 1),
                         "meets_continuation_test": bool(product and tv >= 2.0 * max(ov, 0.5)
                                                         and gap >= 2000.0),
                         "orders_context": order_row})
    rows.sort(key=lambda r: (not r["meets_continuation_test"], -abs(r["sale_volume_gap_coins_per_season"])))
    qualifying = [r for r in rows if r["meets_continuation_test"]]
    return rows, qualifying


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--skip-ours", action="store_true")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    os.makedirs(RESULTS, exist_ok=True)
    with open(ORDERS, encoding="utf-8") as fh:
        orders = json.load(fh)
    tacc, team_tables, n_farms, n_files = their_side()
    ours_acc, runs = (new_day_acc(), []) if a.skip_ours else our_side()
    theirs, ours = mean_table(tacc), mean_table(ours_acc)
    rows, qualifying = build_diff(theirs, ours, orders)
    verdict = ("NOT_RUN_ON_OUR_SIDE" if a.skip_ours else
               "STRUCTURE_GAP_WORTH_BUILDING" if qualifying else "NO_FARM_STRUCTURE_GAP")
    out = {"captured_at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
           "kind": "g0_farm_structure_diff",
           "source": "python tools/top_team_farm_structure_diff.py",
           "card_id": "CARD-TOP-TEAM-FARM-STRUCTURE-DIFF-20260925",
           "provenance": {"audit_transplanted_from": "exp/win/spatial-memory-rl commit 9025dbc",
                          "order_table_transplanted_from": "exp/win/top-team-order-schedule-gap commit d3417f8",
                          "episodes_read": n_files, "their_farm_samples": n_farms,
                          "our_entry": OUR_ENTRY, "our_seeds": [OUR_SEEDS[0], OUR_SEEDS[-1]],
                          "examiners": sorted(EXAMINERS)},
           "continuation_test": "their quantity >= 2x ours AND the matching product's SELL volume "
                                "gap >= +2,000 coins/season in the band containing that day",
           "caveats": ["tile state is read at the first row of each sample day, so intra-day "
                       "harvest-and-replant cycles are invisible",
                       "the sale-volume gaps come from the previous card's bounded coin model, "
                       "whose classes are a distribution of recorded money and not settlement prices",
                       "their farms grew against their own opponent pools: geometry is comparable, "
                       "absolute cash is not"],
           "theirs": theirs, "ours": ours if not a.skip_ours else None,
           "theirs_by_team": team_tables,
           "diff_rows": rows[:60], "qualifying": qualifying[:10],
           "verdict": verdict, "our_runs": runs}
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1, ensure_ascii=False)
    print(json.dumps({"verdict": verdict,
                      "qualifying": [{k: q[k] for k in ("day", "quantity", "theirs_per_farm",
                                                        "ours_per_farm", "product",
                                                        "sale_volume_gap_coins_per_season")}
                                     for q in qualifying[:8]]}, indent=1, ensure_ascii=False))
    print("wrote", OUT)


if __name__ == "__main__":
    main()
