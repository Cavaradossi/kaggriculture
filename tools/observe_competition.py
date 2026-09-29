"""Incremental competition observations, with a disposable, bounded raw cache."""
from __future__ import annotations

import argparse
import csv
from datetime import datetime, timezone
import io
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time
import uuid

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools.kaggle_cli import kaggle_env
from tools.observer_storage import (GIB, bounded_run, cache_lock, digest, prune,
                                    read_json, referenced_episodes, safe_path,
                                    size_bytes, write_json)
from tools.sync_top_replays import select_episodes, select_submission, score


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def resolve_interpreter(explicit, workspace, running):
    """Pick the interpreter the Kaggle CLI will run under.

    The workspace's own `.venv` is the right answer in the main checkout. A linked worktree has no
    `.venv` at all, so building the path from the workspace alone yields an interpreter that cannot
    exist and every command dies with WinError 2 while the run still reports PARTIAL.
    """
    if explicit:
        return Path(explicit).resolve()
    workspace_venv = workspace / ".venv/Scripts/python.exe"
    if workspace_venv.is_file():
        return workspace_venv.resolve()
    return Path(running).resolve()


def csv_records(text, field):
    lines = text.splitlines()
    start = next((i for i, line in enumerate(lines) if line.split(",")[0] == field), None)
    if start is None:
        raise ValueError("missing expected CSV header: " + field)
    records = csv.DictReader(io.StringIO("\n".join(lines[start:])))
    return [row for row in records if row.get(field) and all(value is not None for value in row.values())]


def replay_summary(path, expected_id):
    from tools.replay_io import load_episode
    replay = load_episode(path)
    if int(replay["info"]["EpisodeId"]) != int(expected_id):
        raise ValueError("episode identity mismatch")
    if replay["statuses"][:2] != ["DONE", "DONE"] or len(replay["steps"]) != 720:
        raise ValueError("replay is not a complete DONE/DONE season")
    rewards = replay["rewards"][:2]
    if not all(isinstance(v, (float, int)) and math.isfinite(v) for v in rewards):
        raise ValueError("invalid rewards")
    if not replay.get("module_version"):
        raise ValueError("missing engine version")
    return {"episode_id": int(expected_id), "teams": replay["info"]["TeamNames"][:2],
            "rewards": rewards, "statuses": replay["statuses"][:2],
            "module_version": replay["module_version"], "steps": 720}


