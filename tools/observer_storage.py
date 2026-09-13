"""Bounded, private observation cache. Never prune the repository replay tree."""
from __future__ import annotations

import contextlib
import ctypes
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import time

GIB = 1024 ** 3


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write_json(path, value):
    path = Path(path)
    temp = path.with_suffix(path.suffix + ".tmp")
    with temp.open("w", encoding="utf-8") as stream:
        json.dump(value, stream, ensure_ascii=True, indent=2, allow_nan=False)
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(temp, path)


def digest(path):
    result = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            result.update(block)
    return result.hexdigest()


def safe_path(root, relative):
    root = Path(root).resolve()
    candidate = root / relative
    if Path(relative).is_absolute() or candidate.resolve() == root or not candidate.resolve().is_relative_to(root):
        raise ValueError("cache path escapes its root")
    for part in (candidate, *candidate.parents):
        if part == root:
            break
        if part.is_symlink() or (hasattr(part, "is_junction") and part.is_junction()):
            raise ValueError("cache links/junctions are forbidden")
    return candidate


def size_bytes(root):
    total = 0
    for directory, dirs, files in os.walk(root, followlinks=False):
        for name in dirs + files:
            path = safe_path(root, Path(directory, name).relative_to(root))
            if path.is_file():
                total += path.stat().st_size
    return total


@contextlib.contextmanager
def cache_lock(root):
    """OS lock is released even after a crash; an old lock filename is harmless."""
    path = Path(root) / "observer.lock"
    with path.open("a+b") as stream:
        stream.seek(0)
        stream.write(b"0")
        stream.flush()
        stream.seek(0)
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
        try:
            yield
        finally:
            stream.seek(0)
            if os.name == "nt":
                msvcrt.locking(stream.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(stream, fcntl.LOCK_UN)


def referenced_episodes(workspace):
    """Conservatively protect IDs cited by catalogs, results or narrative docs."""
    found = set()
    pattern = re.compile(rb'(?:"episode_id"\s*:\s*"?|episode-)(\d{6,})(?:"|\D|$)')
    for relative in ("replay_catalog", "src/agent/experiments/results", "docs"):
        base = Path(workspace) / relative
        for directory, dirs, files in os.walk(base, followlinks=False):
            dirs[:] = [d for d in dirs if not Path(directory, d).is_symlink()
                       and not Path(directory, d).is_junction()]
            for name in files:
                path = Path(directory, name)
                if path.suffix not in {".json", ".jsonl", ".md"} or path.is_symlink():
                    continue
                with path.open("rb") as stream:
                    carry = b""
                    while block := stream.read(1024 * 1024):
                        text = carry + block
                        found.update(match.group(1).decode() for match in pattern.finditer(text))
                        carry = text[-128:]
    return found


def prune(root, state, protected, max_bytes, reserve_bytes, retention_days, apply=False, now=None):
    now = time.time() if now is None else now
    used = size_bytes(root)
    free = shutil.disk_usage(root).free
    removals = []
    for key, item in sorted(state["items"].items(), key=lambda pair: pair[1]["downloaded_at_epoch"]):
        if item.get("evicted_at") or item.get("pinned") or str(item.get("episode_id")) in protected:
            continue
        # Source code is small and retained for lineage; only raw replays expire.
        if item["kind"] != "replay":
            continue
        expired = now - item["downloaded_at_epoch"] >= retention_days * 86400
        if not expired and used <= max_bytes and free >= reserve_bytes:
            continue
        paths = [safe_path(root, file["path"]) for file in item["files"]]
        present = [path for path in paths if path.exists()]
        for path, record in zip(paths, item["files"]):
            if path.exists() and digest(path) != record["sha256"]:
                raise ValueError("refusing to prune a cache file with hash drift")
        count = sum(path.stat().st_size for path in present)
        removals.append({"key": key, "bytes": count, "reason": "age" if expired else "space"})
        if apply:
            # Keep the manifest and summary, explicitly mark unavailable raw first.
            item["evicted_at"] = now
            write_json(Path(root) / "state.json", state)
            for path in present:
                path.unlink()
        used -= count
        free += count
    return removals


class WindowsJob:
    """Hard aggregate memory ceiling and process-tree lifetime for CLI/parser jobs."""
    def __init__(self, memory_bytes):
        self.handle = None
        if os.name != "nt":
            return
        from ctypes import wintypes

        class Basic(ctypes.Structure):
            _fields_ = [("process_time", ctypes.c_longlong), ("job_time", ctypes.c_longlong),
                        ("flags", wintypes.DWORD), ("min_ws", ctypes.c_size_t),
                        ("max_ws", ctypes.c_size_t), ("active", wintypes.DWORD),
                        ("affinity", ctypes.c_size_t), ("priority", wintypes.DWORD),
                        ("scheduling", wintypes.DWORD)]

        class IO(ctypes.Structure):
            _fields_ = [(name, ctypes.c_ulonglong) for name in
                        ("read_ops", "write_ops", "other_ops", "read_bytes", "write_bytes", "other_bytes")]

        class Extended(ctypes.Structure):
            _fields_ = [("basic", Basic), ("io", IO), ("process_memory", ctypes.c_size_t),
                        ("job_memory", ctypes.c_size_t), ("peak_process", ctypes.c_size_t),
                        ("peak_job", ctypes.c_size_t)]

        self.api = ctypes.WinDLL("kernel32", use_last_error=True)
        self.api.CreateJobObjectW.argtypes = [ctypes.c_void_p, wintypes.LPCWSTR]
        self.api.CreateJobObjectW.restype = wintypes.HANDLE
        self.api.SetInformationJobObject.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]
        self.api.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
        self.api.CloseHandle.argtypes = [wintypes.HANDLE]
        self.handle = self.api.CreateJobObjectW(None, None)
        limits = Extended()
        limits.basic.flags = 0x2000 | 0x200  # KILL_ON_JOB_CLOSE | JOB_MEMORY
        limits.job_memory = memory_bytes
        if not self.handle or not self.api.SetInformationJobObject(self.handle, 9, ctypes.byref(limits), ctypes.sizeof(limits)):
            self.close()
            raise ctypes.WinError(ctypes.get_last_error())

    def attach(self, process):
        if self.handle and not self.api.AssignProcessToJobObject(self.handle, int(process._handle)):
            process.kill()
            process.wait()
            raise ctypes.WinError(ctypes.get_last_error())

    def close(self):
        if self.handle:
            self.api.CloseHandle(self.handle)
            self.handle = None


