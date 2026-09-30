"""Name the departures: at every step where we and a near-clone opponent differ, dump both actions.

Motivation (operator, 2026-09-30): many of our losses are against opponents whose action stream is
almost identical to ours, because the same compiled tape is inside both packages. If the tape is
shared, the only place the outcome can be decided is the layer outside it. The divergence ledger
(`divergence_own179.json`) already counts *how many* steps differ by verb family; this reads the
same replays and says *what* the two choices actually were, aligned slot by slot, so a mechanism can
be named instead of guessed.

Read-only over stored replays. Zero engine games. Seat is located by team name, never assumed.
Comparison is sequence-preserving (a turn's market block fills in order and reprices after each
fill, so swapped orders are different decisions).

    D:/project/kaggriculture/.venv/Scripts/python.exe \
        src/agent/experiments/results/clone_departure_extraction_20260930/extract.py \
        --ledger src/agent/experiments/results/action-divergence-in-thin-losses/divergence_own179.json \
        --objects D:/project/kaggriculture/.research/competition-observer/objects \
        --min-agreement 0.90 --out src/agent/experiments/results/clone_departure_extraction_20260930/departures.json
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[5]
assert (ROOT / "tools" / "action_stream_divergence.py").exists(), "wrong repo root: %s" % ROOT
sys.path.insert(0, str(ROOT))

from tools.action_stream_divergence import (FARM_WORK, MOVEMENT, action_records,  # noqa: E402
                                            same_choice, sequence)

TEAM = "OnlyFarms"
PASSISH = ("PASS",)


def index_objects(objects_dir: Path) -> dict[str, Path]:
    out = {}
    for entry in os.scandir(objects_dir):
        if not entry.is_dir():
            continue
        for leaf in os.scandir(entry.path):
            if leaf.is_file() and leaf.name.endswith("-replay.json"):
                out[leaf.name] = Path(leaf.path)
    return out


def split(token: str) -> tuple[str, str, list[str]]:
    """`unit:HARVEST` -> ('unit', 'HARVEST', []) ; `market:SELL|MILK|3` -> ('market','SELL',['MILK','3'])."""
    channel, _, rest = token.partition(":")
    bits = rest.split("|")
    return channel, bits[0], bits[1:]


def classify(ours: tuple, theirs: tuple) -> str:
    """What KIND of decision diverged. Compares channel+verb, never a single character."""
    mine = [split(t) for t in ours]
    theirs_ = [split(t) for t in theirs]
    mine_verbs = {(c, v) for c, v, _args in mine}
    theirs_verbs = {(c, v) for c, v, _args in theirs_}
    verbs = {v for _c, v, _args in mine + theirs_}
    if mine_verbs != theirs_verbs:
        if verbs & FARM_WORK:
            return "farm_work"
        if verbs & MOVEMENT:
            return "movement"
        if verbs & {"SELL", "BUY_PRODUCT", "BUY_SEED", "HIRE", "BUY_LAND"}:
            return "market"
        if "PASS" in verbs:
            return "idle_or_pass"
        return "other"
    if any(args for _c, _v, args in mine + theirs_):
        # same verbs in the same slots but different arguments (item or quantity)
        if verbs & {"SELL", "BUY_PRODUCT", "BUY_SEED"}:
            return "same_verb_different_arguments"
    return "order_only"


def zero_quantity_orders(ours: tuple, theirs: tuple) -> dict:
    """Orders that carry quantity 0: the slot is spent but nothing can fill."""
    out = {"ours": 0, "theirs": 0}
    for token, side in [(t, "ours") for t in ours] + [(t, "theirs") for t in theirs]:
        channel, verb, args = split(token)
        if channel == "market" and verb in ("SELL", "BUY_PRODUCT", "BUY_SEED") and args:
            try:
                if int(float(args[-1])) == 0:
                    out[side] += 1
            except ValueError:
                pass
    return out


def aligned_pairs(ours_rec: dict, theirs_rec: dict) -> list[tuple[str, int, str, str]]:
    """Slot-by-slot pairs where the two seats chose differently, in engine order.

    `farmer`/`unit` slots are seat-local: unit k of one seat is not the same worker, let alone the
    same animal, as unit k of the other, so those rows are labelled not-comparable and only market
    slots (where the engine fills by index and same-index same-item orders collide) carry meaning
    as a behavioural contrast. Measured the hard way on 2026-09-30: reading `unit[k] ours=PASS
    theirs=FEED` as "they feed, we don't" contradicted CLOSED_AXES row 51, which has our shipped
    tape feeding 16 of 17 animals every day.
    """
    o = action_records(ours_rec)
    t = action_records(theirs_rec)
    pairs = []
    for channel in ("farmer", "unit", "market"):
        os_ = [tok for ch, tok in o if ch == channel]
        ts_ = [tok for ch, tok in t if ch == channel]
        for slot in range(max(len(os_), len(ts_))):
            a = "|".join(os_[slot]) if slot < len(os_) else ""
            b = "|".join(ts_[slot]) if slot < len(ts_) else ""
            if a != b:
                pairs.append((channel, slot, a, b))
    return pairs


COMPARABLE_CHANNELS = frozenset({"market"})


def day_of(ours_rec: dict, theirs_rec: dict):
    for rec in (ours_rec, theirs_rec):
        day = (rec.get("observation") or {}).get("day")
        if day is not None:
            return day
    return None


def episode_departures(episode: dict, row: dict, min_agreement: float) -> dict | None:
    """Seat, opponent and outcome come from the audited ledger row, never re-derived here."""
    our_seat = row["our_seat"]
    outcome = row["recorded_outcome"]
    steps = episode["steps"]
    ours = [step[our_seat] for step in steps]
    theirs = [step[1 - our_seat] for step in steps]
    compared = min(len(ours), len(theirs))
    same = sum(1 for i in range(1, compared) if same_choice(ours[i], theirs[i]))
    agreement = same / max(compared - 1, 1)
    # The ledger already published this number; a fresh read must agree with it or one of the two
    # instruments is broken, so this is a gate rather than a note.
    if abs(agreement - row["agreement_overall"]) > 0.02:
        raise ValueError("agreement disagreement: ledger %.4f vs this read %.4f (seat %d)"
                         % (row["agreement_overall"], agreement, our_seat))
    if agreement < min_agreement:
        return None
    rows = []
    for i in range(1, compared):
        if same_choice(ours[i], theirs[i]):
            continue
        pairs = aligned_pairs(ours[i], theirs[i])
        if not pairs:
            continue
        rows.append({
            "step": i,
            "day": day_of(ours[i], theirs[i]),
            "class": classify(sequence(ours[i]), sequence(theirs[i])),
            "zero_quantity_orders": zero_quantity_orders(sequence(ours[i]), sequence(theirs[i])),
            "pairs": [{"channel": c, "slot": s, "ours": a, "theirs": b} for c, s, a, b in pairs],
        })
    return {"episode": row["episode_number"], "outcome": outcome,
            "our_seat": our_seat,
            "agreement": round(agreement, 4),
            "ledger_agreement": row["agreement_overall"],
            "reward_gap": row["gap_ours_minus_theirs"],
            "opponent": [t for t in row["teams"] if t != TEAM][0],
            "submission_id": row["submission_id"],
            "divergent_steps": len(rows), "rows": rows}


def tally(records: list[dict]) -> dict:
    by_outcome = collections.defaultdict(lambda: collections.Counter())
    pairs_by_outcome = collections.defaultdict(lambda: collections.Counter())
    sell_quantity = collections.defaultdict(lambda: collections.Counter())
    zero_orders = collections.defaultdict(collections.Counter)
    seat_local_pairs = collections.defaultdict(collections.Counter)
    for rec in records:
        by_outcome[rec["outcome"]][ "divergent_steps"] += rec["divergent_steps"]
        for row in rec["rows"]:
            by_outcome[rec["outcome"]]["class:" + row["class"]] += 1
            for pair in row["pairs"]:
                key = "%s[%d] ours=%s theirs=%s" % (pair["channel"], pair["slot"],
                                                    pair["ours"] or "-", pair["theirs"] or "-")
                if pair["channel"] in COMPARABLE_CHANNELS:
                    pairs_by_outcome[rec["outcome"]][key] += 1
                else:
                    seat_local_pairs[rec["outcome"]][key] += 1
                if pair["channel"] == "market":
                    for side, text in (("ours", pair["ours"]), ("theirs", pair["theirs"])):
                        bits = text.split("|")
                        if len(bits) >= 3 and bits[0] == "SELL":
                            try:
                                sell_quantity[rec["outcome"]]["%s %s" % (side, bits[1])] += int(float(bits[2]))
                            except ValueError:
                                pass
                if row["zero_quantity_orders"]["ours"]:
                    zero_orders[rec["outcome"]]["ours"] += row["zero_quantity_orders"]["ours"]
                if row["zero_quantity_orders"]["theirs"]:
                    zero_orders[rec["outcome"]]["theirs"] += row["zero_quantity_orders"]["theirs"]
    return {
        "divergent_step_counts_by_outcome": {k: dict(v) for k, v in by_outcome.items()},
        "top_action_pairs_by_outcome": {k: v.most_common(25) for k, v in pairs_by_outcome.items()},
        "seat_local_pairs_by_outcome": {k: v.most_common(25) for k, v in seat_local_pairs.items()},
        "market_channel_is_the_only_comparable_one": True,
        "sell_units_offered_by_outcome": {k: dict(v) for k, v in sell_quantity.items()},
        "zero_quantity_orders_by_outcome": {k: dict(v) for k, v in zero_orders.items()},
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--ledger", type=Path, required=True)
    parser.add_argument("--objects", type=Path, required=True)
    parser.add_argument("--min-agreement", type=float, default=0.90)
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)

    ledger = json.loads(args.ledger.read_text(encoding="utf-8"))
    cohort = [r for r in ledger["rows"]
              if r["agreement_overall"] >= args.min_agreement and r["recorded_outcome"] in ("W", "L")]
    by_file = {r["file"]: r for r in cohort}
    wanted = sorted(by_file)
    index = index_objects(args.objects)
    missing = [f for f in wanted if f not in index]
    print("cohort files %d, on disk %d, missing %d" % (len(wanted), len(wanted) - len(missing), len(missing)),
          flush=True)

    records, failed = [], []
    started = time.time()
    for n, name in enumerate(wanted, 1):
        if args.limit and n > args.limit:
            break
        if name not in index:
            failed.append({"file": name, "error": "not on disk"})
            continue
        try:
            episode = json.loads(index[name].read_text(encoding="utf-8"))
            rec = episode_departures(episode, by_file[name], args.min_agreement)
            if rec is None:
                failed.append({"file": name, "error": "below agreement floor on re-read"})
            else:
                records.append(rec)
        except Exception as exc:  # failure rows are recorded, never dropped
            failed.append({"file": name, "error": "%s: %s" % (type(exc).__name__, exc)})
        print("  %d/%d %s -> %s divergent=%s (%.0fs)" % (
            n, len(wanted), name,
            records[-1]["outcome"] if records else "-",
            records[-1]["divergent_steps"] if records else "-",
            time.time() - started), flush=True)

    out = {
        "kind": "clone_departure_extraction",
        "captured_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "source": " ".join(["python", str(Path(__file__).resolve())] + sys.argv[1:]),
        "min_agreement": args.min_agreement,
        "games_read": len(records),
        "games_failed": len(failed),
        "failed_rows": failed,
        "outcome_counts": dict(collections.Counter(r["outcome"] for r in records)),
        "summary": tally(records),
        "games": records,
        "caveats": [
            "Association only: both seats live in one shared market, so a step where the opponent sold "
            "more of X is not proof that selling more of X causes wins.",
            "The cohort is selected on high agreement, which by construction leaves few divergent steps; "
            "counts here bound what the outside-tape layer can explain, they do not price it.",
            "Sell quantities are what each seat OFFERED on that step, not what filled; fills are in the "
            "cash recorder, not here.",
        ],
    }
    args.out.write_bytes(json.dumps(out, indent=1, ensure_ascii=False).encode("utf-8") + b"\n")
    print("wrote", args.out, "games", len(records), "failed", len(failed))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
