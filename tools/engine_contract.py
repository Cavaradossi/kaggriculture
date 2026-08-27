"""Pinned Kaggriculture engine identity for offline evidence and tests."""

from __future__ import annotations

import hashlib
import importlib.metadata
import inspect


PACKAGE_VERSION = "1.32.7"
WHEEL_SHA256 = "2a1bb862ad2d6463080f80f6a766f46d94b53fd57168cfeddb9857fc3dbc4c8f"
SOURCE_SHA256 = "bc8a54879ef02c7ea64b8b333d6a976f0ea65c4949149d01f463f23bccee653e"

HISTORICAL_PACKAGE_VERSION = "1.32.6"
HISTORICAL_SOURCE_SHA256 = "fb9215c5e21a25243e2d13e75b3d70a79cf7d78fff150a90f1bb5eacf9ba2bcf"


def verify_installed_engine() -> dict[str, str]:
    """Return the installed engine identity or raise on a mismatched runtime."""
    from kaggle_environments.envs.kaggriculture import kaggriculture

    version = importlib.metadata.version("kaggle-environments")
    source_path = inspect.getfile(kaggriculture)
    with open(source_path, "rb") as handle:
        source_hash = hashlib.sha256(handle.read()).hexdigest()
    if version != PACKAGE_VERSION or source_hash != SOURCE_SHA256:
        raise RuntimeError(
            f"engine mismatch: expected {PACKAGE_VERSION}/{SOURCE_SHA256}, "
            f"got {version}/{source_hash}"
        )
    return {"package_version": version, "source_sha256": source_hash}
