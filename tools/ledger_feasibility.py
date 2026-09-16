#!/usr/bin/env python3
"""Fail-open, offline-only market-option filtering for continuation search.

This module never ranks options.  It may remove an option only when the pinned
one-turn ledger proves that its complete market effect is identical to an
already retained option.  All incomplete or unsupported inputs remain
``unknown`` and are retained.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.agent.capability import ENV_VERSION, SOURCE_HASH
from src.agent.constants import MAX_MARKET_ORDERS, PRODUCTS
from src.agent.ledger.timeline import simulate_market_turn


class Feasibility(str, Enum):
    FEASIBLE = "feasible"
    PRUNED = "pruned"
    UNKNOWN = "unknown"


@dataclass(frozen=True)
class FeasibilityResult:
    status: Feasibility
    reason_codes: tuple[str, ...]
    canonical_option: str | None = None
    price_prefix: tuple[int, ...] = ()
    binding_constraints: tuple[str, ...] = ()
    engine_version: str = ENV_VERSION
    engine_source_hash: str = SOURCE_HASH

    def to_dict(self) -> dict[str, Any]:
        row = asdict(self)
        row["status"] = self.status.value
        return row


def _strict_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _validate_queue(queue: Any) -> tuple[bool, str | None]:
    if not isinstance(queue, (list, tuple)):
        return False, "QUEUE_NOT_SEQUENCE"
    for order in queue:
        if not isinstance(order, (list, tuple)) or not order:
            return False, "MALFORMED_ORDER"
        if order[0] != "SELL":
            return False, "OUT_OF_DOMAIN_ORDER"
        if len(order) != 3 or order[1] not in PRODUCTS or not _strict_int(order[2]):
            return False, "MALFORMED_SELL"
        if order[2] <= 0:
            return False, "NONPOSITIVE_QUANTITY"
    return True, None


def _validate_snapshot(snapshot: Any) -> tuple[bool, str | None]:
    if not isinstance(snapshot, Mapping):
        return False, "SNAPSHOT_NOT_MAPPING"
    if snapshot.get("engine_version") != ENV_VERSION:
        return False, "ENGINE_VERSION_MISMATCH"
    if snapshot.get("engine_source_hash") != SOURCE_HASH:
        return False, "ENGINE_SOURCE_HASH_MISMATCH"
    players = snapshot.get("players")
    if not isinstance(players, (list, tuple)) or len(players) != 2:
        return False, "PLAYERS_INCOMPLETE"
    for player in players:
        if not isinstance(player, Mapping):
            return False, "PLAYER_NOT_MAPPING"
        if not _strict_int(player.get("cash")) or not isinstance(player.get("shed"), Mapping):
            return False, "PLAYER_STATE_INCOMPLETE"
    market = snapshot.get("market_inventory")
    if not isinstance(market, Mapping) or any(not _strict_int(market.get(p)) for p in PRODUCTS):
        return False, "MARKET_INCOMPLETE"
    if not _strict_int(snapshot.get("step")):
        return False, "STEP_INCOMPLETE"
    if not isinstance(snapshot.get("shops"), (list, tuple)):
        return False, "SHOPS_INCOMPLETE"
    return True, None


def _run(snapshot: Mapping[str, Any], own_queue: Sequence[Any],
         opponent_queue: Sequence[Any], seat: int) -> dict[str, Any]:
    queues = [list(opponent_queue), list(opponent_queue)]
    queues[seat] = list(own_queue)
    queues[1 - seat] = list(opponent_queue)
    return simulate_market_turn(
        list(snapshot["players"]), snapshot["market_inventory"], queues,
        step=snapshot["step"], shops=snapshot["shops"],
    )


def _semantic_signature(result: Mapping[str, Any]) -> tuple[Any, ...]:
    players = tuple(
        (p["cash"], tuple(sorted(p["shed"].items())),
         tuple(sorted(p.get("seeds", {}).items())), p.get("hires", 0), p.get("land", 0))
        for p in result["players"]
    )
    trace = tuple(
        (t.get("index"), t.get("player"), t.get("op"), t.get("item"),
         t.get("price"), t.get("cash"), t.get("shed"))
        for t in result["trace"]
    )
    # failed_orders is ledger audit metadata, not observable next-state.  An
    # over-request (SELL 3 while holding 2) and SELL 2 have the same successful
    # trace and next state even though only the former records a stopped unit.
    return players, tuple(sorted(result["market_inventory"].items())), trace


def assess_sale_prefix(*, snapshot: Mapping[str, Any], own_market_queue: Sequence[Any],
                       opponent_queue: Sequence[Any] | None, seat: int,
                       canonical_queue: Sequence[Any] | None = None,
                       canonical_option: str | None = None) -> FeasibilityResult:
    """Assess one complete market queue without assigning it a value score."""
    try:
        valid, reason = _validate_snapshot(snapshot)
        if not valid:
            return FeasibilityResult(Feasibility.UNKNOWN, (reason,))
        if seat not in (0, 1):
            return FeasibilityResult(Feasibility.UNKNOWN, ("INVALID_SEAT",))
        if opponent_queue is None:
            return FeasibilityResult(Feasibility.UNKNOWN, ("OPPONENT_QUEUE_UNKNOWN",))
        for queue, label in ((own_market_queue, "CANDIDATE"),
                             (opponent_queue, "OPPONENT")):
            valid, reason = _validate_queue(queue)
            if not valid:
                return FeasibilityResult(Feasibility.UNKNOWN, (f"{label}_{reason}",))

        result = _run(snapshot, own_market_queue, opponent_queue, seat)
        own_prices = tuple(
            int(t["price"]) for t in result["trace"]
            if t["player"] == seat and t["op"] == "SELL"
        )
        bindings = tuple(sorted({
            f.get("reason") or "ORDER_FAILED" for f in result["failed_orders"]
            if f.get("player") == seat
        }))
        if canonical_queue is not None:
            valid, reason = _validate_queue(canonical_queue)
            if not valid:
                return FeasibilityResult(Feasibility.UNKNOWN,
                                         (f"CANONICAL_{reason}",),
                                         price_prefix=own_prices,
                                         binding_constraints=bindings)
            canonical = _run(snapshot, canonical_queue, opponent_queue, seat)
            if _semantic_signature(result) == _semantic_signature(canonical):
                reasons = ["PINNED_LEDGER_EQUIVALENT"]
                if list(own_market_queue)[:MAX_MARKET_ORDERS] == list(canonical_queue)[:MAX_MARKET_ORDERS]:
                    reasons.append("SAME_EXECUTED_PREFIX")
                return FeasibilityResult(
                    Feasibility.PRUNED, tuple(reasons), canonical_option,
                    own_prices, bindings,
                )
        if bindings:
            return FeasibilityResult(Feasibility.UNKNOWN, ("ORDER_FAILURE_NOT_PROOF",),
                                     price_prefix=own_prices,
                                     binding_constraints=bindings)
        return FeasibilityResult(Feasibility.FEASIBLE, ("EXACT_ONE_TURN_EXECUTION",),
                                 price_prefix=own_prices)
    except Exception as exc:  # fail open is the contract, including ledger bugs
        return FeasibilityResult(Feasibility.UNKNOWN,
                                 ("LEDGER_EXCEPTION", type(exc).__name__))


def filter_options(*, snapshot: Mapping[str, Any], options: Iterable[Mapping[str, Any]],
                   opponent_queue: Sequence[Any] | None, seat: int,
                   parent_option_id: str, max_options: int = 16) -> dict[str, Any]:
    """Remove only exact ledger-equivalent options; preserve order and parent."""
    rows = list(options)
    ids = [row.get("id") for row in rows]
    if (any(not isinstance(option_id, str) or not option_id for option_id in ids)
            or len(set(ids)) != len(ids) or ids.count(parent_option_id) != 1):
        return {
            "retained": rows,
            "pruned": [],
            "assessments": {str(row.get("id")): FeasibilityResult(
                Feasibility.UNKNOWN, ("OPTION_ID_OR_PARENT_INVALID",)).to_dict()
                for row in rows},
        }
    if len(rows) > max_options:
        return {
            "retained": rows,
            "pruned": [],
            "assessments": {str(row.get("id")): FeasibilityResult(
                Feasibility.UNKNOWN, ("OPTION_BUDGET_EXCEEDED",)).to_dict() for row in rows},
        }
    retained: list[Mapping[str, Any]] = []
    pruned: list[Mapping[str, Any]] = []
    assessments: dict[str, dict[str, Any]] = {}
    # Parent is evaluated and retained first even if it appeared later.
    ordered = sorted(enumerate(rows), key=lambda pair: pair[1].get("id") != parent_option_id)
    for _, option in ordered:
        option_id = str(option.get("id"))
        queue = option.get("market_queue")
        if option_id == parent_option_id:
            result = assess_sale_prefix(snapshot=snapshot, own_market_queue=queue,
                                        opponent_queue=opponent_queue, seat=seat)
            retained.append(option)
            assessments[option_id] = result.to_dict()
            continue
        result = assess_sale_prefix(snapshot=snapshot, own_market_queue=queue,
                                    opponent_queue=opponent_queue, seat=seat)
        for canonical in retained:
            comparison = assess_sale_prefix(
                snapshot=snapshot, own_market_queue=queue,
                opponent_queue=opponent_queue, seat=seat,
                canonical_queue=canonical.get("market_queue"),
                canonical_option=str(canonical.get("id")),
            )
            if comparison.status is Feasibility.PRUNED:
                result = comparison
                break
        assessments[option_id] = result.to_dict()
        if result.status is Feasibility.PRUNED:
            pruned.append(option)
        else:
            retained.append(option)
    # Restore caller order; filtering must not become a hidden ranking.
    positions = {id(row): index for index, row in enumerate(rows)}
    retained.sort(key=lambda row: positions[id(row)])
    pruned.sort(key=lambda row: positions[id(row)])
    return {"retained": retained, "pruned": pruned, "assessments": assessments}


def _official_market_state(*, held: int, seat: int, own_queue: Sequence[Any],
                           opponent_queue: Sequence[Any]) -> tuple[Any, ...]:
    """Small pinned-interpreter oracle used only by the calibration command."""
    from kaggle_environments import make

    env = make("kaggriculture", configuration={"seed": 0})
    for pid in (0, 1):
        env.state[pid].observation.private.shed.update(
            {"WHEAT": held if pid == seat else 2}
        )
    actions = [
        {"farmer": ["PASS"], "hands": [], "market": []},
        {"farmer": ["PASS"], "hands": [], "market": []},
    ]
    actions[seat]["market"] = list(own_queue)
    actions[1 - seat]["market"] = list(opponent_queue)
    env.step(actions)
    obs = env.state[0].observation
    return (
        tuple(obs.farms[pid].money for pid in (0, 1)),
        tuple(tuple(sorted(dict(env.state[pid].observation.private.shed).items()))
              for pid in (0, 1)),
        tuple(sorted(dict(obs.market.inventory).items())),
    )


def calibrate_micro_oracle() -> dict[str, Any]:
    """Exhaustively verify every proposed prune against the pinned interpreter."""
    started = time.perf_counter()
    rows = []
    false_prunes = []
    total_options = retained_options = 0
    filter_seconds = 0.0
    all_work = []
    retained_work = []
    for held in range(5):
        for seat in (0, 1):
            for opponent_queue in ([], [["SELL", "WHEAT", 1]]):
                snapshot = {
                    "engine_version": ENV_VERSION,
                    "engine_source_hash": SOURCE_HASH,
                    "players": [
                        {"cash": 3000, "shed": {"WHEAT": held if pid == seat else 2},
                         "seeds": {}, "hires": 0, "land": 0}
                        for pid in (0, 1)
                    ],
                    "market_inventory": {product: 10000 for product in PRODUCTS},
                    "step": 0,
                    "shops": [],
                }
                options = [{"id": "hold", "market_queue": []}] + [
                    {"id": f"sell-{quantity}",
                     "market_queue": [["SELL", "WHEAT", quantity]]}
                    for quantity in range(1, 7)
                ]
                filter_started = time.perf_counter()
                filtered = filter_options(
                    snapshot=snapshot, options=options,
                    opponent_queue=opponent_queue, seat=seat,
                    parent_option_id="hold",
                )
                filter_seconds += time.perf_counter() - filter_started
                by_id = {row["id"]: row for row in options}
                official = {
                    row["id"]: _official_market_state(
                        held=held, seat=seat, own_queue=row["market_queue"],
                        opponent_queue=opponent_queue,
                    ) for row in options
                }
                own_cash = {key: state[0][seat] for key, state in official.items()}
                best_cash = max(own_cash.values())
                retained_ids = {row["id"] for row in filtered["retained"]}
                all_work.extend((held, seat, row["market_queue"], opponent_queue)
                                for row in options)
                retained_work.extend((held, seat, row["market_queue"], opponent_queue)
                                     for row in filtered["retained"])
                retained_best_cash = max(own_cash[key] for key in retained_ids)
                for row in filtered["pruned"]:
                    option_id = row["id"]
                    canonical_id = filtered["assessments"][option_id]["canonical_option"]
                    if official[option_id] != official[canonical_id]:
                        false_prunes.append({
                            "held": held, "seat": seat, "opponent_queue": opponent_queue,
                            "option": option_id, "canonical": canonical_id,
                        })
                if retained_best_cash != best_cash:
                    false_prunes.append({
                        "held": held, "seat": seat, "opponent_queue": opponent_queue,
                        "reason": "engine_best_cash_not_retained",
                    })
                total_options += len(options)
                retained_options += len(filtered["retained"])
                rows.append({
                    "held": held, "seat": seat,
                    "opponent_order": "sell-1" if opponent_queue else "hold",
                    "options": len(options), "retained": len(filtered["retained"]),
                    "pruned": len(filtered["pruned"]),
                    "engine_best_cash": best_cash,
                    "retained_best_cash": retained_best_cash,
                })
    unfiltered_started = time.perf_counter()
    for held, seat, queue, opponent_queue in all_work:
        _official_market_state(held=held, seat=seat, own_queue=queue,
                               opponent_queue=opponent_queue)
    unfiltered_rollout_seconds = time.perf_counter() - unfiltered_started
    filtered_started = time.perf_counter()
    for held, seat, queue, opponent_queue in retained_work:
        _official_market_state(held=held, seat=seat, own_queue=queue,
                               opponent_queue=opponent_queue)
    retained_rollout_seconds = time.perf_counter() - filtered_started
    filtered_pipeline_seconds = filter_seconds + retained_rollout_seconds
    return {
        "kind": "ledger_feasibility_micro_oracle",
        "captured_at": datetime.now(timezone.utc).isoformat(),
        "source": "python tools/ledger_feasibility.py calibrate",
        "engine_version": ENV_VERSION,
        "engine_source_hash": SOURCE_HASH,
        "scope": "held=0..4 x both seats x opponent hold/sell-1; one pinned market turn",
        "summary": {
            "scenarios": len(rows), "options": total_options,
            "retained": retained_options, "pruned": total_options - retained_options,
            "candidate_reduction": round((total_options - retained_options) / total_options, 6),
            "false_prunes": len(false_prunes),
            "engine_best_retention": 1.0 if not false_prunes else 0.0,
            "ledger_filter_seconds": round(filter_seconds, 6),
            "unfiltered_rollout_seconds": round(unfiltered_rollout_seconds, 6),
            "retained_rollout_seconds": round(retained_rollout_seconds, 6),
            "filtered_pipeline_seconds": round(filtered_pipeline_seconds, 6),
            "wall_clock_saving_seconds": round(
                unfiltered_rollout_seconds - filtered_pipeline_seconds, 6),
            "wall_clock_reduction": round(
                1.0 - filtered_pipeline_seconds / unfiltered_rollout_seconds, 6),
            "wall_clock_seconds": round(time.perf_counter() - started, 3),
        },
        "gate": {"passed": not false_prunes,
                 "reasons": [] if not false_prunes else ["FALSE_PRUNE"]},
        "false_prunes": false_prunes,
        "rows": rows,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("calibrate",))
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    report = calibrate_micro_oracle()
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n",
                            encoding="utf-8")
    print(json.dumps({"summary": report["summary"], "gate": report["gate"]}, indent=2))
    return 0 if report["gate"]["passed"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
