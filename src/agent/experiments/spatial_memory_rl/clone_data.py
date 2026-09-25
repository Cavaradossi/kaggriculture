"""G1 step 0: can the representation receive the labels the top of the field actually emits?

The distillation line of 2026-09-21 died on an unmeasured label-availability premise, so before
any cloning run this census reads the pinned third-party episodes and reports, per verb and per
field, what the G0a encoder and legal-action mask can and cannot represent. It measures no
playing strength; it audits the input/output contract.
"""
from __future__ import annotations

import collections, glob, hashlib, json, os, sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "..")))
from src.agent.experiments.spatial_memory_rl.encoder import (BOARD, MOVES, TILE_VERBS,  # noqa: E402
                                                             legal_tile_mask)

STORE = r"D:/project/kaggriculture/.research/competition-observer/objects"
OURS = "OnlyFarms"
UNIT_VERBS = set(TILE_VERBS) | set(MOVES)   # what one farmer/hand slot may be told to do
MARKET_VERBS = ["BUY_SEED", "BUY_ANIMAL", "BUY_PRODUCT", "SELL", "HIRE", "BUY_LAND"]
HELD_OUT_TEAMS = {"DSM"}          # held out entirely: an out-of-team fidelity check
MOD = 4                            # episode_id % MOD == MOD-1 goes to the held-out clone split


AUDIT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "results",
                                     "spatial_memory_rl_20260925",
                                     "G0b_replay_action_recoverability.json"))


def third_party_episodes(limit=None):
    """The episode set is defined by the G0b store audit, not by re-parsing 31 MB files."""
    with open(AUDIT, encoding="utf-8") as fh:
        audit = json.load(fh)
    want = [r["episode"] for r in audit["rows"]
            if r.get("both_third_party") and r.get("action_agreement", 1.0) < 0.9]
    by_id = {}
    for p in glob.glob(os.path.join(STORE, "*", "episode-*-replay.json")):
        ep = os.path.basename(p).split("-")[1]
        if ep.isdigit() and ep in set(want):
            by_id[int(ep)] = p
    out = sorted((ep, by_id[ep]) for ep in map(int, want) if ep in by_id)
    return out[:limit] if limit else out


def is_third_party(teams):
    return len(teams) == 2 and OURS not in teams


def split_of(episode_id, teams):
    if episode_id % MOD == MOD - 1 or HELD_OUT_TEAMS & set(teams):
        return "held_out"
    return "train"


def unit_verbs(action, key):
    val = action.get(key)
    if key == "farmer":
        return [val] if isinstance(val, list) and val and isinstance(val[0], str) else []
    if not isinstance(val, list):
        return []
    return [v for v in val if isinstance(v, list) and v and isinstance(v[0], str)]


def census(paths, progress=None):
    acc = {
        "episodes": 0, "episodes_skipped": 0, "pairs": 0, "missing_action_steps": 0,
        "split_pairs": collections.Counter(),
        "hands_len_dist": collections.Counter(),
        "action_hands_vs_obs_hands": collections.Counter(),
        "farmer_verb": collections.Counter(), "hand_verb": collections.Counter(),
        "market_slots_per_step": collections.Counter(), "market_verb": collections.Counter(),
        "market_item": collections.Counter(), "market_qty": collections.Counter(),
        "verb_outside_vocab": collections.Counter(),
        "mask_illegal_by_verb": collections.Counter(),
        "mask_checked_verbs": 0, "mask_illegal_verbs": 0,
        "teams": collections.Counter(),
    }
    legality = {"legal": 0, "illegal": 0}
    for n, (ep, path) in enumerate(paths):
        if progress and n % 10 == 0:
            print(f"  {n}/{len(paths)} ep={ep}", file=sys.stderr, flush=True)
        try:
            with open(path, encoding="utf-8") as fh:
                d = json.load(fh)
        except Exception:                                        # noqa: BLE001
            acc["episodes_skipped"] += 1
            continue
        teams = [str(t) for t in (d.get("info", {}).get("TeamNames") or [])]
        if not is_third_party(teams):
            acc["episodes_skipped"] += 1
            continue
        acc["episodes"] += 1
        acc["teams"]["|".join(teams)] += 1
        split = split_of(ep, teams)
        steps = d.get("steps") or []
        # Pairing convention (same as tools/replay_agent.py): the action taken from the
        # observation on row t is recorded on row t+1. Pairing a row with itself reports the
        # post-effect state and mis-decides almost every once-per-day verb.
        for t in range(len(steps) - 1):
            for seat in (0, 1):
                here, nxt = steps[t], steps[t + 1]
                cell = here[seat] if len(here) > seat else None
                ncell = nxt[seat] if len(nxt) > seat else None
                if not isinstance(cell, dict) or not isinstance(ncell, dict):
                    continue
                obs = cell.get("observation")
                action = ncell.get("action")
                if not isinstance(obs, dict) or "farms" not in obs:
                    continue
                if not isinstance(action, dict):
                    acc["missing_action_steps"] += 1
                    continue
                acc["pairs"] += 1
                acc["split_pairs"][split] += 1
                farm = obs["farms"][obs.get("player", seat)]
                private = obs.get("private") or {}
                acc["hands_len_dist"][len(farm.get("hands") or [])] += 1
                acc["action_hands_vs_obs_hands"][
                    len(unit_verbs(action, "hands")) - len(farm.get("hands") or [])] += 1
                for v in unit_verbs(action, "farmer"):
                    acc["farmer_verb"][v[0]] += 1
                for v in unit_verbs(action, "hands"):
                    acc["hand_verb"][v[0]] += 1
                slots = action.get("market") or []
                acc["market_slots_per_step"][len(slots)] += 1
                for s in slots:
                    if isinstance(s, list) and s and isinstance(s[0], str):
                        acc["market_verb"][s[0]] += 1
                        if len(s) > 1:
                            acc["market_item"][str(s[1])] += 1
                        if len(s) > 2 and isinstance(s[2], (int, float)):
                            acc["market_qty"][int(s[2])] += 1
                # does the mask accept what they actually played?
                positions = [farm.get("farmer")] + list(farm.get("hands") or [])
                played = unit_verbs(action, "farmer") + unit_verbs(action, "hands")
                for i, v in enumerate(played):
                    if i >= len(positions) or not positions[i]:
                        continue
                    x, y = positions[i]
                    if not (0 <= x < BOARD and 0 <= y < BOARD):
                        continue
                    if v[0] not in UNIT_VERBS:
                        acc["verb_outside_vocab"][v[0]] += 1
                        continue
                    acc["mask_checked_verbs"] += 1
                    foot = farm["tiles"][y][x]
                    m = legal_tile_mask(farm, private, foot, x, y, private.get("seeds") or {})
                    if not m.get(v[0], False):
                        acc["mask_illegal_verbs"] += 1
                        legality["illegal"] += 1
                        acc["mask_illegal_by_verb"][v[0]] += 1
                    else:
                        legality["legal"] += 1
    acc["mask_legality"] = legality
    return acc


