"""Check that every path the handover documents point at is real AND committed.

Why this exists: a fresh clone is the only thing a successor agent actually gets. Two failure
modes have been observed in this repository - a document citing a tool that only ever lived on an
unmerged branch, and evidence files left untracked in `src/agent/experiments/results/` while a card
cited them by path (recorded in docs/EXPERIMENT_HISTORY.md as the broken-citation-chain finding).
Both read fine in the authoring working copy and both break on checkout.

Each cited path is classified: tracked (fine), present-but-untracked (clone breaks, FAIL),
present in another ref only (warning, the ref is printed so `git show <ref>:<path>` works),
declared absent by the citing sentence itself (fine - BLUEPRINT records cancelled contracts this
way), or absent everywhere (FAIL). Exit code 1 on the FAIL classes. Flag probes are warnings only:
a wrapper may pre-parse arguments before argparse sees them, so a flag counts as documented when it
appears either in --help or in the tool's own source.

Usage:
    python tools/handover_pointer_check.py            # the default entry-document set
    python tools/handover_pointer_check.py --docs docs/ROUTE.md
    python tools/handover_pointer_check.py --no-flags # skip the --help probes
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]

DEFAULT_DOCS = [
    "AGENTS.md",
    "docs/HANDOVER.md",
    "docs/ROUTE.md",
    "docs/RESEARCH.md",
    "docs/CLOSED_AXES.md",
    "docs/PROBLEM_MAP.md",
    "docs/BLUEPRINT.md",
    "docs/SUBMIT_CHECKLIST.md",
]

# repo-relative paths with a suffix, plus bare root-level file names
PATH_RE = re.compile(
    r"(?<![\w/.-])((?:docs|tools|src|tests|replay_catalog)/[\w./@*+-]*\.(?:py|json|jsonl|md|txt|csv|ini|tar\.gz|html))"
)
# the shortened form the research index actually uses: results/<card>/row.json, references/x.json
SHORT_RE = re.compile(
    r"(?<![\w/.-])((?:results|references|prereg)/[\w./@*+-]*\.(?:py|json|jsonl|md|txt|csv))"
)
SHORT_ROOTS = {"results": "src/agent/experiments/results",
               "references": "replay_catalog/references",
               "prereg": "src/agent/experiments/prereg"}
ROOT_NAME_RE = re.compile(
    r"(?<![\w/.-])((?:main|legacy_main|conftest|actions|AGENTS|pytest|requirements-dev|requirements-engine|LICENSE)\.(?:py|json|md|ini|txt))"
)
# `python tools/foo.py [subcommand] [--flag ...]` on one line
COMMAND_RE = re.compile(
    r"python[\s/]+(?:[\w./]*?)(tools/[\w./-]+\.py)\s+(-{1,2}[\w-]+[^`\n]*)?"
)
SUBCOMMAND_RE = re.compile(r"^\s*([a-z][\w-]*)")
FLAG_RE = re.compile(r"(--[\w-]+)")

GITIGNORED_PREFIXES = (".research/", ".scratch/", "dist/", "replay/")

# A sentence may cite a path precisely to record that it does not exist (a cancelled contract, a
# dead table entry that was removed). Those citations are documentation, not a broken pointer.
ABSENT_MARKERS = ("从未", "已删除", "撤销", "不再列为", "不存在", "no longer", "removed", "never")

# placeholder names used inside prose examples, not real files
TEMPLATE_BASENAMES = ("x.py", "y.py", "foo.py", "bar.py", "a.py", "b.py")


def _tracked_paths() -> set[str]:
    out = subprocess.run(["git", "-C", str(ROOT), "ls-files"], capture_output=True, text=True, check=True)
    return {line.strip().replace("\\", "/") for line in out.stdout.splitlines() if line.strip()}


def cited_paths(documents: list[Path]) -> dict[str, list[tuple[str, int, str]]]:
    """Map repo path -> [(document, line number, line text)], for every path a document points at."""
    cites: dict[str, list[tuple[str, int, str]]] = {}
    for doc in documents:
        text = doc.read_text(encoding="utf-8-sig")
        for number, line in enumerate(text.splitlines(), start=1):
            for regex in (PATH_RE, SHORT_RE, ROOT_NAME_RE):
                for match in regex.finditer(line):
                    path = match.group(1)
                    if "*" in path or Path(path).name in TEMPLATE_BASENAMES:
                        continue
                    head = path.split("/", 1)[0]
                    if head in SHORT_ROOTS:
                        path = "%s/%s" % (SHORT_ROOTS[head], path.split("/", 1)[1])
                    cites.setdefault(path, []).append(
                        (doc.relative_to(ROOT).as_posix(), number, line))
    return cites


def _first_ref_holding(path: str) -> str:
    """The newest ref that carries this path, or "" when no ref ever did."""
    done = subprocess.run(["git", "-C", str(ROOT), "log", "--all", "--format=%H", "-n", "1", "--", path],
                          capture_output=True, text=True)
    commit = done.stdout.strip().splitlines()
    if not commit:
        return ""
    done = subprocess.run(["git", "-C", str(ROOT), "branch", "-a", "--contains", commit[0],
                           "--format=%(refname:short)"], capture_output=True, text=True)
    refs = [r.strip() for r in done.stdout.splitlines() if r.strip()]
    return commit[0][:7] + (" on " + refs[0] if refs else " (detached)")


def _help_text(script: str, extra: list[str]) -> str:
    command = [sys.executable, str(ROOT / script), *extra, "--help"]
    try:
        done = subprocess.run(command, capture_output=True, text=True, timeout=60, cwd=ROOT)
    except (OSError, subprocess.SubprocessError):
        return ""
    return done.stdout + done.stderr


def flag_findings(documents: list[Path]) -> list[str]:
    """Flags a document asks for that the named tool's --help does not mention."""
    warnings: list[str] = []
    cache: dict[tuple[str, tuple[str, ...]], str] = {}
    for doc in documents:
        text = doc.read_text(encoding="utf-8-sig")
        for number, line in enumerate(text.splitlines(), start=1):
            for match in COMMAND_RE.finditer(line):
                script = match.group(1)
                tail = match.group(2) or ""
                flags = FLAG_RE.findall(tail)
                if not flags:
                    continue
                sub = SUBCOMMAND_RE.match(tail)
                extra = [sub.group(1)] if sub else []
                key = (script, tuple(extra))
                if key not in cache:
                    cache[key] = _help_text(script, extra)
                help_text = cache[key]
                if not help_text:
                    warnings.append("%s:%d  %s --help produced nothing" % (
                        doc.relative_to(ROOT).as_posix(), number, script))
                    continue
                for flag in flags:
                    if flag in help_text:
                        continue
                    source = ROOT / script
                    if source.is_file() and flag in source.read_text(encoding="utf-8-sig"):
                        continue  # a wrapper that pre-parses its own arguments
                    warnings.append("%s:%d  %s%s does not document %s" % (
                        doc.relative_to(ROOT).as_posix(), number, script,
                        (" " + extra[0]) if extra else "", flag))
    return sorted(set(warnings))


