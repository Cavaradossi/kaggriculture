"""Build arm D: buy the milk animal, not the wool animal, with the tape's own money.

The coin ledger on one of our own seasons against pipe18 (seed 8300, reproduces to the
coin) says the loss is milk units, not price: 245 sold at 201-237 against their 323 at
the same prices, worth 17,263. Both farms bought 17 animals for about the same money,
but they bought 12 cows and we bought 8 cows, 3 geese and 6 sheep. Per animal bought, a
cow returned 5,919, a goose 1,462 and a sheep 911.

A sheep and a cow need the same PASTURE tile, so switching the six sheep orders and the
six matching placements to cows costs no money, no structure work and no walking - only a
different animal name in the rows the shipped plan already issues. Goose is left alone
here because it lives in a COOP and the switch would need the build rows too.

Run: python .research/herd_stocking_plan/build_arm_d.py
"""
import ast
import pathlib

HERE = pathlib.Path(__file__).resolve().parent
SOURCE = HERE / "candidate" / "control_main.py"
TARGET = HERE / "candidate" / "sheep_to_cow_main.py"

OVERLAY = '''
# ------------------------------------------------------------------ animal mix
# The engine prices milk at several times wool and pays it every second day, and a cow
# stands on the same PASTURE tile a sheep does. Wherever this plan is about to spend on
# or move a sheep, it spends on or moves a cow instead; nothing else changes.

MILK_ANIMAL = "COW"
WOOL_ANIMAL = "SHEEP"


def prefer_milk(action):
    """Rewrite the sheep in this turn's plan into a cow, in place."""
    workers = [action.get("farmer") or ["PASS"], *(action.get("hands") or [])]
    for worker in workers:
        if len(worker) > 1 and worker[1] == WOOL_ANIMAL and worker[0] in ("PLACE", "PICKUP", "DROP"):
            worker[1] = MILK_ANIMAL
    for order in action.get("market") or []:
        if len(order) > 1 and order[0] == "BUY_ANIMAL" and order[1] == WOOL_ANIMAL:
            order[1] = MILK_ANIMAL
    return action


'''

HOOK = """        repair_weeds(action, view, state, step)"""

ARM_HOOK = """        repair_weeds(action, view, state, step)
        prefer_milk(action)"""

REPORT = ""

DOCSTRING_HEAD = '"""Shop plans with small, observation-based repairs. Python standard library only.'


def main():
    text = SOURCE.read_text(encoding="utf-8")
    anchor = text.index("def liquidate(view):")
    text = text[:anchor] + OVERLAY.strip("\n") + "\n\n\n" + text[anchor:]
    assert HOOK in text
    text = text.replace(HOOK, ARM_HOOK, 1)
    TARGET.write_text(text, encoding="utf-8")
    ast.parse(text)
    print("wrote %s: %d lines, prefer_milk hook %s"
          % (TARGET.name, len(text.splitlines()), "prefer_milk(action)" in text))


if __name__ == "__main__":
    main()
