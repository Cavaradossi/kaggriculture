"""Cut these community packages into their stacked layers, and edit one layer at a time.

Why this exists: the packages that win the local panel are not monoliths. `agentberatozer/v53`
is 39 stacked `def agent` layers, `goodpjw2008/...melon-threshold-squeeze` is 30, and 83 of the
89 top-level objects v53 and melon share are byte-identical, so the difference between them is a
set of named layers, not a rewrite. That makes "which layer carries the win" a question answerable
by ablation instead of by reading 6,500 lines.

Layer shape, measured in the payloads (not assumed):

    _RACE_PARENT=agent                  # save the callable defined so far
    ...constants and state...
    def agent(observation,configuration=None):
        ...work...; action=_RACE_PARENT(observation,configuration); ...rewrite action...
        return action
    agent.telemetry=_RACE_REPORT
    agent=globals().pop('agent')        # re-insert last, because the Kaggle loader takes the
                                        # LAST callable in the executed namespace

`ablate` replaces one layer's body with a pass-through to its saved parent, keeping the save line,
the telemetry line and the re-insert line, so the file's callable order is untouched. `graft`
copies a whole donor layer block to the end of a host file and refuses to emit it when the block
uses a name the host does not define, because a layer that silently reads donor-private state is
the failure mode that made an earlier composition round report inert arms as ceiling results.

Offline research tool. It writes candidate payloads; it never touches the shipping entry point.
"""
from __future__ import annotations

import argparse
import ast
import builtins
import hashlib
import json
import re
import sys
from pathlib import Path

SAVE = re.compile(r"^(_[A-Za-z0-9_]+)\s*=\s*agent\s*$")
DEF_AGENT = re.compile(r"^def agent\(")
POP = "agent=globals().pop('agent')"
BUILTINS = set(dir(builtins)) | {"__name__", "__file__", "__doc__"}
PASS_THROUGH = "def agent(observation,configuration=None):\n    return {parent}(observation,configuration)\n"
TELEMETRY = re.compile(r"^agent\.telemetry\s*=\s*([A-Za-z_][A-Za-z0-9_]*)\s*$")


def layers(lines: list[str]) -> list[dict]:
    """Every stacked layer: the nearest module-level `X=agent` above each `def agent`."""
    defs = [i for i, line in enumerate(lines) if DEF_AGENT.match(line)]
    out = []
    floor = 0
    for start in defs:
        parent = parent_of = None
        for probe in range(start - 1, floor - 1, -1):
            match = SAVE.match(lines[probe])
            if match:
                parent, parent_of = match.group(1), probe
                break
        if parent is not None:
            out.append({"index": len(out), "parent": parent, "save_line": parent_of,
                        "def_line": start, "end_line": 0})
            floor = parent_of + 1
    for position, layer in enumerate(out):
        layer["end_line"] = out[position + 1]["save_line"] if position + 1 < len(out) else len(lines)
    return out


def region_end(lines: list[str], layer: dict, following: dict | None) -> int:
    """Where this layer's own text stops: its final re-insert line, or the next layer's save."""
    if following:
        return following["save_line"]
    return len(lines)


def ablate(text: str, index: int) -> tuple[str, str]:
    lines = text.splitlines(keepends=False)
    found = layers(lines)
    layer = next((l for l in found if l["index"] == index), None)
    if layer is None:
        raise SystemExit(f"no ablatable layer {index}; this payload has {len(found)} layers")
    following = next((l for l in found if l["index"] == index + 1), None)
    stop = region_end(lines, layer, following)
    body = PASS_THROUGH.format(parent=layer["parent"])
    kept = lines[:layer["def_line"]] + body.splitlines() + lines[stop:]
    # Telemetry is an offline attribute, never control flow. A layer's report dict was defined
    # in the body just removed, so carrying the assignment over would name-drop a dead global.
    trailing = [line for line in lines[layer["def_line"]:stop]
                if line.strip() == POP or TELEMETRY.match(line)]
    alive = {node.name for node in ast.walk(ast.parse("\n".join(kept)))
             if isinstance(node, (ast.FunctionDef, ast.ClassDef))}
    alive |= {t.id for node in ast.walk(ast.parse("\n".join(kept)))
              if isinstance(node, ast.Assign) for t in node.targets if isinstance(t, ast.Name)}
    for line in trailing:
        match = TELEMETRY.match(line)
        if match and match.group(1) not in alive:
            continue
        kept.append(line)
    return "\n".join(kept) + "\n", layer["parent"]


