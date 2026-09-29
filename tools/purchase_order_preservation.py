"""Build and locally verify the preregistered v9/3 order-dependency repair.

This tool never runs a full episode or treats one-turn cash as policy improvement.
The submitted parent is frozen; only its existing _mg_apply body is changed.
"""
from __future__ import annotations

import argparse
import ast
import copy
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
DEFAULT_PARENT = ROOT / "src/agent/experiments/fixtures/measured_bytes/v9_3_layer_stack_main.py"
PARENT_SHA256 = "36812d632b181fee7e0f249fa3a1eb364e0d373d6e4211f4e49803e8dd3582aa"
ENGINE_SHA256 = "bc8a54879ef02c7ea64b8b333d6a976f0ea65c4949149d01f463f23bccee653e"
_OLD = '        if o and len(o) >= 3 and o[0] in ("SELL", "BUY_PRODUCT", "BUY_SEED"):\n'
_NEW = ('        if o and (str(o[0]).startswith("BUY_") or o[0] == "HIRE"):\n'
        '            seen.clear()\n'
        '        if o and len(o) >= 3 and o[0] == "SELL":\n')


def build_source(parent_source: bytes, enabled: bool = True) -> bytes:
    """Return exact OFF bytes or the single, hash-pinned function edit."""
    actual = hashlib.sha256(parent_source).hexdigest()
    if actual != PARENT_SHA256:
        raise ValueError(f"parent input drift: expected {PARENT_SHA256}, got {actual}")
    if not enabled:
        return parent_source
    source = parent_source.decode("utf-8")
    functions = [node for node in ast.parse(source).body
                 if isinstance(node, ast.FunctionDef) and node.name == "_mg_apply"]
    if len(functions) != 1:
        raise ValueError("expected exactly one _mg_apply")
    node = functions[0]
    lines = source.splitlines(keepends=True)
    body = "".join(lines[node.lineno - 1:node.end_lineno])
    if body.count(_OLD) != 1:
        raise ValueError("frozen compactor body did not match")
    lines[node.lineno - 1:node.end_lineno] = [body.replace(_OLD, _NEW, 1)]
    result = "".join(lines).encode("utf-8")
    ast.parse(result)
    return result


def build(parent_path: Path | str, output_path: Path | str,
          enabled: bool = True) -> dict:
    parent_path, output_path = Path(parent_path), Path(output_path)
    if parent_path.resolve() == output_path.resolve():
        raise ValueError("cannot overwrite the frozen parent")
    source = build_source(parent_path.read_bytes(), enabled)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_bytes(source)
    return {"kind": "purchase-order-preservation-build",
            "captured_at": datetime.now(timezone.utc).isoformat(),
            "source": "tools/purchase_order_preservation.py build",
            "parent": str(parent_path), "parent_sha256": PARENT_SHA256,
            "output": str(output_path), "enabled": bool(enabled),
            "main_sha256": hashlib.sha256(source).hexdigest(),
            "bytes": len(source), "expected_entry": "ig_agent"}


def load_compactor(source: bytes):
    """Execute the actual function AST, avoiding unrelated module initialization."""
    tree = ast.parse(source)
    nodes = [node for node in tree.body
             if isinstance(node, ast.FunctionDef) and node.name == "_mg_apply"]
    if len(nodes) != 1:
        raise ValueError("expected one actual _mg_apply function")
    namespace = {"_MG_REPORT": {"mg_turns": 0, "mg_merged": 0, "mg_errors": 0}}
    exec(compile(ast.Module(body=nodes, type_ignores=[]), "<actual _mg_apply>", "exec"), namespace)
    return namespace["_mg_apply"]


def market_case(engine, orders, *, cash, shed, seeds=None, inventory=None, seat=0,
                opponent_orders=None):
    """Pinned official market execution; no projected or linear price surrogate."""
    farms = [engine._new_farm(10, 10000), engine._new_farm(10, 10000)]
    farms[seat]["money"] = cash
    private = [engine._new_private(), engine._new_private()]
    private[seat]["shed"].update(shed)
    private[seat]["seeds"].update(seeds or {})
    market = engine._new_market()
    if inventory:
        market["inventory"].update(inventory)
        engine._refresh_prices(market)
    observations = [SimpleNamespace(market=market, farms=farms, private=p) for p in private]
    queues = [copy.deepcopy(opponent_orders or []), copy.deepcopy(opponent_orders or [])]
    queues[seat] = copy.deepcopy(orders)
    states = [SimpleNamespace(observation=o, action={"market": q})
              for o, q in zip(observations, queues)]
    engine._process_market(states, SimpleNamespace(configuration={}))
    return {"cash": farms[seat]["money"],
            "shed": {k: v for k, v in private[seat]["shed"].items() if v},
            "seeds": {k: v for k, v in private[seat]["seeds"].items() if v},
            "market_inventory": dict(market["inventory"]),
            "hands": len(farms[seat]["hands"]),
            "unlocked_quadrants": farms[seat]["unlocked_quadrants"]}


