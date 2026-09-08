#!/usr/bin/env python3
"""ROUTE-ZONE-001 A/B: cross-turn quadrant zones + shed affinity vs hungarian.

The promotion rule in BLUEPRINT (2026-08-13, D12/D13) is explicit: routing
changes are judged on PRODUCTION THROUGHPUT, not on a Manhattan-distance drop
alone.  This harness runs the live agent under two routing modes on the same
seeds/opponents and reports, per mode:

  * reward            -- absolute balance (context only; the real gate is the
                         paired win-rate pool, run separately)
  * work_share        -- fraction of unit-slots spent WORKING (target: up)
  * move_share        -- fraction of unit-slots spent WALKING (target: down)
  * idle_share        -- fraction of unit-slots idle/PASS (must not rise)
  * harvest_total     -- HARVEST verb count over the episode (throughput)
  * water_total       -- WATER verb count (yield driver)
  * weed_terminal     -- WEED tiles left on the board at day 29 (lower = better)
  * crops_terminal    -- PLANT tiles alive at day 29 (board health)

Each (mode, seed, cap2) game runs in its OWN subprocess
(tools/_route_zone_game.py) so no module-level cache (_WINNER_CACHE, _CACHE,
budget cache) leaks between games -- an in-process loop gave corrupted numbers.

Usage
-----
    .venv/bin/python tools/route_zone_ab.py --seeds 0,1,2 --opponent pass
    .venv/bin/python tools/route_zone_ab.py --seeds 0,1,2 --cap2 \
        --zone-penalty 6,10 --out-json replay_catalog/references/route-zone-ab.json
"""
from __future__ import annotations

import argparse
import json
import os
import statistics
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PY = os.path.join(ROOT, ".venv", "bin", "python")


def run_game(seed, mode, opponent, cap2, zone_penalty):
    """Run one game in a fresh subprocess; return the metrics dict."""
    cmd = [PY, os.path.join(ROOT, "tools", "_route_zone_game.py"),
           "--seed", str(seed), "--mode", mode, "--opponent", opponent]
    if cap2:
        cmd.append("--cap2")
    if zone_penalty is not None:
        cmd += ["--zone-penalty", str(zone_penalty)]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        sys.stderr.write(proc.stderr)
        raise RuntimeError(f"game failed for {mode} seed {seed}: {proc.stderr[-500:]}")
    return json.loads(proc.stdout.strip().splitlines()[-1])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", default="0,1,2")
    ap.add_argument("--opponent", default="pass")
    ap.add_argument("--cap2", action="store_true",
                    help="enable staged_land_expansion so zoning is tested on an expanded board")
    ap.add_argument("--zone-penalty", default=None,
                    help="comma list of zone_penalty values to sweep as zone_pN modes")
    ap.add_argument("--modes", default="hungarian,zone")
    ap.add_argument("--out-json")
    args = ap.parse_args()

    seeds = [int(s) for s in args.seeds.split(",") if s.strip()]
    base_modes = [m.strip() for m in args.modes.split(",") if m.strip()]
    sweep = [int(p) for p in (args.zone_penalty or "").split(",") if p.strip()]

    rows = []
    for mode in base_modes:
        for seed in seeds:
            rows.append(run_game(seed, mode, args.opponent, args.cap2, None))
    for pen in sweep:
        for seed in seeds:
            rows.append(run_game(seed, "zone", args.opponent, args.cap2, pen))

    # mode columns: baseline modes first, then swept zone_pN
    cols = list(base_modes)
    for pen in sweep:
        label = f"zone_p{pen}"
        if label not in cols:
            cols.append(label)
    by_mode = {c: [r for r in rows if r["mode"] == c] for c in cols}

    metrics = ("reward", "work_share", "move_share", "idle_share",
               "harvest_total", "water_total", "weed_terminal", "crops_terminal")
    print(f"{'metric':<14}" + "".join(f"{c:>16}" for c in cols))
    for key in metrics:
        vals = {c: statistics.fmean([r[key] for r in by_mode[c]]) if by_mode[c] else 0.0
                for c in cols}
        line = f"{key:<14}"
        for c in cols:
            v = vals[c]
            if key in ("work_share", "move_share", "idle_share"):
                line += f"{v*100:>15.1f}%"
            else:
                line += f"{v:>16.1f}"
        print(line)
        base = cols[0]
        for c in cols[1:]:
            va, vb = vals[base], vals[c]
            if key in ("work_share", "move_share", "idle_share"):
                print(f"{'  delta(' + c + '-' + base + ')':<14}{(vb - va)*100:>+15.1f}%")
            else:
                print(f"{'  delta(' + c + '-' + base + ')':<14}{vb - va:>+16.1f}")

    print("\nper-seed reward:")
    for seed in seeds:
        line = f"  seed {seed:<3}"
        for c in cols:
            r = next((x["reward"] for x in rows if x["mode"] == c and x["seed"] == seed), None)
            line += f"  {c}={r}"
        print(line)

    print("\nquadrants reached (mean):")
    for c in cols:
        q = statistics.fmean([r.get("quadrants", 0) for r in by_mode[c]]) if by_mode[c] else 0
        print(f"  {c}: {q:.2f}")

    if args.out_json:
        os.makedirs(os.path.dirname(os.path.abspath(args.out_json)), exist_ok=True)
        with open(args.out_json, "w", encoding="utf-8") as fh:
            json.dump({"seeds": seeds, "opponent": args.opponent, "cap2": args.cap2,
                       "modes": cols, "rows": rows}, fh, indent=2, ensure_ascii=False)
        print(f"\nwrote {args.out_json}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
