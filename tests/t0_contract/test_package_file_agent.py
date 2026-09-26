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
