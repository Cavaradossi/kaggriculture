#!/usr/bin/env python3
"""CARD-TAPE-COMPILER-LAYER-20260919, stage S2: compile action tapes out of public episodes.

The entry point this card builds on already consumes a compiled artifact -- 13 recorded 719-turn
action tapes chosen by a one-feature lookup -- and those 13 tapes have no generator recorded anywhere
in this repository. This tool is that generator, for our own tapes: it reads public episode replays,
extracts one seat's action sequence per step, keeps the provenance, and emits a tape file plus a
manifest that says where every tape came from and how much crew each one assumes.

Operator ruling recorded for this card: mining published replays for trajectories is in scope, and a
self-developed method may consume a compiled lookup online. What this tool must therefore be honest
about is that a mined tape is someone else's trajectory in someone else's game. Playing it blind from
our opening diverges immediately; the value of the artifact is that the divergence becomes measurable,
not that the source episode's cash transfers.

Read-only over the corpus, and it never patches the engine.
"""
from __future__ import annotations

import argparse
import glob
import gzip
import hashlib
import json
import os
import sys
from collections import Counter
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

CARD = "CARD-TAPE-COMPILER-LAYER-20260919"
TAPE_STEPS = 719
DEFAULT_CORPUS = r"D:/project/kaggriculture/replay/reference"
RUN_DIR = os.path.join(ROOT, "src", "agent", "experiments", "results", "tape_compiler_layer_20260919")


def open_replay(path):
    opener = gzip.open if path.endswith(".gz") else open
    with opener(path, "rt", encoding="utf-8", errors="replace") as handle:
        return json.load(handle)


def seat_tape(replay, seat):
    """One seat's action sequence, indexed the way the entry point indexes it: by observation step.

    Every step record carries the observation the seat acted against and the action it returned, so
    the pairing is read from the file rather than assumed, and a replay that omits a step shows up as
    an incomplete tape instead of a silently shifted one.
    """
    steps = replay.get("steps") or []
    tape = {}
    crew = {}
    for index, record in enumerate(steps):
        if seat >= len(record):
            return None, "seat_missing"
        state = record[seat]
        observation = state.get("observation") or {}
        action = state.get("action")
        step = observation.get("step", index)
        if not isinstance(action, dict) or "farmer" not in action:
            continue
        if not (0 <= int(step) < TAPE_STEPS):
            continue
        tape[int(step)] = {"farmer": list(action.get("farmer") or ["PASS"]),
                           "hands": [list(item) for item in (action.get("hands") or [])],
                           "market": [list(item) for item in (action.get("market") or [])]}
        crew[int(step)] = 1 + len(action.get("hands") or [])
    if len(tape) != TAPE_STEPS:
        return None, "incomplete_%d_of_%d" % (len(tape), TAPE_STEPS)
    return [tape[index] for index in range(TAPE_STEPS)], crew


def seat_summary(replay, seat):
    steps = replay.get("steps") or []
    last = steps[-1][seat] if steps and seat < len(steps[-1]) else {}
    observation = last.get("observation") or {}
    farms = observation.get("farms") or []
    money = None
    if seat < len(farms):
        money = (farms[seat] or {}).get("money")
    return {"reward": last.get("reward"), "final_money": money,
            "status": str(last.get("status")),
            "pass_fraction": None}


def episode_identity(replay, path):
    info = replay.get("info") or {}
    agents = [agent.get("Name") for agent in (info.get("Agents") or [])]
    with open(path, "rb") as handle:
        digest = hashlib.sha256(handle.read()).hexdigest()
    return {"episode_id": (replay.get("configuration") or {}).get("episode_id") or info.get("EpisodeId"),
            "teams": agents, "source_file": os.path.basename(path), "source_sha256": digest}


