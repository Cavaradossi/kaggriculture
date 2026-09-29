"""RESEARCH 4.44 step 1: which held episodes contain a current top-10 team, and where do their seats' coins actually sit.

The card asks where the per-season gap between rank 1-10 and us lives, and the only way to answer it is a per-unit
ledger over recorded episodes featuring those teams. The observer index already stores participants and terminal
rewards per episode, so this script joins them to a dated leaderboard snapshot and writes the episode lists the
batch ledger driver consumes. No replay file is opened here.

Three things this deliberately does NOT do:
- it never reports `max(rewards)` as a tier's cash, because that credits whichever seat won the episode;
- it does not treat a leaderboard rank as a package's strength (the operator's 2026-09-28T23:56Z note: the rank-34
  publisher got that place through teaming), which is why the same-episode pairing is printed separately;
- it does not pretend the snapshot is current: the rank tiers come from one `captured_at` and the pool turns over.
"""

import json
import statistics
import sys
from datetime import datetime, timezone
from pathlib import Path

CODE_ROOT = Path(__file__).resolve().parents[5]
SNAPSHOT = CODE_ROOT / "replay_catalog/references/leaderboard-2026-09-28T1825Z.json"
OBSERVER_STATE = Path("D:/project/kaggriculture/.research/competition-observer/state.json")
OUR_TEAM = "OnlyFarms"
TIERS = (("rank_1_10", 1, 10), ("rank_11_50", 11, 50), ("rank_51_100", 51, 100))


def load_episodes(rank_of):
    state = json.loads(OBSERVER_STATE.read_text(encoding="utf-8"))
    episodes = []
    missing = 0
    for item in state["items"].values():
        if item.get("kind") != "replay" or not item.get("files"):
            continue
        summary = item.get("summary") or {}
        teams, rewards = summary.get("teams") or [], summary.get("rewards") or []
        if not teams:
            continue
        path = OBSERVER_STATE.parent / item["files"][0]["path"]
        if not path.is_file():
            # Measured 2026-09-29: the index lists 1,024 replay objects and only 247 are on disk, because the
            # retention cleanup deletes files without retiring the index entry. Counting the index instead of
            # the disk would claim a corpus four times larger than the one this card can actually read.
            missing += 1
            continue
        ranks = [rank_of.get(t) for t in teams if rank_of.get(t) is not None]
        episodes.append({
            "episode_id": item.get("episode_id"),
            "path": str(path),
            "bytes": item["files"][0].get("bytes") or 0,
            "teams": teams,
            "rewards": rewards,
            "steps": summary.get("steps"),
            "module_version": summary.get("module_version"),
            "captured_at": item.get("captured_at"),
            "_rank": rank_of,
            "best_current_rank": min(ranks) if ranks else None,
            "features_us": OUR_TEAM in teams,
        })
    return episodes, missing


def tier_seats(episode, lo, hi):
    """(tier seat reward, the other seat's reward) for the seat whose team sits inside the tier."""
    rewards = episode["rewards"]
    for index, team in enumerate(episode["teams"]):
        rank = episode["_rank"].get(team)
        if rank is not None and lo <= rank <= hi and index < len(rewards):
            other = 1 - index
            return rewards[index], (rewards[other] if other < len(rewards) else None)
    return None, None


def our_seats(episode):
    rewards = episode["rewards"]
    if OUR_TEAM not in episode["teams"] or len(episode["teams"]) != len(rewards):
        return None
    index = episode["teams"].index(OUR_TEAM)
    other = 1 - index
    if other >= len(rewards):
        return None
    return rewards[index], rewards[other]


def is_tie(episode):
    """Both seats ending on exactly the same coin total.

    Probed on one such episode: its two recorded action rows are identical in all 719 steps, so this is a
    twin pairing (the same behaviour on both seats, as `population` and `v15` were measured to be on 32/32
    games), not a close contest. Keeping those would put a zero-variance observation into a mean twice,
    once per seat, and the tier means are already the object of study.
    """
    rewards = episode["rewards"]
    return len(rewards) == 2 and rewards[0] == rewards[1]


