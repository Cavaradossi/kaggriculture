"""Split the gap between `nb1-shepherds-ledger` and our in-slot bytes by day window and channel.

Gate G0 of CARD-NB-GAP-ATTRIBUTION-20260927. Two registered bands say the rival is a decided 4,506
coins per cluster ahead of the package sitting in our slot, and that our package is 11,475 ahead of
`v15-market-stack`. A gap that size is only worth building against if it is localised, so this reads
where the coins actually come from before any rule is written.

The money is taken from the engine itself through `tools/market_cash_recorder.recording()`, which
wraps the only three functions that move cash, and the daily identity check is required to hold, so
the split is exact rather than inferred. Package loading goes through the same helper that produced
the published pairing numbers, because the reproduction check in G0a is otherwise testing a loader
rather than the games.

This is an offline instrument. It reads engine internals, so nothing here is a legal online input.

Run: python src/agent/experiments/results/nb_gap_attribution_20260927/attribute_gap.py
       [--seeds 8730-8737] [--pool D:/project/kaggriculture/.research/slot_matrix_20260927]
"""
from __future__ import annotations

import argparse
import contextlib
import io
import json
import os
import statistics
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

os.environ.setdefault("PYTHONHASHSEED", "0")
ROOT = Path(__file__).resolve().parents[5]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

LOADER_DIR = "D:/project/Kaggriculture.intake-fail-closed/tools"
sys.path.insert(0, LOADER_DIR)
from tools.market_cash_recorder import TURNS_PER_DAY, cash_summary, recording  # noqa: E402

NB = "nb1-shepherds-ledger__80b97ae30c0f.py"
IN_SLOT = "in-slot-melon-takeover__d84bb60b0547.py"
PUBLISHED_GAP = 4506.0
WINDOWS = (("days 0-19, chassis", range(0, 20)), ("days 20-29, after takeover", range(20, 30)))
CHANNELS = ("sell_revenue", "spend_total")


def parse_band(text):
    if "-" in text:
        low, high = text.split("-")
        return list(range(int(low), int(high) + 1))
    return [int(value) for value in text.split(",") if value]


def state_view(state):
    """A plain dict for one engine state; `error` is absent from the struct when nothing failed."""
    raw = getattr(state, "raw", None)
    if not isinstance(raw, dict):
        raw = dict(state)
    return {"observation": raw.get("observation"), "action": raw.get("action"),
            "status": raw.get("status"), "reward": raw.get("reward"), "error": raw.get("error") or ""}


def season(nb_path, slot_path, seed, seat, tag):
    """One pairing with the engine's own coin ledger captured."""
    import oss_graft_paired_play as paired
    from kaggle_environments import make

    _, nb_agent = paired.load(nb_path, "gap_nb_%s" % tag)
    _, slot_agent = paired.load(slot_path, "gap_slot_%s" % tag)
    agents = [None, None]
    agents[seat] = nb_agent
    agents[1 - seat] = slot_agent
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        env = make("kaggriculture", configuration={"episodeSteps": 720, "seed": seed}, debug=False)
        with recording() as rows:
            env.run(agents)
    steps = [[state_view(state) for state in step] for step in env.steps]
    error_turns = sum(1 for step in env.steps for state in step if state_view(state)["error"])
    bad_status = sum(1 for step in env.steps for state in step
                     if state_view(state)["status"] not in ("ACTIVE", "DONE"))
    nb_slot_index = seat
    return {"seed": seed, "seat": seat, "rows": rows, "steps": steps, "nb_index": nb_slot_index,
            "nb_cash": float(steps[-1][nb_slot_index]["observation"]["farms"][nb_slot_index]["money"]),
            "slot_cash": float(steps[-1][1 - nb_slot_index]["observation"]["farms"][1 - nb_slot_index]["money"]),
            "error_turns": error_turns, "bad_status": bad_status,
            "turns": len(steps) - 1}


