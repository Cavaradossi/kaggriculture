"""Contract tests for unpacking a Kaggle notebook submission into its `main.py`.

Why this instrument exists (measured 2026-09-30): the nine published kernels whose authors sit
above us on the live board do not put their agent in a readable code cell. They embed it as a
compressed blob and write it out with a sha256 assert, e.g.
`herd-safe-v3` = `SOURCE = zlib.decompress(base64.b85decode('c-q{(XM5...'))`,
`kaggriculture-v43-local-confirmed` = `raw = base64.b64decode(...)`,
`cha22-agent` = 523,984 B of readable source in one cell. A regex over `def agent` finds nothing
in the first two, which is why a first pass wrongly reported "5 of 9 notebooks have no agent".

The unpacker rejects anything under 300 B, so every fixture carries a padding comment the way a
real submission does.
"""
import base64
import hashlib
import io
import json
import tarfile
import zlib

from tools.kernel_payload_unpack import (
    decode_embedded_blob,
    readable_agent_source,
    unpack_notebook,
)

PAD = "# " + "pinned digest padding " * 20 + "\n"


def _nb(cells):
    return {"cells": [{"cell_type": "code", "source": list(c)} for c in cells], "metadata": {}}


def _write_nb(tmp_path, nb, name="k.ipynb"):
    p = tmp_path / name
    p.write_text(json.dumps(nb), encoding="utf-8")
    return p


def test_blob_handed_to_the_decoder_by_name_is_still_recovered():
    """The real shape on five post-freeze notebooks: the literal is assigned, then decoded by name.

    `flexonafft/kaggriculture-multi-route-farming-agent` (120 votes, re-run 2026-09-29) writes
    `PAYLOAD_B85 = ('...' '...')` and then `base64.b85decode(PAYLOAD_B85)`. Only a call whose first
    argument is itself a string literal was read, so the highest-vote arrivals were reported as
    "NO AGENT RECOVERED" - a silent undercount of exactly the set this tool exists to enumerate.
    """
    source = (PAD + "def agent(obs):\n    return {'action': 'PASS'}\n").encode("utf-8")
    blob = base64.b85encode(zlib.compress(source)).decode()
    cell = ("import base64, zlib\nPAYLOAD_B85 = (\n    %r\n)\n"
            "ARCHIVE_BYTES = base64.b85decode(PAYLOAD_B85)\n"
            "SOURCE = zlib.decompress(ARCHIVE_BYTES)\n" % blob)
    assert decode_embedded_blob(cell) == source


def test_main_creates_the_stage_out_directory_it_was_given(tmp_path):
    """`--stage-out` named a directory that did not exist yet: writing must not die on it.

    Measured 2026-09-30: the run raised FileNotFoundError after unpacking the first payload, so the
    remaining notebooks of the batch were never read.
    """
    from tools.kernel_payload_unpack import main

    source = PAD + "def agent(obs):\n    return 'PASS'\n"
    nb = _write_nb(tmp_path, _nb([[ln + "\n" for ln in source.splitlines()]]))
    target = tmp_path / "staging" / "deeper"
    assert main([str(nb), "--stage-out", str(target)]) == 0
    assert list(target.glob("*.py")), "no payload written"


def test_zlib_b85_blob_yields_the_exact_agent_bytes():
    source = (PAD + "def agent(obs):\n    return {'action': 'PASS'}\n").encode("utf-8")
    blob = base64.b85encode(zlib.compress(source)).decode()
    cell = "import base64, zlib\nSOURCE = zlib.decompress(base64.b85decode(%r))\n" % blob
    assert decode_embedded_blob(cell) == source


def test_gzip_b64_tar_archive_yields_its_main_py():
    source = (PAD + "def agent(obs):\n    return 'PASS'\n").encode("utf-8")
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as tar:
        info = tarfile.TarInfo("main.py")
        info.size = len(source)
        tar.addfile(info, io.BytesIO(source))
    cell = "import base64\nraw = base64.b64decode(%r)\n" % base64.b64encode(buf.getvalue()).decode()
    assert decode_embedded_blob(cell) == source


def test_readable_source_is_returned_unchanged():
    source = (PAD + "def agent(obs):\n    return 'PASS'\n").encode("utf-8")
    assert readable_agent_source(source) == source


def test_a_scaffolding_cell_is_not_reported_as_an_agent():
    small = b"def f(x):\n    return x\n"
    assert readable_agent_source(small) is None


def test_unpack_notebook_reports_the_last_top_level_callable(tmp_path):
    source = (PAD + "import json\ndef helper(o):\n    return o\ndef the_real_entry(obs):\n    return 'PASS'\n").encode("utf-8")
    blob = base64.b85encode(zlib.compress(source)).decode()
    nb = _nb(["import base64, zlib\nSOURCE = zlib.decompress(base64.b85decode(%r))\n" % blob,
              "print(SOURCE[:10])\n"])
    found = unpack_notebook(_write_nb(tmp_path, nb))
    assert found["entry"] == "the_real_entry", "must take the LAST callable, not the one named agent"
    assert found["sha256_12"] == hashlib.sha256(source).hexdigest()[:12]
    assert found["bytes"] == len(source)


def test_a_notebook_with_no_agent_cell_reports_none_instead_of_guessing(tmp_path):
    nb = _nb(["import pandas as pd\nprint(pd.__version__)\n"])
    assert unpack_notebook(_write_nb(tmp_path, nb)) is None


def test_source_nested_inside_a_string_literal_is_recovered(tmp_path):
    """`cha22-agent` puts the whole agent in a module-level string, so no top-level def exists.

    Reading only `tree.body` reported NO AGENT for a notebook that clearly ships one, which is the
    failure this test pins.
    """
    inner = PAD + "def agent(obs):\n    return 'PASS'\n"
    outer = "MAIN = %r\n" % inner
    nb = _nb([outer])
    found = unpack_notebook(_write_nb(tmp_path, nb, "cha22.ipynb"))
    assert found is not None
    assert found["entry"] == "agent"
    assert found["payload"].decode("utf-8") == inner


def test_unpacking_a_notebook_never_runs_the_embedded_code(tmp_path, monkeypatch):
    """Reading a stranger's submission must not execute it.

    Measured the hard way on 2026-09-30: resolving the entry with kaggle_environments'
    `get_last_callable` ran the notebook's module top level, and `arsgorynich`/`statma` ship a
    packaging cell that writes `main.py` and `submission.tar.gz`. It rewrote this worktree's
    production entry point (content survived, line endings did not). This test is the guard.
    """
    marker = tmp_path / "RAN_WHILE_PARSING"
    source = (PAD + "import pathlib\npathlib.Path(%r).write_text('boom')\n"
              "def agent(obs):\n    return 'PASS'\n" % str(marker)).encode("utf-8")
    blob = base64.b85encode(zlib.compress(source)).decode()
    nb = _nb(["import base64, zlib\nSOURCE = zlib.decompress(base64.b85decode(%r))\n" % blob])
    found = unpack_notebook(_write_nb(tmp_path, nb, "side_effects.ipynb"))
    assert found is not None, "the agent still has to be found"
    assert not marker.exists(), "unpacking executed the embedded module top level"
