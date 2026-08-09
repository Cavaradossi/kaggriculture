"""Submission packaging + artifact verification (TESTING.md PKG-001..004).

    .venv/bin/python tools/package.py                 # build, verify, smoke
    .venv/bin/python tools/package.py -o /tmp/sub.tar.gz

Three jobs, in the order SUBMIT_CHECKLIST needs them:

  1. ``build`` -- deterministic tar.gz containing exactly ``main.py`` + ``src``
     with ``main.py`` at the archive ROOT (Kaggle rejects nested roots), no
     ``__pycache__``, no ``.venv``, no absolute or parent-relative members.
  2. ``verify_params`` -- refuse to ship an artifact whose ``caps.json`` /
     ``budget.json`` is missing, unparseable or structurally wrong. PKG-004:
     the failure must be loud at BUILD time, never a silent default at runtime.
  3. ``smoke`` -- extract into an empty directory and call ``agent()`` through
     the root ``main.py`` only, with ``-S`` so nothing may come from
     site-packages.

Kept out of ``src/agent`` on purpose: this is build tooling, and §4 forbids the
agent from importing ``tools``.
"""
import argparse
import json
import os
import subprocess
import sys
import tarfile
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MEMBERS = ("main.py", "src")
EXCLUDE_DIRS = {"__pycache__", ".venv", ".git", ".pytest_cache"}
# Editor / OS droppings. Four .DS_Store files were shipping inside the tarball
# until the §4 boundary-table audit surfaced them: harmless at runtime, but they
# are not source, they are not reviewed, and they make the archive differ across
# machines for an otherwise identical tree.
EXCLUDE_NAMES = {".DS_Store", "Thumbs.db", ".gitkeep"}
MAX_BYTES = 100 * 1024 * 1024  # Kaggle submission ceiling
SMOKE_MARKER = "PKG_SMOKE "

# Minimal structural expectations for the two shipped param files.
CAPS_REQUIRED = ("env_version", "source_hash", "capabilities")


def _filter(info):
    parts = info.name.split("/")
    if any(p in EXCLUDE_DIRS for p in parts):
        return None
    if any(p in EXCLUDE_NAMES for p in parts):
        return None
    if info.name.endswith(".pyc"):
        return None
    # Deterministic archive: strip uid/gid/mtime noise so two builds of the
    # same tree hash identically.
    info.uid = info.gid = 0
    info.uname = info.gname = ""
    info.mtime = 0
    return info


def build(dest, root=ROOT):
    with tarfile.open(dest, "w:gz") as tar:
        for m in MEMBERS:
            tar.add(os.path.join(root, m), arcname=m, filter=_filter)
    return dest


def inspect(path):
    """Structural facts about an archive, for assertions."""
    with tarfile.open(path, "r:gz") as tar:
        names = tar.getnames()
    return {
        "size": os.path.getsize(path),
        "names": names,
        "has_root_main": "main.py" in names,
        "escaping": [n for n in names if n.startswith("/") or ".." in n.split("/")],
        "pycache": [n for n in names if "__pycache__" in n or n.endswith(".pyc")],
    }


def verify_params(root=ROOT):
    """Return a list of problems with the shipped params/ files (empty == ok)."""
    problems = []
    params = os.path.join(root, "src", "agent", "params")

    caps = os.path.join(params, "caps.json")
    if not os.path.exists(caps):
        problems.append("caps.json is missing at %s" % caps)
    else:
        try:
            with open(caps) as f:
                data = json.load(f)
        except (ValueError, OSError) as exc:
            problems.append("caps.json is unreadable: %s" % exc)
        else:
            if not isinstance(data, dict):
                problems.append("caps.json must be a JSON object")
            else:
                missing = [k for k in CAPS_REQUIRED if k not in data]
                if missing:
                    problems.append("caps.json missing keys: %s" % ", ".join(missing))
                elif not isinstance(data.get("capabilities"), dict) or not data["capabilities"]:
                    problems.append("caps.json has an empty 'capabilities' block")

    budget = os.path.join(params, "budget.json")
    if not os.path.exists(budget):
        problems.append("budget.json is missing at %s" % budget)
    else:
        # Reuse the runtime validator so BUILD and ONLINE agree on what "valid"
        # means -- a second, drifting copy of the schema is how bad artifacts ship.
        if ROOT not in sys.path:
            sys.path.insert(0, ROOT)
        from src.agent import budget as budget_mod
        try:
            with open(budget) as f:
                data = json.load(f)
        except (ValueError, OSError) as exc:
            problems.append("budget.json is unreadable: %s" % exc)
        else:
            err = budget_mod._validate(data, budget)
            if err:
                problems.append(err)
    return problems


