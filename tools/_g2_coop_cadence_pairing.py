"""G2 of CARD-TOP-TEAM-FARM-STRUCTURE-DIFF-20260925: inert off, and what is it worth on?

Three arms of the same entry:
  pristine      main.py exactly as it stands on origin/main
  off           this branch's main.py with COOP_CADENCE_ENABLED left false
  on            this branch's main.py with the flag set by the harness before the episode

Off must equal pristine step for step and coin for coin, or the patch itself changed behaviour.
Then on-versus-off on the card's validation band gives the paired reading and the fire counts.
A cluster is one seed with both seats averaged; mirrored seats are never two samples.

Run:  python tools/_g2_coop_cadence_pairing.py [--phase a|b|all]
"""
from __future__ import annotations

import argparse, collections, hashlib, importlib.util, json, os, shutil, statistics, subprocess, sys

os.environ.setdefault("PYTHONHASHSEED", "0")
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
from kaggle_environments import make                                            # noqa: E402

PATCHED_ENTRY = os.path.join(ROOT, "main.py")
ACTIONS = os.path.join(ROOT, "actions.json")
SCRATCH = r"D:/project/kaggriculture/.research/pristine_entry_20260925"
PAYLOADS = r"D:/project/kaggriculture/.research/oss_reproduce_20260921/payloads"
EXAMINERS = {"2536d41ed5a0": os.path.join(PAYLOADS, "2536d41ed5a0.py"),
             "80b97ae30c0f": os.path.join(PAYLOADS, "80b97ae30c0f.py")}
VALIDATION = list(range(6864, 6870))
OUT = os.path.join(ROOT, "src/agent/experiments/results/top_team_farm_structure_diff_20260925",
                   "G2_coop_cadence_pairing.json")


