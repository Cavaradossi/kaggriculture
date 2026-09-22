"""CARD-FASTSIM-ROLLOUT-SEARCH G0 gate: fastsim candidate streams re-checked on
the pinned Python engine, step for step (money and market inventory).

Takes candidate edit vectors + base reference traces, rebuilds each candidate's
seat-0 stream, plays it against the recorded seat-1 stream with file replay on
kaggle_environments 1.32.7, and requires exact agreement with the fastsim
rollout at final cash AND with the per-step money/inventory trajectory.
Any mismatch is a TOOLING failure (stop condition 0), not a strategy verdict.

Run: PYTHONHASHSEED=0 python tools/fastsim_gate.py --cand <candidate json> --seeds 1200000 1200005 1200013
"""
import argparse
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
# HERE as well as ROOT: sibling tools import this module by path from tests, and a bare
# `python tools/fastsim_gate.py` run only finds fastsim_search.py through sys.path[0].
if HERE not in sys.path:
    sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "fastsim"))

import export_trace  # vendored encoder; we need its inverse
import fastsim_search as fs

ITEMS = export_trace.ITEMS
VALIDATE = os.path.join(HERE, "fastsim", "validate.exe")
OPS = ["PASS", "NORTH", "SOUTH", "EAST", "WEST", "PICKUP", "DROP", "PLACE",
       "PLANT", "WATER", "HARVEST", "FERTILIZE", "DIG",
       "BUILD_COOP", "BUILD_PASTURE", "FEED", "COLLECT_FERTILIZER", "CARE"]
MOPS = ["NONE", "HIRE", "BUY_LAND", "BUY_SEED", "BUY_PRODUCT", "BUY_ANIMAL", "SELL"]


def decode_unit(t):
    op, arg, cnt = t
    verb = OPS[op] if op < len(OPS) else "PASS"
    if verb == "PASS":
        return ["PASS"]
    if arg < len(ITEMS):
        return [verb, ITEMS[arg], cnt]
    return [verb]


def decode_order(t):
    op, item, cnt = t
    if op == 0:
        return []            # empty placeholder slot: the recorded stream carries
                             # these and order processing is position-sensitive
    if op in (1, 2):
        return [MOPS[op]]
    if op == 6:
        return ["SELL", ITEMS[item], cnt]
    if op == 5:
        return ["BUY_ANIMAL", ITEMS[item], cnt]
    return ["BUY_SEED" if op == 3 else "BUY_PRODUCT", ITEMS[item], cnt]


def stream_from_trace(trace, seat):
    out = []
    for row in trace["turns"]:
        units, orders = row[seat]
        action = {"farmer": decode_unit(units[0]) if units else ["PASS"],
                  "hands": [decode_unit(u) for u in units[1:]],
                  "market": [decode_order(t) for t in orders]}
        out.append(action)
    return out


def replay_on_engine(stream0, stream1, seed):
    from kaggle_environments import make
    agents = []
    for stream in (stream0, stream1):
        def make_agent(s=stream):
            def agent(observation, configuration=None):
                step = int(observation.get("step", 0))
                return s[step] if 0 <= step < len(s) else {"farmer": ["PASS"], "hands": [], "market": []}
            return agent
        agents.append(make_agent())
    env = make("kaggriculture", configuration={"episodeSteps": 720, "seed": int(seed)},
               debug=False)
    env.run(agents)
    money = []
    inv = []
    for row in env.steps:
        obs = row[0].observation
        money.append([int(float(obs["farms"][0]["money"])), int(float(obs["farms"][1]["money"]))])
        inv.append([int(v) for v in obs["market"]["inventory"].values()])
    statuses = [str(row.get("status")) for row in env.steps[-1]]
    return money, inv, statuses


def prepare_work_dir(path):
    """Where scratch traces and the g0 row go. Each card must file its own evidence.

    The default is the directory of the card that built this gate. Reusing the gate from another
    card without an override silently wrote that card's evidence into the first card's directory.
    """
    resolved = os.path.abspath(path)
    os.makedirs(resolved, exist_ok=True)
    return resolved