def mine(corpus, limit=200, teams=None):
    files = sorted(glob.glob(os.path.join(corpus, "*", "episodes", "*")))
    tapes = []
    refusals = Counter()
    folders = Counter()
    for path in files[:limit]:
        folders[path.split(os.sep)[-3]] += 1
        try:
            replay = open_replay(path)
        except Exception as error:
            refusals["unreadable_" + type(error).__name__] += 1
            continue
        identity = episode_identity(replay, path)
        for seat in (0, 1):
            team = (identity["teams"] + [None, None])[seat]
            if teams and team not in teams:
                refusals["team_not_selected"] += 1
                continue
            tape, reason = seat_tape(replay, seat)
            if tape is None:
                refusals[reason] += 1
                continue
            crew = [1 + len(step["hands"]) for step in tape]
            summary = seat_summary(replay, seat)
            actions = Counter(step["farmer"][0] for step in tape)
            if actions.get("PASS", 0) / TAPE_STEPS > 0.98:
                refusals["degenerate_all_pass"] += 1
                continue
            tapes.append({"identity": identity, "seat": seat, "team": team,
                          "tape_sha256": hashlib.sha256(
                              json.dumps(tape, separators=(",", ":")).encode()).hexdigest(),
                          "summary": summary, "crew_min": min(crew), "crew_max": max(crew),
                          "crew_by_step": crew, "farmer_action_histogram": dict(actions),
                          "tape": tape})
        del replay
    stats = {"files_total_in_corpus": len(files), "files_read": min(limit, len(files)),
             "folders_touched": dict(folders),
             "sampling_warning": ("the file limit read episodes from only one folder of %d present; "
                                  "results describe that pool, not the corpus"
                                  % len({path.split(os.sep)[-3] for path in files}))
             if len(folders) == 1 and len(files) > limit else None}
    return tapes, refusals, stats


def dedupe(tapes):
    best = {}
    for item in tapes:
        key = item["tape_sha256"]
        if key in best:
            continue
        best[key] = item
    return list(best.values())


def write_artifacts(tapes, out_dir, corpus, refusals, stats=None):
    os.makedirs(out_dir, exist_ok=True)
    tape_path = os.path.join(out_dir, "tapes_compiled.json")
    manifest_path = os.path.join(out_dir, "tapes_compiled_manifest.json")
    with open(tape_path, "w", encoding="utf-8") as handle:
        json.dump([item["tape"] for item in tapes], handle, separators=(",", ":"))
    manifest = {"schema_version": 1, "kind": "compiled_tape_manifest", "card": CARD,
                "captured_at": datetime.now(timezone.utc).isoformat(), "corpus": corpus,
                "tape_count": len(tapes), "source": " ".join(sys.argv),
                "refusals": dict(refusals),
                "distinct_tapes_before_selection": stats.get("distinct_tapes") if stats else None,
                "sampling": stats,
                "tapes": [{key: value for key, value in item.items() if key != "tape"}
                          for item in tapes]}
    with open(manifest_path, "w", encoding="utf-8") as handle:
        json.dump(manifest, handle, indent=1, ensure_ascii=False)
    return tape_path, manifest_path


