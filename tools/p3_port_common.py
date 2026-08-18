"""CARD-POLICY-P3-PORT offline helpers. Not imported by policy."""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PREREG_PATH = ROOT / "src" / "agent" / "experiments" / "prereg" / "p3_lookup_port.json"
ENGINE_SHA = "fb9215c5e21a25243e2d13e75b3d70a79cf7d78fff150a90f1bb5eacf9ba2bcf"
SELECT_OPPONENTS = ("production", "incumbent")
VAL_OPPONENTS = ("production", "incumbent", "p3")
SPLITS = {
    "smoke": (14200, 14203),
    "validation": (14204, 14219),
    "holdout": (14220, 14235),
}
SEALED_SPLITS = frozenset({"holdout"})
SMOKE_SEEDS = (14200, 14201, 14202, 14203)
OFFPATH_SEEDS = (14200, 14201)


class HoldoutLocked(RuntimeError):
    """CARD-POLICY-P3-PORT must not read the sealed holdout split."""


def utc_now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def load_prereg():
    return json.loads(PREREG_PATH.read_text(encoding="utf-8"))


def engine_sha():
    import kaggle_environments.envs.kaggriculture.kaggriculture as kag
    return hashlib.sha256(open(kag.__file__, "rb").read()).hexdigest()


def require_engine():
    got = engine_sha()
    if got != ENGINE_SHA:
        raise SystemExit("engine hash %s != pin %s" % (got, ENGINE_SHA))
    return got


def split_for_seed(seed):
    seed = int(seed)
    for name, (lo, hi) in SPLITS.items():
        if lo <= seed <= hi:
            return name
    return None


def seeds_for_split(name):
    lo, hi = SPLITS[name]
    return list(range(lo, hi + 1))


def assert_split_readable(split, unlock_holdout=False):
    if split in SEALED_SPLITS and not unlock_holdout:
        raise HoldoutLocked("holdout split %s is sealed for CARD-POLICY-P3-PORT" % split)


def action_hash(act):
    return hashlib.sha256(json.dumps(act, sort_keys=True, default=str).encode()).hexdigest()


def parse_claimed_ranges(registry):
    ranges = []
    for spec in registry.get("historical_do_not_reuse") or []:
        lo, hi = spec.split("-")
        ranges.append((spec, int(lo), int(hi)))
    for campaign in (registry.get("campaigns") or {}).values():
        for block in campaign.values():
            if isinstance(block, dict) and "lo" in block and "hi" in block:
                ranges.append(("campaign", int(block["lo"]), int(block["hi"])))
    return ranges


def ranges_overlap(a, b):
    return not (a[1] < b[0] or b[1] < a[0])


def write_json(path, payload):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, default=str) + "\n", encoding="utf-8")


def append_jsonl(path, rec):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec, default=str) + "\n")


def load_jsonl(path):
    path = Path(path)
    if not path.is_file():
        return []
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line:
            rows.append(json.loads(line))
    return rows