_SMOKE_CHILD = r'''
import json, os, sys
sys.path.insert(0, os.getcwd())
obs = json.load(open(sys.argv[1]))
cfg = json.load(open(sys.argv[2]))
import main
a = main.agent(obs, cfg)
ok = isinstance(a, dict) and set(("farmer", "hands", "market")) <= set(a)
ext = [m for m in sys.modules.values()
       if getattr(m, "__file__", None)
       and not m.__file__.startswith(sys.prefix)
       and not m.__file__.startswith(os.getcwd())
       and "lib/python" not in m.__file__]
print("{marker}" + json.dumps({{"ok": bool(ok), "keys": sorted(a) if isinstance(a, dict) else None,
                               "outside": [m.__file__ for m in ext]}}))
'''.replace("{marker}", SMOKE_MARKER).replace("{{", "{").replace("}}", "}")


def smoke(archive, observation, configuration, python=None, no_site=True):
    """Extract into an empty dir and call agent() through the root main.py."""
    python = python or sys.executable
    tmp = tempfile.mkdtemp(prefix="pkg_smoke_")
    with tarfile.open(archive, "r:gz") as tar:
        try:
            tar.extractall(tmp, filter="data")  # 3.12+: reject unsafe members
        except TypeError:  # pragma: no cover - older interpreters
            tar.extractall(tmp)

    obs_p = os.path.join(tmp, "_obs.json")
    cfg_p = os.path.join(tmp, "_cfg.json")
    with open(obs_p, "w") as f:
        json.dump(observation, f)
    with open(cfg_p, "w") as f:
        json.dump(configuration, f)

    cmd = [python]
    if no_site:
        cmd.append("-S")  # PKG-003: prove nothing is pulled from site-packages
    cmd += ["-c", _SMOKE_CHILD, obs_p, cfg_p]

    env = {"PATH": os.environ.get("PATH", ""), "PYTHONDONTWRITEBYTECODE": "1"}
    out = subprocess.run(cmd, cwd=tmp, capture_output=True, text=True,
                         env=env, timeout=300)
    for line in out.stdout.splitlines():
        if line.startswith(SMOKE_MARKER):
            res = json.loads(line[len(SMOKE_MARKER):])
            res["extract_dir"] = tmp
            return res
    raise RuntimeError("smoke child produced no result\nstdout:\n%s\nstderr:\n%s"
                       % (out.stdout, out.stderr))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("-o", "--out", default=os.path.join(ROOT, "sub.tar.gz"))
    args = ap.parse_args()

    problems = verify_params()
    if problems:
        print("ARTIFACT VERIFY FAILED:")
        for p in problems:
            print("  -", p)
        return 1

    build(args.out)
    info = inspect(args.out)
    print("archive : %s (%.1f KiB, %d members)"
          % (args.out, info["size"] / 1024.0, len(info["names"])))
    print("root main.py : %s" % info["has_root_main"])
    print("escaping members : %s" % (info["escaping"] or "none"))
    print("pycache members  : %s" % (info["pycache"] or "none"))

    if info["size"] > MAX_BYTES:
        print("FAIL: archive exceeds the 100 MiB submission ceiling")
        return 1
    if not info["has_root_main"] or info["escaping"] or info["pycache"]:
        print("FAIL: archive layout is not submission-safe")
        return 1

    sys.path.insert(0, ROOT)
    from kaggle_environments import make
    env = make("kaggriculture", configuration={"seed": 0})
    obs = json.loads(json.dumps(env.state[0].observation))
    cfg = json.loads(json.dumps(env.configuration))
    res = smoke(args.out, obs, cfg)
    print("smoke (-S, empty dir) : ok=%s keys=%s" % (res["ok"], res["keys"]))
    if res["outside"]:
        print("FAIL: modules loaded from outside the package: %s" % res["outside"])
        return 1
    if not res["ok"]:
        print("FAIL: packaged agent did not return a valid action")
        return 1
    print("PACKAGE OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
