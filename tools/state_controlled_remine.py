#!/usr/bin/env python3
"""P4: state-controlled re-mine of policy_graph divergences.

The original `policy_graph.py --self-trace-seeds` divergence is CONFOUNDED by
construction: it simulates OUR agent on its own episode seeds, then compares the
modal intent at a COARSE state signature (day-bucket, quads, herd-bucket, ...)
to the winner consensus at the same coarse signature. Because the states are
never controlled, "our PASS vs winner CARE at day_bucket0/herd1" may simply mean
our agent had no animals there (CARE physically impossible) while the winner did.

This tool closes the loop with STATE CONTROL:
  For each divergence coarse-state, take the EXACT observation that a top-live
  winner actually saw at that coarse-state, feed it to OUR live agent, and read
  our agent's intent. If our agent now produces the winner-consensus intent, the
  original divergence was a state-availability confound (COLLAPSE). If it still
  differs, there is a real residual behavioral gap (PERSIST).

Streams winner episodes one at a time (loading all 61 at once would OOM an 8GB
machine). Per-probe session isolation via reset_sessions().

Usage:
  ./.venv/bin/python tools/state_controlled_remine.py \
      --manifest replay_catalog/references/top-live.json \
      --replay-root replay/reference/top-live/episodes \
      --divergences replay_catalog/references/policy_graph_self.json \
      --output replay_catalog/references/state_controlled_remine.json \
      --cap 150
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from tools.policy_graph import (  # noqa: E402
    state_sig, primary_intent, SIG_LABELS, label_sig, load_episode,
)
from kaggle_environments import make  # noqa: E402
from src.agent.policy import agent as live_agent  # noqa: E402
from src.agent.contracts import RunMode, set_run_mode  # noqa: E402
from src.agent.policy import reset_sessions  # noqa: E402


def micro_animal_count(observation, seat):
    farms = observation.get("farms") or []
    if seat >= len(farms):
        return 0
    farm = farms[seat]
    n = 0
    for row in farm.get("tiles") or []:
        for tile in row:
            if isinstance(tile, dict) and tile.get("kind") in ("ANIMAL", "PASTURE"):
                n += 1
    return n


def collect_matched(manifest_path, replay_root, dive_by_sig, max_episodes):
    """Stream winner episodes; collect (obs, winner_intent, micro_animals) per sig."""
    with open(manifest_path, encoding="utf-8") as fh:
        manifest = json.load(fh)
    records = {row["episode_id"]: row for row in manifest["episodes"]}
    matched = defaultdict(list)
    seen_ep = 0
    for team in manifest["leaderboard"]:
        for chosen in team["episodes"]:
            if seen_ep >= max_episodes:
                break
            record = records[chosen["episode_id"]]
            seat = chosen["seat"]
            try:
                replay = load_episode(os.path.join(replay_root, record["raw_path"]))
            except Exception as exc:  # noqa: BLE001
                print(f"  skip {record['raw_path']}: {exc}", flush=True)
                continue
            seen_ep += 1
            for step in replay.get("steps") or []:
                if not isinstance(step, list) or len(step) <= seat:
                    continue
                ss = step[seat]
                if not isinstance(ss, dict):
                    continue
                obs = ss.get("observation") or {}
                if not obs.get("farms"):
                    continue
                sig = state_sig(obs, seat)
                if sig not in dive_by_sig:
                    continue
                winner_action = ss.get("action")
                winner_intent = (primary_intent(winner_action)
                                 if isinstance(winner_action, dict) else ("PASS",))
                matched[sig].append((obs, winner_intent,
                                     micro_animal_count(obs, seat)))
            del replay  # bound memory: one episode at a time
    return matched


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest", default="replay_catalog/references/top-live.json")
    ap.add_argument("--replay-root", default="replay/reference/top-live/episodes")
    ap.add_argument("--divergences",
                    default="replay_catalog/references/policy_graph_self.json")
    ap.add_argument("--output",
                    default="replay_catalog/references/state_controlled_remine.json")
    ap.add_argument("--cap", type=int, default=150,
                    help="max winner obs probed per divergence coarse-state")
    ap.add_argument("--max-episodes", type=int, default=10**9,
                    help="smoke-test limit on winner episodes scanned")
    args = ap.parse_args()

    with open(args.divergences, encoding="utf-8") as fh:
        dive_doc = json.load(fh)
    divergences = dive_doc.get("divergences") or []
    dive_by_sig = {}
    for d in divergences:
        sig = tuple(d["state"][k] for k in SIG_LABELS)
        dive_by_sig[sig] = d
    print(f"loaded {len(dive_by_sig)} divergences from {args.divergences}", flush=True)

    set_run_mode(RunMode.LOCAL_DEV)
    print(f"streaming winner episodes (max {args.max_episodes}) ...", flush=True)
    matched = collect_matched(args.manifest, args.replay_root, dive_by_sig,
                              args.max_episodes)
    total_matched = sum(len(v) for v in matched.values())
    print(f"  matched {total_matched} winner obs across "
          f"{sum(1 for v in matched.values() if v)} divergence states", flush=True)

    results = []
    for sig, d in dive_by_sig.items():
        samples = matched.get(sig, [])[: args.cap]
        n = len(samples)
        if n == 0:
            results.append({"state": d["state"],
                            "top_consensus": d["top_consensus"],
                            "our_self_trace_intent": d["our_intent"],
                            "n_matched": 0, "verdict": "NO_MATCHING_OBS"})
            continue
        collapse = persist = 0
        micros = []
        target = tuple(d["top_consensus"])
        for obs, _winner_intent, micro_animals in samples:
            reset_sessions()
            try:
                our_action = live_agent(obs, {})
            except Exception:  # noqa: BLE001
                our_action = None
            our_intent = (primary_intent(our_action)
                          if isinstance(our_action, dict) else ("PASS",))
            if our_intent == target:
                collapse += 1
            else:
                persist += 1
            micros.append(micro_animals)
        micros.sort()
        results.append({
            "state": d["state"],
            "top_consensus": d["top_consensus"],
            "our_self_trace_intent": d["our_intent"],
            "n_matched": n,
            "n_collapse": collapse,
            "n_persist": persist,
            "collapse_rate": round(collapse / n, 3),
            "median_micro_animals_at_state": micros[len(micros) // 2],
            "verdict": "COLLAPSE" if collapse > persist else "PERSIST",
        })

    summary = {
        "total_divergences": len(results),
        "with_matching_obs": sum(1 for r in results if r["n_matched"] > 0),
        "collapse": sum(1 for r in results if r.get("verdict") == "COLLAPSE"),
        "persist": sum(1 for r in results if r.get("verdict") == "PERSIST"),
        "no_matching_obs": sum(1 for r in results if r.get("verdict") == "NO_MATCHING_OBS"),
    }
    out_doc = {
        "captured_at_note": "P4 state-controlled re-mine: feed winner obs to our agent",
        "cap_per_divergence": args.cap,
        "per_divergence": results,
        "summary": summary,
    }
    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)
    with open(args.output, "w", encoding="utf-8") as fh:
        json.dump(out_doc, fh, indent=2, ensure_ascii=False)
    print(f"\nSUMMARY: {summary}", flush=True)
    for r in results:
        if r["n_matched"] > 0:
            st = r["state"]
            print(f"  d{st['day_bucket']*3:>2}+ q{st['quads']} h{st['herd']} "
                  f"c{st['crops']} ${st['cash']} crew{st['crew']:>2}: "
                  f"TOP={r['top_consensus']} OURS_selftrace={r['our_self_trace_intent']} "
                  f"-> {r['verdict']} (collapse {r['n_collapse']}/{r['n_matched']}, "
                  f"median_animals={r['median_micro_animals_at_state']})", flush=True)
    print(f"\nwrote {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
