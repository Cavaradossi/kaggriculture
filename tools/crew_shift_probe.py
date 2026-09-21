"""Why did one extra hand cost 25,605 coins on a seed where it planted a single tile?

The candidate explanation is in `_spawn_hand` (kaggriculture.py:533): a hand is placed on the first
shed-access tile with the fewest occupants, so the tile a hand starts on depends on who is already
standing there. A tape records field verbs by position - PLANT, WATER and HARVEST act on whatever tile
the unit is on - so if one more hire shifts where the plan's own hands spawn, every recorded move
sequence after it lands on different ground, and the plan stops matching the map it was recorded on.

This compares the two seasons hand by hand. If the parent's hand positions diverge from the arm's at
the first step after the hire, the cost is crew displacement, not the new tile.
"""
import pathlib
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from kaggle_environments import make  # noqa: E402

from tools.quadrant_chain_arm import build  # noqa: E402

ENTRY = ROOT / "main.py"
OPPONENT = ROOT / "tests/fixtures/opponents/king-buy30-sell25/main.py"
ROW = 300
SEED = 6298


def trajectory(entry, seed):
    env = make("kaggriculture", configuration={"seed": seed, "episodeSteps": 720})
    env.run([str(entry), str(OPPONENT)])
    steps = env.steps
    return [[list(position) for position in steps[step][0]["observation"]["farms"][0]["hands"]]
            for step in range(len(steps))]


workspace = pathlib.Path(tempfile.mkdtemp(prefix="crew_shift_"))
try:
    arm, _crowded, _padded = build(ENTRY, workspace, ROW, OPPONENT, SEED)
    parent = trajectory(ENTRY, SEED)
    chain = trajectory(arm, SEED)
    first_difference = None
    for step in range(ROW, len(parent)):
        if parent[step] != chain[step]:
            first_difference = step
            break
    print("seed %d first step where the crew layout differs: %s" % (SEED, first_difference))
    if first_difference is not None:
        for step in (first_difference, first_difference + 1, first_difference + 50):
            if step < len(parent):
                print(" step %d parent %s" % (step, parent[step][:8]))
                print("          chain  %s" % (chain[step][:8],))
    counts_parent = {len(day) for day in parent if day}
    counts_chain = {len(day) for day in chain if day}
    print("hands in play per day, parent %s, chain %s" % (sorted(counts_parent), sorted(counts_chain)))
finally:
    import shutil
    shutil.rmtree(workspace, ignore_errors=True)
