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

BUILTINS = set(dir(builtins)) | {"__name__", "__file__", "__doc__"}
PASS_THROUGH = "def agent(observation,configuration=None):\n    return {parent}(observation,configuration)\n"
TELEMETRY = re.compile(r"^agent\.telemetry\s*=\s*([A-Za-z_][A-Za-z0-9_]*)\s*$")


ENTRY_ARGS = ["observation", "configuration"]


def _saved_callables(tree: ast.Module) -> dict[str, int]:
    """Module-level slots that capture a callable, mapped to the line that captures them."""
    out: dict[str, int] = {}
    for node in tree.body:
        if not (isinstance(node, ast.Assign) and len(node.targets) == 1
                and isinstance(node.targets[0], ast.Name)):
            continue
        value = node.value
        named = isinstance(value, ast.Name)
        # `_PG_HOST=[v for v in list(globals().values()) if callable(v)][-1]` captures the parent
        # without naming `agent`; missing it merges two layers and the ablation then deletes
        # globals the next layer still assigns to its telemetry.
        comp = value.value if isinstance(value, ast.Subscript) else value
        last_callable = (isinstance(comp, ast.ListComp) and getattr(comp.elt, "id", None) == "v"
                         and "globals()" in ast.unparse(comp))
        if named or last_callable:
            out[node.targets[0].id] = node.lineno
    return out


def layers(lines: list[str]) -> list[dict]:
    """Every stacked wrapper, in stack order: an entry-shaped function plus the slot it calls.

    Counting `def agent` is wrong on these packages. v53's live entry is `_e363_agent`,
    population's is `v15_submission_entry`, and each outer wrapper calls the callable it saved on
    the line above itself (`_E363_PARENT=_e361_agent`), so a `def agent`-only scan sees the inner
    segment and calls the real top of the stack "missing". The layer's own text runs from its
    parent-capture line through its end line; constants and helpers in between belong to it.
    """
    tree = ast.parse("\n".join(lines))
    saved = _saved_callables(tree)
    out = []
    for node in tree.body:
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        args = [a.arg for a in [*node.args.posonlyargs, *node.args.args]]
        if args != ENTRY_ARGS:
            continue
        called = {n.func.id for n in ast.walk(node)
                  if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)}
        slots = [slot for slot in saved if slot in called and saved[slot] < node.lineno]
        if not slots:
            continue
        parent = max(slots, key=lambda slot: saved[slot])
        out.append({"index": len(out), "name": node.name, "parent": parent,
                    "save_line": saved[parent] - 1, "def_line": node.lineno - 1,
                    "end_line": node.end_lineno})
    return out


def region_end(lines: list[str], layer: dict, following: dict | None) -> int:
    """Where this layer's own text stops: the next layer's parent-capture line, or end of file."""
    return following["save_line"] if following else len(lines)


def ablate_many(text: str, indexes: list[int]) -> tuple[str, list[str]]:
    """Ablate several layers at once.

    Successive single-layer calls are wrong here: each edit moves every later line number, so the
    second index would hit a different layer than the caller meant. All spans are taken from one
    parse and replaced from the bottom up.
    """
    lines = text.splitlines(keepends=False)
    found = layers(lines)
    chosen = [layer for layer in found if layer["index"] in set(indexes)]
    if len(chosen) != len(set(indexes)):
        missing = sorted(set(indexes) - {layer["index"] for layer in found})
        raise SystemExit(f"no ablatable layer(s) {missing}; this payload has {len(found)} layers")
    for layer in sorted(chosen, key=lambda l: l["def_line"], reverse=True):
        following = next((l for l in found if l["index"] == layer["index"] + 1), None)
        stop = region_end(lines, layer, following)
        body = (f"def {layer['name']}(observation,configuration=None):\n"
                f"    return {layer['parent']}(observation,configuration)\n")
        tail = lines[layer["end_line"]:stop]
        surviving = ast.parse("\n".join(lines[:layer["def_line"]] + tail + lines[stop:]))
        alive = _assigned_names(surviving) | _bound_names(surviving)
        lines = (lines[:layer["def_line"]] + body.splitlines()
                 + [line for line in tail
                    if not (TELEMETRY.match(line)
                            and TELEMETRY.match(line).group(1) not in alive)]
                 + lines[stop:])
    return "\n".join(lines) + "\n", [layer["parent"] for layer in chosen]


def ablate(text: str, index: int) -> tuple[str, str]:
    lines = text.splitlines(keepends=False)
    found = layers(lines)
    layer = next((l for l in found if l["index"] == index), None)
    if layer is None:
        raise SystemExit(f"no ablatable layer {index}; this payload has {len(found)} layers")
    following = next((l for l in found if l["index"] == index + 1), None)
    stop = region_end(lines, layer, following)
    body = (f"def {layer['name']}(observation,configuration=None):\n"
            f"    return {layer['parent']}(observation,configuration)\n")
    head, tail = lines[:layer["def_line"]], lines[layer["end_line"]:stop]
    # Telemetry is an offline attribute, never control flow: a report dict defined inside the body
    # just removed would otherwise leave a dangling assignment that kills the file at import.
    surviving = ast.parse("\n".join(head + tail + lines[stop:]))
    alive = _assigned_names(surviving) | _bound_names(surviving)
    kept = head + body.splitlines() + [
        line for line in tail
        if not (TELEMETRY.match(line) and TELEMETRY.match(line).group(1) not in alive)]
    return "\n".join(kept + lines[stop:]) + "\n", layer["parent"]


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
