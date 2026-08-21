#!/usr/bin/env python3
"""Parse tetsuya (frozen champion) replays across all 8 Falsify seeds to build
a behavioral baseline: land crop-mix, animal counts, fertilizer state, sales
timing. Pure JSON parsing, no engine sim. Subject to edit per diagnosis.
"""
from __future__ import annotations
import json, os

ROOT = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(ROOT, "src/agent/experiments/results/oracle_above_frontier/falsify_yarn14_vs_tetsuya8.json")
OUT = os.path.join(ROOT, "src/agent/experiments/results/oracle_above_frontier/tetsuya_baseline.json")

CROPS = ("WHEAT", "CARROT", "TOMATO", "STRAWBERRY", "MELON")
ANIMALS = ("COW", "GOOSE", "SHEEP")


def analyze(seed, game):
    rp = game["replay_path"]
    player = int(game["replay_seat"])
    d = json.load(open(rp))
    rec = {"seed": seed, "days": []}
    last = -1
    for step in d["steps"]:
        st = step[player]
        obs = st.get("observation") or {}
        day = int(obs.get("day", 0))
        hour = int(obs.get("hour", 0))
        if day != last:
            last = day
            farms = obs.get("farms")
            f = farms[player]
            money = float(f.get("money", 0))
            tiles = f.get("tiles") or []
            by_crop = {c: 0 for c in CROPS}
            animal_cnt = {a: 0 for a in ANIMALS}
            fert_tiles = 0
            yield_units = 0
            flat_tiles = []
            for row in tiles:
                if isinstance(row, list):
                    flat_tiles.extend(row)
                else:
                    flat_tiles.append(row)
            for t in flat_tiles:
                if not isinstance(t, dict):
                    continue
                crop = t.get("crop")
                kind = t.get("kind")
                if crop in CROPS:
                    by_crop[crop] += 1
                elif crop in ANIMALS or kind == "ANIMAL":
                    sp = crop if crop in ANIMALS else "?"
                    animal_cnt[sp] = animal_cnt.get(sp, 0) + 1
                if int(t.get("fertilized_until_day", 0) or 0) >= day:
                    fert_tiles += 1
                yield_units += int(t.get("yield_units", 0) or 0)
            priv = obs.get("private") or {}
            shed = priv.get("shed") or {}
            fert_shed = shed.get("FERTILIZER", 0)
            rec["days"].append({
                "day": day,
                "money": round(money, 0),
                "tiles_total": len(tiles),
                "by_crop": by_crop,
                "animals": animal_cnt,
                "fert_tiles": fert_tiles,
                "fert_shed": fert_shed,
                "yield": yield_units,
            })
    mkt = {}
    for step in d["steps"]:
        st = step[player]
        obs = st.get("observation") or {}
        day = int(obs.get("day", 0))
        act = st.get("action") or {}
        m = act.get("market") or []
        agg = mkt.setdefault(day, {})
        for row in m:
            if not isinstance(row, list) or len(row) < 3:
                continue
            op, prod, qty = row[0], row[1], row[2]
            key = "%s_%s" % (op, prod)
            agg[key] = agg.get(key, 0) + int(qty)
    for dd in rec["days"]:
        dd["market"] = mkt.get(dd["day"], {})
    return rec


def main():
    src = json.load(open(SRC))
    games = {g["replay_seed"]: g for g in src["games"]}
    out = {}
    for seed, g in games.items():
        out[str(seed)] = analyze(seed, g)
        print("parsed seed", seed, "days", len(out[str(seed)]["days"]))
    with open(OUT, "w") as fh:
        json.dump(out, fh, indent=1)
    print("WROTE", OUT)


if __name__ == "__main__":
    raise SystemExit(main())
