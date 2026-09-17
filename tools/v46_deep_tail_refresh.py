from __future__ import annotations

import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.operator_identity import team_name_aliases
from tools.replay_io import iter_commands, load_episode, team_seat

PRIOR_LOSSES = [
    109879815,
    109881854,
    109885085,
    109886164,
    109887244,
    109888341,
    109889419,
    109890106,
    109899127,
    109906664,
    109907740,
    109915262,
    109915729,
    109918367,
    109920675,
]
FRESH_LOSSES = [109928242, 109930087, 109935956]
ALL_DECISION_LOSSES = PRIOR_LOSSES + FRESH_LOSSES
PRODUCTS = ("WHEAT", "CARROT", "TOMATO", "STRAWBERRY", "MELON", "EGG", "MILK", "WOOL", "FERTILIZER")


def _default_raw_root() -> Path:
    local = ROOT / "replay" / "submissions" / "56289850" / "episodes"
    if local.exists():
        return local
    return ROOT.parent / "Kaggriculture" / "replay" / "submissions" / "56289850" / "episodes"


def _deltas(left: dict, right: dict) -> dict:
    keys = set(left) | set(right)
    return {k: left.get(k, 0) - right.get(k, 0) for k in sorted(keys) if left.get(k, 0) != right.get(k, 0)}


def _action_totals(replay: dict, seat: int, start: int = 0) -> dict:
    market_qty = defaultdict(Counter)
    market_cash = defaultdict(Counter)
    ops = Counter()
    for step, row in enumerate(replay["steps"]):
        if step < start:
            continue
        action = row[seat].get("action") or {}
        prices = ((row[seat].get("observation") or {}).get("market") or {}).get("prices") or {}
        for command in iter_commands(action):
            op = command[0]
            ops[op] += 1
            if op in {"BUY_PRODUCT", "SELL"} and len(command) >= 3:
                item = command[1]
                qty = int(command[2])
                market_qty[op][item] += qty
                market_cash[op][item] += qty * float(prices.get(item, 0))
    return {
        "ops": dict(ops),
        "market_qty": {k: dict(v) for k, v in market_qty.items()},
        "market_cash": {k: dict(v) for k, v in market_cash.items()},
    }


def _money(row: dict, seat: int):
    obs = row[seat].get("observation") or {}
    farms = obs.get("farms") or []
    if len(farms) <= seat:
        return None
    return farms[seat].get("money")


def _final_private(replay: dict, seat: int) -> dict:
    obs = replay["steps"][-1][seat].get("observation") or {}
    private = obs.get("private") or {}
    inv_total = Counter()
    for inv in private.get("inventories") or []:
        if isinstance(inv, dict):
            for item, qty in inv.items():
                inv_total[item] += qty
    shed = private.get("shed") or {}
    return {
        "shed": {k: shed.get(k, 0) for k in PRODUCTS if shed.get(k, 0)},
        "inventory": {k: inv_total[k] for k in PRODUCTS if inv_total[k]},
        "final_market": replay["steps"][-1][seat].get("action", {}).get("market", []),
    }


def _episode_summary(replay: dict, cohort: str) -> dict:
    our = team_seat(replay, team_name_aliases())
    opp = 1 - our
    rewards = replay["rewards"]
    our_all = _action_totals(replay, our)
    opp_all = _action_totals(replay, opp)
    our_late = _action_totals(replay, our, 648)
    opp_late = _action_totals(replay, opp, 648)
    our_final = _final_private(replay, our)
    opp_final = _final_private(replay, opp)
    checkpoints = []
    for step in [0, 144, 288, 432, 576, 648, 672, 696, 712, 718, 719]:
        idx = min(step, len(replay["steps"]) - 1)
        om = _money(replay["steps"][idx], our)
        pm = _money(replay["steps"][idx], opp)
        checkpoints.append({"step": idx, "delta": None if om is None or pm is None else om - pm})
    return {
        "episode_id": int(replay["info"]["EpisodeId"]),
        "cohort": cohort,
        "teams": replay["info"].get("TeamNames"),
        "our_seat": our,
        "our_reward": rewards[our],
        "opponent_reward": rewards[opp],
        "margin": rewards[our] - rewards[opp],
        "money_delta_trace": checkpoints,
        "all_game": {
            "sell_qty_delta": _deltas(our_all["market_qty"].get("SELL", {}), opp_all["market_qty"].get("SELL", {})),
            "sell_cash_delta": _deltas(our_all["market_cash"].get("SELL", {}), opp_all["market_cash"].get("SELL", {})),
            "buy_qty_delta": _deltas(our_all["market_qty"].get("BUY_PRODUCT", {}), opp_all["market_qty"].get("BUY_PRODUCT", {})),
            "buy_cash_delta": _deltas(our_all["market_cash"].get("BUY_PRODUCT", {}), opp_all["market_cash"].get("BUY_PRODUCT", {})),
        },
        "late_from_648": {
            "sell_cash_delta": _deltas(our_late["market_cash"].get("SELL", {}), opp_late["market_cash"].get("SELL", {})),
            "buy_cash_delta": _deltas(our_late["market_cash"].get("BUY_PRODUCT", {}), opp_late["market_cash"].get("BUY_PRODUCT", {})),
        },
        "pre_final": {
            "shed_delta": _deltas(our_final["shed"], opp_final["shed"]),
            "inventory_delta": _deltas(our_final["inventory"], opp_final["inventory"]),
            "final_market_equal": our_final["final_market"] == opp_final["final_market"],
            "our_final_market": our_final["final_market"],
            "opponent_final_market": opp_final["final_market"],
        },
    }


