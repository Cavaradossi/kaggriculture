"""Frozen train/validation/holdout access with a one-shot holdout seal."""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PREREG = os.path.join(
    ROOT, "src", "agent", "experiments", "prereg", "windows_scaling_campaign.json"
)
RESULTS = os.path.join(
    ROOT, "src", "agent", "experiments", "results", "windows_scaling_campaign"
)
HOLDOUT_LOCK = os.path.join(RESULTS, "holdout.lock")


def load_prereg():
    with open(PREREG, encoding="utf-8") as fh:
        return json.load(fh)


def seeds_for(split, slice_pair=None, phase=None, consume_holdout=False):
    prereg = load_prereg()
    if split not in ("train", "validation", "holdout"):
        raise ValueError("unknown split %r" % split)
    if split == "holdout":
        if phase != 4:
            raise RuntimeError("holdout is sealed until Phase 4")
        if not consume_holdout:
            raise RuntimeError("holdout requires consume_holdout=True")
        os.makedirs(RESULTS, exist_ok=True)
        if os.path.exists(HOLDOUT_LOCK):
            raise RuntimeError("holdout already read; lock at %s" % HOLDOUT_LOCK)
        with open(HOLDOUT_LOCK, "w", encoding="utf-8") as fh:
            fh.write("phase4\n")
    seeds = list(prereg["seeds"][split])
    if slice_pair is not None:
        lo, hi = slice_pair
        seeds = seeds[lo:hi]
    return seeds, prereg
