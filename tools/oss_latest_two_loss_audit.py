#!/usr/bin/env python3
"""Summarize public wins/losses for latest-two isolated copies. Offline after sync."""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from tools.operator_identity import current_team_name  # noqa: E402


def _listing_types(snapshot):
    types = {}
    for row in snapshot.get("episode_listing_window") or []:
        eid = row.get("id")
        if eid is None:
            continue
        types[int(eid)] = str(row.get("type") or "")
    return types


def _outcome(record):
    seat = record.get("our_seat")
    if seat is None:
        return None
    ours = float(record["rewards"][seat])
    opp = float(record["rewards"][1 - seat])
    if ours > opp:
        return "W"
    if ours < opp:
        return "L"
    return "D"


def summarize(catalog):
    snapshot = catalog.get("submission_snapshot") or {}
    types = _listing_types(snapshot)
    public = []
    validation = []
    unknown = []
    for record in catalog.get("episodes") or []:
        kind = types.get(int(record["episode_id"]), "")
        if "VALIDATION" in kind:
            validation.append(record)
        elif "PUBLIC" in kind or not kind:
            public.append(record)
        else:
            unknown.append(record)
    public_non_self = [r for r in public if not r.get("self_play") and r.get("our_seat") is not None]
    counts = Counter(_outcome(r) for r in public_non_self)
    losses = [r for r in public_non_self if _outcome(r) == "L"]
    opp_names = Counter()
    loss_rows = []
    for record in losses:
        seat = record["our_seat"]
        names = record.get("teams") or []
        opp = names[1 - seat] if len(names) == 2 else None
        opp_names[str(opp)] += 1
        ours = float(record["rewards"][seat])
        theirs = float(record["rewards"][1 - seat])
        land = record["seats"][seat].get("land_unlocks") or []
        loss_rows.append({
            "episode_id": record["episode_id"],
            "opponent": opp,
            "our_reward": ours,
            "opp_reward": theirs,
            "gap": ours - theirs,
            "max_quadrants": record["seats"][seat].get("max_quadrants"),
            "peak_animals": record["seats"][seat].get("peak_animals"),
            "land_unlocks": land,
        })
    loss_rows.sort(key=lambda row: row["gap"])
    n = len(public_non_self)
    return {
        "submission_id": catalog.get("collection_id"),
        "team": catalog.get("team"),
        "snapshot_status": snapshot.get("status"),
        "snapshot_public_score": snapshot.get("public_score"),
        "snapshot_captured_at": snapshot.get("captured_at"),
        "listing_count": snapshot.get("episode_listing_count"),
        "catalog_episodes": len(catalog.get("episodes") or []),
        "validation_episodes": len(validation),
        "unknown_type_episodes": len(unknown),
        "public_non_self_play": n,
        "public_W": counts.get("W", 0),
        "public_D": counts.get("D", 0),
        "public_L": counts.get("L", 0),
        "public_win_rate": (counts.get("W", 0) / n) if n else None,
        "loss_opponent_histogram": dict(opp_names.most_common()),
        "worst_losses": loss_rows[:15],
        "all_losses": loss_rows,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("catalogs", nargs="+")
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    boards = []
    for path in args.catalogs:
        with open(path, encoding="utf-8") as handle:
            boards.append(summarize(json.load(handle)))
    document = {
        "kind": "latest_two_public_loss_audit",
        "captured_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "source": "python tools/oss_latest_two_loss_audit.py " + " ".join(args.catalogs),
        "operator_team": current_team_name(),
        "note": "Open-loop public window. Correlation is not counterfactual value. Does not authorize a patch or rotation.",
        "boards": boards,
    }
    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)
    with open(args.output, "w", encoding="utf-8") as handle:
        json.dump(document, handle, indent=2, ensure_ascii=False)
        handle.write("\n")
    print(json.dumps({
        "output": args.output,
        "boards": [
            {
                "id": b["submission_id"],
                "WDL": [b["public_W"], b["public_D"], b["public_L"]],
                "win_rate": b["public_win_rate"],
                "loss_opponents": b["loss_opponent_histogram"],
            }
            for b in boards
        ],
    }, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    raise SystemExit(main())
