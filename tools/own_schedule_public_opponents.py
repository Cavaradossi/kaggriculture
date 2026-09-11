"""Classify 0909 public opponents from catalog + leaderboard CSV. Offline only."""
from __future__ import annotations

import csv
import json
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / "replay_catalog" / "submissions" / "56146840.json"
LOSSES = (
    ROOT / "src" / "agent" / "experiments" / "results"
    / "own_0909_schedule" / "public_losses.json"
)
OUT = (
    ROOT / "src" / "agent" / "experiments" / "results"
    / "own_0909_schedule" / "public_opponents.json"
)
OUR = "Hoo Woo"
# Catalog land after BUY_LAND at tape step 150/265.
TAPE_LAND = ((6, 7, 151), (11, 2, 266))
# 0909 vs PASS seed 0 peaks; public 0909 seat often 58/18.
TAPE_PEAK_PLANTS = 58
TAPE_PEAK_STRUCTURES = 18


def land_tuple(seat):
    unlocks = [
        (int(u["day"]), int(u["hour"]), int(u["step_index"]))
        for u in (seat.get("land_unlocks") or [])
        if int(u.get("extra_land_count") or 0) > 0
    ]
    return tuple(unlocks)


def load_leaderboard():
    cli = ROOT / "replay" / "reference" / "leaderboard-cli"
    rows = {}
    captured = None
    if not cli.is_dir():
        return rows, captured, None
    csvs = sorted(cli.glob("*.csv"))
    path = csvs[-1] if csvs else None
    if path is None:
        return rows, captured, None
    with path.open(encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            name = (row.get("TeamName") or row.get("teamName") or "").strip()
            if not name:
                continue
            rows[name] = {
                "rank": int(row.get("Rank") or row.get("rank") or 0),
                "score": float(row.get("Score") or row.get("score") or 0),
                "team_id": row.get("TeamId") or row.get("teamId"),
                "last_submission": (
                    row.get("LastSubmissionDate")
                    or row.get("lastSubmissionDate")
                    or row.get("SubmissionDate")
                    or ""
                ),
                "submission_count": row.get("SubmissionCount") or row.get("submissionCount"),
            }
    meta = ROOT / "replay_catalog" / "references" / "leaderboard-2026-09-11.json"
    if meta.is_file():
        captured = json.loads(meta.read_text(encoding="utf-8")).get("captured_at")
    return rows, captured, str(path)


def classify_seat(seat):
    land = land_tuple(seat)
    peaks = (
        int(seat.get("peak_plants") or 0),
        int(seat.get("peak_structures") or 0),
    )
    ops = seat.get("operation_counts") or {}
    hire = int(ops.get("HIRE") or 0)
    buy_seed = int(ops.get("BUY_SEED") or 0)
    sell = int(ops.get("SELL") or 0)
    same_land = land == TAPE_LAND
    same_peaks = peaks == (TAPE_PEAK_PLANTS, TAPE_PEAK_STRUCTURES)
    if same_land and same_peaks:
        family = "tape_family_likely"
    elif same_land:
        family = "same_land_not_same_peaks"
    else:
        family = "other_schedule"
    return {
        "land": [list(item) for item in land],
        "peak_plants": peaks[0],
        "peak_structures": peaks[1],
        "hire": hire,
        "buy_seed": buy_seed,
        "sell": sell,
        "buy_land": int(ops.get("BUY_LAND") or 0),
        "pass": int(ops.get("PASS") or 0),
        "family": family,
        "same_land_as_0909_tape": same_land,
        "same_peaks_as_0909": same_peaks,
    }


def cash_wdl(ours, opp):
    if ours > opp:
        return "W"
    if ours < opp:
        return "L"
    return "D"


def main():
    catalog = json.loads(CATALOG.read_text(encoding="utf-8"))
    board, captured, csv_path = load_leaderboard()
    leftover = {}
    if LOSSES.is_file():
        loss_doc = json.loads(LOSSES.read_text(encoding="utf-8"))
        leftover = {
            str(row["episode_id"]): row
            for row in loss_doc.get("losses") or []
        }

    by_opp = defaultdict(lambda: {
        "n": 0, "W": 0, "D": 0, "L": 0,
        "families": Counter(),
        "margins": [],
        "episodes": [],
    })
    family_wdl = Counter()
    rows = []
    for record in catalog.get("episodes") or []:
        if record.get("self_play") or record.get("our_seat") is None:
            continue
        our_seat = int(record["our_seat"])
        opp_seat = 1 - our_seat
        seats = record.get("seats") or []
        if len(seats) < 2:
            continue
        opp_name = (record.get("teams") or ["", ""])[opp_seat]
        ours = float(record["rewards"][our_seat])
        opp = float(record["rewards"][opp_seat])
        wdl = cash_wdl(ours, opp)
        ours_cls = classify_seat(seats[our_seat])
        opp_cls = classify_seat(seats[opp_seat])
        board_row = board.get(opp_name) or {}
        extra = leftover.get(str(record["episode_id"])) or {}
        row = {
            "episode_id": record["episode_id"],
            "opponent": opp_name,
            "wdl": wdl,
            "our_reward": ours,
            "opp_reward": opp,
            "margin": opp - ours,
            "our": ours_cls,
            "opp": opp_cls,
            "rank": board_row.get("rank"),
            "public_score": board_row.get("score"),
            "last_submission": board_row.get("last_submission"),
            "submission_count": board_row.get("submission_count"),
            "last_day_symptom": (extra.get("last_day") or {}).get("last_day_symptom"),
        }
        rows.append(row)
        bucket = by_opp[opp_name]
        bucket["n"] += 1
        bucket[wdl] += 1
        bucket["families"][opp_cls["family"]] += 1
        bucket["margins"].append(opp - ours)
        bucket["episodes"].append(record["episode_id"])
        family_wdl[(opp_cls["family"], wdl)] += 1

    losses = [row for row in rows if row["wdl"] == "L"]
    loss_families = Counter(row["opp"]["family"] for row in losses)
    close = [row for row in losses if 0 < row["margin"] <= 20]
    blowouts = [row for row in losses if row["margin"] >= 5000]
    missing_board = [row["opponent"] for row in losses if row["rank"] is None]

    def pack_opp(name, bucket):
        fam = dict(bucket["families"])
        board_row = board.get(name) or {}
        return {
            "opponent": name,
            "n": bucket["n"],
            "W": bucket["W"],
            "D": bucket["D"],
            "L": bucket["L"],
            "families": fam,
            "rank": board_row.get("rank"),
            "public_score": board_row.get("score"),
            "last_submission": board_row.get("last_submission"),
            "mean_margin_when_loss": (
                sum(m for m in bucket["margins"] if m > 0)
                / max(1, sum(1 for m in bucket["margins"] if m > 0))
                if any(m > 0 for m in bucket["margins"]) else None
            ),
        }

    jan = [row for row in rows if row["opponent"] == "Jan Bartos"]
    report = {
        "captured_at_leaderboard": captured,
        "leaderboard_csv": csv_path,
        "source": "python tools/own_schedule_public_opponents.py",
        "n_public": len(rows),
        "WDL": {
            "W": sum(r["wdl"] == "W" for r in rows),
            "D": sum(r["wdl"] == "D" for r in rows),
            "L": sum(r["wdl"] == "L" for r in rows),
        },
        "our_family_on_our_seat": dict(Counter(r["our"]["family"] for r in rows)),
        "opp_family_all": dict(Counter(r["opp"]["family"] for r in rows)),
        "opp_family_on_losses": dict(loss_families),
        "family_wdl": {f"{k[0]}:{k[1]}": v for k, v in family_wdl.items()},
        "close_losses_margin_le_20": [
            {
                "opponent": r["opponent"],
                "episode_id": r["episode_id"],
                "margin": r["margin"],
                "rank": r["rank"],
                "public_score": r["public_score"],
                "family": r["opp"]["family"],
            }
            for r in sorted(close, key=lambda r: r["margin"])
        ],
        "blowout_losses": [
            {
                "opponent": r["opponent"],
                "episode_id": r["episode_id"],
                "margin": r["margin"],
                "rank": r["rank"],
                "public_score": r["public_score"],
                "family": r["opp"]["family"],
                "opp_buy_seed": r["opp"]["buy_seed"],
                "our_buy_seed": r["our"]["buy_seed"],
            }
            for r in sorted(blowouts, key=lambda r: -r["margin"])
        ],
        "jan_bartos": jan,
        "losses_ranked": [
            {
                "opponent": r["opponent"],
                "episode_id": r["episode_id"],
                "margin": r["margin"],
                "rank": r["rank"],
                "public_score": r["public_score"],
                "last_submission": r["last_submission"],
                "family": r["opp"]["family"],
                "opp_buy_seed": r["opp"]["buy_seed"],
                "our_buy_seed": r["our"]["buy_seed"],
                "opp_sell": r["opp"]["sell"],
                "our_sell": r["our"]["sell"],
                "opp_hire": r["opp"]["hire"],
                "same_land": r["opp"]["same_land_as_0909_tape"],
                "same_peaks": r["opp"]["same_peaks_as_0909"],
            }
            for r in sorted(losses, key=lambda r: (r["rank"] is None, r["rank"] or 10**9, -r["margin"]))
        ],
        "loss_opponents": [
            pack_opp(name, by_opp[name])
            for name in sorted(by_opp, key=lambda n: (-by_opp[n]["L"], n))
            if by_opp[name]["L"]
        ],
        "missing_on_leaderboard_csv": sorted(set(missing_board)),
        "note": (
            "same_land 151/266 is the shop-router/shopforge BUY_LAND after-step, "
            "not a unique author. same_peaks 58/18 with that land is the 13-tape "
            "0909-shaped chassis. Identical family is not proof of identical "
            "online overlay. Rank/score from leaderboard snapshot only."
        ),
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({
        "out": str(OUT),
        "n_public": report["n_public"],
        "WDL": report["WDL"],
        "opp_family_all": dict(report["opp_family_all"]),
        "opp_family_on_losses": report["opp_family_on_losses"],
        "jan_n": len(jan),
        "leaderboard_csv": csv_path,
        "board_rows": len(board),
    }, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
