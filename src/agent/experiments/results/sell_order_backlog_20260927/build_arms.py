"""Build the sell-backlog arms out of the shipped entry.

Three arms, one mechanism (only sell what the shed can deliver, then try again):

  cap       clamp every SELL to available shed stock, drop the rest
  retry     cap and carry the shortfall per item, re-issue it on later turns
  no_early  cap and retry, and stop pulling planned sales one turn early, because
            that pull is one way the plan promises stock that has not reached the shed

Run: python .research/sell_order_backlog/build_arms.py
"""
import ast
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent
ARM_DIR = ROOT / "candidate"
SOURCE = (ROOT / ".." / "herd_stocking_plan" / "candidate" / "control_main.py").resolve()

OVERLAY = '''
# ------------------------------------------------------------------ sell what is there
# The engine commits a sale one unit at a time and abandons the whole order at the first
# unit the shed cannot deliver, so asking for more than the shed holds loses both the
# units that were there and the order's place in the queue. A unit still carried in a
# worker's backpack cannot be sold at all: the backpack only reaches the shed at dusk.

BACKLOG_MODE = "retry"
BACKLOG_ITEM_LIMIT = 60
SALE_PULL_EARLY = True


def sellable_now(action, view, state):
    """Rewrite this turn's sell rows so every one of them can actually be filled.

    Returns the rows in order, each no larger than the shed stock left for that item,
    and re-issues anything a previous turn had to leave behind while slots remain free.
    """
    # The engine commits this turn's market orders after it has applied this turn's
    # worker actions, so what the shed can deliver includes what the workers are about to
    # drop into it. Capping by the start-of-turn shed destroys valid sales instead.
    available = {item: int(quantity) for item, quantity in projected_shed(action, view).items()}
    kept = []
    for order in action["market"]:
        if not order or order[0] != "SELL" or len(order) < 3 or order[1] not in PRODUCTS:
            kept.append(order)
            continue
        item = order[1]
        asked = max(0, int(order[2]))
        deliverable = min(asked, max(0, available.get(item, 0)))
        available[item] = max(0, available.get(item, 0)) - deliverable
        if deliverable > 0:
            kept.append([order[0], item, deliverable])
        leftover = asked - deliverable
        if leftover > 0 and BACKLOG_MODE == "retry":
            state.sell_backlog[item] = min(BACKLOG_ITEM_LIMIT,
                                           state.sell_backlog.get(item, 0) + leftover)
    if BACKLOG_MODE != "retry":
        state.sell_backlog = {}
        action["market"] = kept
        return
    for item in PRODUCTS:
        if len(kept) >= MAX_ORDERS:
            break
        waiting = state.sell_backlog.get(item, 0)
        deliverable = min(waiting, max(0, available.get(item, 0)))
        if deliverable <= 0:
            continue
        kept.append(["SELL", item, deliverable])
        state.sell_backlog[item] = waiting - deliverable
        available[item] -= deliverable
    # A sale pulled forward one turn is subtracted from next turn's plan. If this turn
    # only delivered part of it, subtracting the whole promise next turn would destroy
    # a sale the shed can still make.
    if state.advanced_sales:
        delivered = {}
        for order in kept:
            if order and order[0] == "SELL" and len(order) > 2:
                delivered[order[1]] = delivered.get(order[1], 0) + int(order[2])
        state.advanced_sales = {
            item: min(quantity, delivered.get(item, 0))
            for item, quantity in state.advanced_sales.items() if delivered.get(item, 0) > 0}
    action["market"] = kept


'''

STATE_FIELD = "        self.advanced_sales = {}"
ARM_STATE_FIELD = """        self.advanced_sales = {}
        self.sell_backlog = {}"""

HOOK = "        action[\"market\"] = action[\"market\"][:MAX_ORDERS]"
ARM_HOOK = "        sellable_now(action, view, state)\n" + HOOK

EARLY_PULL_ON = "    if next_step > LAST_STEP or next_step % 72 == 0 or step % 4 == 0:"
EARLY_PULL_OFF = ("    if (not SALE_PULL_EARLY) or next_step > LAST_STEP "
                  "or next_step % 72 == 0 or step % 4 == 0:")


MODES = {"cap": "cap", "retry": "retry", "no_early": "retry"}


def build(mode, text):
    body = text
    body = body.replace("def liquidate(view):", OVERLAY.strip("\n") + "\n\ndef liquidate(view):", 1)
    assert text.count(STATE_FIELD) == 1 and text.count(HOOK) == 1
    assert text.count(OVERLAY.strip(chr(10))) == 0
    body = body.replace(STATE_FIELD, ARM_STATE_FIELD, 1)
    body = body.replace(HOOK, ARM_HOOK, 1)
    body = body.replace('BACKLOG_MODE = "retry"', 'BACKLOG_MODE = "%s"' % MODES[mode], 1)
    for marker in (ARM_STATE_FIELD, ARM_HOOK, 'BACKLOG_MODE = "%s"' % MODES[mode]):
        assert marker in body, marker
    if mode == "no_early":
        assert EARLY_PULL_ON in body
        body = body.replace('SALE_PULL_EARLY = True', 'SALE_PULL_EARLY = False', 1)
        body = body.replace(EARLY_PULL_ON, EARLY_PULL_OFF, 1)
        assert EARLY_PULL_OFF in body
    return body


def main():
    ARM_DIR.mkdir(parents=True, exist_ok=True)
    text = SOURCE.read_text(encoding="utf-8")
    for mode in MODES:
        target = ARM_DIR / ("%s_main.py" % mode)
        body = build(mode, text)
        ast.parse(body)
        target.write_text(body, encoding="utf-8")
        print("wrote %-16s %d lines" % (target.name, len(body.splitlines())))


if __name__ == "__main__":
    main()