def missing_inputs(seeds):
    """What this gate needs but a fresh clone does not carry, each with its own remedy.

    Two bootstrap dependencies, both by design: the C++ binaries are gitignored build products
    (tools/fastsim/NOTICE.md) and `refs/ref_<seed>.txt` are regenerable screening substrate whose
    audited sha256 is pinned in tools/fastsim/refs/refs_manifest.json. Naming them up front beats a
    FileNotFoundError from inside the per-seed loop after the engine replay was already paid for.
    """
    problems = []
    for path in [fs.ROLLOUT, VALIDATE]:
        if not os.path.isfile(path):
            source = "rollout.cpp" if path.endswith("rollout.exe") else "validate.cpp"
            problems.append("%s is missing  ->  g++ -O2 -std=c++17 %s -o %s"
                            % (path, source, os.path.basename(path)))
    absent = [str(seed) for seed in seeds
              if not os.path.isfile(os.path.join(fs.REFS, "ref_%d.txt" % seed))]
    if absent:
        problems.append("reference trace %s missing  ->  PYTHONHASHSEED=0 python "
                        "tools/fastsim_record_refs.py --band %s %s"
                        % (", ".join(absent), absent[0], absent[-1]))
    return problems


def require_inputs(seeds):
    problems = missing_inputs(seeds)
    if problems:
        raise SystemExit("fastsim gate cannot run:\n  " + "\n  ".join(problems)
                         + "\nBuild and recording steps: tools/fastsim/NOTICE.md")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--cand", required=True, help="candidate_*_edits.json")
    parser.add_argument("--seeds", type=int, nargs="+", required=True)
    parser.add_argument("--work-dir", default=fs.WORK,
                        help="scratch and g0 evidence directory; defaults to the card that owns this gate")
    args = parser.parse_args()
    # After parsing (so --help still works), before any engine work is paid for.
    require_inputs(args.seeds)
    work = prepare_work_dir(args.work_dir)
    edits = json.load(open(args.cand, encoding="utf-8"))["edits"]
    results = []
    for seed in args.seeds:
        base = fs.load_trace(os.path.join(fs.REFS, "ref_%d.txt" % seed))
        cand_path = os.path.join(work, "g0_cand_%d.txt" % seed)
        fs.write_candidate(base, edits, cand_path)
        lst = cand_path + ".list"
        with open(lst, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(cand_path + "\n")
        done = subprocess.run([fs.ROLLOUT, lst], capture_output=True, text=True)
        os.remove(lst)
        sim_line = done.stdout.strip().split()
        assert len(sim_line) == 3 and sim_line[0] == cand_path, done.stdout[:200]
        sim_final = (int(sim_line[1]), int(sim_line[2]))
        # rebuild both seat streams from the candidate trace (seat0 edited, seat1 recorded)
        trace = fs.load_trace(cand_path)
        os.remove(cand_path)
        money, inv, statuses = replay_on_engine(stream_from_trace(trace, 0),
                                                stream_from_trace(trace, 1), seed)
        agree_final = (money[-1][0] == sim_final[0] and money[-1][1] == sim_final[1])
        # compare per-step: candidate trace's TRUTH is the BASE trajectory, so we
        # recompute the fastsim trajectory by a second rollout with truth off: we
        # only have finals from rollout; step-wise agreement is checked by
        # validate.exe over the candidate written WITH its own truth below.
        cand_with_truth = os.path.join(work, "g0_full_%d.txt" % seed)
        fs.write_candidate(base, edits, cand_with_truth)
        # patch TRUTH with the real engine trajectory so validate.exe checks step-wise
        text = open(cand_with_truth, encoding="utf-8").read().splitlines()
        cut = text.index("TRUTH")
        lines = text[:cut + 1]
        for i in range(len(money)):
            lines.append(" ".join([str(money[i][0]), str(money[i][1])] +
                                  [str(v) for v in inv[i]]))
        open(cand_with_truth, "w", encoding="utf-8", newline="\n").write("\n".join(lines) + "\n")
        val = subprocess.run([VALIDATE, cand_with_truth],
                             capture_output=True, text=True)
        stepwise_ok = val.returncode == 0 and "exact" in val.stdout
        os.remove(cand_with_truth)
        row = {"seed": seed, "sim_final": sim_final, "engine_final": tuple(money[-1]),
               "statuses": statuses, "final_agree": agree_final, "stepwise_ok": stepwise_ok,
               "validate_out": val.stdout.strip()[:160]}
        results.append(row)
        print(json.dumps(row), flush=True)
    out = os.path.join(work, "g0_%s.json" % os.path.basename(args.cand).replace(".json", ""))
    json.dump({"edits": edits, "results": results,
               "all_final_agree": all(r["final_agree"] for r in results),
               "all_stepwise_ok": all(r["stepwise_ok"] for r in results)},
              open(out, "w", encoding="utf-8"), indent=1)
    print("wrote", out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
