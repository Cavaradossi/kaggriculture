"""Submission packaging + artifact verification (TESTING.md PKG-001..004).

    .venv/bin/python tools/package.py                 # build, verify, smoke
    .venv/bin/python tools/package.py -o /tmp/sub.tar.gz

Three jobs, in the order SUBMIT_CHECKLIST needs them:

  1. ``build`` -- deterministic tar.gz containing production ``main.py``
     plus ``actions.json`` and ``LICENSE.txt`` when those files exist at the
     repo root; explicit ``legacy=True`` includes the legacy entrypoint plus
     ``src`` with ``main.py`` at the archive ROOT (Kaggle rejects nested
     roots), no ``__pycache__``, no ``.venv``, no absolute or parent-relative
     members.
  2. ``verify_params`` -- refuse to ship an artifact whose ``caps.json`` /
     ``budget.json`` / ``strategy.json`` is missing, unparseable or structurally wrong. PKG-004:
     the failure must be loud at BUILD time, never a silent default at runtime.
  3. ``smoke`` -- extract into an empty directory and call ``agent()`` through
     the root ``main.py`` only, with ``-S`` so nothing may come from
     site-packages.

Kept out of ``src/agent`` on purpose: this is build tooling, and §4 forbids the
agent from importing ``tools``.
"""
import argparse
import hashlib
import json
import os
import subprocess
import sys
import tarfile
import tempfile
import gzip

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MEMBERS = ("main.py", "src")
PRODUCTION_SIDECARS = ("actions.json", "LICENSE.txt")
EXCLUDE_DIRS = {"__pycache__", ".venv", ".git", ".pytest_cache", "experiments"}
# `src/agent/experiments/*` are dev-only evidence JSONs (win-rate gates, A/B
# reports). They are not imported by the agent at runtime (verified: no runtime
# `import ...experiments`), so they must never ship in the submission. Bundling
# them also made the archive SHA drift every time an evidence file was added.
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


def build(dest, root=ROOT, legacy=False):
    """Build production shop-router-0909 by default; legacy includes src/."""
    with open(dest, "wb") as output, gzip.GzipFile(
            filename="", mode="wb", fileobj=output, mtime=0) as compressed, \
            tarfile.open(fileobj=compressed, mode="w") as tar:
        if legacy:
            members = MEMBERS
            for m in members:
                source = os.path.join(root, m)
                if m == "main.py":
                    source = os.path.join(root, "legacy_main.py")
                for path, arcname in _publishable_entries(source, m):
                    tar.add(path, arcname=arcname, recursive=False, filter=_filter)
        else:
            tar.add(os.path.join(root, "main.py"), arcname="main.py", filter=_filter)
            for name in PRODUCTION_SIDECARS:
                source = os.path.join(root, name)
                if os.path.isfile(source):
                    tar.add(source, arcname=name, filter=_filter)
    return dest


def build_from_dir(dest, directory):
    """Package an IsolatedFileAgent directory without touching repo-root production.

    Ships ``main.py`` plus ``actions.json`` / ``LICENSE.txt`` when those files
    exist beside it. Used for a challenger copy that must not replace root
    ``main.py``.
    """
    directory = os.path.abspath(directory)
    main_py = os.path.join(directory, "main.py")
    if not os.path.isfile(main_py):
        raise FileNotFoundError("main.py missing in %s" % directory)
    sidecars = []
    for name in PRODUCTION_SIDECARS:
        path = os.path.join(directory, name)
        if os.path.isfile(path):
            sidecars.append(path)
    return build_file_agent(dest, main_py, sidecars=sidecars)


def build_file_agent(dest, main_py, sidecars=None):
    """Build a file-agent archive with optional root sidecars.

    Production ``build()`` ships ``main.py`` plus ``actions.json`` and
    ``LICENSE.txt`` when those files exist at the repo root.
    """
    extra = list(sidecars or [])
    names = ["main.py"]
    for path in extra:
        name = os.path.basename(path)
        if name in names:
            raise ValueError("duplicate archive member %s" % name)
        names.append(name)
    with open(dest, "wb") as output, gzip.GzipFile(
            filename="", mode="wb", fileobj=output, mtime=0) as compressed, \
            tarfile.open(fileobj=compressed, mode="w") as tar:
        tar.add(main_py, arcname="main.py", filter=_filter)
        for path in extra:
            tar.add(path, arcname=os.path.basename(path), filter=_filter)
    return dest


