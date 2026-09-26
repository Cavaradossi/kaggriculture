"""T6 packaging (TESTING.md PKG-001..004).

The archive is rebuilt from the working tree for every run, so these assertions
describe what would actually be submitted right now -- not a stale sub.tar.gz.
"""
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from src.agent import budget as budget_mod  # noqa: E402
from src.agent.contracts import RunMode, get_run_mode, set_run_mode  # noqa: E402


def _load_tool(name):
    spec = importlib.util.spec_from_file_location(
        name, os.path.join(ROOT, "tools", name + ".py")
    )
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


pkg = _load_tool("package")


@pytest.fixture(scope="module")
def archive(tmp_path_factory):
    dest = tmp_path_factory.mktemp("pkg") / "sub.tar.gz"
    pkg.build(str(dest))
    return str(dest)


@pytest.fixture(scope="module")
def obs_cfg():
    from kaggle_environments import make
    env = make("kaggriculture", configuration={"seed": 0})
    # Plain dicts: the child must not need kaggle_environments to be importable.
    return (json.loads(json.dumps(env.state[0].observation)),
            json.loads(json.dumps(env.configuration)))


# ---------------------------------------------------------------- PKG-001

def test_pkg001_archive_layout_is_submission_safe(archive):
    info = pkg.inspect(archive)
    assert info["has_root_main"], "main.py must sit at the archive root"
    assert info["escaping"] == [], "absolute or parent-relative members: %s" % info["escaping"]
    assert info["pycache"] == [], "__pycache__/.pyc must not ship: %s" % info["pycache"]
    assert info["size"] <= pkg.MAX_BYTES, info["size"]
    assert set(info["names"]) == {"main.py", "actions.json", "LICENSE.txt"}


def test_file_agent_archive_can_include_sidecars(tmp_path):
    """0909 ships actions.json beside main.py. Default production includes that sidecar."""
    main = tmp_path / "main.py"
    sidecar = tmp_path / "actions.json"
    main.write_text(
        "def agent(observation, configuration):\n    return {'farmer': ['PASS'], 'hands': [], 'market': []}\n",
        encoding="utf-8",
    )
    sidecar.write_text("{}\n", encoding="utf-8")
    dest = tmp_path / "sub.tar.gz"
    pkg.build_file_agent(str(dest), str(main), sidecars=[str(sidecar)])
    names = pkg.inspect(str(dest))["names"]
    assert "main.py" in names
    assert "actions.json" in names


def test_legacy_package_is_explicit(tmp_path, obs_cfg):
    dest = tmp_path / "legacy.tar.gz"
    pkg.build(str(dest), legacy=True)
    names = pkg.inspect(dest)["names"]
    assert "src/agent/params/budget.json" in names
    assert "src/agent/params/caps.json" in names
    assert pkg.smoke(str(dest), *obs_cfg)["ok"]


def test_pkg001_no_os_junk_ships(archive):
    """Four .DS_Store files were riding along in the submission tarball. They do
    not break the runtime, which is exactly why nothing caught them: unreviewed
    bytes in the artifact, and a tree that hashes differently per machine."""
    junk = [n for n in pkg.inspect(archive)["names"]
            if os.path.basename(n) in pkg.EXCLUDE_NAMES]
    assert junk == [], "OS/editor droppings in the archive: %s" % junk


def test_pkg001_every_shipped_package_has_an_init(archive):
    """src/agent/lib shipped as an implicit namespace package while every
    sibling carried an __init__.py. It imported fine on CPython 3, but it is
    the kind of asymmetry that stops working under a stricter loader."""
    names = set(pkg.inspect(archive)["names"])
    pkg_dirs = {os.path.dirname(n) for n in names
                if n.endswith(".py") and os.path.dirname(n).startswith("src")}
    missing = sorted(d for d in pkg_dirs if d + "/__init__.py" not in names)
    assert missing == [], "shipped package dirs without __init__.py: %s" % missing


def test_pkg001_empty_ignored_directories_do_not_ship(tmp_path):
    root = tmp_path / "root"
    root.mkdir()
    (root / "main.py").write_text("pass\n")
    campaign = root / "src" / "agent" / "campaign"
    campaign.mkdir(parents=True)
    (campaign / "__pycache__").mkdir()
    (campaign / "__pycache__" / "junk.pyc").write_bytes(b"")
    archive = tmp_path / "sub.tar.gz"
    pkg.build(str(archive), root=str(root))
    names = pkg.inspect(str(archive))["names"]
    assert not any("src/agent/campaign" in n for n in names)