def per_seat_days(season_rows):
    totals = defaultdict(lambda: defaultdict(lambda: defaultdict(float)))  # seat -> day -> field
    for step, seat, operation, item, coins, committed in season_rows:
        if seat < 0:
            continue
        day = step // TURNS_PER_DAY
        bucket = totals[seat][day]
        if committed and str(operation) == "SELL":
            bucket["revenue"] += coins
            bucket["units_sold"] += 1
            bucket["revenue_item_" + str(item)] += coins
            bucket["units_item_" + str(item)] += 1
        elif committed:
            bucket["spend"] += coins
            bucket["spend_class_" + str(operation)] += coins
        else:
            bucket["refused_" + str(operation)] += 1
            if str(operation) == "SELL":
                bucket["refused_sell_item_" + str(item)] += 1
    return totals


def window_sum(days, seat, field, window):
    return sum(values.get(field, 0.0) for day, values in sorted(days[seat].items())
               if day in window)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seeds", default="8730-8737")
    parser.add_argument("--pool", default="D:/project/kaggriculture/.research/slot_matrix_20260927")
    parser.add_argument("--out", default=str(Path(__file__).with_name("gap_attribution.json")))
    args = parser.parse_args()

    nb_path = Path(args.pool) / NB
    slot_path = Path(args.pool) / IN_SLOT
    report = {"card_id": "CARD-NB-GAP-ATTRIBUTION-20260927",
              "generated_at": datetime.now(timezone.utc).isoformat(),
              "source": "python " + " ".join(sys.argv[1:]) + " (run from %s)" % ROOT,
              "kind": "nb_gap_attribution", "pairing": [NB, IN_SLOT],
              "seeds": parse_band(args.seeds)}
    margins, identity_ok, per_season = [], [], []
    windows = {name: {"revenue": 0.0, "spend": 0.0, "units_sold": 0.0} for name, _ in WINDOWS}
    channels = defaultdict(lambda: {"nb": 0.0, "slot": 0.0})

    for seed in report["seeds"]:
        for seat in (0, 1):
            played = season(nb_path, slot_path, seed, seat, "%d%d" % (seed, seat))
            summary = cash_summary(played["rows"], played["steps"])
            identity_ok.append(summary["checks"]["daily_identity_ok"])
            margins.append(played["nb_cash"] - played["slot_cash"])
            all_days = per_seat_days(played["rows"])
            # Seat index is not the role: with seat 1 the rival sits in index 1, and reading index 0
            # as the rival would compare the rival with itself for half the runs.
            days = {0: all_days[played["nb_index"]], 1: all_days[1 - played["nb_index"]]}
            per_season.append({"seed": seed, "seat": seat, "turns": played["turns"],
                               "errors": played["error_turns"], "bad_status": played["bad_status"],
                               "margin": round(played["nb_cash"] - played["slot_cash"], 1),
                               "refused_sell_nb": round(sum(values.get("refused_SELL", 0.0)
                                                            for values in days[0].values())),
                               "refused_sell_slot": round(sum(values.get("refused_SELL", 0.0)
                                                              for values in days[1].values())),
                               "revenue_nb": round(sum(values.get("revenue", 0.0)
                                                       for values in days[0].values())),
                               "revenue_slot": round(sum(values.get("revenue", 0.0)
                                                        for values in days[1].values()))})
            for name, window in WINDOWS:
                windows[name]["revenue"] += window_sum(days, 0, "revenue", window) - \
                                           window_sum(days, 1, "revenue", window)
                windows[name]["spend"] += window_sum(days, 0, "spend", window) - \
                                          window_sum(days, 1, "spend", window)
                windows[name]["units_sold"] += window_sum(days, 0, "units_sold", window) - \
                                                window_sum(days, 1, "units_sold", window)
            for field in ("revenue", "spend", "units_sold"):
                channels[field]["nb"] += sum(values.get(field, 0.0) for values in days[0].values())
                channels[field]["slot"] += sum(values.get(field, 0.0) for values in days[1].values())
            detail_fields = {field for seat in (0, 1) for day_fields in days[seat].values()
                             for field in day_fields
                             if field.startswith(("revenue_item_", "units_item_",
                                                  "spend_class_", "refused_sell_item_"))}
            for item_field in detail_fields:
                channels[item_field]["nb"] += sum(values.get(item_field, 0.0) for values in days[0].values())
                channels[item_field]["slot"] += sum(values.get(item_field, 0.0) for values in days[1].values())
            print("seed %d seat %d margin %+9.1f identity=%s turns=%d errors=%d"
                  % (seed, seat, margins[-1], summary["checks"]["daily_identity_ok"],
                     played["turns"], played["error_turns"]), flush=True)

    seasons = len(margins) // 2
    gap_per_season = [sum(margins[i * 2:i * 2 + 2]) / 2 for i in range(seasons)]
    gap = statistics.mean(gap_per_season)
    se = (statistics.stdev(gap_per_season) / seasons ** 0.5) if seasons > 1 else 0.0
    report["g0a_instrument_proof"] = {
        "daily_identity_held_on_every_season": all(identity_ok),
        "seasons": seasons, "seat_orders_played": seasons * 2,
        "every_season_719_turns": all(row["turns"] == 719 for row in per_season),
        "error_turns_total": sum(row["errors"] for row in per_season),
        "bad_status_total": sum(row["bad_status"] for row in per_season),
        "gap_mean": round(gap, 1), "gap_standard_error": round(se, 1),
        "published_two_band_gap": PUBLISHED_GAP, "published_two_band_standard_error": 1576.0,
        "combined_standard_error": round((se ** 2 + 1576.0 ** 2) ** 0.5, 1),
        "reproduces_within_two_combined_standard_errors": (
            abs(gap - PUBLISHED_GAP) < 2 * (se ** 2 + 1576.0 ** 2) ** 0.5),
        "note": ("the +/-400 control floor is the same-bytes bias, not the band-to-band spread, which "
                 "the 47th card measured at about 754 coins per band, so the reproduction test is "
                 "against the pooled estimate with both errors combined"),
    }
    report["gap_by_window"] = {name: {key: round(value / (seasons * 2), 1)
                                      for key, value in window.items()}
                               for name, window in windows.items()}
    report["channel_totals_per_season"] = {
        field: {"nb": round(values["nb"] / (seasons * 2), 1),
                "slot": round(values["slot"] / (seasons * 2), 1),
                "difference": round((values["nb"] - values["slot"]) / (seasons * 2), 1)}
        for field, values in sorted(channels.items())}
    report["seasons_detail"] = per_season
    biggest = max(report["gap_by_window"].items(), key=lambda item: abs(item[1]["revenue"]))
    report["g0b_reading"] = {
        "gap": round(gap, 1), "se": round(se, 1),
        "largest_window_revenue_cell": {"window": biggest[0],
                                        "revenue_difference": biggest[1]["revenue"]},
        "funding_line": 2000.0,
        "cell_clears_the_line": abs(biggest[1]["revenue"]) >= 2000.0,
    }
    Path(args.out).write_text(json.dumps(report, indent=1, ensure_ascii=False) + "\n",
                              encoding="utf-8", newline="\r\n")
    print("\nG0a identity all held=%s  gap %.0f per season (se %.0f), published %.0f"
          % (all(identity_ok), gap, se, PUBLISHED_GAP))
    for name, values in report["gap_by_window"].items():
        print("  %-28s revenue %+9.0f  spend %+9.0f  units %+8.0f"
              % (name, values["revenue"], values["spend"], values["units_sold"]))
    print("G0b largest cell %.0f clears +2,000: %s"
          % (report["g0b_reading"]["largest_window_revenue_cell"]["revenue_difference"],
             report["g0b_reading"]["cell_clears_the_line"]))


if __name__ == "__main__":
    main()