def _families(episodes: list[dict], cohort: str) -> list[dict]:
    selected = [e for e in episodes if e["cohort"] == cohort]
    out = []
    fields = [
        ("sell_qty_delta", "all_game_sell_qty"),
        ("sell_cash_delta", "all_game_sell_cash_visible"),
        ("buy_qty_delta", "all_game_buy_qty"),
        ("buy_cash_delta", "all_game_buy_cash_visible"),
    ]
    for field, label in fields:
        signs = defaultdict(list)
        for episode in selected:
            for item, delta in episode["all_game"][field].items():
                if delta:
                    signs[(label, item, 1 if delta > 0 else -1)].append({
                        "episode_id": episode["episode_id"],
                        "delta": delta,
                        "margin": episode["margin"],
                    })
        for (label, item, sign), rows in signs.items():
            if len(rows) >= 2:
                out.append({
                    "cohort": cohort,
                    "family": label,
                    "product": item,
                    "direction": "ours_more" if sign > 0 else "ours_less",
                    "recurrence": len(rows),
                    "episodes": rows,
                })
    return sorted(out, key=lambda r: (-r["recurrence"], r["family"], r["product"], r["direction"]))


def _catalog_loss_ids(catalog: dict) -> list[int]:
    ids = []
    for episode in catalog["episodes"]:
        if episode.get("self_play") or episode.get("our_seat") is None:
            continue
        seat = episode["our_seat"]
        if episode["rewards"][seat] < episode["rewards"][1 - seat]:
            ids.append(int(episode["episode_id"]))
    return sorted(ids)


def _catalog_raw_paths(catalog: dict, raw_root: Path) -> dict[int, Path]:
    paths = {}
    for episode in catalog["episodes"]:
        episode_id = int(episode["episode_id"])
        raw_path = episode.get("raw_path")
        if not raw_path:
            continue
        paths[episode_id] = raw_root / raw_path
    return paths


def _fresh_gate(families: list[dict], episodes: list[dict]) -> list[dict]:
    margins = {e["episode_id"]: abs(e["margin"]) for e in episodes if e["cohort"] == "fresh"}
    passed = []
    for family in families:
        ids = {row["episode_id"] for row in family["episodes"]}
        if len(ids & set(FRESH_LOSSES)) < 2:
            continue
        scale_ok = any(abs(float(row["delta"])) >= margins[row["episode_id"]] for row in family["episodes"])
        if scale_ok:
            passed.append({**family, "scale_check": "at_least_one_visible_delta_covers_margin"})
    return passed


def run(catalog_path: Path, raw_root: Path, output: Path) -> dict:
    catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
    loss_ids = _catalog_loss_ids(catalog)
    missing_fresh = sorted(set(FRESH_LOSSES) - set(loss_ids))
    missing_prior = sorted(set(PRIOR_LOSSES) - set(loss_ids))
    if missing_fresh or missing_prior:
        raise SystemExit(f"loss episode set mismatch: missing_fresh={missing_fresh} missing_prior={missing_prior}")
    non_decision_extra_losses = sorted(set(loss_ids) - set(ALL_DECISION_LOSSES))
    raw_paths = _catalog_raw_paths(catalog, raw_root)
    episodes = []
    for episode_id in ALL_DECISION_LOSSES:
        cohort = "prior_seen" if episode_id in PRIOR_LOSSES else "fresh"
        path = raw_paths.get(episode_id)
        if path is None or not path.exists():
            raise SystemExit(f"missing raw episode {episode_id}: {path}")
        episodes.append(_episode_summary(load_episode(str(path)), cohort))
    fresh_families = _families(episodes, "fresh")
    result = {
        "card_id": "CARD-V46-DEEP-TAIL-REFRESH",
        "source_catalog": str(catalog_path),
        "raw_root": str(raw_root),
        "previously_seen_loss_episodes": PRIOR_LOSSES,
        "fresh_loss_episodes": FRESH_LOSSES,
        "non_decision_extra_loss_episodes": non_decision_extra_losses,
        "episodes": episodes,
        "families_fresh_only": fresh_families,
        "families_prior_seen": _families(episodes, "prior_seen"),
        "families_combined": _families([{**e, "cohort": "combined"} for e in episodes], "combined"),
        "fresh_gate_passed_families": _fresh_gate(fresh_families, episodes),
    }
    output.mkdir(parents=True, exist_ok=True)
    (output / "summary.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--catalog", type=Path, default=ROOT / "replay_catalog" / "submissions" / "56289850.json")
    parser.add_argument("--raw-root", type=Path, default=_default_raw_root())
    parser.add_argument("--output", type=Path, default=ROOT / "src" / "agent" / "experiments" / "results" / "v46_deep_tail_refresh")
    args = parser.parse_args()
    result = run(args.catalog, args.raw_root, args.output)
    print(json.dumps({
        "episodes": len(result["episodes"]),
        "families_fresh_only": len(result["families_fresh_only"]),
        "fresh_gate_passed_families": len(result["fresh_gate_passed_families"]),
        "families_combined": len(result["families_combined"]),
        "non_decision_extra_loss_episodes": result["non_decision_extra_loss_episodes"],
        "summary": str(args.output / "summary.json"),
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