def test_pkg001_extracted_package_runs_from_an_empty_dir(archive, obs_cfg):
    obs, cfg = obs_cfg
    res = pkg.smoke(archive, obs, cfg)
    assert res["ok"], res
    assert res["keys"] == ["farmer", "hands", "market"], res["keys"]


def test_pkg001_no_parent_directory_dependency(archive, obs_cfg):
    """The child runs with cwd = extract dir and an empty PYTHONPATH, so a
    surviving dependency on the repo checkout would raise ImportError."""
    obs, cfg = obs_cfg
    res = pkg.smoke(archive, obs, cfg)
    outside = [p for p in res["outside"] if ROOT in p]
    assert outside == [], "loaded modules from the source checkout: %s" % outside


# ------------------------------------------------- PKG-003 __file__ predicate
#
# Known-answer pair for the absolute-path predicate in smoke()'s child. A
# composite package that materialises an embedded payload registers a module
# whose __file__ is a bare relative name; the old predicate called that an
# outside dependency and failed a self-contained archive. Loosening it is only
# legitimate while a genuine absolute import is still caught, so both halves
# are pinned here.

_VIRTUAL_PAYLOAD_MAIN = '''
import sys, types

_PAYLOAD = """
def playbook(observation, configuration):
    return {"farmer": ["PASS"], "hands": [], "market": ["SELL WHEAT 1"]}
"""

def _materialize(name, source):
    module = types.ModuleType(name)
    module.__file__ = name + ".py"          # bare relative name, as an embedded blob
    exec(compile(source, module.__file__, "exec"), module.__dict__)
    sys.modules[name] = module
    return module

_embedded = _materialize("candidate_payload", _PAYLOAD)

def agent(observation, configuration):
    return _embedded.playbook(observation, configuration)
'''


def _file_agent_archive(tmp_path, main_source, name="sub_virtual.tar.gz"):
    root = tmp_path / "agent_root"
    root.mkdir()
    (root / "main.py").write_text(main_source, encoding="utf-8")
    archive = tmp_path / name
    pkg.build_file_agent(str(archive), str(root / "main.py"))
    return str(archive)


def test_pkg003_embedded_relative_payload_is_not_reported_as_outside(tmp_path, obs_cfg):
    archive = _file_agent_archive(tmp_path, _VIRTUAL_PAYLOAD_MAIN)
    res = pkg.smoke(archive, *obs_cfg)
    assert res["ok"] and res["selected"] == "agent" and res["argcount"] == 2, res
    assert res["outside"] == [], "relative in-package payload flagged: %s" % res["outside"]


def test_pkg003_absolute_import_from_outside_the_package_is_still_caught(tmp_path, obs_cfg):
    smuggled = tmp_path / "smuggled"
    smuggled.mkdir()
    (smuggled / "forbidden_dependency.py").write_text("VALUE = 1\n", encoding="utf-8")
    source = (
        "import sys\n"
        "sys.path.append(r'__SMUGGLED_DIR__')\n"
        "import forbidden_dependency\n"
        "def agent(observation, configuration):\n"
        "    units = forbidden_dependency.VALUE\n"
        "    return {'farmer': ['PASS'], 'hands': [], 'market': ['SELL WHEAT ' + str(units)]}\n"
    ).replace("__SMUGGLED_DIR__", str(smuggled))
    archive = _file_agent_archive(tmp_path, source, name="sub_smuggled.tar.gz")
    res = pkg.smoke(archive, *obs_cfg)
    flagged = [p for p in res["outside"] if "forbidden_dependency" in p]
    assert flagged, "absolute outside import escaped the PKG-003 scan: %s" % res


# ---------------------------------------------------------------- PKG-002

