"""G0 of CARD-TOP-TEAM-ORDER-SCHEDULE-GAP-20260925: who orders what, and where we are silent.

Their side comes from the 47 audited third-party-vs-third-party replays (both seats genuine,
terminal cash reproducible under the pinned engine). Our side is the frozen production entry
played on the registered band.

Coin scale is deliberately bounded. Quoted price times quantity is used only as a relative
weight, because prices move inside a step and one quoted bundle can print an absurd number;
the coins attributed to a class are normalised so that all SELL classes together sum to the
recorded inflow of that season and all purchase classes to its recorded outflow. HIRE and
BUY_LAND use the engine's own deterministic prices.
"""
from __future__ import annotations

import argparse, collections, datetime, glob, json, os, sys

os.environ.setdefault("PYTHONHASHSEED", "0")
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)

STORE = r"D:/project/kaggriculture/.research/competition-observer/objects"
AUDIT = os.path.join(ROOT, "src/agent/experiments/results/top_team_order_schedule_gap_20260925",
                     "transplanted_g0b_replay_audit.json")
OUT = os.path.join(ROOT, "src/agent/experiments/results/top_team_order_schedule_gap_20260925",
                   "G0_order_schedule_diff.json")
PAYLOADS = r"D:/project/kaggriculture/.research/oss_reproduce_20260921/payloads"
OUR_ENTRY = os.path.join(ROOT, "main.py")
OUR_SEEDS = list(range(6800, 6816))
EXAMINERS = {"2536d41ed5a0": os.path.join(PAYLOADS, "2536d41ed5a0.py"),
             "80b97ae30c0f": os.path.join(PAYLOADS, "80b97ae30c0f.py")}
ENGINE_TAGS = {"INVALID", "NOOP", "IGNORED"}
BANDS = [(0, 9), (10, 19), (20, 29)]
BUY_VERBS = {"BUY_SEED", "BUY_PRODUCT", "BUY_ANIMAL"}
FIXED_VERBS = {"HIRE", "BUY_LAND"}
ORDER_VERBS = {"SELL"} | BUY_VERBS | FIXED_VERBS


def band_of(day):
    for i, (lo, hi) in enumerate(BANDS):
        if lo <= day <= hi:
            return "day%d" % (i * 10)
    return "day?"


def fib(n):
    a, b = 1, 1
    for _ in range(int(n)):
        a, b = b, a + b
    return a


def price_of(obs, item):
    try:
        return float((obs.get("market") or {}).get("prices", {}).get(item, 0))
    except (TypeError, ValueError):
        return 0.0


def fixed_cost(obs, verb):
    """HIRE is the engine Fibonacci price in hires_today; land doubles 1k/2k/4k."""
    try:
        farm = obs["farms"][obs.get("player", 0)]
    except (KeyError, TypeError, IndexError):
        return 0.0
    if verb == "HIRE":
        return float(fib(farm.get("hires_today", 0)))
    return float(1000.0 * (2 ** max(0, len(farm.get("unlocked_quadrants") or ["NW"]) - 1)))


def new_acc():
    return {"seasons": 0, "orders": collections.Counter(), "units": collections.Counter(),
            "coins": collections.Counter(), "gain": 0.0, "spend": 0.0,
            "rejected_tags": collections.Counter(), "tagged_examples": []}


