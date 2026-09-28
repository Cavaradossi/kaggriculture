"""Re-measure the two v53 edges that the record quotes, with the entry Kaggle actually runs.

Found 2026-09-28 22:16Z: `oss_ladder.one()` used to take `module.agent`, while the uploaded package runs
the LAST module-level callable. For v53 (`20fe549dd457`) those are different functions - `agent` versus
`_e363_agent` - and on two pilot seeds the v53 side differed by 109 and 37 coins while the other side was
byte-identical. So the +966 (valve-off vs v53) and +664 (nb3 vs v53) readings on record measured a callable
the live package never runs.

This driver plays the same seeds into a scratch cache: it does not write the shared ladder cache and it
does not consume a new seed band, because the point is to re-measure the same comparison under the corrected
entry, not to add independent evidence. Payload resolution still comes from the real store; only CACHE is
redirected.
"""
import json
import multiprocessing
import sys
from pathlib import Path

SCRATCH = Path(r"D:\project\kaggriculture-wt\edge-additivity-check\.scratch\entry_fixed_cache")
PAIRS = [("75fa1c89dde4", "20fe549dd457", range(15000, 15513)),
         ("e9f4024bd018", "20fe549dd457", range(11026, 11539))]


def setup():
    sys.path.insert(0, r"D:/project/kaggriculture-wt/edge-additivity-check")
    from tools import oss_ladder
    oss_ladder.CACHE = SCRATCH
    return oss_ladder


def run(job):
    oss_ladder = setup()
    return oss_ladder.one(job)


if __name__ == "__main__":
    SCRATCH.mkdir(parents=True, exist_ok=True)
    jobs = []
    for left, right, seeds in PAIRS:
        for seed in seeds:
            for seat in (0, 1):
                jobs.append((left, right, seed, seat))
    print("jobs: %d -> %s" % (len(jobs), SCRATCH), flush=True)
    done = errors = 0
    with multiprocessing.Pool(processes=12, initializer=setup) as pool:
        for row in pool.imap_unordered(run, jobs, chunksize=4):
            done += 1
            errors += 1 if row.get("error") else 0
            if done % 200 == 0:
                print("  %d/%d done, %d errors" % (done, len(jobs), errors), flush=True)
    print("finished: %d rows, %d errors" % (done, errors))
    Path(SCRATCH / "run-summary.json").write_text(json.dumps(
        {"rows": done, "errors": errors, "pairs": [[p[0], p[1], p[2].start, p[2].stop - 1] for p in PAIRS]},
        indent=1), encoding="utf-8")
