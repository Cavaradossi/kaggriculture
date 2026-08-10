"""Per-day diagnostic trace of a full episode.

Prints, for each day: cash, unlocked quadrants, actor count, tiles by crop,
weeds, shed occupancy, backpack load, and the market price of each product we
sell. Used to locate value leaks (unsold harvest, WEED deaths, glutted market,
day-end shed overflow) instead of guessing at parameters.

Usage: .venv/bin/python tools/trace_episode.py [seed]
"""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from kaggle_environments import make  # noqa: E402

SELL = ["WHEAT", "CARROT", "TOMATO", "STRAWBERRY", "MELON"]


def main():
    seed = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    env = make("kaggriculture", configuration={"seed": seed}, debug=False)
    env.run(["main.py", "pass"])

    print(f"{'day':>3} {'cash':>8} {'quad':>4} {'act':>3} "
          f"{'wheat':>5} {'carr':>4} {'tom':>4} {'straw':>5} {'melon':>5} "
          f"{'free':>4} {'weed':>4} {'shed':>4} {'pack':>4}   prices")
    prev_cash = None
    for step in range(12, len(env.steps), 24):
        obs = env.steps[step][0].observation
        farm = obs["farms"][0]
        tiles = farm["tiles"]
        counts = {c: 0 for c in SELL}
        weed = free = 0
        for row in tiles:
            for t in row:
                if t is None:
                    free += 1
                elif isinstance(t, dict):
                    if t.get("kind") == "PLANT":
                        counts[t["crop"]] = counts.get(t["crop"], 0) + 1
                    elif t.get("kind") == "WEED":
                        weed += 1
        priv = obs["private"]
        shed = sum(priv["shed"].values())
        pack = sum(sum(i.values()) for i in priv["inventories"])
        prices = " ".join(f"{c[:2]}{obs['market']['prices'][c]:>4}" for c in SELL)
        cash = farm["money"]
        delta = "" if prev_cash is None else f"({cash - prev_cash:+.0f})"
        prev_cash = cash
        print(f"{obs['day']:>3} {cash:>8.0f} {len(farm['unlocked_quadrants']):>4} "
              f"{1 + len(farm['hands']):>3} "
              f"{counts['WHEAT']:>5} {counts['CARROT']:>4} {counts['TOMATO']:>4} "
              f"{counts['STRAWBERRY']:>5} {counts['MELON']:>5} "
              f"{free:>4} {weed:>4} {shed:>4} {pack:>4}   {prices} {delta}")

    print("\nfinal reward:", env.steps[-1][0].reward, env.steps[-1][1].reward)
    mkt = env.steps[-1][0].observation["market"]["inventory"]
    print("market inventory delta from I0 (units we dumped):")
    for c in SELL + ["EGG"]:
        print(f"  {c:11} {mkt[c] - 10000:+6}")


if __name__ == "__main__":
    main()
