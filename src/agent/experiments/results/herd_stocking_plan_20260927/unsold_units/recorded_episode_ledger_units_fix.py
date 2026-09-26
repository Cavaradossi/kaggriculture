#!/usr/bin/env python3
"""Run the per-unit cash recorder over a RECORDED public episode.

`tools/market_cash_recorder.py` already attributes every coin to the unit that moved it,
but every caller of it plays a locally generated game, where the shed and the order
queues are live. This driver feeds a recording back into the pinned engine instead: each
seat returns the action the platform recorded for it, so the engine performs all
accounting over a history it did not choose. Nothing here models a price or a fill.

Because a recording can silently fail to reproduce (different configuration, different
seed source, an action row that no longer parses), the reproduction proofs are part of
the output and are required before any number from a ledger is read as a mechanism:
the engine's terminal cash must equal the recorded reward for both seats, and the
recorder's own daily closure identity must hold for every seat-day.

Offline tooling. It reads the engine's private bookkeeping, so nothing derived from it
is a legal online input.

Usage:
  python tools/recorded_episode_ledger.py <episode.json> [--ours OnlyFarms] [--json OUT]
  python tools/recorded_episode_ledger.py --batch DIR --out census.json \
      --max-seconds 900 --checkpoint done.json [--corrupt-control]
"""
from __future__ import annotations

import argparse
import collections
import json
import pathlib
import statistics
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from kaggle_environments import make  # noqa: E402

from tools.analyze_replay import collect_ops, op_hist  # noqa: E402
from tools.market_cash_recorder import cash_summary, recording  # noqa: E402
from tools.operator_identity import is_our_team_name  # noqa: E402
from tools.replay_agent import replay_agent_from_steps  # noqa: E402
from tools.replay_io import load_episode  # noqa: E402

STEPS_PER_DAY = 24


def issue_orders(steps, seat, max_orders):
    """Market orders as the engine sees them: per step, in list order, truncated at the cap.

    The interpreter slices the action's market list to maxMarketOrdersPerTurn, so an
    eleventh command in one step is never parsed. Counting issued units therefore has to
    apply the same truncation or it measures a thing the engine never did.
    """
    issued = {}
    dropped = 0
    for index in range(1, len(steps)):
        row = steps[index]
        if seat >= len(row) or not isinstance(row[seat], dict):
            continue
        market = (row[seat].get("action") or {}).get("market") if isinstance(row[seat].get("action"), dict) else None
        rows = market if isinstance(market, list) else []
        if rows and all(isinstance(x, str) for x in rows):
            rows = [rows]
        kept = [r for r in rows if isinstance(r, list) and r]
        dropped += max(0, len(kept) - max_orders)
        for order in kept[:max_orders]:
            verb = str(order[0])
            item = str(order[1]) if len(order) > 2 else ""
            qty = order[2] if len(order) > 2 and isinstance(order[2], (int, float)) else 1
            key = (verb, item)
            hit = issued.setdefault(key, {"orders": 0, "units": 0})
            hit["orders"] += 1
            hit["units"] += int(qty)
    return issued, dropped


def replay(replay_dict, corrupt=None):
    """Re-run a recorded episode through the engine and collect the per-unit money rows."""
    steps = replay_dict["steps"]
    configuration = dict(replay_dict.get("configuration") or {})
    seed = (replay_dict.get("info") or {}).get("seed")
    if corrupt is not None:
        step, seat, item, qty = corrupt
        steps = json.loads(json.dumps(steps))
        action = steps[step][seat].get("action")
        if not isinstance(action, dict):
            raise RuntimeError("the control step carries no action dict")
        market = action.get("market")
        rows = list(market) if isinstance(market, list) else []
        rows.append(["SELL", item, qty])
        action["market"] = rows
    agents = [replay_agent_from_steps(steps, 0), replay_agent_from_steps(steps, 1)]
    start = time.perf_counter()
    with recording() as rows:
        environment = make("kaggriculture", configuration=configuration,
                           info=({"seed": seed} if seed is not None else None))
        environment.run(agents)
    return environment, list(rows), time.perf_counter() - start


