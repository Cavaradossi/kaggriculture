"""Does a third-party replay carry engine-reproducible action streams for BOTH seats?

If it does, downloaded top-team games are a pinned offline training source: their actions
can be cloned, and the trajectory can be re-simulated. If it does not, the stream is still
usable for cloning but not for re-simulation, and that has to be said out loud.
Known-answer form: feed seat s the recorded actions, run the pinned engine on the recorded
seed, and compare each side's terminal money with the reward stored in the file.
"""
import glob, json, os, sys, pathlib
from datetime import datetime, timezone

sys.path.insert(0, r"D:/project/Kaggriculture.spatial-memory-rl")
os.environ.setdefault("PYTHONHASHSEED", "0")
from kaggle_environments import make                     # noqa: E402
from tools.replay_agent import replay_agent_from_steps   # noqa: E402

STORE = r"D:/project/kaggriculture/.research/competition-observer/objects"
OURS = "OnlyFarms"
TARGET_TEAMS = ["DSM", "DeeperNet", "Vadim Vasilenko", "Yannik Schiffner", "Majkel1337"]


def candidates(limit=6):
    """Third-party-vs-third-party episodes, highest recorded terminal cash first."""
    found = []
    for p in sorted(glob.glob(os.path.join(STORE, "*", "episode-*-replay.json"))):
        try:
            with open(p, encoding="utf-8") as fh:
                d = json.load(fh)
        except Exception:                                 # noqa: BLE001
            continue
        teams = [str(t) for t in (d.get("info", {}).get("TeamNames") or [])]
        if len(teams) != 2 or OURS in teams:
            continue
        steps = d.get("steps") or []
        if len(steps) < 720:
            continue
        a0 = [json.dumps(r[0].get("action"), sort_keys=True) for r in steps]
        a1 = [json.dumps(r[1].get("action"), sort_keys=True) for r in steps]
        agree = sum(1 for x, y in zip(a0, a1) if x == y) / len(a0)
        if agree > 0.9:
            continue
        found.append({
            "path": p, "teams": teams, "rewards": d.get("rewards"),
            "agreement": round(agree, 4), "module_version": d.get("module_version"),
            "seed": d.get("info", {}).get("seed"),
            "prefer": sum(1 for t in teams if t in TARGET_TEAMS),
        })
    found.sort(key=lambda r: (-r["prefer"], -max(r["rewards"] or [0])))
    return found[:limit]


def reproduce(rec):
    with open(rec["path"], encoding="utf-8") as fh:
        d = json.load(fh)
    steps = d["steps"]
    agents = [replay_agent_from_steps(steps, 0), replay_agent_from_steps(steps, 1)]
    env = make("kaggriculture", {"episodeSteps": 720, "seed": rec["seed"]})
    env.run(agents)
    final = env.state
    out = {}
    for seat in (0, 1):
        replayed = final[seat].get("reward")
        recorded = (rec["rewards"] or [None, None])[seat]
        out[f"seat{seat}"] = {
            "recorded_reward": recorded,
            "replayed_reward": replayed,
            "delta": None if (recorded is None or replayed is None) else round(replayed - recorded, 2),
            "exact": recorded is not None and replayed is not None and abs(replayed - recorded) < 0.5,
        }
    out["statuses"] = [final[i].get("status") for i in range(2)]
    return out


def main():
    import kaggle_environments
    recs = candidates()
    report = {
        "captured_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "kind": "top_team_replay_provenance",
        "source": "python tools/_g0b_topdata_provenance.py (read-only over the observer store)",
        "engine": {"kaggle_environments": getattr(kaggle_environments, "__version__", "?"),
                   "file_module_versions_seen": sorted({r["module_version"] for r in recs})},
        "n_candidates_scanned": len(recs),
        "episodes": [],
    }
    for rec in recs:
        try:
            rep = reproduce(rec)
        except Exception as exc:                          # noqa: BLE001
            rep = {"error": f"{type(exc).__name__}: {exc}"}
        report["episodes"].append({k: v for k, v in rec.items() if k != "path"}
                                 | {"episode_id": os.path.basename(rec["path"]).split("-")[1],
                                    "path": rec["path"].split("objects")[0] + "objects/.../" + os.path.dirname(rec["path"]).split(os.sep)[-1],
                                    "reproduction": rep})
        print(json.dumps(report["episodes"][-1], ensure_ascii=False)[:400], flush=True)
    both_exact = [e for e in report["episodes"]
                  if e["reproduction"].get("seat0", {}).get("exact") and e["reproduction"].get("seat1", {}).get("exact")]
    report["verdict"] = ("BOTH_SEATS_ENGINE_REPRODUCIBLE" if len(both_exact) == len(recs) and recs
                         else "PARTIAL" if both_exact else "ACTIONS_NOT_REPRODUCIBLE")
    report["n_both_seats_exact"] = len(both_exact)
    print(json.dumps({k: v for k, v in report.items() if k != "episodes"}, ensure_ascii=False, indent=1))
    out = pathlib.Path(r"D:/project/Kaggriculture.spatial-memory-rl/src/agent/experiments/results/"
                       "spatial_memory_rl_20260925/G0b_top_team_replay_provenance.json")
    out.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    print("wrote", out)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
