"""Does each switched-off guard layer change our own actions, before asking whether it pays?

Registered in section 4.56 as stop condition 1. This carries no verdict about strength: it asks only
whether a flag has any effect on the action stream. A layer that never fires cannot be gated, and 256
paired games spent on it would measure the harness instead of the mechanism.

The comparison had to be redesigned before it ran. Putting an arm and the control in the SAME episode as
opponents cannot work: two players in one game occupy different positions and resources, so their action
streams differ even when the bytes are identical, and "zero differences" would then be unreachable by
construction. So every run here is **(subject, pass, seat 0, seed s)**, and the arm's stream is compared
against the control's stream under exactly the same conditions. Deterministic engine plus identical input
means the only way the two can differ is the flag.

A determinism run (control against pass twice on one seed) is included because the whole test is only as
good as that assumption.
"""
import argparse
import concurrent.futures as cf
import contextlib
import hashlib
import io
import json
import os
import pathlib
import sys
from datetime import datetime, timezone

os.environ["PYTHONHASHSEED"] = "0"
ROOT = pathlib.Path(os.environ.get("KAG_OSS_LADDER_ROOT") or "D:/project/kaggriculture")
# Order matters: KAG_OSS_LADDER_ROOT points at the machine's *data* root, which is a second checkout, and
# that checkout sits on an older branch whose tools/oss_ladder.py has no kaggle_entry at all. Insert the
# data root first and this branch's tools last so the current code wins over the stale copy.
BRANCH_ROOT = pathlib.Path(__file__).resolve().parents[5]
for candidate in (str(ROOT / "tools"), str(BRANCH_ROOT / "tools")):
    if candidate not in sys.path:
        sys.path.insert(0, candidate)
import oss_ladder as _check  # noqa: E402  fail loudly rather than silently using a stale branch's copy
if not hasattr(_check, "kaggle_entry"):
    raise SystemExit("imported oss_ladder from %s, which has no kaggle_entry; expected %s"
                     % (_check.__file__, BRANCH_ROOT / "tools" / "oss_ladder.py"))

PAYLOADS = ROOT / ".research/oss_reproduce_20260921/payloads"
CONTROL = "36812d632b18"
SEAT = 0
STEPS_PER_DAY = 24


def _play(job):
    arm, seed, repeat = job
    import oss_ladder
    from kaggle_environments import make
    entry = oss_ladder.kaggle_entry(PAYLOADS / (arm + ".py"))
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        env = make("kaggriculture", configuration={"episodeSteps": 720, "seed": int(seed)}, debug=False)
        env.run([entry, "pass"])
    steps = env.steps
    stream = [json.dumps(step[SEAT].get("action") or {}, sort_keys=True) for step in steps[1:]]
    return {"arm": arm, "seed": int(seed), "repeat": repeat, "stream_sha256_12":
            hashlib.sha256("|".join(stream).encode("utf-8")).hexdigest()[:12],
            "actions": stream, "steps": len(stream),
            "money": int(steps[-1][0]["observation"]["farms"][SEAT]["money"]),
            "statuses": [str(state.get("status", "")) for state in steps[-1]]}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--arms", default="arm_budget_guard_on,arm_room_guard_on,arm_clamp_sells_on,"
                                         "arm_dead_stock_on,arm_terminal_liquidation_on,arm_front_run_on")
    parser.add_argument("--seeds", default="35000,35001,35002,35003,35004,35005,35006,35007")
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument("--out", required=True, type=pathlib.Path)
    args = parser.parse_args(argv)

    seeds = [int(seed) for seed in args.seeds.split(",") if seed.strip()]
    arms = [arm for arm in args.arms.split(",") if arm.strip()]
    jobs = ([(CONTROL, seed, 0) for seed in seeds] + [(CONTROL, seeds[0], 1)]
            + [(arm, seed, 0) for arm in arms for seed in seeds])
    with cf.ProcessPoolExecutor(max_workers=args.workers) as pool:
        rows = list(pool.map(_play, jobs))
    keyed = {(row["arm"], row["seed"], row["repeat"]): row for row in rows}
    control = {row["seed"]: row for row in rows if row["arm"] == CONTROL and row["repeat"] == 0}
    twice = [keyed[(CONTROL, seeds[0], 0)], keyed[(CONTROL, seeds[0], 1)]]
    deterministic = (twice[0]["stream_sha256_12"] == twice[1]["stream_sha256_12"]
                     and twice[0]["money"] == twice[1]["money"])
    summary = []
    for arm in arms:
        differing = []
        for seed in seeds:
            row = keyed[(arm, seed, 0)]
            base = control[seed]["actions"]
            count = sum(1 for index in range(min(len(base), len(row["actions"])))
                        if base[index] != row["actions"][index])
            differing.append({"seed": seed, "differing_steps": count,
                              "first_differing_step": next((index + 1 for index in
                                                            range(len(base))
                                                            if base[index] != row["actions"][index]), None),
                              "money_arm": row["money"], "money_control": control[seed]["money"],
                              "statuses_clean": row["statuses"] == ["DONE", "DONE"]})
        counts = [item["differing_steps"] for item in differing]
        summary.append({"arm": arm, "seeds": len(differing),
                        "differing_steps_min": min(counts), "differing_steps_max": max(counts),
                        "fired_on_every_seed": all(count > 0 for count in counts),
                        "first_differing_step": min([item["first_differing_step"] for item in differing
                                                     if item["first_differing_step"]], default=None),
                        "money_delta_per_seed": [item["money_arm"] - item["money_control"]
                                                 for item in differing],
                        "all_clean": all(item["statuses_clean"] for item in differing),
                        "per_seed": differing})
    payload = {"kind": "guard_layer_firing_check",
               "captured_at": datetime.now(timezone.utc).isoformat(),
               "source": " ".join([sys.executable, "src/agent/experiments/results/guard-layer-firing-gate/"
                                                  "firing_probe.py", *(argv or [])]),
               "control": CONTROL, "seat": SEAT, "opponent": "pass", "seeds": seeds,
               "determinism_control_replayed_identically": deterministic,
               "verdict_rule": "differing steps 0 on every seed means INERT_AT_THIS_INPUT and buys no gate "
                               "games; any step difference means the layer is reachable, which is not a "
                               "statement about value",
               "summary": summary}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(payload, indent=1) + "\n", encoding="utf-8")
    print("determinism (control replayed on seed %d): %s" % (seeds[0], "IDENTICAL" if deterministic
                                                             else "DIFFERS - readings are void"))
    for item in sorted(summary, key=lambda row: -row["differing_steps_max"]):
        print("  %-28s differing steps %4d-%4d  fires on %d/%d seeds  first at step %s  money delta %s"
              % (item["arm"], item["differing_steps_min"], item["differing_steps_max"],
                 sum(1 for seed in item["per_seed"] if seed["differing_steps"] > 0), item["seeds"],
                 item["first_differing_step"],
                 ["%+d" % delta for delta in item["money_delta_per_seed"]][:3]))
    print("written:", args.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
