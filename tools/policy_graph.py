#!/usr/bin/env python3
"""State->action policy graph mined from top-player replays (Point #2 revival).

The earlier `analyze_top_branches.py` computed state->action branch statistics and
`phase_profile.py` built a milestone transition graph, but neither was used to
*synthesize* a policy. This tool closes that gap: it treats each turn as a
(state-signature, primary-intent) pair, aggregates over all top-live winner seats,
and emits the TOP-PLAYER CONSENSUS policy -- the modal intent per coarse state.

Two outputs:
  1. `behavioral_template` -- the most common (state -> intent) pairs: the macro
     behavior of winning agents, the imitation target for mechanism-constrained
     imitation learning (MODELING §2.3 Observe->Infer).
  2. `divergences` -- when run with --self-trace-seeds, our live agent is simulated
     and compared state-by-state to the consensus; states where our modal intent
     differs from the top consensus (with enough samples on both sides) are ranked
     as concrete, actionable improvement targets.

State signature is intentionally COARSE (day-bucket, quadrants, herd-bucket,
crop-bucket, cash-bucket) so every cell has enough samples to be meaningful.

Usage:
  ./.venv/bin/python tools/policy_graph.py --output replay_catalog/references/policy_graph.json
  ./.venv/bin/python tools/policy_graph.py --self-trace-seeds 0,1,2 \
      --output replay_catalog/references/policy_graph_self.json
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from collections import Counter, defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from tools.replay_io import load_episode  # noqa: E402


# --------------------------------------------------------------------------
# state signature + intent extraction
# --------------------------------------------------------------------------
def _bucket(value, edges):
    """Map a scalar to a coarse label index given ascending edge thresholds."""
    for i, edge in enumerate(edges):
        if value < edge:
            return i
    return len(edges)


def state_sig(observation, seat):
    farms = observation.get("farms") or []
    farm = farms[seat] if seat < len(farms) else {}
    day = int(observation.get("day", 0) or 0)
    quads = len(farm.get("unlocked_quadrants") or ["NW"])
    hands = len(farm.get("hands") or [])
    crops = animals = 0
    for row in farm.get("tiles") or []:
        for tile in row:
            if not isinstance(tile, dict):
                continue
            if tile.get("crop"):
                crops += 1
            elif tile.get("kind") in ("ANIMAL", "PASTURE"):
                animals += 1
    money = float(farm.get("money", 0) or 0)
    return (
        day // 3,                              # 10 day-buckets of 3 days
        quads,                                # 2/3/4 quadrants
        _bucket(animals, (5, 10, 14, 99)),    # herd bucket
        _bucket(crops, (15, 30, 50, 99)),     # crop-tile bucket
        _bucket(money, (5000, 15000, 40000, 999999999)),  # cash bucket
        _bucket(hands, (4, 8, 12, 99)),       # crew bucket
    )


# Strategic actions, highest priority first. A turn's "intent" is its highest
# priority strategic op (with item), so the consensus policy surfaces EXPANSION
# timing, crop choice, liquidation behavior -- not the dominant micro-op (MOVE),
# which would otherwise drown out every signal.
STRATEGIC_PRIORITY = [
    "BUY_LAND", "BUY_ANIMAL", "BUY_SEED", "BUY_PRODUCT",
    "PLANT", "HARVEST", "FERTILIZE", "SELL", "HIRE", "DIG", "BUILD", "PICKUP",
]


def primary_intent(action):
    """Strategic per-turn intent: highest-priority non-move op, with item."""
    if not isinstance(action, dict):
        return ("PASS",)
    candidates = []
    has_move = False
    for channel in ("farmer", "hands", "market"):
        value = action.get(channel)
        commands = [value] if channel == "farmer" else (value or [])
        for command in commands:
            if not isinstance(command, list) or not command:
                continue
            op = command[0]
            if op in ("NORTH", "SOUTH", "EAST", "WEST"):
                has_move = True
                continue
            items = tuple(a for a in command[1:] if isinstance(a, str))
            candidates.append((op,) + items)
    if not candidates:
        return ("MOVE",) if has_move else ("PASS",)
    candidates.sort(key=lambda c: STRATEGIC_PRIORITY.index(c[0])
                    if c[0] in STRATEGIC_PRIORITY else len(STRATEGIC_PRIORITY))
    return candidates[0]


def load_top_sequences(manifest_path, replay_root):
    with open(manifest_path, encoding="utf-8") as source:
        manifest = json.load(source)
    records = {row["episode_id"]: row for row in manifest["episodes"]}
    out = []
    for team in manifest["leaderboard"]:
        for chosen in team["episodes"]:
            record = records[chosen["episode_id"]]
            replay = load_episode(os.path.join(replay_root, record["raw_path"]))
            out.append({"team": team["team_name"], "seat": chosen["seat"],
                        "reward": replay["rewards"][chosen["seat"]],
                        "replay": replay})
    return out


def collect_pairs(sequences, use_winner_only=True):
    """Yield (state_sig, intent) for every turn of every sequence."""
    pairs = []
    for seq in sequences:
        replay = seq["replay"]
        seat = seq["seat"]
        for step in replay.get("steps") or []:
            if not isinstance(step, list) or len(step) <= seat:
                continue
            seat_step = step[seat]
            if not isinstance(seat_step, dict):
                continue
            obs = seat_step.get("observation") or {}
            action = seat_step.get("action")
            if not obs.get("farms"):
                continue
            pairs.append((state_sig(obs, seat),
                          primary_intent(action) if isinstance(action, dict) else ("PASS",)))
    return pairs


def build_consensus(pairs):
    per_state = defaultdict(Counter)
    for sig, intent in pairs:
        per_state[sig][intent] += 1
    policy = {}
    for sig, counter in per_state.items():
        total = sum(counter.values())
        modal, modal_n = counter.most_common(1)[0]
        top3 = counter.most_common(3)
        policy[sig] = {
            "total": total,
            "modal": list(modal),
            "modal_share": modal_n / total,
            "entropy": _entropy(counter),
            "top3": [[list(k), v] for k, v in top3],
        }
    return policy


def _entropy(counter):
    import math
    total = sum(counter.values())
    if total == 0:
        return 0.0
    h = 0.0
    for v in counter.values():
        p = v / total
        h -= p * math.log(p)
    return h


# --------------------------------------------------------------------------
# self trace (our live agent)
# --------------------------------------------------------------------------
def collect_self_pairs(seeds):
    from kaggle_environments import make  # noqa: E402
    from src.agent.policy import agent as live_agent  # noqa: E402
    from src.agent.contracts import RunMode, set_run_mode  # noqa: E402
    from src.agent.policy import reset_sessions  # noqa: E402
    pairs = []
    for seed in seeds:
        set_run_mode(RunMode.LOCAL_DEV)
        reset_sessions()
        env = make("kaggriculture", configuration={"seed": seed})
        env.run([live_agent, "pass"])
        for step in env.steps:
            if not isinstance(step, list) or len(step) < 1 or not isinstance(step[0], dict):
                continue
            obs = step[0].get("observation") or {}
            action = step[0].get("action")
            if not obs.get("farms"):
                continue
            pairs.append((state_sig(obs, 0),
                          primary_intent(action) if isinstance(action, dict) else ("PASS",)))
    return pairs


# --------------------------------------------------------------------------
# reporting
# --------------------------------------------------------------------------
SIG_LABELS = ["day_bucket", "quads", "herd", "crops", "cash", "crew"]


def label_sig(sig):
    return dict(zip(SIG_LABELS, sig))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest", default="replay_catalog/references/top-live.json")
    ap.add_argument("--replay-root", default="replay/reference/top-live/episodes")
    ap.add_argument("--self-trace-seeds", default=None,
                    help="comma list; if set, simulate our live agent for divergence")
    ap.add_argument("--min-state-count", type=int, default=20,
                    help="ignore sparse states in divergence ranking")
    ap.add_argument("--output")
    args = ap.parse_args()

    print(f"loading top-live sequences from {args.manifest} ...", flush=True)
    seqs = load_top_sequences(args.manifest, args.replay_root)
    pairs = collect_pairs(seqs)
    consensus = build_consensus(pairs)
    print(f"  {len(seqs)} sequences, {len(pairs)} turn-pairs, "
          f"{len(consensus)} distinct states", flush=True)

    # behavioral template: highest-volume (state -> intent) cells
    templated = sorted(consensus.items(),
                       key=lambda kv: kv[1]["total"], reverse=True)[:40]
    behavioral_template = [{"state": label_sig(sig),
                            "intent": c["modal"],
                            "share": round(c["modal_share"], 2),
                            "total": c["total"]}
                           for sig, c in templated]

    report = {
        "captured_at_note": "top-live winner seats consensus policy",
        "sequences": len(seqs),
        "turn_pairs": len(pairs),
        "states": len(consensus),
        "behavioral_template": behavioral_template,
        "consensus": {str(k): v for k, v in consensus.items()},
    }

    divergences = []
    if args.self_trace_seeds:
        seeds = [int(s) for s in args.self_trace_seeds.split(",") if s != ""]
        print(f"self-tracing our live agent on seeds {seeds} ...", flush=True)
        self_pairs = collect_self_pairs(seeds)
        self_policy = build_consensus(self_pairs)
        for sig, c in consensus.items():
            sp = self_policy.get(sig)
            if not sp or c["total"] < args.min_state_count or sp["total"] < args.min_state_count:
                continue
            if tuple(sp["modal"]) != tuple(c["modal"]):
                divergences.append({
                    "state": label_sig(sig),
                    "top_consensus": c["modal"],
                    "top_consensus_share": round(c["modal_share"], 2),
                    "top_count": c["total"],
                    "our_intent": sp["modal"],
                    "our_share": round(sp["modal_share"], 2),
                    "our_count": sp["total"],
                })
        divergences.sort(key=lambda d: (d["top_count"] + d["our_count"]), reverse=True)
        report["divergences"] = divergences
        report["self_turn_pairs"] = len(self_pairs)
        # Persist our own consensus so a later run can diff WITHOUT re-simulating.
        report["self_consensus"] = {str(k): v for k, v in self_policy.items()}
        print(f"  found {len(divergences)} divergent states (>= {args.min_state_count} samples)",
              flush=True)

    print("\n=== TOP BEHAVIORAL TEMPLATE (state -> winning intent) ===")
    for row in behavioral_template[:20]:
        st = row["state"]
        print(f"  d{st['day_bucket']*3:>2}+{st['quads']}q h{st['herd']} "
              f"c{st['crops']} ${st['cash']} crew{st['crew']:>2} -> "
              f"{row['intent']} ({row['share']:.0%}, n={row['total']})")

    if divergences:
        print("\n=== DIVERGENCES (our intent != top consensus) ===")
        for d in divergences[:25]:
            st = d["state"]
            print(f"  d{st['day_bucket']*3:>2}+{st['quads']}q h{st['herd']} "
                  f"c{st['crops']} ${st['cash']} crew{st['crew']:>2}: "
                  f"TOP={d['top_consensus']}({d['top_consensus_share']:.0%}) "
                  f"vs OURS={d['our_intent']}({d['our_share']:.0%}) "
                  f"[n {d['top_count']}/{d['our_count']}]")

    if args.output:
        os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)
        with open(args.output, "w", encoding="utf-8") as fh:
            json.dump(report, fh, indent=2, ensure_ascii=False)
        print(f"\nwrote {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
