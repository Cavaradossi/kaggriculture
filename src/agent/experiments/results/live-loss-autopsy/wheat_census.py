#!/usr/bin/env python3
"""Per-game wheat-trade census over our own recorded public episodes.

Why this exists: the ledger autopsy of episode 115106761 found a 286-coin loss where every purchase
line except `BUY_PRODUCT:WHEAT` was identical to the coin (animals, land, three seed types, hire all
differed by 0), and the wheat buy line alone accounted for 1,202 coins - we paid 42.03 per unit while
the opponent paid 41.31. One game cannot say whether that is a systematic price path or noise, so this
script reads the same per-unit recorder over every cached episode of the two submissions currently in
the latest-two slots and reports, per game, the wheat buy/sell units, coins and unit price for both
seats.

Two guards are part of the output, not optional:
1. an identity check - start 3000 + total sales + total buys must equal the recorded reward for each
   seat, and it must be exact; a game whose identity does not close is written as a failed row rather
   than dropped;
2. a known-answer control - the two episodes already committed as autopsies must reproduce their
   committed numbers exactly, otherwise this script's in-process path differs from the tool's own.

Planning census only: no control arm, no seed band, no paired design, so nothing here can open or
close an axis. It answers one question - in which direction does our wheat purchase price move across
our own games.
"""
from __future__ import annotations

import argparse
import ast
import datetime
import io
import json
import pathlib
import statistics
import sys

ROOT = pathlib.Path(__file__).resolve().parents[5]
if not (ROOT / "tools" / "oss_ladder.py").exists():
    raise SystemExit("not the repository root, refusing to run from %s" % ROOT)
sys.path.insert(0, str(ROOT / "tools"))

import recorded_episode_ledger as ledger_tool

STARTING_CASH = 3000.0
COMMITTED = {
    "115106761": ROOT / "src/agent/experiments/results/live-loss-autopsy/episode_115106761.json",
    "115093583": ROOT / "src/agent/experiments/results/live-loss-autopsy/episode_115093583.json",
}


def cached_episodes(state_path, submissions):
    state = json.load(io.open(state_path, encoding="utf-8"))
    items = state["items"]
    items = list(items.values()) if isinstance(items, dict) else items
    path_of = {}
    for item in items:
        if item.get("kind") != "replay":
            continue
        files = item.get("files")
        if isinstance(files, str):
            files = ast.literal_eval(files)
        path_of[str(item["episode_id"])] = str(pathlib.Path(state_path).parent / files[0]["path"])
    own = state.get("own_results") or {}
    rows = []
    for submission in submissions:
        for episode_id in (own.get(submission) or {}):
            if str(episode_id) in path_of:
                rows.append((submission, str(episode_id), path_of[str(episode_id)]))
    return rows


def trade_line(result):
    """Wheat buy/sell for both seats, plus the per-seat identity residual."""
    seats = {seat["seat"]: seat for seat in result["ledger"]["seats"]}
    out = {}
    for index, seat in seats.items():
        buy = seat["bought"].get("BUY_PRODUCT:WHEAT", {"units": 0, "coins": 0.0})
        sell = seat["sold"].get("WHEAT", {"units": 0, "coins": 0.0})
        sales_total = sum(v["coins"] for v in seat["sold"].values())
        buys_total = sum(v["coins"] for v in seat["bought"].values())
        expected = STARTING_CASH + sales_total + buys_total
        recorded = result["proofs"]["engine_reward"][index]
        out[index] = {
            "buy_units": buy["units"], "buy_coins": buy["coins"],
            "buy_price_per_unit": round(-buy["coins"] / buy["units"], 4) if buy["units"] else None,
            "sell_units": sell["units"], "sell_coins": sell["coins"],
            "sell_price_per_unit": round(sell["coins"] / sell["units"], 4) if sell["units"] else None,
            "wheat_line_net": round(sell["coins"] + buy["coins"], 1),
            "identity_residual": round(recorded - expected, 3),
            "terminal_cash": recorded,
        }
    return out