def test_pkg002_full_episode_without_network_or_project_env_and_zero_writes(archive, tmp_path):
    """720 turns in the extracted package: no network, no project env vars,
    and not one byte written to the package directory."""
    import tarfile
    work = tmp_path / "run"
    work.mkdir()
    with tarfile.open(archive, "r:gz") as tar:
        try:
            tar.extractall(str(work), filter="data")
        except TypeError:  # pragma: no cover
            tar.extractall(str(work))

    def snapshot(base):
        out = {}
        for cur, dirs, files in os.walk(base):
            for fn in files:
                p = os.path.join(cur, fn)
                st = os.stat(p)
                out[os.path.relpath(p, base)] = (st.st_size, st.st_mtime_ns)
        return out

    before = snapshot(str(work))

    child = r"""
import os, sys
sys.path.insert(0, os.getcwd())
import kaggle_environments            # import BEFORE the socket ban
import socket
def _blocked(*a, **k):
    raise OSError("network access is forbidden inside a submission")
socket.socket = _blocked
socket.create_connection = _blocked
socket.getaddrinfo = _blocked
from kaggle_environments import make
import main
env = make("kaggriculture", configuration={"seed": 0})
env.run([main.agent, "pass"])
print("PKG2 " + repr([s.status for s in env.state]) + " " + repr([s.reward for s in env.state]))
"""
    # Scrub every project variable; keep only what the interpreter needs.
    env = {
        "PATH": os.environ.get("PATH", ""),
        "HOME": os.environ.get("HOME", ""),
        "PYTHONDONTWRITEBYTECODE": "1",  # interpreter writes are not agent writes
        "PYTHONPATH": "",
    }
    assert not any(k.startswith("KAGG") for k in env)

    out = subprocess.run([sys.executable, "-c", child], cwd=str(work),
                         capture_output=True, text=True, env=env, timeout=900)
    line = [l for l in out.stdout.splitlines() if l.startswith("PKG2 ")]
    assert line, "child failed\nstdout:\n%s\nstderr:\n%s" % (out.stdout, out.stderr)
    assert "['DONE', 'DONE']" in line[0], line[0]
    assert "3000.0" != line[0].split()[-1], line[0]

    after = snapshot(str(work))
    created = sorted(set(after) - set(before))
    modified = sorted(k for k in set(after) & set(before) if after[k] != before[k])
    assert created == [], "agent wrote new files: %s" % created
    assert modified == [], "agent modified files: %s" % modified


# ---------------------------------------------------------------- PKG-003

def test_pkg003_runs_without_site_packages(archive, obs_cfg):
    """`-S` disables site, so any accidental third-party import fails here."""
    obs, cfg = obs_cfg
    res = pkg.smoke(archive, obs, cfg, no_site=True)
    assert res["ok"], res


# An absolute path anchored at a machine root, or a reference to an interpreter's
# package dir. A bare ".venv" substring is deliberately NOT a pattern here: it
# legitimately appears as a *relative* os.walk skip filter (build_id.py), and
# flagging it made this test fail on correct code.
_DEV_PATH_PATTERNS = (
    ROOT,               # this checkout's absolute path
    "/Users/",
    "/home/",
    "site-packages",
    "dist-packages",
)


def _shipped_python_paths(root, legacy=False):
    """Python files tools/package.py would put in the archive."""
    if not legacy:
        yield os.path.join(root, "main.py")
        return
    yield os.path.join(root, "legacy_main.py")
    src = os.path.join(root, "src")
    for cur, dirs, files in os.walk(src):
        dirs[:] = [d for d in dirs if d != "__pycache__"]
        for fn in files:
            if fn.endswith(".py"):
                yield os.path.join(cur, fn)


def _dev_path_hits(src):
    hits = [pat for pat in _DEV_PATH_PATTERNS if pat in src]
    if re.search(r"[A-Za-z]:\\\\", src):
        hits.append("drive-absolute")
    return hits


def _dev_path_offenders(root, legacy=False):
    offenders = []
    for path in _shipped_python_paths(root, legacy=legacy):
        if not os.path.isfile(path):
            continue
        with open(path, encoding="utf-8") as handle:
            src = handle.read()
        hits = _dev_path_hits(src)
        if hits:
            offenders.append((os.path.relpath(path, root), hits))
    return offenders


def test_pkg003_no_absolute_dev_paths_in_shipped_sources():
    """PKG-003: shipped code must locate itself relative to __file__, never via a
    path that only exists on the dev machine or inside this virtualenv."""
    offenders = _dev_path_offenders(ROOT, legacy=False)
    assert offenders == [], "hardcoded machine paths in shipped sources: %s" % offenders


def test_pkg003_dev_path_scan_actually_fires(tmp_path):
    """Mutation guard: the scan above is only meaningful if it still catches a
    real offender. Without this, narrowing the patterns could silently disarm it."""
    (tmp_path / "main.py").write_text(
        'CAPS = "%s/src/agent/params/caps.json"\n' % ROOT, encoding="utf-8"
    )
    offenders = _dev_path_offenders(str(tmp_path), legacy=False)
    assert [os.path.basename(path) for path, _hits in offenders] == ["main.py"]


