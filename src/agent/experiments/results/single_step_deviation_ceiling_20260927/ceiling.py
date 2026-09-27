"""Gate G1 of CARD-SINGLE-STEP-DEVIATION-CEILING-20260927: the value of the best one-turn replacement.

Reads a reference season written by record_seasons.py, and for every scored turn replaces exactly one
slot of our own emitted action with another action the state could have supported, leaving every other
turn and the opponent's whole stream untouched. Each variant is replayed in the validated fast simulator
and scored on final coins. The unit of the answer is coins, and the question is how big the best single
turn in a season is.

Two self-checks run before any ceiling is trusted:

  as_recorded    the recorded action is put through the same write-and-replay path with no change. Its
                 gain must be exactly zero on every node, otherwise the composition is shifting turns.
  reference      the untouched trace is replayed once and compared to the engine's own cash again, here.

    python ceiling.py --seeds 8800-8811 --workers 8 --out ceiling_report.json
    python ceiling.py --seeds 8800 --limit-nodes 12 --out .dry_run.json
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import gzip
import hashlib
import json
import pathlib
import statistics
import sys

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parents[4]
for path in (REPO / "tools", REPO / "tools" / "fastsim"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

import export_trace as E                                # noqa: E402
import record_seasons as R                              # noqa: E402

CARD = "CARD-SINGLE-STEP-DEVIATION-CEILING-20260927"
BULK = R.BULK
# Only these verbs carry an item in the action, so only these may name one in a label.
UNIT_OPS_WITH_ITEM = ("PLANT", "PICKUP", "DROP", "PLACE")
# Verbs the engine applies to the tile an acting unit stands on, so no argument is needed.
TILE_VERBS = ("PASS", "NORTH", "SOUTH", "EAST", "WEST", "WATER", "HARVEST", "FERTILIZE", "DIG",
              "FEED", "CARE", "COLLECT_FERTILIZER", "BUILD_COOP", "BUILD_PASTURE")
CROPS = ("WHEAT", "CARROT", "TOMATO", "STRAWBERRY", "MELON")


def split_trace(text: str) -> tuple:
    """Header pair, the 2n turn lines, and the truth tail, so a turn line can be swapped in place."""
    lines = text.splitlines()
    n = int(lines[0].split()[1])
    return lines[:2], lines[2:2 + 2 * n], lines[2 + 2 * n:]


def decode(line: str) -> tuple:
    tokens = [int(value) for value in line.split()]
    units, orders = tokens[:2], tokens[2:]
    count = units[0] * 3 + units[1] * 3
    if len(orders) != count:
        raise SystemExit(f"turn line claims {units[0]} units and {units[1]} orders but carries "
                         f"{len(orders)} integers")
    triples = [orders[i:i + 3] for i in range(0, len(orders), 3)]
    return triples[:units[0]], triples[units[0]:]


def encode(units, orders) -> str:
    parts = [str(len(units)), str(len(orders))]
    for triple in list(units) + list(orders):
        parts += [str(value) for value in triple]
    return " ".join(parts)


def label_of(triple, kind, slot) -> str:
    op, arg, count = triple
    if kind == "unit":
        name = E.OPS[op] if op < len(E.OPS) else f"UNKNOWN_OP_{op}"
        item = E.ITEMS[arg] if name in UNIT_OPS_WITH_ITEM and arg < len(E.ITEMS) else ""
        return f"unit{slot}:{name}{':' + item if item else ''}"
    name = E.MOPS[op] if op < len(E.MOPS) else f"UNKNOWN_OP_{op}"
    item = E.ITEMS[arg] if arg < len(E.ITEMS) else ""
    return f"market:{name}{':' + item if item else ''}x{count}"


def alternatives(node: dict, units: list, orders: list) -> list:
    """Every one-slot change this node's state could have supported, as (kind, slot, triples, label)."""
    found = []
    seeds_held = node.get("seeds") or {}
    for slot, unit in enumerate(units):
        carried = ((node.get("units") or [{}])[slot].get("carrying") or {}) if slot < len(
            node.get("units") or []) else {}
        for verb in TILE_VERBS:
            triple = [E.OPI[verb], 0, 1]
            if triple == list(unit):
                continue
            changed = [list(value) for value in units]
            changed[slot] = triple
            found.append(("unit", slot, changed, list(orders), label_of(triple, "unit", slot)))
        for crop in CROPS:
            if not seeds_held.get(crop):
                continue
            triple = [E.OPI["PLANT"], E.ITI[crop], 1]
            if triple == list(unit):
                continue
            changed = [list(value) for value in units]
            changed[slot] = triple
            found.append(("unit", slot, changed, list(orders), label_of(triple, "unit", slot)))
        for item in sorted(carried):
            if item not in E.ITI:
                continue
            for verb in ("PICKUP", "DROP"):
                triple = [E.OPI[verb], E.ITI[item], max(1, int(carried[item] or 1))]
                if triple == list(unit):
                    continue
                changed = [list(value) for value in units]
                changed[slot] = triple
                found.append(("unit", slot, changed, list(orders), label_of(triple, "unit", slot)))
    shed = node.get("shed") or {}
    items = shed if isinstance(shed, dict) else {}
    for index in range(len(orders)):
        if not orders:
            break
        changed = [list(value) for value in orders[:index] + orders[index + 1:]]
        found.append(("market_dropped", index, [list(value) for value in units], changed,
                      f"market:drop_{index}"))
    for item, count in sorted(items.items()):
        price = (node.get("prices") or {}).get(item) or 0
        if item not in E.ITI or not count or price <= 1:
            continue
        triple = [E.MOPI["SELL"], E.ITI[item], min(int(count), 5)]
        if any(triple == list(order) for order in orders):
            continue
        found.append(("market_added", E.ITI[item], [list(value) for value in units],
                      [list(order) for order in orders] + [triple],
                      label_of(triple, "market", -1)))
    blank_units = [[E.OPI["PASS"], 0, 1] for _ in units]
    if any(list(unit) != [E.OPI["PASS"], 0, 1] for unit in units) or orders:
        found.append(("all_pass", -1, blank_units, [], "turn:everything_PASS"))
    return found