def proofs(replay_dict, environment):
    recorded = [float(x) for x in replay_dict["rewards"]]
    engine = [float(s.reward or 0.0) for s in environment.state]
    names = (replay_dict.get("info") or {}).get("TeamNames") or ["seat0", "seat1"]
    steps = environment.steps
    out = {
        "steps_expected": len(replay_dict["steps"]),
        "steps_produced": len(steps),
        "statuses": [steps[-1][0].status, steps[-1][1].status] if len(steps) else [],
        "recorded_reward": recorded,
        "engine_reward": engine,
        "reward_match": [abs(recorded[i] - engine[i]) < 0.5 for i in range(2)],
        "teams": names,
    }
    out["reproduces"] = bool(all(out["reward_match"])
                             and out["steps_produced"] == out["steps_expected"]
                             and set(out["statuses"]) == {"DONE"})
    return out


def quoted_price(replay_dict, step, item):
    """The price the market was showing for this item at this turn."""
    steps = replay_dict["steps"]
    for index in (step, step + 1, step - 1):
        if not 0 <= index < len(steps):
            continue
        observation = steps[index][0].get("observation") or {}
        prices = (observation.get("market") or {}).get("prices") or {}
        if item in prices:
            return float(prices[item])
    return 0.0


def ledger(replay_dict, environment, rows):
    """Per seat: units and coins actually committed by item, refused sell attempts, issued orders.

    The recorder emits one row per unit per attempt, because the engine commits a sale a
    unit at a time. These are attempts, not units: the tapes re-issue the same sale on
    following turns and most attempts later succeed, so this field is not a loss estimate.
    CARD-SELL-ORDER-BACKLOG-20260927 established that by capping the attempts and losing
    6,346-11,200 coins per cluster doing it.
    """
    configuration = replay_dict.get("configuration") or {}
    max_orders = int(configuration.get("maxMarketOrdersPerTurn") or 10)
    per_seat = []
    for seat in (0, 1):
        sold = {}
        aborted = {}
        bought = {}
        for step, row_seat, operation, item, coins, committed in rows:
            if row_seat != seat:
                continue
            op = str(operation)
            if not committed:
                if op == "SELL":
                    hit = aborted.setdefault(str(item), {"units": 0, "coins_at_quote": 0.0})
                    hit["units"] += 1
                    hit["coins_at_quote"] += quoted_price(replay_dict, step, str(item))
                continue
            if op == "SELL":
                hit = sold.setdefault(str(item), {"units": 0, "coins": 0.0, "prices": []})
                hit["units"] += 1
                hit["coins"] += float(coins)
                hit["prices"].append(float(coins))
            else:
                key = f"{op}:{'' if item in (None, 'None') else item}"
                hit = bought.setdefault(key, {"units": 0, "coins": 0.0})
                hit["units"] += 1
                hit["coins"] += float(coins)
        issued, dropped = issue_orders(replay_dict["steps"], seat, max_orders)
        sold_units = {k: v["units"] for k, v in sold.items()}
        per_seat.append({
            "seat": seat,
            "sold": {k: {"units": v["units"], "coins": round(v["coins"]),
                         "min_price": min(v["prices"]) if v["prices"] else None,
                         "max_price": max(v["prices"]) if v["prices"] else None}
                    for k, v in sorted(sold.items())},
            "sell_refused_attempts": {item: {"units": value["units"],
                                          "coins_at_quote": round(value["coins_at_quote"])}
                                  for item, value in sorted(aborted.items())},
            "sell_refused_attempts_total": sum(value["units"] for value in aborted.values()),
            "sell_refused_coins_at_quote": round(sum(value["coins_at_quote"] for value in aborted.values())),
            "bought": {k: {"units": v["units"], "coins": round(v["coins"])}
                       for k, v in sorted(bought.items())},
            "issued": {f"{verb}:{item}": value for (verb, item), value in sorted(issued.items())},
            "issued_beyond_per_turn_cap": dropped,
            "committed_minus_issued_units": {
                item: sold_units.get(item, 0)
                - int(issued.get(("SELL", item), {"units": 0})["units"])
                for item in sorted({item for (verb, item) in issued if verb == "SELL"}
                                   | set(sold_units))},
        })
    summary = cash_summary(rows, environment.steps)
    return {"seats": per_seat, "recorder_closure": summary["checks"]}


