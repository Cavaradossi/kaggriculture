from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WORK = ROOT / '.research' / 'late-value-learning'
RESULTS = ROOT / 'src/agent/experiments/results/late-value-learning'
DATES = ('2026-09-24', '2026-09-25', '2026-09-26')
ENGINE_HASH = 'bc8a54879ef02c7ea64b8b333d6a976f0ea65c4949149d01f463f23bccee653e'


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'),
                                     ensure_ascii=False).encode()).hexdigest()


def now():
    return datetime.now(timezone.utc).isoformat()


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def write(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + '.tmp')
    tmp.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False), encoding='utf-8')
    replace(tmp,path)


def replace(src,dst):
    # Windows readers/virus scanners can briefly deny replacement. Keep the
    # previous valid JSON and retry; never truncate the checkpoint in place.
    for attempt in range(40):
        try:
            os.replace(src, dst)
            break
        except PermissionError:
            if attempt==39:
                raise
            time.sleep(.05)


def evidence(kind, source, **kwargs):
    return dict(captured_at=now(), source=source, kind=kind,
                invocation=subprocess.list2cmdline(getattr(sys,'orig_argv',[sys.executable,*sys.argv])), **kwargs)


def code_hash():
    return digest({p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                   for p in sorted((ROOT/'tools/late_value_learning').glob('*.py'))})


def memory_bytes():
    if os.name == 'nt':
        import ctypes
        from ctypes import wintypes
        class Counters(ctypes.Structure):
            _fields_=[('cb',wintypes.DWORD),('faults',wintypes.DWORD)]+[(n,ctypes.c_size_t) for n in
                       ('peak','working','peak_pool','pool','peak_nonpaged','nonpaged','pagefile','peak_pagefile')]
        c=Counters();c.cb=ctypes.sizeof(c)
        kernel=ctypes.windll.kernel32
        kernel.GetCurrentProcess.restype=wintypes.HANDLE
        get=ctypes.windll.psapi.GetProcessMemoryInfo
        get.argtypes=[wintypes.HANDLE,ctypes.POINTER(Counters),wintypes.DWORD]
        if not get(kernel.GetCurrentProcess(),ctypes.byref(c),c.cb):
            raise OSError('cannot read process memory')
        return dict(rss=int(c.working),peak_rss=int(c.peak))
    import resource
    peak=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*(1 if sys.platform=='darwin' else 1024)
    return dict(peak_rss=peak)
