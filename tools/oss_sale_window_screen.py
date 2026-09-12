#!/usr/bin/env python3
"""Screen sale-window notebooks for Two Coins skins. Offline after pull. No games."""
from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.isolated_file_agent import fingerprint_vs_pass  # noqa: E402
from tools.kaggle_cli import run_kaggle  # noqa: E402
from tools.opponent_shelf import (  # noqa: E402
    B64_RE,
    _maybe_decompress,
    _try_b64,
    extract_notebook,
    sha256_file,
)
from tools.oss_lineage import (  # noqa: E402
    canonical_tape_hashes,
    has_python_agent,
    load_actions_object,
    tape_overlap_with_family13,
)

PULL_ROOT = ROOT / ".research" / "open_source" / "pulls_20260912T0323Z"
EXTRACT_ROOT = ROOT / ".research" / "open_source" / "extracted_agents"
TWO_COINS = EXTRACT_ROOT / "oss-two-coins-lb-2650"
OUT_PATH = (
    ROOT / "src" / "agent" / "experiments" / "results"
    / "oss_lineage_arena" / "sale_window_skins.json"
)
ENGINE_PIN = "kaggle-environments==1.32.7"
TWO_COINS_MAIN = "e61ca270c3b45b8ffdda76d1c9365537095d46e89c799edca7dab30dd7d7d977"
TWO_COINS_ACTIONS = "17d503f2fd20d59f9c0f14024d1e74a8add8bb9b5561d4d908b45deecb5495ef"
TWO_COINS_DIGEST = "1c5e277a2f169fdae02cb33d64b9b85dee8a72c2a7ad627635392bc04d8f3e7c"
TWO_COINS_NB_2650 = "fa8ea18646dfb82668dce461db51b9f37cca50d4c267b29eb8ba7f5c10874fcb"
DIGEST_0909 = "f86af8b59b64e1a3d70b6e4d5f0ab1967eafaed4fdff027ecbc06d283c4da6d9"

SPECS = (
    {
        "slug": "dmitriigluzdov/kaggriculture-herd-safe-sale-window-lb-2700",
        "agent_id": "oss-herd-safe-lb-2700",
    },
    {
        "slug": "leoprovorov/two-coins-at-high-noon-small-improvement",
        "agent_id": "oss-two-coins-high-noon",
    },
    {
        "slug": "hgh1024/kaggriculture-herd-safe-v2-sale-horizon-2",
        "agent_id": "oss-herd-safe-v2",
    },
    {
        "slug": "sunil123kumar/kaggriculture-sale-window",
        "agent_id": "oss-sunil-sale-window",
    },
)


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def slug_dir(slug):
    return PULL_ROOT / slug.replace("/", "__")


def find_notebook(folder):
    notebooks = sorted(folder.glob("*.ipynb"))
    if not notebooks:
        return None
    return notebooks[0]


def maybe_write_largest_b64_actions(nb_path, dest, written):
    sidecar = dest / "actions.json"
    if sidecar.is_file():
        return
    notebook = json.loads(Path(nb_path).read_text(encoding="utf-8-sig"))
    blobs = []
    for cell in notebook.get("cells", []):
        text = cell.get("source") or ""
        if isinstance(text, list):
            text = "".join(text)
        blobs.extend(B64_RE.findall(text))
    if not blobs:
        return
    unpacked = _maybe_decompress(_try_b64(max(blobs, key=len)))
    try:
        json.loads(unpacked)
    except (ValueError, UnicodeDecodeError, json.JSONDecodeError):
        return
    sidecar.write_bytes(unpacked)
    written["actions.json"] = "largest_b64"


def pull_one(slug):
    dest = slug_dir(slug)
    dest.mkdir(parents=True, exist_ok=True)
    existing = find_notebook(dest)
    if existing is not None:
        return {
            "slug": slug,
            "status": "already_present",
            "path": str(existing),
        }
    result = run_kaggle(
        "kernels", "pull", slug, "-p", str(dest), "-m",
        timeout=180, check=False,
    )
    notebook = find_notebook(dest)
    return {
        "slug": slug,
        "status": "ok" if result.returncode == 0 and notebook is not None else "error",
        "returncode": result.returncode,
        "stdout": (result.stdout or "")[-1000:],
        "stderr": (result.stderr or "")[-2000:],
        "path": None if notebook is None else str(notebook),
    }


def file_sha(path):
    return None if not path.is_file() else sha256_file(path)


