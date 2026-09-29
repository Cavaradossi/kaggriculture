"""Probe: when do our newest losses actually part ways with the opponent, at the operator's granularity?

The operator watched 8-10 fresh losses and reports the same shape over and over: the two sides look like
mirrors until roughly "day 4, turn 21", then one side does something different and the gap is held down
until a thin loss. In this repository's step numbering a 1-based season day and an in-day hour give
step = (day-1)*24 + hour, so "day 4, turn 21" is step 93.

The existing instrument (`tools/action_stream_divergence.py`) compares the full choice multiset, so it
reports a difference at step 1 for almost every game - true, but not the quantity being observed here.
This probe asks the coarser question: the first step where one seat places a MARKET ORDER the other does
not, and separately the first step where the farm/hand verb multiset differs - plus what each side did.

Reads only. 0 engine games.
"""
import json
import pathlib
import sys
from collections import Counter

FARM_VERBS = ("PLANT", "WATER", "HARVEST", "BUILD_COOP", "BUILD_PASTURE", "PLACE", "CARE", "FEED")


def verbs(seat_record):
    action = seat_record.get("action")
    if isinstance(action, str):
        return Counter([action])
    if not isinstance(action, dict):
        return Counter()
    out = Counter()
    farmer = action.get("farmer")
    if isinstance(farmer, list):
        for token in farmer:
            if isinstance(token, str):
                out[token] += 1
    for hand in (action.get("hands") or []):
        if isinstance(hand, list):
            for token in hand:
                if isinstance(token, str):
                    out[token] += 1
    return out


def orders(seat_record):
    """The seat's market block as a SEQUENCE.

    Order is not cosmetic here: the engine fills a turn's orders in sequence and each fill refreshes the
    price, so the same four orders in a different sequence is a different decision. Comparing them as a
    multiset hid exactly that in the first version of this probe (a 100-coin loss where five rows differed
    only in the order of the sell orders, and the first cash divergence sat on one of them).
    """
    action = seat_record.get("action")
    if not isinstance(action, dict):
        return ()
    out = []
    for order in (action.get("market") or []):
        if isinstance(order, list) and order:
            out.append("%s:%s:%s" % (order[0], order[1] if len(order) > 1 else "",
                                     order[2] if len(order) > 2 else ""))
    return tuple(out)


def diff(first, second):
    """What `first` has at a position (or with a count) that `second` does not.

    Works for a verb Counter and for a market sequence; an empty result means the two agree.
    """
    if hasattr(first, "items"):
        return {key: count for key, count in first.items() if second.get(key, 0) < count}
    return [item for index, item in enumerate(first)
            if (second[index] if index < len(second) else None) != item]


def scan(path):
    episode = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    steps = episode["steps"]
    names = (episode.get("info") or {}).get("TeamNames") or ["seat0", "seat1"]
    ours = next((index for index, name in enumerate(names) if "OnlyFarms" in name), 0)
    theirs = 1 - ours
    rewards = episode.get("rewards") or [0, 0]
    market_first = verb_first = None
    market_rows = verb_rows = []
    for index in range(len(steps)):
        mine, other = steps[index][ours], steps[index][theirs]
        if market_first is None:
            only_them = diff(orders(other), orders(mine))
            only_us = diff(orders(mine), orders(other))
            if only_them or only_us:
                market_first = index
                market_rows.append({"step": index, "day": index // 24 + 1, "hour": index % 24,
                                    "they_place_before_us": only_them,
                                    "we_place_before_them": only_us})
        if verb_first is None:
            only_them = diff(verbs(other), verbs(mine))
            only_us = diff(verbs(mine), verbs(other))
            if only_them or only_us:
                verb_first = index
                verb_rows.append({"step": index, "day": index // 24 + 1, "hour": index % 24,
                                  "they_do_and_we_do_not": dict(only_them),
                                  "we_do_and_they_do_not": dict(only_us)})
        if market_first is not None and verb_first is not None:
            break
    return {"episode": pathlib.Path(path).name, "teams": names, "our_seat": ours,
            "reward_gap_ours_minus_theirs": float(rewards[ours] - rewards[theirs]),
            "first_market_difference_step": market_first,
            "first_market_difference_day_hour": (None if market_first is None
                                                 else "%d/%d" % (market_first // 24 + 1,
                                                                 market_first % 24)),
            "first_market_difference": market_rows,
            "first_verb_difference_step": verb_first,
            "first_verb_difference_day_hour": (None if verb_first is None
                                               else "%d/%d" % (verb_first // 24 + 1, verb_first % 24)),
            "first_verb_difference": verb_rows}


if __name__ == "__main__":
    paths = [line.strip() for line in open(sys.argv[1], encoding="utf-8") if line.strip()]
    results = []
    for path in paths:
        try:
            row = scan(path)
        except Exception as error:
            print("FAILED", path, type(error).__name__, str(error)[:120], flush=True)
            continue
        results.append(row)
        print("  %-34s %-24s gap %9.1f  market diff at %s  verb diff at %s"
              % (row["episode"][:34], " ".join(row["teams"])[:24], row["reward_gap_ours_minus_theirs"],
                 row["first_market_difference_day_hour"], row["first_verb_difference_day_hour"]),
              flush=True)
    out = pathlib.Path(sys.argv[2])
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(results, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print("wrote", len(results), "rows ->", out)
