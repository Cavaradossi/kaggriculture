"""RESEARCH 4.44 step 2: decompose each seat pair's coin gap into units, price and interaction, per item.

The card's question is where the money between tiers actually sits. The registered brief compared our composition
with a top-tier composition *across episodes*, which the same measurement that found the 1,253-coin own-cash swing
(§4.43) says is confounded by which market an episode ran in. So this driver only ever compares two seats inside
ONE episode: the tier seat minus the field seat. Everything that is not the pair's own shared price path cancels.

It reuses `tools/recorded_episode_ledger.py` (the engine re-runs the recorded actions and the cash must close to
the coin before a number is read) and its `margin_split` formula. `margin_split(a, b)` returns "b minus a", so the
seats are passed as (field, tier) and the printed `gap` means what the tier seat earned above its own opponent.

Resumable: pass --checkpoint and --max-seconds, rerun with the same flags to continue.
"""

import argparse
import json
import math
import statistics
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
CODE_ROOT = HERE.parents[4]
sys.path.insert(0, str(CODE_ROOT))
try:
    # Team names in this corpus carry emoji and Cyrillic; printing one used to kill a batch job on a GBK console.
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except (AttributeError, ValueError):
    pass

from tools.recorded_episode_ledger import margin_split, run_one  # noqa: E402

SELECTION = HERE / "episode_selection.json"
OBSERVER_ROOT = Path("D:/project/kaggriculture/.research/competition-observer")
OUR_TEAM = "OnlyFarms"


def index_by_id():
    state = json.loads((OBSERVER_ROOT / "state.json").read_text(encoding="utf-8"))
    out = {}
    for item in state["items"].values():
        if item.get("kind") != "replay" or not item.get("files"):
            continue
        path = OBSERVER_ROOT / item["files"][0]["path"]
        if path.is_file():
            out[item.get("episode_id")] = path
    return out


def tier_seat_of(result, tier_teams, rank_of):
    """(tier seat, field seat, pair type) for one episode, or None when no seat is in the tier.

    Top-10 teams play each other, so "exactly one seat in the tier" is the wrong rule: it threw away the
    richest matchups in the corpus (measured on the first two probe episodes, both of which were skipped as
    'ambiguous' because both seats were top-10). The tier seat is now the better-ranked one, and the pair is
    labelled so a tier-versus-tier episode can never be read as a tier-versus-field episode.
    """
    names = result["teams"]
    inside = [i for i, name in enumerate(names) if name in tier_teams]
    if not inside:
        return None
    inside.sort(key=lambda i: rank_of.get(names[i], 9999))
    tier_index = inside[0]
    return tier_index, 1 - tier_index, ("tier_vs_tier" if len(inside) > 1 else "tier_vs_field")


def aggregate(rows):
    """Per-item means over episodes, plus how many episodes contributed and the paired total."""
    per_item = {}
    for row in rows:
        for cell in row["split"]:
            bucket = per_item.setdefault(cell["item"], {"episodes": 0, "gap": 0, "units_term": 0,
                                                        "price_term": 0, "interaction": 0,
                                                        "tier_units": 0, "field_units": 0,
                                                        "tier_price": [], "field_price": []})
            bucket["episodes"] += 1
            for key in ("gap", "units_term", "price_term", "interaction"):
                bucket[key] += cell[key]
            bucket["tier_units"] += cell["their_units"]
            bucket["field_units"] += cell["our_units"]
            if cell["their_coins_per_unit"]:
                bucket["tier_price"].append(cell["their_coins_per_unit"])
            if cell["our_coins_per_unit"]:
                bucket["field_price"].append(cell["our_coins_per_unit"])
    episodes = max(1, len(rows))
    table = []
    for item, bucket in per_item.items():
        table.append({
            "item": item,
            "episodes": bucket["episodes"],
            "gap_total": round(bucket["gap"] / episodes),
            "units_term_total": round(bucket["units_term"] / episodes),
            "price_term_total": round(bucket["price_term"] / episodes),
            "interaction_total": round(bucket["interaction"] / episodes),
            "tier_units_per_episode": round(bucket["tier_units"] / episodes, 1),
            "field_units_per_episode": round(bucket["field_units"] / episodes, 1),
            "tier_median_price": round(statistics.median(bucket["tier_price"]), 2) if bucket["tier_price"] else None,
            "field_median_price": round(statistics.median(bucket["field_price"]), 2) if bucket["field_price"] else None,
        })
    return sorted(table, key=lambda r: -abs(r["gap_total"]))


