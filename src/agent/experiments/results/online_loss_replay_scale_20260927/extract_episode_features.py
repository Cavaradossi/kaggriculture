"""Read every recorded episode and state, per game, what the subject farm and its opponent each did.

Gate G0-G2 of CARD-ONLINE-LOSS-REPLAY-SCALE-20260927. Nothing here advances the engine: each number is
something the recording itself states, which is what lets this run over 1,700 games instead of 169. Every
quantity is measured on both seats of the same episode, so the paired difference shares the board, the
market inventory and the town sequence by construction and cannot masquerade as a mechanism.

Day boundaries matter. Hands go home at dusk and their inventories move to the shed, so the last step of
each 24-step day is the only moment a daily holding is unambiguous. A scored recording runs to step 719,
and that step is both the dusk of day 29 and the cash the episode was rewarded for; stopping one step
earlier loses the final turn. Every gain below is a difference between two dusk readings.

Run: python extract_episode_features.py --limit 12          # small first, to prove the parser
     python extract_episode_features.py --out episode_features.jsonl
     # appends, and on a rerun skips every file already present under its base name
"""
from __future__ import annotations

import argparse
import gzip
import json
import os
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path("D:/project/kaggriculture")
OUR_NAMES = {"onlyfarms", "hoo woo"}
LAST_DAY = 29
MARGIN_DAY = 26


def open_text(path):
    return gzip.open(path, "rt", encoding="utf-8", errors="replace") \
        if str(path).endswith(".gz") else open(path, "r", encoding="utf-8", errors="replace")


def dusk_index(day, last_step=719):
    return min((day + 1) * 24 - 1, last_step)


def farm_view(steps, day, seat):
    """(farm, observation) for one seat at the dusk of one day, or None if the recording lacks it."""
    state = steps[dusk_index(day, len(steps) - 1)][seat]
    observation = state.get("observation") or {}
    farms = observation.get("farms") or []
    if len(farms) <= seat:
        return None
    return farms[seat], observation


def crop_counts(farm):
    counts = Counter()
    for row in farm.get("tiles") or []:
        for tile in row:
            if tile == "LOCKED":
                counts["locked_cell"] += 1
            elif tile is None:
                counts["empty_owned_cell"] += 1
            elif isinstance(tile, dict):
                if tile.get("crop"):
                    counts["plant_" + str(tile["crop"])] += 1
                elif tile.get("kind") in ("WEED", "COOP", "PASTURE"):
                    counts[str(tile["kind"]).lower()] += 1
    return counts


def orders_and_verbs(steps, day, seat):
    """What this seat asked for during one day: sold units and orders by commodity, buys, field verbs.

    Units are what the agent *asked* to sell. Several packages write one huge number meaning "everything",
    so the unit totals saturate at the order cap rather than tracking flow; the order counts are the
    interpretable companion and are what the screen should read.
    """
    sold, sold_orders, bought, verbs = Counter(), Counter(), Counter(), Counter()
    for index in range(day * 24, min((day + 1) * 24, len(steps))):
        action = (steps[index][seat] or {}).get("action") or {}
        for order in (action.get("market") or []):
            if not isinstance(order, list) or not order:
                continue
            name = str(order[0])
            if name == "SELL":
                item = str(order[1]) if len(order) > 1 else "?"
                sold[item] += int(order[2]) if len(order) > 2 else 1
                sold_orders[item] += 1
            elif name.startswith("BUY_") or name in ("HIRE", "BUY_LAND"):
                bought[name] += 1
        farmer = action.get("farmer") or []
        for verb in [farmer] + list(action.get("hands") or []):
            if isinstance(verb, list) and verb:
                verbs[str(verb[0])] += 1
    return sold, sold_orders, bought, verbs