class Observer:
    def __init__(self, args):
        self.args = args
        self.workspace = Path(args.workspace).resolve()
        self.root = self.workspace / ".research" / "competition-observer"
        # Never follow redirected cache roots into another research collection.
        safe_path(self.workspace, ".research/competition-observer")
        self.root.mkdir(parents=True, exist_ok=True)
        self.python = resolve_interpreter(args.python, self.workspace, Path(sys.executable))
        self.env = kaggle_env()
        self.env.update(PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
        self.commands = []
        self.downloaded = {"replay": 0, "kernel": 0}
        self.run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S") + "-" + uuid.uuid4().hex[:8]
        self.summary = {"captured_at": utc_now(), "kind": "competition_observer_run",
                        "source": subprocess.list2cmdline([str(self.python), *sys.argv]),
                        "errors": [], "new_items": [], "selections": [], "coverage": "bounded_sample_not_census"}

    def save(self):
        write_json(self.root / "state.json", self.state)

    def cleanup(self, apply, required_bytes=0):
        protected = referenced_episodes(self.workspace)
        for submission in self.state.get("active_submissions", []):
            protected.update(self.state["own_results"].get(str(submission), {}))
        pins = self.root / "pins.json"
        if pins.exists():
            protected.update(str(value) for value in read_json(pins)["episode_ids"])
        return prune(self.root, self.state, protected, self.args.cache_gb * GIB - required_bytes,
                     self.args.free_gb * GIB + required_bytes, self.args.retention_days, apply=apply)

    def room(self):
        incoming = self.args.item_mb * 1024 ** 2
        self.cleanup(True, required_bytes=incoming)
        if size_bytes(self.root) + incoming > self.args.cache_gb * GIB:
            raise RuntimeError("cache full: protected data retained, downloads paused")
        if shutil.disk_usage(self.root).free < self.args.free_gb * GIB + incoming:
            raise RuntimeError("free disk reserve reached; downloads paused")

    def cli(self, args, stage=None):
        self.room()
        temporary = stage is None
        stage = stage or self.root / "staging" / uuid.uuid4().hex
        command = [str(self.python), "-m", "kaggle", *map(str, args)]
        for attempt in range(3):
            started = utc_now()
            try:
                text = bounded_run(command, self.workspace, stage, self.env,
                                   timeout=self.args.timeout, memory_bytes=self.args.memory_gb * GIB,
                                   max_stage_bytes=self.args.item_mb * 1024 ** 2,
                                   reserve_bytes=self.args.free_gb * GIB)
                self.commands.append({"source": subprocess.list2cmdline(command),
                                      "started_at": started, "captured_at": utc_now(), "ok": True})
                if temporary:
                    for path in stage.iterdir():
                        safe_path(self.root, path.relative_to(self.root)).unlink()
                    stage.rmdir()
                return text
            except Exception:
                self.commands.append({"source": subprocess.list2cmdline(command),
                                      "started_at": started, "captured_at": utc_now(), "ok": False})
                if attempt == 2:
                    raise
                time.sleep(2 ** attempt)

    def ingest(self, key, kind, args, **metadata):
        old = self.state["items"].get(key)
        if old is not None:
            if not old.get("evicted_at"):
                for file in old["files"]:
                    path = safe_path(self.root, file["path"])
                    if not path.is_file() or digest(path) != file["sha256"]:
                        raise ValueError("cached content missing or hash drift: " + key)
            # Expired raw is not redownloaded on every poll. Summary remains usable.
            return old
        limit = self.args.replays if kind == "replay" else self.args.kernels
        if self.downloaded[kind] >= limit:
            raise RuntimeError(kind + " per-run download cap reached")
        self.room()
        stage = self.root / "staging" / uuid.uuid4().hex
        stage.mkdir(parents=True)
        self.cli([*args, "-p", str(stage)], stage)
        sources = [p for p in stage.iterdir() if p.name not in {"stdout.txt", "stderr.txt"}]
        if not sources or any(not p.is_file() or p.is_symlink() for p in sources):
            raise ValueError("unexpected downloaded files")
        summary = None
        if kind == "replay":
            expected = stage / ("episode-%s-replay.json" % metadata["episode_id"])
            if sources != [expected]:
                raise ValueError("unexpected replay filename")
            parser_stage = self.root / "staging" / uuid.uuid4().hex
            text = bounded_run([str(self.python), str(Path(__file__).resolve()), "parse-replay",
                                "--file", str(expected), "--episode-id", str(metadata["episode_id"])],
                               self.workspace, parser_stage, self.env,
                               memory_bytes=self.args.memory_gb * GIB, timeout=self.args.timeout,
                               reserve_bytes=self.args.free_gb * GIB)
            summary = json.loads(text)
        files = []
        destination = self.root / "objects" / uuid.uuid4().hex
        destination.mkdir(parents=True)
        for source in sources:
            target = destination / source.name
            file_hash = digest(source)
            source.replace(target)
            files.append({"path": target.relative_to(self.root).as_posix(),
                          "sha256": file_hash, "bytes": target.stat().st_size})
        item = {"kind": kind, "captured_at": utc_now(), "downloaded_at_epoch": time.time(),
                "source": self.commands[-1]["source"], "files": files,
                "summary": summary, **metadata}
        self.state["items"][key] = item
        self.downloaded[kind] += 1
        self.summary["new_items"].append(key)
        self.save()
        return item

    KERNEL_LISTING_SORTS = ("dateRun", "hotness", "dateCreated")
    MAX_LISTING_PAGES = 40

    def kernel_listing(self, sorts=None, max_pages=None):
        """Page every sort to its end; return (rows by ref, coverage per sort).

        One call with `--page-size 40` sees 40 of a listing that held 608 kernels on 2026-09-28,
        so a ceiling read off it covers a sixth of the publishing authors and reports that as if it
        were the whole pool. A listing that did not reach its end raises instead of being reported.
        """
        sorts = tuple(sorts or self.KERNEL_LISTING_SORTS)
        max_pages = max_pages or self.MAX_LISTING_PAGES
        from tools.top_tier_kernel_census import clamp_page_size
        page_size = clamp_page_size(self.args.list_size)
        rows, coverage = {}, {}
        for ordering in sorts:
            before, pages, reached_end = len(rows), 0, False
            for page in range(1, max_pages + 1):
                pages = page
                batch = csv_records(self.cli(["kernels", "list", "--competition", "kaggriculture",
                                              "--sort-by", ordering,
                                              "--page-size", str(page_size),
                                              "--page", str(page), "--csv"]), "ref")
                for row in batch:
                    rows.setdefault(row["ref"], row)
                if len(batch) < page_size:
                    reached_end = True
                    break
            coverage[ordering] = {"pages": pages, "new_refs": len(rows) - before,
                                  "page_size_effective": page_size,
                                  "unique_refs_total": len(rows), "reached_end": reached_end}
            if not reached_end:
                raise ValueError("%s did not exhaust within %d pages of %d rows; a truncated "
                                 "listing is not a census"
                                 % (ordering, max_pages, page_size))
        if not rows:
            raise ValueError("every kernel listing came back empty; that is not a real answer")
        return rows, coverage

    def kernels(self):
        rows, coverage = self.kernel_listing()
        self.summary["kernel_listing"] = list(rows.values())
        self.summary["kernel_listing_coverage"] = coverage
        for ref, row in rows.items():
            if not re.fullmatch(r"[A-Za-z0-9_-]+/[A-Za-z0-9_-]+", ref) or not row.get("lastRunTime"):
                raise ValueError("kernel identity/update time missing")
            # CLI listing does not expose a reliable version ID. Keep update marker
            # and downloaded hashes, never call this a frozen Kaggle version ID.
            key = "kernel:" + ref + ":" + row["lastRunTime"]
            if key not in self.state["items"] and self.downloaded["kernel"] >= self.args.kernels:
                self.summary["kernel_backlog"] = True
                break
            try:
                self.ingest(key, "kernel", ["kernels", "pull", ref, "--metadata"],
                            ref=ref, listed_update=row["lastRunTime"], version_id=None,
                            review_status="PENDING_SOURCE_AND_LINEAGE_REVIEW")
            except Exception as error:
                self.summary["errors"].append({"item": key, "error": str(error)})
                break

    def episodes(self, submission_id, team_name, role):
        rows = csv_records(self.cli(["competitions", "episodes", str(submission_id), "--csv"]), "id")
        limit = self.args.own_per_submission if role == "own" else self.args.top_per_team
        selected = select_episodes(rows, limit)
        selection = {"submission_id": submission_id, "team_name": team_name, "role": role,
                     "listing_count": len(rows), "listing_complete": False,
                     "captured_at": utc_now(), "episodes": []}
        self.summary["selections"].append(selection)
        for row in selected:
            episode_id = int(row["id"])
            if "episode:" + str(episode_id) not in self.state["items"] and self.downloaded["replay"] >= self.args.replays:
                selection["download_cap_reached"] = True
                break
            try:
                item = self.ingest("episode:" + str(episode_id), "replay",
                                   ["competitions", "replay", str(episode_id)], episode_id=episode_id)
                names = item["summary"]["teams"]
                seats = [i for i, name in enumerate(names) if name == team_name]
                if role == "own":
                    seats = [i for i, name in enumerate(names) if name in self.aliases]
                if len(seats) != 1:
                    if len(seats) == 2:
                        continue
                    raise ValueError("team not identifiable in replay")
                seat = seats[0]
                rewards = item["summary"]["rewards"]
                result = "W" if rewards[seat] > rewards[1-seat] else "L" if rewards[seat] < rewards[1-seat] else "D"
                selection["episodes"].append({"episode_id": episode_id, "seat": seat, "result": result,
                                              "ended_at": row.get("endTime"), "raw_available": not bool(item.get("evicted_at"))})
                if role == "own":
                    self.state["own_results"].setdefault(str(submission_id), {})[str(episode_id)] = result
            except Exception as error:
                self.summary["errors"].append({"item": str(episode_id), "error": str(error)})
                break

    def own(self):
        identity = read_json(self.workspace / "replay_catalog/references/operator-identity.json")
        self.aliases = {identity["team_name"], *identity.get("team_name_aliases", []),
                        *identity.get("former_team_names", [])}
        rows = csv_records(self.cli(["competitions", "submissions", "kaggriculture", "--csv"]), "ref")
        if not rows:
            raise ValueError("empty submissions response; existing active protection retained")
        rows.sort(key=lambda row: (row["date"], int(row["ref"])), reverse=True)
        self.summary["latest_two"] = rows[:2]
        self.state["active_submissions"] = [row["ref"] for row in rows[:2]]
        for row in rows[:2]:
            self.episodes(int(row["ref"]), identity["team_name"], "own")
            results = list(self.state["own_results"].get(row["ref"], {}).values())
            uploaded = datetime.fromisoformat(row["date"]).replace(tzinfo=timezone.utc)
            hours = (datetime.now(timezone.utc) - uploaded).total_seconds() / 3600
            row["observed_results"] = {outcome: results.count(outcome) for outcome in ("W", "D", "L")}
            row["observation_state"] = ("READY_FOR_REVIEW_NOT_CONVERGENCE"
                                         if hours >= 2 and results.count("L") >= 8 and "COMPLETE" in row["status"]
                                         else "WAITING_FOR_OBSERVATIONS")
        self.save()

    def top(self):
        rows = csv_records(self.cli(["competitions", "leaderboard", "kaggriculture", "-s",
                                     "--csv", "--page-size", "20"]), "teamId")[:self.args.top]
        if not rows:
            raise ValueError("empty leaderboard")
        self.summary["leaderboard"] = {"captured_at": utc_now(), "rows": rows}
        for row in rows:
            submissions = csv_records(self.cli(["competitions", "team-submissions", row["teamId"], "--csv"]), "id")
            selected = select_submission(submissions, score(row["score"]))
            self.episodes(int(selected["id"]), row["teamName"], "top")

    def run(self):
        with cache_lock(self.root):
            state_path = self.root / "state.json"
            if state_path.exists() and state_path.stat().st_size > 32 * 1024**2:
                raise RuntimeError("metadata limit reached; archive reviewed summaries before continuing")
            self.state = read_json(state_path) if state_path.exists() else {"schema_version": 1, "items": {}, "own_results": {}}
            if self.args.command == "status":
                return {"cache_bytes": size_bytes(self.root), "disk_free_bytes": shutil.disk_usage(self.root).free,
                        "items": len(self.state["items"]), "cleanup_plan": self.cleanup(False)}
            if self.args.command == "run" or self.args.apply:
                self.clear_staging()
            self.summary["cleanup"] = self.cleanup(self.args.command == "run" or self.args.apply)
            if self.args.command == "cleanup":
                return self.summary
            for lane in self.args.lanes.split(","):
                try:
                    getattr(self, lane)()
                except Exception as error:
                    self.summary["errors"].append({"lane": lane, "error": str(error)})
            self.summary.update(completed_at=utc_now(), commands=self.commands,
                                downloads=self.downloaded, status="PARTIAL" if self.summary["errors"] else "COMPLETE")
            self.save()
            runs = self.root / "runs"
            runs.mkdir(exist_ok=True)
            write_json(runs / (self.run_id + ".json"), self.summary)
            write_json(self.root / "latest.json", self.summary)
            # Run snapshots are operational cache, not frozen research evidence.
            for path in sorted(runs.glob("*.json"))[:-90]:
                safe_path(self.root, path.relative_to(self.root)).unlink()
            self.clear_staging()
            return self.summary

    def clear_staging(self):
        staging = self.root / "staging"
        if staging.exists():
            for directory, _, files in os.walk(staging):
                for name in files:
                    path = safe_path(self.root, Path(directory, name).relative_to(self.root))
                    path.unlink()
            for directory, _, _ in os.walk(staging, topdown=False):
                safe_path(self.root, Path(directory).relative_to(self.root)).rmdir()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["run", "status", "cleanup", "parse-replay"])
    parser.add_argument("--workspace", default=str(ROOT))
    parser.add_argument("--python")
    parser.add_argument("--cache-gb", type=float, default=8)
    parser.add_argument("--free-gb", type=float, default=15)
    parser.add_argument("--memory-gb", type=int, default=2)
    parser.add_argument("--item-mb", type=int, default=128)
    parser.add_argument("--retention-days", type=int, default=7)
    parser.add_argument("--timeout", type=int, default=180)
    parser.add_argument("--replays", type=int, default=24)
    parser.add_argument("--kernels", type=int, default=8)
    parser.add_argument("--list-size", type=int, default=100,
                        help="kernel listing page size; the CLI caps it at 200 and every sort is "
                             "paged to its end, so this only trades calls per listing")
    parser.add_argument("--top", type=int, default=10)
    parser.add_argument("--own-per-submission", type=int, default=8)
    parser.add_argument("--top-per-team", type=int, default=2)
    parser.add_argument("--lanes", default="own,kernels,top")
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--file")
    parser.add_argument("--episode-id", type=int)
    args = parser.parse_args()
    if args.command == "parse-replay":
        print(json.dumps(replay_summary(args.file, args.episode_id)))
        return
    if any(lane not in {"own", "top", "kernels"} for lane in args.lanes.split(",")):
        parser.error("unknown lane")
    if any(not math.isfinite(value) or value <= 0 for value in
           (args.cache_gb, args.free_gb, args.memory_gb, args.item_mb, args.retention_days, args.timeout,
            args.replays, args.kernels, args.list_size, args.top, args.own_per_submission, args.top_per_team)):
        parser.error("budgets and counts must be positive")
    result = Observer(args).run()
    print(json.dumps(result, ensure_ascii=True))
    if result.get("errors"):
        raise SystemExit(2)


if __name__ == "__main__":
    main()
