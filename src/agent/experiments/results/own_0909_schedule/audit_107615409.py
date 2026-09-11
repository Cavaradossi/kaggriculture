"""One-shot audit of public episode 107615409. Offline raw replay only."""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

PATH = Path(r"D:\project\kaggriculture\replay\submissions\56146840\episodes\episode-107615409-replay.json")
OUR = 0


def farm(obs, seat):
    farms = (obs or {}).get("farms") or []
    return farms[seat] if seat < len(farms) else {}


def animals(farm_obj):
    rows = []
    for r, row in enumerate(farm_obj.get("tiles") or []):
        for c, tile in enumerate(row or []):
            if not isinstance(tile, dict):
                continue
            if tile.get("kind") in ("PASTURE", "COOP", "ANIMAL") and tile.get("animal"):
                rows.append({
                    "rc": (r, c),
                    "kind": tile.get("kind"),
                    "animal": tile.get("animal"),
                    "fed_today": tile.get("fed_today"),
                    "cared_today": tile.get("cared_today"),
                    "consecutive_unfed": tile.get("consecutive_unfed"),
                    "yield_units": tile.get("yield_units"),
                })
    return rows


def unit_xy(unit):
    if not isinstance(unit, dict):
        return None
    loc = unit.get("location") or unit.get("pos")
    if isinstance(loc, (list, tuple)) and len(loc) >= 2:
        return (loc[0], loc[1])
    if "row" in unit or "x" in unit:
        return (unit.get("row", unit.get("x")), unit.get("col", unit.get("y")))
    return unit.get("position")


def inv_units(inv):
    if not isinstance(inv, dict):
        return {}
    return {k: int(v or 0) for k, v in inv.items() if int(v or 0)}


def summarize_action(action):
    if not isinstance(action, dict):
        return {"farmer": None, "hands_n": 0, "hand_ops": [], "market": []}
    farmer = action.get("farmer")
    hands = action.get("hands") or []
    market = [list(o) for o in (action.get("market") or []) if isinstance(o, list)]
    hand_ops = []
    for h in hands:
        if isinstance(h, list) and h:
            hand_ops.append(h[0])
    return {
        "farmer": farmer,
        "hands_n": len(hands),
        "hand_ops": hand_ops,
        "market": market,
        "hire_n": sum(1 for o in market if o and o[0] == "HIRE"),
    }