def materialise_pristine():
    """Write origin/main's entry beside the same actions.json so it loads as a real package."""
    os.makedirs(SCRATCH, exist_ok=True)
    text = subprocess.run(["git", "-C", ROOT, "show", "origin/main:main.py"],
                          capture_output=True, text=True, encoding="utf-8", check=True).stdout
    with open(os.path.join(SCRATCH, "main.py"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)
    shutil.copyfile(ACTIONS, os.path.join(SCRATCH, "actions.json"))
    return os.path.join(SCRATCH, "main.py")


def measure(entry_path, enable, label, opponent, seed, seat):
    """One fresh module per episode: the entry keeps per-player memory at module scope."""
    spec = importlib.util.spec_from_file_location("entry_%s_%d_%d" % (label, seed, seat), entry_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    if enable is not None:
        module.COOP_CADENCE_ENABLED = enable
    tally = collections.Counter()

    def instrumented(observation, configuration=None):
        action = module.agent(observation, configuration)
        for slot in [action.get("farmer")] + list(action.get("hands") or []):
            if isinstance(slot, list) and slot and slot[0] in ("FEED", "CARE", "HARVEST"):
                tally[slot[0]] += 1
        player = int(observation.get("player") or 0)
        state = (module._POLICY.players.get(player) if module._POLICY else None)
        if state is not None:
            tally["overrides"] = max(tally["overrides"], getattr(state, "coop_overrides", 0))
        return action

    agents = [instrumented, opponent] if seat == 0 else [opponent, instrumented]
    env = make("kaggriculture", {"episodeSteps": 720, "seed": seed})
    env.run(agents)
    rows = [row[seat].get("action") for row in env.steps]
    return {"label": label, "seed": seed, "seat": seat,
            "examiner": next(k for k, v in EXAMINERS.items() if v == opponent),
            "stream": hashlib.sha256(json.dumps(rows, sort_keys=True).encode()).hexdigest()[:16],
            "reward": env.state[seat].get("reward"),
            "statuses": [env.state[i].get("status") for i in (0, 1)],
            "verbs": {"FEED": tally["FEED"], "CARE": tally["CARE"], "HARVEST": tally["HARVEST"],
                      "hook_fires": tally["overrides"]}}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--phase", default="all", choices=["a", "b", "all"])
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    pristine = materialise_pristine()
    triples = [(seed, name, seat) for seed in VALIDATION
               for name in sorted(EXAMINERS) for seat in (0, 1)]
    phase_a = []
    if a.phase in ("a", "all"):
        for seed, name, seat in triples[:8]:
            p = measure(pristine, None, "pristine", EXAMINERS[name], seed, seat)
            q = measure(PATCHED_ENTRY, False, "patched_off", EXAMINERS[name], seed, seat)
            phase_a.append({"seed": seed, "examiner": name, "seat": seat,
                            "pristine_stream": p["stream"], "off_stream": q["stream"],
                            "pristine_reward": p["reward"], "off_reward": q["reward"],
                            "identical": p["stream"] == q["stream"] and p["reward"] == q["reward"]})
            print(json.dumps(phase_a[-1]), flush=True)
    clusters = {}
    if a.phase in ("b", "all"):
        for seed, name, seat in triples:
            off = measure(PATCHED_ENTRY, False, "off", EXAMINERS[name], seed, seat)
            on = measure(PATCHED_ENTRY, True, "on", EXAMINERS[name], seed, seat)
            slot = clusters.setdefault((seed, name), {"off": [], "on": [], "verbs": [], "done": True})
            slot["off"].append(off["reward"])
            slot["on"].append(on["reward"])
            slot["verbs"].append({"off": off["verbs"], "on": on["verbs"]})
            slot["done"] = slot["done"] and off["statuses"] == ["DONE", "DONE"] \
                and on["statuses"] == ["DONE", "DONE"]
            print("  seed=%s %s seat=%d off=%s on=%s fires=%s"
                  % (seed, name, seat, off["reward"], on["reward"], on["verbs"]["hook_fires"]),
                  file=sys.stderr, flush=True)
    rows = []
    for (seed, name), data in sorted(clusters.items()):
        off_mean, on_mean = statistics.mean(data["off"]), statistics.mean(data["on"])
        rows.append({"seed": seed, "examiner": name, "off_cluster": round(off_mean, 1),
                     "on_cluster": round(on_mean, 1), "delta": round(on_mean - off_mean, 1),
                     "all_done": data["done"],
                     "hook_fires_total": sum(v["on"]["hook_fires"] for v in data["verbs"]),
                     "harvest_verb_off": sum(v["off"]["HARVEST"] for v in data["verbs"]),
                     "harvest_verb_on": sum(v["on"]["HARVEST"] for v in data["verbs"])})
    deltas = [r["delta"] for r in rows]
    summary = {"clusters": len(rows),
               "mean_delta": round(statistics.mean(deltas), 1) if deltas else None,
               "sd_delta": round(statistics.pstdev(deltas), 1) if len(deltas) > 1 else None,
               "clusters_ahead": sum(1 for d in deltas if d > 0),
               "clusters_behind": sum(1 for d in deltas if d < 0),
               "resolution_floor_coins": 500, "funding_bar_coins": 2000,
               "per_examiner": {name: round(statistics.mean([r["delta"] for r in rows
                                                            if r["examiner"] == name]), 1)
                                for name in sorted(EXAMINERS)
                                if any(r["examiner"] == name for r in rows)}}
    out = {"captured_at": __import__("datetime").datetime.now(
               __import__("datetime").timezone.utc).isoformat(timespec="seconds"),
           "kind": "g2_coop_cadence_pairing", "card_id": "CARD-TOP-TEAM-FARM-STRUCTURE-DIFF-20260925",
           "band": {"name": "build_validation", "lo": VALIDATION[0], "hi": VALIDATION[-1]},
           "unique_change": "coop_cadence post-processor, off by default; FEED when the animal is "
                            "unfed and this worker holds wheat, else CARE when uncared, else "
                            "HARVEST when the structure has yield",
           "phase_A": phase_a,
           "phase_A_verdict": ("PASS" if phase_a and all(r["identical"] for r in phase_a)
                               else "FAIL" if phase_a else "NOT_RUN"),
           "clusters": rows, "summary_phase_B": summary}
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1, ensure_ascii=False)
    print(json.dumps({k: out[k] for k in ("phase_A_verdict", "summary_phase_B")}, indent=1))
    print("wrote", OUT)


if __name__ == "__main__":
    main()
