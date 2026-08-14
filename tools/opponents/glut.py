"""Experiment opponent: dump every sellable shed unit every turn."""
BASE = ("WHEAT", "CARROT", "TOMATO", "STRAWBERRY", "MELON",
        "EGG", "MILK", "WOOL", "FERTILIZER")


def agent(obs, config):
    private = (obs or {}).get("private") or {}
    shed = private.get("shed") or {}
    market = []
    for item in BASE:
        n = int(shed.get(item, 0) or 0)
        if n > 0:
            market.append(["SELL", item, n])
        if len(market) >= 10:
            break
    return {"farmer": ["PASS"], "hands": [], "market": market}
