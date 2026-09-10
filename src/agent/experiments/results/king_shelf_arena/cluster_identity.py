"""Identity check for shop-tape shelf rows. Offline only. Seed 0 is a probe."""
from __future__ import annotations

import hashlib
import json
import sys
from itertools import combinations
from pathlib import Path

ROOT = Path(__file__).resolve().parents[5]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.opponent_shelf import load_catalog, resolve_path, sha256_file
from tools.winrate_gate import IsolatedFileAgent, run_game

OUT = Path(__file__).resolve().parent
JSONL = OUT / "survey_games.jsonl"
CLUSTER = (
    "oss-shop-router-0909",
    "oss-seven-turn-rescue",
    "oss-tetsutani-market-smart",
    "oss-shop-router-0908",
    "oss-aurax7-reactive-router",
    "oss-ahmed-v27",
)
SIDECARS = ("actions.json", "model.json", "router_parent.py")


def file_digest(path):
    path = Path(path)
    if not path.is_file():
        return None
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_rows():
    rows = []
    for line in JSONL.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line:
            rows.append(json.loads(line))
    return rows


def king_side_compare(rows, ids):
    by_opp = {}
    for row in rows:
        opp = row["opponent_id"]
        if opp not in ids:
            continue
        key = (int(row["seed"]), bool(row["candidate_first"]))
        by_opp.setdefault(opp, {})[key] = (
            float(row["our_reward"]),
            float(row["opp_reward"]),
        )
    report = []
    for a, b in combinations(ids, 2):
        if a not in by_opp or b not in by_opp:
            continue
        keys = sorted(set(by_opp[a]) & set(by_opp[b]))
        king_same = sum(1 for k in keys if by_opp[a][k][0] == by_opp[b][k][0])
        opp_same = sum(1 for k in keys if by_opp[a][k][1] == by_opp[b][k][1])
        both_same = sum(
            1 for k in keys
            if by_opp[a][k] == by_opp[b][k]
        )
        report.append({
            "a": a,
            "b": b,
            "games": len(keys),
            "king_reward_equal": king_same,
            "opp_reward_equal": opp_same,
            "both_rewards_equal": both_same,
        })
    return report


def sidecar_report(catalog):
    by_id = {row["agent_id"]: row for row in catalog["agents"]}
    out = []
    for agent_id in CLUSTER:
        row = by_id[agent_id]
        main = resolve_path(row, ROOT)
        folder = main.parent
        item = {
            "agent_id": agent_id,
            "g0_pass_digest": row.get("g0_pass_digest"),
            "main_sha256": sha256_file(main) if main.is_file() else None,
            "sidecars": {},
        }
        for name in SIDECARS:
            digest = file_digest(folder / name)
            if digest:
                item["sidecars"][name] = digest
        out.append(item)
    return out


def run_h2h(catalog, seeds=(0,)):
    by_id = {row["agent_id"]: row for row in catalog["agents"]}
    paths = {}
    agents = {}
    for agent_id in CLUSTER:
        path = resolve_path(by_id[agent_id], ROOT)
        paths[agent_id] = str(path)
        agents[agent_id] = IsolatedFileAgent(path)
        agents[agent_id].__enter__()
    games = []
    try:
        pairs = list(combinations(CLUSTER, 2))
        total = len(pairs) * len(seeds) * 2
        done = 0
        for left_id, right_id in pairs:
            left = agents[left_id]
            right = agents[right_id]
            for seed in seeds:
                for left_first in (True, False):
                    left.reset()
                    right.reset()
                    our, opp, status = run_game(
                        right, seed, left_first, left,
                    )
                    done += 1
                    print(
                        f"{left_id} vs {right_id} seed={seed} "
                        f"left_first={left_first} {our} {opp} {status} "
                        f"[{done}/{total}]",
                        flush=True,
                    )
                    games.append({
                        "left": left_id,
                        "right": right_id,
                        "seed": seed,
                        "left_first": left_first,
                        "left_reward": our,
                        "right_reward": opp,
                        "status": status,
                        "exact_cash_tie": float(our) == float(opp),
                    })
    finally:
        for agent in agents.values():
            agent.__exit__(None, None, None)
    return games


def summarize_h2h(games):
    summary = []
    pairs = {}
    for row in games:
        key = (row["left"], row["right"])
        pairs.setdefault(key, []).append(row)
    for (left, right), rows in pairs.items():
        wins = draws = losses = 0
        for row in rows:
            if row["status"] != "DONE":
                continue
            if row["left_reward"] > row["right_reward"]:
                wins += 1
            elif row["left_reward"] < row["right_reward"]:
                losses += 1
            else:
                draws += 1
        summary.append({
            "left": left,
            "right": right,
            "wins": wins,
            "draws": draws,
            "losses": losses,
            "all_exact_ties": draws == len(rows) and wins == 0 and losses == 0,
        })
    return summary


def main():
    catalog = load_catalog()
    rows = load_rows()
    document = {
        "note": (
            "Seed 0 H2H is an identity probe, not a Wilson ranking and not "
            "a new seed allocation. PASS fingerprints are 720-step action "
            "hashes, not first-turn only."
        ),
        "king_side_from_arena_jsonl": king_side_compare(rows, CLUSTER),
        "files": sidecar_report(catalog),
        "h2h_seeds": [0],
        "h2h_games": run_h2h(catalog, seeds=(0,)),
    }
    document["h2h_summary"] = summarize_h2h(document["h2h_games"])
    out = OUT / "cluster_identity.json"
    out.write_text(json.dumps(document, indent=2, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    print(json.dumps(document["king_side_from_arena_jsonl"], indent=2))
    print(json.dumps(document["h2h_summary"], indent=2))
    print("wrote", out)


if __name__ == "__main__":
    main()
