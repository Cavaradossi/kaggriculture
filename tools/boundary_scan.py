"""Boundary scan (BLUEPRINT §4/§8): CI gate that must pass before submission.

Checks performed on every ``src/agent/**/*.py``:

  1. no imports of ``tools/`` or ``tests/``;
  2. third-party imports limited to an explicit whitelist (stdlib is always ok);
  3. no subprocess / socket / network / env-var reads (AST based, not substring);
  4. no disk writes (write-mode ``open``, ``os.remove``/``mkdir``, ``shutil``, ...);
  5. no ``assert`` statements (ONLINE mode must be assert-free, §8);
  6. import-direction table of §4: a module may only import strictly lower
     layers, plus same-layer siblings inside the same sub-package (the §4 note
     on ``ledger/core.py`` explicitly allows that split).

Design notes (why this file looks the way it does):

  * Layer resolution applies to FIRST-PARTY modules only. The previous revision
    ran the direction check on every ``ImportFrom`` and fell back to "unknown ->
    layer 2", so a layer-0 module writing ``from enum import Enum`` was reported
    as importing an upper layer. stdlib is not part of the layer lattice.
  * An unregistered first-party module is now a hard violation instead of a
    silent guess: a missing table entry is a table bug, and guessing hides it.
  * Forbidden runtime calls are detected on the AST. The substring scan used to
    fire on ``build_id.py``'s docstring, which literally says it uses no
    subprocess -- a comment claiming compliance must not fail the gate.

Exits non-zero on any violation.
"""
import ast
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AGENT = os.path.join(ROOT, "src", "agent")

WHITELIST = {"numpy"}  # add only version-pinned third-party used by the agent
STDLIB = set(getattr(sys, "stdlib_module_names", set()))

# BLUEPRINT §4 import table. Keys are fully qualified module or package names;
# resolution uses longest-prefix match, so "src.agent.ledger" covers every
# submodule under it. Layer 6 is the top, layer 0 the bottom.
LAYER = {
    "main": 7,
    "src.agent.policy": 6,
    "src.agent.l0_starter": 6,  # local L0 baseline; tests import it directly
    "src.agent.safety_layer": 5,
    "src.agent.scheduler_turn": 4,
    "src.agent.routing": 4,
    "src.agent.market_planner": 4,
    "src.agent.planner_day": 3,
    "src.agent.archetypes": 3,
    "src.agent.opening_book": 3,
    "src.agent.ledger": 2,
    "src.agent.opponent_tracker": 2,
    # Takeover D-track strategy layers (import only layer-0 config; called by
    # planner_day=3 and market_planner=4, so they sit at layer 2):
    "src.agent.e6_consumer": 2,   # L3 opponent-flow consumer
    "src.agent.market_impact": 2,  # L2 shared-market price coordination
    "src.agent.meta_controller": 2,  # L4 tournament meta-control
    "src.agent.state_parser": 1,
    "src.agent.contracts": 0,
    "src.agent.constants": 0,
    "src.agent.capability": 0,
    "src.agent.consumption": 0,
    "src.agent.budget": 0,
    "src.agent.degrade": 0,
    "src.agent.strategy": 0,  # takeover D-track feature-flag config primitive
    "src.agent.state_feature_student": 0,  # static observable features + tree inference
    "src.agent.build_id": 0,
    "src.agent.lib": 0,
    "src.agent": 0,  # package __init__ must stay inert
    "src": 0,
}

# Packages whose sub-modules inherit the package layer. Everything else must be
# registered by exact name: a prefix fallback would resolve an unknown leaf via
# "src.agent" and silently re-introduce the guessing this scanner exists to stop.
PACKAGE_LAYERS = {
    "src.agent.ledger": 2,
    "src.agent.lib": 0,
}

# Roots that must never be imported by the online agent.
FORBIDDEN_IMPORT_ROOTS = {
    "subprocess", "socket", "requests", "urllib", "http", "ftplib",
    "smtplib", "telnetlib", "shutil", "tempfile", "multiprocessing",
}
# ``os`` members that read the environment or mutate the filesystem.
FORBIDDEN_OS_ATTRS = {
    "environ", "getenv", "putenv", "system", "popen", "fork", "exec",
    "remove", "unlink", "rmdir", "mkdir", "makedirs", "rename", "replace",
    "removedirs", "truncate", "chmod", "write",
}
# Bare names whose call means "write to disk".
DISK_WRITE_ATTRS = {"write_text", "write_bytes", "unlink", "mkdir", "touch"}


