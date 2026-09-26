"""Drive window_ceiling over a directory of episodes, resuming over whatever is already done.

Each episode takes about twenty seconds, so a census is long enough to be interrupted. Results
append one json line per episode and a finished run is a complete file, so a restart only pays for
the episodes missing from it.
"""
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import window_ceiling as ceiling

directory = pathlib.Path(sys.argv[1])
out_path = pathlib.Path(sys.argv[2])
done = set()
if out_path.is_file():
    for line in out_path.read_text(encoding="utf-8").splitlines():
        marker = line.find('"episode"')
        if marker >= 0:
            done.add(line[marker + 11:].split('",')[0].split("\\")[-1])
        if '"SKIP' in line:
            done.add(line.split("SKIP ")[-1].split(":")[0].split("\\")[-1])

episodes = sorted(path for path in directory.glob("*.json") if path.name not in done)
print("episodes %d  already recorded %d  to run %d" % (
    len(list(directory.glob("*.json"))), len(done), len(episodes)), file=sys.stderr)
with out_path.open("a", encoding="utf-8") as handle:
    for path in episodes:
        try:
            replay_dict = ceiling.load_episode(path)
            report = ceiling.analyse(path, replay_dict)
        except Exception as error:
            handle.write('{"SKIP %s: %s: %s"}\n' % (path, type(error).__name__, error))
            handle.flush()
            continue
        handle.write(json.dumps(report, sort_keys=True) + "\n")
        handle.flush()
        print("done %s curve_unexplained %d alignment_bad %d" % (
            path.name, report["proofs"]["curve_unexplained"],
            report["proofs"]["alignment_mismatched"]), file=sys.stderr)
