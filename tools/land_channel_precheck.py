"""Does the shipped tape finish buying the land it asks for, and is any refused purchase re-askable?

The engine caps paid land at three quadrants (`LAND_PRICES = [1000, 2000, 4000]`) and refuses a purchase
silently at the instant cash falls short (`kaggriculture.py:712-718` returns without a trace). So a tape
that asks early can lose a quadrant outright, and retiming that ask would be worth a whole quadrant.
This reads the parent's own seasons and answers three things before any candidate is built:

  how many BUY_LAND calls reached the engine, and how many moved money;
  which quadrants the season ends with, out of the three for sale;
  for each refusal, whether cash ever later reached that price inside the same season.
"""
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from kaggle_environments import make  # noqa: E402

from tools.market_cash_recorder import recording  # noqa: E402

OPPONENT = ROOT / "tests/fixtures/opponents/king-buy30-sell25/main.py"
ENTRY = ROOT / "main.py"
SEEDS = [6296, 6297, 6298, 6299]  # already consumed, exploratory
PAID_QUADRANTS = 3


def one(seed):
    with recording() as rows:
        env = make("kaggriculture", configuration={"seed": seed, "episodeSteps": 720})
        env.run([str(ENTRY), str(OPPONENT)])
    land = [row for row in rows if row[2] == "BUY_LAND" and row[1] == 0]
    steps = env.steps
    final = steps[-1][0]["observation"]["farms"][0]
    cash_after = {}
    for step in range(1, len(steps)):
        cash_after[step] = float(steps[step][0]["observation"]["farms"][0]["money"])
    refused = [row for row in land if not row[5]]
    # A refusal only matters if the tape asks again, or if cash later cleared the price. Both are
    # reported rather than judged here: the ladder is 1000, 2000 then 4000 for the three paid ones.
    after_refusal = [max(cash_after[step] for step in cash_after if step >= row[0])
                     for row in refused]
    return {"seed": seed,
            "land_calls_reaching_the_engine": len(land),
            "committed": sum(1 for row in land if row[5]),
            "refused": len(refused),
            "refused_steps": [row[0] for row in refused][:8],
            "quadrants_at_end": sorted(final["unlocked_quadrants"]),
            "paid_quadrants_out_of_three": len(final["unlocked_quadrants"]) - 1,
            "terminal_cash": float(steps[-1][0].reward),
            "peak_cash_after_each_refusal": after_refusal[:8],
            "terminal_cash": float(steps[-1][0].reward)}


for seed in SEEDS:
    print(one(seed))