def microcheck(parent_path: Path | str = DEFAULT_PARENT,
               out_path: Path | str | None = None) -> dict:
    """Verify synthetic dependency failures, byte identity, and real tape shape."""
    from tools.sell_price_calibration import load_engine_module
    parent_path = Path(parent_path)
    parent_source = parent_path.read_bytes()
    candidate_source = build_source(parent_source)
    parent = load_compactor(parent_source)
    candidate = load_compactor(candidate_source)
    engine, engine_path = load_engine_module()
    engine_sha = hashlib.sha256(Path(engine_path).read_bytes()).hexdigest()
    if engine_sha != ENGINE_SHA256:
        raise ValueError(f"engine input drift: {engine_sha}")
    namespace = {"__name__": "purchase_order_microcheck", "__file__": str(parent_path)}
    exec(compile(parent_source, str(parent_path), "exec"), namespace)
    native = copy.deepcopy(namespace["_IMPL"].chassis.routes[2][649]["market"])
    specs = [
        ("purchase_crosses_funding_sale",
         [["BUY_SEED", "WHEAT", 1], ["SELL", "CARROT", 1], ["BUY_SEED", "WHEAT", 1]],
         dict(cash=10, shed={"CARROT": 1})),
        ("sale_crosses_purchase",
         [["SELL", "WHEAT", 1], ["BUY_PRODUCT", "WHEAT", 1], ["SELL", "WHEAT", 1]],
         dict(cash=100, shed={"WHEAT": 1})),
        ("purchase_crosses_shed_release",
         [["BUY_PRODUCT", "WHEAT", 1], ["SELL", "CARROT", 1], ["BUY_PRODUCT", "WHEAT", 1]],
         dict(cash=10000, shed={"CARROT": 99})),
        ("native_route_2_step_649", native,
         dict(cash=10000, shed={"FERTILIZER": 18, "WOOL": 7, "EGG": 2, "WHEAT": 6})),
    ]
    cases = []
    for name, orders, inputs in specs:
        for seat in (0, 1):
            original_action = {"market": copy.deepcopy(orders)}
            old = parent({}, copy.deepcopy(original_action))["market"]
            new = candidate({}, copy.deepcopy(original_action))["market"]
            expected = market_case(engine, orders, seat=seat, **inputs)
            actual = market_case(engine, new, seat=seat, **inputs)
            previous = market_case(engine, old, seat=seat, **inputs)
            cases.append({"name": name, "seat": seat, "input": inputs,
                          "parent_input_orders": orders, "parent_compacted_orders": old,
                          "candidate_orders": new, "uncompacted_engine": expected,
                          "parent_engine": previous, "candidate_engine": actual,
                          "candidate_preserves_this_execution": actual == expected,
                          "parent_changes_this_execution": previous != expected})
    from kaggle_environments.agent import get_last_callable
    entry = get_last_callable(candidate_source.decode("utf-8"))
    passed = (all(c["candidate_preserves_this_execution"] and c["parent_changes_this_execution"]
                  for c in cases) and entry.__name__ == "ig_agent"
              and build_source(parent_source, enabled=False) == parent_source)
    result = {"kind": "purchase-order-preservation-official-engine-microcheck",
              "captured_at": datetime.now(timezone.utc).isoformat(),
              "source": (f'PYTHONHASHSEED=0 "{sys.executable}" "{Path(__file__).resolve()}" '
                         f'microcheck --parent "{parent_path}"'
                         + (f' --out "{Path(out_path)}"' if out_path else "")),
              "parent_sha256": PARENT_SHA256,
              "candidate_sha256": hashlib.sha256(candidate_source).hexdigest(),
              "engine_sha256": engine_sha, "official_entry": entry.__name__,
              "off_source_byte_identity": build_source(parent_source, False) == parent_source,
              "cases": cases, "verdict": "PASS" if passed else "FAIL",
              "full_episodes": 0,
              "limits": "Synthetic official-engine counterexamples and a real tape order shape; no natural incidence, terminal gain, or promotion claim. The repair preserves tested purchase dependencies, not all opponent-dependent order-index effects."}
    if out_path:
        destination = Path(out_path)
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="command", required=True)
    build_parser = subs.add_parser("build")
    build_parser.add_argument("--parent", type=Path, default=DEFAULT_PARENT)
    build_parser.add_argument("--out", type=Path, required=True)
    build_parser.add_argument("--off", action="store_true")
    check_parser = subs.add_parser("microcheck")
    check_parser.add_argument("--parent", type=Path, default=DEFAULT_PARENT)
    check_parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    result = (build(args.parent, args.out, not args.off) if args.command == "build"
              else microcheck(args.parent, args.out))
    print(json.dumps(result, ensure_ascii=False))
    return int(result.get("verdict") == "FAIL")


if __name__ == "__main__":
    raise SystemExit(main())
