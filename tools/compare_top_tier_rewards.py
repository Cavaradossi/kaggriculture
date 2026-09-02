"""Compare our reward distribution against a freshly sampled top-tier set.

sync_top_replays.py accumulates into one catalog, so the file mixes episodes
from whenever each one was first seen. Comparing our current form against a
mix of months-old and fresh episodes would silently smuggle in the opponent
drift documented in RESEARCH 3.8. This tool therefore filters by episode id
before comparing.

It reports, per team and for us:

* episode count, win rate, and reward mean / median / min / max / CV
* the reward gap between us and the top-tier set
* the gap expressed as a multiple, which is what the BT rating actually
  responds to far more than the raw money difference

Usage::

    python tools/compare_top_tier_rewards.py
    python tools/compare_top_tier_rewards.py --min-episode-id 104700000
    python tools/compare_top_tier_rewards.py --ours 55931105 --ours 55772526
"""

from __future__ import annotations

import argparse
import json
import os
import statistics
from collections import defaultdict

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REFERENCES = os.path.join(REPO, "replay_catalog", "references")
SUBMISSIONS = os.path.join(REPO, "replay_catalog", "submissions")


def wilson(k, n, z=1.96):
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    m = z * (p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5
    return ((c - m) / d, (c + m) / d)


def summarise(name, values, wins=None, n_games=None):
    n = len(values)
    if not n:
        return None
    mean = sum(values) / n
    sd = statistics.pstdev(values) if n > 1 else 0.0
    s = {
        "name": name, "n": n, "mean": mean,
        "median": statistics.median(values),
        "min": min(values), "max": max(values),
        "cv": (sd / mean * 100.0) if mean else float("nan"),
    }
    if wins is not None and n_games:
        s["win_rate"] = wins / n_games
        s["wilson"] = wilson(wins, n_games)
    return s


def show(s):
    if s is None:
        return
    base = (f"  {s['name']:<22} n={s['n']:>4}  mean={s['mean']:>9,.0f} "
            f"med={s['median']:>9,.0f} min={s['min']:>8,.0f} "
            f"max={s['max']:>9,.0f} CV={s['cv']:>5.1f}%")
    if "win_rate" in s:
        base += (f"  win={s['win_rate']:.3f} "
                 f"[{s['wilson'][0]:.2f},{s['wilson'][1]:.2f}]")
    print(base)


def top_tier_rows(path, min_id):
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    by_team = defaultdict(list)
    all_vals = []
    for ep in data.get("episodes", []):
        eid = int(ep.get("episode_id") or 0)
        if eid < min_id:
            continue
        seats = ep.get("seats") or []
        if len(seats) < 2:
            continue
        for st in seats:
            team = st.get("team")
            reward = st.get("reward")
            if team is None or reward is None:
                continue
            by_team[team].append(float(reward))
            all_vals.append(float(reward))
    return by_team, all_vals, data.get("captured_at")


def our_rows(sub_id, min_id):
    with open(os.path.join(SUBMISSIONS, f"{sub_id}.json"), encoding="utf-8") as fh:
        data = json.load(fh)
    vals, wins, games = [], 0, 0
    for e in data.get("episodes", []):
        if e.get("self_play"):
            continue
        eid = int(e.get("episode_id") or 0)
        if eid < min_id:
            continue
        seats = e.get("our_seats") or []
        seat = e.get("our_seat")
        if seat is None:
            seat = seats[0] if seats else 0
        rewards = e.get("rewards") or []
        if len(rewards) < 2:
            continue
        vals.append(float(rewards[seat]))
        games += 1
        if float(rewards[seat]) > float(rewards[1 - seat]):
            wins += 1
    return vals, wins, games


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--top-tier", default=os.path.join(REFERENCES, "top-live.json"))
    ap.add_argument("--ours", action="append", default=None)
    ap.add_argument("--min-episode-id", type=int, default=104_700_000,
                    help="drop older episodes so the comparison is time-matched")
    args = ap.parse_args()
    ours_ids = args.ours or ["55931105", "55772526"]

    by_team, all_vals, captured = top_tier_rows(args.top_tier, args.min_episode_id)
    print("=" * 104)
    print("  TOP-TIER REWARD DISTRIBUTION (fresh sample)")
    print("=" * 104)
    print(f"  source            : {os.path.basename(args.top_tier)}")
    print(f"  captured_at       : {captured}")
    print(f"  min_episode_id    : {args.min_episode_id}  "
          f"(older episodes excluded: sync_top_replays accumulates)")
    print(f"  teams={len(by_team)}  seat-observations={len(all_vals)}")

    if not all_vals:
        print("\n  no episodes pass the id filter; lower --min-episode-id")
        return

    print(f"\n  {'team':<22} {'n':>4} {'mean':>10} {'median':>10} "
          f"{'min':>9} {'max':>10} {'CV':>7}")
    for team, vals in sorted(by_team.items(),
                             key=lambda kv: -sum(kv[1]) / len(kv[1])):
        show(summarise(team, vals))
    print("  " + "-" * 96)
    top_all = summarise("TOP-TIER (pooled)", all_vals)
    show(top_all)

    print(f"\n{'=' * 104}")
    print("  OUR SUBMISSIONS (same id filter)")
    print("=" * 104)
    our_summaries = []
    for sid in ours_ids:
        vals, wins, games = our_rows(sid, args.min_episode_id)
        s = summarise(f"{sid} (ours)", vals, wins, games)
        show(s)
        if s:
            our_summaries.append(s)

    if top_all and our_summaries:
        print(f"\n{'=' * 104}")
        print("  GAP")
        print("=" * 104)
        for s in our_summaries:
            print(f"  {s['name']:<22} mean {s['mean']:>9,.0f} vs top-tier "
                  f"{top_all['mean']:>9,.0f}  -> {s['mean'] - top_all['mean']:>+9,.0f} "
                  f"({(s['mean'] / top_all['mean'] - 1) * 100:>+6.1f}%)   "
                  f"ratio {s['mean'] / top_all['mean']:.3f}")
            print(f"  {'':<22} median {s['median']:>7,.0f} vs "
                  f"{top_all['median']:>9,.0f}  -> "
                  f"{s['median'] - top_all['median']:>+9,.0f}")
        print("\n  Note: the BT rating reacts to win rate, not to the money gap. "
              "\n  A moderate mean gap with a much larger rating gap is the "
              "signature of a\n  consistency problem; a large mean gap with a "
              "moderate rating gap means the\n  field simply earns more.")


if __name__ == "__main__":
    main()