def main():
    snapshot = json.loads(SNAPSHOT.read_text(encoding="utf-8"))
    rank_of = {row["TeamName"]: int(row["Rank"]) for row in snapshot["rows"]}
    episodes, missing = load_episodes(rank_of)
    out = {
        "kind": "research-4.44-episode-selection",
        "captured_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source": "python src/agent/experiments/results/top-tier-cash-decomposition/select_top_tier_episodes.py",
        "rank_tiers_from": {
            "file": str(SNAPSHOT.relative_to(CODE_ROOT)),
            "captured_at": snapshot.get("captured_at"),
            "caveat": "the opponent pool turns over, and a team's rank may reflect teaming rather than one package",
        },
        "episodes_on_disk": len(episodes),
        "episodes_in_index_but_missing_from_disk": missing,
        "tiers": {},
    }
    print("replay objects on disk %d | index lists %d more whose file is gone"
          % (len(episodes), missing))
    for name, lo, hi in TIERS:
        picked = [e for e in episodes if e["best_current_rank"] is not None and lo <= e["best_current_rank"] <= hi]
        ties = [e for e in picked if is_tie(e)]
        picked = [e for e in picked if not is_tie(e)]
        tier, others = [], []
        for episode in picked:
            a, b = tier_seats(episode, lo, hi)
            if a is not None:
                tier.append(a)
            if b is not None:
                others.append(b)
        out["tiers"][name] = {
            "episodes": len(picked),
            "twin_ties_excluded": len(ties),
            "bytes": sum(e["bytes"] for e in picked),
            "tier_seats_read": len(tier),
            "tier_seat_mean": round(statistics.fmean(tier)) if tier else None,
            "tier_seat_median": round(statistics.median(tier)) if tier else None,
            "opponent_seat_mean": round(statistics.fmean(others)) if others else None,
            "within_episode_edge_mean": round(statistics.fmean([a - b for a, b in zip(tier, others)]))
                                        if tier and others else None,
            "episode_ids": [e["episode_id"] for e in picked],
        }
    ours = [e for e in episodes if e["features_us"] and not is_tie(e)]
    our_ties = sum(1 for e in episodes if e["features_us"] and is_tie(e))
    pairs = [p for p in (our_seats(e) for e in ours) if p]
    out["tiers"]["our_episodes"] = {
        "episodes": len(ours),
        "twin_ties_excluded": our_ties,
        "bytes": sum(e["bytes"] for e in ours),
        "seats_read": len(pairs),
        "our_seat_mean": round(statistics.fmean([a for a, _ in pairs])) if pairs else None,
        "our_seat_median": round(statistics.median([a for a, _ in pairs])) if pairs else None,
        "opponent_seat_mean": round(statistics.fmean([b for _, b in pairs])) if pairs else None,
        "within_episode_edge_mean": round(statistics.fmean([a - b for a, b in pairs])) if pairs else None,
        "wins": sum(1 for a, b in pairs if a > b),
        "draws": sum(1 for a, b in pairs if a == b),
        "losses": sum(1 for a, b in pairs if a < b),
        "episode_ids": [e["episode_id"] for e in ours],
    }
    faced = [e for e in ours if e["best_current_rank"] is not None and e["best_current_rank"] <= 10]
    same = [p for p in (our_seats(e) for e in faced) if p]
    out["us_versus_top10_in_the_same_episode"] = {
        "episodes": len(same),
        "our_mean": round(statistics.fmean([a for a, _ in same])) if same else None,
        "their_mean": round(statistics.fmean([b for _, b in same])) if same else None,
        "paired_gap_mean": round(statistics.fmean([a - b for a, b in same])) if same else None,
        "paired_gap_median": round(statistics.median([a - b for a, b in same])) if same else None,
        "ours_won": sum(1 for a, b in same if a > b),
        "note": "same episode, same market; this is the only pairing here that does not assume the field held still",
    }
    for name, block in out["tiers"].items():
        print("%-12s episodes %4d  tier seat mean %8s median %8s  opponent seat mean %8s  W/D/L %s" % (
            name, block["episodes"], block.get("tier_seat_mean") or block.get("our_seat_mean"),
            block.get("tier_seat_median") or block.get("our_seat_median"),
            block.get("opponent_seat_mean") or "",
            ("%s/%s/%s" % (block["wins"], block["draws"], block["losses"])) if "wins" in block else ""))
    pair = out["us_versus_top10_in_the_same_episode"]
    print("\nwe faced a current top-10 team inside these holdings: %d episodes | our mean %s vs their %s"
          "| paired gap mean %s median %s | we won %d" % (
              pair["episodes"], pair["our_mean"], pair["their_mean"],
              pair["paired_gap_mean"], pair["paired_gap_median"], pair["ours_won"]))
    print("rank snapshot captured_at:", snapshot.get("captured_at"))
    target = Path(__file__).with_name("episode_selection.json")
    target.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("wrote", target)


if __name__ == "__main__":
    sys.exit(main())
