"""Refuse a card before it spends games: has this edge been measured, and can the plan resolve the line.

Two measured failures of process, not of intent, motivated this file. On 2026-09-29 a card was
preregistered on the premise that an edge had never been measured; it had, two bands earlier, and the
card spent 3,078 games re-measuring what was already reported. Separately a 513-cluster confirmation
was run on a direction that 16 clusters had already fixed, spending ~770 extra games for nothing. Both
were invisible to `CLOSED_AXES.md` and to memory, and visible in exactly two places: the ladder cache
and the recent sections of `docs/RESEARCH.md`. So this gate reads those two.

The power half exists because the spread per cluster is not a constant: a real edge measured sd 3,872
coins per cluster while an inert-flag arm measured 43.6, so a fixed cluster count is either blind or
wasteful. The required n is computed from a named spread (an explicit `--sd`, or the measured spread of
another edge), never from a remembered rule of thumb.

Refusals are exit code 1 with reasons; nothing here writes to the repository.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import pathlib
import re
import subprocess
import sys

SECTION_RE = re.compile(r"^#{2,3} \d+(?:\.\d+)?\b", re.MULTILINE)
HEADING_RE = re.compile(r"^#{2,3} (\d+)(?:\.(\d+))?\b", re.MULTILINE)
REPEAT_BAR_CLUSTERS = 64  # rule 3: below this a reading has not settled its question yet
CACHE_DEFAULT = pathlib.Path(os.environ.get("KAG_OSS_LADDER_ROOT") or pathlib.Path(__file__).resolve().parents[1])


def count_cache_rows(cache_dir, left, right):
    """Games already played between two staged names, in either file order."""
    directory = pathlib.Path(cache_dir)
    return sum(len(list(directory.glob(f"{a}__{b}__*")))
               for a, b in ((left, right), (right, left)))


def count_cache_clusters(cache_dir, left, right):
    """Distinct seeds already played between two staged names, in either file order.

    Rows count games; a cluster is one seed with its mirrored seats averaged, so the quantity rule 3
    compares against the 64-cluster bar is seeds, not files. Counting files instead would let a
    half-finished band look settled, or a settled one look unfinished.
    """
    directory = pathlib.Path(cache_dir)
    seeds = set()
    for a, b in ((left, right), (right, left)):
        for path in directory.glob(f"{a}__{b}__*"):
            try:
                seeds.add(int(path.name.split("__")[2].split("@")[0]))
            except (IndexError, ValueError):
                continue
    return len(seeds)


MARGIN_MARKERS = ("／簇", "/簇", "每簇", "per cluster")
"""Text that only a reported margin carries, so a brief can be told apart from a result."""


def split_sections(text):
    """The document as sections, so recency can be judged rather than guessed."""
    marks = [match.start() for match in SECTION_RE.finditer(text)]
    if not marks:
        return [text]
    return [text[:marks[0]]] + [text[start:end] for start, end in zip(marks, marks[1:] + [len(text)])]


def _names_pair_within(body, tokens, window):
    """True when some `window`-character span of this section names every token.

    Section membership alone is not the statement "this pair was compared": a census paragraph that
    lists ten hashes in ten bullets would otherwise block every new edge between any two of them.
    Measured 2026-09-30, when the first candidate to beat v9-3 was blocked by my own write-up.
    """
    hits = [[m.start() for m in re.finditer(re.escape(token), body)] for token in tokens]
    if any(not positions for positions in hits):
        return False
    marks = sorted((position, index) for index, positions in enumerate(hits) for position in positions)
    covering = {}
    left = 0
    for right_position, index in marks:
        covering[index] = covering.get(index, 0) + 1
        while len(covering) == len(tokens):
            if right_position - marks[left][0] <= window:
                return True
            drop = marks[left][1]
            covering[drop] -= 1
            if not covering[drop]:
                del covering[drop]
            left += 1
    return False


def count_research_mentions(text, tokens, sections=30, window=400, preregistered_section=""):
    """How many of the highest-numbered `sections` report this edge, i.e. name every token together.

    Number, not position: RESEARCH.md is not ascending - recent cards get inserted above older ones -
    so a tail window reads mid-age sections and returned 0 mentions on 2026-09-30 for an edge that was
    registered the same morning. That made this half of the gate fail open exactly where it exists to
    fire. Counting any single token would over-close it, so a section must name them all, within one
    comparison rather than anywhere in the file.

    `preregistered_section` names one section (e.g. "4.112") that is this measurement's own brief. A
    brief has to state its control and its objects, so once a brief is merged the gate would otherwise
    refuse the very edge it announced - measured 2026-09-30 on three arrivals registered in section
    4.112. The exemption is only granted while that section carries no per-cluster number: a section
    that already reports a margin is a report, not a brief, and still counts.
    """
    headings = list(HEADING_RE.finditer(text))
    if not headings:
        return 0
    ranked = sorted(range(len(headings)),
                    key=lambda i: (int(headings[i].group(1)), int(headings[i].group(2) or 0)))
    total = 0
    for i in set(ranked[-int(sections):]):
        stop = headings[i + 1].start() if i + 1 < len(headings) else len(text)
        body = text[headings[i].start():stop]
        if not _names_pair_within(body, tokens, window):
            continue
        number = "%s.%s" % (headings[i].group(1), headings[i].group(2) or 0)
        if preregistered_section and number == preregistered_section \
                and not any(marker in body for marker in MARGIN_MARKERS):
            continue
        total += 1
    return total


def required_clusters(sd, funding_line):
    """Smallest n whose 2*se does not exceed the funding line, given a per-cluster spread."""
    if sd is None:
        raise ValueError("a spread (sd) is required: pass --sd or --sd-from-edge, no default is honest")
    return max(1, math.ceil((2.0 * float(sd) / float(funding_line)) ** 2))


def required_share_clusters(share_line):
    """Smallest n whose 2*se does not exceed a declared cluster-win-share difference.

    The official score is a win/loss/draw count, and a paired cluster reading reports the share of
    clusters the candidate wins, so this is the other ruler rule 19 asks for. Worst case p=0.5:
    n >= 0.25 * (2 / line) ** 2.
    """
    if share_line is None:
        raise ValueError("a win-share line is required: pass --share-line, no default is honest")
    return max(1, math.ceil(0.25 * (2.0 / float(share_line)) ** 2))


def gate_decision(cache_rows, research_mentions, planned_clusters, needed_clusters,
                  existing_clusters=0, continue_underpowered=False, band_replication=False,
                  preregistered_section="", share_needed_clusters=0, declared_first_reading=False):
    """(allowed, reasons): every check that can block is named, and none of them is a shrug.

    `continue_underpowered` is the one case rule 3 permits rather than forbids: an edge already
    played below the 64-cluster bar answers the same question but has not settled it, so buying the
    remaining clusters is the point of the bar. Without this mode the legal repeat is refused and
    the practical answer is to skip the gate, which is how gates die.

    `band_replication` is rule 3's other permitted job: re-measuring a settled edge on a NEW seed
    band, which is how a band-specific reading gets falsified. It needs the same bookkeeping as the
    continuation - a declared band, and clusters bought again - so it refuses a repeat on the band
    the edge was already read on rather than trusting the caller's word about which band is new.
    """
    reasons = []
    if continue_underpowered:
        if existing_clusters >= REPEAT_BAR_CLUSTERS:
            reasons.append("this edge already has %d clusters, at or over the %d-cluster bar: rule 3 "
                           "allows only a declared band replication or a different statistic here, "
                           "not a third reading of the same question"
                           % (existing_clusters, REPEAT_BAR_CLUSTERS))
        elif planned_clusters < REPEAT_BAR_CLUSTERS:
            reasons.append("a continuation must be planned to at least %d clusters, got %d"
                           % (REPEAT_BAR_CLUSTERS, planned_clusters))
    elif band_replication:
        if not cache_rows:
            reasons.append("there is nothing to replicate: this pair has no rows in the cache, so "
                           "declare it a first reading instead")
        elif planned_clusters < REPEAT_BAR_CLUSTERS:
            reasons.append("a band replication must be planned to at least %d clusters, got %d"
                           % (REPEAT_BAR_CLUSTERS, planned_clusters))
    elif declared_first_reading:
        if cache_rows:
            reasons.append("there is nothing to declare: this pair already has %d games in the cache, "
                           "so it is a repeat, not a first reading; use the band replication or the "
                           "continuation mode instead" % cache_rows)
    else:
        if cache_rows:
            reasons.append("this pair already has %d games in the ladder cache; a new reading must be "
                           "declared as a band replication or a different statistic" % cache_rows)
        if research_mentions:
            reasons.append("RESEARCH mentions these hashes %d times in its recent sections%s: the edge "
                           "is already reported, so cite it or state what is new"
                           % (research_mentions,
                              "" if not preregistered_section
                              else " outside the declared brief %s" % preregistered_section))
    if share_needed_clusters:
        # The declared statistic is the cluster win share, so the coin line is not the test; the
        # caller still has to name the share difference it intends to resolve.
        if planned_clusters < share_needed_clusters:
            reasons.append("planned clusters %d is under the %d needed to resolve the declared win "
                           "share line at 2SE" % (planned_clusters, share_needed_clusters))
    elif planned_clusters and needed_clusters and planned_clusters < needed_clusters:
        reasons.append("planned clusters %d is under the %d needed to resolve the funding line at 2SE"
                       % (planned_clusters, needed_clusters))
    return (not reasons), reasons


def edge_spread(cache_dir, left, right):
    """Median per-cluster spread over a named edge, through the ladder's own seat rule."""
    root = pathlib.Path(__file__).resolve().parent
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))
    import oss_ladder
    directory = pathlib.Path(cache_dir)
    rows = [json.loads(path.read_text(encoding="utf-8"))
            for pattern in (f"{left}__{right}__*", f"{right}__{left}__*")
            for path in directory.glob(pattern)]
    margins = list(oss_ladder.cluster_margins(rows, left, right).values())
    if len(margins) < 2:
        raise SystemExit("no usable spread for %s x %s: %d rows, %d clusters"
                         % (left, right, len(rows), len(margins)))
    return oss_ladder.statistics.stdev(margins), len(margins), rows


