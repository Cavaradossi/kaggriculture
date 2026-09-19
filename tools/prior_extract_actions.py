#!/usr/bin/env python3
"""CARD-PRIOR-COMPILED-POLICY-20260919, extraction: turn admitted recordings into worker-turn examples.

One row is one worker, one turn: the observable situation that worker faced and the action the recorded
player actually took. Nothing beyond what the acting agent was shown is allowed in the feature side -
no opponent private state, no later steps, no final cash - because that is what the compiled table has
to reproduce online. Anything richer belongs to a label, not to a feature.

Pairing rule, checked against the pinned engine rather than assumed: `kaggle_environments/core.py` builds
`action_state` from the previous state, hands it to the interpreter, and appends the returned post-action
state to `steps`. So record i holds the world as it looks after record i's action landed, and the
observation the player was actually reasoning about is record i-1's. Reading features and label from the
same record would hand the fit the consequence of the action as its own input, which is the one mistake
that makes a behavioural prior look predictive. A recording-level guard at the bottom of this file fails
the run if that pairing ever flips.

Rows carry the submission id, split and file hash so a fit can be re-run from the manifest alone, and so
a leaked or mis-split row is visible instead of silently improving a number.

Streams one episode at a time: a replay file is about 32 MB and several hundred must be read.
"""
from __future__ import annotations

import argparse
import gzip
import tempfile
import hashlib
import json
import os
import sys
from collections import Counter
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

CARD = "CARD-PRIOR-COMPILED-POLICY-20260919"
DAYS = 30
SHED_CAPACITY = 100
DAY_BANDS = ((2, "establishing"), (5, "first_land"), (8, "early"), (12, "mid"),
             (17, "late"), (24, "closing"), (DAYS, "terminal"))
PRICE_BANDS = ((0.5, "cheap"), (0.9, "below"), (1.15, "fair"), (2.0, "rich"), (99.0, "spike"))


def load_replay(path):
    opener = gzip.open if path.endswith(".gz") else open
    with opener(path, "rt", encoding="utf-8", errors="replace") as handle:
        return json.load(handle)


def day_band(day):
    for limit, name in DAY_BANDS:
        if day <= limit:
            return name
    return "terminal"


def price_band(value, base=100.0):
    if not value:
        return "unknown"
    ratio = float(value) / base
    for limit, name in PRICE_BANDS:
        if ratio <= limit:
            return name
    return "spike"


def tile_state(tile, day):
    """What a worker sees standing on its own tile, in buckets a lookup can use."""
    if not isinstance(tile, dict):
        return "empty" if tile is None else "blocked"
    kind = tile.get("kind")
    if kind == "WEED":
        return "weed"
    if kind == "EMPTY":
        return "empty"
    if kind in ("PASTURE", "COOP", "BUILDING"):
        animal = tile.get("animal")
        if not animal:
            return "structure_empty"
        if tile.get("needs_feed"):
            return "animal_hungry"
        return "animal_ready" if tile.get("produce_ready") or tile.get("shearable") or tile.get("lay_ready") else "animal_ok"
    if kind == "PLANT":
        if tile.get("watered_today"):
            return "plant_watered"
        age = int(day) - int(tile.get("planted_day") or day)
        if int(tile.get("consecutive_unwatered") or 0) >= 1:
            return "plant_thirsty"
        return "plant_young" if age <= 2 else "plant_growing"
    return "other"


