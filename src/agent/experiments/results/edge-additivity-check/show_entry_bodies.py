"""What did the ladder actually call for population and v53? Print both function sources."""
import re
import sys

sys.path.insert(0, r"D:/project/kaggriculture-wt/edge-additivity-check")
from tools import oss_ladder as L  # noqa: E402


def body(src, name):
    m = re.search(r"(?m)^def " + re.escape(name) + r"\(", src)
    if not m:
        return None
    rest = src[m.start():]
    stop = re.search(r"(?m)^(def |class |@|[A-Za-z_]+ = )", rest[rest.index("\n") + 1:])
    return rest[:rest.index("\n") + 1 + (stop.start() if stop else 400)]


for stem, label, names in (("98df1455ad92", "population", ("agent", "v15_submission_entry")),
                           ("20fe549dd457", "v53", ("agent", "_e363_agent"))):
    src = open(L.resolve(stem), encoding="utf-8").read()
    print("== %s %s  (%d bytes, %d lines)" % (label, stem, len(src), src.count("\n")))
    for name in names:
        b = body(src, name)
        print("   def %s:" % name)
        print("      " + (b.strip().replace("\n", "\n      ")[:700] if b else "ABSENT"))
    print()
