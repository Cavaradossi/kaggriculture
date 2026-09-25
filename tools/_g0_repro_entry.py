"""G0 part 2: the pipe18 entry must reproduce the frozen chassis's cached cash exactly.

Loads pipe18-base/main.py as the candidate against the same two examiners the ladder
cached it against, over band 6472-6479 both seats, and compares per-game cash to the
cache rows. Not a re-measurement of strength -- a byte/determinism proof for the switch.
"""
import contextlib, io, json, os, sys, pathlib, importlib.util
os.environ["PYTHONHASHSEED"] = "0"

MAIN = pathlib.Path(r"D:/project/kaggriculture")
CACHE = MAIN / ".research/oss_reproduce_20260921/ladder"
PAYLOADS = MAIN / ".research/oss_reproduce_20260921/payloads"
CHASSIS = pathlib.Path(r"D:/project/Kaggriculture.pipe18-base/main.py")
ANCHOR = MAIN / ".research/pipe18/pipe18_main.py"
SEEDS = list(range(6472, 6480))
EXAMINERS = {"118f1ca60b4d": PAYLOADS / "118f1ca60b4d",   # shipping entry (dir pack)
             "80b97ae30c0f": PAYLOADS / "80b97ae30c0f.py"}  # public-layer leader


def load(path, name):
    target = pathlib.Path(path)
    added = None
    if target.is_dir():
        sys.path.insert(0, str(target)); added = str(target); target = target / "main.py"
    spec = importlib.util.spec_from_file_location(name, str(target))
    mod = importlib.util.module_from_spec(spec); sys.modules[name] = mod
    try:
        spec.loader.exec_module(mod)
    finally:
        if added and added in sys.path:
            sys.path.remove(added)
    return mod


def run(left_path, right_path, left_label, right_label, seed, seat):
    names = [f"L{seed}{seat}", f"R{seed}{seat}"]
    from kaggle_environments import make
    agents = [None, None]
    agents[seat] = load(left_path, names[0]).agent
    agents[1 - seat] = load(right_path, names[1]).agent
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        env = make("kaggriculture", configuration={"episodeSteps": 720, "seed": seed}, debug=False)
        env.run(agents)
    farms = env.steps[-1][0]["observation"]["farms"]
    bad = [t for t, st in enumerate(env.steps) for s in st
           if isinstance(s, dict) and s.get("status") not in (None, "ACTIVE", "DONE")]
    for n in names:
        sys.modules.pop(n, None)
    return {"left": left_label, "right": right_label, "seed": seed, "seat": seat,
            "cash": [int(farms[0]["money"]), int(farms[1]["money"])], "bad": bad}


def cached(opponent, seed, seat):
    # cache key: <opp>__pipe18__<seed>__<seat>@a4a563c66ea8.json, left=opponent, right=pipe18
    for p in (CACHE / f"{opponent}__pipe18__{seed}__{seat}@a4a563c66ea8.json",
              CACHE / f"{opponent}__pipe18__{seed}__{seat}.json"):
        if p.exists():
            return json.loads(p.read_text(encoding="utf-8"))
    return None


chassis_sha = __import__("hashlib").sha256(CHASSIS.read_bytes()).hexdigest()[:12]
anchor_sha = __import__("hashlib").sha256(ANCHOR.read_bytes()).hexdigest()[:12]
print(f"entry main.py sha12={chassis_sha}  anchor pipe18 sha12={anchor_sha}  identical={chassis_sha==anchor_sha}")

mismatches = []
bad_rows = 0
n = 0
for opp, opp_path in EXAMINERS.items():
    for seed in SEEDS:
        for seat in (0, 1):
            # candidate (chassis entry) takes the pipe18 side; opponent takes the other.
            # reproduce orientation: cache stored left=opp at index seat when seat==... but cache
            # used left=opp,right=pipe18 with agents[seat]=left. We re-run with same layout.
            row = run(opp_path, CHASSIS, opp, "pipe18-entry", seed, seat)
            n += 1
            if row["bad"]:
                bad_rows += 1
            c = cached(opp, seed, seat)
            if c is None:
                mismatches.append((opp, seed, seat, "NO-CACHE-ROW"))
                continue
            # cache: cash[seat] is left(opp) money because agents[seat]=left=opp
            opp_cash = c["cash"][seat]
            pipe_cash = c["cash"][1 - seat]
            got_opp = row["cash"][seat]      # row left=opp at index seat
            got_pipe = row["cash"][1 - seat]
            if (got_opp, got_pipe) != (opp_cash, pipe_cash):
                mismatches.append((opp, seed, seat, f"cached opp={opp_cash} pipe={pipe_cash} vs got opp={got_opp} pipe={got_pipe}"))

print(f"reproduced {n} games, bad_rows={bad_rows}, mismatches={len(mismatches)}")
for m in mismatches:
    print("  MISMATCH", m)
print("G0-REPRO", "PASS" if (not mismatches and bad_rows == 0) else "FAIL")