def render(acc):
    def top(c, n=14):
        return {k: v for k, v in sorted(c.items(), key=lambda kv: -kv[1])[:n]}
    checked = acc["mask_checked_verbs"] + sum(acc["verb_outside_vocab"].values())
    return {
        "episodes_used": acc["episodes"], "episodes_skipped": acc["episodes_skipped"],
        "pairs": acc["pairs"], "missing_action_steps": acc["missing_action_steps"],
        "split_pairs": dict(acc["split_pairs"]),
        "pairs_per_split_share": {k: round(v / max(1, acc["pairs"]), 4) for k, v in acc["split_pairs"].items()},
        "obs_hands_len_dist": {str(k): v for k, v in sorted(acc["hands_len_dist"].items())},
        "max_obs_hands": max(acc["hands_len_dist"]) if acc["hands_len_dist"] else None,
        "action_hands_minus_obs_hands_dist": {str(k): v for k, v in sorted(acc["action_hands_vs_obs_hands"].items())},
        "farmer_verb_counts": top(acc["farmer_verb"], 20),
        "hand_verb_counts": top(acc["hand_verb"], 20),
        "market_slots_dist": {str(k): v for k, v in sorted(acc["market_slots_per_step"].items())},
        "market_verb_counts": top(acc["market_verb"], 10),
        "market_item_counts": top(acc["market_item"], 14),
        "market_qty_mode_counts": top(acc["market_qty"], 10),
        "label_reachability": {
            "unit_verbs_total": checked,
            "inside_unit_verb_vocab": acc["mask_checked_verbs"],
            "outside_vocab_by_verb": top(acc["verb_outside_vocab"], 20),
            "share_outside_vocab": round(sum(acc["verb_outside_vocab"].values()) / max(1, checked), 4),
            "illegal_under_mask_of_those_in_vocab": acc["mask_illegal_verbs"],
            "share_illegal_under_mask": round(acc["mask_illegal_verbs"] / max(1, acc["mask_checked_verbs"]), 4),
            "illegal_by_verb": top(acc["mask_illegal_by_verb"], 20),
        },
        "team_pairs_seen": top(acc["teams"], 20),
    }


def main():
    from datetime import datetime, timezone
    eps = third_party_episodes()
    print(f"candidate episode files: {len(eps)}", file=sys.stderr, flush=True)
    acc = census(eps, progress=True)
    out = {
        "captured_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "kind": "g1_label_reachability_census",
        "source": "python src/agent/experiments/spatial_memory_rl/clone_data.py",
        "card_id": "CARD-SPATIAL-MEMORY-RL-20260925",
        "store": STORE,
        "files_seen": len(eps),
        **render(acc),
    }
    print(json.dumps(out, indent=1, ensure_ascii=False))
    dest = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "results",
                                        "spatial_memory_rl_20260925", "G1_label_census.json"))
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    with open(dest, "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1, ensure_ascii=False)
    print("wrote", dest, file=sys.stderr)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
