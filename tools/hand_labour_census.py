"""Census: how does each hand actually spend its steps - ours versus the top pool?

Why: the by-seat tables say the top tier sells 18.1% more units than our seat while planting about the same
tiles (60.2 versus 59.1 on day 21) with FEWER workers (11.1 versus 11.4). The visible structural difference
is their day-15-21 crop mix (tomato+carrot on ~16 tiles, ~1.4 for us). But `CLOSED_AXES.md` closes the
tomato lane on labour (card 63: of 719 steps only 23 had both work available and a free hand), and the
walking census says slack is 1.26%. Either they spend labour differently or one of those two readings is
wrong, so this counts what each seat's hands actually do per day.

Reads only. 0 engine games.
"""
import collections
import json
import pathlib
import sys

MOVE = {"NORTH", "SOUTH", "EAST", "WEST"}
WORK = {"PLANT", "WATER", "HARVEST", "FERTILIZE", "CARE", "FEED", "PICKUP", "COLLECT_FERTILIZER",
        "BUILD_COOP", "BUILD_PASTURE", "PLACE", "DROP", "SHEAR", "MILK"}


def tally(seat_record):
    """One step, all of that seat's worker units: what fraction of hands did work, moved, or idled."""
    action = seat_record.get("action")
    if isinstance(action, str):
        return collections.Counter({"idle": 1}) if action == "PASS" else collections.Counter({"work": 1})
    if not isinstance(action, dict):
        return collections.Counter()
    hands = action.get("hands") or []
    out = collections.Counter()
    units = []
    farmer = action.get("farmer")
    if isinstance(farmer, list) and farmer:
        units.append(farmer)
    elif isinstance(farmer, str):
        units.append([farmer])
    for hand in hands:
        if isinstance(hand, list):
            units.append(hand)
    for tokens in units:
        verbs = [t for t in tokens if isinstance(t, str)]
        if not verbs:
            out["idle"] += 1
            continue
        verb = verbs[0]
        if verb in WORK:
            out["work"] += 1
            out["verb:" + verb] += 1
        elif verb in MOVE:
            out["move"] += 1
        elif verb == "PASS":
            out["idle"] += 1
        else:
            out["other"] += 1
            out["verb:" + verb] += 1
    return out


def scan(path, only_our_seat=False):
    """Both seats by default (right for a third-party pool); with `only_our_seat`, only ours."""
    episode = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    steps = episode["steps"]
    names = (episode.get("info") or {}).get("TeamNames") or []
    seats = [index for index, name in enumerate(names)
             if not only_our_seat or "OnlyFarms" in name]
    per_seat = {seat: collections.Counter() for seat in seats}
    hand_steps = {seat: 0 for seat in seats}
    for step in steps:
        for seat in seats:
            counts = tally(step[seat])
            per_seat[seat].update(counts)
            hand_steps[seat] += max(1, len((step[seat].get("action") or {}).get("hands") or []))
    return names, per_seat, hand_steps


if __name__ == "__main__":
    paths = [line.strip() for line in open(sys.argv[1], encoding="utf-8") if line.strip()]
    total = collections.Counter()
    steps = 0
    games = 0
    for path in paths:
        try:
            names, per_seat, hand_steps = scan(path, only_our_seat=(len(sys.argv) > 2 and sys.argv[2] == '--ours-only'))
        except Exception as error:
            print("FAILED", path[-24:], type(error).__name__, str(error)[:120], flush=True)
            continue
        games += 1
        for seat, counter in per_seat.items():
            total.update(counter)
        steps += max(hand_steps.values())
        if games % 10 == 0:
            print("  read", games, "games", flush=True)
    print("games", games)
    for key in sorted(total, key=lambda k: -total[k]):
        if not key.startswith("verb:"):
            print("  %-16s %10d  %6.2f per game" % (key, total[key], total[key] / games))
    print("  --- verbs ---")
    for key in sorted(total, key=lambda k: -total[k]):
        if key.startswith("verb:"):
            print("  %-28s %10d  %6.2f per game" % (key[5:], total[key], total[key] / games))
