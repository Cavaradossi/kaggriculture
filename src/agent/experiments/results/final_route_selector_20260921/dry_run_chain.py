"""Synthetic dry-run of the card 28 stats+serialization chain before any engine minutes.

Fake play_one rows feed payload_for_stage/oracle_stats/bound exactly as the train stage would,
and the payload is written to JSON on disk. No kaggle_environments import, no episodes.
"""
import json
import os
import sys

HERE = os.path.abspath(os.path.dirname(__file__))
while not os.path.exists(os.path.join(HERE, "main.py")) and HERE != os.path.dirname(HERE):
    HERE = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from tools.final_route_counterfactuals import (  # noqa: E402
    ARM_NAMES, RESULTS, oracle_stats, payload_for_stage)

seeds = list(range(1080000, 1080004))
rows = []
for arm_index, arm in enumerate(["base"] + ARM_NAMES):
    effective = 0 if arm in ("base", "tail2") else arm_index
    for seed_index, seed in enumerate(seeds):
        for seat in (0, 1):
            features = {"money": 500.0 + seed_index, "price_WHEAT": 24.0,
                        "route_shop_0": "BAKERY", "own_crop_WHEAT_at_2": 3}
            rows.append({"arm": arm, "seed": seed, "seat": seat,
                         "cash": 90000.0 + effective * 100 + seed_index * 10 + seat,
                         "features_at_final": features, "statuses": ["DONE", "DONE"],
                         "seconds": 0.01, "crash": "", "pythonhashseed": "0"})
payload = payload_for_stage("train", rows, seeds, "synthetic-examiner-hash")
os.makedirs(RESULTS, exist_ok=True)
out = os.path.join(RESULTS, "synthetic_dry_run.json")
with open(out, "w", encoding="utf-8") as handle:
    json.dump(payload, handle, ensure_ascii=False, indent=1)
print("identity_exact:", payload["identity_exact_zero_per_cell"],
      "| feature_disagreements:", len(payload["feature_arm_disagreement_cells"]),
      "| oracle_mean:", payload["world_conditional_oracle"]["mean"],
      "| wrote:", out)
assert payload["identity_exact_zero_per_cell"] is True
assert payload["feature_arm_disagreement_cells"] == []
assert payload["world_conditional_oracle"]["clusters"] == len(seeds)
print("DRY_RUN_OK")
