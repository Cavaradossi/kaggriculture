"""Find the first step where a replayed trace diverges from the truth the recording carries.

Diagnostic for decompose_channels.py: the replay must reproduce the recorded season turn by turn before
any comparison between simulator and engine means anything. This walks the recorded cash for both seats
against the cash of a replay that feeds the trace's own actions back in, and reports the first steps
where they part, with the two action lines at that step.

    python first_divergence.py --seed 8801
"""
from __future__ import annotations

import argparse
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parents[4]
for path in (REPO / "tools", REPO / "tools" / "fastsim"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

import ceiling as C                                      # noqa: E402
import record_seasons as R                               # noqa: E402


def decode_line(line: str, keep_empty_orders: bool) -> dict:
    units, orders = C.decode(line)
    market = []
    for op, item, count in orders:
        name = C.E.MOPS[int(op)] if int(op) < len(C.E.MOPS) else "NONE"
        if name == "NONE":
            if keep_empty_orders:
                market.append([])
            continue
        if name in ("HIRE", "BUY_LAND"):
            market.append([name])
            continue
        item_name = C.E.ITEMS[int(item)] if int(item) < len(C.E.ITEMS) else "WHEAT"
        market.append([name, item_name, int(count)])
    def unit_triple(triple):
        op, arg, count = int(triple[0]), int(triple[1]), int(triple[2])
        name = C.E.OPS[op] if op < len(C.E.OPS) else "PASS"
        if name in C.UNIT_OPS_WITH_ITEM and arg < len(C.E.ITEMS):
            return [name, C.E.ITEMS[arg], count]
        return [name]
    return {"farmer": unit_triple(units[0]) if units else ["PASS"],
            "hands": [unit_triple(triple) for triple in units[1:]],
            "market": market}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--seed", type=int, default=8801)
    parser.add_argument("--keep-empty-orders", action="store_true")
    args = parser.parse_args()
    from kaggle_environments import make
    import contextlib
    import io

    text = (R.BULK / f"ref_{args.seed}.txt").read_text(encoding="utf-8")
    header, turns, tail = C.split_trace(text)
    truth = [[float(value) for value in row.split()[:2]] for row in tail[1:]]
    truth_inventory_row = [[int(value) for value in row.split()[2:]] for row in tail[1:]]
    ours = [decode_line(line, args.keep_empty_orders) for line in turns[0::2]]
    theirs = [decode_line(line, args.keep_empty_orders) for line in turns[1::2]]

    def scripted(stream):
        state = {"index": 0}

        def agent(observation, configuration=None):
            index = state["index"]
            state["index"] += 1
            return stream[index] if index < len(stream) else {"farmer": ["PASS"], "hands": [],
                                                              "market": []}
        agent.state = state
        return agent

    our_agent, rival_agent = scripted(ours), scripted(theirs)
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        env = make("kaggriculture", configuration={"episodeSteps": 720, "seed": int(args.seed)},
                   debug=False)
        env.run([our_agent, rival_agent])
    steps = env.steps
    print(json_line({"seed": args.seed, "keep_empty_orders": args.keep_empty_orders,
                     "steps": len(steps), "truth_rows": len(truth),
                     "calls": [our_agent.state["index"], rival_agent.state["index"]]}))
    shown = 0
    for index in range(1, len(steps)):
        replayed_money = [float(steps[index][seat]["observation"]["farms"][seat]["money"])
                          for seat in (0, 1)]
        replayed_inventory = [int(value) for value in
                              steps[index][0]["observation"]["market"]["inventory"].values()]
        truth_row = truth[index] if index < len(truth) else truth[-1]
        truth_inventory = truth_inventory_row[index] if index < len(truth_inventory_row) else []
        money_parted = any(abs(replayed_money[seat] - truth_row[seat]) > 0.5 for seat in (0, 1))
        inventory_parted = replayed_inventory != truth_inventory
        if money_parted or inventory_parted:
            print(json_line({
                "row": index, "day": steps[index][0]["observation"].get("day"),
                "hour": steps[index][0]["observation"].get("hour"),
                "why": "money" if money_parted else "inventory",
                "truth_money": truth_row, "replayed_money": replayed_money,
                "truth_inventory": truth_inventory, "replayed_inventory": replayed_inventory,
                "replayed_action": steps[index][0].get("action"),
                "our_line": turns[2 * (index - 1)] if index - 1 < len(turns) // 2 else None,
                "errors": [steps[index][seat].get("error") for seat in (0, 1)]}))
            shown += 1
            if shown >= 3:
                break
    if not shown:
        print(json_line({"no_divergence": True, "final": [steps[-1][s]["observation"]["farms"][s]["money"]
                                                           for s in (0, 1)], "recorded": truth[-1]}))
    return 0


def json_line(payload: dict) -> None:
    import json
    print(json.dumps(payload, ensure_ascii=False, default=str)[:700], flush=True)


if __name__ == "__main__":
    sys.exit(main())
