"""Contextual macro-option selection for Phase 2 research.

This module is deliberately independent from the online policy.  It turns a
real observation into a small, online-observable feature vector and selects
among a frozen option catalogue.  Invalid assets and unknown states always
fall back to ``production_continuation``.

The model format is a compact centroid ranker.  It is intended as the first
student representation after an engine teacher has produced counterfactual
labels; it is not behavior cloning and it must not be used without a closed
loop gate.
"""
from __future__ import annotations

import hashlib
import json
import math
from dataclasses import dataclass
from typing import Any, Dict, Iterable, Mapping, Optional, Sequence, Tuple


SCHEMA_VERSION = 1
MODEL_KIND = "contextual_option_centroid"
PRODUCTION_CONTINUATION = "production_continuation"

# Keep the option set small and stable.  Index zero is the mandatory fallback.
OPTION_NAMES = (
    PRODUCTION_CONTINUATION,
    "expand_land_engine_min_cash",
    "fert_dump_pref",
    "fert_withhold",
    "product_dump_pref",
)

FEATURE_NAMES = (
    "day",
    "hour",
    "cash_bucket",
    "paid_land",
    "crew",
    "herd",
    "crop_total",
    "wheat_tiles",
    "melon_tiles",
    "strawberry_tiles",
    "shed_used",
    "fertilizer_market_bucket",
    "wheat_market_bucket",
    "melon_market_bucket",
    "opponent_cash_bucket",
    "opponent_paid_land",
    "opponent_herd",
    "opponent_crop_total",
)

FEATURE_SCALES = {
    "day": 5.0,
    "hour": 8.0,
    "cash_bucket": 4.0,
    "paid_land": 1.0,
    "crew": 4.0,
    "herd": 8.0,
    "crop_total": 16.0,
    "wheat_tiles": 12.0,
    "melon_tiles": 8.0,
    "strawberry_tiles": 8.0,
    "shed_used": 25.0,
    "fertilizer_market_bucket": 20.0,
    "wheat_market_bucket": 20.0,
    "melon_market_bucket": 20.0,
    "opponent_cash_bucket": 4.0,
    "opponent_paid_land": 1.0,
    "opponent_herd": 8.0,
    "opponent_crop_total": 16.0,
}


def _finite(value: Any, default: float = 0.0) -> float:
    try:
        result = float(value)
    except (TypeError, ValueError, OverflowError):
        return default
    return result if math.isfinite(result) else default


def _nonnegative(value: Any, default: float = 0.0) -> float:
    return max(0.0, _finite(value, default))


def _bucket(value: Any, width: float) -> float:
    return math.floor(_nonnegative(value) / width)


