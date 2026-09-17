from __future__ import annotations

import argparse
import json
import os
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.operator_identity import team_name_aliases
from tools.replay_io import find_episode_file, iter_commands, load_episode, team_seat

LOSS_EPISODES = [109879815, 109881854, 109885085, 109886164, 109887244]
PRODUCTS = (
    "WHEAT",
    "CARROT",
    "TOMATO",
    "STRAWBERRY",
    "MELON",
    "EGG",
    "MILK",
    "WOOL",
    "FERTILIZER",
)


def _default_raw_root() -> Path:
    local = ROOT / "replay" / "submissions" / "56289850" / "episodes"
    if local.exists():
        return local
    sibling = ROOT.parent / "Kaggriculture" / "replay" / "submissions" / "56289850" / "episodes"
    return sibling


def _load_catalog(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _catalog_loss_ids(catalog: dict) -> list[int]:
    ids = []
    aliases = set(team_name_aliases())
    for episode in catalog["episodes"]:
        if episode.get("self_play"):
            continue
        seat = episode.get("our_seat")
        if seat is None:
            continue
        rewards = episode["rewards"]
        if rewards[seat] < rewards[1 - seat]:
            ids.append(int(episode["episode_id"]))
    return ids


def _action_totals(replay: dict, seat: int, start: int = 0) -> dict:
    ops = Counter()
    market_qty = defaultdict(Counter)
    market_cash = defaultdict(Counter)
    first_market = {}
    last_market = {}
    for step, row in enumerate(replay["steps"]):
        if step < start:
            continue
        observation = row[seat].get("observation") or {}
        prices = (observation.get("market") or {}).get("prices") or {}
        action = row[seat].get("action") or {}
        for command in iter_commands(action):
            op = command[0]
            ops[op] += 1
            if op in {"BUY_PRODUCT", "SELL"} and len(command) >= 3:
                product = command[1]
                qty = int(command[2])
                market_qty[op][product] += qty
                market_cash[op][product] += qty * float(prices.get(product, 0))
                first_market.setdefault((op, product), step)
                last_market[(op, product)] = step
    return {
        "operations": dict(sorted(ops.items())),
        "market_qty": {op: dict(sorted(q.items())) for op, q in sorted(market_qty.items())},
        "market_cash_at_visible_price": {op: dict(sorted(q.items())) for op, q in sorted(market_cash.items())},
        "first_market_step": {f"{op}:{item}": value for (op, item), value in sorted(first_market.items())},
        "last_market_step": {f"{op}:{item}": value for (op, item), value in sorted(last_market.items())},
    }


def _farm_money(row: dict, seat: int) -> float | None:
    obs = row[seat].get("observation") or {}
    farms = obs.get("farms") or []
    if len(farms) <= seat:
        return None
    return farms[seat].get("money")


def _money_deltas(replay: dict, our: int, opp: int) -> dict:
    checkpoints = [0, 144, 288, 432, 576, 648, 672, 696, 712, 718, 719]
    rows = []
    last_index = len(replay["steps"]) - 1
    for step in checkpoints:
        idx = min(step, last_index)
        our_money = _farm_money(replay["steps"][idx], our)
        opp_money = _farm_money(replay["steps"][idx], opp)
        rows.append({"step": idx, "our_money": our_money, "opponent_money": opp_money, "delta": None if our_money is None or opp_money is None else our_money - opp_money})
    return {"checkpoints": rows}


def _final_private(replay: dict, seat: int) -> dict:
    obs = replay["steps"][-1][seat].get("observation") or {}
    private = obs.get("private") or {}
    inventories = private.get("inventories") or []
    inv_total = Counter()
    for inv in inventories:
        if isinstance(inv, dict):
            for item, qty in inv.items():
                if qty:
                    inv_total[item] += qty
    shed = private.get("shed") or {}
    return {
        "pre_final_shed": {k: shed.get(k, 0) for k in PRODUCTS if shed.get(k, 0)},
        "pre_final_inventory_total": {k: inv_total[k] for k in PRODUCTS if inv_total[k]},
        "final_action_market": replay["steps"][-1][seat].get("action", {}).get("market", []),
    }


def _deltas(left: dict, right: dict) -> dict:
    keys = set(left) | set(right)
    return {k: left.get(k, 0) - right.get(k, 0) for k in sorted(keys) if left.get(k, 0) != right.get(k, 0)}


def _episode_summary(replay: dict) -> dict:
    our = team_seat(replay, team_name_aliases())
    opp = 1 - our
    rewards = replay["rewards"]
    our_all = _action_totals(replay, our, 0)
    opp_all = _action_totals(replay, opp, 0)
    our_late = _action_totals(replay, our, 648)
    opp_late = _action_totals(replay, opp, 648)
    our_final = _final_private(replay, our)
    opp_final = _final_private(replay, opp)
    return {
        "episode_id": int(replay["info"]["EpisodeId"]),
        "seed": replay["info"].get("seed"),
        "teams": replay["info"].get("TeamNames"),
        "our_seat": our,
        "opponent_seat": opp,
        "our_reward": rewards[our],
        "opponent_reward": rewards[opp],
        "margin": rewards[our] - rewards[opp],
        "money_trace": _money_deltas(replay, our, opp),
        "all_game": {
            "operation_delta_ours_minus_opp": _deltas(our_all["operations"], opp_all["operations"]),
            "sell_qty_delta_ours_minus_opp": _deltas(our_all["market_qty"].get("SELL", {}), opp_all["market_qty"].get("SELL", {})),
            "sell_cash_delta_ours_minus_opp_at_visible_price": _deltas(our_all["market_cash_at_visible_price"].get("SELL", {}), opp_all["market_cash_at_visible_price"].get("SELL", {})),
            "buy_product_qty_delta_ours_minus_opp": _deltas(our_all["market_qty"].get("BUY_PRODUCT", {}), opp_all["market_qty"].get("BUY_PRODUCT", {})),
            "buy_product_cash_delta_ours_minus_opp_at_visible_price": _deltas(our_all["market_cash_at_visible_price"].get("BUY_PRODUCT", {}), opp_all["market_cash_at_visible_price"].get("BUY_PRODUCT", {})),
            "our_market_first": our_all["first_market_step"],
            "opponent_market_first": opp_all["first_market_step"],
            "our_market_last": our_all["last_market_step"],
            "opponent_market_last": opp_all["last_market_step"],
        },
        "late_from_648": {
            "operation_delta_ours_minus_opp": _deltas(our_late["operations"], opp_late["operations"]),
            "sell_qty_delta_ours_minus_opp": _deltas(our_late["market_qty"].get("SELL", {}), opp_late["market_qty"].get("SELL", {})),
            "sell_cash_delta_ours_minus_opp_at_visible_price": _deltas(our_late["market_cash_at_visible_price"].get("SELL", {}), opp_late["market_cash_at_visible_price"].get("SELL", {})),
            "buy_product_qty_delta_ours_minus_opp": _deltas(our_late["market_qty"].get("BUY_PRODUCT", {}), opp_late["market_qty"].get("BUY_PRODUCT", {})),
            "buy_product_cash_delta_ours_minus_opp_at_visible_price": _deltas(our_late["market_cash_at_visible_price"].get("BUY_PRODUCT", {}), opp_late["market_cash_at_visible_price"].get("BUY_PRODUCT", {})),
        },
        "pre_final": {
            "shed_delta_ours_minus_opp": _deltas(our_final["pre_final_shed"], opp_final["pre_final_shed"]),
            "inventory_delta_ours_minus_opp": _deltas(our_final["pre_final_inventory_total"], opp_final["pre_final_inventory_total"]),
            "our_final_market": our_final["final_action_market"],
            "opponent_final_market": opp_final["final_action_market"],
        },
    }


def _families(episodes: list[dict]) -> list[dict]:
    families = []
    for key, label in [
        ("sell_qty_delta_ours_minus_opp", "all_game_sell_quantity"),
        ("buy_product_qty_delta_ours_minus_opp", "all_game_buy_product_quantity"),
    ]:
        signs = defaultdict(list)
        for episode in episodes:
            for product, delta in episode["all_game"][key].items():
                if delta:
                    signs[(label, product, 1 if delta > 0 else -1)].append({"episode_id": episode["episode_id"], "delta": delta, "margin": episode["margin"]})
        for (family, product, sign), rows in signs.items():
            if len(rows) >= 2:
                families.append({
                    "family": family,
                    "product": product,
                    "direction": "ours_more" if sign > 0 else "ours_less",
                    "episodes": rows,
                    "recurrence": len(rows),
                    "eligible_for_future_card": False,
                    "reason": "quantity recurrence only; requires manual/next-tool cash timing attribution before production use"
                })
    for field, label in [
        ("shed_delta_ours_minus_opp", "pre_final_shed_leftover"),
        ("inventory_delta_ours_minus_opp", "pre_final_inventory_leftover"),
    ]:
        signs = defaultdict(list)
        for episode in episodes:
            for product, delta in episode["pre_final"][field].items():
                if delta:
                    signs[(label, product, 1 if delta > 0 else -1)].append({"episode_id": episode["episode_id"], "delta": delta, "margin": episode["margin"]})
        for (family, product, sign), rows in signs.items():
            if len(rows) >= 2:
                families.append({
                    "family": family,
                    "product": product,
                    "direction": "ours_more" if sign > 0 else "ours_less",
                    "episodes": rows,
                    "recurrence": len(rows),
                    "eligible_for_future_card": False,
                    "reason": "leftover recurrence only; needs causal timing check"
                })
    return sorted(families, key=lambda r: (-r["recurrence"], r["family"], r["product"], r["direction"]))


def run(catalog: Path, raw_root: Path, output: Path) -> dict:
    catalog_data = _load_catalog(catalog)
    loss_ids = _catalog_loss_ids(catalog_data)
    if loss_ids != LOSS_EPISODES:
        raise SystemExit(f"loss episode set mismatch: catalog={loss_ids} prereg={LOSS_EPISODES}")
    episodes = []
    for episode_id in LOSS_EPISODES:
        replay = load_episode(find_episode_file(str(raw_root), episode_id))
        episodes.append(_episode_summary(replay))
    result = {
        "card_id": "CARD-V46-PUBLIC-LOSS-ATTRIBUTION",
        "source_catalog": str(catalog),
        "raw_root": str(raw_root),
        "included_episodes": LOSS_EPISODES,
        "episodes": episodes,
        "candidate_families": _families(episodes),
    }
    output.mkdir(parents=True, exist_ok=True)
    (output / "summary.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--catalog", type=Path, default=ROOT / "replay_catalog" / "submissions" / "56289850.json")
    parser.add_argument("--raw-root", type=Path, default=_default_raw_root())
    parser.add_argument("--output", type=Path, default=ROOT / "src" / "agent" / "experiments" / "results" / "v46_public_loss_attribution")
    args = parser.parse_args()
    result = run(args.catalog, args.raw_root, args.output)
    print(json.dumps({
        "episodes": len(result["episodes"]),
        "candidate_families": len(result["candidate_families"]),
        "summary": str(args.output / "summary.json"),
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
