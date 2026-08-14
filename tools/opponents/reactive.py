"""Experiment opponent: sell when the quote is healthy, else hold."""
BASE = {
    "WHEAT": 25, "CARROT": 35, "TOMATO": 60, "STRAWBERRY": 120, "MELON": 250,
    "EGG": 50, "MILK": 160, "WOOL": 200, "FERTILIZER": 100,
}


def agent(obs, config):
    obs = obs or {}
    day = int(obs.get("day", 0) or 0)
    prices = ((obs.get("market") or {}).get("prices")) or {}
    shed = ((obs.get("private") or {}).get("shed")) or {}
    market = []
    for item, base in BASE.items():
        n = int(shed.get(item, 0) or 0)
        if n <= 0:
            continue
        price = float(prices.get(item) or 0)
        if day >= 28 or (base > 0 and price >= 0.85 * base):
            market.append(["SELL", item, min(n, 16)])
        if len(market) >= 10:
            break
    return {"farmer": ["PASS"], "hands": [], "market": market}