def bounded_run(command, cwd, stage, env, *, timeout=180, memory_bytes=2 * GIB,
                max_stage_bytes=128 * 1024 ** 2, reserve_bytes=15 * GIB):
    """One child at a time; poll disk use, cap outputs, never print credentials."""
    stage = Path(stage)
    stage.mkdir(parents=True, exist_ok=True)
    if os.name == "nt":
        class MemoryStatus(ctypes.Structure):
            _fields_ = [("length", ctypes.c_uint32), ("load", ctypes.c_uint32)] + [
                (name, ctypes.c_ulonglong) for name in
                ("total", "available", "page_total", "page_available", "virtual", "virtual_available", "extended")]
        memory = MemoryStatus()
        memory.length = ctypes.sizeof(memory)
        if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(memory)):
            raise RuntimeError("cannot determine available RAM")
        if memory.available < memory_bytes:
            raise RuntimeError("insufficient available RAM; child not started")
    stdout, stderr = stage / "stdout.txt", stage / "stderr.txt"
    job = WindowsJob(memory_bytes)
    process = None
    try:
        with stdout.open("wb") as out, stderr.open("wb") as err:
            process = subprocess.Popen(command, cwd=cwd, env=env, stdout=out, stderr=err,
                                       creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0)
            job.attach(process)
            started = time.monotonic()
            while process.poll() is None:
                if time.monotonic() - started > timeout:
                    raise TimeoutError("child deadline exceeded")
                if size_bytes(stage) > max_stage_bytes or shutil.disk_usage(stage).free < reserve_bytes:
                    raise RuntimeError("child stopped at disk/storage budget")
                time.sleep(0.2)
            if process.returncode:
                raise RuntimeError("child failed (exit %s); see private staging stderr" % process.returncode)
        if size_bytes(stage) > max_stage_bytes or stdout.stat().st_size > 8 * 1024 ** 2:
            raise RuntimeError("child output exceeds budget")
        return stdout.read_text(encoding="utf-8-sig")
    finally:
        job.close()
        if process is not None:
            if process.poll() is None:
                process.kill()
            process.wait()