def flows(replay_dict, environment):
    """What each seat was still holding at the end, per item.

    A first version of this function also summed the step-to-step rises of the shed count
    and reported them as production. That number is wrong and stays deleted: a turn's
    field work runs before its market phase, so goods harvested and sold inside one turn
    never appear as a rise at any step boundary. On the episode it was checked against,
    it reported 48 milk entering the shed against 96 milk actually sold. Committed units
    from the money recorder are the exact quantity; do not rebuild a production count
    from boundary differences.
    """
    steps = environment.steps
    per_seat = []
    for seat in (0, 1):
        final = {"shed": {}, "backpack": {}}
        for index in range(1, len(steps)):
            step = steps[index][seat] if seat < len(steps[index]) else {}
            private = ((step or {}).get("observation") or {}).get("private") or {}
            shed = private.get("shed") or {}
            backpack = collections.defaultdict(int)
            for pack in (private.get("inventories") or []):
                if isinstance(pack, dict):
                    for item, count in pack.items():
                        backpack[item] += int(count or 0)
            final = {"shed": dict(shed), "backpack": dict(backpack)}
        per_seat.append({
            "final_shed": {k: int(v) for k, v in sorted(shed.items()) if int(v or 0)},
            "final_backpack": {k: v for k, v in sorted(backpack.items()) if v},
            "final_shed_units": sum(int(v or 0) for v in shed.values()),
            "final_backpack_units": sum(backpack.values()),
        })
    return per_seat


def margin_split(ours, theirs):
    """Split (their cash - our cash) per item into a units term and a price term.

    Read with one episode's shared price path in mind: the units term is what they earned
    by getting more past the counter, the price term is what they earned per unit we also
    sold. The interaction term is printed rather than folded into either.
    """
    items = sorted(set(ours["sold"]) | set(theirs["sold"]))
    rows = []
    for item in items:
        ou, tu = ours["sold"].get(item, {}).get("units", 0), theirs["sold"].get(item, {}).get("units", 0)
        oc, tc = ours["sold"].get(item, {}).get("coins", 0), theirs["sold"].get(item, {}).get("coins", 0)
        opp = oc / ou if ou else 0.0
        tpp = tc / tu if tu else 0.0
        rows.append({
            "item": item, "our_units": ou, "their_units": tu,
            "our_coins": round(oc), "their_coins": round(tc),
            "our_coins_per_unit": round(opp, 1), "their_coins_per_unit": round(tpp, 1),
            "gap": round(tc - oc),
            "units_term": round((tu - ou) * opp),
            "price_term": round((tpp - opp) * ou),
            "interaction": round((tu - ou) * (tpp - opp)),
        })
    return rows


