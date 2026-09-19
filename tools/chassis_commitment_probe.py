"""Design-time recorder for CARD-CHASSIS-GAP-ATTRIBUTION-20260919.

Nothing here changes a policy. The tool wraps a chassis, reads only what the agent is already given,
and answers one question: does the cash gap between our shipped tape and the isolated V46 capture sit
in which shop worlds our router knows, or in what we commit to after that point?

Recorded per episode:
- the ordered pair of shops unlocked by step 144, which is the router key, plus whether that pair is
  one of the named plans or the fallback;
- at each asked day, the unlocked quadrant count, hired hand count, planted crop tile count, animal
  tile count and money;
- final cash for both seats.

The named-world test reads the plan table out of main.py as text on purpose. tools and tests must not
import the root production module, and this card must not alter it either.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import multiprocessing as mp
import os
import re
import sys
import time
from collections import defaultdict
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from kaggle_environments import make  # noqa: E402

CROP_KINDS = ("PLANT",)
DAYS_ASKED = (3, 6, 9, 12, 15, 18, 21, 24, 27, 29)
ROUTER_STEP = 144


def source_hash(path):
    with open(path, "rb") as handle:
        return hashlib.sha256(handle.read().replace(b"\r\n", b"\n")).hexdigest()


def require_hash(path, expected, label):
    if not os.path.exists(path):
        raise SystemExit("missing %s: %s" % (label, path))
    actual = source_hash(path)
    if expected and actual != expected:
        raise SystemExit("%s identity mismatch: %s sha256=%s registered=%s"
                         % (label, path, actual, expected))
    return actual


def named_world_pairs(main_path):
    """The ordered shop pairs the shipped router actually names, read as text."""
    text = open(main_path, encoding="utf-8").read()
    block = re.search(r"SHOP_PLANS\s*=\s*\{(.*?)\n\}", text, re.S)
    if not block:
        raise SystemExit("cannot read the router plan table from %s" % main_path)
    pairs = re.findall(r"\(\s*\"([A-Z_]+)\"\s*,\s*\"([A-Z_]+)\"\s*\)\s*:", block.group(1))
    return {tuple(pair) for pair in pairs}


class CommitmentRecorder:
    """Passes every action through untouched and samples the observable profile."""

    def __init__(self, inner, seat, named_pairs):
        self.inner = inner
        self.seat = seat
        self.named_pairs = named_pairs
        self.shops_at_router_step = None
        self.world_class = None
        self.profile = {}
        self.money_curve = []

    def __call__(self, observation, configuration=None):
        step = int(observation.get("step", 0) or 0)
        farm = (observation.get("farms") or [{}, {}])[self.seat]
        day = step // 24
        if step == ROUTER_STEP:
            shops = list((observation.get("town") or {}).get("unlocked_shops") or [])
            self.shops_at_router_step = shops
            pair = tuple(shops[:2])
            self.world_class = "named" if pair in self.named_pairs else "fallback"
        if day in DAYS_ASKED:
            crops = animals = 0
            for row in farm.get("tiles") or []:
                for tile in row:
                    if isinstance(tile, dict):
                        if tile.get("kind") in CROP_KINDS:
                            crops += 1
                        if "animal" in tile:
                            animals += 1
            hands = len(farm.get("hands") or [])
            quadrants = len(farm.get("unlocked_quadrants") or [])
            money = int(farm.get("money", 0) or 0)
            if day not in self.profile:
                self.profile[day] = {"quadrants": quadrants, "hands": hands,
                                     "crop_tiles": crops, "animal_tiles": animals,
                                     "money": money}
            else:
                # hands are dismissed at every day boundary, so the hour zero reading is always
                # empty; the crew that actually worked is the largest crew seen inside the day
                seen = self.profile[day]
                seen["quadrants"] = max(seen["quadrants"], quadrants)
                seen["hands"] = max(seen["hands"], hands)
                seen["crop_tiles"] = max(seen["crop_tiles"], crops)
                seen["animal_tiles"] = max(seen["animal_tiles"], animals)
                seen["money"] = money
        return self.inner(observation, configuration)


def run_episode(job):
    label, path, opponent_label, opponent_path, seed, seat, named_pairs = job
    os.environ["PYTHONHASHSEED"] = "0"
    from tools.isolated_file_agent import IsolatedFileAgent

    try:
        with (IsolatedFileAgent(path, reload_on_reset=True) as ours,
              IsolatedFileAgent(opponent_path, reload_on_reset=True) as opponent):
            recorder = CommitmentRecorder(ours, seat, set(named_pairs))
            pair = [recorder, opponent] if seat == 0 else [opponent, recorder]
            env = make("kaggriculture", configuration={"seed": int(seed)})
            env.run(pair)
        final = env.steps[-1]
    except BaseException as exc:
        return {"chassis": label, "opponent": opponent_label, "seed": seed, "seat": seat,
                "status": "failed", "failure": repr(exc)}
    return {"chassis": label, "chassis_sha256": source_hash(path),
            "opponent": opponent_label, "seed": seed, "seat": seat, "status": "done",
            "cash": float(final[seat].reward), "opponent_cash": float(final[1 - seat].reward),
            "statuses": [str(state.status) for state in final],
            "world_class": recorder.world_class,
            "shops_at_router_step": recorder.shops_at_router_step,
            "profile": recorder.profile,
            "profile_curve": recorder.money_curve}


def _profile_of(row, day):
    """A saved profile is keyed by int in memory and by string once it round-trips JSON."""
    profile = row.get("profile") or {}
    return profile.get(day) if day in profile else profile.get(str(day))


def day_means_from(rows, chassis_label):
    return per_day_means(rows, chassis_label)


def per_day_means(rows, chassis_label):
    """Mean commitment profile per asked day across episodes of one chassis."""
    selected = [row for row in rows if row["chassis"] == chassis_label and row["status"] == "done"]
    out = {}
    for day in DAYS_ASKED:
        samples = [_profile_of(row, day) for row in selected
                   if _profile_of(row, day) is not None]
        if not samples:
            continue
        out[day] = {key: round(sum(sample[key] for sample in samples) / len(samples), 2)
                    for key in ("quadrants", "hands", "crop_tiles", "animal_tiles", "money")}
        out[day]["episodes"] = len(samples)
    return out


def gap_split_by_world(rows, ours_label, theirs_label):
    """Decompose the mean cash gap across world classes, per seed pair where both ran."""
    by_key = {}
    for row in rows:
        if row["status"] != "done":
            continue
        by_key.setdefault((row["seed"], row["seat"]), {})[row["chassis"]] = row
    pairs = [value for value in by_key.values() if ours_label in value and theirs_label in value]
    classes = defaultdict(list)
    for pair in pairs:
        ours, theirs = pair[ours_label], pair[theirs_label]
        world = ours.get("world_class") or "unknown"
        classes[world].append(theirs["cash"] - ours["cash"])
    totals = [value for list_ in classes.values() for value in list_]
    overall = sum(totals) / len(totals) if totals else 0.0
    out = {"episodes_pairable": len(pairs), "overall_gap_mean": round(overall, 1),
           "by_world_class": {}}
    overall_sum = sum(totals)
    for world, values in classes.items():
        contribution = sum(values)
        out["by_world_class"][world] = {
            "episodes": len(values),
            "mean_gap": round(contribution / len(values), 1),
            "weight_of_episodes": round(len(values) / len(totals), 3),
            "cash_contribution_to_overall_gap": round(contribution / len(totals), 1),
            "share_of_overall_gap": round(contribution / overall_sum, 3) if overall_sum else 0.0,
        }
    return out


def commitment_delta(ours_days, theirs_days, cash_gap_ratio):
    """Earliest day where a resource difference is at least half the cash gap ratio."""
    if not ours_days or not theirs_days:
        return {}
    ratio = cash_gap_ratio
    out = {"cash_gap_ratio": ratio, "resources": {}}
    for resource in ("quadrants", "hands", "crop_tiles", "animal_tiles"):
        first_day = None
        for day in sorted(set(ours_days) & set(theirs_days)):
            base = theirs_days[day][resource]
            value = ours_days[day][resource]
            relative = (value - base) / base if base else 0.0
            if relative <= -abs(ratio) / 2.0 and first_day is None:
                first_day = day
            out["resources"].setdefault(resource, []).append(
                {"day": day, "ours": value, "theirs": base, "relative": round(relative, 3)})
        out["resources"][resource] = {"trace": out["resources"][resource],
                                      "first_day_at_or_below_half_the_cash_gap": first_day}
    return out


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--chassis", action="append", required=True,
                        help="label=path=expected-sha256; one of them must be label=production")
    parser.add_argument("--plan-table-host", required=True,
                        help="path to the shipped main.py whose SHOP_PLANS defines named worlds")
    parser.add_argument("--pair", action="append", required=True,
                        help="ours_label versus theirs_label, repeatable")
    parser.add_argument("--opponent", action="append", default=[],
                        help="label=path=expected-sha256, a chassis usable as an examiner")
    parser.add_argument("--seeds", required=True)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--out", required=True)
    arguments = parser.parse_args()

    registry = {}
    for spec in arguments.chassis + arguments.opponent:
        label, path, expected = spec.split("=", 2)
        absolute = os.path.abspath(path)
        require_hash(absolute, expected, label)
        registry[label] = absolute
    NAMED_PAIRS = named_world_pairs(os.path.abspath(arguments.plan_table_host))

    low, high = (int(value) for value in arguments.seeds.split("-"))
    seeds = list(range(low, high + 1))
    jobs = []
    matchup_groups = {}
    for spec in arguments.pair:
        ours, theirs = (part.strip() for part in spec.split("vs"))
        opponent = theirs if theirs in registry else None
        if opponent is None:
            raise SystemExit("pair member %s not declared" % theirs)
        matchup_groups[spec] = (ours, theirs)
        for chassis, rival in ((ours, theirs), (theirs, ours)):
            for seed in seeds:
                for seat in (0, 1):
                    jobs.append((chassis, registry[chassis], rival, registry[rival],
                                 seed, seat, sorted(NAMED_PAIRS)))
    # each chassis also runs against a fixed examiner so an intrinsic profile is separable from a matchup
    for label in arguments.opponent:
        examiner_label = label.split("=", 1)[0]
        for chassis in ("production", "v46"):
            if chassis not in registry or chassis == examiner_label:
                continue
            for seed in seeds:
                for seat in (0, 1):
                    jobs.append((chassis, registry[chassis], examiner_label,
                                 registry[examiner_label], seed, seat, sorted(NAMED_PAIRS)))

    started = time.perf_counter()
    if arguments.workers <= 1:
        rows = [run_episode(job) for job in jobs]
    else:
        from concurrent.futures import ProcessPoolExecutor

        with ProcessPoolExecutor(max_workers=arguments.workers,
                                 mp_context=mp.get_context("spawn")) as pool:
            rows = list(pool.map(run_episode, jobs))
    elapsed = time.perf_counter() - started

    done = [row for row in rows if row["status"] == "done"]
    by_group = {}
    for spec, (ours, theirs) in matchup_groups.items():
        subset = [row for row in done
                  if {row["chassis"], row["opponent"]} == {ours, theirs}]
        days = {label: per_day_means(subset, label) for label in (ours, theirs)}
        cash = {label: [row["cash"] for row in subset if row["chassis"] == label]
                for label in (ours, theirs)}
        mean = {label: (sum(values) / len(values) if values else 0.0)
                for label, values in cash.items()}
        ratio = ((mean[theirs] - mean[ours]) / mean[ours]) if mean.get(ours) else 0.0
        by_group[spec] = {
            "ours": ours, "theirs": theirs, "episodes": len(subset),
            "mean_cash": {label: round(value, 1) for label, value in mean.items()},
            "cash_ratio_theirs_over_ours": round(ratio, 4),
            "gap_by_world_class": gap_split_by_world(subset, ours, theirs),
            "commitment_days": {label: days[label] for label in (ours, theirs)},
            "commitment_delta": commitment_delta(days[ours], days[theirs], ratio),
        }

    payload = {
        "schema_version": 1, "kind": "chassis_gap_attribution",
        "card": "CARD-CHASSIS-GAP-ATTRIBUTION-20260919",
        "captured_at": datetime.now(timezone.utc).isoformat(),
        "source": " ".join(sys.argv),
        "engine_pin": "kaggle-environments==1.32.7",
        "chassis": {label: path for label, path in registry.items()},
        "named_world_pair_count": len(NAMED_PAIRS),
        "seeds": [low, high], "episodes_expected": len(jobs), "episodes_done": len(done),
        "failed": [row for row in rows if row["status"] != "done"],
        "non_done_status_rows": [row for row in done if row["statuses"] != ["DONE", "DONE"]],
        "wall_seconds": elapsed,
        "groups": by_group,
        "episodes": done,
    }
    os.makedirs(arguments.out, exist_ok=True)
    destination = os.path.join(arguments.out, "attribution.json")
    with open(destination, "w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=1)
    summary = {spec: {key: value for key, value in group.items() if key != "commitment_days"}
               for spec, group in by_group.items()}
    print(json.dumps({"episodes_done": len(done), "wall_seconds": round(elapsed, 1),
                      "named_pairs": payload["named_world_pair_count"],
                      "groups": summary}, indent=1)[:4000])
    print("wrote", destination)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
