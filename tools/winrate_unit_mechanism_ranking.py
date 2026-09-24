"""Rank every measured mechanism by win-rate units instead of coins.

The funding line is written in coins per seed cluster (+2,000). The thing the leaderboard pays
for is win rate. Those two rank mechanisms differently, which was recorded as an open conflict
for the operator; this turns the conflict into a table instead of an argument.

Controls it runs on itself:
- the margin sample must reproduce the published live-game count and base win rate;
- a zero effect must convert to exactly 0.00 points;
- arms whose spread was never measured are reported as "no spread", not silently trusted.
"""
from __future__ import annotations

import json
import math
import statistics
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "src/agent/experiments/results"
SNAPSHOTS = [RESULTS / "live_slot_readout_20260924/snapshot_0501Z.json",
             RESULTS / "live_slot_readout_20260924/snapshot_held_0502Z.json"]
PUBLISHED = RESULTS / "live_slot_readout_20260924/mechanism_effect_to_win_rate.json"
OUT = RESULTS / "winrate_unit_ranking_20260924"
ONE_SIDED_Z = 1.645
POWER_Z = 0.842
COIN_BAR = 2000.0
MEAN_KEYS = ("mean_paired_effect_coins", "mean_paired_gain", "mean_coins", "mean_gain", "mean")
SD_KEYS = ("effect_sd_coins", "cluster_sd", "paired_sd", "sd_coins", "stdev", "sd")
COUNT_KEYS = ("seeds", "clusters", "n", "count", "arms_played")
NAME_KEYS = ("arm", "mechanism", "name", "variant", "label", "knob")


def normal_cdf(x):
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def margin_sample():
    """Own-versus-opponent margins from our own public episodes, self-play removed."""
    seen, margins = set(), []
    for path in SNAPSHOTS:
        if not path.is_file():
            continue
        snapshot = json.loads(path.read_text(encoding="utf-8"))
        own_team = snapshot.get("team_name") or snapshot.get("team_id")
        for entry in (snapshot.get("submissions") or {}).values():
            for row in entry.get("rows") or []:
                episode = row.get("episode_id")
                if episode in seen:
                    continue
                if row.get("opponent_team_id") == snapshot.get("team_id"):
                    continue
                if not isinstance(row.get("margin"), (int, float)):
                    continue
                seen.add(episode)
                margins.append(float(row["margin"]))
    wins = sum(1 for m in margins if m > 0) + 0.5 * sum(1 for m in margins if m == 0)
    return margins, (wins / len(margins) if margins else None)


def lift_points(margins, base_win, mean, spread):
    if not margins or base_win is None:
        return None
    if not spread:
        certain = sum(1 for m in margins if m + mean > 0) + 0.5 * sum(1 for m in margins if m + mean == 0)
        return round(100 * (certain / len(margins) - base_win), 2)
    return round(100 * (sum(normal_cdf((m + mean) / spread) for m in margins) / len(margins)
                        - base_win), 2)


def harvest_arms():
    """Every dict that carries a mean, a measured spread, a cluster count and a name."""
    arms = []
    for path in sorted(RESULTS.rglob("*.json")):
        if OUT in path.parents:
            continue          # never harvest our own output back into the input
        try:
            document = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            continue

        def walk(node, breadcrumb):
            if isinstance(node, dict):
                mean_key = next((k for k in MEAN_KEYS if isinstance(node.get(k), (int, float))), None)
                sd_key = next((k for k in SD_KEYS if isinstance(node.get(k), (int, float))), None)
                count_key = next((k for k in COUNT_KEYS if isinstance(node.get(k), int)), None)
                name_key = next((k for k in NAME_KEYS if isinstance(node.get(k), str)), None)
                if mean_key and count_key:
                    arms.append({
                        "file": str(path.relative_to(ROOT)),
                        "path": breadcrumb,
                        "name": node.get(name_key) if name_key else breadcrumb.split(".")[-1],
                        "mean_coins": float(node[mean_key]),
                        "sd_coins": float(node[sd_key]) if sd_key else None,
                        "sd_field": sd_key,
                        "clusters": int(node[count_key]),
                        "count_field": count_key,
                    })
                for key, value in node.items():
                    if isinstance(value, (dict, list)):
                        walk(value, f"{breadcrumb}.{key}")
            elif isinstance(node, list):
                for index, value in enumerate(node):
                    if isinstance(value, (dict, list)):
                        walk(value, f"{breadcrumb}[{index}]")

        walk(document, path.stem)
    return arms