def screen_one(spec):
    slug = spec["slug"]
    agent_id = spec["agent_id"]
    nb = find_notebook(slug_dir(slug))
    if nb is None:
        return {
            "slug": slug,
            "agent_id": agent_id,
            "verdict": "MISSING_NOTEBOOK",
        }
    dest = EXTRACT_ROOT / agent_id
    written = extract_notebook(nb, dest)
    maybe_write_largest_b64_actions(nb, dest, written)
    files = sorted(path.name for path in dest.iterdir() if path.is_file())
    main = dest / "main.py"
    sidecar = dest / "actions.json"
    settings = dest / "settings.json"
    router = dest / "router.py"
    policy = dest / "policy.py"
    two_router = TWO_COINS / "router.py"
    two_policy = TWO_COINS / "policy.py"
    two_settings = TWO_COINS / "settings.json"
    row = {
        "slug": slug,
        "agent_id": agent_id,
        "notebook_path": str(nb.relative_to(ROOT)).replace("\\", "/"),
        "notebook_sha256": sha256_file(nb),
        "extract_written": written,
        "files": files,
        "main_sha256": file_sha(main),
        "actions_file_sha256": file_sha(sidecar),
        "settings_sha256": file_sha(settings),
        "router_sha256": file_sha(router),
        "policy_sha256": file_sha(policy),
        "settings": (
            json.loads(settings.read_text(encoding="utf-8"))
            if settings.is_file() else None
        ),
        "same_nb_as_two_coins_2650": sha256_file(nb) == TWO_COINS_NB_2650,
        "same_main_as_two_coins": file_sha(main) == TWO_COINS_MAIN,
        "same_actions_file_as_two_coins": file_sha(sidecar) == TWO_COINS_ACTIONS,
        "same_router_as_two_coins": (
            two_router.is_file() and router.is_file()
            and sha256_file(router) == sha256_file(two_router)
        ),
        "same_policy_as_two_coins": (
            two_policy.is_file() and policy.is_file()
            and sha256_file(policy) == sha256_file(two_policy)
        ),
        "same_settings_as_two_coins": (
            two_settings.is_file() and settings.is_file()
            and sha256_file(settings) == sha256_file(two_settings)
        ),
        "has_python_agent": has_python_agent(main) if main.is_file() else False,
    }
    overlap = tape_overlap_with_family13(main) if main.is_file() else []
    row["tape_overlap_family13"] = overlap
    actions = load_actions_object(main) if main.is_file() else None
    hashes = canonical_tape_hashes(actions) if actions is not None else []
    row["n_tapes"] = len(hashes)
    two_actions = load_actions_object(TWO_COINS / "main.py")
    two_hashes = set(canonical_tape_hashes(two_actions))
    row["tape_set_equal_two_coins"] = bool(hashes) and set(hashes) == two_hashes
    byte_skin = all((
        row["same_main_as_two_coins"],
        row["same_actions_file_as_two_coins"],
        row["same_router_as_two_coins"],
        row["same_policy_as_two_coins"],
        row["same_settings_as_two_coins"],
    ))
    print("fingerprint", slug, flush=True)
    if not main.is_file() or not row["has_python_agent"]:
        row["probe_status"] = "not_loadable"
        row["digest"] = None
        row["reward"] = None
        row["error"] = "missing_agent"
    else:
        probe = fingerprint_vs_pass(
            str(main), seed=0, startup_timeout=90.0, action_timeout=180.0,
        )
        row["probe_status"] = probe.get("status")
        row["digest"] = probe.get("digest")
        row["reward"] = probe.get("reward")
        row["error"] = probe.get("error")
    row["same_digest_as_two_coins"] = row.get("digest") == TWO_COINS_DIGEST
    row["same_digest_as_0909"] = row.get("digest") == DIGEST_0909
    if row["same_digest_as_two_coins"] or byte_skin:
        row["verdict"] = "DISCARD_SKIN"
    elif row["same_digest_as_0909"]:
        row["verdict"] = "DISCARD_0909_SKIN"
    elif row.get("probe_status") != "DONE":
        row["verdict"] = "NOT_LOADABLE"
    else:
        row["verdict"] = "KEEP_ANALYZE"
    return row


def main():
    pulls = []
    for spec in SPECS:
        print("pull", spec["slug"], flush=True)
        pulls.append(pull_one(spec["slug"]))
        print(json.dumps(pulls[-1], ensure_ascii=False), flush=True)
    rows = []
    for spec in SPECS:
        row = screen_one(spec)
        rows.append(row)
        print(json.dumps({
            "slug": row["slug"],
            "verdict": row.get("verdict"),
            "digest": (row.get("digest") or "")[:16],
            "reward": row.get("reward"),
            "n_tapes": row.get("n_tapes"),
            "overlap13": len(row.get("tape_overlap_family13") or []),
            "same_digest": row.get("same_digest_as_two_coins"),
            "same_actions": row.get("same_actions_file_as_two_coins"),
            "same_router": row.get("same_router_as_two_coins"),
            "same_policy": row.get("same_policy_as_two_coins"),
            "same_settings": row.get("same_settings_as_two_coins"),
            "settings": row.get("settings"),
            "files": row.get("files"),
        }, ensure_ascii=False), flush=True)
    herd = next(
        row for row in rows
        if row["slug"] == "dmitriigluzdov/kaggriculture-herd-safe-sale-window-lb-2700"
    )
    for row in rows:
        if row["slug"] == herd["slug"]:
            continue
        if row.get("digest") and row.get("digest") == herd.get("digest"):
            row["verdict"] = "DISCARD_SKIN"
            row["same_digest_as"] = herd["slug"]
        if row["slug"].startswith("leoprovorov/") and row.get("same_digest_as_two_coins"):
            row["dormant_vs_pass_overlay"] = True
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    document = {
        "kind": "oss_sale_window_skin_screen",
        "captured_at": utc_now(),
        "source": (
            "kaggle kernels pull -p .research/open_source/pulls_20260912T0323Z -m; "
            "extract_notebook + fingerprint_vs_pass seed 0 vs PASS"
        ),
        "engine_pin": ENGINE_PIN,
        "control_digest_two_coins": TWO_COINS_DIGEST,
        "control_digest_0909": DIGEST_0909,
        "pulls": pulls,
        "rows": rows,
        "note": (
            "DISCARD_SKIN means same seed-0-vs-PASS digest as Two Coins, or byte-identical "
            "hot-path files. Do not analyze skins. Do not start wrap games."
        ),
    }
    OUT_PATH.write_text(
        json.dumps(document, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print("wrote", OUT_PATH, flush=True)
    return 0 if all(item.get("status") != "error" for item in pulls) else 1


if __name__ == "__main__":
    raise SystemExit(main())