def is_first_party(mod):
    return mod == "src" or mod.startswith("src.")


def layer_of(mod):
    """Exact lookup, then declared package prefixes. None when unregistered."""
    if mod in LAYER:
        return LAYER[mod]
    for pkg, lv in PACKAGE_LAYERS.items():
        if mod.startswith(pkg + "."):
            return lv
    return None


def package_of(mod):
    """Sub-package used for the same-layer sibling exemption."""
    parts = mod.split(".")
    return ".".join(parts[:-1]) if len(parts) > 1 else mod


def module_name_of(path, root=ROOT):
    rel = os.path.relpath(path, root)
    mod = os.path.splitext(rel)[0].replace(os.sep, ".")
    if mod.endswith(".__init__"):
        mod = mod[: -len(".__init__")]
    return mod


def resolve(node, own_mod):
    """Resolve an ImportFrom target, including relative imports."""
    if not node.level:
        return node.module or ""
    base = own_mod.split(".")
    # level 1 == current package, level 2 == parent, ...
    base = base[: len(base) - node.level] if node.level <= len(base) else []
    return ".".join(base + ([node.module] if node.module else []))


def is_module_on_disk(mod, root):
    """True when ``mod`` is an importable file/package under ``root``.

    Used to tell ``from pkg import submodule`` apart from ``from mod import
    SYMBOL``. Name-only heuristics cannot do this: ``layer_of`` resolves via
    package prefixes, so ``score_candidate`` in
    ``from src.agent.ledger.core import score_candidate`` would answer "layer 2"
    and be mistaken for a module.
    """
    rel = os.path.join(root, mod.replace(".", os.sep))
    return os.path.isfile(rel + ".py") or os.path.isfile(os.path.join(rel, "__init__.py"))


def check_imports(mod_name, tree, path, root=ROOT):
    v = []
    own_layer = layer_of(mod_name)
    if own_layer is None:
        return [f"{path}: module '{mod_name}' is not registered in the §4 LAYER table"]

    targets = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            targets += [(a.name, False) for a in node.names]
        elif isinstance(node, ast.ImportFrom):
            base = resolve(node, mod_name)
            # `from pkg import submodule` is an edge to pkg.submodule, NOT to the
            # inert pkg/__init__. Recording only the base let the direction rule
            # be bypassed by spelling: `from src.agent import safety_layer`
            # inside layer-3 planner_day resolved to `src.agent` (layer 0) and
            # passed the gate, while the equivalent
            # `from src.agent.safety_layer import sanitize` was correctly
            # rejected. Same hole for `from src.agent import policy` in a
            # layer-2 module.
            subs = []
            if base and is_first_party(base):
                for a in node.names:
                    if a.name == "*":
                        continue
                    sub = base + "." + a.name
                    if is_module_on_disk(sub, root):
                        subs.append(sub)
            # When the names are real submodules the package edge itself carries
            # no dependency (the __init__ must stay inert per §4), so it is
            # replaced rather than added -- otherwise every layer-0 sibling
            # import would trip the same-layer cross-package rule against `src`.
            targets += [(s, True) for s in subs] or [(base, True)]

    for target, is_from in targets:
        if not target:
            continue
        root = target.split(".")[0]

        if root in ("tools", "tests"):
            v.append(f"{path}: imports forbidden {root}/")
            continue
        if root in FORBIDDEN_IMPORT_ROOTS:
            v.append(f"{path}: forbidden runtime import '{target}'")
            continue
        if not is_first_party(target):
            if root not in STDLIB and root not in WHITELIST:
                v.append(f"{path}: third-party '{target}' not in whitelist")
            continue  # stdlib carries no layer -- direction check does not apply

        tgt_layer = layer_of(target)
        if tgt_layer is None:
            v.append(f"{path}: imports '{target}', which is not in the §4 LAYER table")
            continue
        if tgt_layer > own_layer:
            v.append(f"{path}: imports UPPER layer {target} ({tgt_layer}>{own_layer})")
        elif tgt_layer == own_layer and package_of(target) != package_of(mod_name):
            v.append(f"{path}: imports SAME layer {target} across packages ({tgt_layer})")
    return v