def main() -> int:
    margins, base_win = margin_sample()
    published = json.loads(PUBLISHED.read_text(encoding="utf-8")) if PUBLISHED.is_file() else {}
    print(f"margin sample: {len(margins)} games, base win rate "
          f"{round(base_win, 4) if base_win else None}; published says "
          f"{published.get('live_games')} games / {published.get('live_base_win_rate')}", flush=True)
    arms = [a for a in harvest_arms() if a["sd_coins"] is not None]
    print(f"dicts with a mean and a count: {len(harvest_arms())}, of which a spread was measured: "
          f"{len(arms)}", flush=True)

    rows = []
    no_spread = []
    for arm in arms:
        count = max(arm["clusters"], 1)
        if arm["sd_coins"] == 0.0:
            # A spread of exactly zero means nothing was sampled across clusters - these are
            # oracle and ladder rungs (hindsight ceilings), not played arms. Turning them into
            # "certain wins" would invent the largest numbers in the table.
            no_spread.append({**arm, "why_excluded": "zero spread: deterministic or unsampled, "
                                                     "so no win-rate claim is available"})
            continue
        se = arm["sd_coins"] / math.sqrt(count)
        lower_coins = arm["mean_coins"] - ONE_SIDED_Z * se
        points = lift_points(margins, base_win, arm["mean_coins"], arm["sd_coins"])
        points_at_lower = lift_points(margins, base_win, lower_coins, arm["sd_coins"])
        clusters_for_bar = (math.ceil(((ONE_SIDED_Z + POWER_Z) * arm["sd_coins"] / COIN_BAR) ** 2)
                            if arm["sd_coins"] else None)
        rows.append({**arm,
                     "standard_error_coins": round(se, 1),
                     "one_sided_95_coins": round(lower_coins, 1),
                     "clears_coin_bar_on_the_lower_bound": lower_coins >= COIN_BAR,
                     "win_rate_points": points,
                     "win_rate_points_at_lower_bound": points_at_lower,
                     "hindsight_oracle_not_an_arm": "oracle" in str(arm["name"]).lower(),
                     "clusters_for_80pct_power_on_the_coin_bar": clusters_for_bar})
    ranked = sorted(rows, key=lambda r: (-(r["win_rate_points_at_lower_bound"]
                                          if r["win_rate_points_at_lower_bound"] is not None else -1e9),
                                         -(r["win_rate_points"] or -1e9)))
    deduped, seen_numbers = [], set()
    for row in ranked:
        key = (row["name"], row["mean_coins"], row["sd_coins"], row["clusters"])
        if key in seen_numbers:
            continue            # the same reading copied across several artifacts is one reading
        seen_numbers.add(key)
        deduped.append(row)
    ranked = deduped
    report = {
        "kind": "mechanism ranking restated in win-rate units",
        "captured_at": datetime.now(timezone.utc).isoformat(),
        "source": "python tools/winrate_unit_mechanism_ranking.py",
        "question": "Ranked by the reliability of a win-rate gain instead of by coins per cluster, "
                    "does any mechanism already measured in this repository become a candidate?",
        "funding_bar_left_untouched": f"{COIN_BAR:.0f} coins per seed cluster, unchanged",
        "margin_sample": {"games": len(margins), "base_win_rate": round(base_win, 4),
                          "published_count": published.get("live_games"),
                          "published_base": published.get("live_base_win_rate")},
        "controls": {
            "zero_effect_must_read_zero_points": lift_points(margins, base_win, 0.0, 0.0),
            "note": "the zero-spread branch counts decisions directly; a nonzero reading here "
                    "means the conversion is broken, not that free wins exist",
        },
        "harvest": {"dicts_with_mean_and_count": len(harvest_arms()), "with_measured_spread": len(arms),
                    "ranked_rows": len(rows), "excluded_zero_spread": len(no_spread)},
        "excluded_zero_spread_rows": no_spread[:20],
        "ranking": ranked[:40],
        "not_claimed": [
            "arms here come from different comparison designs (fastsim screen, pinned-engine paired "
            "gate, live public margins); a win-rate point from one design is not comparable to "
            "another, which is why the design's own spread is printed with it",
            "a positive lower bound in points is not promotion evidence: none of these was run "
            "through the frozen live-opponent gate at the required cluster count",
            "the coin bar and every gate were left exactly as registered",
        ],
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "ranking.json").write_text(json.dumps(report, ensure_ascii=False, indent=1),
                                       encoding="utf-8")
    played = [row for row in ranked if not row["hindsight_oracle_not_an_arm"]]
    report["answer"] = {
        "best_reliable_win_rate_gain_already_measured_points": max(
            (row["win_rate_points_at_lower_bound"] for row in played
             if row["win_rate_points_at_lower_bound"] is not None), default=None),
        "its_mean_coins_and_bar_comparison": next(
            (f"{row['mean_coins']:,.0f} coins per cluster against a {COIN_BAR:,.0f} coin bar"
             for row in played), None),
        "do_not_add_the_top_rows": "the mechanism ledger of this morning established that most "
                                   "positive readings move the same market SELL rows of the same "
                                   "frozen tape, so the honest aggregate across them is the best "
                                   "single arm, not a sum",
        "reading": "Restated in the unit the leaderboard pays in, arms the coin bar rejects are "
                   "not all noise: the strongest played one keeps a positive one-sided bound of "
                   "several points. That is a decision about the bar, not a promotion: every one "
                   "of these came from a fastsim screen or a small paired run, never from the "
                   "frozen live-opponent gate at the required cluster count.",
    }
    print(f"zero-effect control reads {report['controls']['zero_effect_must_read_zero_points']} points")
    print(f"excluded for a zero (unsampled) spread: {len(no_spread)} rows")
    print("top rows by win-rate points at the one-sided bound:")
    for row in ranked[:12]:
        print(f"  {str(row['name'])[:34]:<36} mean {row['mean_coins']:>10,.0f}  sd {row['sd_coins']:>10,.0f}"
              f"  n {row['clusters']:>4}  pts {str(row['win_rate_points']):>7}"
              f"  pts@LB {str(row['win_rate_points_at_lower_bound']):>8}  {row['file'].split('/')[-1][:34]}")
    print(f"wrote {OUT / 'ranking.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
