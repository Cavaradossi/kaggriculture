#!/usr/bin/env python3
"""Seed-band registry walk: prove a candidate seed band is unreferenced before registering it.

An integer counts as seed usage only through a seed-bearing channel: a json key whose name
contains seed/band/cluster, or a string of the shape "NNNNNN-NNNNNN" / a sentence naming the
number next to the word seed. Raw six-digit data values (cash, episode ids, float tails) are
not seed usage and must not block registration; that false positive was the defect of the
first version of this tool.

A second false positive of the same class is fixed here: Kaggle writes a real episode seed as a
nine-digit number, and matching six or seven digits anywhere inside that value reported seeds the
band never used. Every digit run is now read as a whole token, so a longer number cannot register
as its own prefix. The band is read from the command line inside ``main`` so the matching can be
imported and tested without executing a walk.
"""
import glob
import json
import re
import sys

SEED_KEY = re.compile(r'seed|band|cluster', re.I)
RANGE_TEXT = re.compile(r'(?<!\d)(\d{6,7})\s*[-–]\s*(\d{6,7})(?!\d)')
KEYED_NUMBER = re.compile(
    r'"[^"]*(?:seed|band|cluster)[^"]*"\s*:\s*("[^"]*"|\[[^\]]*\]|[\d.]+)', re.I)
WHOLE_NUMBER = re.compile(r'(?<!\d)\d{6,7}(?!\d)')


def harvest(node, candidate, hits, source):
    if isinstance(node, dict):
        for key, value in node.items():
            if isinstance(key, str) and SEED_KEY.search(key):
                collect(value, candidate, hits, '%s:%s' % (source, key))
            harvest(value, candidate, hits, source)
    elif isinstance(node, list):
        for item in node:
            harvest(item, candidate, hits, source)


def collect(value, candidate, hits, source):
    if isinstance(value, bool):
        return
    if isinstance(value, int) and value in candidate:
        hits[value] = source
    elif isinstance(value, float) and value.is_integer() and int(value) in candidate:
        hits[int(value)] = source
    elif isinstance(value, list):
        for item in value:
            collect(item, candidate, hits, source)
    elif isinstance(value, str):
        for match in RANGE_TEXT.finditer(value):
            low, high = int(match.group(1)), int(match.group(2))
            for seed in range(low, high + 1):
                if seed in candidate:
                    hits[seed] = source


def scan(paths, candidate):
    """Read every file twice: as parsed json through seed keys, and as text through keyed numbers."""
    hits = {}
    for path in sorted(set(paths)):
        try:
            text = open(path, encoding='utf-8').read()
        except (UnicodeDecodeError, OSError):
            continue
        try:
            harvest(json.loads(text), candidate, hits, path)
        except json.JSONDecodeError:
            pass
        for match in KEYED_NUMBER.finditer(text):
            for number in WHOLE_NUMBER.findall(match.group(1)):
                if int(number) in candidate:
                    hits[int(number)] = path + ' (keyed text)'
    return hits


def main():
    low = int(sys.argv[1]) if len(sys.argv) > 1 else 800000
    high = int(sys.argv[2]) if len(sys.argv) > 2 else 800047
    candidate = set(range(low, high + 1))
    paths = (glob.glob('src/agent/experiments/**/*.json', recursive=True)
             + glob.glob('replay_catalog/**/*.json', recursive=True)
             + glob.glob('src/agent/experiments/prereg/*.json', recursive=True))
    hits = scan(paths, candidate)
    print(json.dumps({
        'kind': 'seed_band_registry_walk',
        'candidate_range': [low, high],
        'files_scanned': len(set(paths)),
        'used_in_candidate_band': {str(seed): source for seed, source in sorted(hits.items())},
        'band_clean': not hits,
    }, indent=1, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