def report(replay_dict, result):
    names = (replay_dict.get("info") or {}).get("TeamNames") or ["seat0", "seat1"]
    ours = next((i for i, n in enumerate(names) if is_our_team_name(n)), 0)
    other = 1 - ours
    print(f"episode {(replay_dict.get('info') or {}).get('EpisodeId')} "
          f"seed {(replay_dict.get('info') or {}).get('seed')} {names}")
    print(f"reproduces: {result['proofs']['reproduces']}  recorded {result['proofs']['recorded_reward']} "
          f"engine {result['proofs']['engine_reward']}  steps {result['proofs']['steps_produced']} "
          f"statuses {result['proofs']['statuses']}")
    closure = result["ledger"]["recorder_closure"]
    print(f"recorder daily closure: days_checked={closure['days_checked']} "
          f"ok={closure['daily_identity_ok']} refused_orders={closure['refused_orders']} "
          f"rows={closure['rows']}")
    if not closure["daily_identity_ok"]:
        print("  failed days:", json.dumps(closure["failed_days"][:4]))
    print(f"\n{'item':<14}{'our u':>7}{'their u':>8}{'our $':>9}{'their $':>9}"
          f"{'our $/u':>9}{'their $/u':>10}{'gap':>9}{'units term':>12}{'price term':>12}")
    for row in result["margin_split"]:
        print(f"{row['item']:<14}{row['our_units']:>7}{row['their_units']:>8}"
              f"{row['our_coins']:>9}{row['their_coins']:>9}{row['our_coins_per_unit']:>9}"
              f"{row['their_coins_per_unit']:>10}{row['gap']:>9}{row['units_term']:>12}"
              f"{row['price_term']:>12}")
    for seat in (ours, other):
        s = result["ledger"]["seats"][seat]
        print(f"\nseat {seat} ({names[seat]}) sell attempts the shed could not fill, by item (the same unit is retried on later turns): {s['sell_refused_attempts']}"
              f"  total {s['sell_refused_attempts_total']} units = {s['sell_refused_coins_at_quote']} coins"
              f" at the quoted price")
        print(f"seat {seat} issued beyond the per-turn cap: {s['issued_beyond_per_turn_cap']}")
        worst = sorted(((v, k) for k, v in s["committed_minus_issued_units"].items()))[:6]
        print(f"seat {seat} committed minus issued units, most negative first: {worst}")

    print(f"\n{'held at the last step':<24}{'ours':>8}{'theirs':>8}")
    ours_flow, their_flow = result["flows"][ours], result["flows"][1 - ours]
    for key, label in (("final_shed_units", "shed units"),
                       ("final_backpack_units", "backpack units")):
        print(f"  {label:<22}{ours_flow[key]:>8}{their_flow[key]:>8}")
    held = sorted(set(ours_flow["final_shed"]) | set(their_flow["final_shed"]))
    for item in held:
        print(f"  {item:<24}{ours_flow['final_shed'].get(item, 0):>8}"
              f"{their_flow['final_shed'].get(item, 0):>8}")


def run_one(path, corrupt=None):
    replay_dict = load_episode(path)
    environment, rows, seconds = replay(replay_dict, corrupt=corrupt)
    names = (replay_dict.get("info") or {}).get("TeamNames") or ["seat0", "seat1"]
    ours = next((i for i, n in enumerate(names) if is_our_team_name(n)), 0)
    result = {
        "episode": str(path),
        "episode_id": (replay_dict.get("info") or {}).get("EpisodeId"),
        "seed": (replay_dict.get("info") or {}).get("seed"),
        "teams": names,
        "our_seat": ours,
        "seconds": round(seconds, 2),
        "control": bool(corrupt),
        "proofs": proofs(replay_dict, environment),
        "margin": float(replay_dict["rewards"][ours] - replay_dict["rewards"][1 - ours]),
        "ledger": ledger(replay_dict, environment, rows),
        "flows": flows(replay_dict, environment),
    }
    result["margin_split"] = margin_split(result["ledger"]["seats"][ours],
                                          result["ledger"]["seats"][1 - ours])
    return replay_dict, result


COLUMNS = ("SELL", "SELL MILK", "SELL WOOL", "PLACE MILK", "PLACE WOOL",
           "BUY_ANIMAL", "FEED", "CARE", "HIRE", "WATER", "HARVEST")


def verb_census(paths, ours_name):
    """Command counts per seat for a list of episodes, beside their margins.

    Committed units answer how much got sold. These counts answer how often the package
    asked for it at all, which is what separates a herd that was never bought from a herd
    that was bought, milked, and then left standing in a backpack.
    """
    print(f"{'episode':>11}{'margin':>10}{'seat':<6}{'team':<22}"
          + "".join(f"{v:>11}" for v in COLUMNS))
    for path in paths:
        replay_dict = load_episode(path)
        names = (replay_dict.get("info") or {}).get("TeamNames") or ["seat0", "seat1"]
        ours = next((i for i, n in enumerate(names) if is_our_team_name(n) or n == ours_name), 0)
        margin = float(replay_dict["rewards"][ours] - replay_dict["rewards"][1 - ours])
        episode_id = (replay_dict.get("info") or {}).get("EpisodeId")
        for seat in (ours, 1 - ours):
            verbs = []
            for index in range(1, len(replay_dict["steps"])):
                row = replay_dict["steps"][index]
                if seat >= len(row) or not isinstance(row[seat], dict):
                    continue
                verbs.extend(collect_ops(row[seat].get("action") or {}))
            full = collections.Counter(verbs)
            first = collections.Counter(v.split(" ")[0] for v in verbs)
            print(f"{episode_id:>11}{margin:>10,.0f}{('ours' if seat == ours else 'opp'):<6}"
                  f"{names[seat][:22]:<22}"
                  + "".join(f"{(full.get(c) if ' ' in c else first.get(c, 0)):>11}"
                            for c in COLUMNS))


