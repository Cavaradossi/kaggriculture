"""Submission rotation planner (takeover addition: E2).

Implements the latest-2, five-slot rotation tactic from MODELING.md C.2/C.3 and
the f62e7a3 commit:

    challenger A -> re-submit champion -> challenger B -> re-submit champion
    -> daily best safe version

It is ADVISORY ONLY. This tool never calls the Kaggle API to submit (the API key
is the user's and the sandbox blocks auto-submit -- C-2). It reads the
read-only submission-limits, works out which slot the next submission should
fill, and warns if the schedule would put two experimental slots back-to-back
(the G2 operational risk). The human performs the actual upload.

Pure logic (``SLOT_TEMPLATE``, ``next_role``, ``rotation_plan``) is importable
and unit-tested; the CLI only prints a recommendation.
"""
import argparse
import json
import os
import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# The five-slot daily template. "champion" slots re-submit the known-safe best;
# the others introduce / lock in an experimental or daily-best candidate.
SLOT_TEMPLATE = ["challengerA", "champion", "challengerB", "champion", "dailyBest"]


def next_role(num_today):
    """Which slot role the (num_today)-th submission of the day fills."""
    if num_today < 0:
        return None
    return SLOT_TEMPLATE[num_today % len(SLOT_TEMPLATE)]


def rotation_plan(submissions_today, limits, champion_id, candidate_id):
    """Recommend the next submission slot.

    ``submissions_today`` -- count of submissions already made today.
    ``limits`` -- dict with ``numToday``, ``numAllowedNow``, ``numTotal``.
    ``champion_id`` -- id of the known-safe best submission to re-play on
        champion slots (or None if not yet established).
    ``candidate_id`` -- the new experimental/daily-best submission to push on
        non-champion slots (or None).

    Returns a dict: {next_role, recommend_id, blocked, reason, warn}.
    """
    num_today = int(submissions_today)
    remaining = int(limits.get("numAllowedNow", 0))
    if remaining <= 0:
        return {
            "next_role": None,
            "recommend_id": None,
            "blocked": True,
            "reason": "no submissions currently allowed (used today=%d)" % num_today,
            "warn": None,
        }
    role = next_role(num_today)
    prev_role = next_role(num_today - 1)
    warn = None
    if role != "champion" and prev_role is not None and prev_role != "champion":
        warn = ("two experimental slots in a row (%s after %s); the template "
                "requires a champion re-submission between them" % (role, prev_role))
    if role == "champion":
        recommend_id = champion_id
        reason = "re-submit champion (lock safe baseline)" if champion_id else \
            "champion slot but no champion established yet"
    else:
        recommend_id = candidate_id
        reason = "push %s candidate" % role
    return {
        "next_role": role,
        "recommend_id": recommend_id,
        "blocked": False,
        "reason": reason,
        "warn": warn,
    }


def _read_limits_via_cli():
    """Read-only: call the Kaggle CLI for submission limits. May return None."""
    try:
        out = subprocess.run(
            [".venv/bin/kaggle", "competitions", "submission-limits",
             "kaggriculture", "--json"],
            cwd=ROOT, capture_output=True, text=True, timeout=60,
        )
        if out.returncode == 0 and out.stdout.strip():
            return json.loads(out.stdout)
    except Exception:
        return None
    return None


def main(argv=None):
    ap = argparse.ArgumentParser(description="Submission rotation planner (advisory)")
    ap.add_argument("--num-today", type=int, default=0)
    ap.add_argument("--num-allowed-now", type=int, default=None,
                    help="Override the daily-allowed count (else read via CLI)")
    ap.add_argument("--num-total", type=int, default=None)
    ap.add_argument("--champion-id", default=None)
    ap.add_argument("--candidate-id", default=None)
    ap.add_argument("--read-limits", action="store_true",
                    help="Read submission-limits from the Kaggle CLI (read-only)")
    args = ap.parse_args(argv)

    limits = {"numToday": args.num_today,
              "numAllowedNow": args.num_allowed_now if args.num_allowed_now is not None else 0,
              "numTotal": args.num_total if args.num_total is not None else 0}
    if args.read_limits:
        cli = _read_limits_via_cli()
        if cli:
            limits.update({k: cli.get(k, limits[k]) for k in ("numToday", "numAllowedNow", "numTotal")})
            print("(read limits from Kaggle CLI)")
    # The CLI's numAllowedNow is the number of submissions REMAINING now, not
    # the daily ceiling.  Use the CLI's numToday as well when --read-limits is
    # selected so the slot role cannot drift from the real day state.
    effective_today = int(limits.get("numToday", args.num_today))
    plan = rotation_plan(effective_today, limits, args.champion_id, args.candidate_id)
    print(json.dumps(plan, indent=2))
    if plan["warn"]:
        print("WARNING:", plan["warn"])
    if plan["blocked"]:
        print("BLOCKED:", plan["reason"])
    else:
        print("Next action: fill '%s' slot with submission %s"
              % (plan["next_role"], plan["recommend_id"]))
        print("(This tool only advises. Perform the upload manually.)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
