"""Boundary scan (BLUEPRINT §4/§8): CI gate that must pass before submission.

Checks:
  1. src/agent/** must NOT import tools/ or tests/.
  2. third-party imports limited to an explicit whitelist (stdlib is always ok).
  3. no subprocess / socket / requests / urllib / os.environ reads in src/agent.
  4. import-direction table: upper layers may import lower-or-equal layers only.
Exits non-zero on any violation.
"""
import ast
import os
import sys

AGENT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src", "agent")
WHITELIST = {"numpy"}  # add only version-pinned third-party used by the agent
STDLIB = set(getattr(sys, "stdlib_module_names", set()))

# layer(module_name) -> int (6 top .. 0 bottom), per BLUEPRINT §4 import table.
LAYER = {
    "main": 6, "policy": 6,
    "safety_layer": 5,
    "scheduler_turn": 4, "market_planner": 4,
    "planner_day": 3, "archetypes": 3,
    "state_parser": 1,
    "contracts": 0, "constants": 0, "capability": 0,
    "consumption": 0, "build_id": 0,
}
# ledger/* and opponent_tracker are layer 2
def layer_of(mod):
    top = mod.split(".")[-1]
    if top == "ledger" or mod.startswith("src.agent.ledger"):
        return 2
    return LAYER.get(top, 2)  # unknown -> treat as low (conservative)


def check_file(path):
    violations = []
    with open(path) as f:
        tree = ast.parse(f.read(), filename=path)
    own_mod = os.path.splitext(os.path.relpath(path, AGENT))[0].replace(os.sep, ".").replace("src.agent.", "src.agent.")
    own_layer = layer_of(own_mod)
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                root = a.name.split(".")[0]
                violations += _classify(root, path, own_layer)
        elif isinstance(node, ast.ImportFrom):
            if node.module:
                root = node.module.split(".")[0]
                violations += _classify(node.module, path, own_layer, node.module)
                # import-direction: forbid upward edges
                tgt_layer = layer_of(node.module)
                if tgt_layer > own_layer:
                    violations.append(f"{path}: imports UPPER layer {node.module} ({tgt_layer}>{own_layer})")
    return violations


def _classify(mod, path, own_layer, full=None):
    v = []
    root = mod.split(".")[0]
    if root in ("tools", "tests"):
        v.append(f"{path}: imports forbidden {root}/")
    elif root not in STDLIB and root != "src" and root not in WHITELIST:
        v.append(f"{path}: third-party '{mod}' not in whitelist")
    return v


def main():
    bad = []
    for root, _, files in os.walk(AGENT):
        if "__pycache__" in root or "/.venv" in root:
            continue
        for fn in files:
            if fn.endswith(".py"):
                src = open(os.path.join(root, fn)).read()
                if any(t in src for t in ("subprocess", "socket.", "requests", "urllib", "os.environ")):
                    bad.append(f"{os.path.join(root, fn)}: forbidden runtime call (subprocess/network/env)")
                bad += check_file(os.path.join(root, fn))
    if bad:
        print("BOUNDARY SCAN FAILED:")
        for b in bad:
            print("  -", b)
        sys.exit(1)
    print("BOUNDARY SCAN OK")


if __name__ == "__main__":
    main()
