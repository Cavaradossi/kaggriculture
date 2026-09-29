"""Filled (engine-committed) sell volumes per seat, winner versus loser, with the two normalizations.

Why this exists: `tools/holding_and_lot_size.py` counts *posted* order units. A lot that is re-posted every
turn until it fills is counted every turn, so it measures behaviour, not outcome. Any claim of the shape
"our seasons end by liquidating X" must be read on units the engine actually committed, and it must be read
in the right unit: total coins per game for one item mixes up "sold more" with "sold dearer". This emits
units per game, realized coins per unit, and each item's share of all units sold, for both seats.

0 new engine decisions: each recorded action stream is replayed through the pinned environment and the game
is refused if the reproduction does not match the recorded rewards.

Usage:
    python tools/filled_sell_volumes.py --episode-list FILE --pool own --out PATH [--workspace ROOT]

`--episode-list` holds one replay JSON per line (absolute paths; blank lines ignored).
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys
from collections import Counter


def per_item(units, coins, games, other=None):
    """Per item: units and coins per game, the realized price per unit, and share of all units.

    `other` is the opposite seat's counter; items only it sold still get a row here, with a null price, so a
    reader cannot mistake "absent" for "sold at zero".
    """
    out = {}
    total_units = sum(units.values())
    for item in sorted(set(units) | set(coins) | set(other or ())):
        u = units.get(item, 0)
        c = coins.get(item, 0.0)
        per_game_units = u / games if games else 0.0
        per_game_coins = c / games if games else 0.0
        out[item] = {
            "units_per_game": round(per_game_units, 1),
            "coins_per_game": round(per_game_coins, 1),
            "unit_price": round(c / u, 2) if u else None,
            "units_share": round(u / total_units, 4) if total_units else None,
        }
    return out


def total(units, coins, games):
    """The same four numbers over every item, so the per-item shares can be checked against it."""
    u = sum(units.values())
    c = sum(coins.values())
    return {
        "units_per_game": round(u / games if games else 0.0, 1),
        "coins_per_game": round(c / games if games else 0.0, 1),
        "unit_price": round(c / u, 2) if u else None,
        "units_share": 1.0,
    }


def net_flow(sold_coins, bought_coins, terminal_cash, games):
    """Sales, purchases, their difference and the recorded terminal cash, all per game.

    `implied_start_cash_per_game` is the control: the engine gives both seats the same opening cash, so
    when this reads 3000 the ledger and the recorded rewards are closing on the same money. When it does
    not, one of the two is being read wrong and nothing in this document may be cited.
    """
    sales = sold_coins / games if games else None
    buys = bought_coins / games if games else None
    net = (sold_coins - bought_coins) / games if games else None
    cash = terminal_cash / games if (games and terminal_cash is not None) else None
    return {
        "sales_coins_per_game": round(sales, 1) if sales is not None else None,
        "buy_coins_per_game": round(buys, 1) if buys is not None else None,
        "net_market_coins_per_game": round(net, 1) if net is not None else None,
        "terminal_cash_per_game": round(cash, 1) if cash is not None else None,
        "implied_start_cash_per_game": round(cash - net, 1) if (cash is not None and net is not None) else None,
    }


def _blank_bucket():
    return {"sold_units": Counter(), "sold_coins": Counter(),
            "bought_units": Counter(), "bought_coins": Counter()}


#: The cash tool's windows stop at the day-30 boundary, so day 30's own orders would fall out of the
#: census. This closing window keeps them; day 31 does not exist and the label says so.
CLOSING_WINDOWS = [(30, 31)]


def bucketize(rows, day_of_step, seat, windows):
    """One seat's committed money rows, grouped by the season-day window each row fell in.

    `day_of_step` maps a step index to a 1-based season day as recorded in the replay itself. Windows are
    boundary pairs sharing `episode_cash_trajectory.WINDOWS`, so a row taken on day 9 belongs to the window
    that ends on day 15 - the same convention as the cash table these counts have to be read against.
    A row whose day matches no window lands in `unassigned` instead of disappearing.
    """
    out = {"unassigned": _blank_bucket()}
    for lo, hi in windows:
        out["day%d->day%d" % (lo, hi)] = _blank_bucket()
    for step, row_seat, operation, item, coins, committed in rows:
        if row_seat != seat or not committed:
            continue
        day = day_of_step.get(step)
        label = "unassigned"
        if day is not None:
            for lo, hi in windows:
                if lo <= day < hi:
                    label = "day%d->day%d" % (lo, hi)
                    break
        bucket = out[label]
        if str(operation) == "SELL":
            bucket["sold_units"][str(item)] += 1
            bucket["sold_coins"][str(item)] += float(coins)
        else:
            key = "%s:%s" % (operation, "" if item in (None, "None") else item)
            bucket["bought_units"][key] += 1
            # Spend, not the recorder's negative delta: see the contract test on the purchase sign.
            bucket["bought_coins"][key] += -float(coins)
    return out


def document(pool, games, winner_units, winner_coins, loser_units, loser_coins, refused,
             winner_bought=None, winner_bought_coins=None, loser_bought=None, loser_bought_coins=None,
             winner_cash=None, loser_cash=None):
    return {
        "kind": "filled-sell-volumes-by-outcome",
        "pool": pool,
        "games_used": games,
        "games_refused": refused,
        "winner": per_item(winner_units, winner_coins, games, loser_units),
        "loser": per_item(loser_units, loser_coins, games, winner_units),
        "winner_total": total(winner_units, winner_coins, games),
        "loser_total": total(loser_units, loser_coins, games),
        "winner_bought": per_item(winner_bought or Counter(), winner_bought_coins or Counter(), games,
                                  loser_bought),
        "loser_bought": per_item(loser_bought or Counter(), loser_bought_coins or Counter(), games,
                                 winner_bought),
        "winner_flow": net_flow(sum(winner_coins.values()), sum((winner_bought_coins or {}).values()),
                                winner_cash, games),
        "loser_flow": net_flow(sum(loser_coins.values()), sum((loser_bought_coins or {}).values()),
                               loser_cash, games),
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--episode-list", required=True)
    parser.add_argument("--pool", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--workspace", default=None,
                        help="repository root to import the ledger from (a linked worktree has no venv)")
    args = parser.parse_args(argv)

    root = pathlib.Path(args.workspace or pathlib.Path(__file__).resolve().parents[1])
    sys.path.insert(0, str(root))
    sys.path.insert(0, str(root / "tools"))
    import recorded_episode_ledger as led
    from episode_cash_trajectory import WINDOWS

    paths = [line.strip() for line in open(args.episode_list, encoding="utf-8") if line.strip()]
    keys = ("winner_sold_units", "winner_sold_coins", "loser_sold_units", "loser_sold_coins",
            "winner_bought_units", "winner_bought_coins", "loser_bought_units", "loser_bought_coins")
    counters = {key: Counter() for key in keys}
    windows = list(WINDOWS) + list(CLOSING_WINDOWS)
    labels = ["unassigned"] + ["day%d->day%d" % w for w in windows]
    windowed = {seat: {label: _blank_bucket() for label in labels} for seat in ("winner", "loser")}
    cash = {"winner": 0.0, "loser": 0.0}
    opening = {"winner": 0.0, "loser": 0.0}
    used, refused = 0, []
    for path in paths:
        try:
            replay_dict = led.load_episode(path)
            environment, rows, _seconds = led.replay(replay_dict)
            proofs = led.proofs(replay_dict, environment)
        except Exception as error:
            refused.append({"file": path, "error": "%s: %s" % (type(error).__name__, str(error)[:160])})
            continue
        if not proofs.get("reproduces", True):
            refused.append({"file": path, "error": "replay does not reproduce the recorded rewards"})
            continue
        # The season day comes from the replay's own recorded field, so a window label means the same
        # thing here as it does in the cash table.
        day_of_step = {}
        for index, step in enumerate(replay_dict["steps"]):
            day = (step[0].get("observation") or {}).get("day")
            if day is not None:
                day_of_step[index] = int(day) + 1
        rewards = replay_dict["rewards"]
        win_seat = 0 if rewards[0] >= rewards[1] else 1
        for seat, index in (("winner", win_seat), ("loser", 1 - win_seat)):
            cash[seat] += float(rewards[index])
            opening[seat] += float((replay_dict["steps"][0][index].get("observation") or {})
                                   ["farms"][index]["money"])
            season = bucketize(rows, day_of_step, index, [(1, 31)])["day1->day31"]
            counters[f"{seat}_sold_units"].update(season["sold_units"])
            counters[f"{seat}_sold_coins"].update(season["sold_coins"])
            counters[f"{seat}_bought_units"].update(season["bought_units"])
            counters[f"{seat}_bought_coins"].update(season["bought_coins"])
            for label, bucket in bucketize(rows, day_of_step, index, windows).items():
                for flow in bucket:
                    windowed[seat][label][flow].update(bucket[flow])
        used += 1
        print("  %s/%d %-24s %s" % (used, len(paths), pathlib.Path(path).name[-24:], proofs["teams"]),
              flush=True)

    out = document(args.pool, used,
                   counters["winner_sold_units"], counters["winner_sold_coins"],
                   counters["loser_sold_units"], counters["loser_sold_coins"], refused,
                   winner_bought=counters["winner_bought_units"],
                   winner_bought_coins=counters["winner_bought_coins"],
                   loser_bought=counters["loser_bought_units"],
                   loser_bought_coins=counters["loser_bought_coins"],
                   winner_cash=cash["winner"], loser_cash=cash["loser"])
    for seat in ("winner", "loser"):
        out[seat + "_windows"] = {
            label: {"sold": per_item(bucket["sold_units"], bucket["sold_coins"], used),
                    "sold_total": total(bucket["sold_units"], bucket["sold_coins"], used),
                    "bought": per_item(bucket["bought_units"], bucket["bought_coins"], used),
                    "bought_total": total(bucket["bought_units"], bucket["bought_coins"], used)}
            for label, bucket in sorted(windowed[seat].items())}
    # Identity control, and a hard stop: `implied_start` is what the sales, the spend and the recorded
    # reward say the opening cash must have been. It has to equal the opening the replay actually shows.
    # If it does not, either the ledger or the rewards are being read wrong and nothing in this file may
    # be cited, so the run fails rather than publishing a plausible-looking table.
    failed = []
    for seat in ("winner", "loser"):
        implied = out[seat + "_flow"]["implied_start_cash_per_game"]
        recorded = round(opening[seat] / used, 1) if used else None
        out[seat + "_flow"]["opening_cash_per_game_recorded"] = recorded
        if implied is None or recorded is None or abs(implied - recorded) > 1.0:
            failed.append("%s: implied %s versus recorded opening %s" % (seat, implied, recorded))
    out["identity_holds"] = not failed
    destination = pathlib.Path(args.out)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(args.pool, "games", used, "refused", len(refused), "identity",
          "OK" if not failed else "FAIL " + "; ".join(failed), "->", destination)
    for seat in ("winner", "loser"):
        print(" %s sold total/game: %s" % (seat, out[seat + "_total"]))
        print(" %s flow: %s" % (seat, out[seat + "_flow"]))
        for label, block in out[seat + "_windows"].items():
            print("   %-12s sold %8.1f u / %9.1f c   spent %7.1f u / %9.1f c" % (
                label, block["sold_total"]["units_per_game"], block["sold_total"]["coins_per_game"],
                block["bought_total"]["units_per_game"], block["bought_total"]["coins_per_game"]))
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
