"""Build the one graft this card licensed: a cash-adequacy test in front of v53's forward-sale hold-back.

What changes and nothing else: v53's advance layer withholds the first planned sale of the next few
turns (`protected`), because that sale may be what funds a purchase. The donor V49 asks a numeric
question instead - does the money on hand already cover everything the tape plans to spend inside the
look window? - and when the answer is yes it lifts the hold-back. This tool inserts exactly that test
into the parent's own bytes and nothing else.

It is a patch recipe, not a fork: every anchor must occur exactly once, the parent must already define
the three helpers the inserted code calls, and the result must compile. Any failure stops the run,
because a graft that silently misses its anchor would play a whole season looking exactly like the
parent - the failure this card preregistered against.

Run:  python tools/oss_layer_graft.py --parent <v53 main.py> --out <grafted main.py>
          [--report <graft.json>] [--allow-bytes <sha256 prefix>]
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

EXPECTED_PARENT_BYTES = "20fe549dd457"

# The parent must already own these; the inserted code calls them and nothing else of the parent's.
REQUIRED_HELPERS = ("_r37_market_price", "_adv_future", "_v219_fib")

ANCHOR_HOLD_BACK = ("    plan=[(t,item,q) for t,item,q in plan if item!=protected]\n")
ANCHOR_ENTRY_AFTER = ("    protected=first[1] if _ADV_PROTECT and first is not None "
                      "and first[0]=='SELL' else None\n")

INSERTED_GUARD = '''
# Grafted from Ahmed V49 (_e346_funded): the hold-back is lifted when the money on hand already
# covers everything the tape plans to spend inside the look window. Parent helpers only.
_E346_REPORT=dict(released=0,declined=0,errors=0)
def _e346_funded(obs,action,look):
    try:
        step=int(obs['step']);p=int(obs['player']);farm=obs['farms'][p]
        # Native route changes at shop revelations; do not budget across them.
        if any(t in (144,216,288,360,432,504,576,648) for t in range(step+1,min(719,step+look+1))):return False
        cost=1000
        hires=len(farm['hands'])
        prices={it:_r37_market_price(it,int(obs['market']['inventory'][it])-2000) for it in ('WHEAT','FERTILIZER')}
        sequences=[(step,action.get('market') or [])]+[(t,_adv_future(p,t)) for t in range(step+1,min(719,step+look+1))]
        day=step//24
        for t,orders in sequences:
            if t//24!=day:day=t//24;hires=0
            for o in orders:
                if not o:continue
                op=o[0]
                if op=='HIRE':cost+=_v219_fib(hires);hires+=1
                elif op=='BUY_LAND':cost+=4000
                elif op in ('BUY_PRODUCT','BUY_ANIMAL','BUY_SEED'):
                    if len(o)<3:return False
                    table=prices if op=='BUY_PRODUCT' else ({'GOOSE':300,'COW':400,'SHEEP':500} if op=='BUY_ANIMAL' else {'WHEAT':10,'CARROT':20,'TOMATO':50,'STRAWBERRY':100,'MELON':80})
                    if o[1] not in table:return False
                    cost+=max(0,int(o[2]))*table[o[1]]
        return float(farm['money'])>=cost
    except Exception:
        _E346_REPORT['errors']+=1
        return False

'''

INSERTED_DECISION = '''    if protected is not None and _e346_funded(obs,action,_ADV_LOOK):
        protected=None
        _E346_REPORT['released']+=1
    else:
        _E346_REPORT['declined']+=1
'''


def defined_names(text: str) -> set:
    return set(re.findall(r"^(?:def|class)\s+([A-Za-z_][A-Za-z_0-9]*)", text, re.M))


ANCHOR_DEFINITION = "def _adv_apply("


def assert_reachable(text: str, name: str = "_e346_funded") -> int:
    """A grafted helper nobody calls plays a whole season and looks exactly like the parent.

    That is how a transplant was once mistaken for a result, so reachability is asserted here rather
    than trusted. Calls are counted from the syntax tree, not from text: a comment that mentions the
    name is not a call, and counting lines made this check pass on a file that only appended the
    guard without wiring it in.
    """
    tree = ast.parse(text)
    defined = any(isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == name
                  for node in ast.walk(tree))
    calls = sum(1 for node in ast.walk(tree)
                if isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                and node.func.id == name)
    if not defined:
        raise ValueError("the grafted %s is not defined" % name)
    if calls < 1:
        raise ValueError("the grafted %s is never called; this would measure nothing" % name)
    return calls


def build_graft(parent_text: str) -> str:
    """The parent's bytes plus exactly the guard, or a refusal that says which check failed.

    Two insertions, each anchored and counted once: the guard definition above the function that will
    call it, and the decision between the parent's own hold-back line and the line that filters it.
    """
    if "_e346_funded" in parent_text:
        raise ValueError("the parent already defines the guard; this would not be a transplant")
    missing = [name for name in REQUIRED_HELPERS if name not in defined_names(parent_text)]
    if missing:
        raise ValueError("the parent does not define what the guard calls: %s" % ", ".join(missing))
    for anchor, label in ((ANCHOR_DEFINITION, "the function to graft into"),
                          (ANCHOR_ENTRY_AFTER, "the hold-back decision"),
                          (ANCHOR_HOLD_BACK, "the hold-back filter")):
        hits = parent_text.count(anchor)
        if hits != 1:
            raise ValueError("%s must occur exactly once, found %d: %r" % (label, hits, anchor[:52]))
    grafted = parent_text.replace(ANCHOR_DEFINITION,
                                  INSERTED_GUARD.lstrip("\n") + ANCHOR_DEFINITION, 1)
    grafted = grafted.replace(ANCHOR_ENTRY_AFTER, ANCHOR_ENTRY_AFTER + INSERTED_DECISION, 1)
    assert_reachable(grafted)
    return grafted


FORBIDDEN_MODULES = ("socket", "urllib", "http", "requests", "subprocess", "torch", "numpy")
FORBIDDEN_STRINGS = (".kaggle/", "KAGGLE_USERNAME", "KAGGLE_KEY", "C:\\", "D:\\", "/home/", "/Users/")


def release_scan(source: str) -> dict:
    """What a shipped entry must not do, read from the syntax tree rather than from text.

    A plain grep flags the English word "requests" in a comment and calls a clean package dirty, so
    every check here looks at imports, calls and string constants instead. The same mistake in the
    reachability check is what caught this: count what the syntax means, not what a line contains.
    """
    tree = ast.parse(source)
    findings = {"network_or_dev_imports": [], "environment_reads": [], "file_writes": [],
                "credential_or_absolute_strings": []}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            findings["network_or_dev_imports"] += [alias.name for alias in node.names
                                                    if alias.name.split(".")[0] in FORBIDDEN_MODULES]
        elif isinstance(node, ast.ImportFrom) and (node.module or "").split(".")[0] in FORBIDDEN_MODULES:
            findings["network_or_dev_imports"].append(node.module)
        elif isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name) \
                and node.value.id == "os" and node.attr == "environ":
            findings["environment_reads"].append("line %d: os.environ" % node.lineno)
        elif isinstance(node, ast.Call):
            name = getattr(node.func, "id", None) or getattr(node.func, "attr", None)
            if name in ("system", "popen", "urlopen", "socket", "Popen") or (name == "getenv"):
                findings["environment_reads"].append("line %d: %s()" % (node.lineno, name))
            if name == "open" and len(node.args) >= 2 and isinstance(node.args[1], ast.Constant) \
                    and any(mode in str(node.args[1].value) for mode in ("w", "a")):
                findings["file_writes"].append("line %d: open(..., %r)" % (node.lineno, node.args[1].value))
        elif isinstance(node, ast.Constant) and isinstance(node.value, str):
            findings["credential_or_absolute_strings"] += [
                "line %d: %s" % (getattr(node, "lineno", 0), text) for text in FORBIDDEN_STRINGS
                if text in node.value and len(node.value) < 80]
    return {"counts": {key: len(set(value)) for key, value in findings.items()},
            "findings": {key: sorted(set(value)) for key, value in findings.items()},
            "clean": not any(set(value) for value in findings.values())}


def adoption_scan(root: Path, pattern: str = "ahmedberatozer__kaggriculture-v5*") -> list:
    """Does any later release of this line carry the guard we are reintroducing?

    That matters for how the result is described. A change the line's own author stopped shipping is
    a recombination of someone else's abandoned experiment, not a novel idea, and the reader deserves
    to know which one this is before any number is attached to it.
    """
    rows = []
    for package in sorted(root.glob(pattern)):
        try:
            path = source_of(package)
        except FileNotFoundError:
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        definitions = len(re.findall(r"^def _e346_funded\b", text, re.M))
        calls = len(re.findall(r"_e346_funded\(", text)) - definitions
        rows.append({"package": package.name, "entry": str(path),
                     "entry_sha256_12": hashlib.sha256(path.read_bytes()).hexdigest()[:12],
                     "guard_definitions": definitions, "guard_call_sites": calls,
                     "carries_the_guard": definitions > 0})
    return rows


def source_of(package: Path) -> Path:
    plain = package / "main.py"
    if plain.is_file():
        return plain
    found = sorted(package.rglob("main.py"))
    if not found:
        raise FileNotFoundError(package)
    return found[0]


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--parent", type=Path)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--report", type=Path)
    parser.add_argument("--allow-bytes", default=EXPECTED_PARENT_BYTES)
    parser.add_argument("--adoption-scan", type=Path,
                        help="the extracted open-source package directory; prints who else ships the guard")
    args = parser.parse_args(argv)

    if args.adoption_scan:
        if not args.adoption_scan.is_dir():
            print("fail closed: no such capture root %s" % args.adoption_scan, file=sys.stderr)
            return 1
        rows = adoption_scan(args.adoption_scan)
        print(json.dumps({"kind": "oss_guard_adoption_scan", "packages_scanned": len(rows),
                          "any_package_carries_the_guard": any(row["carries_the_guard"] for row in rows),
                          "packages": rows}, indent=1))
        return 0
    if not args.parent or not args.out:
        print("--parent and --out are required unless --adoption-scan is given", file=sys.stderr)
        return 2

    raw = args.parent.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if not digest.startswith(args.allow_bytes):
        print("fail closed: %s is %s, not the pinned parent %s"
              % (args.parent, digest[:12], args.allow_bytes), file=sys.stderr)
        return 1
    try:
        grafted = build_graft(raw.decode("utf-8"))
    except ValueError as error:
        print("refusing to graft: %s" % error, file=sys.stderr)
        return 1
    try:
        compile(grafted, str(args.parent), "exec")
    except SyntaxError as error:
        print("the grafted parent does not compile: %s" % error, file=sys.stderr)
        return 1

    out = args.out
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(grafted, encoding="utf-8", newline="\n")
    grafted_bytes = out.read_bytes()
    lines_before = raw.decode("utf-8").splitlines()
    added = [line for line in grafted.splitlines() if line not in set(lines_before)]
    report = {"kind": "oss_layer_graft",
              "card": "CARD-OSS-BASE-SINGLE-LAYER-TRANSPLANT-20260926",
              "parent_path": str(args.parent), "parent_sha256": digest,
              "grafted_sha256": hashlib.sha256(grafted_bytes).hexdigest(),
              "grafted_lines": grafted.count("\n") + 1,
              "parent_lines": len(lines_before),
              "inserted_block_lines": len(INSERTED_GUARD.splitlines()) + len(INSERTED_DECISION.splitlines()),
              "anchors_required_once": [ANCHOR_ENTRY_AFTER.strip(), ANCHOR_HOLD_BACK.strip()],
              "compiles": True,
              "not_verified_here": "whether the inserted test ever returns True during a real season; "
                                  "that is the G1 trigger count, not this tool"}
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(json.dumps(report, indent=1), encoding="utf-8")
    print("parent %s (%d lines) -> grafted %s (%d lines, %d new)"
          % (digest[:12], len(lines_before), report["grafted_sha256"][:12],
             report["grafted_lines"], len(added)))
    print("wrote %s" % out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