def known_answer_control():
    checks = {}
    for episode_id, path in COMMITTED.items():
        if not path.is_file():
            checks[episode_id] = "committed artifact missing"
            continue
        committed = json.load(io.open(path, encoding="utf-8"))
        try:
            _, result = ledger_tool.run_one(committed["episode"])
        except Exception as error:  # a control that cannot run is a failure, not a skip
            checks[episode_id] = "raised %s" % type(error).__name__
            continue
        lines = trade_line(result)
        ours, theirs = lines[result["our_seat"]], lines[1 - result["our_seat"]]
        committed_ours = [s for s in committed["ledger"]["seats"] if s["seat"] == result["our_seat"]][0]
        buy = committed_ours["bought"].get("BUY_PRODUCT:WHEAT", {"units": 0, "coins": 0.0})
        agree = (buy["units"] == ours["buy_units"] and abs(buy["coins"] - ours["buy_coins"]) < 0.01
                 and abs(result["margin"] - committed["margin"]) < 0.01)
        checks[episode_id] = "matches" if agree else "MISMATCH: %s vs %s" % (
            {"units": ours["buy_units"], "coins": ours["buy_coins"], "margin": result["margin"]},
            {"units": buy["units"], "coins": buy["coins"], "margin": committed["margin"]})
    return checks


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--state", default="D:/project/kaggriculture/.research/competition-observer/state.json")
    parser.add_argument("--submissions", nargs="+", default=["56662072", "56646184"])
    parser.add_argument("--max-seconds", type=float, default=600.0)
    parser.add_argument("--out", default=str(ROOT / "src/agent/experiments/results/live-loss-autopsy/wheat_census.json"))
    parser.add_argument("--checkpoint", default=str(ROOT / ".scratch/wheat_census_done.json"))
    args = parser.parse_args()

    started = datetime.datetime.now(datetime.timezone.utc)
    control = known_answer_control()
    print("known-answer control:", json.dumps(control), flush=True)
    if not all(v == "matches" for v in control.values()):
        raise SystemExit("known-answer control did not reproduce the committed autopsies; "
                         "the in-process path is not the same instrument, refusing to emit numbers")

    done = set(json.loads(pathlib.Path(args.checkpoint).read_text(encoding="utf-8"))) if pathlib.Path(args.checkpoint).is_file() else set()
    rows, failures = [], []
    queue = cached_episodes(pathlib.Path(args.state), args.submissions)
    print("%d episodes queued, %d already read" % (len(queue), len(done)), flush=True)
    for submission, episode_id, path in queue:
        if episode_id in done:
            continue
        if (datetime.datetime.now(datetime.timezone.utc) - started).total_seconds() > args.max_seconds:
            print("time box reached, stopping; rerun to continue from the checkpoint", flush=True)
            break
        try:
            _, result = ledger_tool.run_one(pathlib.Path(path))
            lines = trade_line(result)
            ours, theirs = lines[result["our_seat"]], lines[1 - result["our_seat"]]
            row = {"submission": submission, "episode_id": episode_id,
                   "opponent": result["teams"][1 - result["our_seat"]],
                   "our_seat": result["our_seat"], "margin_ours_minus_theirs": result["margin"],
                   "reproduces": result["proofs"]["reproduces"],
                   "identity_residual_ours": ours["identity_residual"],
                   "identity_residual_theirs": theirs["identity_residual"],
                   "our_wheat_buy_units": ours["buy_units"], "their_wheat_buy_units": theirs["buy_units"],
                   "our_wheat_buy_price": ours["buy_price_per_unit"], "their_wheat_buy_price": theirs["buy_price_per_unit"],
                   "wheat_buy_price_gap_their_minus_our": (None if ours["buy_price_per_unit"] is None
                                                           or theirs["buy_price_per_unit"] is None else
                                                           round(theirs["buy_price_per_unit"] - ours["buy_price_per_unit"], 4)),
                   "wheat_buy_coin_gap_their_minus_our": round(-(theirs["buy_coins"] - ours["buy_coins"]), 1),
                   "our_wheat_line_net": ours["wheat_line_net"], "their_wheat_line_net": theirs["wheat_line_net"],
                   "our_terminal_cash": ours["terminal_cash"], "their_terminal_cash": theirs["terminal_cash"]}
        except Exception as error:
            failures.append({"episode_id": episode_id, "error": "%s: %s" % (type(error).__name__, str(error)[:200])})
            continue
        if not row["reproduces"]:
            failures.append({"episode_id": episode_id, "error": "recording did not reproduce"})
            continue
        if abs(row["identity_residual_ours"]) > 0.001 or abs(row["identity_residual_theirs"]) > 0.001:
            failures.append({"episode_id": episode_id, "error": "identity residual nonzero",
                             "ours": row["identity_residual_ours"], "theirs": row["identity_residual_theirs"]})
            continue
        rows.append(row)
        done.add(episode_id)
        pathlib.Path(args.checkpoint).write_text(json.dumps(sorted(done)), encoding="utf-8")
        print("  %-9s seat %d margin %+8.0f | wheat buy %5d @ %-7s vs %5d @ %-7s | line net ours %+8.0f theirs %+8.0f"
              % (submission, row["our_seat"], row["margin_ours_minus_theirs"], row["our_wheat_buy_units"],
                 row["our_wheat_buy_price"], row["their_wheat_buy_units"], row["their_wheat_buy_price"],
                 row["our_wheat_line_net"], row["their_wheat_line_net"]), flush=True)

    gaps = [r["wheat_buy_price_gap_their_minus_our"] for r in rows if r["wheat_buy_price_gap_their_minus_our"] is not None]
    coin_gaps = [r["wheat_buy_coin_gap_their_minus_our"] for r in rows]
    document = {
        "kind": "live-slot-wheat-purchase-price-census",
        "captured_at": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source": " ".join([sys.executable, "src/agent/experiments/results/live-loss-autopsy/wheat_census.py"]
                           + sys.argv[1:]),
        "known_answer_control": control,
        "games_read": len(rows), "games_failed": len(failures),
        "failure_rows": failures,
        "price_gap_their_minus_our_coins_per_unit": {
            "n": len(gaps), "mean": round(statistics.mean(gaps), 4) if gaps else None,
            "median": round(statistics.median(gaps), 4) if gaps else None,
            "games_our_price_is_higher": sum(1 for g in gaps if g < 0),
            "games_their_price_is_higher": sum(1 for g in gaps if g > 0),
            "min": min(gaps) if gaps else None, "max": max(gaps) if gaps else None},
        "coin_gap_their_minus_our_on_wheat_buys": {
            "mean": round(statistics.mean(coin_gaps), 1) if coin_gaps else None,
            "median": round(statistics.median(coin_gaps), 1) if coin_gaps else None,
            "games_where_we_spent_more": sum(1 for g in coin_gaps if g < 0)},
        "rows": rows,
        "caveats": [
            "no control arm and no seed band: this is a per-game description of our own recorded games, "
            "not a paired comparison; opponent strength and the price path vary together with the outcome",
            "identity check is exact per seat (start 3000 + sales + buys == recorded terminal cash); "
            "games that fail it are written to failure_rows rather than dropped",
            "planning census only: it cannot open or close an axis, and it is UNREGISTERED_POSTHOC with "
            "respect to the 4.50 brief whose registered readings were about win rate by opponent bucket",
        ],
    }
    pathlib.Path(args.out).write_text(json.dumps(document, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print("read %d games, %d failed; price gap mean %s median %s; we paid more in %d of %d"
          % (len(rows), len(failures), document["price_gap_their_minus_our_coins_per_unit"]["mean"],
             document["price_gap_their_minus_our_coins_per_unit"]["median"],
             document["coin_gap_their_minus_our_on_wheat_buys"]["games_where_we_spent_more"], len(coin_gaps)))
    print("wrote", args.out)


if __name__ == "__main__":
    main()
