"""Record reference games (Git entry vs live tschinkel) into fastsim traces.

For each seed in the requested band: play the real engine once, capture BOTH
seats' emitted action streams plus the engine's actual configuration and the
per-step money and market-inventory truth, and write the community trace text
format. These traces are the screening substrate: candidates are typed edits of
seat `our_seat`'s emitted stream against the recorded opponent stream; G0
re-checks any candidate stream on the real engine.

Run:  PYTHONHASHSEED=0 python tools/fastsim_record_refs.py --band 1200000 1200031
Output: tools/fastsim/refs/ref_<seed>.txt  (+ refs_manifest.json with hashes)
"""
import argparse
import hashlib
import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
EXAMINER = os.path.join(ROOT, "tests", "fixtures", "submissions", "tschinkel", "main.py")
OUT_DIR = os.path.join(ROOT, "tools", "fastsim", "refs")

sys.path.insert(0, os.path.join(ROOT, "tools", "fastsim"))
import export_trace  # vendored community encoder (single change: callable-safe naming)


def record_one(seed):
    import importlib.util
    from kaggle_environments import make
    from tools.isolated_file_agent import IsolatedFileAgent
    import contextlib
    import io

    spec = importlib.util.spec_from_file_location("entry_%d" % seed, os.path.join(ROOT, "main.py"))
    entry = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(entry)
    policy = entry.Policy(ROOT)

    def ours(observation, configuration=None):
        return policy.act(observation)

    with contextlib.redirect_stdout(io.StringIO()):
        env = make("kaggriculture", configuration={"episodeSteps": 720, "seed": int(seed)},
                   debug=False)
    with IsolatedFileAgent(EXAMINER, reload_on_reset=True) as examiner:
        env.run([ours, examiner])

    n = len(env.steps) - 1
    cfg = env.configuration
    conf = [cfg["episodeSteps"], cfg["boardSize"], cfg["startingMoney"],
            cfg["maxMarketOrdersPerTurn"], cfg["turnsPerDay"], cfg["shedCapacity"],
            cfg["weedSpawnChance"], cfg["townShopUnlockInterval"],
            cfg["townShopSellInterval"], cfg["townCenterSellInterval"],
            cfg["farmHandCostMult"]]
    lines = ["%d %d" % (int(seed), n), "CONFIG " + " ".join(str(v) for v in conf)]
    for t in range(n):
        for seat in (0, 1):
            act = env.steps[t + 1][seat].action or {}
            units = [act.get("farmer") or ["PASS"]] + list(act.get("hands") or [])
            orders = list(act.get("market") or [])
            parts = [str(len(units)), str(len(orders))]
            for u in units:
                parts += [str(v) for v in export_trace.enc_unit(u)]
            for o in orders:
                parts += [str(v) for v in export_trace.enc_order(o)]
            lines.append(" ".join(parts))
    money = [[float(s[seat].observation["farms"][seat]["money"]) for seat in (0, 1)]
             for s in env.steps]
    inv = [[int(v) for v in s[0].observation["market"]["inventory"].values()] for s in env.steps]
    lines.append("TRUTH")
    for i in range(len(money)):
        lines.append(" ".join(["%.0f" % money[i][0], "%.0f" % money[i][1]] + [str(v) for v in inv[i]]))
    statuses = [str(env.steps[-1][seat].get("status")) for seat in (0, 1)]
    return "\n".join(lines) + "\n", money[-1], statuses


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--band", type=int, nargs=2, required=True)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    os.makedirs(OUT_DIR, exist_ok=True)
    manifest_path = os.path.join(OUT_DIR, "refs_manifest.json")
    manifest = {}
    if os.path.isfile(manifest_path):
        manifest = json.load(open(manifest_path, encoding="utf-8"))
    started = time.time()
    for seed in range(args.band[0], args.band[1] + 1):
        path = os.path.join(OUT_DIR, "ref_%d.txt" % seed)
        if os.path.isfile(path) and str(seed) in manifest and not args.force:
            continue
        text, finals, statuses = record_one(seed)
        with open(path, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(text)
        manifest[str(seed)] = {"sha256": hashlib.sha256(text.encode()).hexdigest(),
                               "final": finals, "statuses": statuses}
        print("seed %d finals %s statuses %s (%.0fs elapsed)" % (seed, finals, statuses,
                                                                 time.time() - started), flush=True)
        with open(manifest_path, "w", encoding="utf-8") as handle:
            json.dump(manifest, handle, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
