"""Stable operator Kaggle identity. Display and team names are mutable labels."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
IDENTITY_PATH = ROOT / "replay_catalog" / "references" / "operator-identity.json"


def load_identity():
    return json.loads(IDENTITY_PATH.read_text(encoding="utf-8"))


def team_name_aliases():
    doc = load_identity()
    names = []
    current = doc.get("team_name")
    if current:
        names.append(current)
    for name in doc.get("team_name_aliases") or []:
        if name not in names:
            names.append(name)
    for name in doc.get("former_team_names") or []:
        if name not in names:
            names.append(name)
    return tuple(names)


def is_our_team_name(name):
    return name in set(team_name_aliases())


def is_our_display_name(name):
    return name == load_identity().get("display_name")
