"""Census of terminal sell requests that the shed could not fill, and what they cost.

The engine aborts a player's remaining market orders for the turn as soon as one unit of
an order cannot be committed. A ``SELL`` of goods the shed does not hold is therefore not
harmless: it takes the rest of that turn's orders down with it. In the last steps of the
season there is no later turn to recover the loss.

This walks recorded episodes and reports, per seat, the short units by product and by day,
the follow-on orders that were dropped behind a failing order, and the quoted value of the
goods that were still in the shed when the game ended unrecoverably.
"""
from __future__ import annotations

import argparse
import collections
import datetime as dt
import hashlib
import json
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in __import__("sys").path:
    __import__("sys").path.insert(0, str(ROOT))

from tools.terminal_exit_solver import ENGINE, FLOOR  # noqa: E402


def quote(item, inventory):
    """The pinned engine's own price for one unit at this market inventory."""
    return max(FLOOR, ENGINE.market_price(item, inventory))

WINDOW_START = 624
LAST_STEP = 718


def audit_episode(steps, seat, window_start=WINDOW_START, last_step=LAST_STEP):
    short_by_item = collections.Counter()
    short_by_day = collections.Counter()
    dropped_orders = 0
    dropped_value = 0
    failing_requests = []
    for step in range(window_start, min(last_step + 1, len(steps))):
        observation = steps[step - 1][seat]["observation"]
        shed = {item: int(qty or 0) for item, qty in
                ((observation.get("private") or {}).get("shed") or {}).items()}
        market_inventory = observation["market"]["inventory"]
        action = steps[step][seat].get("action") or {}
        halted = False
        for order in action.get("market") or []:
            if halted and order:
                dropped_orders += 1
                if order[0] == "SELL" and len(order) >= 3 and step >= last_step - 24:
                    item, quantity = order[1], int(order[2] or 0)
                    available = min(quantity, shed.get(item, 0))
                    dropped_value += available * quote(item, int(market_inventory.get(item, ENGINE.MARKET_PARAMS[item]["I0"])))
                continue
            if not order or order[0] != "SELL" or len(order) < 3:
                continue
            item, quantity = order[1], max(0, int(order[2] or 0))
            have = shed.get(item, 0)
            if quantity > have:
                short_by_item[item] += quantity - have
                short_by_day[step // 24 + 1] += quantity - have
                halted = True
                failing_requests.append({
                    "step": step, "day": step // 24 + 1, "item": item,
                    "requested": quantity, "held": have,
                })
            else:
                shed[item] = have - quantity
    return {
        "short_units_total": sum(short_by_item.values()),
        "short_units_by_item": dict(sorted(short_by_item.items())),
        "short_units_by_day": dict(sorted(short_by_day.items())),
        "unfillable_requests": failing_requests,
        "follow_on_orders_dropped": dropped_orders,
        "dropped_sellable_value_last_day": dropped_value,
    }


def run(replay_dir, limit=None):
    paths = sorted(Path(replay_dir).glob("*.json"))
    if limit:
        paths = paths[:limit]
    episodes, seats = [], []
    for path in paths:
        raw = json.loads(path.read_text(encoding="utf-8"))
        if len(raw.get("steps", [])) < LAST_STEP + 1:
            continue
        for seat in (0, 1):
            audit = audit_episode(raw["steps"], seat)
            audit.update({"episode_id": raw.get("id"), "replay_sha256":
                          hashlib.sha256(path.read_bytes()).hexdigest(), "seat": seat})
            seats.append(audit)
            if seat == 0:
                episodes.append(path.name)
    short = [audit["short_units_total"] for audit in seats]
    dropped = [audit["follow_on_orders_dropped"] for audit in seats]
    value = [audit["dropped_sellable_value_last_day"] for audit in seats]
    return {
        "kind": "terminal_exit_request_census",
        "captured_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "source": f"python tools/terminal_exit_request_census.py --replay-dir {replay_dir}",
        "episodes": len(episodes),
        "seat_audits": len(seats),
        "engine_source_sha256": hashlib.sha256(
            Path(ENGINE.__file__ if hasattr(ENGINE, "__file__") else ".").read_bytes()
        ).hexdigest() if hasattr(ENGINE, "__file__") else None,
        "short_units_per_seat_audit": {
            "mean": round(statistics.fmean(short), 2),
            "median": statistics.median(short),
            "max": max(short),
            "audits_with_at_least_one": sum(1 for value_ in short if value_ > 0),
        },
        "follow_on_orders_dropped_per_audit": {
            "mean": round(statistics.fmean(dropped), 2), "max": max(dropped),
            "audits_affected": sum(1 for count in dropped if count > 0),
        },
        "dropped_sellable_value_last_day_per_audit": {
            "mean": round(statistics.fmean(value), 2), "max": max(value),
            "audits_affected": sum(1 for amount in value if amount > 0),
        },
        "note": "short units are requested minus held, so they are a request-side measure, "
                "not a cash loss; the cash measure is the dropped value of orders that a "
                "failing request took down with it on the final day",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--replay-dir", type=Path, required=True)
    parser.add_argument("--limit", type=int)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    report = run(args.replay_dir, args.limit)
    text = json.dumps(report, ensure_ascii=False, indent=2)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text + "\n", encoding="utf-8")
    print(text[:2000])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
