#!/usr/bin/env python3
"""Package isolated Herd-Safe 2700. Offline. Does not replace root main.py."""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.isolated_file_agent import fingerprint_vs_pass  # noqa: E402
from tools.package import (  # noqa: E402
    build_file_agent,
    canonical_content_sha256_v1,
    canonical_content_sha256_v2,
    canonical_content_sha256_v3,
    inspect,
    smoke,
)

EXTRACT = (
    ROOT / ".research" / "open_source" / "extracted_agents" / "oss-herd-safe-lb-2700"
)
STAGING = ROOT / "dist" / "staging-herd-safe-2700"
ARCHIVE = ROOT / "dist" / "sub-herd-safe-2700-isolated.tar.gz"
EXPECTED_DIGEST = "294837d1b4b8cc68d1883c503360d53774c938616f58cffa2048ef384161ec76"
TWO_COINS_DIGEST = "1c5e277a2f169fdae02cb33d64b9b85dee8a72c2a7ad627635392bc04d8f3e7c"
DIGEST_0909 = "f86af8b59b64e1a3d70b6e4d5f0ab1967eafaed4fdff027ecbc06d283c4da6d9"
FILES = ("main.py", "policy.py", "router.py", "settings.json", "actions.json")


def main():
    for name in FILES:
        src = EXTRACT / name
        if not src.is_file():
            raise SystemExit("missing %s" % src)
    settings = json.loads((EXTRACT / "settings.json").read_text(encoding="utf-8"))
    if settings.get("sale_horizon") != 3:
        raise SystemExit("expected sale_horizon 3, got %r" % settings)
    STAGING.mkdir(parents=True, exist_ok=True)
    for name in FILES:
        shutil.copy2(EXTRACT / name, STAGING / name)
    print("fingerprint", flush=True)
    probe = fingerprint_vs_pass(
        str(STAGING / "main.py"), seed=0, startup_timeout=90.0, action_timeout=180.0,
    )
    digest = probe.get("digest")
    if probe.get("status") != "DONE" or not digest:
        raise SystemExit("fingerprint failed %s" % probe)
    if digest == TWO_COINS_DIGEST or digest == DIGEST_0909:
        raise SystemExit("digest matches a prior lineage")
    if digest != EXPECTED_DIGEST:
        raise SystemExit("digest mismatch %s" % digest)
    ARCHIVE.parent.mkdir(parents=True, exist_ok=True)
    sidecars = [str(STAGING / name) for name in FILES if name != "main.py"]
    build_file_agent(str(ARCHIVE), str(STAGING / "main.py"), sidecars)
    info = inspect(str(ARCHIVE))
    from kaggle_environments import make
    env = make("kaggriculture", configuration={"seed": 0})
    obs = json.loads(json.dumps(env.state[0].observation))
    cfg = json.loads(json.dumps(env.configuration))
    res = smoke(str(ARCHIVE), obs, cfg)
    ok = (
        res.get("ok") and res.get("selected") == "agent"
        and res.get("argcount") == 2 and not res.get("empty")
        and not res.get("outside")
    )
    document = {
        "digest": digest,
        "reward": probe.get("reward"),
        "archive": str(ARCHIVE),
        "names": info["names"],
        "size": info["size"],
        "canonical_v1": canonical_content_sha256_v1(str(ARCHIVE)),
        "canonical_v2": canonical_content_sha256_v2(str(ARCHIVE)),
        "canonical_v3": canonical_content_sha256_v3(str(ARCHIVE)),
        "smoke": res,
        "smoke_ok": ok,
        "root_main_py_changed": False,
    }
    print(json.dumps(document, indent=2, ensure_ascii=False))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
