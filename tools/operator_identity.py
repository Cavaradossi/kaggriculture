"""Load our Kaggle identity. Labels change; username and team_id do not."""
from __future__ import annotations

import json
from pathlib import Path

from tools.audit_open_source import assert_external_evidence

ROOT = Path(__file__).resolve().parents[1]
IDENTITY_PATH = ROOT / "replay_catalog" / "references" / "operator-identity.json"


def load_operator_identity(path=IDENTITY_PATH):
    document = json.loads(Path(path).read_text(encoding="utf-8"))
    return assert_external_evidence(document, path)


def current_team_name():
    return str(load_operator_identity()["team_name"])


def team_name_aliases():
    document = load_operator_identity()
    names = []
    for key in ("team_name", "team_name_aliases", "former_team_names"):
        value = document.get(key)
        if isinstance(value, str) and value:
            names.append(value)
        elif isinstance(value, list):
            names.extend(str(item) for item in value if item)
    seen = []
    for name in names:
        if name not in seen:
            seen.append(name)
    return seen


def is_our_team_name(name):
    return name in set(team_name_aliases())
