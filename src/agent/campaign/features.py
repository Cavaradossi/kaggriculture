"""Cheap day-boundary features shared by campaign oracles and distilled trees."""


def features(state, opp_money=None):
    herd = 0
    uncared = 0
    unfed = 0
    dying = 0
    mature = 0
    planted = 0
    for row in state.farm.get("tiles", []) or []:
        for tile in row:
            if not isinstance(tile, dict):
                continue
            kind = tile.get("kind")
            if kind == "PLANT":
                planted += 1
                if int(tile.get("consecutive_unwatered", 0) or 0) >= 1:
                    dying += 1
                if int(tile.get("yield_units", 0) or 0) > 0:
                    mature += 1
            elif kind in ("COOP", "PASTURE") and tile.get("animal"):
                herd += 1
                if not tile.get("cared_today", False):
                    uncared += 1
                if int(tile.get("consecutive_unfed", 0) or 0) >= 1:
                    unfed += 1
    money = float(state.money())
    opp = 0.0 if opp_money is None else float(opp_money)
    inv = (state.market or {}).get("inventory") or {}
    feat = {
        "day": int(state.day),
        "hour": int(state.hour),
        "cash": money,
        "opp_money": opp,
        "lead": money - opp,
        "crew": 1 + int(state.hand_count()),
        "land": len(state.farm.get("unlocked_quadrants", ["NW"]) or ["NW"]),
        "herd": herd,
        "uncared": uncared,
        "unfed": unfed,
        "planted": planted,
        "dying": dying,
        "mature": mature,
        "wheat": int(state.crop_count("WHEAT")),
        "melon": int(state.crop_count("MELON")),
        "strawberry": int(state.crop_count("STRAWBERRY")),
        "carrot": int(state.crop_count("CARROT")),
        "tomato": int(state.crop_count("TOMATO")),
        "shed_units": sum(int(v or 0) for v in (state.shed() or {}).values()),
    }
    for item in ("WHEAT", "STRAWBERRY", "MELON", "FERTILIZER", "MILK", "WOOL"):
        feat["ratio_%s" % item.lower()] = float(state.price_ratio(item))
        feat["inv_%s" % item.lower()] = float(inv.get(item, 0) or 0)
    feat["shops"] = len(state.unlocked_shops())
    return feat
