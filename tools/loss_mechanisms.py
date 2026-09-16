"""CARD-0909-LOSS-MECHANISMS: rank recoverable 0909 failure modes. Offline only.

Does not import root ``main.py``. Does not run Stage 1 search. Does not upload.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.isolated_file_agent import IsolatedFileAgent
from tools.kaggle_cli import run_kaggle
from tools.labour_audit import audit_steps
from tools.operator_identity import is_our_display_name, is_our_team_name, team_name_aliases
from tools.replay_io import iter_commands, load_episode, team_seats
from tools.tape_factory import RecordingAgent, _play, fork_events_from_recording
from tools.tape_ood import classify_route, classify_unit_outcome, examiner_class

PREREG = ROOT / "src" / "agent" / "experiments" / "prereg" / "0909_loss_mechanisms.json"
RESULTS = ROOT / "src" / "agent" / "experiments" / "results" / "0909_loss_mechanisms"
ADOPT = ROOT / "src" / "agent" / "experiments" / "results" / "oss_0909_isolated_adopt"
FAMILIES = ROOT / "replay_catalog" / "references" / "oss-families.json"
TOP_LIVE = ROOT / "replay_catalog" / "references" / "top-live.json"
LINEAGE_0909 = 56146840


def utc_now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def load_prereg():
    return json.loads(PREREG.read_text(encoding="utf-8"))


def write_json(path, payload):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def heartbeat(payload):
    write_json(RESULTS / "heartbeat.json", payload)


def load_jsonl(path):
    rows = []
    text = Path(path).read_text(encoding="utf-8")
    for line in text.splitlines():
        if line.strip():
            rows.append(json.loads(line))
    return rows


def extract_closed_loop_losses():
    """Absolute cash losses of candidate 0909 from adopt JSONL. No engine."""
    expected = load_prereg()["closed_loop_replay"]["expected"]
    losses = []
    for split in ("train", "validation", "holdout"):
        path = ADOPT / ("%s_games.jsonl" % split)
        for row in load_jsonl(path):
            if row.get("role") != "candidate":
                continue
            if row.get("status") not in (None, "DONE") and row.get("status") != "DONE":
                continue
            if float(row["our_reward"]) >= float(row["opp_reward"]):
                continue
            opponent_id = row["opponent_id"]
            if opponent_id not in ("tschinkel-router", "king-buy30"):
                continue
            seat = 0 if row.get("candidate_first", True) else 1
            losses.append({
                "split": split,
                "opponent_id": opponent_id,
                "seed": int(row["seed"]),
                "seat": seat,
                "candidate_first": bool(row.get("candidate_first", True)),
                "our_reward": float(row["our_reward"]),
                "opp_reward": float(row["opp_reward"]),
                "examiner_class": examiner_class(opponent_id),
                "stratum": "closed_loop_replay",
            })
    counts = {
        "tschinkel_losses": sum(1 for row in losses if row["opponent_id"] == "tschinkel-router"),
        "king_losses": sum(1 for row in losses if row["opponent_id"] == "king-buy30"),
    }
    if counts["tschinkel_losses"] != expected["tschinkel_losses"]:
        raise RuntimeError("tschinkel loss count %s != prereg %s" % (
            counts["tschinkel_losses"], expected["tschinkel_losses"]))
    if counts["king_losses"] != expected["king_losses"]:
        raise RuntimeError("king loss count %s != prereg %s" % (
            counts["king_losses"], expected["king_losses"]))
    return losses, counts


def _farms_for_seat(step_row, seat):
    if not isinstance(step_row, (list, tuple)) or not step_row:
        return [], {}
    cell = step_row[seat] if seat < len(step_row) else {}
    obs = (cell or {}).get("observation") or {}
    farms = obs.get("farms")
    if not farms:
        obs0 = (step_row[0] or {}).get("observation") or {}
        farms = obs0.get("farms") or []
        obs = obs0
    return farms if isinstance(farms, list) else [], obs


def _count_noops(action, before_farm, after_farm):
    if not isinstance(action, dict) or not isinstance(before_farm, dict):
        return 0
    before_units = [before_farm.get("farmer"), *(before_farm.get("hands") or [])]
    after_units = [after_farm.get("farmer"), *(after_farm.get("hands") or [])]
    submitted = [action.get("farmer"), *(action.get("hands") or [])]
    tiles_before = before_farm.get("tiles") or []
    tiles_after = after_farm.get("tiles") or []
    n = 0
    for idx, command in enumerate(submitted):
        if not isinstance(command, (list, tuple)) or not command:
            continue
        if idx >= len(before_units) or idx >= len(after_units):
            continue
        bpos = before_units[idx]
        apos = after_units[idx]
        btile = after_tile = None
        if isinstance(bpos, (list, tuple)) and len(bpos) >= 2:
            x, y = int(bpos[0]), int(bpos[1])
            if 0 <= y < len(tiles_before) and 0 <= x < len(tiles_before[y]):
                btile = tiles_before[y][x]
            if 0 <= y < len(tiles_after) and 0 <= x < len(tiles_after[y]):
                after_tile = tiles_after[y][x]
        if classify_unit_outcome(command[0], bpos, apos, btile, after_tile) == "execution_noop":
            n += 1
    return n


def diagnose_steps(steps, seat):
    labour = audit_steps(steps, seat)
    slots = max(1, int(labour.get("slots") or 1))
    idle_frac = float(labour.get("idle") or 0) / float(slots)
    hungry_turns = 0
    peak_unfed = 0
    peak_shed = 0
    shops_by_step = {}
    plant_tomato = 0
    hire_after_24 = 0
    feed_or_buy_wheat = 0
    buy_cow_sheep = 0
    market_late = 0
    unit_noops = 0
    prev_farm = None
    for index, row in enumerate(steps):
        farms, obs = _farms_for_seat(row, seat)
        farm = farms[seat] if seat < len(farms) and isinstance(farms[seat], dict) else {}
        try:
            step = int(obs.get("step", index) or index)
        except (TypeError, ValueError):
            step = index
        shops = list((obs.get("town") or {}).get("unlocked_shops") or [])
        if shops:
            shops_by_step[step] = shops
        unfed = 0
        for tile_row in farm.get("tiles") or []:
            if not isinstance(tile_row, list):
                continue
            for tile in tile_row:
                if not isinstance(tile, dict) or not tile.get("animal"):
                    continue
                if not tile.get("fed_today", False):
                    unfed += 1
        hungry_turns += unfed
        peak_unfed = max(peak_unfed, unfed)
        private = obs.get("private") or {}
        shed = private.get("shed") if isinstance(private, dict) else {}
        if isinstance(shed, dict):
            used = 0
            for value in shed.values():
                try:
                    used += max(0, int(value or 0))
                except (TypeError, ValueError):
                    continue
            peak_shed = max(peak_shed, used)
        cell = row[seat] if isinstance(row, (list, tuple)) and seat < len(row) else {}
        action = (cell or {}).get("action") or {}
        if prev_farm is not None:
            unit_noops += _count_noops(action, prev_farm, farm)
        prev_farm = farm
        for command in iter_commands(action):
            op = command[0]
            args = command[1:]
            if op == "PLANT" and args and args[0] == "TOMATO":
                plant_tomato += 1
            if op == "HIRE" and step >= 24:
                hire_after_24 += 1
            if op == "FEED":
                feed_or_buy_wheat += 1
            if op == "BUY_PRODUCT" and args and args[0] == "WHEAT":
                feed_or_buy_wheat += 1
            if op == "BUY_ANIMAL" and args and args[0] in {"COW", "SHEEP"}:
                buy_cow_sheep += 1
            if op in {"SELL", "BUY_SEED", "BUY_PRODUCT", "BUY_ANIMAL"} and step >= 712:
                market_late += 1
    forks = fork_events_from_recording(shops_by_step)
    route = (forks["F1_first_two_shops_step_144"] or {}).get("route")
    if route is None:
        final_shops = shops_by_step[max(shops_by_step)] if shops_by_step else []
        route = classify_route(final_shops)
    return {
        "idle_frac": round(idle_frac, 4),
        "idle": int(labour.get("idle") or 0),
        "work": int(labour.get("work") or 0),
        "move": int(labour.get("move") or 0),
        "slots": int(labour.get("slots") or 0),
        "peak_hands": int(labour.get("peak_hands") or 0),
        "hungry_animal_turns": hungry_turns,
        "peak_unfed": peak_unfed,
        "peak_shed": peak_shed,
        "unit_noops": unit_noops,
        "plant_tomato": plant_tomato,
        "hire_after_step24": hire_after_24,
        "feed_or_buy_wheat": feed_or_buy_wheat,
        "buy_cow_or_sheep": buy_cow_sheep,
        "market_ops_step_ge_712": market_late,
        "fork_events": forks,
        "route": route,
    }


def appearing_mechanisms(diag, thresholds):
    flags = []
    idle = thresholds["idle_labor"]["idle_frac_ge"]
    if float(diag.get("idle_frac") or 0) >= idle:
        flags.append("idle_labor")
    if int(diag.get("hungry_animal_turns") or 0) >= thresholds["feed_gap"]["hungry_animal_turns_ge"]:
        flags.append("feed_gap")
    if int(diag.get("peak_shed") or 0) >= thresholds["shed_peak"]["peak_shed_ge"]:
        flags.append("shed_peak")
    if int(diag.get("unit_noops") or 0) >= thresholds["execution_noop"]["unit_noops_ge"]:
        flags.append("execution_noop")
    if int(diag.get("feed_or_buy_wheat") or 0) >= thresholds["restock_feed"]["feed_or_buy_wheat_ge"]:
        flags.append("restock_feed")
    if int(diag.get("hire_after_step24") or 0) >= thresholds["labor_schedule"]["hire_after_step24_ge"]:
        flags.append("labor_schedule")
    if int(diag.get("plant_tomato") or 0) >= thresholds["tomato_invest"]["plant_tomato_ge"]:
        flags.append("tomato_invest")
    if int(diag.get("buy_cow_or_sheep") or 0) >= thresholds["cow_sheep_swap"]["buy_cow_or_sheep_ge"]:
        flags.append("cow_sheep_swap")
    if int(diag.get("market_ops_step_ge_712") or 0) >= thresholds["terminal_suffix_market"]["market_ops_step_ge_712_ge"]:
        flags.append("terminal_suffix_market")
    f1 = (diag.get("fork_events") or {}).get("F1_first_two_shops_step_144")
    if f1:
        flags.append("F1_first_two_shops_step_144")
        flags.append("F2_yarn_in_first_two" if f1.get("route", {}).get("yarn_in_first_two") else "F2_plan0")
    if (diag.get("fork_events") or {}).get("F3_final_plan_step_648"):
        flags.append("F3_final_plan_step_648")
    if (diag.get("fork_events") or {}).get("F4_later_shop_unlocks"):
        flags.append("F4_later_shop_unlocks")
    return flags


def rerecord_losses():
    prereg = load_prereg()
    losses, counts = extract_closed_loop_losses()
    write_json(RESULTS / "closed_loop_losses.json", {"counts": counts, "rows": losses})
    paths = prereg["closed_loop_replay"]["opponents"]
    ours_path = str(ROOT / "main.py")
    started = time.time()
    started_at = utc_now()
    games = []
    with IsolatedFileAgent(ours_path, startup_timeout=90.0, action_timeout=120.0) as ours:
        by_opp = {}
        for row in losses:
            by_opp.setdefault(row["opponent_id"], []).append(row)
        for opponent_id, rows in by_opp.items():
            opp_path = str(ROOT / paths[opponent_id])
            with IsolatedFileAgent(opp_path, startup_timeout=90.0, action_timeout=120.0) as opp:
                for index, row in enumerate(rows, 1):
                    heartbeat({
                        "updated_at": utc_now(),
                        "started_at": started_at,
                        "current": "%s seed=%s seat=%s" % (
                            opponent_id, row["seed"], row["seat"]),
                        "completed": len(games),
                        "total": len(losses),
                    })
                    ours.reset()
                    opp.reset()
                    recorder = RecordingAgent(ours)
                    seat = int(row["seat"])
                    pair = [recorder, opp] if seat == 0 else [opp, recorder]
                    env = _play(pair, int(row["seed"]))
                    rewards = [float(item.reward or 0.0) for item in env.state]
                    statuses = [str(item.status) for item in env.state]
                    diag = diagnose_steps(env.steps, seat)
                    diag["mechanisms"] = appearing_mechanisms(
                        diag, prereg["appearance_thresholds"])
                    games.append({
                        "stratum": "closed_loop_replay",
                        "opponent_id": opponent_id,
                        "examiner_class": examiner_class(opponent_id),
                        "seed": row["seed"],
                        "seat": seat,
                        "split": row["split"],
                        "jsonl_our_reward": row["our_reward"],
                        "jsonl_opp_reward": row["opp_reward"],
                        "recorded_our_reward": rewards[seat],
                        "recorded_opp_reward": rewards[1 - seat],
                        "reward_match": rewards[seat] == row["our_reward"]
                        and rewards[1 - seat] == row["opp_reward"],
                        "status": statuses,
                        "crash": recorder.failure,
                        "n_actions": len(recorder.actions),
                        "diagnostics": diag,
                    })
                    print("rerecord %s seed=%s seat=%s our=%.1f jsonl=%.1f" % (
                        opponent_id, row["seed"], seat, rewards[seat],
                        row["our_reward"]), flush=True)
    payload = {
        "captured_at": utc_now(),
        "source": "python tools/loss_mechanisms.py rerecord",
        "wall_clock_seconds": round(time.time() - started, 3),
        "n": len(games),
        "games": games,
    }
    write_json(RESULTS / "closed_loop_rerecord.json", payload)
    heartbeat({
        "updated_at": utc_now(),
        "started_at": started_at,
        "current": "rerecord_done",
        "completed": len(games),
        "total": len(losses),
        "elapsed_seconds": payload["wall_clock_seconds"],
    })
    return payload


def query_live_submissions():
    result = run_kaggle("competitions", "submissions", "-c", "kaggriculture", "--csv")
    captured_at = datetime.now(timezone.utc).isoformat()
    payload = {
        "captured_at": captured_at,
        "source": "python -m kaggle competitions submissions kaggriculture --csv",
        "kind": "own_submissions_snapshot",
        "stdout": result.stdout,
    }
    write_json(RESULTS / "submissions_csv.json", payload)
    return payload


def _csv_rows(stdout, id_field):
    import csv
    import io
    lines = stdout.splitlines()
    header = next((i for i, line in enumerate(lines)
                   if line.split(",", 1)[0] == id_field), None)
    if header is None:
        return []
    return [row for row in csv.DictReader(io.StringIO("\n".join(lines[header:])))
            if str(row.get(id_field, "")).isdigit()]


def _parse_submission_ids(snapshot):
    rows = _csv_rows(snapshot["stdout"], "ref")
    latest_two = []
    for row in rows[:2]:
        latest_two.append(int(row["ref"]))
    ids = [LINEAGE_0909]
    for item in latest_two:
        if item not in ids:
            ids.append(item)
    return ids, rows


def _guess_team(replay):
    names = (replay.get("info") or {}).get("TeamNames") or []
    for candidate in team_name_aliases():
        if candidate in names:
            return candidate
    return None


def _default_team_alias():
    for candidate in team_name_aliases():
        if not is_our_display_name(candidate):
            return candidate
    aliases = team_name_aliases()
    if aliases:
        return aliases[0]
    raise RuntimeError("operator identity has no team_name aliases")


def _peek_team(episodes_dir):
    path = Path(episodes_dir)
    if not path.is_dir():
        return None
    from collections import Counter
    counts = Counter()
    sampled = 0
    for item in path.glob("episode-*-replay.json*"):
        try:
            replay = load_episode(str(item))
        except Exception:
            continue
        names = (replay.get("info") or {}).get("TeamNames") or []
        for candidate in team_name_aliases():
            if candidate in names:
                counts[candidate] += 1
        sampled += 1
        if sampled >= 20:
            break
    if counts:
        return counts.most_common(1)[0][0]
    return None


def _budget_gb(layer="public_layer"):
    prereg = load_prereg()
    return float((prereg.get(layer) or {}).get("budget_gb") or 20.0)


def public_0909_games(games):
    return [
        game for game in games
        if game.get("0909_lineage") or game.get("submission_id") == LINEAGE_0909
    ]


def _completed_public(replay):
    statuses = [str(item or "").upper() for item in (replay.get("statuses") or [])[:2]]
    if statuses and not all(item in {"DONE", "COMPLETED"} for item in statuses):
        return False
    return True


def _sync_one_submission(submission_id):
    dest = ROOT / "replay" / "submissions" / str(submission_id) / "episodes"
    budget = ["--budget-gb", str(_budget_gb("public_layer"))]
    peeked = _peek_team(dest)
    teams = []
    if peeked and not is_our_display_name(peeked):
        teams.append(peeked)
    for name in team_name_aliases():
        if name not in teams and not is_our_display_name(name):
            teams.append(name)
    last_error = None
    downloaded = False
    for index, team in enumerate(teams):
        # Pass every alias: a submission outlives a rename, so naming just one of
        # the two would silently drop the episodes recorded under the other one
        # and bias every loss statistic derived from the catalog.
        extra = [str(submission_id), "--team", ",".join(team_name_aliases()), *budget]
        if downloaded or (index > 0 and dest.is_dir() and any(dest.glob("episode-*-replay.json*"))):
            extra.append("--no-download")
        try:
            _run_py("tools/sync_submission_replays.py", extra)
            return team
        except subprocess.CalledProcessError as exc:
            last_error = exc
            print("sync %s team %s failed: %s" % (submission_id, team, exc), flush=True)
            if exc.returncode == 2 and "--no-download" not in extra:
                raise
            downloaded = dest.is_dir() and any(dest.glob("episode-*-replay.json*"))
            retry_team = _peek_team(dest)
            if retry_team and retry_team not in teams:
                teams.append(retry_team)
    if dest.is_dir() and any(dest.glob("episode-*-replay.json*")):
        team = _peek_team(dest) or (teams[0] if teams else _default_team_alias())
        if is_our_display_name(team) or not is_our_team_name(team):
            team = teams[0] if teams else _default_team_alias()
        print("catalog failed for %s; diagnosing raw episodes as %s" % (
            submission_id, team), flush=True)
        return team
    if last_error is not None:
        raise last_error
    raise RuntimeError("sync %s failed" % submission_id)


def _collect_public_losses(submission_id, team_used):
    catalog = ROOT / "replay_catalog" / "submissions" / ("%s.json" % submission_id)
    raw_root = ROOT / "replay" / "submissions" / str(submission_id) / "episodes"
    paths = []
    if catalog.is_file():
        doc = json.loads(catalog.read_text(encoding="utf-8"))
        for record in doc.get("episodes") or []:
            episode_id = record.get("episode_id")
            path = raw_root / ("episode-%s-replay.json" % episode_id)
            if path.is_file():
                paths.append(path)
    elif raw_root.is_dir():
        paths = sorted(raw_root.glob("episode-*-replay.json*"))
    prereg = load_prereg()
    lineage = int(submission_id) == LINEAGE_0909
    games = []
    for index, path in enumerate(paths, 1):
        if index == 1 or index % 10 == 0 or index == len(paths):
            print("diagnose %s %s/%s" % (submission_id, index, len(paths)), flush=True)
        replay = load_episode(str(path))
        if not _completed_public(replay):
            continue
        team = _guess_team(replay) or team_used
        try:
            seats = team_seats(replay, team)
        except Exception:
            continue
        if len(seats) != 1:
            continue
        seat = seats[0]
        rewards = [float(item or 0.0) for item in replay["rewards"][:2]]
        if rewards[seat] >= rewards[1 - seat]:
            continue
        diag = diagnose_steps(replay["steps"], seat)
        diag["mechanisms"] = appearing_mechanisms(
            diag, prereg["appearance_thresholds"])
        games.append({
            "stratum": "public_open_loop",
            "annotation_stratum": (
                "0909_lineage" if lineage else "live_slot_not_0909"
            ),
            "0909_lineage": lineage,
            "submission_id": submission_id,
            "episode_id": (replay.get("info") or {}).get("EpisodeId"),
            "team": team,
            "seat": seat,
            "opponent_name": ((replay.get("info") or {}).get("TeamNames") or [None, None])[1 - seat],
            "our_reward": rewards[seat],
            "opp_reward": rewards[1 - seat],
            "status": replay.get("statuses"),
            "diagnostics": diag,
        })
    return games


def sync_our_public():
    print("query live submissions", flush=True)
    snapshot = query_live_submissions()
    ids, rows = _parse_submission_ids(snapshot)
    print("sync public ids=%s" % ids, flush=True)
    write_json(RESULTS / "live_submission_ids.json", {
        "captured_at": snapshot["captured_at"],
        "source": snapshot["source"],
        "kind": "own_latest_two_plus_56146840",
        "ids": ids,
        "latest_two_rows": rows[:2],
    })
    public_games = []
    errors = []
    for submission_id in ids:
        print("sync submission %s" % submission_id, flush=True)
        try:
            team_used = _sync_one_submission(submission_id)
            print("synced %s team=%s" % (submission_id, team_used), flush=True)
        except Exception as exc:
            errors.append({"submission_id": submission_id, "error": str(exc)})
            print("sync %s failed: %s" % (submission_id, exc), flush=True)
            continue
        public_games.extend(_collect_public_losses(submission_id, team_used))
    lineage_n = len(public_0909_games(public_games))
    write_json(RESULTS / "public_losses.json", {
        "captured_at": snapshot["captured_at"],
        "source": "tools/sync_submission_replays.py plus local loss filter",
        "kind": "derived_diagnostic",
        "n": len(public_games),
        "n_0909_lineage": lineage_n,
        "n_live_slot_not_0909": len(public_games) - lineage_n,
        "sync_errors": errors,
        "games": public_games,
    })
    return public_games


def _run_py(script, extra, capture=False):
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT)
    env["PYTHONUTF8"] = "1"
    cmd = [sys.executable, str(ROOT / script), *extra]
    return subprocess.run(
        cmd, cwd=str(ROOT), env=env, check=True,
        capture_output=capture, text=capture,
    )


def _freeze_if_missing(path, captured_at, prefix):
    if not path.is_file():
        return
    day = str(captured_at or "")[:10]
    if not day:
        return
    freeze = path.with_name("%s-%s.json" % (prefix, day))
    if not freeze.is_file():
        shutil.copy2(path, freeze)


def freeze_and_sync_top10():
    if TOP_LIVE.is_file():
        old = json.loads(TOP_LIVE.read_text(encoding="utf-8"))
        _freeze_if_missing(TOP_LIVE, old.get("captured_at"), "top-live")
        branches = ROOT / "replay_catalog" / "references" / "top-live-branches.json"
        phase = ROOT / "replay_catalog" / "references" / "top-live-phase-profile.json"
        if branches.is_file():
            _freeze_if_missing(
                branches,
                json.loads(branches.read_text(encoding="utf-8")).get("captured_at"),
                "top-live-branches",
            )
        if phase.is_file():
            _freeze_if_missing(
                phase,
                json.loads(phase.read_text(encoding="utf-8")).get("captured_at"),
                "top-live-phase-profile",
            )
    _run_py("tools/sync_top_replays.py", [
        "--top", "10", "--episodes-per-team", "3",
        "--budget-gb", str(_budget_gb("top_tier_layer")),
    ])
    fresh = json.loads(TOP_LIVE.read_text(encoding="utf-8"))
    if not fresh.get("source"):
        fresh["source"] = "python tools/sync_top_replays.py --top 10 --episodes-per-team 3"
        write_json(TOP_LIVE, fresh)
    day = str(fresh.get("captured_at") or utc_now())[:10]
    dated = ROOT / "replay_catalog" / "references" / ("top-live-%s.json" % day)
    shutil.copy2(TOP_LIVE, dated)
    board = {
        "kind": "public_leaderboard_snapshot",
        "captured_at": fresh.get("captured_at"),
        "source": "python tools/sync_top_replays.py --top 10 --episodes-per-team 3",
        "leaderboard": [
            {
                "rank": row.get("rank"),
                "team_id": row.get("team_id"),
                "team_name": row.get("team_name"),
                "leaderboard_score": row.get("leaderboard_score"),
                "submission_id": row.get("submission_id"),
            }
            for row in (fresh.get("leaderboard") or [])
        ],
    }
    write_json(ROOT / "replay_catalog" / "references" / ("leaderboard-%s.json" % day), board)
    _run_py("tools/analyze_top_branches.py", [
        "--manifest", "replay_catalog/references/top-live.json",
        "--replay-root", "replay/reference/top-live/episodes",
        "--output", "replay_catalog/references/top-live-branches.json",
    ], capture=True)
    _run_py("tools/phase_profile.py", [
        "--manifest", "replay_catalog/references/top-live.json",
        "--replay-root", "replay/reference/top-live/episodes",
        "--output", "replay_catalog/references/top-live-phase-profile.json",
    ], capture=True)
    shutil.copy2(
        ROOT / "replay_catalog" / "references" / "top-live-branches.json",
        ROOT / "replay_catalog" / "references" / ("top-live-branches-%s.json" % day),
    )
    shutil.copy2(
        ROOT / "replay_catalog" / "references" / "top-live-phase-profile.json",
        ROOT / "replay_catalog" / "references" / ("top-live-phase-profile-%s.json" % day),
    )
    families = json.loads(FAMILIES.read_text(encoding="utf-8"))
    overlays = []
    for family in families.get("families") or []:
        for member in family.get("members") or []:
            overlays.append({
                "family_id": family.get("family_id"),
                "source": member.get("source"),
                "overlay": member.get("overlay"),
            })
    write_json(RESULTS / "top_tier_snapshot.json", {
        "captured_at": fresh.get("captured_at"),
        "source": "python tools/sync_top_replays.py --top 10 --episodes-per-team 3",
        "kind": "derived_diagnostic",
        "n_teams": len(fresh.get("leaderboard") or []),
        "dated_top_live": str(dated.relative_to(ROOT)).replace("\\", "/"),
        "dated_leaderboard": "replay_catalog/references/leaderboard-%s.json" % day,
        "oss_overlay_classes": sorted({row["overlay"] for row in overlays if row.get("overlay")}),
        "oss_overlays": overlays,
        "do_not_cite": "replay_catalog/references/top-live.json",
    })
    return fresh


def diagnose_top_losses():
    prereg = load_prereg()
    layer = prereg["top_tier_layer"]
    losses_n = int(layer.get("losses_per_team") or 8)
    scan = int(layer.get("loss_scan_limit") or 20)
    catalog_rel = "replay_catalog/references/top-live-losses.json"
    _run_py("tools/sync_top_replays.py", [
        "--top", "10",
        "--losses-per-team", str(losses_n),
        "--loss-scan-limit", str(scan),
        "--budget-gb", str(_budget_gb("top_tier_layer")),
        "--replay-root", "replay/reference/top-live/episodes",
        "--output", catalog_rel,
    ])
    catalog_path = ROOT / catalog_rel
    doc = json.loads(catalog_path.read_text(encoding="utf-8"))
    day = str(doc.get("captured_at") or utc_now())[:10]
    dated = ROOT / "replay_catalog" / "references" / ("top-live-losses-%s.json" % day)
    shutil.copy2(catalog_path, dated)
    raw_root = ROOT / "replay" / "reference" / "top-live" / "episodes"
    thresholds = prereg["appearance_thresholds"]
    games = []
    winner_counts = {}
    loser_counts = {}
    for team in doc.get("leaderboard") or []:
        for loss in team.get("losses") or []:
            path = raw_root / loss["raw_path"]
            if not path.is_file():
                continue
            replay = load_episode(str(path))
            loser_seat = int(loss["seat"])
            winner_seat = int(loss["winner_seat"])
            loser_diag = diagnose_steps(replay["steps"], loser_seat)
            winner_diag = diagnose_steps(replay["steps"], winner_seat)
            loser_diag["mechanisms"] = appearing_mechanisms(loser_diag, thresholds)
            winner_diag["mechanisms"] = appearing_mechanisms(winner_diag, thresholds)
            for name in loser_diag["mechanisms"]:
                loser_counts[name] = loser_counts.get(name, 0) + 1
            for name in winner_diag["mechanisms"]:
                winner_counts[name] = winner_counts.get(name, 0) + 1
            games.append({
                "rank": team.get("rank"),
                "team_id": team.get("team_id"),
                "team_name": team.get("team_name"),
                "episode_id": loss.get("episode_id"),
                "loser_seat": loser_seat,
                "winner_seat": winner_seat,
                "winner_name": loss.get("winner_name"),
                "team_reward": loss.get("team_reward"),
                "winner_reward": loss.get("winner_reward"),
                "loser_diagnostics": loser_diag,
                "winner_diagnostics": winner_diag,
            })
    payload = {
        "captured_at": doc.get("captured_at"),
        "source": doc.get("source"),
        "kind": "derived_diagnostic",
        "dated_catalog": str(dated.relative_to(ROOT)).replace("\\", "/"),
        "n_losses": len(games),
        "winner_mechanism_counts": dict(sorted(winner_counts.items(), key=lambda kv: (-kv[1], kv[0]))),
        "loser_mechanism_counts": dict(sorted(loser_counts.items(), key=lambda kv: (-kv[1], kv[0]))),
        "note": (
            "Open-loop: winner public-state flags are how current top-10 lost, "
            "not a paired EVAL-01 and not an imitation tape set."
        ),
        "games": games,
    }
    write_json(RESULTS / "top_tier_losses.json", payload)
    return payload


def _count_flags(games, key="mechanisms"):
    counts = {}
    for game in games:
        for name in (game.get("diagnostics") or {}).get(key) or []:
            counts[name] = counts.get(name, 0) + 1
    return counts


def build_option_draft(public_games, closed_games, oss_overlays):
    prereg = load_prereg()
    rule = prereg["option_draft_rule"]
    named = set(prereg["named_observations"]) | set(prereg["overlay_hypotheses"])
    public_counts = _count_flags(public_games)
    closed_counts = _count_flags(closed_games)
    overlay_classes = {row.get("overlay") for row in oss_overlays if row.get("overlay")}
    overlay_map = {
        "economic": ["restock_feed", "labor_schedule", "tomato_invest", "cow_sheep_swap"],
        "terminal_search": ["terminal_suffix_market"],
        "livestock": ["cow_sheep_swap", "feed_gap"],
        "repair": ["execution_noop"],
    }
    ranked = []
    for name in sorted(named):
        public_n = int(public_counts.get(name, 0))
        king_n = sum(
            1 for game in closed_games
            if game.get("opponent_id") == "king-buy30"
            and name in ((game.get("diagnostics") or {}).get("mechanisms") or [])
        )
        tsch_n = sum(
            1 for game in closed_games
            if game.get("opponent_id") == "tschinkel-router"
            and name in ((game.get("diagnostics") or {}).get("mechanisms") or [])
        )
        overlay_hit = False
        for klass, mapped in overlay_map.items():
            if klass in overlay_classes and name in mapped and public_n >= 1:
                overlay_hit = True
        eligible = (
            name not in prereg["forbidden_knobs"]
            and name in named
            and (
                public_n >= int(rule["public_loss_min_for_entry"])
                or (rule["or_one_public_loss_plus_oss_overlay_class"] and overlay_hit)
            )
        )
        ranked.append({
            "mechanism": name,
            "public_loss_count": public_n,
            "tschinkel_loss_count": tsch_n,
            "king_loss_count": king_n,
            "king_annotation_only": True,
            "overlay_class_match": overlay_hit,
            "eligible_for_option_draft": eligible,
        })
    ranked.sort(key=lambda row: (
        not row["eligible_for_option_draft"],
        -row["public_loss_count"],
        -row["tschinkel_loss_count"],
        row["mechanism"],
    ))
    draft = [{"id": "production_continuation", "kind": "keep_0909_suffix"}]
    for row in ranked:
        if not row["eligible_for_option_draft"]:
            continue
        if len(draft) >= int(rule["max_options"]):
            break
        draft.append({
            "id": row["mechanism"],
            "kind": "named_public_state_option_draft",
            "public_loss_count": row["public_loss_count"],
        })
    status = "DECIDED_ACCEPT_DIAGNOSTIC"
    if len(public_games) < 2 or len(draft) <= 1:
        status = "DECIDED_INCONCLUSIVE"
    if any(item["id"] in prereg["forbidden_knobs"] for item in draft):
        status = "DECIDED_REJECT"
    return ranked, draft, status


def decide():
    prereg = load_prereg()
    public_doc = json.loads((RESULTS / "public_losses.json").read_text(encoding="utf-8"))
    closed_doc = json.loads((RESULTS / "closed_loop_rerecord.json").read_text(encoding="utf-8"))
    top_doc = json.loads((RESULTS / "top_tier_snapshot.json").read_text(encoding="utf-8"))
    losses_path = RESULTS / "top_tier_losses.json"
    top_losses = json.loads(losses_path.read_text(encoding="utf-8")) if losses_path.is_file() else None
    public_all = public_doc.get("games") or []
    public_0909 = public_0909_games(public_all)
    ranked, draft, status = build_option_draft(
        public_0909,
        closed_doc.get("games") or [],
        top_doc.get("oss_overlays") or [],
    )
    decision = {
        "card": "CARD-0909-LOSS-MECHANISMS",
        "class": "DIAGNOSTIC",
        "status": status,
        "submission_capable": False,
        "stage_1_ran": False,
        "root_main_py_changed": False,
        "upload": False,
        "new_wilson_seeds": False,
        "captured_at": utc_now(),
        "source": "python tools/loss_mechanisms.py decide",
        "n_public_losses": len(public_0909),
        "n_public_losses_all_synced": public_doc.get("n"),
        "n_live_slot_not_0909": public_doc.get("n_live_slot_not_0909"),
        "n_closed_loop_rerecord": closed_doc.get("n"),
        "n_top_tier_losses": (top_losses.get("n_losses") if top_losses else None),
        "top_tier_winner_mechanism_counts": (
            (top_losses or {}).get("winner_mechanism_counts")
        ),
        "closed_loop_wall_clock_seconds": closed_doc.get("wall_clock_seconds"),
        "limit_minutes": prereg["wall_clock"]["limit_minutes"],
        "ranked_mechanisms": ranked,
        "option_draft": draft,
        "option_draft_n": len(draft),
        "next": "STOP_AND_REPORT",
        "notes": [
            "Open-loop public losses are hypotheses, not paired EVAL-01.",
            "King closed-loop losses are annotation only.",
            "Live latest-two losses that are not submission 56146840 are annotation only.",
            "Top-10 cash losses are open-loop contrast for how the current field gets beaten; not an imitation set.",
            "Stage 1 beam remains unauthorized.",
        ],
    }
    write_json(RESULTS / "decision.json", decision)
    write_json(RESULTS / "option_draft.json", {
        "status": status,
        "options": draft,
        "ranked_mechanisms": ranked,
    })
    return decision


def run_all():
    RESULTS.mkdir(parents=True, exist_ok=True)
    extract_closed_loop_losses()
    rerecord_losses()
    sync_our_public()
    freeze_and_sync_top10()
    diagnose_top_losses()
    return decide()


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=[
        "extract-losses", "rerecord", "query-live", "sync-public",
        "sync-top", "sync-top-losses", "decide", "run",
    ])
    args = parser.parse_args(argv)
    RESULTS.mkdir(parents=True, exist_ok=True)
    if args.command == "extract-losses":
        losses, counts = extract_closed_loop_losses()
        write_json(RESULTS / "closed_loop_losses.json", {"counts": counts, "rows": losses})
        print(json.dumps(counts))
        return
    if args.command == "rerecord":
        print(json.dumps({"n": rerecord_losses()["n"]}))
        return
    if args.command == "query-live":
        query_live_submissions()
        return
    if args.command == "sync-public":
        games = sync_our_public()
        print(json.dumps({"n_public_losses": len(games)}))
        return
    if args.command == "sync-top":
        freeze_and_sync_top10()
        return
    if args.command == "sync-top-losses":
        payload = diagnose_top_losses()
        print(json.dumps({"n_top_tier_losses": payload["n_losses"]}))
        return
    if args.command == "decide":
        print(json.dumps({"status": decide()["status"]}))
        return
    decision = run_all()
    print(json.dumps({"status": decision["status"],
                      "n_public_losses": decision["n_public_losses"],
                      "option_draft_n": decision["option_draft_n"]}))


if __name__ == "__main__":
    main()
