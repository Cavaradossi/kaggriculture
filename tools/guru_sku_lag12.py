#!/usr/bin/env python3
"""Guru SKU lag12 overlay. Offline only. Does not write root main.py.

Generated IsolatedFileAgent folders live under gitignored results/.../agents/.
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.isolated_file_agent import fingerprint_vs_pass  # noqa: E402
from tools.king_shelf_arena import append_jsonl, load_jsonl, utc_now, write_json  # noqa: E402
from tools.opponent_shelf import sha256_file  # noqa: E402
from tools.sku_lag12_overlay import (  # noqa: E402
    LAG_STEPS,
    first_two_shops,
    target_sku_for_shops,
)
from tools.winrate_gate import IsolatedFileAgent, run_game, seed_cluster_summary  # noqa: E402

PREREG_PATH = (
    ROOT / "src" / "agent" / "experiments" / "prereg" / "guru_sku_lag12.json"
)
SEED_REGISTRY = ROOT / "src" / "agent" / "experiments" / "prereg" / "seed_registry.json"
DEFAULT_OUT = ROOT / "src" / "agent" / "experiments" / "results" / "guru_sku_lag12"
GURU_DIR = (
    ROOT / ".research" / "open_source" / "extracted_agents"
    / "oss-guru-economic-policy"
)
GURU_MAIN = GURU_DIR / "main.py"
GURU_ACTIONS = GURU_DIR / "actions.json"
OVERLAY_SRC = ROOT / "tools" / "sku_lag12_overlay.py"
CONTROL_MAIN = ROOT / "main.py"
TSCHINKEL_MAIN = ROOT / "tests" / "fixtures" / "submissions" / "tschinkel" / "main.py"
EXPECTED_MAIN = "02b1fee4b0e48027d4d3baeeb99518346f4fc5a14724cdb202d09a3425b15a79"
EXPECTED_ACTIONS = "17d503f2fd20d59f9c0f14024d1e74a8add8bb9b5561d4d908b45deecb5495ef"
CONTROL_DIGEST = "f86af8b59b64e1a3d70b6e4d5f0ab1967eafaed4fdff027ecbc06d283c4da6d9"
GURU_DIGEST = "e5528af1aaa601fb94decf7b66ec0f5b286c49bb1a98e01a442627fa07d03043"
SEATS = (True, False)
CONFIGS = (
    ("tape", 0),
    ("early12", -LAG_STEPS),
    ("late12", LAG_STEPS),
)
OPP_TAPE = "guru-tape"
OPP_0909 = "production-0909"
OPP_TSCHINKEL = "tschinkel-router"

WRAPPER_MAIN = '''"""Frozen SKU-lag wrapper around the Guru extract. Lag is hardcoded."""
from __future__ import annotations

from pathlib import Path

LAG = __LAG__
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
'''

YARN_TABLE_MAIN = '''"""Yarn-flag SKU-lag table. Both lags are hardcoded."""
from __future__ import annotations

from pathlib import Path

NO_YARN_LAG = __NO_YARN_LAG__
YARN_LAG = __YARN_LAG__
FOLDER = Path(__file__).resolve().parent

from sku_lag12_overlay import OverlaySession, wrap_inner  # noqa: E402

_INNER_PATH = FOLDER / "inner_guru.py"
_INNER_NS = {"__file__": str(_INNER_PATH), "__name__": "inner_guru"}
exec(compile(_INNER_PATH.read_text(encoding="utf-8"), str(_INNER_PATH), "exec"), _INNER_NS)
_INNER = _INNER_NS["agent"]
_INNER_RESET = _INNER_NS.get("reset_sessions")
_SESSION = OverlaySession(
    lag=0,
    tapes=_INNER_NS.get("_INLINE_TAPES"),
    shop_plans=_INNER_NS.get("SHOP_PLANS") or {},
)
_LOOKUP = {False: NO_YARN_LAG, True: YARN_LAG}


def reset_sessions():
    _SESSION.reset()
    _SESSION.lag = 0
    hook = _INNER_RESET
    if callable(hook):
        hook()


def agent(observation, configuration=None):
    try:
        step = int((observation or {}).get("step", -1))
    except (TypeError, ValueError):
        step = -1
    if step == 144:
        shops = list(((observation or {}).get("town") or {}).get("unlocked_shops") or [])
        yarn = "YARN_STORE" in shops[:2]
        _SESSION.lag = int(_LOOKUP.get(yarn, 0))
    return wrap_inner(_INNER, _SESSION, observation, configuration)


kaggle_agent = agent
'''


def load_prereg(path=None):
    return json.loads(Path(path or PREREG_PATH).read_text(encoding="utf-8"))


def seed_range(lo, hi):
    return list(range(int(lo), int(hi) + 1))


def g1_seeds(prereg=None):
    spec = (prereg or load_prereg())["splits"]["clone_screen"]
    return seed_range(spec["lo"], spec["hi"])


def g2_seeds(prereg=None):
    spec = (prereg or load_prereg())["splits"]["examiner"]
    return seed_range(spec["lo"], spec["hi"])


def agents_root(out_dir):
    return Path(out_dir) / "agents"


def config_dir(out_dir, config_id):
    return agents_root(out_dir) / config_id


def row_key(stage, config_id, opponent_id, seed, candidate_first):
    return "%s|%s|%s|%s|%s" % (
        stage, config_id, opponent_id, int(seed), int(bool(candidate_first)),
    )


def index_rows(rows):
    return {
        row_key(row["stage"], row["config_id"], row["opponent_id"],
                row["seed"], row["candidate_first"]): row
        for row in rows
    }


def check_source():
    if not GURU_MAIN.is_file() or not GURU_ACTIONS.is_file():
        return {
            "status": "missing_extract",
            "path": str(GURU_MAIN),
            "actions": str(GURU_ACTIONS),
        }
    main_hash = sha256_file(GURU_MAIN)
    actions_hash = sha256_file(GURU_ACTIONS)
    if main_hash != EXPECTED_MAIN or actions_hash != EXPECTED_ACTIONS:
        return {
            "status": "hash_mismatch",
            "main_sha256": main_hash,
            "actions_sha256": actions_hash,
            "expected_main": EXPECTED_MAIN,
            "expected_actions": EXPECTED_ACTIONS,
        }
    return {
        "status": "ok",
        "path": str(GURU_MAIN.relative_to(ROOT).as_posix()),
        "main_sha256": main_hash,
        "actions_sha256": actions_hash,
        "checked_at": utc_now(),
    }


def build_agents(out_dir):
    source = check_source()
    if source["status"] != "ok":
        return {"status": source["status"], "source": source, "agents": []}
    root = agents_root(out_dir)
    root.mkdir(parents=True, exist_ok=True)
    reports = []
    for config_id, lag in CONFIGS:
        dest = root / config_id
        dest.mkdir(parents=True, exist_ok=True)
        shutil.copy2(GURU_MAIN, dest / "inner_guru.py")
        shutil.copy2(GURU_ACTIONS, dest / "actions.json")
        shutil.copy2(OVERLAY_SRC, dest / "sku_lag12_overlay.py")
        (dest / "main.py").write_text(
            WRAPPER_MAIN.replace("__LAG__", str(int(lag))),
            encoding="utf-8",
            newline="\n",
        )
        reports.append({
            "config_id": config_id,
            "lag": int(lag),
            "path": str((dest / "main.py").relative_to(ROOT).as_posix()),
            "inner_sha256": sha256_file(dest / "inner_guru.py"),
            "wrapper_sha256": sha256_file(dest / "main.py"),
        })
    return {"status": "ok", "source": source, "agents": reports}


class ShopCapture:
    def __init__(self, inner):
        self.inner = inner
        self.pair = None
        self.yarn = None
        self.sku = None

    def __call__(self, observation, configuration):
        try:
            step = int((observation or {}).get("step", -1))
        except (TypeError, ValueError):
            step = -1
        if step == 144:
            shops = ((observation or {}).get("town") or {}).get("unlocked_shops")
            self.pair = first_two_shops(shops)
            self.yarn = bool(self.pair and "YARN_STORE" in self.pair)
            self.sku = target_sku_for_shops(shops)
        return self.inner(observation, configuration)


def summarize_rows(rows, config_id, opponent_id):
    subset = [
        row for row in rows
        if row.get("config_id") == config_id
        and row.get("opponent_id") == opponent_id
        and row.get("status") == "DONE"
    ]
    games = [
        (row["seed"], float(row["our_reward"]), float(row["opp_reward"]),
         row["status"])
        for row in subset
    ]
    cluster = seed_cluster_summary(games) if games else {
        "n": 0, "wins": 0, "draws": 0, "losses": 0,
        "paired_score": 0.0, "ci_low": 0.0, "ci_high": 0.0, "rows": [],
    }
    crashes = sum(1 for row in rows
                  if row.get("config_id") == config_id
                  and row.get("opponent_id") == opponent_id
                  and row.get("status") != "DONE")
    report = dict(cluster)
    report["config_id"] = config_id
    report["opponent_id"] = opponent_id
    report["games"] = len(subset)
    report["crashes"] = crashes
    return report


def yarn_split_scores(rows, config_id):
    buckets = {True: [], False: []}
    for row in rows:
        if row.get("config_id") != config_id or row.get("status") != "DONE":
            continue
        yarn = bool(row.get("yarn_in_first_two"))
        buckets[yarn].append(
            (row["seed"], float(row["our_reward"]), float(row["opp_reward"]),
             row["status"])
        )
    out = {}
    for yarn, games in buckets.items():
        label = "yarn" if yarn else "no_yarn"
        if games:
            out[label] = seed_cluster_summary(games)
        else:
            out[label] = {
                "n": 0, "wins": 0, "draws": 0, "losses": 0,
                "paired_score": 0.0, "rows": [],
            }
        out[label]["yarn_in_first_two"] = yarn
    return out


def freeze_lookup(early_rows, late_rows, early_summary, late_summary):
    early_score = float(early_summary.get("paired_score") or 0.0)
    late_score = float(late_summary.get("paired_score") or 0.0)
    best = max(early_score, late_score)
    if best <= 0.5:
        return {
            "status": "DECIDED_REJECT",
            "reason": "neither_constant_beat_tape",
            "kind": None,
            "lookup": {"no_yarn": 0, "yarn": 0},
            "early_score": early_score,
            "late_score": late_score,
        }
    early_yarn = yarn_split_scores(early_rows, "early12")
    late_yarn = yarn_split_scores(late_rows, "late12")
    lookup = {}
    mixed = []
    for label in ("no_yarn", "yarn"):
        e = float(early_yarn[label].get("paired_score") or 0.0)
        l = float(late_yarn[label].get("paired_score") or 0.0)
        n = max(int(early_yarn[label].get("n") or 0),
                int(late_yarn[label].get("n") or 0))
        if n == 0:
            lookup[label] = -LAG_STEPS if early_score >= late_score else LAG_STEPS
            continue
        if e > 0.5 and e > l:
            lookup[label] = -LAG_STEPS
        elif l > 0.5 and l > e:
            lookup[label] = LAG_STEPS
        elif e == l and e > 0.5:
            mixed.append(label)
            lookup[label] = -LAG_STEPS if early_score >= late_score else LAG_STEPS
        elif max(e, l) <= 0.5:
            lookup[label] = 0
        else:
            mixed.append(label)
            lookup[label] = -LAG_STEPS if e >= l else LAG_STEPS
    unique_lags = set(lookup.values())
    if 0 in unique_lags and len([v for v in lookup.values() if v != 0]) == 0:
        return {
            "status": "DECIDED_REJECT",
            "reason": "yarn_classes_failed",
            "kind": None,
            "lookup": lookup,
            "early_score": early_score,
            "late_score": late_score,
        }
    if unique_lags == {lookup["no_yarn"]} and lookup["no_yarn"] == lookup["yarn"]:
        lag = lookup["no_yarn"]
        config_id = "early12" if lag < 0 else "late12" if lag > 0 else "tape"
        return {
            "status": "FROZEN_CONSTANT",
            "reason": "one_constant_dominates",
            "kind": "constant",
            "config_id": config_id,
            "lag": lag,
            "lookup": lookup,
            "early_score": early_score,
            "late_score": late_score,
            "yarn_split": {"early": early_yarn, "late": late_yarn},
        }
    return {
        "status": "FROZEN_YARN_TABLE",
        "reason": "yarn_split" if not mixed else "same_class_mixed_collapsed_to_class_constant",
        "kind": "yarn_table",
        "config_id": "yarn_table",
        "lookup": lookup,
        "early_score": early_score,
        "late_score": late_score,
        "dp_required": bool(mixed),
        "yarn_split": {"early": early_yarn, "late": late_yarn},
    }


def identity_one(path, label):
    result = fingerprint_vs_pass(str(path))
    return {
        "label": label,
        "path": str(path),
        "status": result.get("status"),
        "digest": result.get("digest"),
        "reward": result.get("reward"),
        "steps": result.get("steps"),
        "error": result.get("error"),
        "sha256": sha256_file(path),
    }


def run_identity(out_dir):
    built = build_agents(out_dir)
    if built["status"] != "ok":
        write_json(Path(out_dir) / "identity.json", built)
        return built
    rows = [
        identity_one(CONTROL_MAIN, "production-0909"),
        identity_one(config_dir(out_dir, "tape") / "main.py", "tape"),
        identity_one(config_dir(out_dir, "early12") / "main.py", "early12"),
        identity_one(config_dir(out_dir, "late12") / "main.py", "late12"),
    ]
    by_label = {row["label"]: row for row in rows}
    tape_digest = by_label["tape"].get("digest")
    report = {
        "status": "ok",
        "checked_at": utc_now(),
        "source": built["source"],
        "agents": built["agents"],
        "rows": rows,
        "tape_equals_guru_digest": tape_digest == GURU_DIGEST,
        "early_differs_from_0909": by_label["early12"].get("digest") != CONTROL_DIGEST,
        "late_differs_from_0909": by_label["late12"].get("digest") != CONTROL_DIGEST,
        "early_differs_from_tape": by_label["early12"].get("digest") != tape_digest,
        "late_differs_from_tape": by_label["late12"].get("digest") != tape_digest,
    }
    write_json(Path(out_dir) / "identity.json", report)
    return report


def run_matchup(out_dir, stage, config_id, opponent_id, opponent_path,
                seeds, jsonl_path):
    cand_path = config_dir(out_dir, config_id) / "main.py"
    existing = index_rows(load_jsonl(jsonl_path))
    jobs = []
    for seed in seeds:
        for first in SEATS:
            key = row_key(stage, config_id, opponent_id, seed, first)
            if key in existing and existing[key].get("status") == "DONE":
                continue
            jobs.append((seed, first))
    if not jobs:
        return load_jsonl(jsonl_path)
    with IsolatedFileAgent(str(cand_path)) as candidate, \
            IsolatedFileAgent(str(opponent_path)) as opponent:
        for seed, first in jobs:
            reset_failure = None
            for actor in (candidate, opponent):
                try:
                    actor.reset()
                except BaseException as exc:
                    reset_failure = repr(exc)
                    break
            capture = ShopCapture(candidate)
            if reset_failure:
                our_r, opp_r, status = 0.0, 0.0, "CRASH"
                error = reset_failure
            else:
                our_r, opp_r, status = run_game(opponent, seed, first, capture)
                error = None
            row = {
                "stage": stage,
                "config_id": config_id,
                "opponent_id": opponent_id,
                "seed": int(seed),
                "candidate_first": bool(first),
                "our_reward": float(our_r),
                "opp_reward": float(opp_r),
                "status": "DONE" if status != "CRASH" else "CRASH",
                "error": error,
                "first_two_shops": list(capture.pair) if capture.pair else None,
                "yarn_in_first_two": capture.yarn,
                "target_sku": capture.sku,
                "captured_at": utc_now(),
            }
            append_jsonl(jsonl_path, row)
    return load_jsonl(jsonl_path)


def run_g1(out_dir, prereg=None):
    prereg = prereg or load_prereg()
    built = build_agents(out_dir)
    if built["status"] != "ok":
        write_json(Path(out_dir) / "g1.json", built)
        return built
    jsonl_path = Path(out_dir) / "g1_games.jsonl"
    tape_path = config_dir(out_dir, "tape") / "main.py"
    seeds = g1_seeds(prereg)
    for config_id in ("early12", "late12"):
        run_matchup(out_dir, "g1", config_id, OPP_TAPE, tape_path,
                    seeds, jsonl_path)
    rows = [row for row in load_jsonl(jsonl_path) if row.get("stage") == "g1"]
    early_rows = [row for row in rows if row.get("config_id") == "early12"]
    late_rows = [row for row in rows if row.get("config_id") == "late12"]
    early = summarize_rows(early_rows, "early12", OPP_TAPE)
    late = summarize_rows(late_rows, "late12", OPP_TAPE)
    freeze = freeze_lookup(early_rows, late_rows, early, late)
    report = {
        "stage": "g1",
        "checked_at": utc_now(),
        "seeds": {"lo": seeds[0], "hi": seeds[-1], "n": len(seeds)},
        "early": early,
        "late": late,
        "freeze": freeze,
        "source": built["source"],
    }
    write_json(Path(out_dir) / "g1.json", report)
    write_json(Path(out_dir) / "lookup.json", freeze)
    return report


def build_yarn_table_agent(out_dir, lookup):
    dest = config_dir(out_dir, "yarn_table")
    dest.mkdir(parents=True, exist_ok=True)
    shutil.copy2(GURU_MAIN, dest / "inner_guru.py")
    shutil.copy2(GURU_ACTIONS, dest / "actions.json")
    shutil.copy2(OVERLAY_SRC, dest / "sku_lag12_overlay.py")
    no_yarn = int(lookup.get("no_yarn", 0))
    yarn = int(lookup.get("yarn", 0))
    text = (
        YARN_TABLE_MAIN
        .replace("__NO_YARN_LAG__", str(no_yarn))
        .replace("__YARN_LAG__", str(yarn))
    )
    (dest / "main.py").write_text(text, encoding="utf-8", newline="\n")
    return dest / "main.py"


def frozen_candidate_path(out_dir, freeze):
    kind = freeze.get("kind")
    if kind == "constant":
        return config_dir(out_dir, freeze["config_id"]) / "main.py"
    if kind == "yarn_table":
        return build_yarn_table_agent(out_dir, freeze.get("lookup") or {})
    return None


def run_g2(out_dir, prereg=None):
    prereg = prereg or load_prereg()
    g1_path = Path(out_dir) / "g1.json"
    if not g1_path.is_file():
        return {"status": "missing_g1"}
    g1 = json.loads(g1_path.read_text(encoding="utf-8"))
    freeze = g1.get("freeze") or {}
    if freeze.get("status") == "DECIDED_REJECT":
        report = {
            "stage": "g2",
            "status": "SKIPPED_G1_REJECT",
            "checked_at": utc_now(),
            "freeze": freeze,
        }
        write_json(Path(out_dir) / "g2.json", report)
        return report
    cand = frozen_candidate_path(out_dir, freeze)
    if cand is None:
        report = {
            "stage": "g2",
            "status": "SKIPPED_NO_CANDIDATE",
            "checked_at": utc_now(),
            "freeze": freeze,
        }
        write_json(Path(out_dir) / "g2.json", report)
        return report
    jsonl_path = Path(out_dir) / "g2_games.jsonl"
    seeds = g2_seeds(prereg)
    config_id = freeze.get("config_id") or "frozen"
    opponents = (
        (OPP_0909, CONTROL_MAIN),
        (OPP_TSCHINKEL, TSCHINKEL_MAIN),
    )
    # Frozen path may be yarn_table; IsolatedFileAgent loads that main.py.
    for opponent_id, opponent_path in opponents:
        existing = index_rows(load_jsonl(jsonl_path))
        jobs = []
        for seed in seeds:
            for first in SEATS:
                key = row_key("g2", config_id, opponent_id, seed, first)
                if key in existing and existing[key].get("status") == "DONE":
                    continue
                jobs.append((seed, first))
        if not jobs:
            continue
        with IsolatedFileAgent(str(cand)) as candidate, \
                IsolatedFileAgent(str(opponent_path)) as opponent:
            for seed, first in jobs:
                reset_failure = None
                for actor in (candidate, opponent):
                    try:
                        actor.reset()
                    except BaseException as exc:
                        reset_failure = repr(exc)
                        break
                capture = ShopCapture(candidate)
                if reset_failure:
                    our_r, opp_r, status = 0.0, 0.0, "CRASH"
                    error = reset_failure
                else:
                    our_r, opp_r, status = run_game(opponent, seed, first, capture)
                    error = None
                append_jsonl(jsonl_path, {
                    "stage": "g2",
                    "config_id": config_id,
                    "opponent_id": opponent_id,
                    "seed": int(seed),
                    "candidate_first": bool(first),
                    "our_reward": float(our_r),
                    "opp_reward": float(opp_r),
                    "status": "DONE" if status != "CRASH" else "CRASH",
                    "error": error,
                    "first_two_shops": list(capture.pair) if capture.pair else None,
                    "yarn_in_first_two": capture.yarn,
                    "target_sku": capture.sku,
                    "captured_at": utc_now(),
                })
    rows = [row for row in load_jsonl(jsonl_path) if row.get("stage") == "g2"]
    vs_0909 = summarize_rows(rows, config_id, OPP_0909)
    vs_tschinkel = summarize_rows(rows, config_id, OPP_TSCHINKEL)
    collapse = (
        vs_0909.get("crashes", 0) > 0
        or vs_tschinkel.get("crashes", 0) > 0
        or float(vs_0909.get("paired_score") or 0.0) <= 0.5
        or float(vs_tschinkel.get("paired_score") or 0.0) < 0.5
    )
    report = {
        "stage": "g2",
        "status": "COLLAPSE" if collapse else "HOLD",
        "checked_at": utc_now(),
        "freeze": freeze,
        "vs_0909": vs_0909,
        "vs_tschinkel": vs_tschinkel,
        "gate_0909": float(vs_0909.get("paired_score") or 0.0) > 0.5,
        "gate_tschinkel": float(vs_tschinkel.get("paired_score") or 0.0) >= 0.5,
    }
    write_json(Path(out_dir) / "g2.json", report)
    return report


def decide(out_dir):
    g1_path = Path(out_dir) / "g1.json"
    g2_path = Path(out_dir) / "g2.json"
    identity_path = Path(out_dir) / "identity.json"
    g1 = json.loads(g1_path.read_text(encoding="utf-8")) if g1_path.is_file() else {}
    g2 = json.loads(g2_path.read_text(encoding="utf-8")) if g2_path.is_file() else {}
    identity = json.loads(identity_path.read_text(encoding="utf-8")) if identity_path.is_file() else {}
    freeze = g1.get("freeze") or {}
    if freeze.get("status") == "DECIDED_REJECT" or g2.get("status") == "SKIPPED_G1_REJECT":
        status = "DECIDED_REJECT"
        reason = freeze.get("reason") or "g1_reject"
    elif g2.get("status") == "COLLAPSE":
        status = "DECIDED_REJECT"
        reason = "examiner_collapse"
    elif g2.get("status") == "HOLD" and freeze.get("status", "").startswith("FROZEN"):
        status = "DECIDED_ACCEPT_NO_UPLOAD"
        reason = "gates_passed_upload_forbidden_until_operator"
    else:
        status = "INCOMPLETE"
        reason = "missing_stage"
    report = {
        "card": "CARD-GURU-SKU-LAG12",
        "status": status,
        "reason": reason,
        "checked_at": utc_now(),
        "root_main_py_unchanged": sha256_file(CONTROL_MAIN),
        "upload": "forbidden_until_operator",
        "identity": {
            "tape_equals_guru_digest": identity.get("tape_equals_guru_digest"),
            "early_differs_from_0909": identity.get("early_differs_from_0909"),
        },
        "g1": g1.get("freeze") or g1,
        "g2": {
            "status" : g2.get("status"),
            "vs_0909": g2.get("vs_0909"),
            "vs_tschinkel": g2.get("vs_tschinkel"),
        },
        "livestock_restock": "PARKED",
    }
    write_json(Path(out_dir) / "decision.json", report)
    return report


def mark_registry(registry_path=SEED_REGISTRY):
    path = Path(registry_path)
    document = json.loads(path.read_text(encoding="utf-8"))
    reuse = document.setdefault("do_not_reuse", [])
    for block in (
        "4604-4611", "4824-4831", "4832-4839", "4840-4843",
        "4844-4851", "4852-4859", "4860-4867",
    ):
        if block not in reuse:
            reuse.append(block)
    consumed = document.setdefault("consumed_allocations", {})
    consumed["guru_sku_lag12"] = {
        "card": "CARD-GURU-SKU-LAG12",
        "clone_screen": {"lo": 4852, "hi": 4859},
        "examiner": {"lo": 4860, "hi": 4867},
        "status": "RESERVED",
        "note": "Do not reuse 4852-4867. Sibling consumed 4604-4851.",
    }
    reserved = document.setdefault("reserved_future_blocks", {})
    reserved["guru_sku_lag12"] = {
        "card": "CARD-GURU-SKU-LAG12",
        "branch": "exp/win/guru-sku-lag12",
        "clone_screen": {"lo": 4852, "hi": 4859},
        "examiner": {"lo": 4860, "hi": 4867},
        "status": "RESERVED",
    }
    reserved.setdefault("own_0909_wilson_later", {
        "train": {"lo": 4612, "hi": 4675, "unread_until_named": True},
        "validation": {"lo": 4676, "hi": 4739, "unread_until_train_pass": True},
        "holdout": {"lo": 4740, "hi": 4803, "sealed": True},
        "status": "SEALED_UNREAD",
        "note": "Wilson 4612-4803 stays unread.",
    })
    reserved.setdefault("idle_4816_4823", {
        "lo": 4816,
        "hi": 4823,
        "status": "IDLE_NO_PROMOTE",
        "note": "Unused idle block. Cannot promote.",
    })
    status = reserved.get("reservation_status", "")
    note = (
        " CARD-GURU-SKU-LAG12 clone 4852-4859 examiner 4860-4867. "
        "Sibling consumed 4604-4611, 4824-4831, 4832-4839, 4840-4843, 4844-4851. "
        "Wilson 4612-4803 sealed unread. Idle 4816-4823 cannot promote."
    )
    if "CARD-GURU-SKU-LAG12" not in status:
        reserved["reservation_status"] = (status.rstrip() + note).strip()
    path.write_text(
        json.dumps(document, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return document["consumed_allocations"]["guru_sku_lag12"]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "command",
        choices=("check", "build", "identity", "g1", "g2", "decide", "all"),
    )
    parser.add_argument("--out", default=str(DEFAULT_OUT))
    args = parser.parse_args(argv)
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    if args.command == "check":
        report = check_source()
    elif args.command == "build":
        report = build_agents(out_dir)
        write_json(out_dir / "build.json", report)
    elif args.command == "identity":
        report = run_identity(out_dir)
    elif args.command == "g1":
        report = run_g1(out_dir)
    elif args.command == "g2":
        report = run_g2(out_dir)
    elif args.command == "decide":
        report = decide(out_dir)
    else:
        source = check_source()
        if source["status"] != "ok":
            write_json(out_dir / "decision.json", {
                "status": "DECIDED_REJECT",
                "reason": source["status"],
                "source": source,
            })
            print(json.dumps(source, indent=2))
            return 1
        mark_registry()
        run_identity(out_dir)
        g1 = run_g1(out_dir)
        freeze = (g1 or {}).get("freeze") or {}
        if freeze.get("status") != "DECIDED_REJECT":
            run_g2(out_dir)
        else:
            write_json(out_dir / "g2.json", {
                "stage": "g2",
                "status": "SKIPPED_G1_REJECT",
                "checked_at": utc_now(),
                "freeze": freeze,
            })
        report = decide(out_dir)
    print(json.dumps(report, indent=2, default=str))
    if isinstance(report, dict) and report.get("status") in (
        "missing_extract", "hash_mismatch", "DECIDED_REJECT", "COLLAPSE",
        "INCOMPLETE",
    ):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
