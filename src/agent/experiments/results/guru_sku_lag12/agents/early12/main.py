"""Frozen SKU-lag wrapper around the Guru extract. Lag is hardcoded."""
from __future__ import annotations

from pathlib import Path

LAG = -12
FOLDER = Path(__file__).resolve().parent

from sku_lag12_overlay import OverlaySession, wrap_inner  # noqa: E402

_INNER_PATH = FOLDER / "inner_guru.py"
_INNER_NS = {"__file__": str(_INNER_PATH), "__name__": "inner_guru"}
exec(compile(_INNER_PATH.read_text(encoding="utf-8"), str(_INNER_PATH), "exec"), _INNER_NS)
_INNER = _INNER_NS["agent"]
_INNER_RESET = _INNER_NS.get("reset_sessions")
_SESSION = OverlaySession(
    lag=LAG,
    tapes=_INNER_NS.get("_INLINE_TAPES"),
    shop_plans=_INNER_NS.get("SHOP_PLANS") or {},
)


def reset_sessions():
    _SESSION.reset()
    hook = _INNER_RESET
    if callable(hook):
        hook()


def agent(observation, configuration=None):
    return wrap_inner(_INNER, _SESSION, observation, configuration)


kaggle_agent = agent