def seat_spend(seat_ledger):
    """Coins this seat actually paid out - seed, product, animal, land, wages - as positive expenditure.

    The engine's closure identity (`docs/MODELING.md` 现金必须闭合: 终局现金 = 开局 + 成交收入 - 采购 - 雇工 - 买地)
    means the outflow can be read here directly instead of inferred as `revenue - cash`, and the three
    numbers then check each other: `closure` reports the residual per episode, and a non-zero one means a
    channel is missing. The money recorder stores each purchase as the change it made to the seat's cash,
    so its rows carry negative coins; the sign is flipped here because every table in this card answers
    "how many coins went out".
    """
    by_verb = {}
    by_key = {}
    for key, value in (seat_ledger.get("bought") or {}).items():
        coins = -int(value.get("coins") or 0)
        units = int(value.get("units") or 0)
        for name, bucket in ((str(key).split(":")[0], by_verb), (str(key), by_key)):
            hit = bucket.setdefault(name, {"coins": 0, "units": 0})
            hit["coins"] += coins
            hit["units"] += units
    return {"total": sum(v["coins"] for v in by_verb.values()), "by_verb": by_verb, "by_key": by_key}


def closure(rows):
    """Does revenue minus outflow reproduce the cash gap, seat pair by seat pair?

    The engine's closure identity says it must. A non-zero residual means a money channel is
    missing from what this driver reads, and then every term below it is wrong in a way the
    ledger itself cannot see - so the residual is reported before any of them is quoted.
    """
    residuals, revenue_gaps, spend_gaps = [], [], []
    by_verb = {}
    for row in rows:
        revenue_gap = row["tier_revenue"] - row["field_revenue"]
        spend_gap = row["tier_spend"]["total"] - row["field_spend"]["total"]
        residuals.append(row["gap"] - (revenue_gap - spend_gap))
        revenue_gaps.append(revenue_gap)
        spend_gaps.append(spend_gap)
        verbs = set(row["tier_spend"]["by_verb"]) | set(row["field_spend"]["by_verb"])
        for verb in verbs:
            hit = by_verb.setdefault(verb, {"tier": 0, "field": 0, "tier_units": 0, "field_units": 0})
            hit["tier"] += int((row["tier_spend"]["by_verb"].get(verb) or {}).get("coins") or 0)
            hit["field"] += int((row["field_spend"]["by_verb"].get(verb) or {}).get("coins") or 0)
            hit["tier_units"] += int((row["tier_spend"]["by_verb"].get(verb) or {}).get("units") or 0)
            hit["field_units"] += int((row["field_spend"]["by_verb"].get(verb) or {}).get("units") or 0)
    n = max(1, len(rows))
    worst = max((abs(r) for r in residuals), default=0.0)
    return {
        "episodes": len(rows),
        "identity": "gap = (tier revenue - field revenue) - (tier outflow - field outflow), outflow positive",
        "residual_mean": round(statistics.fmean(residuals), 1) if residuals else None,
        "residual_max_abs": round(worst, 1),
        # Both sides are read from separately rounded ledger buckets (one per item, one per purchase
        # class), so the identity can only be checked to the size of that rounding.
        "residual_ok_within_rounding": worst < 20.0,
        "mean_revenue_gap": round(statistics.fmean(revenue_gaps), 1) if revenue_gaps else None,
        "revenue_gap_se": (round(statistics.stdev(revenue_gaps) / math.sqrt(len(revenue_gaps)), 1)
                           if len(revenue_gaps) > 1 else None),
        "mean_outflow_gap": round(statistics.fmean(spend_gaps), 1) if spend_gaps else None,
        "outflow_gap_se": (round(statistics.stdev(spend_gaps) / math.sqrt(len(spend_gaps)), 1)
                           if len(spend_gaps) > 1 else None),
        "outflow_by_verb_per_episode": {
            verb: {"tier": round(v["tier"] / n), "field": round(v["field"] / n),
                   "gap": round((v["tier"] - v["field"]) / n),
                   "tier_units": round(v["tier_units"] / n, 1),
                   "field_units": round(v["field_units"] / n, 1)}
            for verb, v in sorted(by_verb.items(), key=lambda kv: -(kv[1]["tier"] + kv[1]["field"]))},
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--which", default="top10", choices=("top10", "ours"))
    ap.add_argument("--max-episodes", type=int, default=80)
    ap.add_argument("--max-seconds", type=float, default=600.0)
    ap.add_argument("--checkpoint", type=Path)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--manifest", type=Path,
                    help="downloaded_episodes.json: decompose those episodes, whose tier seat index is known")
    args = ap.parse_args()

    selection = json.loads(SELECTION.read_text(encoding="utf-8"))
    leaderboard = json.loads((CODE_ROOT / "replay_catalog/references/leaderboard-2026-09-28T1825Z.json")
                             .read_text(encoding="utf-8"))
    rank_of = {row["TeamName"]: int(row["Rank"]) for row in leaderboard["rows"]}
    seat_hint = {}
    if args.manifest:
        downloaded = json.loads(args.manifest.read_text(encoding="utf-8"))
        paths = {int(row["episode_id"]): Path(row["path"]) for row in downloaded["files"]
                 if Path(row["path"]).is_file()}
        seat_hint = {int(row["episode_id"]): int(row["tier_seat"]) for row in downloaded["files"]}
        ids = sorted(paths)
        tier_teams = {row["tier_team"] for row in downloaded["files"]}
        print("manifest %s: %d episodes on disk" % (args.manifest.name, len(ids)))
    elif args.which == "top10":
        ids = selection["tiers"]["rank_1_10"]["episode_ids"]
        tier_teams = {name for name, rank in rank_of.items() if rank <= 10}
    else:
        ids = selection["tiers"]["our_episodes"]["episode_ids"]
        tier_teams = {OUR_TEAM}
    if not args.manifest:
        paths = index_by_id()
    todo = [i for i in ids if i in paths][:args.max_episodes]
    done_path = args.checkpoint
    results = []
    if done_path and done_path.exists():
        results = json.loads(done_path.read_text(encoding="utf-8")).get("episodes", [])
        if any("tier_spend" not in r for r in results):
            # A checkpoint written before the outflow fields exist would mix two row shapes into one
            # mean, and the closure check would then read the old rows as zero outflow.
            raise SystemExit("checkpoint %s has rows without tier_spend: start a new checkpoint file"
                             % done_path)
        finished = {r.get("episode_id") for r in results}
        todo = [i for i in todo if i not in finished]
    start = time.perf_counter()
    skipped = {"not_reproducing": 0, "no_tier_seat_in_episode": 0, "errors": 0}
    for episode_id in todo:
        try:
            replay_dict, result = run_one(paths[episode_id])
        except Exception as exc:
            skipped["errors"] += 1
            print("[%s] ep %s ERROR %s" % (time.strftime("%H:%M:%S"), episode_id, repr(exc)[:120]), flush=True)
            continue
        if not result["proofs"]["reproduces"]:
            skipped["not_reproducing"] += 1
            print("[%s] ep %s DOES NOT REPRODUCE -> dropped" % (time.strftime("%H:%M:%S"), episode_id), flush=True)
            continue
        seats = tier_seat_of(result, tier_teams, rank_of)
        if episode_id in seat_hint and result["teams"][seat_hint[episode_id]] in tier_teams:
            # The manifest recorded which seat holds the tier team when it downloaded the episode,
            # so a name-based guess is not needed and cannot mis-pick a same-named team.
            index = seat_hint[episode_id]
            seats = (index, 1 - index, seats[2] if seats else "tier_vs_field")
        if seats is None:
            skipped["no_tier_seat_in_episode"] += 1
            continue
        tier_index, field_index, pair_type = seats
        # Built here rather than reusing result["margin_split"], which is anchored to whichever seat the
        # ledger tool guessed was "ours" (seat 0 in a third-party episode), not to the tier seat.
        split_rows = margin_split(result["ledger"]["seats"][field_index],
                                  result["ledger"]["seats"][tier_index])
        row = {
            "episode_id": episode_id,
            "pair_type": pair_type,
            "tier_team": result["teams"][tier_index],
            "tier_rank": rank_of.get(result["teams"][tier_index]),
            "field_team": result["teams"][field_index],
            "field_rank": rank_of.get(result["teams"][field_index]),
            "tier_cash": result["proofs"]["recorded_reward"][tier_index],
            "field_cash": result["proofs"]["recorded_reward"][field_index],
            "gap": result["proofs"]["recorded_reward"][tier_index]
                   - result["proofs"]["recorded_reward"][field_index],
            "seed": result.get("seed"),
            "seconds": result.get("seconds"),
            "split": split_rows,
            "tier_spend": seat_spend(result["ledger"]["seats"][tier_index]),
            "field_spend": seat_spend(result["ledger"]["seats"][field_index]),
            "tier_revenue": sum(c["their_coins"] for c in split_rows),
            "field_revenue": sum(c["our_coins"] for c in split_rows),
        }
        results.append(row)
        print("[%s] ep %s gap %+9.0f (%s over %s) %d items elapsed=%.0fs" % (
            time.strftime("%H:%M:%S"), episode_id, row["gap"], row["tier_team"][:18],
            row["field_team"][:18], len(row["split"]), time.perf_counter() - start), flush=True)
        if done_path:
            done_path.parent.mkdir(parents=True, exist_ok=True)
            done_path.write_text(json.dumps({"episodes": results}, ensure_ascii=False), encoding="utf-8")
        if time.perf_counter() - start > args.max_seconds:
            print("budget reached; rerun with the same --checkpoint to continue", flush=True)
            break

    out = {
        "kind": "research-4.44-within-episode-item-decomposition",
        "captured_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source": "python src/agent/experiments/results/top-tier-cash-decomposition/item_gap_decomposition.py --which %s"
                  % args.which,
        "which_tier": args.which,
        "episodes_decomposed": len(results),
        "pair_types": {kind: sum(1 for r in results if r["pair_type"] == kind)
                       for kind in ("tier_vs_field", "tier_vs_tier")},
        "mean_paired_gap_by_pair_type": {
            kind: (round(statistics.fmean([r["gap"] for r in results if r["pair_type"] == kind]))
                   if any(r["pair_type"] == kind for r in results) else None)
            for kind in ("tier_vs_field", "tier_vs_tier")},
        "skipped": skipped,
        "closure": closure(results),
        "mean_paired_gap": round(statistics.fmean([r["gap"] for r in results])) if results else None,
        "median_paired_gap": round(statistics.median([r["gap"] for r in results])) if results else None,
        "per_item": aggregate(results),
        "note": "gap terms are per episode and already averaged; units_term uses the FIELD seat's realised price, "
                "price_term uses the FIELD seat's units, so the two plus interaction sum to the item's gap",
    }
    print("\nmean paired gap {} over {} episodes | skipped {}".format(
        "{:+,.0f}".format(out["mean_paired_gap"] or 0), len(results), skipped))
    rec = out["closure"]
    print("closure over {} episodes: revenue gap {:+,.1f} (se {}) - outflow gap {:+,.1f} (se {})"
          " | residual max {:.1f} ok={}".format(
              rec["episodes"], rec["mean_revenue_gap"] or 0.0, rec["revenue_gap_se"],
              rec["mean_outflow_gap"] or 0.0, rec["outflow_gap_se"],
              rec["residual_max_abs"], rec["residual_ok_within_rounding"]))
    for verb, values in rec["outflow_by_verb_per_episode"].items():
        print("  outflow %-12s tier %7d field %7d gap %+7d | units tier %6.1f field %6.1f" % (
            verb, values["tier"], values["field"], values["gap"],
            values["tier_units"], values["field_units"]))
    print("%-12s %9s %9s %9s %9s %8s %8s" % ("item", "gap/ep", "units", "price", "interact",
                                             "tierU", "fieldU"))
    for row in out["per_item"][:10]:
        print("%-12s %9d %9d %9d %9d %8.1f %8.1f" % (
            row["item"], row["gap_total"], row["units_term_total"], row["price_term_total"],
            row["interaction_total"], row["tier_units_per_episode"], row["field_units_per_episode"]))
    target = args.out or HERE / ("decomposition_%s.json" % args.which)
    target.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("wrote", target)


if __name__ == "__main__":
    main()