def _assigned_names(tree: ast.AST) -> set[str]:
    out = set(BUILTINS)
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            out.add(node.name)
        elif isinstance(node, ast.Assign):
            for target in node.targets:
                out.update(n.id for n in ast.walk(target) if isinstance(n, ast.Name))
        elif isinstance(node, (ast.Import, ast.ImportFrom)):
            for alias in node.names:
                out.add((alias.asname or alias.name).split(".")[0])
    return out


def _bound_names(tree: ast.AST) -> set[str]:
    """Names a block binds itself: parameters, targets, handlers, imports and walrus."""
    out: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda)):
            args = getattr(node, "args", None)
            if args is not None:
                for group in (args.posonlyargs, args.args, args.kwonlyargs):
                    out.update(a.arg for a in group)
                for slot in (args.vararg, args.kwarg):
                    if slot is not None:
                        out.add(slot.arg)
            if not isinstance(node, ast.Lambda):
                out.add(node.name)
        elif isinstance(node, ast.Assign):
            out.update(n.id for target in node.targets
                       for n in ast.walk(target) if isinstance(n, ast.Name))
        elif isinstance(node, (ast.AugAssign, ast.AnnAssign)):
            out.update(n.id for n in ast.walk(node.target) if isinstance(n, ast.Name))
        elif isinstance(node, (ast.For, ast.AsyncFor, ast.comprehension)):
            target = node.target if hasattr(node, "target") else node
            out.update(n.id for n in ast.walk(target) if isinstance(n, ast.Name))
        elif isinstance(node, ast.ExceptHandler) and node.name:
            out.add(node.name)
        elif isinstance(node, ast.withitem) and node.optional_vars is not None:
            out.update(n.id for n in ast.walk(node.optional_vars) if isinstance(n, ast.Name))
        elif isinstance(node, (ast.Import, ast.ImportFrom)):
            out.update((a.asname or a.name).split(".")[0] for a in node.names)
        elif isinstance(node, ast.NamedExpr):
            out.update(n.id for n in ast.walk(node.target) if isinstance(n, ast.Name))
        elif isinstance(node, ast.Global):
            out.update(node.names)
    return out


def unresolved(host_text: str, block_text: str) -> list[str]:
    """Names a grafted block reads that the host does not define at module level."""
    block_tree = ast.parse(block_text)
    used = {node.id for node in ast.walk(block_tree)
            if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load)}
    have = _assigned_names(ast.parse(host_text)) | _bound_names(block_tree)
    return sorted(n for n in used - have if not n.startswith("__"))


def graft(host_text: str, donor_text: str, index: int) -> tuple[str, str, list[str]]:
    donor_lines = donor_text.splitlines()
    found = layers(donor_lines)
    layer = next((l for l in found if l["index"] == index), None)
    if layer is None:
        raise SystemExit(f"no graftable layer {index} in donor")
    following = next((l for l in found if l["index"] == index + 1), None)
    stop = region_end(donor_lines, layer, following)
    block = "\n".join(donor_lines[layer["save_line"]:stop]) + "\n"
    missing = unresolved(host_text, block)
    return host_text.rstrip("\n") + "\n\n" + block, block, missing


def sha12(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]


