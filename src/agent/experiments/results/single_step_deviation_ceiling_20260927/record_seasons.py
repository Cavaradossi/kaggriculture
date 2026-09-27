"""Gate G0 of CARD-SINGLE-STEP-DEVIATION-CEILING-20260927: record and echo-prove reference seasons.

A ceiling over single-turn replacements is only as good as the claim that the simulator replays the
unedited season to the coins the real engine reported. This script plays the shipped composite against
one frozen opponent on registered seeds, writes each season in the fast simulator's trace text format,
replays that trace through rollout.exe, and records the comparison per seed. A seed whose replay does not
land on the engine's own two final cash values is excluded from everything downstream, because then the
encoding, not the policy, would be what the ceiling measured.

Alongside each trace it writes the per-node state the replacement pass needs - where every acting unit
stood, what was under it, what it carried, the posted prices - so the ceiling pass never has to touch the
engine and can be re-run from disk.

    python record_seasons.py --seeds 8800-8811 --candidate d84bb60b0547 --opponent ahmed_v53

Traces and node states go under .research/ because they are regenerable bulk; the small echo report and
the per-seed summary are written into this directory so they can be committed.
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import os
import pathlib
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parents[4]                                  # results/<card> -> experiments -> src -> repo
for path in (REPO / "tools", REPO / "tools" / "fastsim"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

import export_trace                                     # noqa: E402
import oss_ladder as L                                  # noqa: E402

CARD = "CARD-SINGLE-STEP-DEVIATION-CEILING-20260927"
ROLLOUT = REPO / "tools" / "fastsim" / "rollout.exe"
BULK = REPO / ".research" / "single_step_deviation_ceiling_20260927"
ITEMS = export_trace.ITEMS


def parse_band(text: str) -> list:
    if "-" in text:
        lo, hi = (int(value) for value in text.split("-", 1))
        return list(range(lo, hi + 1))
    return [int(value) for value in text.split(",")]


def unit_state(position, tiles):
    """What is under one acting unit, reduced to the fields a replacement choice would use."""
    if not position:
        return None
    x, y = int(position[0]), int(position[1])
    if not (0 <= y < len(tiles)) or not (0 <= x < len(tiles[y])):
        return {"x": x, "y": y, "tile": "OFF_BOARD"}
    tile = tiles[y][x]
    if not isinstance(tile, dict):
        return {"x": x, "y": y, "tile": str(tile or "EMPTY")}
    return {"x": x, "y": y, "tile": tile.get("kind") or "EMPTY", "crop": tile.get("crop"),
            "watered_today": bool(tile.get("watered_today")),
            "yield_units": int(tile.get("yield_units") or 0),
            "fertilized_until_day": int(tile.get("fertilized_until_day") or -1)}


def node_of(observation, seat):
    """The decision state the shipped code saw at one turn, in the fields a replacement needs."""
    farms = observation.get("farms") or []
    farm = farms[seat] if seat < len(farms) else {}
    private = observation.get("private") or {}
    inventories = private.get("inventories") or []
    market = observation.get("market") or {}
    tiles = farm.get("tiles") or []
    positions = [farm.get("farmer")] + list(farm.get("hands") or [])
    return {
        "day": observation.get("day"), "hour": observation.get("hour"),
        "money": int(farm.get("money") or 0),
        "units": [{"where": unit_state(position, tiles),
                   "carrying": {name: int(count or 0)
                                for name, count in ((inventories[index] if index < len(inventories)
                                                     else {}) or {}).items() if count}}
                  for index, position in enumerate(positions)],
        "seeds": {name: int(count or 0) for name, count in (private.get("seeds") or {}).items() if count},
        "shed": {name: int(count or 0) for name, count in (private.get("shed") or {}).items()
                 if isinstance(count, (int, float)) and count}
                if isinstance(private.get("shed"), dict) else list(private.get("shed") or []),
        "prices": {str(item): int((market.get("prices") or {}).get(item) or 0) for item in ITEMS},
    }


def trace_text(seed, steps, configuration) -> str:
    """The community trace format, same fields tools/fastsim_record_refs.py writes."""
    conf = [configuration[key] for key in
            ("episodeSteps", "boardSize", "startingMoney", "maxMarketOrdersPerTurn", "turnsPerDay",
             "shedCapacity", "weedSpawnChance", "townShopUnlockInterval", "townShopSellInterval",
             "townCenterSellInterval", "farmHandCostMult")]
    lines = [f"{int(seed)} {len(steps) - 1}", "CONFIG " + " ".join(str(value) for value in conf)]
    for step in steps[1:]:
        for seat in (0, 1):
            action = step[seat].get("action") or {}
            units = [action.get("farmer") or ["PASS"]] + list(action.get("hands") or [])
            orders = list(action.get("market") or [])
            parts = [str(len(units)), str(len(orders))]
            for verb in units:
                parts += [str(value) for value in export_trace.enc_unit(verb)]
            for order in orders:
                parts += [str(value) for value in export_trace.enc_order(order)]
            lines.append(" ".join(parts))
    lines.append("TRUTH")
    for step in steps:
        money = [float(step[seat]["observation"]["farms"][seat]["money"]) for seat in (0, 1)]
        inventory = [int(value) for value in step[0]["observation"]["market"]["inventory"].values()]
        lines.append(" ".join(["%.0f" % money[0], "%.0f" % money[1]] + [str(value) for value in inventory]))
    return "\n".join(lines) + "\n"


def replay_finals(trace_paths) -> dict:
    """Run rollout.exe over a list of traces and return the final cash pair for each."""
    stamp = hashlib.sha256("\n".join(str(path) for path in trace_paths).encode()).hexdigest()[:12]
    arg_file = BULK / f"argfile_{os.getpid()}_{stamp}.txt"
    arg_file.write_text("\n".join(str(path) for path in trace_paths) + "\n", encoding="utf-8",
                        newline="\n")
    result = subprocess.run([str(ROLLOUT), str(arg_file)], capture_output=True, text=True, check=False)
    arg_file.unlink(missing_ok=True)
    finals = {}
    for line in result.stdout.splitlines():
        parts = line.split()
        if len(parts) < 3:
            continue
        finals[parts[0]] = None if parts[1] == "LOAD_FAIL" else [float(parts[1]), float(parts[2])]
    if result.returncode != 0 or len(finals) != len(trace_paths):
        raise SystemExit(f"rollout.exe returned {result.returncode} for {len(trace_paths)} paths, read "
                         f"{len(finals)} lines; stderr {result.stderr[:200]}")
    return finals


def record_one(seed, ours, other) -> dict:
    from kaggle_environments import make
    import contextlib
    import io
    env = make("kaggriculture", configuration={"episodeSteps": 720, "seed": int(seed)}, debug=False)
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        env.run([ours, other])
    steps = env.steps
    engine_finals = [float(steps[-1][seat]["observation"]["farms"][seat]["money"]) for seat in (0, 1)]
    reward = [float(steps[-1][seat].get("reward") or 0.0) for seat in (0, 1)]
    statuses = sorted({str(step[seat].get("status")) for step in steps for seat in (0, 1)})
    errors = [f"step {index} seat {seat}: {step[seat].get('error')}"
              for index, step in enumerate(steps) for seat in (0, 1) if step[seat].get("error")]
    text = trace_text(seed, steps, env.configuration)
    trace = BULK / f"ref_{seed}.txt"
    trace.write_text(text, encoding="utf-8", newline="\n")
    nodes = [node_of(step[0]["observation"], 0) for step in steps[1:]]
    with gzip.open(BULK / f"nodes_{seed}.json.gz", "wt", encoding="utf-8") as handle:
        json.dump(nodes, handle)
    replayed = replay_finals([trace]).get(str(trace))
    actions = [[(step[seat].get("action") or {}) for step in steps[1:]] for seat in (0, 1)]
    with open(BULK / f"actions_{seed}.json.gz", "wt", encoding="utf-8") as handle:
        json.dump({"seat0": actions[0], "seat1": actions[1]}, handle)
    return {"seed": int(seed), "steps": len(steps), "engine_finals": engine_finals,
            "reward": reward, "statuses": statuses, "errors": errors[:3],
            "simulator_finals": replayed,
            "echo_exact": bool(replayed and all(abs(replayed[i] - engine_finals[i]) < 0.5
                                                for i in (0, 1))),
            "trace_sha256": hashlib.sha256(text.encode()).hexdigest()[:16]}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--seeds", default="8800-8811")
    parser.add_argument("--candidate", default="d84bb60b0547",
                        help="staged payload hash of the behaviour body to record")
    parser.add_argument("--opponent", default="20fe549dd457",
                        help="staged payload hash of the frozen opponent in the other seat")
    parser.add_argument("--out", default=str(HERE / "echo.json"))
    args = parser.parse_args()
    BULK.mkdir(parents=True, exist_ok=True)
    ours = L.load(L.resolve(args.candidate), "CEILING_candidate").agent
    other = L.load(L.resolve(args.opponent), "CEILING_opponent").agent
    rows = []
    for seed in parse_band(args.seeds):
        row = record_one(seed, ours, other)
        row["candidate"] = args.candidate
        row["opponent"] = args.opponent
        rows.append(row)
        print(json.dumps(row, ensure_ascii=False), flush=True)
    passing = [row for row in rows if row["echo_exact"] and not row["errors"]]
    survived = {row["seed"] for row in passing}
    doc = {"card": CARD, "gate": "G0_record_and_echo", "seeds": len(rows),
           "echo_exact_seeds": [row["seed"] for row in passing],
           "excluded": [{"seed": row["seed"], "why": "engine error" if row["errors"]
                         else f"simulator replayed {row['simulator_finals']} against engine "
                              f"{row['engine_finals']}"} for row in rows if row["seed"] not in survived],
           "usage_rule": "only the seeds listed here may carry a ceiling number; fewer than six is "
                         "NOT MEASURABLE",
           "rows": rows}
    pathlib.Path(args.out).write_text(json.dumps(doc, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({key: doc[key] for key in
                      ("seeds", "echo_exact_seeds", "excluded", "usage_rule")}, indent=1,
                     ensure_ascii=False))
    return 0 if len(passing) >= 6 else 1


if __name__ == "__main__":
    sys.exit(main())