def summarize(path):
    """Pool the per-episode decompositions. Only within-episode differences are added up.

    Every number here compares two seats that shared one price path in one recording, so
    pooling across episodes is pooling paired observations, not averaging two populations.
    """
    episodes = json.loads(path.read_text(encoding="utf-8"))["episodes"]
    read = [e for e in episodes if "proofs" in e]
    good = [e for e in read if e["proofs"]["reproduces"]]
    print(f"episodes: {len(episodes)} attempted, {len(read)} parsed, "
          f"{len(good)} reproduce their own recording, "
          f"{len(episodes) - len(read)} raised: "
          f"{[e.get('error', '')[:60] for e in episodes if 'proofs' not in e][:3]}")
    if not good:
        return 1

    margins = sorted(e["margin"] for e in good)
    print(f"margin (our seat minus the other, coins): n={len(margins)} "
          f"median={statistics.median(margins):+,.0f} mean={statistics.fmean(margins):+,.0f} "
          f"min={margins[0]:+,.0f} max={margins[-1]:+,.0f} "
          f"wins={sum(1 for m in margins if m > 0)} losses={sum(1 for m in margins if m < 0)}")

    units_terms = [sum(r["units_term"] for r in e["margin_split"]) for e in good]
    price_terms = [sum(r["price_term"] for r in e["margin_split"]) for e in good]
    inter = [sum(r["interaction"] for r in e["margin_split"]) for e in good]
    print(f"\npaired margin split, summed over items (their coins minus ours):")
    print(f"  units term  median {statistics.median(units_terms):+,.0f} mean {statistics.fmean(units_terms):+,.0f}")
    print(f"  price term  median {statistics.median(price_terms):+,.0f} mean {statistics.fmean(price_terms):+,.0f}")
    print(f"  interaction median {statistics.median(inter):+,.0f} mean {statistics.fmean(inter):+,.0f}")
    bigger = sum(1 for u, p in zip(units_terms, price_terms) if abs(u) > abs(p))
    print(f"  episodes where the units term is the larger one: {bigger}/{len(good)}")

    per_item = collections.defaultdict(lambda: [0, 0, 0, 0])
    for e in good:
        sign = 1.0 if e["margin"] < 0 else -1.0
        for row in e["margin_split"]:
            hit = per_item[row["item"]]
            hit[0] += row["gap"] * sign
            hit[1] += row["units_term"] * sign
            hit[2] += row["price_term"] * sign
            hit[3] += 1
    print(f"\nper item, averaged per episode and signed so positive means the OPPONENT gained:")
    print(f"  {'item':<14}{'gap/ep':>10}{'units/ep':>10}{'price/ep':>10}{'eps':>6}")
    for item, (gap, ut, pt, n) in sorted(per_item.items(), key=lambda kv: -kv[1][0]):
        print(f"  {item:<14}{gap / n:>10,.0f}{ut / n:>10,.0f}{pt / n:>10,.0f}{n:>6}")

    refused = collections.defaultdict(lambda: [0, 0])
    buy_blocked = collections.defaultdict(lambda: [0, 0])
    for e in good:
        for seat, s in enumerate(e["ledger"]["seats"]):
            for item, value in s["sell_refused_attempts"].items():
                count = value["units"]
                refused[item][seat] += count
            for key, value in s["issued"].items():
                if key.startswith("SELL:"):
                    continue
                got = s["bought"].get(key, {"units": 0})["units"]
                buy_blocked[key][seat] += value["units"] - got
    n = len(good)
    print("\nhow much of an episode's item-gap sits in its single largest item, and the same cut")
    print("restricted to the episodes our seat lost. Conditioning on the outcome is descriptive:")
    print("a loss is a difference that happened, not a state the package was in beforehand.")
    shares = []
    for e in good:
        gaps = [abs(r["gap"]) for r in e["margin_split"]]
        total = sum(gaps)
        shares.append(max(gaps) / total if total else 0.0)
    print(f"  largest-item share of the summed item gaps: median {statistics.median(shares):.2f} "
          f"mean {statistics.fmean(shares):.2f}")
    for label, subset in (("all", good),
                          ("our losses", [e for e in good if e["margin"] < 0]),
                          ("losses over 5k", [e for e in good if e["margin"] < -5000]),
                          ("our wins", [e for e in good if e["margin"] > 0])):
        if not subset:
            continue
        ut = [sum(r["units_term"] for r in e["margin_split"]) for e in subset]
        pt = [sum(r["price_term"] for r in e["margin_split"]) for e in subset]
        gap = [sum(r["gap"] for r in e["margin_split"]) for e in subset]
        price_bigger = sum(1 for u, p in zip(ut, pt) if abs(p) > abs(u))
        print(f"  {label:<16} n={len(subset):>3} item-gap median {statistics.median(gap):>+8,.0f} "
              f"units median {statistics.median(ut):>+8,.0f} price median {statistics.median(pt):>+8,.0f} "
              f"price dominates in {price_bigger}/{len(subset)}")
    tail = [e for e in good if e["margin"] < -5000]
    if tail:
        print(f"\nthe {len(tail)} episodes our seat lost by more than 5,000: which item carries "
              f"each one, and how it splits")
        print(f"  {'episode':>11}{'margin':>10}{'largest item':>14}{'its gap':>10}"
              f"{'units term':>11}{'price term':>11}{'our u':>7}{'their u':>8}"
              f"{'our $/u':>9}{'their $/u':>10}")
        pooled = collections.defaultdict(lambda: [0, 0, 0, 0, 0])
        for e in sorted(tail, key=lambda x: x["margin"]):
            r = max(e["margin_split"], key=lambda x: x["gap"])
            it = r["item"]
            pooled[it][0] += r["gap"]; pooled[it][1] += r["units_term"]
            pooled[it][2] += r["price_term"]; pooled[it][3] += r["our_units"]; pooled[it][4] += r["their_units"]
            print(f"  {e['episode_id']:>11}{e['margin']:>10,.0f}{it:>14}{r['gap']:>10,}"
                  f"{r['units_term']:>11,}{r['price_term']:>11,}{r['our_units']:>7}"
                  f"{r['their_units']:>8}{r['our_coins_per_unit']:>9.1f}{r['their_coins_per_unit']:>10.1f}")
        print("  pooled over the tail:")
        for it, (g, u, p, ou, tu) in sorted(pooled.items(), key=lambda kv: -kv[1][0]):
            print(f"    {it:<12} gap {g:>9,}  units term {u:>9,}  price term {p:>8,}  "
                  f"our units {ou:>6,}  their units {tu:>6,}")
        allg = sum(r["gap"] for e in tail for r in e["margin_split"])
        allu = sum(r["units_term"] for e in tail for r in e["margin_split"])
        allp = sum(r["price_term"] for e in tail for r in e["margin_split"])
        print(f"    every item in the tail: gap {allg:,} = units {allu:,} + price {allp:,} "
              f"+ interaction {allg - allu - allp:,}")
        wins = [e for e in good if e["margin"] > 5000]
        if wins:
            wu = sum(r["units_term"] for e in wins for r in e["margin_split"])
            wp = sum(r["price_term"] for e in wins for r in e["margin_split"])
            print(f"    the same cut on the {len(wins)} wins over 5,000, for symmetry: "
                  f"units {wu:,}  price {wp:,} (negative means we gained)")

    print("\nsell orders whose first unit was refused (orders per episode):")
    print(f"  {'item':<16}{'ours':>8}{'theirs':>8}")
    for item, (a, b) in sorted(refused.items(), key=lambda kv: -(kv[1][0] + kv[1][1]))[:8]:
        print(f"  {item:<16}{a / n:>8.1f}{b / n:>8.1f}")
    print("\nbuy units issued but never committed (units per episode):")
    print(f"  {'order':<24}{'ours':>8}{'theirs':>8}")
    for key, (a, b) in sorted(buy_blocked.items(), key=lambda kv: -(kv[1][0] + kv[1][1]))[:8]:
        print(f"  {key:<24}{a / n:>8.1f}{b / n:>8.1f}")
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("episode", nargs="?", type=pathlib.Path,
                    help="one recorded episode; omit when using --summarize")
    ap.add_argument("--json", type=pathlib.Path, help="write this episode's ledger here")
    ap.add_argument("--batch", type=pathlib.Path, help="directory of recorded episodes to read")
    ap.add_argument("--out", type=pathlib.Path)
    ap.add_argument("--checkpoint", type=pathlib.Path,
                    help="episode ids already read; rewritten after every episode")
    ap.add_argument("--max-seconds", type=float, default=1800.0)
    ap.add_argument("--summarize", type=pathlib.Path,
                    help="print the pooled report for a census written by --batch and exit")
    ap.add_argument("--verbs", type=pathlib.Path, nargs="+",
                    help="print field-verb counts beside margins for these episode files")
    ap.add_argument("--corrupt-step", type=int, default=None,
                    help="known-answer control: append a SELL to this step for --corrupt-seat")
    ap.add_argument("--corrupt-seat", type=int, default=0)
    ap.add_argument("--corrupt-item", default="MILK")
    ap.add_argument("--corrupt-qty", type=int, default=40)
    args = ap.parse_args()

    if args.summarize:
        return summarize(args.summarize)
    if args.verbs:
        verb_census(args.verbs, "OnlyFarms")
        return 0

    corrupt = None
    if args.corrupt_step is not None:
        corrupt = (args.corrupt_step, args.corrupt_seat, args.corrupt_item, args.corrupt_qty)

    if args.batch:
        return batch(args, corrupt)
    if not args.episode:
        raise SystemExit("give one episode file or --batch DIRECTORY")

    replay_dict, result = run_one(args.episode, corrupt=corrupt)
    report(replay_dict, result)
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"\nwrote {args.json}")
    return 0 if result["proofs"]["reproduces"] ^ bool(corrupt) else 1


