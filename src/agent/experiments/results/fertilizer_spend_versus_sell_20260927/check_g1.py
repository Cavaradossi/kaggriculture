"""Gate G1 of CARD-FERTILIZER-SPEND-VERSUS-SELL-20260927: the wrapper has to be a no-op when switched off.

Two checks, because the card's gate asks for both:

    noop      build the same wrapper with the rule disabled and play it on the same band. Its action
              stream and its final cash have to equal the shipped base's, game for game, at every seed,
              examiner and seat order. Anything else means the wrapping itself, not the rule, is what
              moved the score, and then none of the gate G2 numbers mean what they claim to.
    fallback  hand the arm observations the engine will never send - missing farms, a player index past
              the end, tiles full of strings, prices as text - and require a schema-valid action back.
              Then play a season where every observation is damaged before the arm sees it, which is the
              part a shape check cannot prove: that the fallback the arm returns is one the engine accepts.

    python check_g1.py noop --seeds 8750-8757 --workers 8
    python check_g1.py fallback --seeds 8750-8757 --workers 8
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import hashlib
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import fertilizer_rule as R                                # noqa: E402
import oss_ladder as L                                     # noqa: E402

CARD = R.CARD
SCHEMA_KEYS = ("farmer", "hands", "market")


def _stream(job):
    return stream_of(*job)


def _season(job):
    return damaged_season(*job)


def stream_of(key: str, examiner: str, seed: int, seat: int) -> dict:
    """One season, reduced to the acting seat's action stream and its final cash."""
    from kaggle_environments import make
    import contextlib
    import io
    ours = R.load_agent(key)
    other = R.load_agent(R.EXAMINERS[examiner])
    agents = [None, None]
    agents[seat] = ours.agent
    agents[1 - seat] = other.agent
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        env = make("kaggriculture", configuration={"episodeSteps": 720, "seed": seed}, debug=False)
        env.run(agents)
    actions = [step[seat].get("action") for step in env.steps]
    farms = env.steps[-1][0]["observation"]["farms"]
    return {"key": key, "examiner": examiner, "seed": seed, "seat": seat,
            "steps": len(env.steps),
            "actions": len(actions),
            "digest": hashlib.sha256(
                json.dumps(actions, sort_keys=True).encode("utf-8")).hexdigest()[:16],
            "cash": int(farms[seat]["money"]),
            "statuses": sorted({str(step[seat].get("status")) for step in env.steps})}


def noop(arm: str, seeds, workers: int) -> dict:
    off = R.build(arm, enabled=False)
    base = R.build_base_key()
    jobs = [(who, examiner, seed, seat) for who in (off, base)
            for examiner in R.EXAMINERS for seed in seeds for seat in (0, 1)]
    with cf.ProcessPoolExecutor(max_workers=workers) as pool:
        rows = list(pool.map(_stream, jobs))
    per = {}
    for row in rows:
        per.setdefault((row["examiner"], row["seed"], row["seat"]), {})[row["key"]] = row
    compared = []
    for (examiner, seed, seat), pair in sorted(per.items()):
        a, b = pair.get(off), pair.get(base)
        if not a or not b:
            compared.append({"examiner": examiner, "seed": seed, "seat": seat,
                             "missing": sorted(pair.keys())})
            continue
        compared.append({"examiner": examiner, "seed": seed, "seat": seat,
                         "same_action_stream": a["digest"] == b["digest"],
                         "same_cash": a["cash"] == b["cash"],
                         "same_step_count": a["steps"] == b["steps"]})
    disagree = [c for c in compared if not (c.get("same_action_stream") and c.get("same_cash")
                                            and c.get("same_step_count"))]
    return {"card": CARD, "gate": "G1_noop", "arm": arm, "off_key": off, "shipped_base": base,
            "band": [seeds[0], seeds[-1]], "games_per_side": len(rows) // 2,
            "steps_per_season": rows[0]["steps"] if rows else None,
            "cells_compared": len(compared),
            "every_cell_identical": not disagree,
            "disagreements": disagree[:12],
            "rule_off_telemetry": "the disabled wrapper counts the turn and returns the base action"}


def malformed_observations() -> list:
    """Observations the engine never sends, each with the field the arm has to survive losing."""
    farm = {"farmer": [3, 3], "hands": [[3, 4]], "money": 100,
            "tiles": [[{"kind": "PLANT", "crop": "MELON", "watered_today": True,
                        "yield_units": 1, "fertilized_until_day": 0}]],
            "unlocked_quadrants": ["NW"], "hires_today": 0}
    good = {"day": 5, "hour": 3, "player": 0, "market": {"inventory": {}, "prices": {"MELON": 250}},
            "farms": [farm, farm], "private": {"inventories": [{"FERTILIZER": 2}, {}], "seeds": {},
                                               "shed": []},
            "town": {}, "remainingOverageTime": 10}
    cases = []
    for name, drop in (("no_farms", "farms"), ("no_private", "private"), ("no_market", "market"),
                       ("no_day", "day"), ("no_observation", None)):
        if drop is None:
            cases.append((name, {}))
        else:
            broken = {k: v for k, v in good.items() if k != drop}
            cases.append((name, broken))
    cases.append(("player_past_the_end", dict(good, player=7)))
    cases.append(("tiles_are_strings", dict(good, farms=[dict(farm, tiles=[["x", None]]), farm])))
    cases.append(("prices_are_text", dict(good, market={"inventory": {}, "prices": {"MELON": "two"}})))
    cases.append(("hands_shorter_than_units", dict(good, farms=[dict(farm, hands=[]), farm])))
    cases.append(("inventories_shorter_than_units",
                  dict(good, private={"inventories": [], "seeds": {}, "shed": []})))
    cases.append(("everything_null", {"day": None, "player": None, "farms": None, "market": None,
                                      "private": None, "town": None}))
    return cases


