"""Card CARD-SELL-ORDER-LOT-SHAPE-20260923: bound what re-lotting the entry's own sell blocks could pay.

The pinned engine settles a market order one unit at a time and quotes every unit at the live market
inventory, and every committed unit above the price floor puts one unit back into that inventory, so
the deeper a sell block runs inside its own turn the less each further unit of it is paid. Only at the
end of the turn are prices refreshed and the town's consumption applied, so nothing a block pushed
down recovers inside that turn. This tool measures, from the parent's own per-unit settlement stream,
the ceiling on what a rule that caps units per turn could recover, before any such rule is played.

Two quantities are reported per game, both model-free:

* ``walk_loss`` - coins given away to our own block depth, i.e. every unit is charged against the
  price the first unit of its block got;
* ``recovery_ceiling_at_cap(cap)`` - the part of that loss attributable to units beyond ``cap`` in
  the same block, which is the most a cap of that size could ever recover, because the best a later
  turn can do is re-offer the unit at the price the block opened at.

Recovery is not predicted: the town and the opponent move the same inventory between turns, so the
realised share of a ceiling is a question for the paired screen. This stage exists to decide whether
the question is worth asking. Offline instrument; it reads the engine's private bookkeeping, so no
number here is a legal online input.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import statistics
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from kaggle_environments import make  # noqa: E402

from tools.isolated_file_agent import IsolatedFileAgent  # noqa: E402
from tools.market_cash_recorder import cash_summary, recording  # noqa: E402
from tools.sell_price_calibration import load_engine_module  # noqa: E402

ENGINE, ENGINE_SOURCE = load_engine_module()
CAPS = (1, 5, 10, 12, 25, 50, 100)
CARD_ID = "CARD-SELL-ORDER-LOT-SHAPE-20260923"
PREREG = ROOT / "src/agent/experiments/prereg/sell_order_lot_shape_20260923.json"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def blocks_from_rows(rows, seat: int):
    """Group this seat's committed sell units into the block of one turn and product they came from.

    The recorder appends in engine settlement order, so the units of a block arrive cheapest-last in
    the order they were paid out and the first entry of a group is the block's opening price.
    """
    grouped = defaultdict(list)
    for step, row_seat, operation, item, coins, committed in rows:
        if row_seat == seat and operation == "SELL" and committed:
            grouped[(step, item)].append(float(coins))
    return grouped


def quote_envelope(rows):
    """Best price each product demonstrably fetched after any given step, across both seats.

    The market price is a function of shared inventory, so a quote either seat received is a legal
    witness that a better moment existed. This is what makes the ceiling below an upper bound rather
    than an assumption: a displaced unit is credited with the best price that item actually fetched
    later in the same game, and with nothing when no later quote exists.
    """
    by_item = defaultdict(dict)
    for step, _seat, operation, item, coins, committed in rows:
        if operation == "SELL" and committed:
            quotes = by_item[item]
            quotes[step] = max(quotes.get(step, 0.0), float(coins))
    envelope = {}
    for item, quotes in by_item.items():
        steps = sorted(quotes)
        best_after = {}
        running = 0.0
        for step in reversed(steps):
            best_after[step] = running
            running = max(running, quotes[step])
        envelope[item] = best_after
    return envelope


def bound_from_blocks(grouped, envelope):
    """Return the within-turn depth loss and the ceiling that a cap could not be beaten by.

    ``walk_loss`` is diagnostic: what our own block depth cost, charging every unit against the
    price the block's first unit got. The decision quantity is the ceiling, which credits each unit
    beyond the cap with the best price that product fetched later in the game, so it cannot be
    beaten by any re-lotting rule that keeps the same units.
    """
    walk_loss = 0.0
    ceilings = {cap: 0.0 for cap in CAPS}
    per_product = defaultdict(lambda: {"units": 0, "blocks": 0, "walk_loss": 0.0, "widest_block": 0})
    for (step, item), prices in grouped.items():
        opening = prices[0]
        loss = sum(opening - price for price in prices)
        walk_loss += loss
        record = per_product[item]
        record["units"] += len(prices)
        record["blocks"] += 1
        record["walk_loss"] += loss
        record["widest_block"] = max(record["widest_block"], len(prices))
        best_later = envelope.get(item, {}).get(step, 0.0)
        for cap in CAPS:
            ceilings[cap] += sum(max(0.0, best_later - price) for price in prices[cap:])
    return {"walk_loss": walk_loss,
            "recovery_ceiling_at_cap": {str(cap): ceilings[cap] for cap in CAPS},
            "per_product": {item: record for item, record in sorted(per_product.items())}}


def play(seed: int, first_is_parent: bool, parent_path: Path, examiner_path: Path):
    with IsolatedFileAgent(parent_path) as parent, IsolatedFileAgent(examiner_path) as examiner:
        agents = [parent, examiner] if first_is_parent else [examiner, parent]
        environment = make("kaggriculture", configuration={"seed": seed})
        with recording() as rows:
            environment.run(agents)
        steps = [[{"observation": state.observation, "action": state.action, "status": state.status,
                   "reward": state.reward} for state in column] for column in environment.steps]
    seat = 0 if first_is_parent else 1
    split = cash_summary(rows, steps)
    row = {"seed": seed, "parent_seat": seat,
           "statuses": [steps[-1][0]["status"], steps[-1][1]["status"]],
           "parent_reward": steps[-1][seat]["reward"],
           "examiner_reward": steps[-1][1 - seat]["reward"],
           "cash_reconciles": split["checks"]["daily_identity_ok"]}
    row.update(bound_from_blocks(blocks_from_rows(rows, seat), quote_envelope(rows)))
    return row


def load_ledger(path: Path):
    if not path.exists():
        return {}
    done = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            row = json.loads(line)
            done[(row["seed"], row["parent_seat"])] = row
    return done


def stage_bound(args):
    parent_path = Path(args.parent)
    examiner_path = Path(args.examiner)
    prereg = json.loads(PREREG.read_text(encoding="utf-8"))
    band = prereg["data"]["bands"]["g0_bound"]
    seeds = list(range(band["lo"], band["hi"] + 1))
    args.out.mkdir(parents=True, exist_ok=True)
    ledger = args.out / "g0_ledger.jsonl"
    done = load_ledger(ledger)
    # The registered G0 budget is engine games of the parent only, so one seat per seed buys one
    # cluster of the bound. Seat symmetry is proved later by the identity control, not here.
    planned = [(seed, 0) for seed in seeds if (seed, 0) not in done]
    if args.limit:
        planned = planned[:args.limit]
    for seed, seat in planned:
        row = play(seed, seat == 0, parent_path, examiner_path)
        with ledger.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(row) + "\n")
        print(f"recorded seed={seed} parent_seat={seat} walk_loss={row['walk_loss']:.0f}",
              file=sys.stderr)
    rows = list(load_ledger(ledger).values())
    per_seed = {}
    for row in rows:
        if row["parent_seat"] == 0:
            per_seed[row["seed"]] = {
                "parent_reward": row["parent_reward"], "walk_loss": row["walk_loss"],
                **{f"ceiling_at_{cap}": row["recovery_ceiling_at_cap"][str(cap)] for cap in CAPS}}
    losses = [record["walk_loss"] for record in per_seed.values()]
    cluster_keys = ("parent_reward", "walk_loss", *(f"ceiling_at_{cap}" for cap in CAPS))
    per_cluster_mean = {key: statistics.fmean(record[key] for record in per_seed.values())
                        for key in cluster_keys} if per_seed else {}
    summary = {
        "kind": "sell order lot shape stage G0 bound",
        "card": CARD_ID,
        "bound_definition_version": 2,
        "amendment_A1": ("version one credited a displaced unit with the price its own block opened at, which is "
                         "an estimate and not an upper bound: the town drains shared inventory between turns, so a "
                         "later lot can fetch more than the opening. Version two credits it with the best price that "
                         "product demonstrably fetched later in the same game, from either seat. The two games "
                         "recorded under version one were deleted rather than kept next to these."),
        "captured_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "command": " ".join([Path(sys.executable).name, *sys.argv]),
        "frozen_parent": {
            "main_sha256": sha256(parent_path),
            "actions_json_working_copy_sha256": sha256(ROOT / "actions.json"),
            "engine_source_sha256": sha256(Path(ENGINE_SOURCE)),
            "examiner": str(examiner_path.relative_to(ROOT)),
            "examiner_sha256": sha256(examiner_path),
            "second_examiner_named_for_later_gates": "tests/fixtures/opponents/oss-peak-farm/main.py"},
        "band": band,
        "games_recorded": len(rows),
        "clusters_complete": len(per_seed),
        "cash_reconciles_everywhere": bool(rows) and all(row["cash_reconciles"] for row in rows),
        "statuses_all_done": bool(rows) and all(set(row["statuses"]) == {"DONE"} for row in rows),
        "per_cluster_mean": per_cluster_mean,
        "cluster_spread_of_walk_loss": (
            {"sd": statistics.pstdev(losses), "min": min(losses), "max": max(losses)}
            if losses else {}),
        "per_product_pooled": _pool(rows),
        "funding_line": prereg["metrics"]["funding_line"],
        "clusters_used_for_the_reading": len(per_seed),
        "per_cluster": {str(seed): per_seed[seed] for seed in sorted(per_seed)},
    }
    (args.out / "g0_walk_bound.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({key: summary[key] for key in
                      ("games_recorded", "clusters_complete", "cash_reconciles_everywhere",
                       "statuses_all_done", "per_cluster_mean", "cluster_spread_of_walk_loss")},
                     ensure_ascii=False, indent=1))


def _pool(rows):
    pooled = defaultdict(lambda: {"units": 0, "blocks": 0, "walk_loss": 0.0, "widest_block": 0})
    for row in rows:
        for item, record in row["per_product"].items():
            slot = pooled[item]
            slot["units"] += record["units"]
            slot["blocks"] += record["blocks"]
            slot["walk_loss"] += record["walk_loss"]
            slot["widest_block"] = max(slot["widest_block"], record["widest_block"])
    return dict(sorted(pooled.items()))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", choices=["g0"], default="g0")
    parser.add_argument("--parent", type=Path, default=ROOT / "main.py")
    parser.add_argument("--examiner", type=Path,
                        default=ROOT / "tests/fixtures/opponents/king-buy30-sell25/main.py")
    parser.add_argument("--out", type=Path,
                        default=ROOT / "src/agent/experiments/results/sell_order_lot_shape_20260923")
    parser.add_argument("--limit", type=int, default=0, help="games this segment, for a short first dry run")
    args = parser.parse_args()
    if args.stage == "g0":
        stage_bound(args)
    return 0


if __name__ == "__main__":
    sys.exit(main())