def batch(args, corrupt):
    files = sorted(p for p in args.batch.rglob("*") if p.suffix in (".json", ".gz"))
    done = []
    if args.checkpoint and args.checkpoint.exists():
        done = json.loads(args.checkpoint.read_text(encoding="utf-8")).get("done", [])
    todo = [f for f in files if str(f) not in set(done)]
    results = []
    if args.out and args.out.exists():
        results = json.loads(args.out.read_text(encoding="utf-8")).get("episodes", [])
    start = time.perf_counter()
    for path in todo:
        try:
            _, result = run_one(path, corrupt=corrupt)
        except Exception as error:  # a replay that cannot be reproduced is a finding, not a crash
            result = {"episode": str(path), "error": f"{type(error).__name__}: {error}"}
        results.append(result)
        done.append(str(path))
        print(f"[{len(done)}/{len(files)}] {path.name} margin="
              f"{result.get('margin', float('nan')):+,.0f} reproduces="
              f"{(result.get('proofs') or {}).get('reproduces')} "
              f"err={result.get('error', '')} elapsed={time.perf_counter() - start:.0f}s",
              flush=True)
        if args.out:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(json.dumps({"episodes": results}, ensure_ascii=False),
                                encoding="utf-8")
        if args.checkpoint:
            args.checkpoint.write_text(json.dumps({"done": done}), encoding="utf-8")
        if time.perf_counter() - start > args.max_seconds:
            print("budget reached; rerun with the same checkpoint to continue", flush=True)
            break
    return 0


if __name__ == "__main__":
    sys.exit(main())