def _publishable_entries(path, arcname):
    """Yield package members while omitting directories with no shipped files."""
    if os.path.isdir(path):
        children = []
        for name in sorted(os.listdir(path)):
            child = os.path.join(path, name)
            child_arcname = arcname + "/" + name
            if name in EXCLUDE_DIRS or name in EXCLUDE_NAMES or name.endswith(".pyc"):
                continue
            children.extend(_publishable_entries(child, child_arcname))
        return ([(path, arcname)] + children) if children else []
    basename = os.path.basename(path)
    if basename in EXCLUDE_NAMES or basename.endswith(".pyc"):
        return []
    return [(path, arcname)]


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


def canonical_content_sha256_v1(path):
    """Legacy hash of sorted regular-member names and bytes."""
    digest = hashlib.sha256()
    with tarfile.open(path, "r:gz") as tar:
        members = sorted((m for m in tar.getmembers() if m.isfile()),
                         key=lambda item: item.name)
        for member in members:
            payload = tar.extractfile(member).read()
            name = member.name.encode("utf-8")
            digest.update(len(name).to_bytes(8, "big"))
            digest.update(name)
            digest.update(len(payload).to_bytes(8, "big"))
            digest.update(payload)
    return digest.hexdigest()


def canonical_content_sha256_v2(path):
    """Canonical v2 hash including archive structure and link metadata."""
    digest = hashlib.sha256()
    with tarfile.open(path, "r:gz") as tar:
        members = sorted(tar.getmembers(), key=lambda item: item.name)
        for member in members:
            name = member.name.encode("utf-8")
            if member.isdir():
                kind, payload = b"d", b""
            elif member.issym():
                kind, payload = b"l", member.linkname.encode("utf-8")
            elif member.islnk():
                kind, payload = b"h", member.linkname.encode("utf-8")
            elif member.isfile():
                kind = b"f"
                payload = tar.extractfile(member).read()
            else:
                kind, payload = b"?", b""
            digest.update(kind)
            digest.update(len(name).to_bytes(8, "big")); digest.update(name)
            digest.update(int(member.mode).to_bytes(4, "big", signed=False))
            digest.update(len(payload).to_bytes(8, "big")); digest.update(payload)
    return digest.hexdigest()


def canonical_content_sha256_v3(path):
    """Stable canonical hash independent of archive mode bits."""
    digest = hashlib.sha256()
    with tarfile.open(path, "r:gz") as tar:
        members = sorted(tar.getmembers(), key=lambda item: item.name)
        for member in members:
            name = member.name.encode("utf-8")
            if member.isdir():
                kind, payload = b"d", b""
            elif member.issym():
                kind, payload = b"l", member.linkname.encode("utf-8")
            elif member.islnk():
                kind, payload = b"h", member.linkname.encode("utf-8")
            elif member.isfile():
                kind = b"f"
                payload = tar.extractfile(member).read()
            else:
                kind, payload = b"?", b""
            digest.update(kind)
            digest.update(len(name).to_bytes(8, "big"))
            digest.update(name)
            digest.update(len(payload).to_bytes(8, "big"))
            digest.update(payload)
    return digest.hexdigest()


canonical_content_sha256 = canonical_content_sha256_v3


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

    strategy = os.path.join(params, "strategy.json")
    if not os.path.exists(strategy):
        problems.append("strategy.json is missing at %s" % strategy)
    else:
        try:
            with open(strategy) as f:
                data = json.load(f)
        except (ValueError, OSError) as exc:
            problems.append("strategy.json is unreadable: %s" % exc)
        else:
            from src.agent import strategy as strategy_mod
            err = strategy_mod._validate(data, strategy)
            if err:
                problems.append(err)
    return problems


# SUB-001. This child must resolve the agent the way Kaggle does, not the way a
# developer would. `import main; main.agent(...)` is the obvious spelling and it
# is exactly what let the zero-action submission through: it asks for the
# function by NAME, whereas kaggle_environments.agent.get_last_callable asks for
#
#     [v for v in env.values() if callable(v)][-1]
#
# -- the last callable bound at module scope, whatever it happens to be -- and
# then calls it with `args[: fn.__code__.co_argcount]`. When main.py ended with
# `print_build_id`, Kaggle selected that, called it with zero arguments, got
# None back, and the engine substituted the default PASS for all 720 turns. The
# name-based smoke test stayed green throughout. So: resolve by position, assert
# the winner really is `agent/2`, and reject the default action as a result.
_EMPTY_ACTION = {"farmer": ["PASS"], "hands": [], "market": []}

