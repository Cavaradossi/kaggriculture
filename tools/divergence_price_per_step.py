#!/usr/bin/env python3
"""What is one differing decision step worth, measured on our own games?

The action-stream ruler (tools/action_stream_divergence.py) found games where the two seats chose the
same multiset on all 720 steps. Those are natural A/A pairs: the engine put two identical programs in
one shared market, so whatever their coins differ by is the market's own seat asymmetry and not a policy
difference. That anchors zero, and the slope of |coin gap| against the number of divergent steps says how
much a differing decision is worth on the field we actually meet.

The slope is a description of the observed field, not a difficulty score: a divergent step is a property
of the pair, and we cannot tell from the replay whether the step was a better choice or merely a different
one. Read it together with the anchor: a gap inside the anchor band carries no strength information at all.

Offline and read-only. It runs no engine game and touches no network.

Run:  python tools/divergence_price_per_step.py <divergence.json> [<more.json> ...] [--out <file>]
"""
from __future__ import annotations

import argparse
import json
import pathlib
import statistics
import sys

CAVEATS = [
    "a divergent step is a property of the pair, not of us: the replay cannot say whether the step was a "
    "better choice or merely a different one, so this slope is not a difficulty score",
    "the ratio is computed per game and summarised by a median, because games where a small coin "
    "difference rides on many steps would otherwise dominate a mean",
    "the anchor band is the widest |gap| observed among games whose two seats chose identically on every "
    "step; it is an observed floor of the engine's own asymmetry, not a bound, and it grows with samples",
    "coin differences and step differences share an opponent: a different programme both diverges more and "
    "earns differently, so the slope mixes the two and is not a causal effect of changing one step",
]


def divergent_steps(row):
    return int(round((1.0 - row["agreement_overall"]) * row["steps"]))


def identical_play_anchor(rows):
    """The A/A games: seats that chose identically on every step, and how far apart they still landed."""
    gaps = [row["gap_ours_minus_theirs"] for row in rows if divergent_steps(row) == 0]
    return {"games": len(gaps),
            "max_abs_gap": max((abs(g) for g in gaps), default=0.0),
            "gaps": [round(g) for g in gaps]}


def price_per_step(rows):
    scored = [row for row in rows if row.get("gap_ours_minus_theirs") is not None
              and row.get("agreement_overall") is not None]
    ratios = [abs(row["gap_ours_minus_theirs"]) / divergent_steps(row)
              for row in scored if divergent_steps(row) > 0]
    if not ratios:
        return {"n": 0, "coins_per_divergent_step_median": None,
                "coins_per_divergent_step_mean": None,
                "games_with_no_divergent_step_are_excluded": len(scored)}
    quartile = statistics.quantiles(ratios, n=4, method="inclusive") if len(ratios) >= 4 else None
    return {"n": len(ratios),
            "coins_per_divergent_step_median": round(statistics.median(ratios), 3),
            "coins_per_divergent_step_mean": round(statistics.fmean(ratios), 3),
            "coins_per_divergent_step_first_quartile": round(quartile[0], 3) if quartile else None,
            "coins_per_divergent_step_third_quartile": round(quartile[2], 3) if quartile else None,
            "games_with_no_divergent_step_are_excluded": len(scored) - len(ratios)}


def dedupe_by_episode(rows):
    """The batches overlap: the v9-3-only file is a subset of the all-packages file."""
    unique = {}
    for row in rows:
        unique.setdefault(str(row.get("episode_number") or row.get("file")), row)
    return list(unique.values())


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("artifacts", nargs="+", type=pathlib.Path,
                        help="one or more divergence.json files from tools/action_stream_divergence.py")
    parser.add_argument("--out", default=None)
    args = parser.parse_args()

    rows = dedupe_by_episode([row for path in args.artifacts
                              for row in json.loads(path.read_text(encoding="utf-8"))["rows"]
                              if row.get("gap_ours_minus_theirs") is not None])
    anchor = identical_play_anchor(rows)
    slope = price_per_step(rows)
    document = {"kind": "divergence-price-per-step", "source": " ".join(sys.argv),
                "games": len(rows), "anchor_identical_play": anchor, "slope": slope,
                "caveats": CAVEATS}
    print("games pooled:", len(rows))
    print("identical-play (A/A) games:", anchor["games"], "gaps", anchor["gaps"],
          "widest |gap|", anchor["max_abs_gap"])
    print("coins per divergent step:", json.dumps(slope))
    if args.out:
        out = pathlib.Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(document, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        print("wrote", out)


if __name__ == "__main__":
    main()