def main():
    replay = json.loads(PATH.read_text(encoding="utf-8"))
    steps = replay["steps"]
    print("teams", replay.get("info", {}).get("TeamNames"))
    print("rewards", replay.get("rewards"))
    print("n_steps", len(steps))

    prev_hands = [None, None]
    prev_money = [None, None]
    prev_animals = [None, None]
    pass_run = 0
    events = []

    for i, row in enumerate(steps):
        obs = row[OUR].get("observation") or {}
        day = obs.get("day")
        hour = obs.get("hour")
        step = obs.get("step", i)
        snaps = []
        for seat in (0, 1):
            f = farm(row[seat].get("observation") or {}, seat)
            act = summarize_action(row[seat].get("action"))
            an = animals(f)
            hands_obs = f.get("hands") or []
            farmer = f.get("farmer")
            priv = (row[seat].get("observation") or {}).get("private") or {}
            shed = inv_units(priv.get("shed") or {})
            invs = priv.get("inventories") or []
            farmer_inv = inv_units(invs[0] if invs else {})
            snaps.append({
                "money": f.get("money"),
                "hires_today": f.get("hires_today"),
                "hands_obs": len(hands_obs) if isinstance(hands_obs, list) else hands_obs,
                "animals_n": len(an),
                "animals": an,
                "farmer_xy": farmer if isinstance(farmer, list) else unit_xy(farmer or {}),
                "farmer_inv": farmer_inv,
                "shed": shed,
                "act": act,
            })
        hire_fail = []
        for seat in (0, 1):
            if snaps[seat]["act"]["hire_n"] and prev_hands[seat] is not None:
                # new hand appears next step; record cash now
                hire_fail.append((seat, snaps[seat]["act"]["hire_n"], snaps[seat]["money"]))
        farmer_op = snaps[OUR]["act"]["farmer"]
        op0 = farmer_op[0] if isinstance(farmer_op, list) and farmer_op else None
        if op0 == "PASS":
            pass_run += 1
        else:
            if pass_run >= 3:
                events.append({"kind": "pass_run_end", "step": i - 1, "len": pass_run})
            pass_run = 0
        if prev_animals[OUR] is not None and snaps[OUR]["animals_n"] < prev_animals[OUR]:
            events.append({
                "kind": "animals_lost",
                "step": i,
                "day": day,
                "hour": hour,
                "before": prev_animals[OUR],
                "after": snaps[OUR]["animals_n"],
                "ours": snaps[OUR]["animals"],
                "opp_n": snaps[1]["animals_n"],
            })
        if i in {0, 1, 12, 23, 24, 25, 26, 27, 32, 33, 34, 47, 48, 49, 71, 72, 143, 144} or (
            snaps[OUR]["act"]["hire_n"] and i <= 80
        ) or (snaps[1]["act"]["hire_n"] and i <= 80) or (
            i <= 50 and op0 in {"FEED", "PICKUP", "HIRE"}
        ):
            print(
                json.dumps({
                    "i": i,
                    "obs_step": step,
                    "day": day,
                    "hour": hour,
                    "our": {
                        "money": snaps[OUR]["money"],
                        "hires_today": snaps[OUR]["hires_today"],
                        "hands_obs": snaps[OUR]["hands_obs"],
                        "farmer": snaps[OUR]["act"]["farmer"],
                        "farmer_xy": snaps[OUR]["farmer_xy"],
                        "farmer_inv": snaps[OUR]["farmer_inv"],
                        "hand_ops": snaps[OUR]["act"]["hand_ops"],
                        "market": snaps[OUR]["act"]["market"][:8],
                        "hire_n": snaps[OUR]["act"]["hire_n"],
                        "animals_n": snaps[OUR]["animals_n"],
                        "animals": snaps[OUR]["animals"],
                        "shed_wheat": snaps[OUR]["shed"].get("WHEAT", 0),
                        "shed": {k: v for k, v in snaps[OUR]["shed"].items() if v},
                    },
                    "opp": {
                        "money": snaps[1]["money"],
                        "hires_today": snaps[1]["hires_today"],
                        "hands_obs": snaps[1]["hands_obs"],
                        "farmer": snaps[1]["act"]["farmer"],
                        "hire_n": snaps[1]["act"]["hire_n"],
                        "market_head": snaps[1]["act"]["market"][:6],
                        "animals_n": snaps[1]["animals_n"],
                        "animals": snaps[1]["animals"],
                    },
                }, ensure_ascii=True)
            )
        prev_hands = [snaps[0]["hands_obs"], snaps[1]["hands_obs"]]
        prev_money = [snaps[0]["money"], snaps[1]["money"]]
        prev_animals = [snaps[0]["animals_n"], snaps[1]["animals_n"]]

    print("EVENTS", json.dumps(events, ensure_ascii=True))
    hires = []
    feeds = []
    for i, row in enumerate(steps[:80]):
        for seat in (0, 1):
            act = row[seat].get("action") or {}
            market = act.get("market") or []
            hire_n = sum(1 for o in market if isinstance(o, list) and o and o[0] == "HIRE")
            if hire_n:
                f = farm(row[seat].get("observation") or {}, seat)
                hires.append({
                    "i": i,
                    "seat": seat,
                    "hire_n": hire_n,
                    "money": f.get("money"),
                    "hires_today": f.get("hires_today"),
                    "hands": len(f.get("hands") or []),
                    "market": [list(o) for o in market if isinstance(o, list)][:8],
                })
            farmer = act.get("farmer") or []
            if isinstance(farmer, list) and farmer and farmer[0] == "FEED":
                feeds.append({"i": i, "seat": seat, "who": "farmer", "cmd": farmer})
            for h in act.get("hands") or []:
                if isinstance(h, list) and h and h[0] == "FEED":
                    feeds.append({"i": i, "seat": seat, "who": "hand", "cmd": h})
    print("HIRES", json.dumps(hires, ensure_ascii=True))
    print("FEEDS_0_80", json.dumps(feeds, ensure_ascii=True))
    # first cash split of >= 500
    prev = None
    for i, row in enumerate(steps):
        m0 = farm(row[0].get("observation") or {}, 0).get("money")
        m1 = farm(row[1].get("observation") or {}, 1).get("money")
        if m0 is None or m1 is None:
            continue
        gap = abs(float(m0) - float(m1))
        if gap >= 500 and (prev is None or abs(float(prev[0]) - float(prev[1])) < 500):
            obs = row[0].get("observation") or {}
            print("FIRST_GAP500", i, "day", obs.get("day"), "hour", obs.get("hour"), "money", m0, m1)
            break
        prev = (m0, m1)


if __name__ == "__main__":
    main()