def load_final_callable(path: Path, workdir: Path) -> tuple[str, bool]:
    """What the Kaggle loader would actually take: the last callable in the executed namespace."""
    import sys as _sys
    import types

    source = path.read_text(encoding="utf-8")
    namespace: dict = {"__name__": "candidate", "__file__": str(path)}
    module = types.ModuleType(namespace["__name__"])
    module.__dict__.update(namespace)
    _sys.path.insert(0, str(workdir))
    try:
        exec(compile(source, str(path), "exec"), module.__dict__)
    finally:
        _sys.path.pop(0)
    callables = [name for name, value in module.__dict__.items() if callable(value)]
    return (callables[-1] if callables else "<none>"), module.__dict__.get("agent") is not None


def region_names(lines: list[str], layer: dict, following: dict | None) -> list[str]:
    """Names a layer brings with it: its own defs and module-level assignments."""
    block = "\n".join(lines[layer["save_line"]:region_end(lines, layer, following)])
    try:
        tree = ast.parse(block)
    except SyntaxError:
        return []
    names = {n.name for n in ast.walk(tree)
             if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))}
    names |= {t.id for a in ast.walk(tree) if isinstance(a, ast.Assign)
              for t in a.targets if isinstance(t, ast.Name)}
    return sorted(names)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("mode", choices=("enumerate", "ablate", "graft", "selftest"))
    ap.add_argument("--host", type=Path, help="payload to edit")
    ap.add_argument("--donor", type=Path, help="payload to copy a layer from")
    ap.add_argument("--layer", type=int, default=-1)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--json", type=Path, help="write the enumeration here")
    args = ap.parse_args()

    if args.mode == "selftest":
        host = args.host.read_text(encoding="utf-8")
        text, parent = ablate(host, args.layer)
        same = sha12(text) == sha12(host)
        block, missing = "", []
        if args.donor:
            _, block, missing = graft(host, args.donor.read_text(encoding="utf-8"), args.layer)
        print(json.dumps({"ablated_sha12": sha12(text), "host_sha12": sha12(host),
                          "ablation_changed_bytes": not same, "parent": parent,
                          "graft_grew_host": len(block) > 0,
                          "graft_unresolved_names": missing}, ensure_ascii=False, indent=1))
        return 0

    lines = args.host.read_text(encoding="utf-8").splitlines()
    found = layers(lines)
    if args.mode == "enumerate":
        report = {"host": args.host.name, "sha12": sha12("\n".join(lines)), "lines": len(lines),
                  "layers": []}
        for layer in found:
            following = next((l for l in found if l["index"] == layer["index"] + 1), None)
            report["layers"].append({"index": layer["index"], "parent": layer["parent"],
                                     "def_line": layer["def_line"] + 1,
                                     "own_names": region_names(lines, layer, following)})
        if args.json:
            args.json.parent.mkdir(parents=True, exist_ok=True)
            args.json.write_text(json.dumps(report, ensure_ascii=False, indent=1),
                                 encoding="utf-8")
        print(f"{report['host']} sha {report['sha12']} lines {report['lines']} "
              f"layers {len(report['layers'])}")
        for layer in report["layers"]:
            print(f"  {layer['index']:>2} parent={layer['parent']:<18} line {layer['def_line']:>5} "
                  f"own={','.join(layer['own_names'])[:110]}")
        return 0

    text = args.host.read_text(encoding="utf-8")
    if args.mode == "ablate":
        produced, parent = ablate(text, args.layer)
    else:
        produced, block, missing = graft(text, args.donor.read_text(encoding="utf-8"), args.layer)
        if missing:
            print(json.dumps({"refused": "graft block reads names the host does not define",
                              "unresolved": missing, "layer": args.layer},
                             ensure_ascii=False, indent=1))
            return 3
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(produced, encoding="utf-8")
    print(json.dumps({"wrote": str(args.out), "mode": args.mode, "layer": args.layer,
                      "parent": locals().get("parent"), "sha12_before": sha12(text),
                      "sha12_after": sha12(produced), "changed": sha12(text) != sha12(produced),
                      "final_callable": load_final_callable(args.out, args.out.parent)[0]},
                     ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
