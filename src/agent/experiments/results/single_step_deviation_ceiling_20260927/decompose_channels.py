"""Engine re-check and channel attribution for CARD-SINGLE-STEP-DEVIATION-CEILING-20260927.

The ceiling pass runs in the C++ simulator, so before its numbers are believed this script replays the
same streams on the pinned Python engine and shows two separate things:

    agreement     for each winning turn, the engine's own final cash for the reference season and for the
                  candidate season must equal what the simulator reported for those two streams
    channel       the town's unlocked shop multiset is recorded for both replays. One early turn can
                  change how many empty tiles exist at a day boundary, and weeds plus shop unlocks draw
                  from the same per-day random stream, so a winner whose shop set differs from the
                  reference has been handed a different world, not just a better decision. How often
                  that happens is measured here rather than assumed.

    python decompose_channels.py --top 12 --workers 4 --out channel_check.json
"""
from __future__ import annotations

import argparse
import collections
import concurrent.futures as cf
import gzip
import json
import pathlib
import statistics
import sys

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parents[4]
for path in (REPO / "tools", REPO / "tools" / "fastsim"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

import ceiling as C                                     # noqa: E402
import record_seasons as R                              # noqa: E402

CARD = "CARD-SINGLE-STEP-DEVIATION-CEILING-20260927"


def body_for(seed_body_parts: tuple, turn: int, units, orders) -> str:
    """The whole trace with one turn's seat-0 line replaced, exactly as the pass composed it."""
    header, turns, tail = seed_body_parts
    preamble = "\n".join(header) + "\n"
    truth = "\n".join(tail) + "\n"
    prefix = preamble + "\n".join(turns[:2 * turn]) + ("\n" if turn else "")
    suffix = ("\n".join(turns[2 * turn + 2:]) + "\n") + truth
    return prefix + C.encode(units, orders) + "\n" + turns[2 * turn + 1] + "\n" + suffix


def to_action(line: str) -> dict:
    """A turn's encoded seat-0 line, back into the dictionary the engine expects."""
    units, orders = C.decode(line)
    verb_of = {index: name for index, name in enumerate(C.E.OPS)}
    item_of = {index: name for index, name in enumerate(C.E.ITEMS)}
    order_of = {index: name for index, name in enumerate(C.E.MOPS)}

    def one(unit):
        op, arg, count = unit
        name = verb_of.get(int(op), "PASS")
        # DROP and PLACE read a quantity from the third element (kaggriculture.py lines 364 and 395),
        # so an action that carried one has to be handed back with it or the replay moves less than
        # the recorded turn did.
        if name in C.UNIT_OPS_WITH_ITEM and int(arg) < len(C.E.ITEMS):
            return [name, item_of[int(arg)], int(count)]
        return [name]

    def order(triple):
        op, item, count = triple
        name = order_of.get(int(op), "NONE")
        if name == "NONE":
            # An empty slot is positional: orders settle one index at a time in lockstep across the two
            # players, so dropping one silently moves every later order of that turn up a slot.
            return []
        if name in ("HIRE", "BUY_LAND"):
            return [name]
        return [name, item_of.get(int(item), "WHEAT"), int(count)]

    return {"farmer": one(units[0]) if units else ["PASS"],
            "hands": [one(unit) for unit in units[1:]],
            "market": [entry for entry in (order(triple) for triple in orders) if entry is not None]}


def replay(bodies: dict, seed: int) -> dict:
    """Run each named trace body against the recorded opponent on the pinned engine."""
    from kaggle_environments import make
    import contextlib
    import io
    opponent = [to_action(line) for line in C.split_trace(bodies["reference"])[1][1::2]]
    outcomes = {}
    for name, body in bodies.items():
        ours = [to_action(line) for line in C.split_trace(body)[1][0::2]]

        def scripted(stream):
            # The observation carries no step counter, so the position in the stream is counted here.
            # Keying off a field that is not there returns the first turn forever and still yields a
            # plausible-looking season: this check caught itself doing exactly that on its first run.
            calls = {"count": 0}

            def agent(observation, configuration=None):
                index = calls["count"]
                calls["count"] += 1
                return stream[index] if index < len(stream) else {"farmer": ["PASS"], "hands": [],
                                                                 "market": []}
            agent.calls = calls
            return agent

        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            env = make("kaggriculture", configuration={"episodeSteps": 720, "seed": int(seed)},
                       debug=False)
            our_agent, rival_agent = scripted(ours), scripted(opponent)
            env.run([our_agent, rival_agent])
        calls = {"ours": our_agent.calls["count"], "opponent": rival_agent.calls["count"]}
        steps = env.steps
        shops = [list(((steps[index][0]["observation"].get("town") or {}).get("unlocked_shops")) or [])
                 for index in range(len(steps))]
        outcomes[name] = {
            "cash": [int(float(steps[-1][seat]["observation"]["farms"][seat]["money"]))
                     for seat in (0, 1)],
            "agent_calls": calls,
            "shops_final": dict(collections.Counter(shops[-1])),
            "shop_steps": [len(row) for row in shops],
            "statuses": sorted({str(steps[-1][seat].get("status")) for seat in (0, 1)}),
        }
    return {"seed": seed, "outcomes": outcomes}


def check_one(job: tuple) -> dict:
    item = job
    seed, turn = item["seed"], item["turn"]
    text = (R.BULK / f"ref_{seed}.txt").read_text(encoding="utf-8")
    parts = C.split_trace(text)
    with gzip.open(R.BULK / f"nodes_{seed}.json.gz", "rt", encoding="utf-8") as handle:
        nodes = json.load(handle)
    units, orders = C.decode(parts[1][2 * turn])
    match = next((entry for entry in C.alternatives(nodes[turn], units, orders)
                  if entry[4] == item["label"]), None)
    if match is None:
        return {**item, "error": f"the label {item['label']} is not one this node generates"}
    _, _, changed_units, changed_orders, _ = match
    bodies = {"reference": body_for(parts, turn, units, orders),
              "candidate": body_for(parts, turn, changed_units, changed_orders)}
    played = replay(bodies, seed)
    reference, candidate = played["outcomes"]["reference"], played["outcomes"]["candidate"]
    engine_gain = candidate["cash"][0] - reference["cash"][0]
    recorded = [float(value) for value in parts[2][-1].split()[:2]]
    reference_matches = all(abs(reference["cash"][index] - recorded[index]) < 0.5 for index in (0, 1))
    return {**item, "engine_reference_cash": reference["cash"],
            "recorded_cash_from_truth": recorded,
            "reference_replay_matches_recording": reference_matches,
            "agent_calls": reference["agent_calls"],
            "engine_candidate_cash": candidate["cash"],
            "engine_gain": engine_gain,
            "simulator_gain": item["sim_gain"],
            "gain_agreement": round(engine_gain - item["sim_gain"], 1),
            "reference_shops": reference["shops_final"], "candidate_shops": candidate["shops_final"],
            "shop_set_changed": sorted(reference["shops_final"]) != sorted(candidate["shops_final"]),
            "statuses": candidate["statuses"]}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--top", type=int, default=12)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--seeds", default="",
                        help="take each season's winning turn from the per-season rows instead of the "
                             "finished report, so this check can run on a partial pass")
    parser.add_argument("--out", default=str(HERE / "channel_check.json"))
    args = parser.parse_args()
    if args.seeds:
        import write_report as W
        chosen = []
        for seed in R.parse_band(args.seeds):
            if not (R.BULK / f"ceiling_{seed}.jsonl.gz").exists():
                continue
            data = W.season_rows(seed)
            # The whole point of this check is whether the largest winners are decisions or world
            # rewrites, so it has to see a season's top of the heap rather than only its single peak.
            for turn, row in sorted(data["winner"].items(), key=lambda entry: -entry[1]["gain"])[:args.top]:
                chosen.append({"seed": seed, "turn": turn, "day": data["nodes"][turn].get("day"),
                               "label": row["label"], "sim_gain": row["gain"],
                               "blind_mean_gain": None, "contrast": None})
    else:
        report = json.loads((HERE / "ceiling_report.json").read_text(encoding="utf-8"))
        chosen = []
        for cell in report["per_seed"]:
            best = cell["best_gain_node"]
            if best:
                chosen.append({"seed": cell["seed"], "turn": best["turn"], "day": best["day"],
                               "label": best["label"], "sim_gain": best["gain"],
                               "blind_mean_gain": best["blind_mean_gain"], "contrast": best["contrast"]})
    chosen.sort(key=lambda item: -item["sim_gain"])
    chosen = chosen[:args.top]
    jobs = [item for item in chosen]
    with cf.ProcessPoolExecutor(max_workers=min(args.workers, len(jobs))) as pool:
        rows = list(pool.map(check_one, jobs))
    for row in rows:
        print(json.dumps({key: row.get(key) for key in
                          ("seed", "turn", "label", "sim_gain", "engine_gain", "gain_agreement",
                           "shop_set_changed")}, ensure_ascii=False), flush=True)
    checked = [row for row in rows if "engine_gain" in row]
    document = {
        "card": CARD, "purpose": "engine agreement for the winning turns plus the shop-unlock channel",
        "engine_games": 2 * len(rows), "checked": rows,
        "summary": {
            "reference_replays_reproduce_the_recordings": all(
                row.get("reference_replay_matches_recording") for row in checked) if checked else False,
            "largest_abs_disagreement": max((abs(row["gain_agreement"]) for row in checked), default=None),
            "median_gain_engine": statistics.median([row["engine_gain"] for row in checked])
                                  if checked else None,
            "winners_whose_shop_set_changed": sum(1 for row in checked if row["shop_set_changed"]),
            "winners_checked": len(checked),
            "winners_broken": [row for row in rows if "error" in row]},
        "reading": "the ceiling number only stands if the engine agrees with the simulator on the same "
                   "streams; the shop column then says how often a winner also rewrote which shops the "
                   "town unlocked, which is a different world rather than a better decision",
    }
    pathlib.Path(args.out).write_text(json.dumps(document, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(document["summary"], indent=1, ensure_ascii=False))
    return 0 if document["summary"]["winners_broken"] == [] else 1


if __name__ == "__main__":
    sys.exit(main())
