"""Phase 0: env fingerprint, tests, fork probe, prereg freeze."""
import hashlib
import json
import os
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

RESULTS = os.path.join(
    ROOT, "src", "agent", "experiments", "results", "windows_scaling_campaign"
)
PY = sys.executable


def _run(args, timeout=600):
    proc = subprocess.run(
        args, cwd=ROOT, capture_output=True, text=True, timeout=timeout
    )
    return {
        "args": list(args),
        "returncode": proc.returncode,
        "stdout": proc.stdout[-20000:],
        "stderr": proc.stderr[-20000:],
    }


def _sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def engine_info():
    import kaggle_environments as ke
    engine = os.path.join(os.path.dirname(ke.__file__), "envs", "kaggriculture",
                          "kaggriculture.py")
    return {
        "kaggle_environments": ke.__version__,
        "python": sys.version.split()[0],
        "executable": sys.executable,
        "engine_path": engine,
        "engine_sha256": _sha256(engine) if os.path.isfile(engine) else None,
        "platform": sys.platform,
    }


def git_info():
    def one(args):
        return subprocess.check_output(args, cwd=ROOT, text=True).strip()
    return {
        "commit": one(["git", "rev-parse", "HEAD"]),
        "commit_short": one(["git", "rev-parse", "--short", "HEAD"]),
        "branch": one(["git", "rev-parse", "--abbrev-ref", "HEAD"]),
        "dirty": bool(one(["git", "status", "--porcelain"])),
        "status": one(["git", "status", "--porcelain"]),
    }


def main():
    os.makedirs(RESULTS, exist_ok=True)
    started = time.time()
    payload = {
        "phase": 0,
        "git": git_info(),
        "engine": engine_info(),
    }
    payload["build_id"] = _run([PY, os.path.join("tools", "print_build_id.py")])
    payload["pytest"] = _run([PY, "-m", "pytest", "-q"], timeout=900)
    payload["boundary_scan"] = _run([PY, os.path.join("tools", "boundary_scan.py")],
                                    timeout=180)
    payload["fork_probe"] = _run([PY, os.path.join("tools", "campaign", "fork_probe.py")],
                                 timeout=600)
    fork_path = os.path.join(RESULTS, "fork_probe.json")
    if os.path.isfile(fork_path):
        with open(fork_path, encoding="utf-8") as fh:
            payload["fork_probe_result"] = json.load(fh)
    prereg_path = os.path.join(
        ROOT, "src", "agent", "experiments", "prereg", "windows_scaling_campaign.json"
    )
    with open(prereg_path, encoding="utf-8") as fh:
        payload["prereg"] = json.load(fh)
    payload["wall_s"] = time.time() - started
    out = os.path.join(RESULTS, "phase0.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=2)
        fh.write("\n")
    print("phase0 wrote", out)
    print("commit", payload["git"]["commit_short"])
    print("pytest", payload["pytest"]["returncode"])
    print("fork", payload.get("fork_probe_result", {}).get("fork_method"))
    ok = (
        payload["pytest"]["returncode"] == 0
        and payload["boundary_scan"]["returncode"] == 0
        and payload.get("fork_probe_result", {}).get("identity_ok")
    )
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