def self_test():
    checks = []
    record = lambda label, ok: checks.append((label, bool(ok)))

    def replay_with(seat_actions, steps=TAPE_STEPS):
        return {"info": {"Agents": [{"Name": "TeamA"}, {"Name": "TeamB"}], "EpisodeId": 1},
                "configuration": {}, "steps": [
                    [{"action": seat_actions[0][index % len(seat_actions[0])],
                      "observation": {"step": index, "farms": [{}, {}]}, "reward": 0, "status": "ACTIVE"},
                     {"action": seat_actions[1][index % len(seat_actions[1])],
                      "observation": {"step": index, "farms": [{}, {}]}, "reward": 0, "status": "ACTIVE"}]
                    for index in range(steps)]}

    actions = ([{"farmer": ["WATER"], "hands": [["PASS"]], "market": []}] * TAPE_STEPS,
               [{"farmer": ["PASS"], "hands": [], "market": []}] * TAPE_STEPS)
    tape, reason = seat_tape(replay_with(actions), 0)
    record("a full 719-step action sequence becomes a tape with the entry point's own step indexing",
           tape is not None and len(tape) == TAPE_STEPS and tape[5]["hands"] == [["PASS"]])
    short = replay_with(actions)
    del short["steps"][100]
    tape_short, reason_short = seat_tape(short, 0)
    record("a replay missing one step is refused as incomplete rather than silently re-indexed",
           tape_short is None and reason_short.startswith("incomplete_718"))
    blind, _ = seat_tape(replay_with(actions), 1)
    record("an all-PASS seat extracts cleanly here so the caller can refuse it as degenerate, not lose it",
           blind is not None and all(step["farmer"] == ["PASS"] for step in blind))
    identity = episode_identity(replay_with(actions), os.path.join(ROOT, "main.py"))
    record("provenance carries episode id, both team names and the source file hash",
           identity["teams"] == ["TeamA", "TeamB"] and len(identity["source_sha256"]) == 64)
    duplicated = dedupe([{"tape_sha256": "a"}, {"tape_sha256": "a"}, {"tape_sha256": "b"}])
    record("identical tapes collapse to one entry so the count is not inflated by replays of the same policy",
           len(duplicated) == 2)
    import tempfile
    with tempfile.TemporaryDirectory() as folder:
        item = {"tape": [{"farmer": ["WATER"], "hands": [], "market": []}] * TAPE_STEPS,
                "tape_sha256": "abc", "team": "TeamA", "identity": {"episode_id": 1},
                "summary": {"final_money": 1234}, "crew_min": 1, "crew_max": 1,
                "crew_by_step": [1] * TAPE_STEPS, "farmer_action_histogram": {"WATER": TAPE_STEPS},
                "seat": 0}
        tape_file, manifest_file = write_artifacts([item], folder, "corpus", {"reason": 3})
        with open(tape_file, encoding="utf-8") as handle:
            written = json.load(handle)
        with open(manifest_file, encoding="utf-8") as handle:
            manifest = json.load(handle)
        record("the tape file holds exactly the action lists and the manifest holds identity without them",
               len(written) == 1 and written[0][0]["farmer"] == ["WATER"]
               and manifest["tape_count"] == 1 and "tape" not in manifest["tapes"][0]
               and manifest["tapes"][0]["tape_sha256"] == "abc" and manifest["refusals"] == {"reason": 3})
    failed = [label for label, ok in checks if not ok]
    print({"checks": len(checks), "failed": failed})
    return 1 if failed else 0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--corpus", default=DEFAULT_CORPUS)
    parser.add_argument("--limit", type=int, default=120)
    parser.add_argument("--teams", default="", help="comma separated seat team names to keep")
    parser.add_argument("--top", type=int, default=13, help="keep this many tapes, best final money first")
    parser.add_argument("--out-dir", default=os.path.join(RUN_DIR, "compiled"))
    arguments = parser.parse_args()
    if arguments.self_test:
        return self_test()
    teams = {name.strip() for name in arguments.teams.split(",") if name.strip()} or None
    started = datetime.now(timezone.utc)
    tapes, refusals, stats = mine(arguments.corpus, limit=arguments.limit, teams=teams)
    tapes = dedupe(tapes)
    stats["distinct_tapes"] = len(tapes)
    tapes.sort(key=lambda item: (item["summary"].get("final_money") or 0), reverse=True)
    kept = tapes[:arguments.top]
    tape_path, manifest_path = write_artifacts(kept, arguments.out_dir, arguments.corpus, refusals, stats)
    if stats.get("sampling_warning"):
        print("WARNING: " + stats["sampling_warning"], file=sys.stderr)
    print(json.dumps({"mined": len(tapes), "kept": len(kept), "refusals": dict(refusals),
                      "folders_touched": stats["folders_touched"],
                      "tape_file": tape_path, "manifest": manifest_path,
                      "crew_range_of_kept": [min(item["crew_min"] for item in kept) if kept else None,
                                             max(item["crew_max"] for item in kept) if kept else None],
                      "wall_seconds": round((datetime.now(timezone.utc) - started).total_seconds(), 1)},
                     ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