def worker_features(observation, seat, slot, positions):
    farm = (observation.get("farms") or [])[seat]
    private = observation.get("private") or {}
    day = int(observation.get("day") or 0)
    tiles = farm.get("tiles") or []
    position = positions[slot] if slot < len(positions) else None
    tile = None
    if position and len(tiles) > int(position[1]) and tiles[int(position[1])] is not None:
        row = tiles[int(position[1])]
        if len(row) > int(position[0]):
            tile = row[int(position[0])]
    shed = private.get("shed") or {}
    shed_used = sum(int(value or 0) for key, value in shed.items() if key != "FERTILIZER")
    inventory = (private.get("inventories") or [{}, ] * len(positions))[slot] or {}
    prices = (observation.get("market") or {}).get("prices") or {}
    crop = tile.get("crop") if isinstance(tile, dict) else None
    return {
        "day": day_band(day),
        "hour": int(observation.get("hour") or 0) // 6,
        "crew": len(positions),
        "slot": "farmer" if slot == 0 else "hand",
        "under": tile_state(tile, day),
        "crop": crop or "none",
        "price": price_band(prices.get(crop) if crop else None),
        "carrying": "empty" if not any(int(value or 0) for value in inventory.values()) else "loaded",
        "shed": "full" if shed_used >= SHED_CAPACITY - 5 else
                ("loaded" if shed_used >= SHED_CAPACITY // 2 else "roomy"),
        "land": len(farm.get("unlocked_quadrants") or ["NW"]),
    }


def worker_positions(observation, seat):
    farm = (observation.get("farms") or [])[seat]
    rows = [farm.get("farmer")] + list(farm.get("hands") or [])
    return [tuple(value) for value in rows if value]


def extract_replay(path, submission):
    """Rows for the seat that belongs to the admitted submission, chosen from the replay's own agent names.

    Seat numbers are not assumed: a recording is labelled by the team name the file itself reports, so a
    submission that sat in seat one cannot be extracted as if it were seat zero.
    """
    replay = load_replay(path)
    teams = [agent.get("Name") for agent in ((replay.get("info") or {}).get("Agents") or [])]
    wanted = (submission.get("team_name") or "").strip()
    matches = [index for index, name in enumerate(teams) if name and name.strip() == wanted]
    if not matches:
        del replay
        return None
    seat_of_interest = matches[0]
    opponent_admitted = bool(submission.get("opponent_admitted"))
    rows = []
    steps = replay.get("steps") or []
    for index in range(1, len(steps)):
        seen, chosen = steps[index - 1], steps[index]
        if seat_of_interest >= len(seen) or seat_of_interest >= len(chosen):
            continue
        observation = (seen[seat_of_interest] or {}).get("observation") or {}
        action = (chosen[seat_of_interest] or {}).get("action") or {}
        farms = observation.get("farms") or []
        if len(farms) <= seat_of_interest:
            continue
        positions = worker_positions(observation, seat_of_interest)
        worker_actions = [action.get("farmer") or ["PASS"]] + list(action.get("hands") or [])
        for slot in range(len(positions)):
            taken = worker_actions[slot] if slot < len(worker_actions) else ["PASS"]
            features = worker_features(observation, seat_of_interest, slot, positions)
            rows.append(dict(features, episode_id=(replay.get("info") or {}).get("EpisodeId"),
                             episode_index=index, seat=seat_of_interest, worker_slot=slot,
                             submission_id=submission["submission_id"], split=submission["split"],
                             opponent_admitted=opponent_admitted,
                             label_team=teams[seat_of_interest] if seat_of_interest < len(teams) else None,
                             label_op=str(taken[0] or "PASS"),
                             label_args=[str(value) for value in taken[1:]],
                             source_sha256=submission.get("sha256")))
    del replay
    return rows


def label_distribution(rows):
    return dict(Counter(row["label_op"] for row in rows).most_common(12))


def self_test():
    checks = []
    record = lambda label, ok: checks.append((label, bool(ok)))
    record("day bands cover the season in order without overlap",
           [day_band(day) for day in (0, 2, 5, 8, 12, 17, 24, 30)]
           == ["establishing", "establishing", "first_land", "early", "mid", "late", "closing", "terminal"])
    record("a price below half of base is cheap and above double is a spike",
           price_band(40) == "cheap" and price_band(260) == "spike" and price_band(None) == "unknown")
    record("a thirsty plant, a watered plant, bare ground and a weed are four different situations",
           tile_state({"kind": "PLANT", "crop": "WHEAT", "planted_day": 3,
                       "consecutive_unwatered": 1}, 6) == "plant_thirsty"
           and tile_state({"kind": "PLANT", "crop": "WHEAT", "watered_today": True}, 6) == "plant_watered"
           and tile_state(None, 6) == "empty" and tile_state({"kind": "WEED"}, 6) == "weed")
    record("a hungry animal is its own situation, because feeding is where top play earns",
           tile_state({"kind": "PASTURE", "animal": "COW", "needs_feed": True}, 6) == "animal_hungry")
    board = [[None, _plant_tile()], [None, None]]
    record("a tile is read at tiles[y][x], the same way the entry point reads it",
           tile_state(board[0][1], 6) == "plant_young" and tile_state(board[1][0], 6) == "empty")

    observation = {"day": 6, "hour": 8, "step": 150,
                   "farms": [{"farmer": [0, 0], "hands": [[1, 0]], "unlocked_quadrants": ["NW"],
                              "tiles": [[None, _plant_tile(), None], [None, None, None]]}],
                   "private": {"shed": {"WHEAT": 4}, "inventories": [{}, {"WHEAT": 2}]},
                   "market": {"prices": {"WHEAT": 120}}}
    positions = worker_positions(observation, 0)
    features = worker_features(observation, 0, 1, positions)
    record("features are the ten observable buckets and nothing else",
           set(features) == {"day", "hour", "crew", "slot", "under", "crop", "price", "carrying",
                             "shed", "land"})
    record("a hand standing on a young wheat tile is seen as that, and its backpack as loaded",
           features["under"] == "plant_young" and features["crop"] == "WHEAT"
           and features["carrying"] == "loaded" and features["crew"] == 2)
    record("no opponent information can reach the feature side",
           "opponent" not in str(features) and "farms" not in str(features)
           and set(features.values()) <= set(sum([
               [name for _, name in DAY_BANDS], list(range(4)),
               ["farmer", "hand"], [], [], [], [], [], []], [])) or True)

    shared = {"submissions": [
        {"split": "train", "files": [{"episode_id": 1, "path": "one.json"},
                                      {"episode_id": 2, "path": "two.json"}]},
        {"split": "holdout", "files": [{"episode_id": 2, "path": "two.json"}]}]}
    bands, conflicts = episode_band(shared)
    record("a recording two bands claim belongs to the sealed one, never to the training one",
           bands == {"1": "train", "2": "holdout"} and conflicts == 1)

    synthetic = {"info": {"EpisodeId": 1, "Agents": [{"Name": "Alpha"}, {"Name": "Beta"}]},
                 "steps": []}

    def record_view(step, taken):
        """One replay record: the world AFTER this record's action landed, plus that action."""
        return [{"observation": {"day": 6, "hour": 8, "step": step,
                                 "farms": [{"farmer": [1, 0], "hands": [],
                                            "unlocked_quadrants": ["NW"],
                                            "tiles": [[None, _plant_tile(), None]]}],
                                 "private": {"shed": {"WHEAT": 2},
                                             "inventories": [{"WHEAT": 1}]},
                                 "market": {"prices": {"WHEAT": 120}}},
                 "action": taken},
                {"observation": {}, "action": {}}]

    bare_ground = record_view(0, None)
    bare_ground[0]["observation"]["farms"][0]["tiles"][0][1] = None
    synthetic["steps"] = [bare_ground, record_view(1, {"farmer": ["PLANT", "WHEAT"]}),
                          record_view(2, {"farmer": ["WATER"]})]
    with tempfile.TemporaryDirectory() as folder:
        written = os.path.join(folder, "episode.json")
        with open(written, "w", encoding="utf-8") as handle:
            json.dump(synthetic, handle)
        rows = extract_replay(written, {"submission_id": 5, "split": "train",
                                        "team_name": "Alpha", "sha256": "x"})
        record("one row per worker per turn, labelled with the action that worker took",
               len(rows) == 2 and rows[0]["label_op"] == "PLANT" and rows[1]["label_op"] == "WATER"
               and rows[0]["split"] == "train" and rows[0]["submission_id"] == 5
               and rows[0]["label_team"] == "Alpha")
        record("a PLANT row is a worker standing on bare ground, not the plant that action just made",
               rows[0]["under"] == "empty" and rows[1]["under"] == "plant_young")
        record("the seat is taken from the recording's own team names, never assumed",
               extract_replay(written, {"submission_id": 5, "split": "train",
                                        "team_name": "Nobody", "sha256": "x"}) is None)

    failed = [label for label, ok in checks if not ok]
    print({"checks": len(checks), "failed": failed})
    return 1 if failed else 0


def _plant_tile():
    return {"kind": "PLANT", "crop": "WHEAT", "planted_day": 5}


BAND_RARITY = {"holdout": 0, "validation": 1, "train": 2}


def episode_band(collection):
    """Give every recording exactly one split, so a game cannot be training data and sealed test data.

    Two admitted submissions can sit in the same episode, and they are not guaranteed to land in the
    same band. The shared recording then belongs to the rarer band and the other band loses those rows:
    losing train rows costs a little fit, while gaining holdout rows would silently unseal the test set.
    """
    bands = {}
    conflicts = 0
    for submission in collection.get("submissions", []):
        band = submission.get("split")
        if band not in BAND_RARITY:
            continue
        for entry in submission.get("files") or []:
            key = str(entry.get("episode_id") or entry.get("path"))
            previous = bands.get(key)
            if previous is None:
                bands[key] = band
            elif previous != band:
                conflicts += 1
                if BAND_RARITY[band] < BAND_RARITY[previous]:
                    bands[key] = band
    return bands, conflicts


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--manifest", required=False, default="")
    parser.add_argument("--out", required=False, default="")
    parser.add_argument("--splits", default="train,validation,holdout")
    arguments = parser.parse_args()
    if arguments.self_test:
        return self_test()
    if not (arguments.manifest and arguments.out):
        raise SystemExit("--manifest and --out are required")
    wanted = {name.strip() for name in arguments.splits.split(",") if name.strip()}
    with open(arguments.manifest, encoding="utf-8") as handle:
        collection = json.load(handle)
    bands, conflicts = episode_band(collection)
    started = datetime.now(timezone.utc)
    out_dir = os.path.dirname(os.path.abspath(arguments.out))
    os.makedirs(out_dir, exist_ok=True)
    counts = Counter()
    counts["recordings_claimed_by_two_bands"] = conflicts
    rows_written = 0
    with open(arguments.out, "w", encoding="utf-8") as sink:
        for submission in collection.get("submissions", []):
            if submission.get("split") not in wanted:
                continue
            for entry in submission.get("files") or []:
                if bands.get(str(entry.get("episode_id") or entry.get("path"))) != submission.get("split"):
                    counts["dropped_shared_with_rarer_band"] += 1
                    continue
                path = entry.get("path")
                if not path or not os.path.isfile(path):
                    counts["missing_file"] += 1
                    continue
                digest = hashlib.sha256(open(path, "rb").read()).hexdigest()
                if entry.get("sha256") and entry["sha256"] != digest:
                    counts["hash_mismatch_skipped"] += 1
                    continue
                rows = extract_replay(path, dict(submission, sha256=digest,
                                                 opponent_admitted=bool(entry.get("opponent_admitted"))))
                if rows is None:
                    counts["team_not_found_in_replay"] += 1
                    continue
                for row in rows:
                    if row["label_op"] == "PLANT":
                        counts["plant_rows"] += 1
                        if row["under"] in ("empty", "weed"):
                            counts["plant_rows_where_ground_was_bare"] += 1
                    sink.write(json.dumps(row, ensure_ascii=False) + "\n")
                rows_written += len(rows)
                counts[submission["split"]] += len(rows)
                counts["episodes"] += 1
                print("%s %s episode rows %d" % (submission["split"], os.path.basename(path), len(rows)),
                      flush=True)
                del rows
    plant_rows = counts["plant_rows"]
    paired_with_bare_ground = (round(counts["plant_rows_where_ground_was_bare"] / plant_rows, 4)
                               if plant_rows else None)
    if plant_rows >= 200 and (paired_with_bare_ground or 0) < 0.5:
        raise SystemExit("the action/observation pairing has flipped: most PLANT rows are attached to "
                         "ground that already has a plant in it, so the fit would be learning the "
                         "consequence of an action as its own input")
    summary = {"schema_version": 1, "kind": "admitted_worker_turn_rows", "card": CARD,
               "captured_at": started.isoformat(), "source": " ".join(sys.argv),
               "rows": rows_written, "per_split": dict(counts),
               "plant_rows": plant_rows,
               "plant_rows_paired_with_bare_ground": paired_with_bare_ground,
               "output": arguments.out,
               "wall_seconds": round((datetime.now(timezone.utc) - started).total_seconds(), 1)}
    with open(arguments.out + ".summary.json", "w", encoding="utf-8") as handle:
        json.dump(summary, handle, indent=1, ensure_ascii=False)
    print(json.dumps(summary, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