def _is_write_mode(node):
    """True when an open() call requests a writable mode."""
    mode = None
    if len(node.args) >= 2 and isinstance(node.args[1], ast.Constant):
        mode = node.args[1].value
    for kw in node.keywords:
        if kw.arg == "mode" and isinstance(kw.value, ast.Constant):
            mode = kw.value.value
    if not isinstance(mode, str):
        return False
    return any(c in mode for c in "wax+")


def check_runtime(tree, path):
    v = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Assert):
            v.append(f"{path}:{node.lineno}: assert is forbidden in src/agent (ONLINE runs assert-free)")
        elif isinstance(node, ast.Attribute):
            base = node.value
            if isinstance(base, ast.Name) and base.id == "os" and node.attr in FORBIDDEN_OS_ATTRS:
                v.append(f"{path}:{node.lineno}: forbidden os.{node.attr} (env read / filesystem write)")
            elif isinstance(base, ast.Name) and base.id == "socket":
                v.append(f"{path}:{node.lineno}: forbidden socket usage")
        elif isinstance(node, ast.Call):
            fn = node.func
            if isinstance(fn, ast.Name) and fn.id == "open" and _is_write_mode(node):
                v.append(f"{path}:{node.lineno}: forbidden disk write via open(mode=w/a/x/+)")
            elif (isinstance(fn, ast.Attribute) and fn.attr == "open"
                  and isinstance(fn.value, ast.Name)
                  and fn.value.id in ("io", "os")):
                if fn.value.id == "os" or _is_write_mode(node):
                    v.append(f"{path}:{node.lineno}: forbidden disk write via {fn.value.id}.open()")
            elif isinstance(fn, ast.Attribute) and fn.attr in DISK_WRITE_ATTRS:
                v.append(f"{path}:{node.lineno}: forbidden disk write via .{fn.attr}()")
    return v


def check_layer_table(root=ROOT):
    """The §4 table must describe the tree, in BOTH directions.

    ``check_imports`` already rejects a module that is missing from the table.
    This is the dual: a table entry with no module behind it. ``src.agent.logmin``
    sat here for exactly that reason -- never created, never hit, never noticed.
    A dead entry cannot cause a false green on its own, but it silently licenses
    a future module to be created at an unreviewed layer.

    Deliberately NOT part of ``scan()``: scan() is pointed at synthetic fixture
    trees by the t0 tests, which legitimately contain only a couple of modules.
    """
    bad = []
    for mod in sorted(LAYER):
        if mod in ("src", "src.agent"):
            continue                      # package roots, checked via __init__
        if not is_module_on_disk(mod, root):
            bad.append(f"§4 LAYER registers '{mod}' but no such module exists on disk")
    return bad


def scan(agent_dir=AGENT, root=ROOT):
    """Scan a tree. ``root`` is the import root used to derive module names,
    so tests can point both at a synthetic ``<tmp>/src/agent`` fixture."""
    bad = []
    for cur, dirs, files in os.walk(agent_dir):
        dirs[:] = [d for d in dirs if d not in ("__pycache__", ".venv")]
        for fn in sorted(files):
            if not fn.endswith(".py"):
                continue
            path = os.path.join(cur, fn)
            with open(path, encoding="utf-8") as f:
                tree = ast.parse(f.read(), filename=path)
            mod_name = module_name_of(path, root)
            bad += check_imports(mod_name, tree, path, root=root)
            bad += check_runtime(tree, path)
    return bad


def check_submission_entrypoint(root=ROOT):
    """Scan root main.py. The agent tree walk does not see this file.

    KAGG_AGENT=l0 used os.environ in the submission shim. Kaggle injects
    variables; an unexpected value would silently bind L0 (SUB-001 class).
    """
    path = os.path.join(root, "main.py")
    if not os.path.isfile(path):
        return ["missing submission entry main.py"]
    with open(path, encoding="utf-8") as fh:
        tree = ast.parse(fh.read(), filename=path)
    return check_imports("main", tree, path, root=root) + check_runtime(tree, path)


def main():
    bad = check_layer_table() + scan() + check_submission_entrypoint()
    if bad:
        print("BOUNDARY SCAN FAILED:")
        for b in bad:
            print("  -", b)
        sys.exit(1)
    print("BOUNDARY SCAN OK")


if __name__ == "__main__":
    main()
