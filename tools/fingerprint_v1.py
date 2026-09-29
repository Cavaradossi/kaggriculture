"""Compute fingerprint_v1 for one candidate entry point.

Definition: run [candidate, "pass"] in pinned kaggle_environments 1.32.7 via
make("kaggriculture", configuration={"seed": S}) for seeds 424242 and 777001;
digest = sha256 over json.dumps of the sorted-key both-seat action stream
(steps[i][seat].action for i in 1..last, seat in (0, 1)), first 16 hex per seed.
Canonical output: fingerprint_v1:<seed1_hex16>:<seed2_hex16>.

Dict iteration order depends on PYTHONHASHSEED, which is fixed at interpreter
start, so this tool re-executes itself with PYTHONHASHSEED=0 when launched
without it. Offline-only release tooling; never imported by online code.
"""
import argparse
import hashlib
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SEEDS = (424242, 777001)


def _reraise_with_hash_seed_zero():
    env = os.environ.copy()
    env["PYTHONHASHSEED"] = "0"
    proc = subprocess.run([sys.executable, *sys.argv], env=env, cwd=ROOT)
    raise SystemExit(proc.returncode)


def digest_stream(steps):
    stream = [[steps[index][seat].get("action") for seat in (0, 1)]
              for index in range(1, len(steps))]
    return hashlib.sha256(json.dumps(stream, sort_keys=True).encode("utf-8")).hexdigest()


def fingerprint_main(main_path, entry_rule="positional"):
    """Digest the action stream of the callable the platform would actually run.

    `entry_rule` defaults to "positional" - the last callable bound at module scope, which is what
    kaggle_environments selects - because the identity recorded here has to be the identity of the
    thing that goes online. The name rule is still selectable so an older row can be re-derived:
    measured 2026-09-29 on `36812d632b18`, whose module binds a captured parent under the name
    `agent` and its own layer under `ig_agent`; a name-rule fingerprint would have recorded the
    parent and the guard would then have certified the wrong package as itself.
    """
    from kaggle_environments import make
    from tools.isolated_file_agent import IsolatedFileAgent

    folder = os.path.dirname(os.path.abspath(main_path))
    prefixes = []
    entries = []
    for seed in SEEDS:
        with IsolatedFileAgent(main_path, reload_on_reset=True, entry_rule=entry_rule) as agent:
            entries.append(getattr(agent, "entry_name", "<unknown>"))
            environment = make("kaggriculture", configuration={"seed": int(seed)})
            environment.run([agent, "pass"])
        statuses = [str(step.get("status", "")) for step in environment.steps[-1]]
        if statuses != ["DONE", "DONE"]:
            raise ValueError("probe episode did not finish cleanly: %s" % statuses)
        prefixes.append(digest_stream(environment.steps)[:16])
    if len(set(entries)) > 1:
        raise ValueError("the selected entry changed between probes: %s" % entries)
    return {"folder": folder, "seeds": list(SEEDS), "entry_rule": entry_rule,
            "selected_entry": entries[0],
            "fingerprint_v1": "fingerprint_v1:" + ":".join(prefixes)}


def main(argv=None):
    if os.environ.get("PYTHONHASHSEED") != "0":
        _reraise_with_hash_seed_zero()
    if ROOT not in sys.path:
        sys.path.insert(0, ROOT)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("main_path", help="entry main.py of the candidate package folder")
    parser.add_argument("--entry-rule", default="positional", choices=("positional", "name"),
                        help="how to pick the callable: the platform's last-bound-callable rule "
                             "(default), or the older name rule that looks for `agent` first")
    args = parser.parse_args(argv)
    row = fingerprint_main(args.main_path, entry_rule=args.entry_rule)
    print(json.dumps(row, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