LANDING_VALUES = {"main", "分支（未合入）", "—", "-", "同上"}
LOCATOR_RE = re.compile(r"^`(RESEARCH §\d+(?:\.\d+)?[^`]*|档案 EXPERIMENT_HISTORY|产物目录 [\w.-]+|"
                        r"产物 [\w.@-]+[^`]*|分支 [\w/._-]+[^`]*|口径记录[^`]*|按短语现查 RESEARCH)`")
LINE_ANCHOR_RE = re.compile(r"\bR\d{2,4}\b")
CARD_TOKEN_RE = re.compile(r"CARD-[A-Z0-9]+(?:-[A-Z0-9]+)*-\d{8}")
SECTION_RE = re.compile(r"^#{2,3} (\d+(?:\.\d+)?)\b", re.MULTILINE)


def blacklist_findings() -> list[str]:
    """`docs/CLOSED_AXES.md` may only cite things a clone can actually open.

    Line-number anchors into RESEARCH.md rot on the next insertion - measured on 2026-09-27, 89% of
    them already missed their own numbers - so the file now carries locators instead: a RESEARCH
    section, an artefact directory, or a branch. Every form is verified here.
    """
    problems: list[str] = []
    closed = ROOT / "docs" / "CLOSED_AXES.md"
    research = ROOT / "docs" / "RESEARCH.md"
    if not closed.is_file() or not research.is_file():
        return ["docs/CLOSED_AXES.md or docs/RESEARCH.md missing"]
    sections = set(SECTION_RE.findall(research.read_text(encoding="utf-8-sig")))
    tracked = _tracked_paths()
    for number, line in enumerate(closed.read_text(encoding="utf-8-sig").splitlines(), start=1):
        where = "docs/CLOSED_AXES.md:%d" % number
        if line.startswith("| ") and "---" not in line and not line.startswith("| 轴"):
            cells = [c.strip() for c in line.rstrip().strip("|").split("|")]
            if LINE_ANCHOR_RE.search(cells[-1]):
                problems.append("%s 仍用会漂移的行号锚 %s" % (where, LINE_ANCHOR_RE.search(cells[-1]).group(0)))
                continue
            if cells[-1].strip("`") in LANDING_VALUES:
                continue
            if not LOCATOR_RE.match(cells[-1]):
                if not cells[-1].startswith("|"):
                    problems.append("%s 出处列不是可解析定位符：%s" % (where, cells[-1][:40]))
                continue
            token = cells[-1].strip("`")
            if token.startswith("RESEARCH §"):
                found = re.match(r"RESEARCH §(\d+(?:\.\d+)?)", token)
                if not found or found.group(1) not in sections:
                    problems.append("%s 指向 RESEARCH 不存在的小节 %s" % (where, token[:40]))
            elif token.startswith("按短语现查 RESEARCH"):
                body = " ".join(cells[:-1])
                nums = [n for n in re.findall(r"\d[\d,]{4,}", re.sub(r"20\d{6,8}", "", body))]
                text = (ROOT / "docs" / "RESEARCH.md").read_text(encoding="utf-8-sig").replace(",", "")
                if nums and not any(n.replace(",", "") in text for n in nums):
                    problems.append("%s 让读者按短语现查，但本行的数在 RESEARCH 里找不到" % where)
            elif token.startswith("产物目录 "):
                name = token.split(" ", 1)[1].split("（")[0].strip("`")
                if not any("/%s/" % name in p for p in tracked):
                    problems.append("%s 的产物目录 %s 不在 main 上（该写成 分支 <ref>）" % (where, name))
            elif token.startswith("产物 "):
                name = token.split(" ", 1)[1].split("（")[0].strip("`")
                if not any(p.split("/")[-1] == name for p in tracked) and not _first_ref_holding(name):
                    problems.append("%s 的产物 %s 既不在 main 也不在任何 ref" % (where, name))
            elif token.startswith("分支 "):
                ref = token.split(" ", 1)[1].split("（")[0].strip("`")
                done = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "--verify", "--quiet", ref],
                                      capture_output=True)
                if done.returncode:
                    problems.append("%s 指向不存在的 ref %s" % (where, ref))
        elif LINE_ANCHOR_RE.search(line) and not line.startswith("#"):
            problems.append("%s 正文仍用行号锚 %s（改用「按短语现查 RESEARCH」）"
                            % (where, LINE_ANCHOR_RE.search(line).group(0)))
    return problems


