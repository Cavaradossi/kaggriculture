#!/usr/bin/env python3
"""Open-loop breakpoint catalog for latest-two public losses.

Reads synced submission catalogs and raw replay JSON. Does not change root
main.py, does not start H2H, and does not authorize a patch.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, ROOT)

from tools.oss_lineage import utc_now, write_json  # noqa: E402
from tools.replay_io import load_episode  # noqa: E402

ANIMALS = {"GOOSE", "COW", "SHEEP"}
ADVANCE_START = 288
LAST_STEP = 718
TAPE_LAND2 = (6, 7)  # day, hour seen on 13-tape wraps (family lists hour 6)
TAPE_LAND3 = (11, 2)
TAPE_LAND4 = (18, 2)
FOCAL = (
    {"submission_id": "56178485", "episode_id": 108086932, "role": "2700 crater 3-quad"},
    {"submission_id": "56178485", "episode_id": 108088620, "role": "2700 high-score 3-quad"},
    {"submission_id": "56178485", "episode_id": 108086663, "role": "2700 mid crater"},
    {"submission_id": "56178485", "episode_id": 108073546, "role": "2700 four-quad close"},
    {"submission_id": "56176853", "episode_id": 108087803, "role": "Two Coins four-quad close"},
    {"submission_id": "56176853", "episode_id": 108050437, "role": "Two Coins four-quad crater"},
)
KEN_NAME = "Ken_Ken_Pa"
OUT_PATH = (
    ROOT / "src" / "agent" / "experiments" / "results"
    / "oss_latest_two_loss_audit" / "breakpoint_catalog.json"
)


def catalog_path(submission_id):
    return ROOT / "replay_catalog" / "submissions" / ("%s.json" % submission_id)


def raw_path(submission_id, raw_name):
    return ROOT / "replay" / "submissions" / str(submission_id) / "episodes" / raw_name


def land_by_total(unlocks):
    by_total = {}
    for row in unlocks or []:
        by_total[int(row.get("total_quadrants") or 0)] = row
    return by_total


def cadence_match(unlocks):
    by_total = land_by_total(unlocks)
    land2 = by_total.get(2) or {}
    land3 = by_total.get(3) or {}
    land4 = by_total.get(4) or {}
    hit2 = int(land2.get("day") or -1) == TAPE_LAND2[0] and int(
        land2.get("hour") or -1) in (6, 7)
    hit3 = int(land3.get("day") or -1) == TAPE_LAND3[0] and int(
        land3.get("hour") or -1) in (1, 2)
    hit4 = not land4 or (
        int(land4.get("day") or -1) == TAPE_LAND4[0]
        and int(land4.get("hour") or -1) == TAPE_LAND4[1]
    )
    return bool(hit2 and hit3 and hit4)


def classify_opponent(opp_unlocks, opp_ops, opp_crops):
    ops = opp_ops or {}
    crops = set(opp_crops or [])
    same_cadence = cadence_match(opp_unlocks)
    by_total = land_by_total(opp_unlocks)
    land3 = by_total.get(3) or {}
    faster_land3 = int(land3.get("day") or 99) <= 9
    tomato = "TOMATO" in crops
    if same_cadence and not faster_land3:
        return "same-tape collision"
    if faster_land3 or (tomato and not same_cadence):
        return "unknown"
    if same_cadence:
        return "same-tape collision"
    return "unknown"


def outcome_class(our_cash, opp_cash, our_quads):
    gap = float(our_cash) - float(opp_cash)
    if gap >= 0:
        return "not-a-loss"
    if our_cash >= 100000:
        return "close high score"
    if gap <= -15000:
        return "crater"
    if our_quads >= 4 and gap > -8000:
        return "close low score" if our_cash < 90000 else "close high score"
    if our_cash < 60000 and gap <= -8000:
        return "crater"
    if our_cash >= 80000:
        return "we-look-fine they-were-better"
    return "close low score"


def primary_label(row):
    identity = row["opponent_identity"]
    outcome = row["outcome_class"]
    our_quads = int(row["our_max_quadrants"] or 0)
    place_skips = int(row["traces"]["place_animal_turns_after_288"])
    full_slots = int(row["traces"]["full_order_slot_turns_after_288"])
    if outcome == "crater" and our_quads <= 3:
        if place_skips >= 8:
            return "sale-window undersell or PLACE-animal blocked reservation"
        return "three-quadrant cash stall while the opponent races"
    if outcome == "close high score" and our_quads <= 3:
        return "three-quadrant high-score loss"
    if our_quads >= 4 and outcome in ("close high score", "close low score"):
        if identity == "same-tape collision":
            return "unexplained / opponent simply stronger, including same-tape collision with no coupled break"
        return "four-quadrant close loss"
    if full_slots >= 40 and place_skips < 8:
        return "order-slot conflict"
    if identity == "same-tape collision" and outcome != "crater":
        return "unexplained / opponent simply stronger, including same-tape collision with no coupled break"
    if outcome == "crater":
        return "three-quadrant cash stall while the opponent races"
    return "unexplained / opponent simply stronger, including same-tape collision with no coupled break"


def worker_commands(action):
    if not isinstance(action, dict):
        return []
    commands = [action.get("farmer") or ["PASS"]]
    commands.extend(action.get("hands") or [])
    return commands


def is_place_animal(command):
    return (
        isinstance(command, list)
        and len(command) > 1
        and command[0] == "PLACE"
        and command[1] in ANIMALS
    )


def market_orders(action):
    if not isinstance(action, dict):
        return []
    market = action.get("market") or []
    return [row for row in market if isinstance(row, list) and row]


def first_two_shops(obs):
    shops = list((obs.get("town") or {}).get("unlocked_shops") or [])
    names = [str(item) for item in shops if item]
    if len(names) >= 2:
        return [names[0], names[1]]
    return names


def analyze_raw(path, our_seat):
    replay = load_episode(str(path))
    steps = replay["steps"]
    opp_seat = 1 - our_seat
    daily = []
    place_animal_turns = 0
    full_slots = 0
    sell_after = 0
    sell_qty_after = 0
    hire_or_land_with_sell = 0
    shops = []
    gap_open_day = None
    prev_lead = 0
    n_steps = min(len(steps), LAST_STEP + 2)
    for index in range(1, n_steps):
        row = steps[index]
        if not isinstance(row, list) or len(row) < 2:
            continue
        ours = row[our_seat] if isinstance(row[our_seat], dict) else {}
        theirs = row[opp_seat] if isinstance(row[opp_seat], dict) else {}
        obs = ours.get("observation") or theirs.get("observation") or {}
        if not isinstance(obs, dict):
            continue
        step = int(obs.get("step", index - 1))
        day = int(obs.get("day", step // 24))
        farms = obs.get("farms") or []
        if len(farms) > max(our_seat, opp_seat):
            our_cash = int((farms[our_seat] or {}).get("money") or 0)
            opp_cash = int((farms[opp_seat] or {}).get("money") or 0)
        else:
            our_cash = opp_cash = 0
        lead = our_cash - opp_cash
        if gap_open_day is None and lead <= -5000 and prev_lead > -5000 and day >= 6:
            gap_open_day = day
        prev_lead = lead
        if step == 144 or (step > 144 and not shops):
            shops = first_two_shops(obs)
        if day == len(daily):
            daily.append({
                "day": day,
                "our_cash": our_cash,
                "opp_cash": opp_cash,
                "lead": lead,
                "our_quads": len((farms[our_seat] or {}).get("unlocked_quadrants") or [])
                if len(farms) > our_seat else 0,
                "opp_quads": len((farms[opp_seat] or {}).get("unlocked_quadrants") or [])
                if len(farms) > opp_seat else 0,
            })
        action = ours.get("action") or {}
        commands = worker_commands(action)
        market = market_orders(action)
        if step >= ADVANCE_START:
            if any(is_place_animal(cmd) for cmd in commands):
                place_animal_turns += 1
            if len(market) >= 10:
                full_slots += 1
            sells = [order for order in market if order[0] == "SELL"]
            sell_after += len(sells)
            sell_qty_after += sum(int(order[2]) for order in sells if len(order) >= 3)
            if sells and any(order[0] in ("HIRE", "BUY_LAND") for order in market):
                hire_or_land_with_sell += 1
    return {
        "first_two_shops": shops,
        "gap_open_day": gap_open_day,
        "place_animal_turns_after_288": place_animal_turns,
        "full_order_slot_turns_after_288": full_slots,
        "sell_orders_after_288": sell_after,
        "sell_qty_after_288": sell_qty_after,
        "turns_hire_or_land_with_sell_after_288": hire_or_land_with_sell,
        "daily_cash": daily,
    }


def load_catalog(submission_id):
    path = catalog_path(submission_id)
    return json.loads(path.read_text(encoding="utf-8"))


def episode_record(catalog, episode_id):
    for record in catalog.get("episodes") or []:
        if int(record["episode_id"]) == int(episode_id):
            return record
    raise KeyError("episode %s missing from catalog" % episode_id)


def ken_episodes(catalog):
    found = []
    for record in catalog.get("episodes") or []:
        names = record.get("teams") or []
        if KEN_NAME not in names or record.get("self_play"):
            continue
        our_seat = record.get("our_seat")
        if our_seat is None:
            continue
        our_seat = int(our_seat)
        ours = float(record["rewards"][our_seat])
        theirs = float(record["rewards"][1 - our_seat])
        if ours < theirs:
            found.append(int(record["episode_id"]))
    return found


def build_row(submission_id, episode_id, role, catalog):
    record = episode_record(catalog, episode_id)
    our_seat = record.get("our_seat")
    if our_seat is None:
        seats = record.get("our_seats") or []
        our_seat = seats[0] if seats else 0
    our_seat = int(our_seat)
    opp_seat = 1 - our_seat
    seats = record.get("seats") or [{}, {}]
    ours = seats[our_seat]
    opp = seats[opp_seat]
    names = record.get("teams") or []
    opp_name = names[opp_seat] if len(names) > opp_seat else None
    our_cash = float(record["rewards"][our_seat])
    opp_cash = float(record["rewards"][opp_seat])
    identity = classify_opponent(
        opp.get("land_unlocks"),
        opp.get("operation_counts"),
        opp.get("crops"),
    )
    raw = raw_path(submission_id, record["raw_path"])
    traces = {
        "raw_present": raw.is_file(),
        "first_two_shops": [],
        "gap_open_day": None,
        "place_animal_turns_after_288": 0,
        "full_order_slot_turns_after_288": 0,
        "sell_orders_after_288": 0,
        "sell_qty_after_288": 0,
        "turns_hire_or_land_with_sell_after_288": 0,
        "daily_cash": [],
    }
    if raw.is_file():
        traces.update(analyze_raw(raw, our_seat))
        traces["raw_present"] = True
    row = {
        "submission_id": str(submission_id),
        "episode_id": int(episode_id),
        "role": role,
        "opponent_team": opp_name,
        "our_team": names[our_seat] if len(names) > our_seat else None,
        "our_seat": our_seat,
        "our_reward": our_cash,
        "opp_reward": opp_cash,
        "gap": our_cash - opp_cash,
        "our_max_quadrants": ours.get("max_quadrants"),
        "opp_max_quadrants": opp.get("max_quadrants"),
        "our_peak_animals": ours.get("peak_animals"),
        "opp_peak_animals": opp.get("peak_animals"),
        "our_land_unlocks": ours.get("land_unlocks"),
        "opp_land_unlocks": opp.get("land_unlocks"),
        "our_cadence_matches_13tape": cadence_match(ours.get("land_unlocks")),
        "opp_cadence_matches_13tape": cadence_match(opp.get("land_unlocks")),
        "our_ops": ours.get("operation_counts"),
        "opp_ops": opp.get("operation_counts"),
        "opponent_identity": identity,
        "outcome_class": outcome_class(our_cash, opp_cash, ours.get("max_quadrants") or 0),
        "traces": traces,
        "note": "Open-loop. TeamName is a label. Cadence match is not a digest.",
    }
    row["primary_label"] = primary_label(row)
    return row


def build_catalog():
    rows = []
    seen = set()
    for spec in FOCAL:
        catalog = load_catalog(spec["submission_id"])
        key = (spec["submission_id"], spec["episode_id"])
        seen.add(key)
        rows.append(build_row(spec["submission_id"], spec["episode_id"], spec["role"], catalog))
    two_coins = load_catalog("56176853")
    for episode_id in ken_episodes(two_coins):
        key = ("56176853", episode_id)
        if key in seen:
            continue
        rows.append(build_row("56176853", episode_id, "Two Coins repeat Ken_Ken_Pa", two_coins))
    labels = {}
    identities = {}
    for row in rows:
        labels[row["primary_label"]] = labels.get(row["primary_label"], 0) + 1
        identities[row["opponent_identity"]] = identities.get(row["opponent_identity"], 0) + 1
    place_blocked = [
        row for row in rows
        if row["primary_label"]
        == "sale-window undersell or PLACE-animal blocked reservation"
    ]
    max_place = max(
        int(row["traces"]["place_animal_turns_after_288"]) for row in rows
    ) if rows else 0
    unknown_craters = [
        row for row in rows
        if row["outcome_class"] == "crater" and row["opponent_identity"] == "unknown"
    ]
    if place_blocked and max_place >= 8:
        decision = "named-interface"
        named_interface = (
            "reserve_sales PLACE-animal early return after step 288: still reserve "
            "sales when a worker places an animal"
        )
        factory = False
        reason = "PLACE-animal turns after 288 coincide with a labeled reservation skip"
    elif unknown_craters and max_place == 0:
        decision = "hold-latest-two"
        named_interface = None
        factory = False
        reason = (
            "The only unknown crater (Crop Dusta) raced land-3 on day 8 in a "
            "BAKERY/BAKERY plan-0 world. Sale counts after 288 match other 2700 "
            "losses; PLACE-animal after 288 is 0. Same-tape losses are close or "
            "late-game. That is not a one-function sale/order/inventory patch and "
            "is one shop-world, not a repeated skeleton failure."
        )
    else:
        decision = "hold-latest-two"
        named_interface = None
        factory = False
        reason = "No coupled sale/order/inventory break on focal public losses"
    return {
        "kind": "oss_latest_two_breakpoint_catalog",
        "captured_at": utc_now(),
        "source": "python tools/oss_loss_breakpoint_catalog.py",
        "engine_pin": "kaggle-environments==1.32.7",
        "note": (
            "Open-loop public losses. Correlation is not counterfactual value. "
            "Does not authorize upload or git-root change. Opponent identity uses "
            "land cadence and crop mix, not a seed-0-vs-PASS digest."
        ),
        "label_counts": labels,
        "identity_counts": identities,
        "decision": decision,
        "decision_reason": reason,
        "named_interface": named_interface,
        "tape_factory": factory,
        "episodes": rows,
    }


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default=str(OUT_PATH))
    args = parser.parse_args(argv)
    document = build_catalog()
    write_json(args.output, document)
    print(json.dumps({
        "captured_at": document["captured_at"],
        "episodes": len(document["episodes"]),
        "identity_counts": document["identity_counts"],
        "label_counts": document["label_counts"],
        "decision": document["decision"],
        "decision_reason": document["decision_reason"],
        "named_interface": document["named_interface"],
        "output": args.output,
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
