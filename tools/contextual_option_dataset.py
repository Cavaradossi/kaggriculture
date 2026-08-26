"""Build leakage-checked student rows from engine-teacher plan labels.

The adapter intentionally accepts counterfactual option labels only.  A
replay action is not a valid label for this dataset because it describes what
an observed agent did, not what an option would have caused.
"""
from __future__ import annotations

from typing import Any, Dict, Iterable, Mapping, Sequence

from tools.contextual_option_policy import (
    OPTION_NAMES,
    extract_macro_state,
)


def _plan_label(plan: Mapping[Any, Any], day: int) -> str:
    for key in (day, str(day)):
        if key in plan:
            label = plan[key]
            if label not in OPTION_NAMES:
                raise ValueError("unknown teacher option")
            return str(label)
    raise ValueError("teacher plan missing day")


def build_rows(records: Sequence[Mapping[str, Any]], plans: Mapping[str, Mapping[Any, Any]], *, split: str) -> list[Dict[str, Any]]:
    """Join current observations with same-day teacher option labels.

    ``records`` must carry ``episode_id``, ``day``, ``split`` and
    ``observation``.  The requested split is explicit and every record must
    belong to it.  Plans are keyed by episode id and contain day -> option;
    this keeps adjacent observations from being silently re-labelled.
    """
    if split not in ("train", "validation", "holdout"):
        raise ValueError("invalid split")
    rows: list[Dict[str, Any]] = []
    for record in records:
        if not isinstance(record, Mapping) or record.get("split") != split:
            raise ValueError("record split mismatch")
        episode_id = str(record.get("episode_id"))
        if episode_id not in plans or not isinstance(plans[episode_id], Mapping):
            raise ValueError("missing teacher plan")
        try:
            day = int(record.get("day"))
        except (TypeError, ValueError, OverflowError) as exc:
            raise ValueError("invalid record day") from exc
        state = extract_macro_state(record.get("observation"))
        if not state.valid:
            raise ValueError("invalid observation: %s" % ",".join(state.warnings))
        rows.append({
            "episode_id": episode_id,
            "day": day,
            "split": split,
            "features": state.as_dict(),
            "label": _plan_label(plans[episode_id], day),
            "label_provenance": "engine_counterfactual_teacher",
            "behavior_clone": False,
        })
    return rows


def assert_episode_disjoint(rows: Iterable[Mapping[str, Any]]) -> None:
    """Reject a dataset where one episode appears in multiple splits."""
    seen: Dict[str, str] = {}
    for row in rows:
        episode_id = str(row.get("episode_id"))
        split = row.get("split")
        previous = seen.get(episode_id)
        if previous is not None and previous != split:
            raise ValueError("episode appears in multiple splits")
        seen[episode_id] = str(split)