_SMOKE_CHILD = r'''
import json, os, sys
sys.path.insert(0, os.getcwd())
obs = json.load(open(sys.argv[1]))
cfg = json.load(open(sys.argv[2]))

raw = open("main.py").read()
env = {}
exec(compile(raw, os.path.abspath("main.py"), "exec"), env)
callables = [v for v in env.values() if callable(v)]
sel = callables[-1] if callables else None
name = getattr(sel, "__name__", None)
argcount = getattr(getattr(sel, "__code__", None), "co_argcount", None)

a = sel(*[obs, cfg][:argcount]) if sel is not None and argcount is not None else None
ok = isinstance(a, dict) and set(("farmer", "hands", "market")) <= set(a)
empty = a == {"farmer": ["PASS"], "hands": [], "market": []}
ext = [m for m in sys.modules.values()
       if getattr(m, "__file__", None)
       and not m.__file__.startswith(sys.prefix)
       and not m.__file__.startswith(os.getcwd())
       and "lib/python" not in m.__file__]
print("__MARKER__" + json.dumps({"ok": bool(ok), "selected": name, "argcount": argcount,
                                 "empty": bool(empty),
                                 "keys": sorted(a) if isinstance(a, dict) else None,
                                 "outside": [m.__file__ for m in ext]}))
'''.replace("__MARKER__", SMOKE_MARKER)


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
    ap.add_argument("--legacy", action="store_true", help="package the retained Hungarian policy")
    ap.add_argument("--from-dir", help="package IsolatedFileAgent dir instead of repo-root production")
    args = ap.parse_args()

    if args.from_dir and args.legacy:
        print("FAIL: --from-dir cannot be combined with --legacy")
        return 1

    problems = verify_params() if args.legacy else []
    if problems:
        print("ARTIFACT VERIFY FAILED:")
        for p in problems:
            print("  -", p)
        return 1

    if args.from_dir:
        build_from_dir(args.out, args.from_dir)
    else:
        build(args.out, legacy=args.legacy)
    info = inspect(args.out)
    print("archive : %s (%.1f KiB, %d members)"
          % (args.out, info["size"] / 1024.0, len(info["names"])))
    print("root main.py : %s" % info["has_root_main"])
    print("escaping members : %s" % (info["escaping"] or "none"))
    print("pycache members  : %s" % (info["pycache"] or "none"))
    print("canonical sha256 : %s" % canonical_content_sha256(args.out))

    if info["size"] > MAX_BYTES:
        print("FAIL: archive exceeds the 100 MiB submission ceiling")
        return 1
    if not info["has_root_main"] or info["escaping"] or info["pycache"]:
        print("FAIL: archive layout is not submission-safe")
        return 1
    if not args.legacy and "actions.json" not in info["names"]:
        print("FAIL: production package must include actions.json beside main.py")
        return 1

    sys.path.insert(0, ROOT)
    from kaggle_environments import make
    env = make("kaggriculture", configuration={"seed": 0})
    obs = json.loads(json.dumps(env.state[0].observation))
    cfg = json.loads(json.dumps(env.configuration))
    res = smoke(args.out, obs, cfg)
    print("smoke (-S, empty dir) : ok=%s keys=%s" % (res["ok"], res["keys"]))
    print("kaggle-selected callable : %s/%s" % (res["selected"], res["argcount"]))
    if res["outside"]:
        print("FAIL: modules loaded from outside the package: %s" % res["outside"])
        return 1
    # SUB-001: Kaggle takes the LAST callable in main.py's globals and truncates
    # the args to its co_argcount. Anything other than `agent` taking exactly
    # (observation, configuration) means the submission will run something else.
    if res["selected"] != "agent" or res["argcount"] != 2:
        print("FAIL: Kaggle would call %r with %s arg(s), not agent(observation, "
              "configuration). `agent` must be the LAST callable bound in main.py."
              % (res["selected"], res["argcount"]))
        return 1
    if not res["ok"]:
        print("FAIL: packaged agent did not return a valid action")
        return 1
    # A schema-valid action is not enough: the engine's default PASS is also
    # schema-valid, which is precisely how 720 no-op turns scored as a green
    # package. On a fresh board the agent has money and empty land, so a
    # do-nothing first turn means the pipeline is not actually running.
    if res["empty"]:
        print("FAIL: packaged agent returned the default PASS action on step 0 "
              "(farmer PASS, no hands, no market). This is the zero-action "
              "signature -- the agent pipeline is not running.")
        return 1
    print("PACKAGE OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
