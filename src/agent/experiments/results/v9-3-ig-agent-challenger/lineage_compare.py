"""RESEARCH 4.43 stop condition 5: is the challenger a different package, or the same lineage renamed?

Header-byte similarity answered this only weakly. What actually defines a package in this family is
the ORDER of its layer wrappers: each layer does `_<LAYER>_PARENT = agent` and then rebinds `agent`,
so the behavior is the sequence, and the entry is whatever callable the loader picks last. Two bytes
with the same layers in a different order are different programs; two bytes with the same order and
different constants are the same program with a knob turned. This script prints both, without exec.
"""

import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

CODE_ROOT = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(CODE_ROOT))
from tools import oss_ladder  # noqa: E402

BYTES = {
    "36812d632b18": "challenger (v9/3 over public V39, entry ig_agent)",
    "80b97ae30c0f": "base (uploaded 56506970)",
    "75fa1c89dde4": "in-slot valve-off (base + one constant)",
    "e9f4024bd018": "nb3 (uploaded 56632891)",
    "20fe549dd457": "in-slot v53 body",
}

PARENT_RE = re.compile(r"^(_[A-Za-z0-9]+_PARENT)\s*=\s*([A-Za-z_][A-Za-z0-9_]*)\s*$")
DEF_RE = re.compile(r"^def ([A-Za-z_][A-Za-z0-9_]*)\s*\(\s*observation")
CONST_RE = re.compile(r"^(V9_[A-Z_]+|R3[0-9]_[A-Z_]+)\s*=\s*(.{0,70})$")


def profile(path):
    text = path.read_text(encoding="utf-8", errors="replace").splitlines()
    layers, defs, first, last = [], [], {}, {}
    for line in text:
        m = PARENT_RE.match(line)
        if m:
            layers.append("%s<-%s" % (m.group(1).strip("_"), m.group(2)))
            continue
        m = DEF_RE.match(line)
        if m:
            defs.append(m.group(1))
            continue
        m = CONST_RE.match(line)
        if m:
            # A module body runs top to bottom, so a name defined twice holds its LAST value.
            # Comparing first occurrences invented a fake difference for the base, which sets
            # V9_RACE_DEFAULT to 40 at one line and 44 at a later one.
            value = m.group(2).split("#")[0].strip()
            first.setdefault(m.group(1), value)
            last[m.group(1)] = value
    return {"lines": len(text), "layer_order": layers, "layers": len(layers),
            "top_level_agent_defs": defs,
            "constants": {k: {"first": first[k], "effective": v, "rebound": v != first[k]}
                          for k, v in last.items()}}


def main():
    captured = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    out = {"kind": "research-4.43-stop-condition-5-lineage-compare",
           "captured_at": captured, "source": "python "
           "src/agent/experiments/results/v9-3-ig-agent-challenger/lineage_compare.py",
           "payloads": {}}
    for name, role in BYTES.items():
        path = Path(oss_ladder.resolve(name))
        item = profile(path)
        item["role"] = role
        item["exists"] = path.is_file()
        item["size_bytes"] = path.stat().st_size if path.is_file() else None
        out["payloads"][name] = item
        print("%s %-46s lines %5d layers %2d entry-defs %s" % (
            name, role[:46], item["lines"], item["layers"], item["top_level_agent_defs"][-3:]))
    cand = out["payloads"]["36812d632b18"]
    for name in BYTES:
        if name == "36812d632b18":
            continue
        other = out["payloads"][name]
        shared = set(cand["layer_order"]) & set(other["layer_order"])
        seq_c = [l for l in cand["layer_order"] if l in shared]
        seq_o = [l for l in other["layer_order"] if l in shared]
        print("\nchallenger vs %s: %d layer bindings in common (challenger has %d, it has %d)" % (
            name, len(shared), len(seq_c), len(seq_o)))
        print("   common bindings in the same order: %s" % (seq_c == seq_o))
        print("   challenger-only: %s" % [l for l in cand["layer_order"] if l not in shared])
        print("   %s-only: %s" % (name, [l for l in other["layer_order"] if l not in shared]))
    diff = {}
    for key in sorted(cand["constants"]):
        mine = cand["constants"][key]["effective"]
        for name in BYTES:
            if name == "36812d632b18":
                continue
            theirs = out["payloads"][name]["constants"].get(key, {}).get("effective")
            if theirs is not None and theirs != mine:
                diff.setdefault(key, {})[name] = "%s vs %s" % (mine, theirs)
    out["constant_differences"] = diff
    print("\nconstants that differ from the challenger: %s" % json.dumps(diff, indent=2)[:1600])
    target = Path(__file__).with_name("lineage_compare.json")
    target.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("wrote", target)


if __name__ == "__main__":
    main()
