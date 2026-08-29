import hashlib
import json
import re
from pathlib import Path

from kaggle_environments.envs.kaggriculture import kaggriculture as kg

from src.agent.capability import CAP_ID, ENV_VERSION, SOURCE_HASH
from src.agent.consumption import CapabilityProfile

CAPS_PATH = Path("src/agent/params/caps.json")


def _profile():
    return CapabilityProfile(str(CAPS_PATH))


def test_e3_caps_present_and_consumable():
    """E3 entrance gate (BLUEPRINT §204): the animal three + ongoing-fert caps
    must be recorded as version_specific with a hash matching the pinned wheel,
    so is_consumable() opens the gate for the L2a animal loop.
    """
    data = json.loads(CAPS_PATH.read_text())
    assert data["env_version"] == ENV_VERSION
    assert data["source_hash"] == SOURCE_HASH

    required = [
        CAP_ID.ANIMAL_ECONOMY,
        CAP_ID.FEED_COST,
        CAP_ID.HARVEST_GRANULARITY,
        CAP_ID.ONGOING_FERT_CAP,
    ]
    profile = _profile()
    for cap in required:
        assert cap.value in data["capabilities"], f"{cap.value} missing from caps.json"
        entry = data["capabilities"][cap.value]
        assert entry["state"] == "version_specific", f"{cap.value} state={entry['state']}"
        assert profile.is_consumable(cap.value), f"{cap.value} not consumable (hash mismatch?)"


def test_capability_registry_matches_caps_json_exactly():
    """CAP_ID and the shipped capability manifest are one registry.

    An entry present in only one side cannot be safely consumed or audited.
    """
    data = json.loads(CAPS_PATH.read_text())
    assert set(data["capabilities"]) == {cap.value for cap in CAP_ID}


def test_e3_caps_source_locations_recorded():
    """Each E3 cap must carry its pinned-wheel source location (MODELING.md B.3)."""
    data = json.loads(CAPS_PATH.read_text())
    caps = data["capabilities"]
    for cap in (CAP_ID.ANIMAL_ECONOMY, CAP_ID.FEED_COST,
                CAP_ID.HARVEST_GRANULARITY, CAP_ID.ONGOING_FERT_CAP):
        assert caps[cap.value].get("source_location"), f"{cap.value} missing source_location"


# Caps whose evidence is a schema/report rather than a line range in the engine.
_NON_LINE_CAPS = {CAP_ID.OPP_FLOW_IDENTIFIABILITY.value}
_LINE_REF = re.compile(r"kaggriculture\.py:((?:\d+-\d+|\d+)(?:,(?:\d+-\d+|\d+))*)$")


def test_every_cap_source_location_resolves_in_the_pinned_engine():
    """A non-empty `source_location` used to be enough, which let placeholders
    like `SELL-handler?` and `blueprint §5 L132` sit in caps.json indefinitely
    and let 1.32.4 line numbers survive the 1.32.6 bump. Require every entry to
    name real, in-range lines of the *pinned* engine file."""
    engine = Path(kg.__file__)
    assert hashlib.sha256(engine.read_bytes()).hexdigest() == SOURCE_HASH, (
        "engine drifted from caps.json; re-verify source locations (MODELING B.3)"
    )
    n_lines = len(engine.read_text().splitlines())

    caps = json.loads(CAPS_PATH.read_text())["capabilities"]
    for cap_id, entry in caps.items():
        loc = entry.get("source_location", "")
        if cap_id in _NON_LINE_CAPS:
            assert loc, f"{cap_id} missing source_location"
            continue
        m = _LINE_REF.match(loc)
        assert m, f"{cap_id}: source_location {loc!r} is not a kaggriculture.py line reference"
        for part in m.group(1).split(","):
            lo, _, hi = part.partition("-")
            lo, hi = int(lo), int(hi or lo)
            assert 0 < lo <= hi <= n_lines, f"{cap_id}: line range {part} outside 1..{n_lines}"