def check(documents: list[Path], probes: bool = True) -> dict:
    tracked = _tracked_paths()
    cites = cited_paths(documents)
    tracked_ok: list[str] = []
    missing: list[str] = []
    untracked: list[str] = []
    off_main: list[str] = []
    declared_absent: list[str] = []
    for path, locations in sorted(cites.items()):
        if any(path.startswith(p) for p in GITIGNORED_PREFIXES):
            continue
        where = ", ".join("%s:%d" % (doc, number) for doc, number, _ in locations[:3])
        sentences = [line for _, _, line in locations]
        if (ROOT / path).is_file():
            if path not in tracked:
                untracked.append("%s  (cited by %s)" % (path, where))
            else:
                tracked_ok.append("%s  (cited by %s)" % (path, where))
        elif all(any(marker in line for marker in ABSENT_MARKERS) for line in sentences):
            declared_absent.append("%s  (cited by %s)" % (path, where))
        else:
            ref = _first_ref_holding(path)
            if ref:
                off_main.append("%s  (cited by %s; %s)" % (path, where, ref))
            else:
                missing.append("%s  (cited by %s)" % (path, where))
    report = {"documents": [d.relative_to(ROOT).as_posix() for d in documents],
              "cited": len(cites), "tracked_ok": tracked_ok, "missing": missing,
              "untracked": untracked, "off_main": off_main,
              "declared_absent": declared_absent,
              "blacklist": blacklist_findings(),
              "warnings": flag_findings(documents) if probes else []}
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--docs", nargs="+", default=DEFAULT_DOCS)
    parser.add_argument("--no-flags", action="store_true")
    args = parser.parse_args()

    documents = [p if p.is_absolute() else ROOT / p for p in (Path(d) for d in args.docs)]
    documents = [d for d in documents if d.is_file()]
    if not documents:
        print("no documents to read", file=sys.stderr)
        return 2
    report = check(documents, probes=not args.no_flags)
    print("handover pointer check over %d documents, %d distinct cited paths"
          % (len(report["documents"]), report["cited"]))
    print("tracked: %d" % len(report["tracked_ok"]))
    for title in ("missing", "untracked", "off_main", "declared_absent"):
        rows = report[title]
        print("%s: %d" % (title, len(rows)))
        for row in rows:
            print("  - %s" % row)
    print("blacklist locators: %d" % len(report["blacklist"]))
    for row in report["blacklist"]:
        print("  - %s" % row)
    if report["warnings"]:
        print("flag warnings (not a failure): %d" % len(report["warnings"]))
        for row in report["warnings"]:
            print("  ? %s" % row)
    if report["missing"] or report["untracked"] or report["blacklist"]:
        print("HANDOVER POINTER CHECK FAILED")
        return 1
    print("HANDOVER POINTER CHECK OK: every cited path is committed, off a named ref, or declared absent")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
