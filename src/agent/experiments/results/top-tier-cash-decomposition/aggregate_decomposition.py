"""RESEARCH 4.44 step 3: aggregate the per-episode decomposition checkpoints into a table with error bars.

Why a second pass instead of trusting the driver's own table: the driver averages item terms across episodes and
prints the means, which invites reading a 63-episode mean as a fact. This pass adds what the gate needs — n per
item, the spread across episodes and the standard error — and separates the two pair types, because "a top-10 team
against a top-10 team" and "a top-10 team against the field" are different comparisons.

Scope that must travel with any number here: `margin_split` is built on `ledger.seats[i].sold`, so these terms
decompose **sales revenue only**. The rest of a seat's cash gap (seed and animal purchases, wages, land, feeding)
lives in `bought`/`flows` and is not in this table. A per-item revenue sum is therefore not expected to equal the
episode cash gap.
"""

import argparse
import json
import math
import statistics
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
try:
    # Opponent names in this competition include emoji and Cyrillic; a GBK console killed a batch job
    # over exactly that once, after it had already written a row of the log.
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except (AttributeError, ValueError):
    pass


def summarise(values):
    n = len(values)
    if n == 0:
        return {"n": 0}
    mean = statistics.fmean(values)
    sd = statistics.stdev(values) if n > 1 else 0.0
    se = sd / math.sqrt(n) if n > 1 else 0.0
    return {"n": n, "mean": round(mean, 1), "median": round(statistics.median(values), 1),
            "sd": round(sd, 1), "se": round(se, 1),
            "mean_over_se": round(mean / se, 2) if se else None}


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--tier", default="top10", choices=("top10", "ours"))
    ap.add_argument("--min-episodes", type=int, default=10)
    ap.add_argument("--only-pair-type", default="all",
                    choices=("all", "tier_vs_field", "tier_vs_tier"),
                    help="a top-10 seat against a non-top-10 field is the class that resembles our own games; "
                         "mixing it with top-vs-top episodes answers a different question")
    args = ap.parse_args()

    worktree_root = HERE.parents[4]
    checkpoint = worktree_root / ".scratch" / ("checkpoint_%s.json" % args.tier)
    if not checkpoint.is_file():
        print("no checkpoint at %s - run item_gap_decomposition.py --which %s first"
              % (checkpoint, args.tier))
        return 1
    rows = json.loads(checkpoint.read_text(encoding="utf-8")).get("episodes", [])
    if args.only_pair_type != "all":
        rows = [r for r in rows if r.get("pair_type") == args.only_pair_type]
    gaps = [row["gap"] for row in rows]
    per_item = {}
    for row in rows:
        for cell in row["split"]:
            bucket = per_item.setdefault(cell["item"], {"gap": [], "units": [], "price": [],
                                                       "interaction": [], "tier_units": [],
                                                       "field_units": [], "tier_price": [],
                                                       "field_price": []})
            bucket["gap"].append(cell["gap"])
            bucket["units"].append(cell["units_term"])
            bucket["price"].append(cell["price_term"])
            bucket["interaction"].append(cell["interaction"])
            bucket["tier_units"].append(cell["their_units"])
            bucket["field_units"].append(cell["our_units"])
            if cell["their_coins_per_unit"]:
                bucket["tier_price"].append(cell["their_coins_per_unit"])
            if cell["our_coins_per_unit"]:
                bucket["field_price"].append(cell["our_coins_per_unit"])

    out = {
        "kind": "research-4.44-decomposition-aggregate",
        "captured_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source": "python src/agent/experiments/results/top-tier-cash-decomposition/aggregate_decomposition.py"
                  " --tier %s" % args.tier,
        "tier": args.tier,
        "episodes": len(rows),
        "pair_types": {k: sum(1 for r in rows if r["pair_type"] == k)
                       for k in ("tier_vs_field", "tier_vs_tier")},
        "quantity_definitions": {
            "episode_cash_gap": "recorded end cash of the tier seat minus the field seat (total money, the thing "
                                "the game is decided on; not revenue)",
            "item_gap": "sold-revenue only, from ledger.seats[i].sold, split by margin_split into "
                        "units_term / price_term / interaction",
            "why_they_do_not_add_up": "the cash gap also contains seed and animal purchases, wages, land and "
                                      "feeding, which are not in the item table",
        },
        "sales_revenue_only_for_items": True,
        "episode_cash_gap": summarise(gaps),
        "episode_cash_gap_by_pair_type": {
            k: summarise([r["gap"] for r in rows if r["pair_type"] == k])
            for k in ("tier_vs_field", "tier_vs_tier")},
        "items": {},
    }
    for item, bucket in sorted(per_item.items()):
        table = {term: summarise(values) for term, values in bucket.items()}
        out["items"][item] = table
    ranked = sorted(out["items"].items(),
                    key=lambda kv: -abs((kv[1]["gap"].get("mean_over_se") or 0)))

    # The cluster here is the TEAM, not the episode: 145 episodes of this class come from eight teams
    # (35/35/29/21/14/8/2/1 as measured at 00:48Z), and episodes sharing a tier team share its policy and
    # often its opponent, so an episode-level SE overstates the evidence by roughly the square root of
    # episodes-per-team. Team means are printed and the spread across them is the honest error bar.
    teams = {}
    for row in rows:
        teams.setdefault(row["tier_team"], []).append(row)
    out["by_tier_team"] = {}
    for team, group in sorted(teams.items(), key=lambda kv: -len(kv[1])):
        item_means = {}
        for cell_item in ("EGG", "WHEAT", "CARROT", "TOMATO", "STRAWBERRY", "MILK", "WOOL", "MELON", "FERTILIZER"):
            values = [c["gap"] for r in group for c in r["split"] if c["item"] == cell_item]
            if values:
                item_means[cell_item] = round(statistics.fmean(values), 1)
        out["by_tier_team"][team] = {
            "tier_rank": group[0].get("tier_rank"),
            "episodes": len(group),
            "cash_gap_mean": round(statistics.fmean([r["gap"] for r in group]), 1),
            "wins_against_field": sum(1 for r in group if r["gap"] > 0),
            "win_fraction": round(sum(1 for r in group if r["gap"] > 0) / len(group), 3),
            "median_abs_gap": round(statistics.median([abs(r["gap"]) for r in group]), 1),
            "item_gap_means": item_means,
        }
    margins = [abs(r["gap"]) for r in rows]
    out["how_close_are_the_games"] = {
        "episodes": len(rows),
        "median_abs_cash_gap": round(statistics.median(margins), 1) if margins else None,
        "share_decided_by_under_500": round(sum(1 for m in margins if m < 500) / len(margins), 3) if margins else None,
        "share_decided_by_under_1000": round(sum(1 for m in margins if m < 1000) / len(margins), 3) if margins else None,
        "share_decided_by_under_2000": round(sum(1 for m in margins if m < 2000) / len(margins), 3) if margins else None,
        "note": "rating moves on win/loss/tie only, so the share of games decided by a small margin is the "
                "size of the opportunity: a lever only has to be bigger than the margin it wants to flip",
    }
    team_means = [b["cash_gap_mean"] for b in out["by_tier_team"].values()]
    out["across_tier_teams"] = summarise(team_means)
    print("\nacross %d tier teams: episode cash gap mean %s, spread min %s max %s"
          " (episodes are not independent; the team is the cluster)" % (
              len(team_means), out["across_tier_teams"].get("mean"),
              min(team_means) if team_means else None, max(team_means) if team_means else None))
    print("episodes %d (%s) | episode CASH gap mean %s se %s (n %s)" % (
        out["episodes"], out["pair_types"], out["episode_cash_gap"].get("mean"),
        out["episode_cash_gap"].get("se"), out["episode_cash_gap"].get("n")))
    print("\n%-12s %6s %9s %8s %7s | %9s %9s %9s" % (
        "item", "n", "gap/ep", "se", "gap/se", "units", "price", "inter"))
    for item, table in ranked:
        gap = table["gap"]
        if gap["n"] < args.min_episodes:
            continue
        print("%-12s %6d %9.1f %8.1f %7s | %9.1f %9.1f %9.1f" % (
            item, gap["n"], gap["mean"], gap["se"], gap["mean_over_se"],
            table["units"]["mean"], table["price"]["mean"], table["interaction"]["mean"]))
    target = HERE / ("decomposition_aggregate_%s.json" % args.tier)
    target.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("\nwrote", target)
    print("remember: units_term uses the FIELD seat's realised price and price_term the FIELD seat's units, "
          "so units+price+interaction reproduces the item's revenue gap, not the cash gap")
    return 0


if __name__ == "__main__":
    sys.exit(main())
