import json
from pathlib import Path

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


def test_e3_caps_source_locations_recorded():
    """Each E3 cap must carry its pinned-wheel source location (MODELING.md B.3)."""
    data = json.loads(CAPS_PATH.read_text())
    caps = data["capabilities"]
    for cap in (CAP_ID.ANIMAL_ECONOMY, CAP_ID.FEED_COST,
                CAP_ID.HARVEST_GRANULARITY, CAP_ID.ONGOING_FERT_CAP):
        assert caps[cap.value].get("source_location"), f"{cap.value} missing source_location"