def seat_season(steps, seat):
    """Everything one recording states about one seat across one season, before any comparison."""
    opening = farm_view(steps, 0, seat)
    closing = farm_view(steps, LAST_DAY, seat)
    if not (opening and closing):
        return None
    farm, observation = closing
    sold, sold_orders, bought, verbs = Counter(), Counter(), Counter(), Counter()
    cash_by_day = []
    for day in range(LAST_DAY + 1):
        day_sold, day_sold_orders, day_bought, day_verbs = orders_and_verbs(steps, day, seat)
        sold += day_sold
        sold_orders += day_sold_orders
        bought += day_bought
        verbs += day_verbs
        dusk = farm_view(steps, day, seat)
        cash_by_day.append(float(dusk[0]["money"]) if dusk else None)
    late_sold = orders_and_verbs(steps, LAST_DAY - 1, seat)[0] + \
        orders_and_verbs(steps, LAST_DAY, seat)[0]
    late_orders = orders_and_verbs(steps, LAST_DAY - 1, seat)[1] + \
        orders_and_verbs(steps, LAST_DAY, seat)[1]
    shed = ((observation.get("private") or {}).get("shed")) or {}
    return {
        "cash": float(farm["money"]),
        "cash_by_day": cash_by_day,
        "crops": dict(crop_counts(farm)),
        "sold": dict(sold),
        "sold_orders": dict(sold_orders),
        "sold_orders_late": dict(late_orders),
        "bought": dict(bought),
        "verbs": dict(verbs),
        "sold_late": dict(late_sold),
        "workers": len(farm.get("hands") or []),
        "quadrants": sorted(farm.get("unlocked_quadrants") or []),
        "shed": {str(key): int(value or 0) for key, value in shed.items()},
    }


def pool_of(path):
    """Which recording pool a file came from, because the tiers are not interchangeable evidence.

    `own_<submission-id>` is a game we played, `top_live` is a current top-twelve team's game, and
    `admitted` is the older third-party set. A level read off the older mix cannot answer what the leaders
    do, so the pool has to travel with the row.
    """
    relative = Path(path).resolve().relative_to(ROOT.resolve()).as_posix()
    if relative.startswith("replay/submissions/"):
        return "own_" + relative.split("/")[2]
    if relative.startswith("replay/reference/top-live/"):
        return "top_live"
    return "admitted"


