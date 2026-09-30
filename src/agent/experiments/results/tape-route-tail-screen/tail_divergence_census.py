"""Does the day-27 tail have any degrees of freedom at all?

Section 4.87 registered a 41-arm screen over the recorded endings, at ~1,312 games. Before buying that,
count how many distinct plans the 41 routes actually offer inside the window the router forces
(`_router:975` puts everyone on route 2 from step 648). If all 41 routes share one tail, the screen
measures nothing and the axis closes for free.

Reads the held base byte with `ast` only - the payload is never imported or executed (section 4.83
incident record). Zero engine games.
"""
import ast
import base64
import json
import zlib
from collections import Counter
from pathlib import Path

PAYLOAD = Path("D:/project/kaggriculture/.research/oss_reproduce_20260921/payloads/80b97ae30c0f.py")
WINDOWS = (("whole season", 0, 720), ("middle, day 6..27", 144, 648),
           ("forced tail, step>=648", 648, 720))
LANES = ("farmer", "hands", "market")


def tape_literal(source_text):
    """The base64 string inside the `_R108_DATA` assignment, found by parsing only."""
    for node in ast.parse(source_text).body:
        if not isinstance(node, ast.Assign):
            continue
        if "_R108_DATA" not in (ast.get_source_segment(source_text, node) or ""):
            continue
        for constant in ast.walk(node.value):
            if isinstance(constant, ast.Constant) and isinstance(constant.value, str):
                return constant.value
    raise LookupError("_R108_DATA")


def window(route, lo, hi):
    return tuple(repr(route[t]) for t in range(min(lo, len(route)), min(hi, len(route))))


def tail_order_count(route, lo, hi):
    total = 0
    for t in range(min(lo, len(route)), min(hi, len(route))):
        step = route[t]
        if isinstance(step, dict):
            total += sum(len(step.get(lane) or []) for lane in LANES)
    return total


def main():
    data = json.loads(zlib.decompress(base64.b85decode(tape_literal(PAYLOAD.read_text(encoding="utf-8")))))
    # `_ROUTES` in the byte is built as [actions[i] for i in ids], so the JSON routes are action
    # INDICES. Decoding them the same way is what lets the order counts below see real dicts.
    actions = data["actions"]
    routes = {int(k): [actions[i] for i in v] for k, v in data["routes"].items()}
    ids = sorted(routes)
    print(f"routes {len(ids)}, steps per route {len(routes[ids[0]])} (a season is 720 steps)")

    for label, lo, hi in WINDOWS:
        shapes = Counter(window(routes[i], lo, hi) for i in ids)
        print(f"  {label:<24} steps {lo}-{hi}: distinct plans among the {len(ids)} routes"
              f" = {len(shapes)}; largest family {max(shapes.values())} routes")

    forced = 2
    tails = {i: window(routes[i], 648, 720) for i in ids}
    same_as_forced = [i for i in ids if i != forced and tails[i] == tails[forced]]
    different = [i for i in ids if tails[i] != tails[forced]]
    print(f"\nthe byte ships with route {forced} forced from step 648.")
    print(f"  routes whose tail equals route {forced}'s: {len(same_as_forced)} -> {same_as_forced}")
    print(f"  routes offering a DIFFERENT tail: {len(different)}")
    orders = {i: tail_order_count(routes[i], 648, 720) for i in different}
    if orders:
        idle = [i for i, n in orders.items() if n == 0]
        print(f"  orders fired in the tail per alternative route:"
              f" min {min(orders.values())} max {max(orders.values())}; idle (0 orders): {idle}")
        counts = Counter(orders.values())
        print(f"  distribution of tail activity: {dict(sorted(counts.items()))}")


if __name__ == "__main__":
    main()