def record_side(acc, steps, seats):
    """One measured side over the given seat indices; pairing follows tools/replay_agent.py."""
    for seat in seats:
        units, weight, orders = collections.Counter(), collections.Counter(), collections.Counter()
        money_prev, gain, spend = None, 0.0, 0.0
        for t in range(len(steps) - 1):
            row, nxt = steps[t], steps[t + 1]
            if len(row) <= seat or len(nxt) <= seat:
                continue
            obs = row[seat].get("observation")
            act = nxt[seat].get("action")
            if not isinstance(obs, dict) or "farms" not in obs:
                continue
            try:
                money = float(obs["farms"][obs.get("player", seat)]["money"])
            except (KeyError, TypeError, ValueError):
                continue
            if money_prev is not None:
                delta = money - money_prev
                gain += max(delta, 0.0)
                spend += max(-delta, 0.0)
            money_prev = money
            if not isinstance(act, dict):
                continue
            day = obs.get("day") or 0
            for slot in (act.get("market") or []):
                if not (isinstance(slot, list) and slot and isinstance(slot[0], str)):
                    continue
                verb = slot[0]
                if verb in ENGINE_TAGS:
                    acc["rejected_tags"][verb] += 1
                    if len(acc["tagged_examples"]) < 6:
                        acc["tagged_examples"].append(json.dumps(slot)[:120])
                    continue
                if verb not in ORDER_VERBS:
                    orders["other:" + verb] += 1
                    continue
                item = str(slot[1]) if len(slot) > 1 else "-"
                qty = slot[2] if len(slot) > 2 and isinstance(slot[2], (int, float)) else 1
                cls = "%s:%s:%s" % (verb, "-" if verb in FIXED_VERBS else item, band_of(day))
                orders[cls] += 1
                if verb in FIXED_VERBS:
                    weight[cls] += fixed_cost(obs, verb)
                    units[cls] += 1
                else:
                    weight[cls] += float(qty) * max(price_of(obs, item), 0.0)
                    units[cls] += float(qty)
        sell_weight = sum(w for c, w in weight.items() if c.startswith("SELL"))
        buy_weight = sum(w for c, w in weight.items() if not c.startswith("SELL"))
        for cls, w in weight.items():
            pool, total = (gain, sell_weight) if cls.startswith("SELL") else (spend, buy_weight)
            if total > 0:
                acc["coins"][cls] += pool * (w / total)
        for cls in orders:
            acc["orders"][cls] += orders[cls]
            acc["units"][cls] += units[cls]
        acc["gain"] += gain
        acc["spend"] += spend
        acc["seasons"] += 1


def merge(target, src):
    for key in ("orders", "units", "coins"):
        target[key].update(src[key])
    for tag, count in src["rejected_tags"].items():
        target["rejected_tags"][tag] += count
    target["gain"] += src["gain"]
    target["spend"] += src["spend"]
    target["seasons"] += src["seasons"]
    if len(target["tagged_examples"]) < 6:
        target["tagged_examples"].extend(src["tagged_examples"])


def their_side():
    with open(AUDIT, encoding="utf-8") as fh:
        audit = json.load(fh)
    wanted = {str(r["episode"]) for r in audit["rows"] if r.get("both_third_party")}
    paths = [p for p in sorted(glob.glob(os.path.join(STORE, "*", "episode-*-replay.json")))
             if os.path.basename(p).split("-")[1] in wanted]
    acc, per_team = new_acc(), collections.defaultdict(new_acc)
    for n, p in enumerate(paths):
        with open(p, encoding="utf-8") as fh:
            d = json.load(fh)
        teams = [str(t) for t in (d.get("info", {}).get("TeamNames") or [])]
        for seat, team in enumerate(teams):
            solo = new_acc()
            record_side(solo, d["steps"], [seat])
            merge(per_team[team], solo)
            merge(acc, solo)
        print("  read %d/%d %s" % (n + 1, len(paths), "|".join(teams)), file=sys.stderr, flush=True)
    return acc, dict(per_team), len(paths)


def our_side():
    from kaggle_environments import make
    acc, runs = new_acc(), []
    for seed in OUR_SEEDS:
        for name, payload in EXAMINERS.items():
            for our_seat in (0, 1):
                agents = [OUR_ENTRY, payload] if our_seat == 0 else [payload, OUR_ENTRY]
                env = make("kaggriculture", {"episodeSteps": 720, "seed": seed})
                env.run(agents)
                solo = new_acc()
                record_side(solo, env.steps, [our_seat])
                merge(acc, solo)
                runs.append({"seed": seed, "examiner": name, "our_seat": our_seat,
                             "reward": env.state[our_seat].get("reward"),
                             "statuses": [env.state[i].get("status") for i in (0, 1)]})
                print("  ours seed=%d %s seat=%d reward=%s"
                      % (seed, name, our_seat, env.state[our_seat].get("reward")),
                      file=sys.stderr, flush=True)
    return acc, runs