def read_research(ref):
    return subprocess.run(["git", "show", "%s:docs/RESEARCH.md" % ref], capture_output=True,
                          text=True, encoding="utf-8").stdout


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--left", required=True)
    parser.add_argument("--right", required=True)
    parser.add_argument("--cache-dir", default=CACHE_DEFAULT / ".research/oss_reproduce_20260921/ladder")
    parser.add_argument("--ref", default="main", help="which ref RESEARCH.md is read from")
    parser.add_argument("--sections", type=int, default=30)
    parser.add_argument("--planned-clusters", type=int, default=0)
    parser.add_argument("--funding-line", type=float, default=700.0)
    parser.add_argument("--sd", type=float, default=None, help="per-cluster spread, from a measurement")
    parser.add_argument("--sd-from-edge", default="", help="take the spread from this edge, as left:right")
    parser.add_argument("--share-line", type=float, default=None,
                        help="declare cluster win share as the statistic and name the share "
                             "difference it must resolve; replaces the coin funding line")
    parser.add_argument("--power-only", action="store_true", help="print the required n and stop")
    parser.add_argument("--continue-underpowered", action="store_true",
                        help="declare this run as completing an edge already played below %d clusters"
                             % REPEAT_BAR_CLUSTERS)
    parser.add_argument("--preregistered-section", default="",
                        help="section number of this measurement's own registered brief (e.g. 4.112); "
                             "its naming of the pair is not a prior report. Refused if that section "
                             "already carries a per-cluster margin.")
    parser.add_argument("--declare-first-reading", action="store_true",
                        help="declare that a RESEARCH mention of the two hashes states they were "
                             "never paired rather than reporting this edge. Refused whenever the "
                             "cache already holds rows for the pair.")
    parser.add_argument("--declare-band-replication", action="store_true",
                        help="declare this run as rule 3's other allowed repeat: the same edge "
                             "re-measured on a NEW seed band")
    args = parser.parse_args(argv)

    sd, spread_source = args.sd, "given"
    if args.sd_from_edge:
        left, right = args.sd_from_edge.split(":", 1)
        sd, clusters, _rows = edge_spread(args.cache_dir, left, right)
        spread_source = "measured on %s x %s (%d clusters)" % (left, right, clusters)
    if sd is None and not args.power_only and args.share_line is None:
        raise SystemExit("refusing to plan a run without a spread: pass --sd or --sd-from-edge, "
                         "or declare the statistic with --share-line")

    needed = required_clusters(sd, args.funding_line) if sd is not None else 0
    share_needed = required_share_clusters(args.share_line) if args.share_line is not None else 0
    print("spread %s from %s | funding line %.0f | clusters needed for 2SE <= line: %d"
          % ("%.1f" % sd if sd else "n/a", spread_source, args.funding_line, needed))
    if share_needed:
        print("declared statistic: cluster win share | share line %.3f | clusters needed for "
              "2SE <= share line: %d (the coin line is not the test here)"
              % (args.share_line, share_needed))
    if args.power_only:
        return 0

    rows = count_cache_rows(args.cache_dir, args.left, args.right)
    clusters = count_cache_clusters(args.cache_dir, args.left, args.right)
    mentions = count_research_mentions(read_research(args.ref), [args.left, args.right],
                                  args.sections, preregistered_section=args.preregistered_section)
    allowed, reasons = gate_decision(rows, mentions, args.planned_clusters, needed,
                                     existing_clusters=clusters,
                                     continue_underpowered=args.continue_underpowered,
                                     band_replication=args.declare_band_replication,
                                     preregistered_section=args.preregistered_section,
                                     share_needed_clusters=share_needed,
                                     declared_first_reading=args.declare_first_reading)
    print("cache rows %d | clusters %d | RESEARCH mentions in last %d sections of %s: %d"
          % (rows, clusters, args.sections, args.ref, mentions))
    if args.preregistered_section:
        print("  EXEMPT: section %s is declared as this measurement's own brief; it is only believed "
              "while that section carries no per-cluster margin" % args.preregistered_section)
    for reason in reasons:
        print("  BLOCKED: %s" % reason)
    print("GATE %s for %s x %s" % ("OPEN" if allowed else "CLOSED", args.left, args.right))
    return 0 if allowed else 1


if __name__ == "__main__":
    raise SystemExit(main())
