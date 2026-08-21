#!/usr/bin/env python3
"""Checkpointed day-boundary compiler vs pass. Seed 0 smoke; not 19100."""
from __future__ import annotations

import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from tools.day_boundary_compiler import (  # noqa: E402
    compile_day_options,
    play_compiled_episode,
)

OUT = os.path.join(
    ROOT, "src", "agent", "experiments", "results",
    "oracle_above_frontier", "day_compiler_vs_pass_seed0.json",
)
CATALOG = os.path.join(
    ROOT, "src", "agent", "experiments", "results",
    "oracle_above_frontier", "day_compiler_catalog.json",
)


def _pass_factory():
    def agent(_obs, _cfg):
        return {"farmer": ["PASS"], "hands": [], "market": []}

    return agent


def main():
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(CATALOG, "w", encoding="utf-8") as fh:
        json.dump({
            "kind": "day_boundary_compiler_catalog",
            "production_continuation_index": 0,
            "options": compile_day_options(),
            "not_behavior_clone": True,
            "p5_terminal_forbidden": True,
        }, fh, indent=2, ensure_ascii=False)
        fh.write("\n")
    if os.path.isfile(OUT):
        with open(OUT, encoding="utf-8") as fh:
            prev = json.load(fh)
        if prev.get("crash") is False and prev.get("candidate_reward") is not None:
            print("skip existing", OUT, flush=True)
            return 0
    rec = play_compiled_episode(
        0, _pass_factory, candidate_first=True,
        log=lambda msg: print(msg, flush=True),
    )
    rec["note"] = "compiler smoke vs pass; not 19100; not live tetsuya"
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(rec, fh, indent=2, ensure_ascii=False)
        fh.write("\n")
    print("score", rec.get("candidate_reward"), "margin", rec.get("game_margin"),
          "chosen", rec.get("chosen_by_day"), flush=True)
    print("wrote", OUT, flush=True)
    return 1 if rec.get("crash") else 0


if __name__ == "__main__":
    raise SystemExit(main())
