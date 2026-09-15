#!/usr/bin/env python3
"""Compare live Thomas replay actions with the frozen Tschinkel fixture.

The probe calls the frozen fixture on the observation stream recorded for a
Thomas seat, then compares its submitted action with the replayed Thomas action.
It is a lineage diagnostic, not a counterfactual win-rate claim.
"""

import argparse
import gzip
import hashlib
import importlib.util
import inspect
import json
from datetime import datetime, timezone
from pathlib import Path


WATCH_STEPS = (226, 360, 433)


def read_json(path):
    path = Path(path)
    raw = path.read_bytes()
    if path.suffix == ".gz":
        text = gzip.decompress(raw).decode("utf-8")
    else:
        text = raw.decode("utf-8")
    return json.loads(text), hashlib.sha256(raw).hexdigest()


def load_fixture(path):
    spec = importlib.util.spec_from_file_location("frozen_tschinkel_fixture", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def canonical_action(action):
    return json.dumps(action, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def replay_path(root, raw_path):
    root = Path(root)
    plain = root / raw_path
    if plain.exists():
        return plain
    gz = root / (raw_path + ".gz")
    if gz.exists():
        return gz
    raise FileNotFoundError(f"missing replay {plain} or {gz}")


def thomas_seats(catalog, names):
    for episode in catalog.get("episodes") or []:
        for seat in episode.get("seats") or []:
            if seat.get("team") in names:
                yield episode, seat


def compare_episode(path, fixture_module, seat):
    replay, raw_sha256 = read_json(path)
    if hasattr(fixture_module, "_SESSION"):
        fixture_module._SESSION = None
    rows = []
    matches = 0
    observed = 0
    first_mismatches = []
    watch = {}
    for index, step_row in enumerate(replay.get("steps") or []):
        if not isinstance(step_row, list) or len(step_row) <= seat:
            continue
        item = step_row[seat] or {}
        observation = item.get("observation")
        actual = item.get("action")
        if not isinstance(observation, dict) or not isinstance(actual, dict):
            continue
        if len(inspect.signature(fixture_module.agent).parameters) == 1:
            expected = fixture_module.agent(observation)
        else:
            expected = fixture_module.agent(observation, None)
        same = canonical_action(actual) == canonical_action(expected)
        observed += 1
        if same:
            matches += 1
        elif len(first_mismatches) < 20:
            first_mismatches.append({
                "step": index,
                "actual": actual,
                "fixture": expected,
            })
        if index in WATCH_STEPS:
            session = getattr(fixture_module, "_SESSION", None)
            watch[index] = {
                "matched": same,
                "actual": actual,
                "fixture": expected,
                "fixture_tape": getattr(session, "current_tape", None),
                "day": observation.get("day"),
                "hour": observation.get("hour"),
            }
    rewards = [float(value or 0.0) for value in (replay.get("rewards") or [])[:2]]
    return {
        "episode_id": int(replay.get("info", {}).get("EpisodeId")),
        "seed": replay.get("info", {}).get("seed"),
        "teams": replay.get("info", {}).get("TeamNames"),
        "seat": seat,
        "raw_path": str(path).replace("\\", "/"),
        "raw_sha256": raw_sha256,
        "module_version": replay.get("module_version"),
        "statuses": replay.get("statuses"),
        "rewards": rewards,
        "observed_steps": observed,
        "matched_steps": matches,
        "match_rate": matches / observed if observed else None,
        "first_mismatches": first_mismatches,
        "watch_steps": watch,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--fixture", default="tests/fixtures/submissions/tschinkel/main.py")
    parser.add_argument("--out", required=True)
    parser.add_argument("--catalog", action="append", required=True)
    parser.add_argument("--raw-root", action="append", required=True)
    parser.add_argument("--team-name", action="append", default=["Thomas Tschinkel", "Thomas #2"])
    parser.add_argument("--max-per-name", type=int, default=0)
    args = parser.parse_args()

    if len(args.catalog) != len(args.raw_root):
        raise SystemExit("--catalog and --raw-root must be supplied in matching counts")

    fixture_path = Path(args.fixture)
    fixture_bytes = fixture_path.read_bytes()
    fixture_module = load_fixture(fixture_path)
    names = set(args.team_name)
    per_name_counts = {name: 0 for name in names}
    rows = []
    catalog_counts = []
    for catalog_path, raw_root in zip(args.catalog, args.raw_root):
        catalog = json.loads(Path(catalog_path).read_text(encoding="utf-8"))
        seen = []
        for episode, seat in thomas_seats(catalog, names):
            name = seat.get("team")
            if args.max_per_name and per_name_counts.get(name, 0) >= args.max_per_name:
                continue
            per_name_counts[name] = per_name_counts.get(name, 0) + 1
            path = replay_path(raw_root, episode["raw_path"])
            rows.append(compare_episode(path, fixture_module, int(seat["seat"])))
            seen.append({"episode_id": episode["episode_id"], "seat": seat["seat"], "team": name})
        catalog_counts.append({
            "catalog": catalog_path,
            "raw_root": raw_root,
            "matched_seats": seen,
        })

    perfect = sum(1 for row in rows if row["match_rate"] == 1.0)
    high = sum(1 for row in rows if row["match_rate"] is not None and row["match_rate"] >= 0.99)
    watch_matches = {
        str(step): sum(1 for row in rows if row["watch_steps"].get(step, {}).get("matched"))
        for step in WATCH_STEPS
    }
    payload = {
        "schema_version": 1,
        "kind": "tschinkel_live_lineage_probe",
        "captured_at": datetime.now(timezone.utc).isoformat(),
        "source": (
            "python tools/tschinkel_lineage_probe.py --fixture "
            f"{str(fixture_path).replace('\\', '/')} "
            + " ".join(
                f"--catalog {catalog} --raw-root {root}"
                for catalog, root in zip(args.catalog, args.raw_root)
            )
        ),
        "fixture": {
            "path": str(fixture_path).replace("\\", "/"),
            "source_sha256": hashlib.sha256(fixture_bytes).hexdigest(),
            "route_switches": [
                {"step": 226, "feature": "shop_YARN_STORE", "threshold": 1},
                {"step": 360, "feature": "px_CARROT", "threshold": 42},
                {"step": 433, "feature": "inv_MILK", "threshold": 10067},
            ],
        },
        "catalog_counts": catalog_counts,
        "summary": {
            "rows": len(rows),
            "perfect_action_matches": perfect,
            "match_rate_at_least_0_99": high,
            "watch_step_match_counts": watch_matches,
            "team_name_counts": per_name_counts,
        },
        "interpretation": (
            "Exact or near-exact action matches mean the live seat follows the "
            "frozen 56079695 Tschinkel fixture under its own recorded states. "
            "Mismatches at watch steps 226/360/433 are evidence that the live "
            "package changed or no longer follows that route-switch line."
        ),
        "rows": rows,
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"out": str(out), "rows": len(rows), "summary": payload["summary"]}, indent=2))


if __name__ == "__main__":
    main()
