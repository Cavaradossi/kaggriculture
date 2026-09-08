#!/usr/bin/env python3
"""Single-game ROUTE-ZONE-001 probe (run in its own process for clean state).

Prints ONE JSON line of metrics to stdout. Invoked by tools/route_zone_ab.py
once per (mode, seed, cap2) so no module-level cache leaks between games.
"""
import argparse
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from kaggle_environments import make  # noqa: E402
from src.agent.policy import agent as imported_candidate  # noqa: E402
from src.agent.contracts import RunMode, set_run_mode  # noqa: E402
from src.agent.policy import reset_sessions  # noqa: E402
from src.agent import strategy as _strategy  # noqa: E402
from tools.labour_audit import audit_steps  # noqa: E402


def _terminal_board(steps, seat):
    last = steps[-1][seat] if steps and seat < len(steps[-1]) else {}
    obs = (last or {}).get("observation") or {}
    farms = obs.get("farms") or []
    farm = farms[seat] if seat < len(farms) else {}
    weeds = crops = 0
    for row in farm.get("tiles", []) or []:
        for t in row:
            if isinstance(t, dict):
                if t.get("kind") == "WEED":
                    weeds += 1
                elif t.get("kind") == "PLANT":
                    crops += 1
    return weeds, crops


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--mode", required=True)
    ap.add_argument("--cap2", action="store_true")
    ap.add_argument("--zone-penalty", type=int, default=None)
    ap.add_argument("--opponent", default="pass")
    args = ap.parse_args()

    set_run_mode(RunMode.LOCAL_DEV)
    reset_sessions()
    override = {"routing": args.mode}
    if args.cap2:
        override["layers"] = {"staged_land_expansion": True}
    if args.zone_penalty is not None:
        override["params_by_layer"] = {"route_zone": {
            "zone_penalty": args.zone_penalty, "shed_penalty": 4}}
    with _strategy.temporary_overrides(**override):
        env = make("kaggriculture", configuration={"seed": args.seed})
        env.run([imported_candidate, args.opponent])
    steps = [[dict(seat) for seat in step] for step in env.steps]
    reward = env.state[0].reward
    tot = audit_steps(steps, 0)
    slots = tot.get("slots", 0) or 1
    weeds, crops = _terminal_board(steps, 0)
    farms = (steps[-1][0].get("observation") or {}).get("farms") or []
    quads = (farms[0].get("unlocked_quadrants") or []) if farms else []
    label = args.mode if args.zone_penalty is None else f"zone_p{args.zone_penalty}"
    out = {
        "seed": args.seed, "mode": label, "cap2": args.cap2,
        "reward": reward,
        "work_share": tot.get("work", 0) / slots,
        "move_share": tot.get("move", 0) / slots,
        "idle_share": tot.get("idle", 0) / slots,
        "harvest_total": tot.get("w:HARVEST", 0),
        "water_total": tot.get("w:WATER", 0),
        "weed_terminal": weeds, "crops_terminal": crops,
        "quadrants": len(quads),
    }
    print(json.dumps(out))


if __name__ == "__main__":
    main()
