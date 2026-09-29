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
            "split": margin_split(result["ledger"]["seats"][field_index],
                                  result["ledger"]["seats"][tier_index]),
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
        "mean_paired_gap": round(statistics.fmean([r["gap"] for r in results])) if results else None,
        "median_paired_gap": round(statistics.median([r["gap"] for r in results])) if results else None,
        "per_item": aggregate(results),
        "note": "gap terms are per episode and already averaged; units_term uses the FIELD seat's realised price, "
                "price_term uses the FIELD seat's units, so the two plus interaction sum to the item's gap",
    }
    print("\nmean paired gap {} over {} episodes | skipped {}".format(
        "{:+,.0f}".format(out["mean_paired_gap"] or 0), len(results), skipped))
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
