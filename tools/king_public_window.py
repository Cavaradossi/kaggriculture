#!/usr/bin/env python3
"""Sync King 56079669 API-window replays via proxied kaggle.exe and classify losses.

Does not change agent(). Does not set NO_PROXY.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import io
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from tools.kaggle_proxy import run_kaggle_proxy  # noqa: E402
from tools.replay_catalog import manifest, write_manifest  # noqa: E402
from tools.replay_io import ReplayError, iter_commands, load_episode, team_seats  # noqa: E402

SUBMISSION_ID = 56079669
TEAM = "Hoo Woo"
KING_CLOCK = (6, 7, 151)


def _csv_rows(output, id_field):
    rows = []
    for row in csv.DictReader(io.StringIO(output)):
        value = str(row.get(id_field, ""))
        if value.isdigit():
            rows.append(row)
    return rows


def episode_listing(submission_id):
    result = run_kaggle_proxy("competitions", "episodes", str(submission_id), "-v")
    return sorted(_csv_rows(result.stdout, "id"), key=lambda row: int(row["id"]))


def submission_snapshot(submission_id):
    result = run_kaggle_proxy(
        "competitions", "submissions", "-c", "kaggriculture", "--csv")
    rows = _csv_rows(result.stdout, "ref")
    row = next((item for item in rows if int(item["ref"]) == int(submission_id)), None)
    if row is None:
        raise ValueError("submission %s not found" % submission_id)
    score = row.get("publicScore")
    return {
        "captured_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "description": row.get("description"),
        "submitted_at": row.get("date"),
        "status": row.get("status"),
        "public_score": float(score) if score not in (None, "") else None,
        "source": (
            ".venv/Scripts/kaggle.exe competitions submissions -c kaggriculture --csv"
        ),
    }


def _land2(unlocks):
    for item in unlocks or []:
        if int(item.get("extra_land_count") or 0) == 1:
            return (
                item.get("day"),
                item.get("hour"),
                item.get("step_index"),
            )
    return None


def _clock_tuple(land2):
    if land2 is None:
        return None
    return (int(land2[0] or 0), int(land2[1] or 0), int(land2[2] or 0))


def _early_build_pasture(replay, seat, max_step=2):
    for index, row in enumerate(replay.get("steps") or []):
        if index > max_step:
            break
        if not isinstance(row, list) or len(row) <= seat:
            continue
        action = row[seat].get("action") if isinstance(row[seat], dict) else None
        for command in iter_commands(action):
            if command and command[0] == "BUILD_PASTURE":
                return True
    return False


def _shops(replay, seat):
    steps = replay.get("steps") or []
    if not steps:
        return []
    last = steps[-1]
    if not isinstance(last, list) or len(last) <= seat or not isinstance(last[seat], dict):
        return []
    obs = last[seat].get("observation") or {}
    return list((obs.get("town") or {}).get("unlocked_shops") or [])


def classify_episode(record, raw_root, team):
    path = os.path.join(raw_root, record["raw_path"])
    replay = load_episode(path)
    seats = team_seats(replay, team)
    if len(seats) != 1:
        return None
    our = seats[0]
    opp = 1 - our
    our_seat = record["seats"][our]
    opp_seat = record["seats"][opp]
    our_land2 = _clock_tuple(_land2(our_seat.get("land_unlocks")))
    opp_land2 = _clock_tuple(_land2(opp_seat.get("land_unlocks")))
    our_sell = int((our_seat.get("operation_counts") or {}).get("SELL") or 0)
    opp_sell = int((opp_seat.get("operation_counts") or {}).get("SELL") or 0)
    our_cash = our_seat.get("final_money")
    opp_cash = opp_seat.get("final_money")
    our_reward = float(record["rewards"][our])
    opp_reward = float(record["rewards"][opp])
    won = our_reward > opp_reward
    same_clock = our_land2 == KING_CLOCK and opp_land2 == KING_CLOCK
    early_land = bool(opp_land2 and (opp_land2[0] < 6 or (
        opp_land2[0] == 6 and opp_land2[2] < 151)))
    t1_pasture = _early_build_pasture(replay, opp)
    other_basin = early_land or t1_pasture
    sell_ratio = (opp_sell / our_sell) if our_sell else None
    our_plants = int(our_seat.get("peak_plants") or 0)
    opp_plants = int(opp_seat.get("peak_plants") or 0)
    our_animals = int(our_seat.get("peak_animals") or 0)
    opp_animals = int(opp_seat.get("peak_animals") or 0)
    if not won:
        if sell_ratio is not None and sell_ratio >= 1.5:
            loss_shape = "market_occupancy"
        elif opp_plants >= our_plants + 8 or opp_animals >= our_animals + 3:
            loss_shape = "asset_trajectory"
        else:
            loss_shape = "tape_or_cash_mismatch"
    else:
        loss_shape = None
    shops = _shops(replay, our)
    return {
        "episode_id": record["episode_id"],
        "self_play": bool(record.get("self_play")),
        "our_seat": our,
        "opponent": opp_seat.get("team"),
        "won": won,
        "our_reward": our_reward,
        "opponent_reward": opp_reward,
        "margin": our_reward - opp_reward,
        "our_land2": list(our_land2) if our_land2 else None,
        "opponent_land2": list(opp_land2) if opp_land2 else None,
        "same_clock": same_clock,
        "opponent_early_land": early_land,
        "opponent_t1_build_pasture": t1_pasture,
        "other_basin": other_basin,
        "our_sell": our_sell,
        "opponent_sell": opp_sell,
        "our_final_money": our_cash,
        "opponent_final_money": opp_cash,
        "our_peak_plants": our_plants,
        "opponent_peak_plants": opp_plants,
        "our_peak_animals": our_animals,
        "opponent_peak_animals": opp_animals,
        "shops": shops,
        "yarn_in_shops": any(str(name).startswith("YARN") for name in shops),
        "loss_shape": loss_shape,
    }


def require_listing_coverage(document, listing):
    listed_ids = {int(row["id"]) for row in listing}
    cataloged_ids = {record["episode_id"] for record in document["episodes"]}
    if not listed_ids <= cataloged_ids:
        raise ReplayError(
            "episode listing/catalog coverage failure: missing=%s"
            % sorted(listed_ids - cataloged_ids)
        )


def _answers(public_rows):
    losses = [row for row in public_rows if not row["won"]]
    n_loss = len(losses)
    n_same = sum(1 for row in losses if row["same_clock"])
    n_other = sum(1 for row in losses if row["other_basin"])
    shapes = {}
    for row in losses:
        key = row["loss_shape"] or "unknown"
        shapes[key] = shapes.get(key, 0) + 1
    named_change = None
    if n_loss == 0:
        q1 = "no public losses in this API window"
        q2 = "no public losses in this API window"
        q3 = "no public losses in this API window"
    else:
        q1 = (
            "losses are mostly same-clock land2 (6,7,151)"
            if n_same >= max(1, (n_loss + 1) // 2)
            else "losses are not mostly King-clock land2 (6,7,151)"
        )
        q2 = (
            "some losses look like the other basin (earlier land2 or t=1 BUILD_PASTURE)"
            if n_other
            else "no loss in this window shows earlier land2 or t=1 BUILD_PASTURE"
        )
        top_shape = max(shapes, key=shapes.get) if shapes else "unknown"
        q3 = "dominant open-loop loss shape is %s (counts=%s)" % (
            top_shape, shapes)
        if n_same >= max(1, (n_loss + 1) // 2) and top_shape == "market_occupancy":
            named_change = (
                "King market-order occupancy vs same-clock stronger tapes"
            )
        elif n_other >= max(1, (n_loss + 1) // 2):
            named_change = None
    return {
        "same_clock": q1,
        "other_basin": q2,
        "loss_shape": q3,
        "named_unique_change": named_change,
        "n_public": len(public_rows),
        "n_wins": sum(1 for row in public_rows if row["won"]),
        "n_losses": n_loss,
        "loss_same_clock": n_same,
        "loss_other_basin": n_other,
        "loss_shapes": shapes,
    }


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--submission-id", type=int, default=SUBMISSION_ID)
    parser.add_argument("--team", default=TEAM)
    parser.add_argument("--replay-root", default="replay")
    parser.add_argument("--catalog-root", default="replay_catalog")
    parser.add_argument("--no-download", action="store_true")
    args = parser.parse_args(argv)

    destination = os.path.join(
        args.replay_root, "submissions", str(args.submission_id), "episodes")
    os.makedirs(destination, exist_ok=True)
    listing = episode_listing(args.submission_id)
    print("listed %s episodes" % len(listing), flush=True)
    if not args.no_download:
        pending = []
        for row in listing:
            episode_id = int(row["id"])
            path = os.path.join(destination, "episode-%s-replay.json" % episode_id)
            if os.path.isfile(path) and os.path.getsize(path) > 0:
                continue
            pending.append(episode_id)

        def _download(episode_id, attempts=4):
            last_error = None
            for attempt in range(1, attempts + 1):
                print("download episode %s attempt %s" % (episode_id, attempt), flush=True)
                result = run_kaggle_proxy(
                    "competitions", "replay", str(episode_id), "-p", destination,
                    timeout=300, check=False,
                )
                path = os.path.join(destination, "episode-%s-replay.json" % episode_id)
                if result.returncode == 0 and os.path.isfile(path) and os.path.getsize(path) > 0:
                    return episode_id
                last_error = (result.stderr or result.stdout or "empty")[:400]
            raise RuntimeError("replay %s failed: %s" % (episode_id, last_error))

        workers = min(8, max(1, len(pending)))
        print("download pending=%s workers=%s" % (len(pending), workers), flush=True)
        if pending:
            with ThreadPoolExecutor(max_workers=workers) as pool:
                futures = [pool.submit(_download, episode_id) for episode_id in pending]
                for future in as_completed(futures):
                    future.result()
    snapshot = submission_snapshot(args.submission_id)
    snapshot["episode_listing_window"] = listing
    snapshot["episode_listing_scope"] = "latest_api_window"
    snapshot["episode_listing_count"] = len(listing)
    snapshot["listing_complete"] = True
    snapshot["listing_complete_scope"] = "latest_api_window"
    snapshot["kind"] = "submission_window"
    snapshot["source"] = (
        ".venv/Scripts/kaggle.exe competitions episodes %s -v" % args.submission_id
    )
    document = manifest(
        destination, "submission", args.submission_id, team=args.team,
        lineage={"git_commit": "10b6df5"}, snapshot=snapshot,
    )
    require_listing_coverage(document, listing)
    catalog_path = os.path.join(
        args.catalog_root, "submissions", "%s.json" % args.submission_id)
    write_manifest(document, catalog_path)
    rows = []
    for record in document["episodes"]:
        classified = classify_episode(record, destination, args.team)
        if classified is not None:
            rows.append(classified)
    public_rows = [row for row in rows if not row["self_play"]]
    payload = {
        "kind": "king_public_window_stratification",
        "captured_at": snapshot["captured_at"],
        "source": snapshot["source"],
        "submission_id": args.submission_id,
        "team": args.team,
        "public_score": snapshot.get("public_score"),
        "listing_count": len(listing),
        "catalog_path": catalog_path.replace("\\", "/"),
        "answers": _answers(public_rows),
        "episodes": public_rows,
    }
    out_path = os.path.join(
        args.catalog_root, "references", "king-public-window-56079669.json")
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2, sort_keys=True)
        handle.write("\n")
    print(json.dumps(payload["answers"], ensure_ascii=False, indent=2))
    print("catalog: %s" % catalog_path)
    print("stratification: %s" % out_path)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(str(exc), file=sys.stderr)
        raise
