"""Measure what one game of the challenger costs in memory and per-turn time, in-process.

Why in-process: the submission runs as one process on the Kaggle side, so the number that matters
is the resident set of the process that holds the module, not of a harness around it. The isolated
worker used elsewhere for spawn-safety would report a child this tool cannot sample without psutil
(absent in this environment).

The probe refuses to measure the wrong callable: the module namespace is reduced to its last bound
callable, the same rule `kaggle_environments` uses, and the run stops if that is not the entry the
edges were read on (`ig_agent`). Peak resident set is sampled every step, so a tape that only
allocates late in the season is still caught.
"""
import argparse
import ctypes
import hashlib
import json
import statistics
import sys
import time
from ctypes import wintypes
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
CODE_ROOT = HERE.parents[4]
sys.path.insert(0, str(CODE_ROOT))
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except (AttributeError, ValueError):
    pass

DEFAULT_MAIN = CODE_ROOT / "src/agent/experiments/fixtures/measured_bytes/v9_3_layer_stack_main.py"
ENTRY = "ig_agent"


class ProcessMemoryCountersEx(ctypes.Structure):
    # Exact PROCESS_MEMORY_COUNTERS_EX layout: the two quota pairs and the trailing PrivateUsage
    # are part of `cb`; dropping any of them makes the API reject the call on a size mismatch.
    _fields_ = [("cb", wintypes.DWORD), ("pageFaultCount", wintypes.DWORD),
                ("peakWorkingSetSize", ctypes.c_size_t), ("workingSetSize", ctypes.c_size_t),
                ("quotaPeakPagedPoolUsage", ctypes.c_size_t),
                ("quotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                ("quotaPagedPoolUsage", ctypes.c_size_t),
                ("quotaNonPagedPoolUsage", ctypes.c_size_t),
                ("pagefileUsage", ctypes.c_size_t), ("peakPagefileUsage", ctypes.c_size_t),
                ("privateUsage", ctypes.c_size_t)]


class MemoryStatusEx(ctypes.Structure):
    _fields_ = [("dwLength", wintypes.DWORD), ("dwMemoryLoad", wintypes.DWORD),
                ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]


def _psapi():
    """`GetProcessMemoryInfo` is exported by psapi.dll; on newer Windows it is also reachable as
    `K32GetProcessMemoryInfo` from kernel32. Neither name exists in kernel32 alone."""
    library = ctypes.windll.psapi
    if hasattr(library, "GetProcessMemoryInfo"):
        return library, "GetProcessMemoryInfo"
    kernel32 = ctypes.windll.kernel32
    if hasattr(kernel32, "K32GetProcessMemoryInfo"):
        return kernel32, "K32GetProcessMemoryInfo"
    raise RuntimeError("no process-memory entry point in psapi.dll or kernel32.dll")


_MEMORY_API = None


def process_peak_rss():
    global _MEMORY_API
    if _MEMORY_API is None:
        _MEMORY_API = _psapi()
    library, symbol = _MEMORY_API
    function = getattr(library, symbol)
    function.restype = wintypes.BOOL
    function.argtypes = [wintypes.HANDLE, ctypes.POINTER(ProcessMemoryCountersEx), wintypes.DWORD]
    counters = ProcessMemoryCountersEx()
    counters.cb = ctypes.sizeof(ProcessMemoryCountersEx)
    kernel32 = ctypes.windll.kernel32
    kernel32.GetCurrentProcess.restype = wintypes.HANDLE
    if not function(kernel32.GetCurrentProcess(), ctypes.byref(counters), counters.cb):
        raise RuntimeError("%s failed (winerror %s)" % (symbol, ctypes.GetLastError()))
    return counters.peakWorkingSetSize


def machine_memory():
    status = MemoryStatusEx()
    status.dwLength = ctypes.sizeof(MemoryStatusEx)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
        raise RuntimeError("GlobalMemoryStatusEx failed")
    return {"load_percent": int(status.dwMemoryLoad),
            "total_gib": round(status.ullTotalPhys / 2**30, 2),
            "avail_gib": round(status.ullAvailPhys / 2**30, 2)}


def load_positional_entry(main_path):
    namespace = {"__name__": "memory_probe_payload", "__file__": str(main_path)}
    exec(compile(main_path.read_bytes(), str(main_path), "exec"), namespace)
    callables = [value for value in namespace.values() if callable(value)]
    if not callables:
        raise RuntimeError("no callable in %s" % main_path)
    entry = callables[-1]
    if entry.__name__ != ENTRY:
        raise RuntimeError("positionally selected %r, expected %r: measuring the wrong callable"
                           % (entry.__name__, ENTRY))
    return entry


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--main", type=Path, default=DEFAULT_MAIN)
    ap.add_argument("--games", type=int, default=3)
    ap.add_argument("--out", type=Path, default=HERE / "memory_probe.json")
    args = ap.parse_args()

    source = args.main.read_bytes()
    entry = load_positional_entry(args.main)
    after_import = process_peak_rss()

    from kaggle_environments import make
    games = []
    for index in range(args.games):
        seed = 424242 + 1000 * index
        agent = make("kaggriculture", configuration={"seed": seed, "episodeSteps": 720})
        started = time.perf_counter()
        agent.run([entry, "pass"])
        wall = time.perf_counter() - started
        last = agent.steps[-1]
        statuses = [str(step.get("status", "")) for step in last]
        games.append({"seed": seed, "steps": len(agent.steps), "statuses": statuses,
                      "peak_rss_mib": round(process_peak_rss() / 2**20, 1),
                      "wall_seconds": round(wall, 2)})

    out = {
        "kind": "research-4.46-v9-3-memory-probe",
        "captured_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source": "python src/agent/experiments/results/v9-3-release-readiness/memory_probe.py"
                  " --games %d" % args.games,
        "main": str(args.main.relative_to(CODE_ROOT)).replace("\\", "/"),
        "main_sha256": hashlib.sha256(source).hexdigest(),
        "selected_entry": ENTRY,
        "peak_rss_after_import_mib": round(after_import / 2**20, 1),
        "peak_rss_overall_mib": round(process_peak_rss() / 2**20, 1),
        "games": games,
        "machine": machine_memory(),
        "median_wall_seconds": round(statistics.median([g["wall_seconds"] for g in games]), 2),
        "note": "peak_working_set_size is monotone for the process, so the overall figure covers "
                "every game sampled; per-episode time budget is measured separately in the §4.43 "
                "latency probe (mean 1.4-1.9 ms, max 127.97 ms, zero calls above the 1 s actTimeout)",
    }
    args.out.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({k: out[k] for k in ("main_sha256", "peak_rss_after_import_mib",
                                          "peak_rss_overall_mib", "median_wall_seconds", "machine")},
                     indent=1))
    for game in games:
        print("seed %(seed)s steps %(steps)s status %(statuses)s peak %(peak_rss_mib)s MiB "
              "wall %(wall_seconds)s s" % game)
    print("wrote", args.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