def _mapping(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def _crop_counts(farm: Mapping[str, Any]) -> Dict[str, int]:
    result: Dict[str, int] = {}
    tiles = farm.get("tiles")
    if not isinstance(tiles, list):
        return result
    for row in tiles:
        if not isinstance(row, list):
            continue
        for tile in row:
            if not isinstance(tile, Mapping):
                continue
            if tile.get("kind") == "PLANT":
                crop = str(tile.get("crop") or "")
                if crop:
                    result[crop] = result.get(crop, 0) + 1
    return result


def _herd_count(farm: Mapping[str, Any]) -> int:
    total = 0
    tiles = farm.get("tiles")
    if not isinstance(tiles, list):
        return total
    for row in tiles:
        if not isinstance(row, list):
            continue
        for tile in row:
            if isinstance(tile, Mapping) and tile.get("kind") in ("COOP", "PASTURE"):
                if tile.get("animal"):
                    total += 1
    return total


def _paid_land(farm: Mapping[str, Any]) -> int:
    unlocked = farm.get("unlocked_quadrants")
    if not isinstance(unlocked, list):
        return 0
    return max(0, min(3, len(unlocked) - 1))


def _shed_used(observation: Mapping[str, Any], player: int) -> float:
    farms = observation.get("farms")
    private = _mapping(observation.get("private"))
    # The private object belongs to the requesting player.  Do not infer an
    # opponent shed from it.
    if not isinstance(farms, list) or not 0 <= player < len(farms):
        return 0.0
    shed = _mapping(private.get("shed"))
    return sum(_nonnegative(v) for v in shed.values())


@dataclass(frozen=True)
class MacroState:
    """Fixed, serializable state used by the contextual student."""

    valid: bool
    features: Tuple[Tuple[str, float], ...]
    warnings: Tuple[str, ...] = ()

    def as_dict(self) -> Dict[str, float]:
        return dict(self.features)

    def to_json(self) -> Dict[str, Any]:
        return {
            "schema_version": SCHEMA_VERSION,
            "valid": self.valid,
            "features": dict(self.features),
            "warnings": list(self.warnings),
        }


def extract_macro_state(observation: Mapping[str, Any], player: Optional[int] = None) -> MacroState:
    """Extract only public and own-private fields from an engine observation."""
    warnings = []
    if not isinstance(observation, Mapping):
        return MacroState(False, tuple(), ("observation_not_mapping",))
    farms = observation.get("farms")
    if not isinstance(farms, list):
        return MacroState(False, tuple(), ("missing_farms",))
    try:
        seat = int(observation.get("player", 0) if player is None else player)
    except (TypeError, ValueError, OverflowError):
        return MacroState(False, tuple(), ("invalid_player",))
    if seat < 0 or seat >= len(farms) or not isinstance(farms[seat], Mapping):
        return MacroState(False, tuple(), ("invalid_farm",))
    own = _mapping(farms[seat])
    opponents = [farm for i, farm in enumerate(farms)
                 if i != seat and isinstance(farm, Mapping)]
    opponent = opponents[0] if opponents else {}
    market = _mapping(observation.get("market"))
    inventory = _mapping(market.get("inventory"))
    own_crops = _crop_counts(own)
    opp_crops = _crop_counts(opponent)
    day = _nonnegative(observation.get("day"))
    hour = _nonnegative(observation.get("hour"))
    if day > 30 or hour >= 24:
        warnings.append("time_out_of_range")
    raw_day = _finite(observation.get("day"), float("nan"))
    raw_hour = _finite(observation.get("hour"), float("nan"))
    if not math.isfinite(raw_day) or raw_day < 0 or raw_day > 30:
        warnings.append("invalid_day")
    if not math.isfinite(raw_hour) or raw_hour < 0 or raw_hour >= 24:
        warnings.append("invalid_hour")
    own_cash = _finite(own.get("money"), float("nan"))
    if not math.isfinite(own_cash) or own_cash < 0:
        warnings.append("invalid_money")
    features = {
        "day": min(30.0, max(0.0, raw_day)) if math.isfinite(raw_day) else 0.0,
        "hour": min(23.0, max(0.0, raw_hour)) if math.isfinite(raw_hour) else 0.0,
        "cash_bucket": _bucket(own_cash, 250.0),
        "paid_land": float(_paid_land(own)),
        "crew": float(1 + len(own.get("hands") or [])
                      if isinstance(own.get("hands") or [], list) else 1),
        "herd": float(_herd_count(own)),
        "crop_total": float(sum(own_crops.values())),
        "wheat_tiles": float(own_crops.get("WHEAT", 0)),
        "melon_tiles": float(own_crops.get("MELON", 0)),
        "strawberry_tiles": float(own_crops.get("STRAWBERRY", 0)),
        "shed_used": min(100.0, _shed_used(observation, seat)),
        "fertilizer_market_bucket": _bucket(inventory.get("FERTILIZER", 10000), 250.0),
        "wheat_market_bucket": _bucket(inventory.get("WHEAT", 10000), 250.0),
        "melon_market_bucket": _bucket(inventory.get("MELON", 10000), 250.0),
        "opponent_cash_bucket": _bucket(opponent.get("money"), 250.0),
        "opponent_paid_land": float(_paid_land(opponent)),
        "opponent_herd": float(_herd_count(opponent)),
        "opponent_crop_total": float(sum(opp_crops.values())),
    }
    if not all(math.isfinite(value) for value in features.values()):
        warnings.append("nonfinite_feature")
    return MacroState(
        not warnings,
        tuple((name, float(features[name])) for name in FEATURE_NAMES),
        tuple(warnings),
    )


def _canonical(payload: Mapping[str, Any]) -> bytes:
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("utf-8")


def model_fingerprint(model: Mapping[str, Any]) -> str:
    body = dict(model)
    body.pop("fingerprint", None)
    return hashlib.sha256(_canonical(body)).hexdigest()


def validate_model(model: Any) -> Tuple[bool, str]:
    if not isinstance(model, Mapping):
        return False, "model_not_mapping"
    if model.get("schema_version") != SCHEMA_VERSION:
        return False, "schema_version"
    if model.get("kind") != MODEL_KIND:
        return False, "kind"
    if tuple(model.get("feature_names") or ()) != FEATURE_NAMES:
        return False, "feature_names"
    options = model.get("options")
    if not isinstance(options, list) or not options or options[0] != PRODUCTION_CONTINUATION:
        return False, "options"
    if any(name not in OPTION_NAMES for name in options):
        return False, "unknown_option"
    if len(set(options)) != len(options):
        return False, "duplicate_option"
    centroids = model.get("centroids")
    if not isinstance(centroids, Mapping):
        return False, "centroids"
    for option in options:
        values = centroids.get(option)
        if not isinstance(values, Mapping):
            return False, "missing_centroid"
        for name in FEATURE_NAMES:
            value = values.get(name)
            if isinstance(value, bool) or not math.isfinite(_finite(value, float("nan"))):
                return False, "nonfinite_centroid"
    margin = model.get("min_score_margin", 0.0)
    if isinstance(margin, bool) or not math.isfinite(_finite(margin, float("nan"))) or float(margin) < 0:
        return False, "min_score_margin"
    fingerprint = model.get("fingerprint")
    if fingerprint is not None and fingerprint != model_fingerprint(model):
        return False, "fingerprint"
    return True, "ok"


def rank_options(state: MacroState, model: Any, feasible: Optional[Iterable[str]] = None) -> Dict[str, Any]:
    """Rank options and fail closed to production on any invalid input."""
    allowed = list(feasible) if feasible is not None else list(OPTION_NAMES)
    if PRODUCTION_CONTINUATION not in allowed:
        allowed.insert(0, PRODUCTION_CONTINUATION)
    valid, reason = validate_model(model)
    if not state.valid:
        return {"selected": PRODUCTION_CONTINUATION, "scores": {}, "used_fallback": True, "reason": "invalid_state"}
    if not valid:
        return {"selected": PRODUCTION_CONTINUATION, "scores": {}, "used_fallback": True, "reason": reason}
    values = state.as_dict()
    scores: Dict[str, float] = {}
    for option in allowed:
        if option not in model["options"]:
            continue
        centroid = model["centroids"][option]
        distance = 0.0
        for name in FEATURE_NAMES:
            scale = FEATURE_SCALES[name]
            delta = (values[name] - float(centroid[name])) / scale
            distance += delta * delta
        scores[option] = -distance
    if not scores:
        return {"selected": PRODUCTION_CONTINUATION, "scores": {}, "used_fallback": True, "reason": "no_scored_option"}
    ranked = sorted(scores.items(), key=lambda item: (-item[1], item[0]))
    selected, best = ranked[0]
    production_score = scores.get(PRODUCTION_CONTINUATION, float("-inf"))
    margin = best - max((score for option, score in scores.items() if option != selected), default=float("-inf"))
    if selected != PRODUCTION_CONTINUATION and margin < float(model.get("min_score_margin", 0.0)):
        selected = PRODUCTION_CONTINUATION
        reason = "low_confidence"
        used_fallback = True
    else:
        reason = "ranked"
        used_fallback = False
    return {
        "selected": selected,
        "scores": scores,
        "production_score": production_score,
        "score_margin": margin,
        "used_fallback": used_fallback,
        "reason": reason,
    }


def fit_centroid_model(rows: Sequence[Mapping[str, Any]], *, options: Sequence[str] = OPTION_NAMES) -> Dict[str, Any]:
    """Fit a deterministic centroid ranker from train-only teacher rows.

    Each row must contain ``features``, a teacher ``label``, and an explicit
    ``split="train"`` marker.  Rows missing the marker or marked with any
    other split are rejected to prevent accidental validation/holdout leakage.
    """
    selected = tuple(options)
    if not selected or selected[0] != PRODUCTION_CONTINUATION:
        raise ValueError("production continuation must be option index 0")
    if any(option not in OPTION_NAMES for option in selected):
        raise ValueError("unknown option")
    if len(set(selected)) != len(selected):
        raise ValueError("duplicate option")
    sums = {option: {name: 0.0 for name in FEATURE_NAMES} for option in selected}
    counts = {option: 0 for option in selected}
    for row in rows:
        if not isinstance(row, Mapping) or row.get("split") != "train":
            raise ValueError("fit requires train-only rows")
        label = row.get("label")
        if label not in selected:
            raise ValueError("unknown teacher label")
        features = row.get("features")
        if not isinstance(features, Mapping):
            raise ValueError("row features must be an object")
        values = {}
        for name in FEATURE_NAMES:
            value = features.get(name)
            if isinstance(value, bool) or not math.isfinite(_finite(value, float("nan"))):
                raise ValueError("invalid feature")
            values[name] = float(value)
        counts[label] += 1
        for name in FEATURE_NAMES:
            sums[label][name] += values[name]
    centroids = {
        option: {
            name: (sums[option][name] / counts[option] if counts[option] else 0.0)
            for name in FEATURE_NAMES
        }
        for option in selected
    }
    model: Dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "kind": MODEL_KIND,
        "feature_names": list(FEATURE_NAMES),
        "options": list(selected),
        "centroids": centroids,
        "counts": counts,
        "min_score_margin": 0.0,
        "fallback": PRODUCTION_CONTINUATION,
        "training": {
            "rows": len(rows),
            "label_provenance": "engine_counterfactual_teacher",
            "behavior_clone": False,
        },
    }
    model["fingerprint"] = model_fingerprint(model)
    return model


def load_model(path: str) -> Dict[str, Any]:
    """Load and validate a student artifact from an explicit local path."""
    with open(path, encoding="utf-8") as handle:
        model = json.load(handle)
    valid, reason = validate_model(model)
    if not valid:
        raise ValueError("invalid contextual option model: %s" % reason)
    return dict(model)


def write_model(model: Mapping[str, Any], path: str) -> None:
    valid, reason = validate_model(model)
    if not valid:
        raise ValueError("invalid contextual option model: %s" % reason)
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(model, handle, indent=2, sort_keys=True)
        handle.write("\n")


def main() -> int:
    """Compile a train-only JSONL/JSON row file into a student artifact."""
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, help="JSON array or object with rows")
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    with open(args.input, encoding="utf-8") as handle:
        payload = json.load(handle)
    rows = payload.get("rows") if isinstance(payload, Mapping) else payload
    if not isinstance(rows, list):
        raise SystemExit("input must be a JSON array or an object containing rows")
    model = fit_centroid_model(rows)
    write_model(model, args.output)
    print(json.dumps({"rows": len(rows), "fingerprint": model["fingerprint"]}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
