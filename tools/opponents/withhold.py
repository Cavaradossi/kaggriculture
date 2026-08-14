"""Experiment opponent: hold all sales until day-28 liquidation."""


def agent(obs, config):
    day = int((obs or {}).get("day", 0) or 0)
    if day < 28:
        return {"farmer": ["PASS"], "hands": [], "market": []}
    private = (obs or {}).get("private") or {}
    shed = private.get("shed") or {}
    market = []
    for item, n in shed.items():
        n = int(n or 0)
        if n > 0 and item not in ("COW", "SHEEP", "GOOSE"):
            market.append(["SELL", item, n])
        if len(market) >= 10:
            break
    return {"farmer": ["PASS"], "hands": [], "market": market}