def shape(acc):
    n = max(1, acc["seasons"])
    return {"seasons": acc["seasons"],
            "coins_per_season_by_class": {k: round(v / n, 1) for k, v in acc["coins"].most_common(40)},
            "orders_per_season_by_class": {k: round(v / n, 2) for k, v in acc["orders"].most_common(40)},
            "units_per_season_by_class": {k: round(v / n, 1) for k, v in acc["units"].most_common(40)},
            "gain_per_season": round(acc["gain"] / n, 1),
            "spend_per_season": round(acc["spend"] / n, 1),
            "engine_order_tags": dict(acc["rejected_tags"]),
            "tagged_examples": acc["tagged_examples"][:6]}


def diff_table(theirs, ours):
    n_t, n_o = max(1, theirs["seasons"]), max(1, ours["seasons"])
    rows = []
    for cls in set(theirs["coins"]) | set(ours["coins"]):
        t = theirs["coins"].get(cls, 0.0) / n_t
        o = ours["coins"].get(cls, 0.0) / n_o
        rows.append({"class": cls, "their_coins_per_season": round(t, 1),
                     "our_coins_per_season": round(o, 1), "gap": round(t - o, 1),
                     "their_orders_per_season": round(theirs["orders"].get(cls, 0) / n_t, 2),
                     "our_orders_per_season": round(ours["orders"].get(cls, 0) / n_o, 2)})
    rows.sort(key=lambda r: -r["gap"])
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--skip-ours", action="store_true")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    theirs, per_team, n_files = their_side()
    ours, runs = (new_acc(), []) if a.skip_ours else our_side()
    rows = diff_table(theirs, ours)
    # Registered rule: at least +2,000 coins per season of their activity AND our entry
    # near-silent (<= 0.5 orders per season), evaluated over the whole table -- a class we
    # already do at scale is not a gap that adding it would close.
    qualifying = [r for r in rows if r["gap"] >= 2000.0 and r["our_orders_per_season"] <= 0.5]
    top_gap = qualifying[0] if qualifying else (rows[0] if rows else None)
    verdict = ("NOT_RUN_ON_OUR_SIDE" if a.skip_ours else
               "GAP_REGISTERED_FOR_G1" if qualifying else "NO_ORDER_SCHEDULE_GAP")
    out = {"captured_at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
           "kind": "g0_order_schedule_diff",
           "source": "python tools/top_team_order_schedule_diff.py",
           "card_id": "CARD-TOP-TEAM-ORDER-SCHEDULE-GAP-20260925",
           "provenance": {"audit_transplanted_from": "exp/win/spatial-memory-rl commit 9025dbc",
                          "episodes_read": n_files, "our_entry": OUR_ENTRY,
                          "our_seeds": [OUR_SEEDS[0], OUR_SEEDS[-1]],
                          "examiners": sorted(EXAMINERS)},
           "coin_model": "quoted price times quantity is a relative weight only; attributed coins "
                         "are normalised so SELL classes sum to the recorded inflow of the season "
                         "and purchase classes to its recorded outflow. HIRE uses the engine "
                         "Fibonacci price in hires_today, BUY_LAND the 1k/2k/4k ladder.",
           "caveats": ["class coins are a bounded distribution of recorded money, not a per-order "
                       "settlement price (prices move inside a step)",
                       "their seasons were played in their own opponent pools: behaviour "
                       "comparison, not strength comparison",
                       "engine INVALID/NOOP/IGNORED tags exist only in online replays, so "
                       "issued-versus-accepted is readable on their side and not on ours"],
           "theirs": shape(theirs), "ours": shape(ours) if not a.skip_ours else None,
           "their_per_team_coins_per_season": {
               t: {k: round(v / max(1, s["seasons"]), 1) for k, v in s["coins"].most_common(6)}
               for t, s in sorted(per_team.items(), key=lambda kv: -kv[1]["gain"])[:10]},
           "gap_table": rows[:30], "qualifying_gaps": qualifying[:12],
           "verdict": verdict, "top_gap": top_gap, "our_runs": runs}
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1, ensure_ascii=False)
    print(json.dumps({"verdict": verdict, "top_gap": top_gap, "qualifying": qualifying[:6]},
                     indent=1, ensure_ascii=False))
    print("wrote", OUT)


if __name__ == "__main__":
    main()