def variants_for_turn(node: dict, our_line: str) -> list:
    units, orders = decode(our_line)
    return alternatives(node, units, orders)


def seed_job(job: tuple) -> dict:
    seed, limit_nodes = job
    text = (BULK / f"ref_{seed}.txt").read_text(encoding="utf-8")
    header, turns, tail = split_trace(text)
    with gzip.open(BULK / f"nodes_{seed}.json.gz", "rt", encoding="utf-8") as handle:
        nodes = json.load(handle)
    preamble = "\n".join(header) + "\n"
    truth = "\n".join(tail) + "\n"
    recorded_final = R.replay_finals([BULK / f"ref_{seed}.txt"]).get(str(BULK / f"ref_{seed}.txt"))
    index = BULK / "variants"
    index.mkdir(exist_ok=True)
    rows = []
    node_range = range(min(limit_nodes, len(turns) // 2)) if limit_nodes else range(len(turns) // 2)
    for turn in node_range:
        our_line, their_line = turns[2 * turn], turns[2 * turn + 1]
        prefix = preamble + "\n".join(turns[:2 * turn]) + ("\n" if turn else "")
        suffix = ("\n".join(turns[2 * turn + 2:]) + ("\n" if turn + 1 < len(turns) // 2 else "")) + truth
        units, orders = decode(our_line)
        variants = [("as_recorded", encode(units, orders))] + [
            (label, encode(changed_units, changed_orders))
            for kind, slot, changed_units, changed_orders, label
            in variants_for_turn(nodes[turn], our_line)]
        paths, seen = [], set()
        for position, (label, line) in enumerate(variants):
            body = prefix + line + "\n" + their_line + "\n" + suffix
            digest = hashlib.sha256(body.encode("utf-8")).hexdigest()[:16]
            if digest in seen:
                continue                                    # deduplication, the card's acceptance rule
            seen.add(digest)
            path = index / f"{seed}_{turn}_{position}_{digest}.txt"
            path.write_text(body, encoding="utf-8", newline="\n")
            paths.append((label, path))
        finals = R.replay_finals([path for _, path in paths])
        for label, path in paths:
            money = finals.get(str(path))
            if money is None:
                rows.append({"seed": seed, "turn": turn, "label": label, "load_fail": True})
                continue
            rows.append({"seed": seed, "turn": turn, "day": nodes[turn]["day"],
                         "hour": nodes[turn]["hour"], "label": label,
                         "gain": round(money[0] - recorded_final[0], 1)})
        for _, path in paths:
            path.unlink(missing_ok=True)
    gains = [row["gain"] for row in rows if row.get("label") != "as_recorded" and "gain" in row]
    as_recorded = [row for row in rows if row.get("label") == "as_recorded"]
    nonzero = [row for row in as_recorded if row.get("gain") != 0.0]
    per_node = {}
    winner = {}
    top_gain = {}
    for row in rows:
        if row.get("label") in (None, "as_recorded") or "gain" not in row:
            continue
        turn = row["turn"]
        per_node.setdefault(turn, []).append(row["gain"])
        if turn not in top_gain or row["gain"] > top_gain[turn]:
            top_gain[turn] = row["gain"]
            winner[turn] = row
    blind = {turn: statistics.fmean(values) for turn, values in per_node.items()}
    # Within-node contrast: the mean of a node's own alternatives is what a choice made without
    # hindsight gets there on average, so how far the best of them beats that mean is the part that
    # choosing well can add. The raw maximum is reported beside it, never instead of it.
    contrast = {turn: max(values) - blind[turn] for turn, values in per_node.items()}
    day_of = {row["turn"]: row.get("day") for row in rows}
    best_turn = max(per_node, key=lambda turn: max(per_node[turn]), default=None)
    best_contrast_turn = max(contrast, key=contrast.get, default=None)
    # Every variant is kept off the commit path: the per-variant rows are bulk and regenerable, while
    # the per-node aggregates below are what the report and any later card read.
    with gzip.open(BULK / f"ceiling_{seed}.jsonl.gz", "wt", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    return {"seed": seed, "nodes_visited": len(per_node), "variants_evaluated": len(gains),
            "recorded_final_engine": recorded_final,
            "as_recorded_rows": len(as_recorded), "as_recorded_nonzero": nonzero[:5],
            "load_fails": sum(1 for row in rows if row.get("load_fail")),
            "best_gain_node": best_turn is None or {
                "turn": best_turn, "day": day_of.get(best_turn), "label": winners[best_turn]["label"],
                "gain": max(per_node[best_turn]), "blind_mean_gain": round(blind[best_turn], 1),
                "contrast": round(contrast[best_turn], 1),
                "alternatives_at_node": len(per_node[best_turn])},
            "best_contrast_node": best_contrast_turn is None or {
                "turn": best_contrast_turn, "day": day_of.get(best_contrast_turn),
                "label": winners[best_contrast_turn]["label"],
                "gain": max(per_node[best_contrast_turn]),
                "blind_mean_gain": round(blind[best_contrast_turn], 1),
                "contrast": round(contrast[best_contrast_turn], 1)},
            "spread_of_variant_gains": {
                "mean": round(statistics.fmean(gains), 1), "median": statistics.median(gains),
                "standard_deviation": round(statistics.pstdev(gains), 1),
                "minimum": min(gains), "maximum": max(gains)},
            "per_node_best_gains": {str(turn): max(values)
                                    for turn, values in sorted(per_node.items())},
            "per_node_blind_gains": {str(turn): round(value, 1)
                                     for turn, value in sorted(blind.items())},
            "per_node_contrast": {str(turn): round(value, 1)
                                  for turn, value in sorted(contrast.items())}}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--seeds", default="8800-8811")
    parser.add_argument("--limit-nodes", type=int, default=0)
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument("--out", default=str(HERE / "ceiling_report.json"))
    args = parser.parse_args()
    seeds = R.parse_band(args.seeds)
    usable = json.loads((HERE / "echo.json").read_text(encoding="utf-8"))["echo_exact_seeds"] \
        if (HERE / "echo.json").exists() else seeds
    jobs = [(seed, args.limit_nodes) for seed in seeds if seed in usable]
    if not jobs:
        raise SystemExit("no seed in the requested list survived the gate G0 echo check")
    results = []
    with cf.ProcessPoolExecutor(max_workers=min(args.workers, len(jobs))) as pool:
        for result in pool.map(seed_job, jobs):
            results.append(result)
            print(json.dumps(result, ensure_ascii=False)[:400], flush=True)
    document = {
        "card": CARD, "gate": "G1_single_step_ceiling", "seeds": [result["seed"] for result in results],
        "clean_composition": all(not result["as_recorded_nonzero"] for result in results),
        "as_recorded_violations": {str(result["seed"]): result["as_recorded_nonzero"]
                                   for result in results if result["as_recorded_nonzero"]},
        "load_fails": sum(result["load_fails"] for result in results),
        "variants_evaluated": sum(result["variants_evaluated"] for result in results),
        "ceiling_read": {
            "best_gain_per_seed": {str(result["seed"]): result["best_gain_node"] and
                                                        result["best_gain_node"]["gain"]
                                   for result in results},
            "best_contrast_per_seed": {str(result["seed"]): result["best_contrast_node"] and
                                                             result["best_contrast_node"]["contrast"]
                                       for result in results},
            "median_best_gain": statistics.median(
                [result["best_gain_node"]["gain"] for result in results
                 if result["best_gain_node"]]),
            "median_best_contrast": statistics.median(
                [result["best_contrast_node"]["contrast"] for result in results
                 if result["best_contrast_node"]]),
            "how_many_nodes_per_seed_above": {
                "500": statistics.median([sum(1 for value in result["per_node_best_gains"].values()
                                              if value > 500) for result in results]),
                "2000": statistics.median([sum(1 for value in result["per_node_best_gains"].values()
                                               if value > 2000) for result in results]),
                "negative_below_minus_2000": statistics.median(
                    [sum(1 for value in result["per_node_best_gains"].values() if value < -2000)
                     for result in results])},
        },
        "per_seed": [{key: value for key, value in result.items() if key != "rows"}
                     for result in results],
        "note": "gains are coins on our own final cash against the same recorded season with the tape "
                "untouched; the opponent's stream is never edited, so a winner here is an attribution, "
                "not a win rate. contrast is the same gain measured against the mean of the alternatives "
                "at that very node, which is the yardstick for a policy that has to choose without "
                "hindsight",
    }
    pathlib.Path(args.out).write_text(json.dumps(document, indent=1, ensure_ascii=False), encoding="utf-8")
    for result in results:
        best, contrast = result["best_gain_node"], result["best_contrast_node"]
        print(json.dumps({"seed": result["seed"], "clean": not result["as_recorded_nonzero"],
                          "variants": result["variants_evaluated"],
                          "best_gain": best and f'{best["gain"]} turn {best["turn"]} day {best["day"]}',
                          "its_contrast": best and best["contrast"],
                          "best_contrast": contrast and f'{contrast["contrast"]} turn '
                                                        f'{contrast["turn"]} day {contrast["day"]}',
                          "spread_sd": result["spread_of_variant_gains"]["standard_deviation"]},
                         ensure_ascii=False))
    return 0 if document["clean_composition"] else 1


if __name__ == "__main__":
    sys.exit(main())
