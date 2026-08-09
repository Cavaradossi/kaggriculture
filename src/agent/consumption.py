import json
import os
from dataclasses import dataclass
from enum import Enum
from src.agent.capability import ENV_VERSION, SOURCE_HASH


class Provenance(str, Enum):
    LEDGER = "ledger-derived"
    GATED = "gated"
    PROVISIONAL = "provisional"


class Usage(str, Enum):
    QUOTA = "quota_allowed"
    SCORE = "score_only"
    EXPERIMENT = "experiment_only"


@dataclass
class LedgerValue:
    value: object
    provenance: Provenance
    usage: Usage
    cap_id: str = ""
    env_version: str = ENV_VERSION
    source_hash: str = SOURCE_HASH


class CapabilityProfile:
    def __init__(self, caps_json_path=None):
        self.entries = {}
        self.env_version = None
        self.source_hash = None
        self.corrupt = False
        if caps_json_path and os.path.exists(caps_json_path):
            try:
                with open(caps_json_path) as f:
                    data = json.load(f)
            except (OSError, ValueError):
                # CAP-006: an unreadable or malformed caps file must not take the
                # turn down with it. Raising here propagates through _compose to
                # agent(), which answers empty_action() -- and since _PROFILE stays
                # None it does so on EVERY turn: 720 PASSes and a [3000, 3000]
                # false green. Fail closed instead. Nothing is consumable, so every
                # gated purchase is skipped, but the unit layer (water / harvest /
                # plant) keeps running, which is the conservative fallback CAP-006
                # actually asks for.
                data = None
            if not isinstance(data, dict):
                self.corrupt = True
                data = {}
            # Real capability definitions live under "capabilities" in caps.json.
            # (Previously we iterated the top-level keys, so is_consumable() could
            # never find a cap -> every gate returned False: a silent false green.)
            caps = data.get("capabilities")
            if caps is None:
                caps = {}
            elif not isinstance(caps, dict):
                self.corrupt = True
                caps = {}
            self.entries = dict(caps)
            self.env_version = data.get("env_version")
            self.source_hash = data.get("source_hash")

    def is_consumable(self, cap_id):
        e = self.entries.get(cap_id)
        # A non-dict entry is schema corruption (CAP-006), not a capability:
        # e.get(...) would raise and kill the turn. Refuse it instead.
        if not e or not isinstance(e, dict):
            return False
        st = e.get("state")
        if st == "verified":
            return True
        if st == "version_specific":
            # Fall back to the file-level env_version/source_hash when a cap
            # entry omits its own (the current caps.json does not embed them).
            ev = e.get("env_version", self.env_version)
            sh = e.get("source_hash", self.source_hash)
            return ev == ENV_VERSION and sh == SOURCE_HASH
        return False


def _hash_ok(v: LedgerValue):
    return v.env_version == ENV_VERSION and v.source_hash == SOURCE_HASH


def can_score(v: LedgerValue, profile: CapabilityProfile = None):
    """CAP-002/003: ledger-derived (hash match) + quota_allowed|score_only -> True."""
    if v.provenance != Provenance.LEDGER:
        return False
    if not _hash_ok(v):
        return False
    if v.usage in (Usage.QUOTA, Usage.SCORE):
        return True
    return False


def can_enter_param_grid(v: LedgerValue, profile: CapabilityProfile = None):
    """CAP-003/004: ledger-derived + quota_allowed; GATED is never admitted.

    A GATED value requires both a verified cap AND a rebuilt ledger row (CAP-004).
    Until the ledger row exists, GATED is rejected regardless of profile, so we
    reject it outright here instead of leaving an unreachable branch.
    """
    if v.provenance == Provenance.GATED:
        return False
    if v.provenance != Provenance.LEDGER:
        return False
    if not _hash_ok(v):
        return False
    return v.usage == Usage.QUOTA

