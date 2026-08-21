#!/usr/bin/env python3
"""Treatment run: real day-boundary teacher WITH the clean wheat_cap_only
option available in the option grid. Compares against the pre-existing
teacher baseline (nested_tail_v1, no wheat_cap_only) on the same 8-seed
Falsify battery.

Writes to a SEPARATE output file so it is never skipped by the baseline
harness's "already done" logic. Resumable: crashed/partial episodes re-run.

NOT live tetsuya. NOT 19100. Offline-only experiment driver.
"""
from __future__ import annotations

import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from tools.day_boundary_compiler import play_compiled_episode  # noqa: E402
from tools.teacher_vs_replay import file_replay_agent  # noqa: E402

SRC = os.path.join(
    ROOT, "src", "agent", "experiments", "results",
    "oracle_above_frontier", "falsify_yarn14_vs_tetsuya8.json",
)
BASELINE_OUT = os.path.join(
    ROOT, "src", "agent", "experiments", "results",
    "oracle_above_frontier", "day_compiler_vs_tetsuya8_nested_tail.json",
)
TREATMENT_OUT = os.path.join(
    ROOT, "src", "agent", "experiments", "results",
    "oracle_above_frontier", "day_compiler_vs_tetsuya8_wheat_cap_only.json",
)
WHEAT_OPTION = "wheat_cap_only"
HARNESS = "wheat_cap_only_v1"


def _load(src):
    with open(src, encoding="utf-8") as fh:
        return json.load(fh)


def _summarize(payload, label):
    games = payload.get("games") or []
    margins = [float(g.get("game_margin") or 0) for g in games]
    mean = sum(margins) / len(margins) if margins else 0.0
    wins = sum(1 for g in games if g.get("win") and not g.get("crash"))
    crashes = sum(1 for g in games if g.get("crash"))
    print("  [%s] n=%d mean=%.2f wins=%d crashes=%d"
          % (label, len(games), mean, wins, crashes))
    for g in games:
        print("    ep=%s margin=%s win=%s crash=%s"
              % (g.get("episode_id"), g.get("game_margin"),
                 g.get("win"), g.get("crash")))
    return mean, wins, crashes


def main():
    src = _load(SRC)
    jobs = list(src.get("games") or [])
    rows = []
    done = {}
    if os.path.isfile(TREATMENT_OUT):
        with open(TREATMENT_OUT, encoding="utf-8") as fh:
            prev = json.load(fh)
        if str(prev.get("harness")) == HARNESS:
            for row in prev.get("games") or []:
                if not row.get("crash"):
                    done[str(row.get("episode_id"))] = row
                    rows.append(row)
    os.makedirs(os.path.dirname(TREATMENT_OUT), exist_ok=True)
    n_total = len(jobs)
    for index, game in enumerate(jobs, 1):
        epid = str(game["episode_id"])
        if epid in done:
            print("skip", epid, index, "/", n_total, flush=True)
            continue
        print("TREATMENT ep=%s %d/%d" % (epid, index, n_total), flush=True)
        path = game["replay_path"]
        seat = int(game["replay_seat"])
        seed = game.get("replay_seed")

        def factory(p=path, s=seat):
            return file_replay_agent(p, s)

        rec = play_compiled_episode(
            seed, factory, candidate_first=False,
            log=lambda msg: print(msg, flush=True),
        )
        rec["episode_id"] = game["episode_id"]
        rec["replay_path"] = path
        rec["replay_seat"] = seat
        rec["index"] = index
        rec["n_total"] = n_total
        rows = [row for row in rows if str(row.get("episode_id")) != epid]
        rows.append(rec)
        done[epid] = rec
        # per-episode live A/B vs baseline
        base_margin = None
        if os.path.isfile(BASELINE_OUT):
            b = _load(BASELINE_OUT)
            for g in b.get("games") or []:
                if str(g.get("episode_id")) == epid:
                    base_margin = float(g.get("game_margin") or 0)
        used = WHEAT_OPTION in (rec.get("chosen_by_day") or {}).values()
        print("  ep=%s treatment_margin=%s baseline_margin=%s used_wheat=%s"
              % (epid, rec.get("game_margin"), base_margin, used), flush=True)
        payload = {
            "kind": "day_compiler_vs_replay_battery",
            "harness": HARNESS,
            "warning": "Winning a frozen trace is not beating that team's live policy.",
            "src": SRC,
            "n_done": len(done),
            "n_total": n_total,
            "crashes": sum(1 for row in rows if row.get("crash")),
            "games": rows,
        }
        with open(TREATMENT_OUT, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, indent=2, ensure_ascii=False)
            fh.write("\n")

    print("=== TREATMENT (wheat_cap_only available) ===")
    t_mean, t_wins, t_crash = _summarize(_load(TREATMENT_OUT), "treatment")

    print("=== BASELINE (nested_tail_v1, no wheat option) ===")
    b_mean, b_wins, b_crash = _summarize(_load(BASELINE_OUT), "baseline")

    # per-seed delta + non-WORSE check
    bmap = {str(g.get("episode_id")): g for g in (_load(BASELINE_OUT).get("games") or [])}
    tmap = {str(g.get("episode_id")): g for g in (_load(TREATMENT_OUT).get("games") or [])}
    print("=== PER-SEED DELTA (treatment - baseline) ===")
    worse = []
    for epid in sorted(set(bmap) | set(tmap)):
        bm = float((bmap.get(epid) or {}).get("game_margin") or 0)
        tm = float((tmap.get(epid) or {}).get("game_margin") or 0)
        d = tm - bm
        used = WHEAT_OPTION in ((tmap.get(epid) or {}).get("chosen_by_day") or {}).values()
        flag = "WORSE" if d < -1e-6 else "ok"
        if d < -1e-6:
            worse.append(epid)
        print("  ep=%s base=%.1f treat=%.1f delta=%+.1f used_wheat=%s %s"
              % (epid, bm, tm, d, used, flag))
    print("mean delta = %+.2f" % (t_mean - b_mean))
    print("non-WORSE (no seed worse):", "PASS" if not worse else "FAIL " + str(worse))
    print("mean>0 gate:", "PASS" if t_mean > 0 else "FAIL (%.2f)" % t_mean)
    print("wrote", TREATMENT_OUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