def episode_rows(path, origin):
    with open_text(path) as handle:
        payload = json.loads(handle.read())
    steps = payload.get("steps") or []
    problems = []
    if len(steps) < 719:
        problems.append("short_recording:%d" % len(steps))
    statuses = payload.get("statuses") or []
    if statuses and any(status not in ("DONE", "ACTIVE") for status in statuses):
        problems.append("status:" + ",".join(statuses))
    names = [str(name) for name in (payload.get("info") or {}).get("TeamNames") or []]
    if len(names) < 2:
        return [], problems + ["no_team_names"]
    rewards = [float(value) for value in (payload.get("rewards") or [0.0, 0.0])]
    ours = [index for index, name in enumerate(names) if name.lower() in OUR_NAMES]
    if origin == "own" and not ours:
        return [], problems + ["our_alias_not_found"]
    rows = []
    for seat in (ours[:1] if origin == "own" else [0, 1]):
        other = 1 - seat
        kind = "own" if origin == "own" else "external"
        if origin == "own" and names[other].lower() in OUR_NAMES:
            kind = "self_play"
        our = seat_season(steps, seat)
        their = seat_season(steps, other)
        if not (our and their):
            rows.append({"path": os.path.basename(str(path)), "seat": seat,
                         "unreadable": "missing_dusk_state"})
            continue
        if abs(rewards[seat] - our["cash"]) > 1.0:
            problems.append("reward_not_final_cash")
        margin = our["cash"] - their["cash"]
        rows.append({
            "path": os.path.basename(str(path)),
            # replay/submissions/<submission-id>/episodes/<file>: parents[0] is the episodes folder.
            "submission": Path(path).parents[1].name,
            "pool": pool_of(path),
            "origin": origin, "kind": kind,
            "episode": (payload.get("info") or {}).get("EpisodeId"),
            "seed": (payload.get("info") or {}).get("seed"),
            "subject_team": names[seat], "opponent_team": names[other], "seat": seat,
            "steps": len(steps), "problems": sorted(set(problems)),
            "outcome": "W" if margin > 0 else "L" if margin < 0 else "D",
            "margin": margin,
            "our_reward": rewards[seat], "their_reward": rewards[other],
            "our_cash": our["cash"], "their_cash": their["cash"],
            "our_cash_by_day": our["cash_by_day"], "their_cash_by_day": their["cash_by_day"],
            "our_lead_at_day26": our["cash_by_day"][MARGIN_DAY] - their["cash_by_day"][MARGIN_DAY],
            "our_gain_last_day": our["cash"] - our["cash_by_day"][LAST_DAY - 1],
            "their_gain_last_day": their["cash"] - their["cash_by_day"][LAST_DAY - 1],
            "our_gain_last_two_days": our["cash"] - our["cash_by_day"][LAST_DAY - 2],
            "their_gain_last_two_days": their["cash"] - their["cash_by_day"][LAST_DAY - 2],
            "our_early_gain": our["cash_by_day"][MARGIN_DAY] - our["cash_by_day"][0],
            "their_early_gain": their["cash_by_day"][MARGIN_DAY] - their["cash_by_day"][0],
            "our_crops": our["crops"], "their_crops": their["crops"],
            "our_sold": our["sold"], "their_sold": their["sold"],
            "our_sold_orders": our["sold_orders"], "their_sold_orders": their["sold_orders"],
            "our_sold_orders_late": our["sold_orders_late"],
            "their_sold_orders_late": their["sold_orders_late"],
            "our_bought": our["bought"], "their_bought": their["bought"],
            "our_verbs": our["verbs"], "their_verbs": their["verbs"],
            "our_sold_late": our["sold_late"], "their_sold_late": their["sold_late"],
            "our_workers": our["workers"], "their_workers": their["workers"],
            "our_quadrants": our["quadrants"], "their_quadrants": their["quadrants"],
            "our_shed": our["shed"], "their_shed": their["shed"],
        })
    return rows, []


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path(__file__).with_name("episode_features.jsonl"))
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--own-globs",
                        default="replay/submissions/*/episodes/*.json*")
    parser.add_argument("--external-globs",
                        default="replay/admitted/*.json*,replay/reference/top-live/episodes/*.json*")
    args = parser.parse_args()

    def listed(patterns, origin):
        found = []
        for pattern in patterns.split(","):
            found += [(path, origin) for path in sorted(ROOT.glob(pattern.strip()))]
        return found

    files = listed(args.own_globs, "own") + listed(args.external_globs, "external")
    if args.limit:
        files = files[:args.limit]
    done = set()
    if args.out.exists():
        for line in args.out.read_text(encoding="utf-8").splitlines():
            try:
                done.add(json.loads(line)["path"])
            except (ValueError, KeyError):
                continue
    handle = args.out.open("a", encoding="utf-8")
    written = skipped = failed = 0
    started = datetime.now(timezone.utc)
    for index, (path, origin) in enumerate(files):
        if os.path.basename(str(path)) in done:
            skipped += 1
            continue
        try:
            rows, problems = episode_rows(path, origin)
        except Exception as error:
            failed += 1
            rows, problems = [], [str(error)[:120]]
        if not rows:
            failed += 1
            handle.write(json.dumps({"path": os.path.basename(str(path)), "origin": origin,
                                     "unreadable": (problems or ["empty"])[0]}) + "\n")
            continue
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
            written += 1
        if index % 100 == 0:
            handle.flush()
            print("files %d/%d rows %d failed %d  %.0fs"
                  % (index + 1, len(files), written, failed,
                     (datetime.now(timezone.utc) - started).total_seconds()), flush=True)
    handle.close()
    print("done: files %d rows %d skipped %d failed %d" % (len(files), written, skipped, failed))


if __name__ == "__main__":
    main()