# ---------------------------------------------------------------- PKG-004

def test_pkg004_verify_params_passes_on_the_real_tree():
    assert pkg.verify_params() == []


@pytest.mark.parametrize("broken", ["missing", "corrupt", "incomplete"])
def test_pkg004_build_mode_blocks_a_broken_budget(tmp_path, broken):
    """BUILD must refuse; the point of PKG-004 is that a bad file cannot be
    silently replaced by defaults on the way into an artifact."""
    path = tmp_path / "budget.json"
    if broken == "corrupt":
        path.write_text("{not json,,,")
    elif broken == "incomplete":
        path.write_text(json.dumps({"cash_reserve": 0.0}))
    # "missing": leave the file absent

    prev = get_run_mode()
    try:
        set_run_mode(RunMode.BUILD)
        budget_mod.reset_cache()
        with pytest.raises(ValueError):
            budget_mod.load(str(path), force=True)
    finally:
        set_run_mode(prev)
        budget_mod.reset_cache()


@pytest.mark.parametrize("broken", ["missing", "corrupt", "incomplete"])
def test_pkg004_online_degrades_to_defaults_but_records_the_error(tmp_path, broken):
    """ONLINE must never raise -- but it must not pretend the file was fine
    either, otherwise a bad artifact runs a whole episode unnoticed."""
    path = tmp_path / "budget.json"
    if broken == "corrupt":
        path.write_text("{not json,,,")
    elif broken == "incomplete":
        path.write_text(json.dumps({"cash_reserve": 0.0}))

    prev = get_run_mode()
    try:
        set_run_mode(RunMode.ONLINE)
        budget_mod.reset_cache()
        data = budget_mod.load(str(path), force=True)
        assert data["shed_buffer"] == budget_mod.DEFAULTS["shed_buffer"]
        assert budget_mod.last_error(), "a broken budget must be recorded, not swallowed"
    finally:
        set_run_mode(prev)
        budget_mod.reset_cache()


@pytest.mark.parametrize("broken", ["missing", "corrupt", "no_capabilities"])
def test_pkg004_verify_params_detects_a_broken_caps_file(tmp_path, broken):
    """Mutation cases: verify_params() must actually fire, not just return []."""
    fake = tmp_path / "src" / "agent" / "params"
    fake.mkdir(parents=True)
    # a valid budget so the caps problem is the only one reported
    real_budget = os.path.join(ROOT, "src", "agent", "params", "budget.json")
    (fake / "budget.json").write_text(open(real_budget).read())

    if broken == "corrupt":
        (fake / "caps.json").write_text("{[]")
    elif broken == "no_capabilities":
        (fake / "caps.json").write_text(json.dumps(
            {"env_version": "x", "source_hash": "y", "capabilities": {}}))

    problems = pkg.verify_params(root=str(tmp_path))
    assert problems, "verify_params() missed a broken caps.json (%s)" % broken
    assert any("caps.json" in p for p in problems), problems


@pytest.mark.parametrize("broken", ["missing", "corrupt", "string_bool", "drift"])
def test_pkg004_verify_params_detects_a_broken_strategy_file(tmp_path, broken):
    """The package gate must reject strategy corruption instead of allowing
    ONLINE fallback defaults to silently change the submitted policy.
    """
    fake = tmp_path / "src" / "agent" / "params"
    fake.mkdir(parents=True)
    real_params = os.path.join(ROOT, "src", "agent", "params")
    for name in ("caps.json", "budget.json"):
        shutil.copyfile(os.path.join(real_params, name), fake / name)

    strategy_path = fake / "strategy.json"
    if broken == "corrupt":
        strategy_path.write_text("{not json,,,")
    elif broken == "string_bool":
        data = json.loads(open(os.path.join(real_params, "strategy.json")).read())
        data["layers"]["opening_book"] = "false"
        strategy_path.write_text(json.dumps(data))
    elif broken == "drift":
        data = json.loads(open(os.path.join(real_params, "strategy.json")).read())
        data["params"]["staged_land_expansion"]["max_paid_land"] = 3
        strategy_path.write_text(json.dumps(data))
    # "missing": leave the file absent

    problems = pkg.verify_params(root=str(tmp_path))
    assert problems, "verify_params() missed a broken strategy.json (%s)" % broken
    assert any("strategy.json" in p for p in problems), problems
