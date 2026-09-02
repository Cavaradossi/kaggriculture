"""Extract per-day snapshots from public episodes for crash-mechanism diagnosis.

Diagnostics only -- no production code is touched. Writes a JSON that groups
episodes into a CRASH cohort (our reward below the top-tier reference floor)
and a HEALTHY cohort, then lets us compare day-by-day trajectories of money,
quadrants, crop mix, herd size and crew.
"""
import json
import os
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

CATALOG = "replay_catalog/submissions/55931105.json"
REPLAY_DIR = "replay/submissions/55931105/episodes"
OUT = "replay_catalog/references/55931105-crash-diagnosis.json"
CRASH_FLOOR = 67210.0  # kawashigi min from top-live.json (2026-08-13)


def seat_snapshot(obs, seat):
    farm = obs["farms"][seat]
    crops = Counter()
    animals = Counter()
    locked = 0
    empty = 0
    for row in farm["tiles"]:
        for tile in row:
            if tile is None:
                empty += 1
            elif tile == "LOCKED":
                locked += 1
            elif isinstance(tile, dict):
                if "animal" in tile:
                    animals[tile["animal"]] += 1
                elif "kind" in tile and tile["kind"] == "PASTURE":
                    empty += 1
                elif "crop" in tile:
                    crops[tile["crop"]] += 1
                elif "kind" in tile:
                    crops[tile["kind"]] += 1
    shed = obs.get("private", {}).get("shed") or {}
    return {
        "day": obs["day"],
        "money": farm["money"],
        "quadrants": len(farm["unlocked_quadrants"]),
        "hands": len(farm["hands"]),
        "crops": dict(crops),
        "crop_total": sum(crops.values()),
        "animals": dict(animals),
        "animal_total": sum(animals.values()),
        "locked": locked,
        "shed_units": sum(shed.values()) if isinstance(shed, dict) else 0,
    }


def episode_trace(path, our_seat):
    with open(path) as fh:
        data = json.load(fh)
    steps = data["steps"]
    opp_seat = 1 - our_seat
    ours, opps = [], []
    for day in range(30):
        idx = day * 24 + 23  # last turn of the day
        if idx >= len(steps):
            break
        step = steps[idx]
        ours.append(seat_snapshot(step[our_seat]["observation"], our_seat))
        opps.append(seat_snapshot(step[opp_seat]["observation"], opp_seat))
    return ours, opps


def main():
    catalog = json.load(open(CATALOG))
    rows = []
    for e in catalog["episodes"]:
        if e["self_play"]:
            continue
        our = e["our_seat"]
        opp = 1 - our
        r = e["rewards"]
        orr = r[our] if isinstance(r, list) else r[str(our)]
        rows.append((orr, e["episode_id"], e["seed"], our, e["raw_path"]))
    rows.sort()

    crash = [x for x in rows if x[0] < CRASH_FLOOR]
    healthy = [x for x in rows if x[0] >= CRASH_FLOOR]
    # compare against the best-performing games, not merely non-crash ones
    healthy_top = healthy[-10:]

    out = {
        "source_catalog": CATALOG,
        "crash_floor": CRASH_FLOOR,
        "n_total": len(rows),
        "n_crash": len(crash),
        "n_healthy": len(healthy),
        "crash_ids": [x[1] for x in crash],
        "healthy_top_ids": [x[1] for x in healthy_top],
        "healthy_all_ids": [x[1] for x in healthy],
        "episodes": {},
    }

    for label, group in (("crash", crash), ("healthy_top", healthy_top)):
        for orr, eid, seed, our, raw in group:
            path = raw if os.path.isabs(raw) else os.path.join(
                os.path.dirname(os.path.abspath(CATALOG)), "..", raw)
            path = os.path.normpath(path)
            if not os.path.exists(path):
                path = os.path.join(REPLAY_DIR, "episode-%s-replay.json" % eid)
            print("[%s] %s (reward %.0f, seat %d)" % (label, eid, orr, our))
            try:
                ours, opps = episode_trace(path, our)
            except Exception as exc:  # diagnostics must not abort the batch
                print("   ERR %s" % exc)
                continue
            out["episodes"][str(eid)] = {
                "cohort": label,
                "seed": seed,
                "our_seat": our,
                "our_reward": orr,
                "ours": ours,
                "opps": opps,
            }

    with open(OUT, "w") as fh:
        json.dump(out, fh)
    print("\nwrote %s (%d episodes)" % (OUT, len(out["episodes"])))


if __name__ == "__main__":
    main()
