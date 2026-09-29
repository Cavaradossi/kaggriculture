"""The isolated file-agent entry point has to be reproducible and honest about its one member.

Two uploads of public packages were packaged by hand before this existed, which is why the
`agent.__name__` line survived as folklore. Measured 2026-09-26 on haideptry's updated sovereign:
the payload's own last assignment was `agent = kaggle_submission_agent`, yet the loader selected an
inner function, because a name re-assigned in a module keeps its original position. So the fix has
to bind a fresh name, and a test has to hold that shape in place.
"""
import hashlib
import tarfile
from pathlib import Path

from tools import package

PAYLOAD = (b"def inner_agent(observation, configuration=None):\n"
           b"    return {\"farmer\": [\"PASS\"], \"hands\": [], \"market\": []}\r\n"
           b"\r\n"
           b"def kaggle_submission_agent(observation, configuration=None):\r\n"
           b"    return inner_agent(observation, configuration)\r\n"
           b"\r\n"
           b"agent = kaggle_submission_agent\r\n")


def payload(tmp_path):
    path = tmp_path / "main.py"
    path.write_bytes(PAYLOAD)
    return path


def test_a_file_agent_archive_carries_one_root_member_and_is_reproducible(tmp_path):
    source = payload(tmp_path)
    first = tmp_path / "first.tar.gz"
    second = tmp_path / "second.tar.gz"
    member_sha = package.build_file_agent_archive(first, source)

    # Two builds of the same input must produce the same archive bytes, or every recorded hash
    # below the pipeline drifts for reasons that have nothing to do with the candidate.
    package.build_file_agent_archive(second, source)
    assert first.read_bytes() == second.read_bytes()

    with tarfile.open(first, "r:gz") as handle:
        names = handle.getnames()
    assert names == ["main.py"]

    info = package.inspect(first)
    assert info["has_root_main"] is True and not info["escaping"] and not info["pycache"]
    assert member_sha == hashlib.sha256(PAYLOAD.replace(b"\r\n", b"\n")).hexdigest()


def test_the_declaration_binds_a_fresh_name_because_reassignment_keeps_its_position(tmp_path):
    source = payload(tmp_path)
    archive = tmp_path / "declared.tar.gz"
    member_sha = package.build_file_agent_archive(archive, source, declare_agent_name=True)

    with tarfile.open(archive, "r:gz") as handle:
        member = handle.extractfile("main.py").read()

    assert member.endswith(b'agent_entry_point = agent\nagent_entry_point.__name__ = "agent"\n')
    assert member.count(b'agent_entry_point = agent') == 1
    assert member.count(b"agent = kaggle_submission_agent") == 1
    assert b"\r\n" not in member
    assert member_sha == hashlib.sha256(member).hexdigest()


INNER = 'def run(o, c=None):\n    return {"farmer": ["PLANT"], "hands": [], "market": []}'
EMBEDDED = (
    "import sys, types\n"
    "def _namespace(name, source):\n"
    "    module = types.ModuleType(name)\n"
    "    module.__file__ = name + '.py'\n"
    "    sys.modules[name] = module\n"
    "    exec(compile(source, name, 'exec'), module.__dict__)\n"
    "    return module.run\n"
    "_half = _namespace('takeover_chassis', %r)\n"
    "def agent(observation, configuration=None):\n"
    "    return _half(observation, configuration)\n"
).encode() % INNER


def _archive(tmp_path, name, source):
    path = tmp_path / (name + ".py")
    path.write_bytes(source)
    archive = tmp_path / (name + ".tar.gz")
    package.build_file_agent_archive(archive, path)
    return archive


def test_a_module_executed_from_embedded_bytes_is_not_reported_as_external(tmp_path):
    """The takeover template exec()s two packages into their own module dicts and gives each a
    bare synthetic filename. A relative name never starts with the extraction directory, so the
    old test flagged both halves as loaded from outside the package - it failed the package that
    is already running online. Only a module with a real backing file outside the archive counts."""
    res = package.smoke(_archive(tmp_path, "embedded", EMBEDDED), {}, {})
    assert res["outside"] == []
    assert res["ok"] and res["selected"] == "agent"


def test_a_module_that_really_exists_outside_the_archive_is_still_reported(tmp_path):
    """The gate must keep catching the case it was written for: a package that imports a helper
    file which is not in the archive and therefore missing on the Kaggle side."""
    outside = tmp_path / "outside_store"
    outside.mkdir()
    (outside / "kaggriculture_helper.py").write_text("VALUE = 1\n")
    source = (b"import sys\n"
              + ("sys.path.insert(0, %r)\n" % str(outside)).encode()
              + b"import kaggriculture_helper\n"
              + b"def agent(observation, configuration=None):\n"
              + b"    return {\"farmer\": [\"PLANT\"], \"hands\": [], \"market\": []}\n")
    res = package.smoke(_archive(tmp_path, "external", source), {}, {})
    assert [Path(p).name for p in res["outside"]] == ["kaggriculture_helper.py"]


THIRD_PARTY = (b"def ig_agent(observation, configuration=None):\n"
               b"    return {\"farmer\": [\"PLANT\"], \"hands\": [], \"market\": []}\n")

# The SUB-001 shape: something is bound to `agent` AFTER the entry that was measured, so the
# callable Kaggle selects is `agent` and the old name test passes while the shipped behaviour is
# not the one the edges were read on.
WRONG_CALLABLE = (b"def ig_agent(observation, configuration=None):\n"
                  b"    return {\"farmer\": [\"PLANT\"], \"hands\": [], \"market\": []}\n"
                  b"\n"
                  b"_parent = ig_agent\n"
                  b"def agent(observation, configuration=None):\n"
                  b"    return {\"farmer\": [\"HARVEST\"], \"hands\": [], \"market\": []}\n"
                  b"\n"
                  b"del _parent\n")


def test_a_third_party_entry_passes_only_when_it_is_the_declared_one(tmp_path):
    """The loader binds the LAST callable whatever it is called, so `agent` is not a platform
    requirement - our own live v53 package enters through `_e363_agent`. The check has to compare
    against the entry the package was measured through, and the default must stay `agent` so a
    production package cannot dodge it."""
    declared = _archive(tmp_path, "third_party", THIRD_PARTY)
    assert package.check_packaged_agent(declared) is False
    assert package.check_packaged_agent(declared, "ig_agent") is True


def test_declaring_the_entry_catches_the_wrapper_that_the_name_test_passed(tmp_path):
    archive = _archive(tmp_path, "wrong_callable", WRONG_CALLABLE)
    res = package.smoke(archive, {}, {})
    assert res["selected"] == "agent"
    # Old rule: `selected == "agent"` was enough, so this package shipped the wrong behaviour.
    assert package.check_packaged_agent(archive, "ig_agent") is False
