"""How much of a downloaded replay is genuine action data, per seat.

The repo note "the opponent half of a downloaded episode is our mirror, actions not
recoverable" was written from validation episodes, where the opponent IS our own agent.
This scan measures, over every raw replay in the observer store, the per-step agreement
between the two seats' action streams so the question "can we train on other teams' games"
is answered from bytes instead of from that note.
"""
import glob, hashlib, json, os, sys
from datetime import datetime, timezone

STORE = r"D:/project/kaggriculture/.research/competition-observer/objects"
OURS = "OnlyFarms"


def action_stream(steps, seat):
    out = []
    for row in steps:
        cell = row[seat] if len(row) > seat else None
        out.append(json.dumps(cell.get("action") if cell else None, sort_keys=True))
    return out


def main():
    files = sorted(glob.glob(os.path.join(STORE, "*", "episode-*-replay.json")))
    rows = []
    for p in files:
        try:
            with open(p, encoding="utf-8") as fh:
                d = json.load(fh)
        except Exception as exc:                                    # noqa: BLE001
            rows.append({"file": os.path.basename(p), "load_error": str(exc)[:80]})
            continue
        teams = [str(t) for t in (d.get("info", {}).get("TeamNames") or [])]
        steps = d.get("steps") or []
        if len(steps) < 2:
            rows.append({"file": os.path.basename(p), "load_error": "too few steps"})
            continue
        a0, a1 = action_stream(steps, 0), action_stream(steps, 1)
        agree = sum(1 for x, y in zip(a0, a1) if x == y) / len(a0)
        rewards = d.get("rewards") or []
        rows.append({
            "episode": os.path.basename(p).split("-")[1],
            "teams": teams,
            "ours_present": OURS in teams,
            "both_third_party": len(teams) == 2 and OURS not in teams,
            "steps": len(a0),
            "action_agreement": round(agree, 4),
            "stream_sha": [hashlib.sha256("".join(a0).encode()).hexdigest()[:8],
                           hashlib.sha256("".join(a1).encode()).hexdigest()[:8]],
            "rewards": rewards,
            "statuses": d.get("statuses"),
        })

    both = [r for r in rows if r.get("both_third_party")]
    mixed = [r for r in rows if r.get("ours_present")]
    def hi(team_rows):
        best = {}
        for r in team_rows:
            for i, t in enumerate(r["teams"]):
                cash = (r.get("rewards") or [None, None])[i]
                if cash is not None and (t not in best or cash > best[t]):
                    best[t] = cash
        return sorted(best.items(), key=lambda kv: -kv[1])

    out = {
        "captured_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "source": f"python tools/_replay_action_recoverability.py over {len(files)} raw replays in {STORE}",
        "n_files": len(files),
        "n_load_failed": sum(1 for r in rows if "load_error" in r),
        "n_both_third_party": len(both),
        "n_ours_present": len(mixed),
        "agreement_histogram_both_third_party": hist([r["action_agreement"] for r in both]),
        "agreement_histogram_ours_present": hist([r["action_agreement"] for r in mixed]),
        "fully_identical_both_third_party": sum(1 for r in both if r["action_agreement"] > 0.999),
        "best_terminal_cash_by_team_both_third_party": hi(both)[:25],
        "episodes_per_team_both_third_party": count_teams(both),
        "rows": rows,
    }
    print(json.dumps({k: v for k, v in out.items() if k != "rows"}, indent=1, ensure_ascii=False))
    return out


def hist(vals):
    buckets = {"0.0-0.1": 0, "0.1-0.5": 0, "0.5-0.9": 0, "0.9-0.999": 0, "0.999-1.0": 0}
    for v in vals:
        if v > 0.999: buckets["0.999-1.0"] += 1
        elif v >= 0.9: buckets["0.9-0.999"] += 1
        elif v >= 0.5: buckets["0.5-0.9"] += 1
        elif v >= 0.1: buckets["0.1-0.5"] += 1
        else: buckets["0.0-0.1"] += 1
    return buckets


def count_teams(both):
    c = {}
    for r in both:
        for t in r["teams"]:
            c[t] = c.get(t, 0) + 1
    return dict(sorted(c.items(), key=lambda kv: -kv[1])[:25])


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    data = main()
    path = os.path.join(os.path.dirname(__file__), "..",
                        "src", "agent", "experiments", "results", "spatial_memory_rl_20260925",
                        "G0b_replay_action_recoverability.json")
    path = os.path.abspath(path)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=1, ensure_ascii=False)
    print("wrote", path)