def check_shape(agent) -> list:
    """Return the cases where the arm did not give back a usable action."""
    bad = []
    for name, observation in malformed_observations():
        try:
            action = agent(observation, {})
        except Exception as exc:                       # noqa: BLE001 - the check is that this cannot happen
            bad.append({"case": name, "raised": repr(exc)[:120]})
            continue
        if not isinstance(action, dict) or not all(k in action for k in SCHEMA_KEYS):
            bad.append({"case": name, "shape": str(action)[:120]})
            continue
        if not all(isinstance(action[k], list) for k in SCHEMA_KEYS):
            bad.append({"case": name, "shape": str(action)[:120]})
    return bad


def damaged_season(key: str, mode: str, seed: int) -> dict:
    """Play a season where the observation is damaged on the way into the arm."""
    from kaggle_environments import make
    import contextlib
    import io
    arm = R.load_agent(key)
    other = R.load_agent(R.EXAMINERS["melon_chassis"])

    def agent(observation, configuration):
        return arm.agent(damage(dict(observation), mode), configuration)

    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        env = make("kaggriculture", configuration={"episodeSteps": 720, "seed": seed}, debug=False)
        env.run([agent, other.agent])
    farms = env.steps[-1][0]["observation"]["farms"]
    errors = [step[seat].get("error") for step in env.steps for seat in (0, 1) if step[seat].get("error")]
    tele = dict(getattr(arm.agent, "telemetry", {}) or {})
    return {"mode": mode, "seed": seed, "cash": int(farms[0]["money"]), "steps": len(env.steps),
            "errors": errors[:2], "rule_errors": tele.get("rule_errors"),
            "fallback_uses": tele.get("base_error")}


def damage(observation: dict, mode: str) -> dict:
    if mode == "clean":
        return observation
    if mode == "no_private":
        return {k: v for k, v in observation.items() if k != "private"}
    if mode == "no_market":
        return {k: v for k, v in observation.items() if k != "market"}
    if mode == "tiles_as_text":
        farms = [dict(f, tiles=[["x"] * len(row) for row in f.get("tiles") or []])
                 for f in observation.get("farms") or []]
        return dict(observation, farms=farms)
    if mode == "prices_as_text":
        market = observation.get("market") or {}
        return dict(observation, market=dict(market, prices={
            k: str(v) for k, v in (market.get("prices") or {}).items()}))
    raise SystemExit(f"unknown damage mode {mode}")


def fallback(arm: str, seeds, workers: int) -> dict:
    key = R.build(arm)
    shape_failures = check_shape(R.load_agent(key).agent)
    modes = ("clean", "no_private", "no_market", "tiles_as_text", "prices_as_text")
    jobs = [(key, mode, seed) for mode in modes for seed in seeds[:2]]
    with cf.ProcessPoolExecutor(max_workers=min(workers, len(jobs))) as pool:
        seasons = list(pool.map(_season, jobs))
    reference = {s["seed"]: s["steps"] for s in seasons if s["mode"] == "clean"}
    for season in seasons:
        season["same_length_as_clean"] = season["steps"] == reference.get(season["seed"])
    finished = all(s["same_length_as_clean"] and not s["errors"] and not s["rule_errors"]
                   for s in seasons)
    return {"card": CARD, "gate": "G1_fallback", "arm": arm, "candidate": key,
            "malformed_cases": len(malformed_observations()),
            "cases_without_a_usable_action": shape_failures,
            "steps_per_clean_season": reference,
            "seasons_with_damaged_observations": seasons,
            "every_damaged_season_finished": finished}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("stage", choices=("noop", "fallback"))
    parser.add_argument("--arm", default="idle_only", choices=R.ARMS)
    parser.add_argument("--seeds", default="8750-8757")
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument("--out")
    args = parser.parse_args()
    lo, hi = (int(value) for value in args.seeds.split("-"))
    seeds = list(range(lo, hi + 1))
    doc = noop(args.arm, seeds, args.workers) if args.stage == "noop" else fallback(
        args.arm, seeds, args.workers)
    if args.out:
        pathlib.Path(args.out).write_text(json.dumps(doc, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(doc, indent=1, ensure_ascii=False))
    passed = doc.get("every_cell_identical", doc.get("every_damaged_season_finished"))
    return 0 if passed and not doc.get("cases_without_a_usable_action") else 1


if __name__ == "__main__":
    sys.exit(main())
