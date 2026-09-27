"""Value what a recorded season leaves unsold, per seat, at that seat's own realized prices.

Reads the census written by tools/recorded_episode_ledger.py --batch and pools the
end-of-season leftover value. This is the quantity the base's two shipped-off layers
(`dead_stock` at 80b97ae30c0f.py:879, `terminal_liquidation` at :900) could convert, so
it bounds the late-clearance head without spending an engine game.

Leftover units come from the recorded last-step `private.shed` and backpack, not from the
engine re-run, so this ceiling does not depend on the reproduction proof -- whose
known-answer control (`--corrupt-step`) is still unverified in this repository.

    python src/agent/experiments/results/oss_base_top_replay_rl/g1_value_leftovers.py --census .scratch/g1_dead_stock_census.json \
        --out src/agent/experiments/results/oss_base_top_replay_rl/g1_dead_stock_ceiling.json
"""
from __future__ import annotations

import argparse
import datetime
import json
import pathlib
import statistics

FUNDING_LINE = 2000.0
DETECTION_FLOOR = 500.0


def seat_value(flow: dict, price_per_unit: dict) -> tuple[int, float]:
    """Units still held at the last step, and those units valued at this seat's own
    realized coins-per-unit for that item over the season.

    Both containers count: an earlier draft of this function seeded its accumulator from
    `final_shed` *keys* set to zero and only then added the backpack, so it silently
    reported backpack-only leftovers (mean 24 / max 1,242 coins) and understated the
    ceiling by a factor of 2.6.
    """
    held: dict[str, int] = {}
    for source in ("final_shed", "final_backpack"):
        for item, units in (flow.get(source) or {}).items():
            held[item] = held.get(item, 0) + int(units or 0)
    units = sum(held.values())
    return units, sum(u * float(price_per_unit.get(item, 0.0)) for item, u in held.items())


def pooled(values: list[float]) -> dict:
    ordered = sorted(values)
    n = len(ordered)
    return {
        "seats": n,
        "median": round(statistics.median(ordered), 2),
        "mean": round(statistics.mean(ordered), 2),
        "p90": ordered[int(0.90 * (n - 1))],
        "p95": ordered[int(0.95 * (n - 1))],
        "p99": ordered[int(0.99 * (n - 1))],
        "max": ordered[-1],
        "share_exactly_zero": round(sum(1 for v in ordered if v == 0) / n, 4),
        "count_at_or_over_funding_line": sum(1 for v in ordered if v >= FUNDING_LINE),
        "count_at_or_over_detection_floor": sum(1 for v in ordered if v >= DETECTION_FLOOR),
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--census", type=pathlib.Path, required=True)
    ap.add_argument("--out", type=pathlib.Path, required=True)
    ap.add_argument("--source-command", required=True,
                    help="the verbatim command that wrote --census, recorded for provenance")
    args = ap.parse_args()

    episodes = json.loads(args.census.read_text(encoding="utf-8"))["episodes"]
    usable = [e for e in episodes if e.get("flows") and e.get("margin_split")]
    units: list[float] = []
    coins: list[float] = []
    seats: list[dict] = []
    for episode in usable:
        for seat_index, flow in enumerate(episode["flows"]):
            key = "our_coins_per_unit" if seat_index == 0 else "their_coins_per_unit"
            prices = {row["item"]: row[key] for row in episode["margin_split"]}
            held_units, held_value = seat_value(flow, prices)
            units.append(held_units)
            coins.append(held_value)
            seats.append({"episode_id": episode.get("episode_id"),
                          "seat": seat_index,
                          "team": (episode.get("teams") or [None] * 2)[seat_index],
                          "units": held_units, "coins": round(held_value, 1)})
    seats.sort(key=lambda s: -s["coins"])

    # The registered stop condition (docs/RESEARCH.md section 4.19) is on the MEDIAN of
    # this ceiling per seat-episode, not on its maximum. A first draft of this file
    # decided on `max(coins) < 2000`, which is not the registered rule.
    median_value = statistics.median(coins)
    mean_value = statistics.mean(coins)
    cleared = sum(1 for v in coins if v >= FUNDING_LINE)
    report = {
        "kind": "g1_dead_stock_ceiling",
        "captured_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "source": (f"{args.source_command} | then: python "
                   "src/agent/experiments/results/oss_base_top_replay_rl/g1_value_leftovers.py "
                   "--census <that file> --out <this file>"),
        "evidence_scope": ("Recorded public episodes of the third-party observation pool "
                           "(top-of-field games), not our own seasons and not the chosen "
                           "base's own seasons."),
        "episodes_in_census": len(episodes),
        "episodes_usable": len(usable),
        "episodes_unusable": len(episodes) - len(usable),
        "unit": "coins per seat-episode, at that seat's realized coins-per-unit",
        "leftover_units": pooled(units),
        "leftover_value_coins": pooled(coins),
        "funding_line_coins": FUNDING_LINE,
        "detection_floor_coins": DETECTION_FLOOR,
        "decision_statistic": "median of the per-seat-episode ceiling (registered rule)",
        "tail_top_seats": seats[:5],
        "seats_at_or_over_funding_line": cleared,
        "verdict": ("DECIDED_DEAD_STOCK_CEILING_BELOW_LINE"
                    if median_value < FUNDING_LINE and mean_value < FUNDING_LINE
                    else "CEILING_CLEARED_FUNDING_LINE"),
        "caveats": [
            "Values the leftover inventory that no later step sells. It is an upper bound "
            "for a clearance head only: realizing those units earlier would itself move "
            "prices, which a fixed-action-flow replay cannot price.",
            "The maximum in this pool is NOT the ceiling to plan against: the gate reads "
            "per-cluster medians, and one tail seat out of 496 cannot carry a card.",
            "The census' `reproduces` column is not load-bearing here and is not cited: "
            "recorded_episode_ledger.py --corrupt-step has not been shown to change the "
            "engine outcome, so its known-answer control is unproven.",
            "The chosen base's own end-of-season inventory is not measured by this file. "
            "It is read as a by-product of G0.",
        ],
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"episodes usable {len(usable)}  seats {len(coins)}  "
          f"max value {max(coins):,.0f}  verdict {report['verdict']}")
    print(f"wrote {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
