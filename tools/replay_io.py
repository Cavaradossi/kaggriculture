"""Shared, strict replay parsing for offline governance and analysis tools."""
from __future__ import annotations

import hashlib
import json
import os
from collections import Counter


SCHEMA_VERSION = 1
_STRUCTURES = {"COOP", "PASTURE"}


class ReplayError(ValueError):
    pass


def sha256_file(path):
    digest = hashlib.sha256()
    with open(path, "rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_episode(path):
    with open(path, encoding="utf-8") as source:
        replay = json.load(source)
    if not isinstance(replay, dict):
        raise ReplayError(f"not an episode object: {path}")
    info = replay.get("info")
    if not isinstance(info, dict) or info.get("EpisodeId") is None:
        raise ReplayError(f"missing info.EpisodeId: {path}")
    names = info.get("TeamNames")
    if not isinstance(names, list) or len(names) < 2 or not all(isinstance(n, str) for n in names[:2]):
        raise ReplayError(f"missing two-seat info.TeamNames: {path}")
    if not isinstance(replay.get("steps"), list):
        raise ReplayError(f"missing steps list: {path}")
    if not isinstance(replay.get("rewards"), list) or len(replay["rewards"]) < 2:
        raise ReplayError(f"missing two-seat rewards: {path}")
    if not isinstance(replay.get("statuses"), list) or len(replay["statuses"]) < 2:
        raise ReplayError(f"missing two-seat statuses: {path}")
    if any(isinstance(value, bool) or not isinstance(value, (int, float, type(None)))
           for value in replay["rewards"][:2]):
        raise ReplayError(f"invalid two-seat rewards: {path}")
    if any(not isinstance(value, str) for value in replay["statuses"][:2]):
        raise ReplayError(f"invalid two-seat statuses: {path}")
    for index, row in enumerate(replay["steps"]):
        if not isinstance(row, list) or len(row) < 2:
            raise ReplayError(f"malformed steps row {index}: {path}")
    return replay


def discover_episode_files(path, strict=False):
    if os.path.isfile(path):
        return [os.path.abspath(path)]
    found = []
    for root, dirs, files in os.walk(path):
        dirs.sort()
        for name in sorted(files):
            if not name.endswith(".json"):
                continue
            candidate = os.path.join(root, name)
            try:
                load_episode(candidate)
            except (ReplayError, json.JSONDecodeError) as error:
                if strict:
                    raise ReplayError(f"invalid replay JSON {candidate}: {error}") from error
                continue
            found.append(os.path.abspath(candidate))
    return found


def find_episode_file(root, episode_id):
    episode_id = int(episode_id)
    matches = []
    for path in discover_episode_files(root):
        try:
            if int(load_episode(path)["info"]["EpisodeId"]) == episode_id:
                matches.append(path)
        except (TypeError, ValueError):
            continue
    if not matches:
        raise FileNotFoundError(f"episode {episode_id} not found under {root}")
    if len(matches) > 1:
        raise ReplayError(f"duplicate episode {episode_id}: {matches}")
    return matches[0]


def _team_match_set(team):
    from tools.operator_identity import is_our_team_name, team_name_aliases

    if is_our_team_name(team):
        return set(team_name_aliases())
    return {team}


def team_seat(replay, team):
    names = replay.get("info", {}).get("TeamNames", [])
    if not isinstance(names, list):
        raise ReplayError(f"invalid TeamNames: {names!r}")
    wanted = _team_match_set(team)
    matches = [index for index, name in enumerate(names) if name in wanted]
    if len(matches) != 1:
        raise ReplayError(f"team {team!r} must match exactly one seat; names={names!r}")
    return matches[0]


def team_seats(replay, team):
    names = replay.get("info", {}).get("TeamNames", [])
    if not isinstance(names, list):
        raise ReplayError(f"invalid TeamNames: {names!r}")
    wanted = _team_match_set(team)
    matches = [index for index, name in enumerate(names) if name in wanted]
    if not matches:
        raise ReplayError(f"team {team!r} not found; names={names!r}")
    return matches


def iter_commands(action):
    if not isinstance(action, dict):
        return
    farmer = action.get("farmer")
    if isinstance(farmer, list) and farmer:
        yield farmer
    hands = action.get("hands")
    if isinstance(hands, list):
        for command in hands:
            if isinstance(command, list) and command:
                yield command
    market = action.get("market")
    if isinstance(market, list):
        for command in market:
            if isinstance(command, list) and command:
                yield command


def _seat_metrics(replay, seat):
    peak_plants = peak_structures = peak_animals = max_quadrants = 0
    final_money = None
    crops = set()
    op_counts = Counter()
    land_unlocks = []
    previous_quadrants = 0
    for index, row in enumerate(replay["steps"]):
        if not isinstance(row, list) or len(row) <= seat or not isinstance(row[seat], dict):
            continue
        seat_step = row[seat]
        observation = seat_step.get("observation") or {}
        farms = observation.get("farms") or []
        if len(farms) > seat and isinstance(farms[seat], dict):
            farm = farms[seat]
            quadrants = len(farm.get("unlocked_quadrants") or [])
            max_quadrants = max(max_quadrants, quadrants)
            if quadrants > previous_quadrants:
                land_unlocks.append({
                    "step_index": index,
                    "day": observation.get("day"),
                    "hour": observation.get("hour"),
                    "total_quadrants": quadrants,
                    "extra_land_count": max(0, quadrants - 1),
                })
                previous_quadrants = quadrants
            final_money = farm.get("money", final_money)
            plants = structures = animals = 0
            tile_rows = farm.get("tiles") or []
            if not isinstance(tile_rows, list):
                raise ReplayError("farm.tiles must be a list")
            for tile_row in tile_rows:
                if not isinstance(tile_row, list):
                    raise ReplayError("farm tile row must be a list")
                for tile in tile_row:
                    if not isinstance(tile, dict):
                        continue
                    if tile.get("kind") == "PLANT":
                        plants += 1
                        if tile.get("crop"):
                            crops.add(tile["crop"])
                    elif tile.get("kind") in _STRUCTURES:
                        structures += 1
                        animals += int(bool(tile.get("animal")))
            peak_plants = max(peak_plants, plants)
            peak_structures = max(peak_structures, structures)
            peak_animals = max(peak_animals, animals)
        for command in iter_commands(seat_step.get("action")):
            op_counts[str(command[0])] += 1
    return {
        "seat": seat,
        "team": (replay.get("info", {}).get("TeamNames") or [None, None])[seat],
        "reward": replay["rewards"][seat],
        "final_money": final_money,
        "max_quadrants": max_quadrants,
        "land_unlocks": land_unlocks,
        "peak_plants": peak_plants,
        "peak_structures": peak_structures,
        "peak_animals": peak_animals,
        "crops": sorted(crops),
        "operation_counts": dict(sorted(op_counts.items())),
    }


def episode_record(path, raw_root, team=None):
    try:
        replay = load_episode(path)
    except (ReplayError, json.JSONDecodeError, OSError, TypeError, ValueError) as exc:
        if isinstance(exc, ReplayError):
            raise
        raise ReplayError(f"invalid replay {path}: {exc}") from exc
    info = replay["info"]
    names = list(info.get("TeamNames") or [])
    our_seats = team_seats(replay, team) if team is not None else []
    our_seat = our_seats[0] if len(our_seats) == 1 else None
    try:
        seats = [_seat_metrics(replay, seat) for seat in range(2)]
    except (IndexError, TypeError, ValueError, KeyError) as exc:
        raise ReplayError(f"malformed replay metrics {path}: {exc}") from exc
    relative = os.path.relpath(os.path.abspath(path), os.path.abspath(raw_root)).replace(os.sep, "/")
    return {
        "episode_id": int(info["EpisodeId"]),
        "seed": info.get("seed"),
        "teams": names,
        "rewards": list(replay["rewards"][:2]),
        "statuses": list((replay.get("statuses") or [])[:2]),
        "module_version": replay.get("module_version"),
        "our_seat": our_seat,
        "our_seats": our_seats,
        "self_play": len(our_seats) == 2,
        "raw_path": relative,
        "bytes": os.path.getsize(path),
        "sha256": sha256_file(path),
        "seats": seats,
    }


def build_collection(paths, raw_root, team=None):
    records = [episode_record(path, raw_root=raw_root, team=team) for path in sorted(paths)]
    ids = [record["episode_id"] for record in records]
    duplicates = sorted(episode_id for episode_id, count in Counter(ids).items() if count > 1)
    if duplicates:
        raise ReplayError(f"duplicate episode ids: {duplicates}")
    return sorted(records, key=lambda record: record["episode_id"])


def collection_summary(records):
    summary = {"episodes": len(records), "bytes": sum(record["bytes"] for record in records)}
    ours = []
    opponents = []
    wins = 0
    self_play = 0
    quadrant_counts = Counter()
    for record in records:
        seat = record.get("our_seat")
        if seat is None:
            self_play += int(bool(record.get("self_play")))
            continue
        other = 1 - seat
        ours.append(float(record["rewards"][seat]))
        opponents.append(float(record["rewards"][other]))
        wins += record["rewards"][seat] > record["rewards"][other]
        quadrant_counts[record["seats"][seat]["max_quadrants"]] += 1
    if ours:
        ordered = sorted(ours)
        middle = len(ordered) // 2
        median = (ordered[middle] if len(ordered) % 2
                  else (ordered[middle - 1] + ordered[middle]) / 2)
        summary.update({
            "wins": wins,
            "win_rate": wins / len(ours),
            "our_reward_mean": sum(ours) / len(ours),
            "our_reward_median": median,
            "our_reward_min": min(ours),
            "our_reward_max": max(ours),
            "opponent_reward_mean": sum(opponents) / len(opponents),
            "our_max_quadrants_histogram": {
                str(key): quadrant_counts[key] for key in sorted(quadrant_counts)
            },
        })
    summary["self_play_episodes"] = self_play
    return summary
