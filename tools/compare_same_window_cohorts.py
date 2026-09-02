"""Compare two of our submissions over an overlapping episode window.

Public score cannot rank two submissions (it drifts while active and freezes
on exit), but win rate over public episodes is behaviour and can. The trap is
that the two submissions are rarely evaluated over the same period, and the
opponent pool turns over fast: an older submission accumulates episodes
against a weaker early field, which inflates or deflates its win rate for
reasons that have nothing to do with strategy.

Episode ids are allocated globally and increase over time, so they serve as a
time proxy. This tool:

1. reports each submission's id range, so the overlap is visible
2. splits both into id bands and shows win rate per band, which exposes a
   time trend inside the longer-lived submission
3. restricts both to the overlapping id window and compares win rate, reward
   mean/median/min/max, CV and tail fraction there

Read the band table before the overlap table. If the long-lived submission's
win rate decays across bands, its headline win rate is a time artefact and the
overlap window is the only fair comparison.

Usage::

    python tools/compare_same_window_cohorts.py
    python tools/compare_same_window_cohorts.py --other 55931105 --base 55772526
"""

from __future__ import annotations

import argparse
import json
import os
import statistics

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CATALOG_DIR = os.path.join(REPO, "replay_catalog", "submissions")


def load(sub_id):
    path = os.path.join(CATALOG_DIR, f"{sub_id}.json")
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def public_rows(cat):
    out = []
    for e in cat.get("episodes", []):
        if e.get("self_play"):
            continue
        seats = e.get("our_seats") or []
        seat = e.get("our_seat")
        if seat is None:
            seat = seats[0] if seats else 0
        rewards = e.get("rewards") or []
        if len(rewards) < 2:
            continue
        out.append({
            "id": int(e["episode_id"]),
            "seat": seat,
            "our": float(rewards[seat]),
            "opp": float(rewards[1 - seat]),
            "margin": float(rewards[seat]) - float(rewards[1 - seat]),
        })
    return out


def wilson(k, n, z=1.96):
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    m = z * (p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5
    return ((c - m) / d, (c + m) / d)


def stats(rows, label):
    if not rows:
        print(f"  {label:<28} (no rows)")
        return None
    n = len(rows)
    our = [r["our"] for r in rows]
    w = sum(1 for r in rows if r["margin"] > 0)
    mean = sum(our) / n
    sd = statistics.pstdev(our) if n > 1 else 0.0
    lo, hi = wilson(w, n)
    s = {
        "label": label, "n": n, "wins": w, "losses": n - w,
        "win_rate": w / n, "wilson": (lo, hi),
        "mean": mean, "median": statistics.median(our),
        "min": min(our), "max": max(our),
        "cv": (sd / mean * 100.0) if mean else float("nan"),
        "margin": sum(r["margin"] for r in rows) / n,
    }
    return s


def show(s):
    if s is None:
        return
    print(f"  {s['label']:<26} n={s['n']:>4}  W-L={s['wins']}-{s['losses']:<4} "
          f"win={s['win_rate']:.3f} [{s['wilson'][0]:.2f},{s['wilson'][1]:.2f}]  "
          f"mean={s['mean']:>9,.0f} med={s['median']:>9,.0f} "
          f"min={s['min']:>8,.0f} max={s['max']:>9,.0f} CV={s['cv']:>5.1f}% "
          f"margin={s['margin']:>+9,.0f}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="55772526",
                    help="longer-lived submission (usually the older one)")
    ap.add_argument("--other", default="55931105",
                    help="shorter-lived submission to compare against")
    ap.add_argument("--bands", type=int, default=8)
    args = ap.parse_args()

    base_rows = public_rows(load(args.base))
    other_rows = public_rows(load(args.other))
    base_rows.sort(key=lambda r: r["id"])
    other_rows.sort(key=lambda r: r["id"])

    print("=" * 100)
    print("  EPISODE-ID RANGE  (global ids increase over time)")
    print("=" * 100)
    print(f"  {args.base}: n={len(base_rows):>4}  "
          f"{base_rows[0]['id']} .. {base_rows[-1]['id']}")
    print(f"  {args.other}: n={len(other_rows):>4}  "
          f"{other_rows[0]['id']} .. {other_rows[-1]['id']}")

    lo = max(base_rows[0]["id"], other_rows[0]["id"])
    hi = min(base_rows[-1]["id"], other_rows[-1]["id"])
    print(f"  overlap window   : {lo} .. {hi}")
    if lo > hi:
        print("\n  NO OVERLAP -- the two submissions were never evaluated in the "
              "same id range.\n  A direct win-rate comparison is not available.")
        return

    print("\n" + "=" * 100)
    print(f"  TIME TREND inside {args.base}  (equal-count bands by episode id)")
    print("=" * 100)
    n = len(base_rows)
    size = max(1, n // args.bands)
    for i in range(0, n, size):
        chunk = base_rows[i:i + size]
        if len(chunk) < 5:
            continue
        show(stats(chunk, f"id {chunk[0]['id']}..{chunk[-1]['id']}"))

    print("\n" + "=" * 100)
    print("  HEADLINE (all public episodes, NOT time-matched)")
    print("=" * 100)
    show(stats(base_rows, f"{args.base} (all)"))
    show(stats(other_rows, f"{args.other} (all)"))

    b_over = [r for r in base_rows if lo <= r["id"] <= hi]
    o_over = [r for r in other_rows if lo <= r["id"] <= hi]
    print(f"\n{'=' * 100}")
    print(f"  SAME-WINDOW  ids {lo}..{hi}")
    print("=" * 100)
    sb = stats(b_over, f"{args.base} (window)")
    so = stats(o_over, f"{args.other} (window)")
    show(sb)
    show(so)
    if sb and so:
        d = so["win_rate"] - sb["win_rate"]
        print(f"\n  win_rate delta ({args.other} - {args.base}) = {d:+.3f} "
              f"({d * 100:+.1f} pp)")
        print("  Wilson intervals "
              f"{'OVERLAP (not decisive)' if not (so['wilson'][0] > sb['wilson'][1] or sb['wilson'][0] > so['wilson'][1]) else 'DISJOINT (decisive)'}")
        print(f"  mean delta  = {so['mean'] - sb['mean']:+,.0f}")
        print(f"  CV          = {sb['cv']:.1f}% vs {so['cv']:.1f}%")


if __name__ == "__main__":
    main()
